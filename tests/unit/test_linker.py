from __future__ import annotations

import json
from pathlib import Path

import pytest
from dsap.build.analyzer import analyze_project
from dsap.build.models import CompilationResult
from dsap.config import LinkerSection
from dsap.linker import (
    AppleClangLinkerAdapter,
    LinkContext,
    LinkerManager,
    LinkPlan,
    ObjectFileCollector,
    SwiftLinkerAdapter,
    resolve_link_dependencies,
    select_linker_adapter,
)
from dsap.linker.macho import is_arm64_executable, read_macho_info
from dsap.sdk import AppleToolchainStatus

MACHO_ARM64 = bytes.fromhex("cffaedfe0c000001000000000200000000000000000000000000000000000000")
MISSING_SDK = AppleToolchainStatus(
    xcrun=None,
    xcodebuild=None,
    codesign=None,
    sdkroot=None,
    developer_dir=None,
)


def _sdk(tmp_path: Path) -> AppleToolchainStatus:
    directory = tmp_path / "iPhoneOS17.0.sdk"
    directory.mkdir(exist_ok=True)
    return AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(directory),
        sdk_version="17.0",
    )


def _compilation(
    objects: tuple[Path, ...],
    *,
    language: str = "swift",
    status: str = "ok",
) -> CompilationResult:
    return CompilationResult(
        language=language,
        adapter_id=language,
        adapter_name=f"Fake {language} compiler",
        executable="fake",
        target_triple="arm64-apple-ios17.0",
        source_count=len(objects),
        status=status,  # type: ignore[arg-type]
        output_files=objects,
    )


def _object(root: Path, name: str = "main.o", content: bytes = b"object") -> Path:
    path = root / "build" / "objects" / "release" / "swift" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def _context(tmp_path: Path, objects: tuple[Path, ...]) -> LinkContext:
    sdk = _sdk(tmp_path)
    return LinkContext(
        objects=objects,
        output_path=tmp_path / "build" / "link" / "release" / "Demo",
        target="ios17.0",
        target_triple="arm64-apple-ios17.0",
        configuration="release",
        sdk_path=sdk.sdk_directory,
        project_root=tmp_path,
        project_name="Demo",
        executable_name="Demo",
    )


def _adapter_with_executable(
    adapter_type: type[AppleClangLinkerAdapter] | type[SwiftLinkerAdapter],
    executable: str,
):
    class FixedAdapter(adapter_type):
        @property
        def executable_path(self) -> Path:
            return Path(executable)

    return FixedAdapter()


def test_collector_accepts_objects_inside_project(tmp_path: Path) -> None:
    first = _object(tmp_path, "main.o")
    second = _object(tmp_path, "Model.o")

    collection = ObjectFileCollector(tmp_path).collect([_compilation((first, second))])

    assert collection.errors == ()
    assert [item.path for item in collection.objects] == [first.resolve(), second.resolve()]
    assert collection.languages == ("swift",)


def test_collector_requires_at_least_one_object(tmp_path: Path) -> None:
    collection = ObjectFileCollector(tmp_path).collect([])

    assert collection.objects == ()
    assert [item.code for item in collection.errors] == ["link.no-objects"]


def test_collector_ignores_failed_compilations(tmp_path: Path) -> None:
    path = _object(tmp_path)

    collection = ObjectFileCollector(tmp_path).collect([_compilation((path,), status="failed")])

    assert collection.objects == ()
    assert [item.code for item in collection.errors] == ["link.no-objects"]


def test_collector_rejects_missing_object(tmp_path: Path) -> None:
    missing = tmp_path / "build" / "missing.o"

    collection = ObjectFileCollector(tmp_path).collect([_compilation((missing,))])

    assert [item.code for item in collection.errors] == ["link.object-missing"]


def test_collector_rejects_empty_object(tmp_path: Path) -> None:
    empty = _object(tmp_path, content=b"")

    collection = ObjectFileCollector(tmp_path).collect([_compilation((empty,))])

    assert [item.code for item in collection.errors] == ["link.object-empty"]


