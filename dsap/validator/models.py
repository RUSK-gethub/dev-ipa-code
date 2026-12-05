"""Immutable models for IPA structural validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypeAlias

from dsap.build.models import BuildDiagnostic

IpaValidationStatus: TypeAlias = Literal["valid", "invalid"]


@dataclass(frozen=True)
class IpaValidationResult:
    """Structural validation result for an IPA archive.

    This is deliberately not a signature or App Store validation.  The
    ``signature_verified`` field is always ``False`` because signature
    verification is not implemented.
    """

    status: IpaValidationStatus
    path: Path
    app_name: str | None = None
    executable_name: str | None = None
    bundle_id: str | None = None
    version: str | None = None
    minimum_ios_version: str | None = None
    entry_count: int = 0
    total_size: int = 0
    sha256: str | None = None
    diagnostics: tuple[BuildDiagnostic, ...] = ()
    signature_verified: bool = False

    @property
    def valid(self) -> bool:
        return self.status == "valid"

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "path": str(self.path),
            "app_name": self.app_name,
            "executable_name": self.executable_name,
            "bundle_id": self.bundle_id,
            "version": self.version,
            "minimum_ios_version": self.minimum_ios_version,
            "entry_count": self.entry_count,
            "total_size": self.total_size,
            "sha256": self.sha256,
            "signature_verified": self.signature_verified,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }
