from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from dsap.compilers import CompileContext, get_adapter, get_adapters
from dsap.compilers.toolchain import apple_target_triple, normalise_ios_version
from dsap.sdk.llvm import LlvmToolchain
from dsap.utils.process import CommandResult


def _no_llvm() -> LlvmToolchain:
    return LlvmToolchain(clang=None, clangxx=None, ld64_lld=None, source="not found")


def _fake_executable(monkeypatch, adapter, executable: Path) -> None:
    monkeypatch.setattr(type(adapter), "executable_path", property(lambda self: executable))


def _context(
    tmp_path: Path,
    *,
    sources: tuple[str, ...],
    configuration: str = "release",
    project_name: str = "DemoApp",
) -> CompileContext:
    project = tmp_path / "project"
    project.mkdir(exist_ok=True)
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir(exist_ok=True)
    paths: list[Path] = []
    for relative in sources:
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".swift":
            path.write_text("print(1)\n", encoding="utf-8")
        elif path.suffix == ".rs":
            path.write_text("pub fn value() -> i32 { 1 }\n", encoding="utf-8")
        else:
            path.write_text("int value(void) { return 1; }\n", encoding="utf-8")
        paths.append(path)
    return CompileContext(
        sources=tuple(paths),
        output_directory=project / "build" / "objects" / configuration / "lang",
        target="ios17",
        configuration=configuration,
        project_root=project,
        project_name=project_name,
        target_triple=apple_target_triple("17.0"),
        sdk_path=sdk,
        include_directories=(project / "Sources",),
    )


def test_registry_contains_all_planned_adapters() -> None:
    adapters = get_adapters()
    assert [adapter.adapter_id for adapter in adapters] == [
        "c",
        "cpp",
        "objc",
        "swift",
        "rust",
    ]


def test_unknown_adapter_returns_none() -> None:
    assert get_adapter("csharp") is None


def test_capabilities_are_compile_only() -> None:
    for adapter in get_adapters():
        capabilities = adapter.get_capabilities()
        assert capabilities.ios_ready is False
        assert capabilities.targets == ("ios",)
        assert capabilities.architectures == ("arm64",)
        assert any("object compilation" in item for item in capabilities.features)
        assert "linking" in capabilities.unsupported_features
        assert capabilities.languages


def test_missing_executable_is_reported(monkeypatch) -> None:
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "dsap.compilers.clang.detect_llvm_toolchain",
        _no_llvm,
    )
    adapter = get_adapter("c")
    assert adapter is not None
    assert adapter.detect() is False
    assert adapter.get_version() is None
    issues = adapter.validate_environment()
    assert issues
    assert "not found" in issues[0]


def test_compile_without_executable_returns_failure(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "dsap.compilers.clang.detect_llvm_toolchain",
        _no_llvm,
    )
    adapter = get_adapter("c")
    assert adapter is not None
    context = _context(tmp_path, sources=("Sources/main.c",))

    result = adapter.compile(context)

    assert result.succeeded is False
    assert result.error is not None
    assert "not found" in result.error


def test_c_command_uses_apple_target_and_sdk(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "clang.exe")
    context = _context(tmp_path, sources=("Sources/main.c",))

    invocation = adapter.plan_invocation(context)

    assert len(invocation.commands) == 1
    command = invocation.commands[0]
    assert command[0].endswith("clang.exe")
    assert command[command.index("-target") + 1] == "arm64-apple-ios17.0"
    assert command[command.index("-isysroot") + 1] == str(context.sdk_path)
    assert "-x" in command and command[command.index("-x") + 1] == "c"
    assert "-O2" in command
    assert "-DNDEBUG" in command
    assert invocation.output_files[0].name == "main.o"
    assert invocation.output_files[0].parent.name == "Sources"


