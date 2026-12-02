"""Shared data models for the build system."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypeAlias

from dsap.build.target import BuildConfiguration, BuildTarget
from dsap.config import LoadedProject

Severity: TypeAlias = Literal["info", "warning", "error"]
PlanStatus: TypeAlias = Literal["ready", "missing-tool", "unsupported"]
DependencyKind: TypeAlias = Literal["compiler", "sdk", "project"]
CompilationStatus: TypeAlias = Literal["ok", "failed", "skipped"]


@dataclass(frozen=True)
class BuildDiagnostic:
    """A structured, user-facing build diagnostic."""

    severity: Severity
    code: str
    message: str
    hint: str | None = None
    stage: str = "analyze"

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "hint": self.hint,
            "stage": self.stage,
        }


@dataclass(frozen=True)
class SourceFile:
    """A source or header file discovered inside the project."""

    path: Path
    relative_path: Path
    language: str | None
    kind: Literal["source", "header"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "relative_path": self.relative_path.as_posix(),
            "language": self.language,
            "kind": self.kind,
        }


@dataclass(frozen=True)
class ProjectAnalysis:
    """Result of the Project Analyzer stage."""

    project: LoadedProject
    target: BuildTarget
    configuration: BuildConfiguration
    sources: tuple[SourceFile, ...]
    headers: tuple[SourceFile, ...]
    diagnostics: tuple[BuildDiagnostic, ...]

    def to_dict(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for source in self.sources:
            if source.language is not None:
                counts[source.language] = counts.get(source.language, 0) + 1

        return {
            "project": {
                "root": str(self.project.root),
                "config_path": str(self.project.config_path),
                "name": self.project.config.project.name,
                "bundle_id": self.project.config.project.bundle_id,
                "version": self.project.config.project.version,
            },
            "target": self.target.to_dict(),
            "configuration": self.configuration,
            "sources": {
                "count": len(self.sources),
                "by_language": counts,
                "files": [source.to_dict() for source in self.sources],
            },
            "headers": [header.to_dict() for header in self.headers],
            "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
        }


@dataclass(frozen=True)
class LanguageUsage:
    """Detected source language and its compiler adapter state."""

    language: str
    file_count: int
    enabled: bool
    adapter_id: str | None
    adapter_name: str | None
    executable: str | None
    detected: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "file_count": self.file_count,
            "enabled": self.enabled,
            "adapter_id": self.adapter_id,
            "adapter_name": self.adapter_name,
            "executable": self.executable,
            "detected": self.detected,
        }


@dataclass(frozen=True)
class LanguageDetection:
    """Result of the Language Detector stage."""

    languages: tuple[LanguageUsage, ...]
    diagnostics: tuple[BuildDiagnostic, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "languages": [language.to_dict() for language in self.languages],
            "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
        }


@dataclass(frozen=True)
class DependencyCheck:
    """A toolchain or project dependency check."""

    key: str
    label: str
    kind: DependencyKind
    required: bool
    found: bool
    detail: str
    version: str | None = None

    @property
    def status(self) -> str:
        if self.found:
            return "ok"
        return "missing" if self.required else "warning"

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "kind": self.kind,
            "required": self.required,
            "found": self.found,
            "status": self.status,
            "detail": self.detail,
            "version": self.version,
        }


@dataclass(frozen=True)
class ResolvedDependencies:
    """Result of the Dependency Resolver stage."""

    checks: tuple[DependencyCheck, ...]
    diagnostics: tuple[BuildDiagnostic, ...]

    @property
    def blockers(self) -> tuple[DependencyCheck, ...]:
        return tuple(check for check in self.checks if check.required and not check.found)

    def to_dict(self) -> dict[str, Any]:
        return {
            "checks": [check.to_dict() for check in self.checks],
            "blockers": [check.to_dict() for check in self.blockers],
            "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
        }


@dataclass(frozen=True)
class DispatchPlan:
    """A compiler dispatch plan. Execution is deliberately not implied."""

    language: str
    adapter_id: str | None
    adapter_name: str | None
    executable: str | None
    source_count: int
    status: PlanStatus
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "adapter_id": self.adapter_id,
            "adapter_name": self.adapter_name,
            "executable": self.executable,
            "source_count": self.source_count,
            "status": self.status,
            "note": self.note,
        }


@dataclass(frozen=True)
class CompilationResult:
    """Outcome of executing one language's compile plan."""

    language: str
    adapter_id: str | None
    adapter_name: str | None
    executable: str | None
    target_triple: str
    source_count: int
    status: CompilationStatus
    output_files: tuple[Path, ...] = ()
    commands: tuple[tuple[str, ...], ...] = ()
    stdout: str = ""
    stderr: str = ""
    returncode: int | None = None
    duration_seconds: float = 0.0
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "adapter_id": self.adapter_id,
            "adapter_name": self.adapter_name,
            "executable": self.executable,
            "target_triple": self.target_triple,
            "source_count": self.source_count,
            "status": self.status,
            "output_files": [str(path) for path in self.output_files],
            "commands": [list(command) for command in self.commands],
            "stdout": self.stdout,
            "stderr": self.stderr,
            "returncode": self.returncode,
            "duration_seconds": round(self.duration_seconds, 3),
            "error": self.error,
        }
