"""Project diagnostics for the GUI Problems view.

This module reuses the tested Project Analyzer from :mod:`dsap.build` instead of
duplicating source discovery or validation.  The analyzer is project-level: it
does not compile code and its diagnostics do not carry file/line positions, so
the GUI presents them as project diagnostics rather than compiler errors.
"""

from __future__ import annotations

from dataclasses import dataclass

from dsap.build.analyzer import analyze_project
from dsap.build.models import BuildDiagnostic
from dsap.config import LoadedProject

_SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


@dataclass(frozen=True, slots=True)
class ProjectDiagnostics:
    """Result of running the shared Project Analyzer for the Problems view."""

    diagnostics: tuple[BuildDiagnostic, ...]
    source_count: int
    header_count: int

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def warnings(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "warning")

    @property
    def summary(self) -> str:
        return (
            f"{len(self.errors)} error(s), {len(self.warnings)} warning(s); "
            f"{self.source_count} source file(s), {self.header_count} header(s)."
        )


def collect_diagnostics(project: LoadedProject) -> ProjectDiagnostics:
    """Run the shared analyzer and return sorted diagnostics.

    Errors sort before warnings and informational messages; ties keep a stable
    order by code and message so the view does not jump between refreshes.
    """

    analysis = analyze_project(project)
    ordered = sorted(
        analysis.diagnostics,
        key=lambda item: (
            _SEVERITY_ORDER.get(item.severity, 3),
            item.code,
            item.message,
        ),
    )
    return ProjectDiagnostics(
        diagnostics=tuple(ordered),
        source_count=len(analysis.sources),
        header_count=len(analysis.headers),
    )


__all__ = ["ProjectDiagnostics", "collect_diagnostics"]
