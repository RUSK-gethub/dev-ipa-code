"""Immutable models for IPA packaging."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypeAlias

from dsap.build.models import BuildDiagnostic
from dsap.validator.models import IpaValidationResult

IpaPlanStatus: TypeAlias = Literal["ready", "blocked"]
IpaResultStatus: TypeAlias = Literal["ok", "failed"]


@dataclass(frozen=True)
class IpaPlan:
    """A validated plan for packaging an app bundle as an unsigned IPA."""

    status: IpaPlanStatus
    bundle_path: Path
    output_path: Path
    app_name: str
    executable_name: str | None = None
    bundle_id: str | None = None
    version: str | None = None
    minimum_ios_version: str | None = None
    diagnostics: tuple[BuildDiagnostic, ...] = ()

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "bundle_path": str(self.bundle_path),
            "output_path": str(self.output_path),
            "app_name": self.app_name,
            "executable_name": self.executable_name,
            "bundle_id": self.bundle_id,
            "version": self.version,
            "minimum_ios_version": self.minimum_ios_version,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


@dataclass(frozen=True)
class IpaResult:
    """Outcome of creating and structurally validating an unsigned IPA."""

    status: IpaResultStatus
    ipa_path: Path | None = None
    size: int = 0
    sha256: str | None = None
    entry_count: int = 0
    validation: IpaValidationResult | None = None
    diagnostics: tuple[BuildDiagnostic, ...] = ()
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.status == "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "ipa_path": str(self.ipa_path) if self.ipa_path is not None else None,
            "size": self.size,
            "sha256": self.sha256,
            "entry_count": self.entry_count,
            "validation": (self.validation.to_dict() if self.validation is not None else None),
            "diagnostics": [item.to_dict() for item in self.diagnostics],
            "error": self.error,
        }
