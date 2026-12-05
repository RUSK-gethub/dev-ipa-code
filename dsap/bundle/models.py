"""Immutable models for app-bundle planning and assembly."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypeAlias

from dsap.build.models import BuildDiagnostic
from dsap.bundle.resources import ResourcePlan

BundlePlanStatus: TypeAlias = Literal["planned", "ready", "blocked"]
BundleResultStatus: TypeAlias = Literal["ok", "failed"]


@dataclass(frozen=True)
class BundlePlan:
    """A validated app-bundle plan.  No files are written by planning."""

    status: BundlePlanStatus
    bundle_path: Path
    executable_name: str
    executable_path: Path | None
    info_plist: dict[str, Any]
    resources: ResourcePlan
    diagnostics: tuple[BuildDiagnostic, ...]

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def info_plist_path(self) -> Path:
        return self.bundle_path / "Info.plist"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "bundle_path": str(self.bundle_path),
            "executable_name": self.executable_name,
            "executable_path": (
                str(self.executable_path) if self.executable_path is not None else None
            ),
            "info_plist_path": str(self.info_plist_path),
            "info_plist": self.info_plist,
            "resources": self.resources.to_dict(),
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


@dataclass(frozen=True)
class BundleResult:
    """Outcome of assembling an app bundle."""

    status: BundleResultStatus
    bundle_path: Path | None = None
    info_plist_path: Path | None = None
    executable_path: Path | None = None
    resource_count: int = 0
    diagnostics: tuple[BuildDiagnostic, ...] = ()
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.status == "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "bundle_path": str(self.bundle_path) if self.bundle_path is not None else None,
            "info_plist_path": (
                str(self.info_plist_path) if self.info_plist_path is not None else None
            ),
            "executable_path": (
                str(self.executable_path) if self.executable_path is not None else None
            ),
            "resource_count": self.resource_count,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
            "error": self.error,
        }
