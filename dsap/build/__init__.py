"""Phase 2 core build-system foundation.

The package implements project analysis, language detection, dependency
resolution, dispatch planning, and structured diagnostics. Compiler execution,
linking, packaging, and signing remain unimplemented and are never reported as
working.
"""

from __future__ import annotations

from dsap.build.analyzer import analyze_project, discover_sources
from dsap.build.dependencies import resolve_dependencies
from dsap.build.dispatcher import CompilerDispatcher
from dsap.build.languages import (
    HEADER_EXTENSIONS,
    LANGUAGE_ORDER,
    SOURCE_EXTENSIONS,
    classify_source,
    detect_languages,
    select_adapter,
)
from dsap.build.models import (
    BuildDiagnostic,
    DependencyCheck,
    DispatchPlan,
    LanguageDetection,
    LanguageUsage,
    ProjectAnalysis,
    ResolvedDependencies,
    SourceFile,
)
from dsap.build.pipeline import BuildPipeline, BuildRun, StageResult
from dsap.build.target import (
    MINIMUM_IOS_VERSION,
    BuildConfiguration,
    BuildTarget,
    format_version,
    parse_target,
    resolve_configuration,
    resolve_target,
    version_tuple,
)

__all__ = [
    "HEADER_EXTENSIONS",
    "LANGUAGE_ORDER",
    "MINIMUM_IOS_VERSION",
    "SOURCE_EXTENSIONS",
    "BuildConfiguration",
    "BuildDiagnostic",
    "BuildPipeline",
    "BuildRun",
    "BuildTarget",
    "CompilerDispatcher",
    "DependencyCheck",
    "DispatchPlan",
    "LanguageDetection",
    "LanguageUsage",
    "ProjectAnalysis",
    "ResolvedDependencies",
    "SourceFile",
    "StageResult",
    "analyze_project",
    "classify_source",
    "detect_languages",
    "discover_sources",
    "format_version",
    "parse_target",
    "resolve_configuration",
    "resolve_dependencies",
    "resolve_target",
    "select_adapter",
    "version_tuple",
]