def test_collector_rejects_non_object_suffix(tmp_path: Path) -> None:
    path = _object(tmp_path, "main.txt")

    collection = ObjectFileCollector(tmp_path).collect([_compilation((path,))])

    assert [item.code for item in collection.errors] == ["link.object-extension"]


def test_collector_rejects_object_outside_project(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    path = outside / "main.o"
    path.write_bytes(b"object")
    project = tmp_path / "project"
    project.mkdir()

    collection = ObjectFileCollector(project).collect([_compilation((path,))])

    assert [item.code for item in collection.errors] == ["link.object-outside-project"]


def test_collector_rejects_duplicate_object(tmp_path: Path) -> None:
    path = _object(tmp_path)

    collection = ObjectFileCollector(tmp_path).collect(
        [_compilation((path,)), _compilation((path,))]
    )

    assert [item.code for item in collection.errors] == ["link.object-duplicate"]


def test_macho_header_detection(tmp_path: Path) -> None:
    path = tmp_path / "Demo"
    path.write_bytes(MACHO_ARM64)

    info = read_macho_info(path)

    assert info is not None
    assert info.cpu_type == 0x0100000C
    assert is_arm64_executable(path)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"short",
        bytes.fromhex("cffaedfe0c000001000000000100000000000000000000000000000000000000"),
        bytes.fromhex("cffaedfe0c000001000000000200000000000000000000000000000000000000")[:16],
    ],
)
def test_macho_detection_rejects_invalid_files(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "Demo"
    path.write_bytes(content)

    assert not is_arm64_executable(path)


def test_dependency_resolution_finds_frameworks_and_libraries(tmp_path: Path) -> None:
    (tmp_path / "Frameworks" / "UIKit.framework").mkdir(parents=True)
    (tmp_path / "Libs").mkdir()
    (tmp_path / "Libs" / "libz.tbd").write_text("stub", encoding="utf-8")
    sdk = tmp_path / "SDK"
    (sdk / "System" / "Library" / "Frameworks" / "Foundation.framework").mkdir(parents=True)
    (sdk / "usr" / "lib").mkdir(parents=True)
    (sdk / "usr" / "lib" / "libSystem.tbd").write_text("stub", encoding="utf-8")
    config = LinkerSection(
        frameworks=["UIKit", "Foundation"],
        libraries=["z", "System"],
        framework_search_paths=["Frameworks"],
        library_search_paths=["Libs"],
    )

    checks, diagnostics = resolve_link_dependencies(tmp_path, config, sdk_path=sdk)

    assert diagnostics == ()
    assert all(check.found for check in checks)
    assert {check.key for check in checks} == {
        "framework-path.Frameworks",
        "library-path.Libs",
        "framework.UIKit",
        "framework.Foundation",
        "library.z",
        "library.System",
    }


def test_dependency_resolution_reports_missing_framework(tmp_path: Path) -> None:
    sdk = tmp_path / "SDK"
    sdk.mkdir()

    checks, diagnostics = resolve_link_dependencies(
        tmp_path,
        LinkerSection(frameworks=["Missing"]),
        sdk_path=sdk,
    )

    assert checks[0].found is False
    assert checks[0].status == "missing"
    assert [item.code for item in diagnostics] == ["link.framework-missing"]
    assert diagnostics[0].severity == "error"


def test_dependency_resolution_warns_without_sdk(tmp_path: Path) -> None:
    checks, diagnostics = resolve_link_dependencies(
        tmp_path,
        LinkerSection(frameworks=["UIKit"], libraries=["z"]),
        sdk_path=None,
    )

    assert all(not check.found for check in checks)
    assert [item.code for item in diagnostics] == [
        "link.framework-missing",
        "link.library-missing",
    ]
    assert all(item.severity == "warning" for item in diagnostics)


def test_dependency_resolution_rejects_missing_search_path(tmp_path: Path) -> None:
    checks, diagnostics = resolve_link_dependencies(
        tmp_path,
        LinkerSection(framework_search_paths=["MissingFrameworks"]),
        sdk_path=None,
    )

    assert [check.key for check in checks] == ["framework-path.MissingFrameworks"]
    assert checks[0].found is False
    assert [item.code for item in diagnostics] == ["link.framework-search-path-missing"]


def test_apple_clang_link_command_contains_target_sdk_and_dependencies(
    tmp_path: Path,
) -> None:
    adapter = _adapter_with_executable(AppleClangLinkerAdapter, "C:/fake/clang")
    context = LinkContext(
        objects=(tmp_path / "main.o", tmp_path / "Model.o"),
        output_path=tmp_path / "build" / "link" / "release" / "Demo",
        target="ios17.0",
        target_triple="arm64-apple-ios17.0",
        configuration="debug",
        sdk_path=tmp_path / "SDK",
        project_root=tmp_path,
        project_name="Demo",
        executable_name="Demo",
        frameworks=("UIKit",),
        libraries=("z",),
        framework_search_paths=(tmp_path / "Frameworks",),
        library_search_paths=(tmp_path / "Libs",),
    )

    invocation = adapter.plan_invocation(context)

    command = invocation.command
    assert command[0] == "C:\\fake\\clang"
    assert command[1:3] == ("-target", "arm64-apple-ios17.0")
    assert "-isysroot" in command
    assert "-g" in command
    assert command[command.index("-framework") + 1] == "UIKit"
    assert command[command.index("-F") + 1] == str(tmp_path / "Frameworks")
    assert command[command.index("-L") + 1] == str(tmp_path / "Libs")
    assert command[-1] == "-lz"
    assert str(tmp_path / "main.o") in command
    assert str(tmp_path / "Model.o") in command


def test_swift_link_command_uses_emit_executable(tmp_path: Path) -> None:
    adapter = _adapter_with_executable(SwiftLinkerAdapter, "C:/fake/swiftc")
    context = _context(tmp_path, (tmp_path / "main.o",))

    invocation = adapter.plan_invocation(context)

    assert "-emit-executable" in invocation.command
    assert "-sdk" in invocation.command
    assert invocation.command[1:3] == ("-target", "arm64-apple-ios17.0")
    assert invocation.output_path == context.output_path


def test_linker_adapter_rejects_non_apple_driver(tmp_path: Path) -> None:
    adapter = _adapter_with_executable(AppleClangLinkerAdapter, "C:/fake/gcc.exe")

    issue = adapter.target_compatibility_issue()

    assert issue is not None
    assert "not an Apple linker driver" in issue


def test_linker_selection_returns_none_for_rust() -> None:
    assert select_linker_adapter(["rust"]) is None
    assert select_linker_adapter([]) is None


def test_linker_selection_prefers_swift_for_mixed_objects() -> None:
    adapter = select_linker_adapter(["c", "swift"])

    assert adapter is not None
    assert adapter.adapter_id == "swift"


def test_linker_link_verifies_macho_output(tmp_path: Path, linker_factory) -> None:
    object_path = _object(tmp_path)
    context = _context(tmp_path, (object_path,))
    adapter = linker_factory()

    result = adapter.link(context)

    assert result.status == "ok"
    assert result.succeeded
    assert result.returncode == 0
    assert result.output_path is not None
    assert is_arm64_executable(result.output_path)
    assert result.output_size == len(MACHO_ARM64)
    assert result.commands


def test_linker_link_reports_nonzero_exit(tmp_path: Path, linker_factory) -> None:
    object_path = _object(tmp_path)
    context = _context(tmp_path, (object_path,))

    result = linker_factory(exit_code=5).link(context)

    assert result.status == "failed"
    assert result.returncode == 5
    assert "exited with code 5" in (result.error or "")


def test_linker_link_reports_invalid_output(tmp_path: Path, linker_factory) -> None:
    object_path = _object(tmp_path)
    context = _context(tmp_path, (object_path,))

    result = linker_factory(output_bytes=b"not mach-o").link(context)

    assert result.status == "failed"
    assert "arm64 Mach-O" in (result.error or "")


def test_linker_link_reports_missing_output(tmp_path: Path, linker_factory) -> None:
    object_path = _object(tmp_path)
    context = _context(tmp_path, (object_path,))

    result = linker_factory(output_bytes=None).link(context)

    assert result.status == "failed"
    assert "did not create" in (result.error or "")


def test_linker_link_does_not_run_without_sdk(tmp_path: Path, linker_factory) -> None:
    object_path = _object(tmp_path)
    context = LinkContext(
        objects=(object_path,),
        output_path=tmp_path / "build" / "link" / "release" / "Demo",
        target="ios17.0",
        target_triple="arm64-apple-ios17.0",
        configuration="release",
        sdk_path=None,
        project_root=tmp_path,
        project_name="Demo",
        executable_name="Demo",
    )

    result = linker_factory().link(context)

    assert result.status == "failed"
    assert result.commands == ()
    assert "No iPhoneOS SDK" in (result.error or "")


def test_linker_manager_plan_is_ready_with_fake_adapter(
    project_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    object_path = _object(project.root)
    manager = LinkerManager(
        analysis,
        adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )

    plan = manager.plan([_compilation((object_path,))])

    assert plan.status == "ready"
    assert plan.adapter_id == "swift"
    assert plan.command
    assert plan.object_count == 1
    assert plan.errors == ()
    assert plan.output_path is not None
    assert not plan.output_path.exists()


def test_linker_manager_plan_blocks_without_linker(
    project_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    object_path = _object(project.root)
    manager = LinkerManager(
        analysis,
        adapters=[linker_factory(executable=None)],
        sdk_status=_sdk(tmp_path),
    )

    plan = manager.plan([_compilation((object_path,))])

    assert plan.status == "blocked"
    assert plan.command == ()
    assert [item.code for item in plan.diagnostics] == ["link.linker-missing"]
    assert plan.diagnostics[0].severity == "warning"


def test_linker_manager_plan_blocks_without_sdk(project_factory, linker_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    object_path = _object(project.root)
    manager = LinkerManager(
        analysis,
        adapters=[linker_factory()],
        sdk_status=MISSING_SDK,
    )

    plan = manager.plan([_compilation((object_path,))])

    assert plan.status == "blocked"
    assert [item.code for item in plan.diagnostics] == ["link.sdk-missing"]


def test_linker_manager_plan_reports_rust_unsupported(project_factory, tmp_path) -> None:
    project = project_factory(
        sources={"Sources/main.rs": "fn main() {}\n"},
        languages=["rust"],
    )
    analysis = analyze_project(project)
    object_path = _object(project.root, "main.o")
    manager = LinkerManager(analysis, adapters=[], sdk_status=_sdk(tmp_path))

    plan = manager.plan([_compilation((object_path,), language="rust")])

    assert plan.status == "blocked"
    assert [item.code for item in plan.diagnostics] == ["link.rust-unsupported"]
    assert plan.diagnostics[0].severity == "warning"


def test_linker_manager_plan_does_not_execute(project_factory, linker_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    object_path = _object(project.root)
    manager = LinkerManager(
        analysis,
        adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )

    plan = manager.plan([_compilation((object_path,))])

    assert plan.output_path is not None
    assert not plan.output_path.exists()


def test_linker_manager_execute_refuses_blocked_plan(
    project_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    manager = LinkerManager(
        analysis,
        adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )
    blocked = LinkPlan(
        adapter_id=None,
        adapter_name=None,
        executable=None,
        status="blocked",
        target_triple="arm64-apple-ios17.0",
        output_path=None,
        objects=(),
        frameworks=(),
        libraries=(),
        dependencies=(),
    )

    result = manager.execute(blocked)

    assert result.status == "skipped"
    assert result.commands == ()
    assert "not ready" in (result.error or "")


def test_linker_manager_execute_runs_ready_plan(project_factory, linker_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    object_path = _object(project.root)
    manager = LinkerManager(
        analysis,
        adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )
    plan = manager.plan([_compilation((object_path,))])

    result = manager.execute(plan)

    assert result.status == "ok"
    assert result.output_path is not None
    assert is_arm64_executable(result.output_path)


def test_link_plan_is_json_serializable(project_factory, linker_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    object_path = _object(project.root)
    plan = LinkerManager(
        analysis,
        adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    ).plan([_compilation((object_path,))])

    payload = json.loads(json.dumps(plan.to_dict()))

    assert payload["status"] == "ready"
    assert payload["object_count"] == 1
    assert payload["command"]
    assert payload["objects"][0]["relative_path"].endswith("main.o")
