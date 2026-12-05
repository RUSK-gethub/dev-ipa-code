"""Bundle resource planning and safe copying."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dsap import __version__
from dsap.build.models import BuildDiagnostic
from dsap.core.fs import is_reparse_point

_IGNORED_FILE_NAMES = frozenset({".gitkeep", ".DS_Store"})
_RESERVED_FILE_NAMES = frozenset({"info.plist"})


@dataclass(frozen=True)
class ResourceEntry:
    source: Path
    destination: Path
    size: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": str(self.source),
            "destination": self.destination.as_posix(),
            "size": self.size,
        }


@dataclass(frozen=True)
class ResourcePlan:
    source_directory: Path | None
    entries: tuple[ResourceEntry, ...]
    diagnostics: tuple[BuildDiagnostic, ...]

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def file_count(self) -> int:
        return len(self.entries)

    @property
    def total_size(self) -> int:
        return sum(item.size for item in self.entries)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_directory": (
                str(self.source_directory) if self.source_directory is not None else None
            ),
            "file_count": self.file_count,
            "total_size": self.total_size,
            "entries": [item.to_dict() for item in self.entries],
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


def plan_resources(source_directory: Path) -> ResourcePlan:
    """Inventory resources without copying anything.

    Reparse points are skipped.  ``Info.plist`` is reserved for the generated
    file and is rejected rather than silently overwritten.
    """

    if not source_directory.is_dir():
        return ResourcePlan(
            source_directory=None,
            entries=(),
            diagnostics=(
                BuildDiagnostic(
                    severity="warning",
                    code="bundle.resources-missing",
                    message=f"Resource directory not found: {source_directory}",
                    hint="Create the directory or update resources.directory in dsap.toml.",
                    stage="bundle",
                ),
            ),
        )

    entries: list[ResourceEntry] = []
    diagnostics: list[BuildDiagnostic] = []
    seen: dict[str, Path] = {}

    def on_error(error: OSError) -> None:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="bundle.resource-scan-error",
                message=f"Could not scan {error.filename or source_directory}: {error}",
                hint="Check directory permissions and retry.",
                stage="bundle",
            )
        )

    for current_dir, dirnames, filenames in os.walk(
        source_directory, topdown=True, followlinks=False, onerror=on_error
    ):
        current_path = Path(current_dir)
        kept_dirs: list[str] = []
        for name in sorted(dirnames):
            candidate = current_path / name
            if is_reparse_point(candidate):
                diagnostics.append(
                    BuildDiagnostic(
                        severity="warning",
                        code="bundle.resource-link-skipped",
                        message=f"Skipped resource directory link or junction: {candidate}",
                        hint="Place real resource directories inside the project.",
                        stage="bundle",
                    )
                )
                continue
            kept_dirs.append(name)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            if filename in _IGNORED_FILE_NAMES:
                continue
            source = current_path / filename
            if filename.casefold() in _RESERVED_FILE_NAMES:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.resource-reserved-name",
                        message=f"Resource file conflicts with generated Info.plist: {source}",
                        hint=(
                            f"Info.plist is generated from dsap.toml in v{__version__}. "
                            "Remove the resource copy or rename it."
                        ),
                        stage="bundle",
                    )
                )
                continue
            if is_reparse_point(source):
                diagnostics.append(
                    BuildDiagnostic(
                        severity="warning",
                        code="bundle.resource-link-skipped",
                        message=f"Skipped resource link or junction: {source}",
                        hint="Place a real file inside the resource directory.",
                        stage="bundle",
                    )
                )
                continue

            try:
                relative = source.relative_to(source_directory)
                size = source.stat().st_size
            except OSError as exc:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.resource-unreadable",
                        message=f"Could not read resource {source}: {exc}",
                        hint="Check the file permissions and retry.",
                        stage="bundle",
                    )
                )
                continue

            key = relative.as_posix().casefold()
            previous = seen.get(key)
            if previous is not None:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.resource-collision",
                        message=(
                            f"Resource destination collides with another file: "
                            f"{previous} and {source}"
                        ),
                        hint=(
                            "Windows paths are case-insensitive. Rename one of the "
                            "resources so their relative paths differ."
                        ),
                        stage="bundle",
                    )
                )
                continue
            seen[key] = source
            entries.append(ResourceEntry(source=source, destination=relative, size=size))

    entries.sort(key=lambda item: item.destination.as_posix().casefold())
    return ResourcePlan(
        source_directory=source_directory,
        entries=tuple(entries),
        diagnostics=tuple(diagnostics),
    )


def copy_resources(plan: ResourcePlan, bundle_directory: Path) -> tuple[BuildDiagnostic, ...]:
    """Copy a resource plan into an assembled bundle and verify each file."""

    diagnostics: list[BuildDiagnostic] = []
    bundle_root = bundle_directory.resolve()
    for entry in plan.entries:
        destination = bundle_directory / entry.destination
        try:
            resolved_destination = destination.resolve()
        except OSError:
            resolved_destination = destination.absolute()
        if not resolved_destination.is_relative_to(bundle_root):
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="bundle.resource-escape",
                    message=f"Resource destination escapes the app bundle: {entry.destination}",
                    hint="Resource paths must remain relative to resources.directory.",
                    stage="bundle",
                )
            )
            continue
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry.source, destination)
            copied_size = destination.stat().st_size
        except OSError as exc:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="bundle.resource-copy-failed",
                    message=f"Could not copy resource {entry.source}: {exc}",
                    hint="Check free disk space and file permissions.",
                    stage="bundle",
                )
            )
            continue
        if copied_size != entry.size:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="bundle.resource-size-mismatch",
                    message=(
                        f"Copied resource has an unexpected size: {destination} "
                        f"({copied_size} bytes, expected {entry.size})."
                    ),
                    hint="The source file may have changed during the build. Retry.",
                    stage="bundle",
                )
            )
    return tuple(diagnostics)
