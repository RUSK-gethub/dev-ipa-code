"""Language detection and compiler adapter selection."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, TypeAlias

from dsap.build.models import (
    BuildDiagnostic,
    LanguageDetection,
    LanguageUsage,
    ProjectAnalysis,
    Severity,
)
from dsap.compilers import CompilerAdapter

SourceKind: TypeAlias = Literal["source", "header"]

SOURCE_EXTENSIONS: dict[str, str] = {
    ".swift": "swift",
    ".c": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".c++": "cpp",
    ".m": "objc",
    ".mm": "objc",
    ".rs": "rust",
    ".cs": "csharp",
}

HEADER_EXTENSIONS: frozenset[str] = frozenset({".h", ".hh", ".hpp", ".hxx", ".h++", ".pch"})

LANGUAGE_ORDER: tuple[str, ...] = ("swift", "c", "cpp", "objc", "rust", "csharp")


def classify_source(suffix: str) -> tuple[str | None, SourceKind | None]:
    """Map a file extension to a language and source kind."""

    lowered = suffix.lower()
    if lowered in SOURCE_EXTENSIONS:
        return SOURCE_EXTENSIONS[lowered], "source"
    if lowered in HEADER_EXTENSIONS:
        return None, "header"
    return None, None


def select_adapter(
    adapters: Sequence[CompilerAdapter],
    language: str,
) -> CompilerAdapter | None:
    """Select the best adapter for a language.

    Preference order: a detected executable, iOS readiness, announced
    priority, then a stable adapter id. No adapter is currently iOS-ready,
    so detection does not turn into a build claim.
    """

    candidates = [adapter for adapter in adapters if language in adapter.languages]
    if not candidates:
        return None

    priority_rank = {"high": 2, "medium": 1, "low": 0}

    def sort_key(adapter: CompilerAdapter) -> tuple[int, int, str]:
        detected = adapter.executable_path is not None
        priority = priority_rank.get(adapter.priority, 0)
        return (0 if detected else 1, -priority, adapter.adapter_id)

    return sorted(candidates, key=sort_key)[0]


def detect_languages(
    analysis: ProjectAnalysis,
    adapters: Sequence[CompilerAdapter],
) -> LanguageDetection:
    """Group sources by language and validate the configured language set."""

    counts: dict[str, int] = {}
    for source in analysis.sources:
        if source.language is None:
            continue
        counts[source.language] = counts.get(source.language, 0) + 1

    enabled = set(analysis.project.config.languages.enabled)
    strict = analysis.project.config.compiler.strict
    usages: list[LanguageUsage] = []
    diagnostics: list[BuildDiagnostic] = []

    for language in LANGUAGE_ORDER:
        count = counts.get(language, 0)
        if count == 0:
            continue

        adapter = select_adapter(adapters, language)
        executable = adapter.executable_path if adapter is not None else None
        usages.append(
            LanguageUsage(
                language=language,
                file_count=count,
                enabled=language in enabled,
                adapter_id=adapter.adapter_id if adapter is not None else None,
                adapter_name=adapter.display_name if adapter is not None else None,
                executable=str(executable) if executable is not None else None,
                detected=executable is not None,
            )
        )

        if adapter is None:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="build.language-unsupported",
                    message=(
                        f"Found {count} {language} source file(s), but no compiler "
                        f"adapter is available for '{language}'."
                    ),
                    hint=(
                        "Remove the unsupported sources or wait for a later phase. "
                        "C# support is a future design item."
                    ),
                    stage="detect",
                )
            )
        elif language not in enabled:
            severity: Severity = "error" if strict else "warning"
            diagnostics.append(
                BuildDiagnostic(
                    severity=severity,
                    code="build.language-not-enabled",
                    message=(
                        f"Found {count} {language} source file(s), but '{language}' "
                        "is not listed in languages.enabled."
                    ),
                    hint=(
                        f'Add "{language}" to languages.enabled in dsap.toml, or '
                        "remove the sources. Set compiler.strict = false to downgrade "
                        "this diagnostic to a warning."
                    ),
                    stage="detect",
                )
            )

    return LanguageDetection(languages=tuple(usages), diagnostics=tuple(diagnostics))