def test_cpp_uses_cxx_mode_and_standard(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("cpp")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "clang++.exe")
    context = _context(tmp_path, sources=("Sources/main.cpp",), configuration="debug")

    command = adapter.plan_invocation(context).commands[0]

    assert command[command.index("-x") + 1] == "c++"
    assert "-std=c++20" in command
    assert "-O0" in command
    assert "-g" in command


def test_objective_c_selects_mode_per_extension(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("objc")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "clang.exe")
    context = _context(tmp_path, sources=("Sources/View.m", "Sources/View.mm"))

    commands = adapter.plan_invocation(context).commands

    assert commands[0][commands[0].index("-x") + 1] == "objective-c"
    assert commands[1][commands[1].index("-x") + 1] == "objective-c++"


def test_object_names_are_disambiguated_when_stems_collide(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("objc")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "clang.exe")
    context = _context(tmp_path, sources=("Sources/View.m", "Sources/View.mm"))

    outputs = adapter.plan_invocation(context).output_files

    assert {path.name for path in outputs} == {"View.m.o", "View.mm.o"}
    assert len(set(outputs)) == 2


def test_gcc_driver_is_rejected_for_ios(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "gcc.exe")

    issue = adapter.target_compatibility_issue()

    assert issue is not None
    assert "GCC" in issue


@pytest.mark.skipif(os.name != "nt", reason="fake compiler wrappers use .cmd files")
def test_real_process_compilation_creates_objects(tmp_path, monkeypatch, fake_compiler) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    executable = fake_compiler.make("clang")
    _fake_executable(monkeypatch, adapter, executable)
    context = _context(tmp_path, sources=("Sources/main.c", "Sources/extra.c"))
    log = tmp_path / "compiler.log"
    monkeypatch.setenv("FAKE_COMPILER_LOG", str(log))

    result = adapter.compile(context)

    assert result.succeeded is True, result.error
    assert len(result.output_files) == 2
    assert all(path.is_file() for path in result.output_files)
    assert result.returncode == 0
    assert len(log.read_text(encoding="utf-8").splitlines()) == 2
    assert "fake compiler: ok" in result.stdout


def test_compilation_creates_nested_object_directories(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "clang.exe")
    context = _context(tmp_path, sources=("Sources/Nested/main.c",))
    seen: list[Path] = []

    def fake_run(args, *, timeout, cwd):
        output = Path(args[args.index("-o") + 1])
        seen.append(output)
        assert output.parent.is_dir()
        output.write_text("object", encoding="utf-8")
        return CommandResult(args=tuple(args), returncode=0, stdout="", stderr="")

    monkeypatch.setattr("dsap.compilers.base.run_command", fake_run)

    result = adapter.compile(context)

    assert result.succeeded is True, result.error
    assert seen and seen[0].parent.name == "Nested"


@pytest.mark.skipif(os.name != "nt", reason="fake compiler wrappers use .cmd files")
def test_compiler_nonzero_exit_is_captured(tmp_path, monkeypatch, fake_compiler) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, fake_compiler.make("clang"))
    context = _context(tmp_path, sources=("Sources/main.c",))
    monkeypatch.setenv("FAKE_COMPILER_EXIT", "7")

    result = adapter.compile(context)

    assert result.succeeded is False
    assert result.returncode == 7
    assert "synthetic compiler failure" in result.stderr
    assert result.error is not None
    assert "exited with code 7" in result.error


@pytest.mark.skipif(os.name != "nt", reason="fake compiler wrappers use .cmd files")
def test_missing_output_is_not_reported_as_success(tmp_path, monkeypatch, fake_compiler) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, fake_compiler.make("clang"))
    context = _context(tmp_path, sources=("Sources/main.c",))
    monkeypatch.setenv("FAKE_COMPILER_SKIP_OUTPUT", "1")

    result = adapter.compile(context)

    assert result.succeeded is False
    assert result.error is not None
    assert "did not create expected object" in result.error


