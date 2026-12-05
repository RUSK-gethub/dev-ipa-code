"""Object File Collector: gather and sanity-check compiler outputs."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from dsap.build.models import BuildDiagnostic, CompilationResult
from dsap.linker.models import ObjectCollection, ObjectFile


class ObjectFileCollector:
    """Collect object files from successful compilation results.

    The collector never trusts a compiler result blindly.  It checks that each
    path exists, is non-empty, has an object-file suffix, stays inside the
    project, and is not a duplicate.
    """

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root.resolve()

    def collect(self, compilations: Sequence[CompilationResult]) -> ObjectCollection:
        diagnostics: list[BuildDiagnostic] = []
        objects: list[ObjectFile] = []
        seen: set[str] = set()

        for result in compilations:
            if result.status != "ok":
                continue
            for reported_path in result.output_files:
                path = (
                    reported_path
                    if reported_path.is_absolute()
                    else self.project_root / reported_path
                )
                self._inspect(path, result.language, seen, objects, diagnostics)

        if not objects and not diagnostics:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="link.no-objects",
                    message="No usable object files were collected for linking.",
                    hint=(
                        "Compile at least one source successfully before linking. "
                        "Object files must exist, be non-empty, and use the .o suffix."
                    ),
                    stage="link",
                )
            )

        return ObjectCollection(objects=tuple(objects), diagnostics=tuple(diagnostics))

    def _inspect(
        self,
        path: Path,
        language: str,
        seen: set[str],
        objects: list[ObjectFile],
        diagnostics: list[BuildDiagnostic],
    ) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path.absolute()

        if not resolved.is_relative_to(self.project_root):
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="link.object-outside-project",
                    message=f"Object file is outside the project: {path}",
                    hint="Only compiler outputs inside the project build directory are linked.",
                    stage="link",
                )
            )
            return

        key = str(resolved).casefold()
        if key in seen:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="link.object-duplicate",
                    message=f"Object file was reported more than once: {path}",
                    hint="Each source must produce exactly one distinct object file.",
                    stage="link",
                )
            )
            return
        seen.add(key)

        if resolved.suffix.lower() != ".o":
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="link.object-extension",
                    message=f"Object file does not use the .o suffix: {path}",
                    hint="Compile sources to object files before linking.",
                    stage="link",
                )
            )
            return

        try:
            size = resolved.stat().st_size
        except OSError:
            size = 0
        if not resolved.is_file():
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="link.object-missing",
                    message=f"Object file is missing: {path}",
                    hint="Recompile the source before linking.",
                    stage="link",
                )
            )
            return
        if size <= 0:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="link.object-empty",
                    message=f"Object file is empty: {path}",
                    hint="A zero-byte object cannot be linked. Recompile the source.",
                    stage="link",
                )
            )
            return

        try:
            relative = resolved.relative_to(self.project_root)
        except ValueError:
            relative = Path(resolved.name)
        objects.append(
            ObjectFile(
                path=resolved,
                language=language,
                relative_path=relative,
                size=size,
            )
        )
