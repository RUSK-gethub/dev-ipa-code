"""Project Analyzer: configuration, target, and source discovery."""

from __future__ import annotations

import os
from pathlib import Path

from dsap.build.languages import classify_source
from dsap.build.models import (
    BuildDiagnostic,
    ProjectAnalysis,
    SourceFile,
)
from dsap.build.target import (
    BuildConfiguration,
    BuildTarget,
    resolve_configuration,
    resolve_target,
)
from dsap.config import LoadedProject
from dsap.core.fs import is_reparse_point

_EXCLUDED_DIR_NAMES = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        ".idea",
        ".vscode",
    }
)


def _excluded_roots(project: LoadedProject) -> frozenset[Path]:
    root = project.root
    candidates = (
        root / "build",
        root / project.config.build.output,
        root / project.config.resources.directory,
    )
    return frozenset(candidate.resolve() for candidate in candidates)


def discover_sources(
    project: LoadedProject,
) -> tuple[tuple[SourceFile, ...], tuple[SourceFile, ...], tuple[BuildDiagnostic, ...]]:
    """Walk the project and inventory source and header files.

    VCS metadata, virtual environments, caches, the configured output
    directory, ``build/``, and the resource directory are excluded. Reparse
    points are not followed.
    """

    root = project.root
    excluded = _excluded_roots(project)
    diagnostics: list[BuildDiagnostic] = []
    sources: list[SourceFile] = []
    headers: list[SourceFile] = []

    def on_error(error: OSError) -> None:
        target = error.filename or str(root)
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.source-scan-error",
                message=f"Could not scan {target}: {error.strerror or error}",
                hint="Check directory permissions and try again.",
                stage="analyze",
            )
        )

    for current_dir, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current_dir)
        kept_dirs: list[str] = []
        for name in sorted(dirnames):
            if name.startswith(".") or name in _EXCLUDED_DIR_NAMES:
                continue
            candidate = current_path / name
            if is_reparse_point(candidate):
                continue
            if candidate.resolve() in excluded:
                continue
            kept_dirs.append(name)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            candidate = current_path / filename
            language, kind = classify_source(candidate.suffix)
            if kind is None:
                continue
            if is_reparse_point(candidate):
                diagnostics.append(
                    BuildDiagnostic(
                        severity="warning",
                        code="build.source-link-skipped",
                        message=f"Skipped source link or junction: {candidate}",
                        hint="Place real source files inside the project instead.",
                        stage="analyze",
                    )
                )
                continue

            relative = candidate.relative_to(root)
            source = SourceFile(
                path=candidate,
                relative_path=relative,
                language=language,
                kind=kind,
            )
            if kind == "source":
                sources.append(source)
            else:
                headers.append(source)

    sources.sort(key=lambda item: item.relative_path.as_posix().lower())
    headers.sort(key=lambda item: item.relative_path.as_posix().lower())

    if not sources:
        diagnostics.append(
            BuildDiagnostic(
                severity="error",
                code="build.no-sources",
                message="No supported source files were found in the project.",
                hint=(
                    "Add Swift, C, C++, Objective-C, or Rust sources under the "
                    "project directory. The default scaffold uses Sources/."
                ),
                stage="analyze",
            )
        )

    return tuple(sources), tuple(headers), tuple(diagnostics)


def analyze_project(
    project: LoadedProject,
    *,
    target_override: str | None = None,
    configuration_override: str | None = None,
) -> ProjectAnalysis:
    """Run the Project Analyzer stage."""

    target: BuildTarget = resolve_target(project.config, target_override)
    configuration: BuildConfiguration = resolve_configuration(
        project.config, configuration_override
    )
    sources, headers, diagnostics = discover_sources(project)

    return ProjectAnalysis(
        project=project,
        target=target,
        configuration=configuration,
        sources=sources,
        headers=headers,
        diagnostics=diagnostics,
    )
