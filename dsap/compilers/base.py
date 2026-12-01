"""Compiler adapter interface and shared command-line implementation.

v0.2 implements discovery and version reporting only. Compilation, linking,
and Apple SDK verification are deliberately left unimplemented and are never
reported as working. Build analysis uses these adapters for dispatch planning.
"""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from dsap.core.errors import NotImplementedFeatureError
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
    """Input for a future compiler invocation."""

    sources: tuple[Path, ...]
    output_directory: Path
    target: str
    configuration: str
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class CompileResult:
    """Result returned by a future compiler invocation."""

    succeeded: bool
    output_files: tuple[Path, ...] = ()
    stdout: str = ""
    stderr: str = ""


class CompilerAdapter(ABC):
    """Base interface required by the build pipeline."""

    adapter_id: ClassVar[str]
    display_name: ClassVar[str]
    languages: ClassVar[tuple[str, ...]]
    executable_names: ClassVar[tuple[str, ...]]
    version_args: ClassVar[tuple[str, ...]] = ("--version",)
    priority: ClassVar[str] = "high"

    @property
    def executable_path(self) -> Path | None:
        for name in self.executable_names:
            found = shutil.which(name)
            if found:
                return Path(found)
        return None

    def detect(self) -> bool:
        return self.executable_path is not None

    def validate_environment(self) -> list[str]:
        executable = self.executable_path
        if executable is None:
            return [
                f"{self.display_name} not found (looked for: {', '.join(self.executable_names)})"
            ]
        return ["Executable detected, but iOS target/SDK compatibility is not verified in v0.2."]

    def compile(self, context: CompileContext) -> CompileResult:
        raise NotImplementedFeatureError(
            f"{self.display_name} compilation is not implemented in v0.2.0.",
            hint="Compiler execution is planned for Phase 3; see docs/roadmap.md.",
        )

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
            targets=(),
            architectures=(),
            features=("executable detection", "version reporting"),
            unsupported_features=(
                "compilation",
                "linking",
                "iOS SDK integration",
                "code signing",
                "device installation",
            ),
            ios_ready=False,
        )

    @abstractmethod
    def adapter_name(self) -> str:
        """Return the stable adapter identifier used by diagnostics."""
