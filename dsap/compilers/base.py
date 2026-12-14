"""Compiler adapter interface and shared command-line compiler execution.

Each adapter turns source files into object files for an iOS target. Linking
is implemented separately in :mod:`dsap.linker`; app-bundle assembly lives in
:mod:`dsap.bundle`; unsigned IPA packaging and structural validation live in
:mod:`dsap.packager` and :mod:`dsap.validator`. Signing and device installation
belong to later phases and are never claimed by this module.
"""

from __future__ import annotations

import shutil
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from dsap.compilers.toolchain import (
    apple_target_triple,
    object_paths,
    object_relative_path,
)
from dsap.core.errors import DsapError
from dsap.utils.process import CommandError, run_command


@dataclass(frozen=True)
class CompilerCapabilities:
    languages: tuple[str, ...]
    targets: tuple[str, ...]
    architectures: tuple[str, ...]
    features: tuple[str, ...]
    unsupported_features: tuple[str, ...]
    ios_ready: bool


@dataclass(frozen=True)
class CompileContext:
    """Inputs for an iOS object-compilation invocation."""

    sources: tuple[Path, ...]
    output_directory: Path
    target: str
    configuration: str
    options: tuple[str, ...] = ()
    project_root: Path | None = None
    project_name: str = "App"
    target_triple: str | None = None
    sdk_path: Path | None = None
    include_directories: tuple[Path, ...] = ()
    stub_mode: bool = False
    stub_include_path: Path | None = None
    timeout_seconds: float = 600.0

    def resolved_target_triple(self) -> str:
        """Return the configured triple or derive an Apple triple from target."""

        if self.target_triple is not None:
            return self.target_triple
        return apple_target_triple(self.target)

    def object_path(self, source: Path) -> Path:
        """Return the stable object-file path for a source file."""

        return self.output_directory / object_relative_path(source, self.project_root)

    def object_paths(self, sources: tuple[Path, ...]) -> tuple[Path, ...]:
        """Return object paths, disambiguating sources with the same stem."""

        return object_paths(sources, self.output_directory, self.project_root)

    def optimise_flag(self) -> tuple[str, ...]:
        if self.configuration == "debug":
            return ("-O0", "-g")
        return ("-O2", "-DNDEBUG")


@dataclass(frozen=True)
class CompileInvocation:
    """A prepared compiler invocation before any process is started."""

    commands: tuple[tuple[str, ...], ...]
    output_files: tuple[Path, ...]
    files_to_write: tuple[tuple[Path, str], ...] = ()


@dataclass(frozen=True)
class CompileResult:
    """Result of an attempted compiler invocation."""

    succeeded: bool
    output_files: tuple[Path, ...] = ()
    stdout: str = ""
    stderr: str = ""
    commands: tuple[tuple[str, ...], ...] = ()
    returncode: int | None = None
    duration_seconds: float = 0.0
    error: str | None = None


