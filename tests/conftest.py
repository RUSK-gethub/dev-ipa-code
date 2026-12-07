from __future__ import annotations

import itertools
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from dsap.compilers import (
    CompileContext,
    CompileInvocation,
    CompilerAdapter,
    CompileResult,
)
from dsap.config import LoadedProject, load_project
from dsap.core.errors import DsapError
from dsap.linker import LinkerAdapter, LinkInvocation

REPO_ROOT = Path(__file__).resolve().parents[1]

CliRunner = Callable[..., subprocess.CompletedProcess[str]]
ProjectFactory = Callable[..., LoadedProject]
ExtensionFactory = Callable[..., Path]
AdapterFactory = Callable[..., CompilerAdapter]
LinkerFactory = Callable[..., LinkerAdapter]

MACHO_ARM64_HEADER = bytes.fromhex(
    "cffaedfe0c000001000000000200000000000000000000000000000000000000"
)

_DEFAULT_CONFIG = """\
[project]
name = "{name}"
bundle_id = "com.example.{slug}"
version = "0.1.0"

[target]
platform = "ios"
minimum_version = "{minimum_version}"

[build]
configuration = "release"
output = "dist"

[languages]
enabled = {languages}

[resources]
directory = "Resources"

[compiler]
strict = {strict}

[logging]
level = "INFO"
"""


@pytest.fixture
def run_cli() -> CliRunner:
    def _run(
        *args: str,
        cwd: Path | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        environment["NO_COLOR"] = "1"
        if extra_env:
            environment.update(extra_env)
        existing_path = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(REPO_ROOT), existing_path) if part
        )
        return subprocess.run(
            [sys.executable, "-m", "dsap", *args],
            cwd=str(cwd or REPO_ROOT),
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )

    return _run


@pytest.fixture
def project_factory(tmp_path: Path) -> ProjectFactory:
    counter = itertools.count(1)

    def _make(
        *,
        name: str | None = None,
        sources: dict[str, str] | None = None,
        minimum_version: str = "17.0",
        languages: list[str] | None = None,
        strict: bool = True,
        resources: bool = True,
        config_text: str | None = None,
    ) -> LoadedProject:
        project_name = name or f"Demo{next(counter)}"
        slug = re.sub(r"[^a-z0-9-]+", "-", project_name.lower()).strip("-") or "demo"
        root = tmp_path / project_name
        root.mkdir()
        if config_text is None:
            selected = languages or ["swift", "c", "cpp", "objc"]
            rendered = ", ".join(f'"{language}"' for language in selected)
            config_text = _DEFAULT_CONFIG.format(
                name=project_name,
                slug=slug,
                minimum_version=minimum_version,
                languages=f"[{rendered}]",
                strict=str(strict).lower(),
            )
        (root / "dsap.toml").write_text(config_text, encoding="utf-8")
        if resources:
            (root / "Resources").mkdir()
        for relative, content in (sources or {}).items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return load_project(root)

    return _make


@pytest.fixture
def extension_factory(tmp_path: Path) -> ExtensionFactory:
    """Create extension source directories with valid or deliberately invalid manifests."""

    counter = itertools.count(1)

    def _make(
        manifest: dict[str, object] | None = None,
        *,
        name: str | None = None,
        main_source: str = "def activate(context):\n    pass\n",
        main: str = "main.py",
        files: dict[str, str] | None = None,
        manifest_text: str | None = None,
        write_manifest: bool = True,
        write_main: bool = True,
    ) -> Path:
        root = tmp_path / (name or f"extension{next(counter)}")
        root.mkdir()
        payload: dict[str, object] = {
            "id": "example.hello",
            "name": "Example Hello",
            "version": "1.0.0",
            "author": "Test Author",
            "description": "Test extension",
            "main": main,
            "api_version": 1,
            "license": "MIT",
            "permissions": [],
        }
        if manifest:
            payload.update(manifest)
        if manifest_text is not None:
            (root / "extension.json").write_text(manifest_text, encoding="utf-8")
        elif write_manifest:
            (root / "extension.json").write_text(
                json.dumps(payload, indent=2) + "\n",
                encoding="utf-8",
            )
        if write_main:
            target = root / main
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(main_source, encoding="utf-8")
        for relative, content in (files or {}).items():
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        return root

    return _make


@pytest.fixture
def adapter_factory() -> AdapterFactory:
    def _make(
        adapter_id: str,
        language: str,
        executable: str | None = None,
        *,
        compile_error: str | None = None,
    ) -> CompilerAdapter:
        fake_id = adapter_id
        fake_language = language
        fake_executable = Path(executable) if executable is not None else None
        fake_compile_error = compile_error

        class FakeAdapter(CompilerAdapter):
            adapter_id = fake_id
            display_name = f"Fake {fake_language} compiler"
            languages = (fake_language,)
            executable_names = (f"fake-{fake_language}",)

            @property
            def executable_path(self) -> Path | None:
                return fake_executable

            def adapter_name(self) -> str:
                return self.adapter_id

            def get_version(self) -> str | None:
                return "fake 1.0" if fake_executable is not None else None

            def plan_invocation(self, context: CompileContext) -> CompileInvocation:
                outputs = tuple(context.object_path(source) for source in context.sources)
                commands = tuple(
                    ("fake-compiler", str(source), "-o", str(output))
                    for source, output in zip(context.sources, outputs, strict=True)
                )
                return CompileInvocation(commands=commands, output_files=outputs)

            def compile(self, context: CompileContext) -> CompileResult:
                if fake_compile_error is not None:
                    return CompileResult(
                        succeeded=False,
                        error=fake_compile_error,
                        returncode=1,
                        stdout="fake stdout",
                        stderr="fake stderr",
                    )
                outputs = []
                for source in context.sources:
                    output = context.object_path(source)
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text("fake object", encoding="utf-8")
                    outputs.append(output)
                return CompileResult(
                    succeeded=True,
                    output_files=tuple(outputs),
                    commands=(("fake-compiler",),),
                    returncode=0,
                    stdout="fake compile succeeded",
                )

        return FakeAdapter()

    return _make


