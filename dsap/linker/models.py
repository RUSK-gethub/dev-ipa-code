"""Immutable models for link planning, execution, and dependency checks.

Planning is deliberately separate from execution.  A :class:`LinkPlan` can be
produced, inspected, and serialised without starting a linker process.  Only an
explicit :meth:`dsap.linker.manager.LinkerManager.execute` call runs one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, TypeAlias

from dsap.build.models import BuildDiagnostic

LinkPlanStatus: TypeAlias = Literal["ready", "blocked"]
LinkResultStatus: TypeAlias = Literal["ok", "failed", "skipped"]
LinkDependencyKind: TypeAlias = Literal["framework", "library", "search-path"]


@dataclass(frozen=True)
class ObjectFile:
    """A compiled object that has passed the collector's basic checks."""

    path: Path
    language: str
    relative_path: Path
    size: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "relative_path": self.relative_path.as_posix(),
            "language": self.language,
            "size": self.size,
        }


@dataclass(frozen=True)
class ObjectCollection:
    """Objects discovered from successful compilation results."""

    objects: tuple[ObjectFile, ...]
    diagnostics: tuple[BuildDiagnostic, ...]

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def languages(self) -> tuple[str, ...]:
        return tuple(sorted({item.language for item in self.objects}))

    def to_dict(self) -> dict[str, Any]:
        return {
            "count": len(self.objects),
            "languages": list(self.languages),
            "objects": [item.to_dict() for item in self.objects],
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


@dataclass(frozen=True)
class LinkDependency:
    """A framework, library, or search-path check used by the link plan."""

    key: str
    label: str
    kind: LinkDependencyKind
    required: bool
    found: bool
    detail: str

    @property
    def status(self) -> str:
        if self.found:
            return "ok"
        return "missing" if self.required else "unverified"

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "kind": self.kind,
            "required": self.required,
            "found": self.found,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class LinkContext:
    """Inputs for one linker invocation."""

    objects: tuple[Path, ...]
    output_path: Path
    target: str
    target_triple: str
    configuration: str
    sdk_path: Path | None
    project_root: Path | None
    project_name: str
    executable_name: str
    frameworks: tuple[str, ...] = ()
    libraries: tuple[str, ...] = ()
    framework_search_paths: tuple[Path, ...] = ()
    library_search_paths: tuple[Path, ...] = ()
    stub_mode: bool = False
    stub_libraries: tuple[Path, ...] = ()
    stub_entry_symbol: str = "_main"
    timeout_seconds: float = 600.0


@dataclass(frozen=True)
class LinkInvocation:
    """A prepared linker command before any process is started."""

    command: tuple[str, ...]
    output_path: Path


@dataclass(frozen=True)
class LinkPlan:
    """A linker plan.  Creating it never runs a linker process."""

    adapter_id: str | None
    adapter_name: str | None
    executable: str | None
    status: LinkPlanStatus
    target_triple: str
    output_path: Path | None
    objects: tuple[ObjectFile, ...]
    frameworks: tuple[str, ...]
    libraries: tuple[str, ...]
    dependencies: tuple[LinkDependency, ...]
    command: tuple[str, ...] = ()
    diagnostics: tuple[BuildDiagnostic, ...] = ()
    context: LinkContext | None = field(default=None, repr=False, compare=False)

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def object_count(self) -> int:
        return len(self.objects)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "adapter_id": self.adapter_id,
            "adapter_name": self.adapter_name,
            "executable": self.executable,
            "target_triple": self.target_triple,
            "output_path": str(self.output_path) if self.output_path is not None else None,
            "object_count": self.object_count,
            "objects": [item.to_dict() for item in self.objects],
            "frameworks": list(self.frameworks),
            "libraries": list(self.libraries),
            "dependencies": [item.to_dict() for item in self.dependencies],
            "command": list(self.command),
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


@dataclass(frozen=True)
class LinkResult:
    """Outcome of an attempted linker invocation."""

    adapter_id: str | None
    status: LinkResultStatus
    output_path: Path | None = None
    commands: tuple[tuple[str, ...], ...] = ()
    stdout: str = ""
    stderr: str = ""
    returncode: int | None = None
    duration_seconds: float = 0.0
    output_size: int = 0
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.status == "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapter_id": self.adapter_id,
            "status": self.status,
            "output_path": str(self.output_path) if self.output_path is not None else None,
            "commands": [list(command) for command in self.commands],
            "stdout": self.stdout,
            "stderr": self.stderr,
            "returncode": self.returncode,
            "duration_seconds": round(self.duration_seconds, 3),
            "output_size": self.output_size,
            "error": self.error,
        }