@pytest.mark.skipif(os.name != "nt", reason="fake compiler wrappers use .cmd files")
def test_stale_object_does_not_mask_missing_output(tmp_path, monkeypatch, fake_compiler) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, fake_compiler.make("clang"))
    context = _context(tmp_path, sources=("Sources/main.c",))
    stale = context.object_path(context.sources[0])
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text("stale object", encoding="utf-8")
    monkeypatch.setenv("FAKE_COMPILER_SKIP_OUTPUT", "1")

    result = adapter.compile(context)

    assert result.succeeded is False
    assert result.error is not None
    assert "did not create expected object" in result.error
    assert stale.exists() is False


def test_swift_single_source_uses_output_file(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("swift")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "swiftc.exe")
    context = _context(tmp_path, sources=("Sources/main.swift",), project_name="Demo App")

    invocation = adapter.plan_invocation(context)
    command = invocation.commands[0]

    assert "-sdk" in command
    assert command[command.index("-module-name") + 1] == "Demo_App"
    assert "-o" in command
    assert not invocation.files_to_write


def test_swift_multiple_sources_use_output_file_map(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("swift")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "swiftc.exe")
    context = _context(
        tmp_path,
        sources=("Sources/main.swift", "Sources/Model.swift"),
    )

    invocation = adapter.plan_invocation(context)

    assert len(invocation.commands) == 1
    assert "-output-file-map" in invocation.commands[0]
    assert len(invocation.output_files) == 2
    assert len(invocation.files_to_write) == 1
    map_path, content = invocation.files_to_write[0]
    payload = json.loads(content)
    assert set(payload) == {
        str(context.sources[0]),
        str(context.sources[1]),
    }
    assert map_path.parent == context.output_directory


@pytest.mark.skipif(os.name != "nt", reason="fake compiler wrappers use .cmd files")
def test_swift_module_compilation_creates_all_objects(tmp_path, monkeypatch, fake_compiler) -> None:
    adapter = get_adapter("swift")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, fake_compiler.make("swiftc"))
    context = _context(
        tmp_path,
        sources=("Sources/main.swift", "Sources/Model.swift"),
    )

    result = adapter.compile(context)

    assert result.succeeded is True, result.error
    assert len(result.output_files) == 2
    assert all(path.is_file() for path in result.output_files)
    assert result.commands[0][result.commands[0].index("-target") + 1] == "arm64-apple-ios17.0"


def test_rust_compiles_crate_roots_only(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("rust")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "rustc.exe")
    context = _context(
        tmp_path,
        sources=("src/main.rs", "src/util.rs"),
    )

    invocation = adapter.plan_invocation(context)

    assert len(invocation.commands) == 1
    command = invocation.commands[0]
    assert command[command.index("--target") + 1] == "aarch64-apple-ios"
    assert command[command.index("--crate-type") + 1] == "bin"
    assert "--emit=obj" in command
    assert command[command.index("-C", command.index("--emit=obj")) + 1] == "codegen-units=1"
    assert command[-1].endswith("main.rs")
    assert len(invocation.output_files) == 1


def test_rust_without_conventional_root_compiles_each_file(tmp_path, monkeypatch) -> None:
    adapter = get_adapter("rust")
    assert adapter is not None
    _fake_executable(monkeypatch, adapter, tmp_path / "rustc.exe")
    context = _context(tmp_path, sources=("src/a.rs", "src/b.rs"))

    invocation = adapter.plan_invocation(context)

    assert len(invocation.commands) == 2
    crate_names = {command[command.index("--crate-name") + 1] for command in invocation.commands}
    assert crate_names == {"src_a", "src_b"}


def test_target_normalisation() -> None:
    assert normalise_ios_version("ios17") == "17.0"
    assert normalise_ios_version("ios18.1.2") == "18.1.2"
    assert normalise_ios_version("17.4") == "17.4"
    assert apple_target_triple("ios17") == "arm64-apple-ios17.0"