class CompilerAdapter(ABC):
    """Base interface required by the build pipeline."""

    adapter_id: ClassVar[str]
    display_name: ClassVar[str]
    languages: ClassVar[tuple[str, ...]]
    executable_names: ClassVar[tuple[str, ...]]
    version_args: ClassVar[tuple[str, ...]] = ("--version",)
    priority: ClassVar[str] = "high"
    help_hint: ClassVar[str | None] = None

    @property
    def executable_path(self) -> Path | None:
        for name in self.executable_names:
            found = shutil.which(name)
            if found:
                return Path(found)
        return None

    def detect(self) -> bool:
        return self.executable_path is not None

    def target_compatibility_issue(self) -> str | None:
        """Return a known incompatibility with iOS target flags, if any."""

        return None

    def validate_environment(self, context: CompileContext | None = None) -> list[str]:
        """Return preflight issues that make compilation impossible."""

        executable = self.executable_path
        if executable is None:
            return [
                f"{self.display_name} not found (looked for: {', '.join(self.executable_names)})"
            ]

        issues: list[str] = []
        compatibility = self.target_compatibility_issue()
        if compatibility is not None:
            issues.append(compatibility)

        if context is None:
            if not issues:
                issues.append(
                    "Executable detected, but the iOS target and SDK are only checked "
                    "when a compile context supplies an SDK directory."
                )
            return issues

        if not context.sources:
            issues.append("No source files were selected for compilation.")
        for source in context.sources:
            if not source.is_file():
                issues.append(f"Source file not found: {source}")

        sdk_path = context.sdk_path
        if sdk_path is None and not context.stub_mode:
            issues.append(
                "No iPhoneOS SDK directory was provided. Set SDKROOT or install an "
                "Apple-compatible SDK before compiling."
            )
        elif sdk_path is not None and not sdk_path.is_dir():
            issues.append(f"SDK directory not found: {sdk_path}")
        if context.stub_mode:
            stub_include = context.stub_include_path
            if stub_include is None:
                issues.append("SDK-free stub mode was selected without a stub include directory.")
            elif not stub_include.is_dir():
                issues.append(f"Stub include directory not found: {stub_include}")

        return issues

    def plan_invocation(self, context: CompileContext) -> CompileInvocation:
        """Prepare commands and expected objects without running anything."""

        raise DsapError(
            f"{self.display_name} does not implement compiler invocation.",
            hint="This adapter is not usable for build execution.",
        )

    def compile(self, context: CompileContext) -> CompileResult:
        """Compile selected sources to objects and verify the expected outputs."""

        issues = self.validate_environment(context)
        if issues:
            return CompileResult(
                succeeded=False,
                error="; ".join(issues),
            )

        try:
            invocation = self.plan_invocation(context)
        except DsapError as exc:
            return CompileResult(succeeded=False, error=exc.message)
        except (OSError, ValueError) as exc:
            return CompileResult(
                succeeded=False,
                error=f"Could not prepare compiler invocation: {exc}",
            )

        started = time.perf_counter()
        try:
            context.output_directory.mkdir(parents=True, exist_ok=True)
            for output in invocation.output_files:
                output.parent.mkdir(parents=True, exist_ok=True)
                output.unlink(missing_ok=True)
            for path, content in invocation.files_to_write:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
        except OSError as exc:
            return CompileResult(
                succeeded=False,
                error=f"Could not prepare compiler outputs: {exc}",
            )

        stdout_parts: list[str] = []
        stderr_parts: list[str] = []
        executed: list[tuple[str, ...]] = []
        returncode: int | None = None

        for command in invocation.commands:
            executed.append(command)
            try:
                result = run_command(
                    command,
                    timeout=context.timeout_seconds,
                    cwd=context.project_root,
                )
            except CommandError as exc:
                return CompileResult(
                    succeeded=False,
                    stdout="\n".join(stdout_parts).strip(),
                    stderr="\n".join(stderr_parts).strip(),
                    commands=tuple(executed),
                    returncode=returncode,
                    duration_seconds=time.perf_counter() - started,
                    error=exc.message,
                )

            stdout_parts.append(result.stdout)
            stderr_parts.append(result.stderr)
            returncode = result.returncode
            if result.returncode != 0:
                return CompileResult(
                    succeeded=False,
                    output_files=self._existing_outputs(invocation.output_files),
                    stdout="\n".join(stdout_parts).strip(),
                    stderr="\n".join(stderr_parts).strip(),
                    commands=tuple(executed),
                    returncode=result.returncode,
                    duration_seconds=time.perf_counter() - started,
                    error=f"{self.display_name} exited with code {result.returncode}.",
                )

        missing = [
            path
            for path in invocation.output_files
            if not path.is_file() or path.stat().st_size == 0
        ]
        if missing:
            return CompileResult(
                succeeded=False,
                output_files=self._existing_outputs(invocation.output_files),
                stdout="\n".join(stdout_parts).strip(),
                stderr="\n".join(stderr_parts).strip(),
                commands=tuple(executed),
                returncode=returncode,
                duration_seconds=time.perf_counter() - started,
                error=(
                    "Compiler reported success but did not create expected object "
                    "file(s): " + ", ".join(str(path) for path in missing)
                ),
            )

        return CompileResult(
            succeeded=True,
            output_files=invocation.output_files,
            stdout="\n".join(stdout_parts).strip(),
            stderr="\n".join(stderr_parts).strip(),
            commands=tuple(executed),
            returncode=returncode,
            duration_seconds=time.perf_counter() - started,
        )

    @staticmethod
    def _existing_outputs(paths: tuple[Path, ...]) -> tuple[Path, ...]:
        return tuple(path for path in paths if path.is_file() and path.stat().st_size > 0)

    def get_version(self) -> str | None:
        executable = self.executable_path
        if executable is None:
            return None

        # MSVC's cl.exe does not understand --version.
        arguments: tuple[str, ...] = (
            () if executable.name.lower() in {"cl", "cl.exe"} else self.version_args
        )

        try:
            result = run_command((str(executable), *arguments), timeout=10.0)
        except CommandError:
            return None
        line = result.first_line
        return line[:240] if line else None

    def get_capabilities(self) -> CompilerCapabilities:
        return CompilerCapabilities(
            languages=self.languages,
            targets=("ios",),
            architectures=("arm64",),
            features=(
                "executable detection",
                "version reporting",
                "iOS object compilation (requires an Apple-compatible SDK)",
            ),
            unsupported_features=(
                "linking",
                "app bundle assembly",
                "IPA packaging",
                "code signing",
                "device installation",
                "guaranteed iOS compatibility without a real SDK",
            ),
            ios_ready=False,
        )

    @abstractmethod
    def adapter_name(self) -> str:
        """Return the stable adapter identifier used by diagnostics."""
