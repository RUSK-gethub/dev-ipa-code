"""Framework and library dependency validation for the link stage.

Checks are intentionally conservative.  A declared framework or library is
reported as found only when a matching file or bundle exists in a configured
project-relative search path or in the detected iPhoneOS SDK.
"""

from __future__ import annotations

from pathlib import Path

from dsap.build.models import BuildDiagnostic
from dsap.config import LinkerSection
from dsap.linker.models import LinkDependency

_LIBRARY_SUFFIXES = (".tbd", ".dylib", ".a")


def _search_paths(
    project_root: Path,
    values: list[str],
    *,
    kind: str,
) -> tuple[list[Path], list[LinkDependency], list[BuildDiagnostic]]:
    paths: list[Path] = []
    checks: list[LinkDependency] = []
    diagnostics: list[BuildDiagnostic] = []
    for value in values:
        path = project_root / value
        exists = path.is_dir()
        paths.append(path)
        checks.append(
            LinkDependency(
                key=f"{kind}-path.{value}",
                label=f"{kind} search path",
                kind="search-path",
                required=True,
                found=exists,
                detail=str(path) if exists else f"missing: {path}",
            )
        )
        if not exists:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code=f"link.{kind}-search-path-missing",
                    message=f"Configured {kind} search path does not exist: {path}",
                    hint="Create the directory or correct dsap.toml.",
                    stage="link",
                )
            )
    return paths, checks, diagnostics


def _find_framework(name: str, search_paths: list[Path], sdk_path: Path | None) -> Path | None:
    for root in search_paths:
        candidate = root / f"{name}.framework"
        if candidate.is_dir():
            return candidate
    if sdk_path is not None:
        candidate = sdk_path / "System" / "Library" / "Frameworks" / f"{name}.framework"
        if candidate.is_dir():
            return candidate
    return None


def _find_library(name: str, search_paths: list[Path], sdk_path: Path | None) -> Path | None:
    roots = list(search_paths)
    if sdk_path is not None:
        roots.append(sdk_path / "usr" / "lib")
    for root in roots:
        for suffix in _LIBRARY_SUFFIXES:
            candidate = root / f"lib{name}{suffix}"
            if candidate.is_file():
                return candidate
    return None


def resolve_link_dependencies(
    project_root: Path,
    config: LinkerSection,
    *,
    sdk_path: Path | None,
) -> tuple[tuple[LinkDependency, ...], tuple[BuildDiagnostic, ...]]:
    """Validate declared frameworks, libraries, and search paths."""

    framework_paths, framework_path_checks, framework_path_diagnostics = _search_paths(
        project_root,
        config.framework_search_paths,
        kind="framework",
    )
    library_paths, library_path_checks, library_path_diagnostics = _search_paths(
        project_root,
        config.library_search_paths,
        kind="library",
    )

    checks: list[LinkDependency] = [*framework_path_checks, *library_path_checks]
    diagnostics: list[BuildDiagnostic] = [
        *framework_path_diagnostics,
        *library_path_diagnostics,
    ]

    for framework in config.frameworks:
        found_path = _find_framework(framework, framework_paths, sdk_path)
        found = found_path is not None
        checks.append(
            LinkDependency(
                key=f"framework.{framework}",
                label=f"Framework {framework}",
                kind="framework",
                required=True,
                found=found,
                detail=(
                    str(found_path)
                    if found_path is not None
                    else (
                        "not found in configured search paths or the iPhoneOS SDK"
                        if sdk_path is not None
                        else "cannot verify without an iPhoneOS SDK"
                    )
                ),
            )
        )
        if not found:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error" if sdk_path is not None else "warning",
                    code="link.framework-missing",
                    message=(
                        f"Declared framework '{framework}' was not found."
                        if sdk_path is not None
                        else f"Declared framework '{framework}' cannot be verified without an SDK."
                    ),
                    hint=(
                        "Add the framework to linker.frameworks only if it exists in the "
                        "selected iPhoneOS SDK or a configured framework search path."
                    ),
                    stage="link",
                )
            )

    for library in config.libraries:
        found_path = _find_library(library, library_paths, sdk_path)
        found = found_path is not None
        checks.append(
            LinkDependency(
                key=f"library.{library}",
                label=f"Library {library}",
                kind="library",
                required=True,
                found=found,
                detail=(
                    str(found_path)
                    if found_path is not None
                    else (
                        f"not found as lib{library}.tbd, .dylib, or .a"
                        if sdk_path is not None
                        else "cannot verify without an iPhoneOS SDK"
                    )
                ),
            )
        )
        if not found:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error" if sdk_path is not None else "warning",
                    code="link.library-missing",
                    message=(
                        f"Declared library '{library}' was not found."
                        if sdk_path is not None
                        else f"Declared library '{library}' cannot be verified without an SDK."
                    ),
                    hint=(
                        f"Add the library to linker.libraries only if lib{library}.tbd, "
                        ".dylib, or .a exists in the SDK or a configured search path."
                    ),
                    stage="link",
                )
            )

    return tuple(checks), tuple(diagnostics)