@pytest.fixture
def linker_factory() -> LinkerFactory:
    def _make(
        adapter_id: str = "swift",
        executable: str | None = "C:/fake/swiftc.exe",
        *,
        output_bytes: bytes | None = MACHO_ARM64_HEADER,
        exit_code: int = 0,
        plan_error: str | None = None,
        compatibility_issue: str | None = None,
    ) -> LinkerAdapter:
        fake_id = adapter_id
        fake_language = adapter_id
        fake_executable = Path(executable) if executable is not None else None
        fake_output = output_bytes
        fake_exit_code = exit_code
        fake_plan_error = plan_error
        fake_compatibility = compatibility_issue

        class FakeLinker(LinkerAdapter):
            adapter_id = fake_id
            display_name = f"Fake {fake_language} linker"
            languages = ("swift", "c", "cpp", "objc")
            executable_names = (f"fake-{fake_id}-linker",)

            @property
            def executable_path(self) -> Path | None:
                return fake_executable

            def target_compatibility_issue(self) -> str | None:
                return fake_compatibility

            def plan_invocation(self, context) -> LinkInvocation:
                if fake_plan_error is not None:
                    raise DsapError(fake_plan_error)
                output_hex = fake_output.hex() if fake_output is not None else "-"
                script = (
                    "import sys; from pathlib import Path; "
                    "p=Path(sys.argv[1]); "
                    "p.parent.mkdir(parents=True, exist_ok=True); "
                    "p.write_bytes(bytes.fromhex(sys.argv[2])) "
                    "if sys.argv[2] != '-' else None; "
                    "raise SystemExit(int(sys.argv[3]))"
                )
                return LinkInvocation(
                    command=(
                        sys.executable,
                        "-c",
                        script,
                        str(context.output_path),
                        output_hex,
                        str(fake_exit_code),
                    ),
                    output_path=context.output_path,
                )

        return FakeLinker()

    return _make


_FAKE_COMPILER_SCRIPT = """\
import json
import os
import struct
import sys
from pathlib import Path


def write_output(path: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("fake object file", encoding="utf-8")


def write_macho(path: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack(
        "<IIIIIIII",
        0xFEEDFACF,
        0x0100000C,
        0,
        0x2,
        0,
        0,
        0,
        0,
    )
    target.write_bytes(header)


def output_argument(args: list[str]) -> str | None:
    for index, argument in enumerate(args):
        if argument == "-o" and index + 1 < len(args):
            return args[index + 1]
    return None


def main() -> int:
    args = sys.argv[1:]
    log = os.environ.get("FAKE_COMPILER_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(args) + "\\n")

    if "--version" in args:
        print("fake compiler 1.0")
        return 0

    exit_code = int(os.environ.get("FAKE_COMPILER_EXIT", "0"))
    if exit_code != 0:
        print("synthetic compiler failure", file=sys.stderr)
        return exit_code

    if "-emit-executable" in args:
        link_exit = int(os.environ.get("FAKE_LINKER_EXIT", "0"))
        if link_exit != 0:
            print("synthetic linker failure", file=sys.stderr)
            return link_exit
        output = output_argument(args)
        if output is not None and os.environ.get("FAKE_LINKER_SKIP_OUTPUT") != "1":
            if os.environ.get("FAKE_LINKER_INVALID_OUTPUT") == "1":
                target = Path(output)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("not a mach-o executable", encoding="utf-8")
            else:
                write_macho(output)
        print("fake linker: ok")
        return 0

    outputs: list[str] = []
    if "-output-file-map" in args:
        index = args.index("-output-file-map")
        payload = json.loads(Path(args[index + 1]).read_text(encoding="utf-8"))
        for entry in payload.values():
            if isinstance(entry, dict) and isinstance(entry.get("object"), str):
                outputs.append(entry["object"])
    for index, argument in enumerate(args):
        if argument == "-o" and index + 1 < len(args):
            outputs.append(args[index + 1])

    if os.environ.get("FAKE_COMPILER_SKIP_OUTPUT") != "1":
        for output in outputs:
            write_output(output)

    print("fake compiler: ok")
    return 0


raise SystemExit(main())
"""


class FakeCompilerToolchain:
    """Create Windows .cmd wrappers around a Python fake compiler."""

    def __init__(self, root: Path) -> None:
        self.bin_dir = root / "fake-toolchain"
        self.bin_dir.mkdir(parents=True, exist_ok=True)
        self.script = self.bin_dir / "fake_compiler.py"
        self.script.write_text(_FAKE_COMPILER_SCRIPT, encoding="utf-8")

    def make(self, name: str) -> Path:
        wrapper = self.bin_dir / f"{name}.cmd"
        wrapper.write_text(
            f'@echo off\r\n"{sys.executable}" "{self.script}" %*\r\nexit /b %ERRORLEVEL%\r\n',
            encoding="utf-8",
        )
        return wrapper


@pytest.fixture
def fake_compiler(tmp_path: Path) -> FakeCompilerToolchain:
    return FakeCompilerToolchain(tmp_path)


def require_windows() -> None:
    if os.name != "nt":
        pytest.skip("fake compiler wrappers use Windows .cmd files")
