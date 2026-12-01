"""Build pipeline orchestration for Phase 2 analysis stages."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, TypeAlias

from dsap.build.analyzer import analyze_project
from dsap.build.dependencies import resolve_dependencies
from dsap.build.dispatcher import CompilerDispatcher
from dsap.build.languages import detect_languages
from dsap.build.models import (
    BuildDiagnostic,
    DependencyCheck,
    DispatchPlan,
    LanguageDetection,
    ProjectAnalysis,
    ResolvedDependencies,
)
from dsap.compilers import CompilerAdapter, get_adapters
from dsap.config import LoadedProject
from dsap.core.errors import NotImplementedFeatureError
from dsap.sdk import AppleToolchainStatus

StageStatus: TypeAlias = Literal["ok", "warning", "error", "skipped", "not-implemented"]
BuildMode: TypeAlias = Literal["analyze", "build"]
BuildOutcome: TypeAlias = Literal[
    "analysis-complete", "blocked", "not-implemented", "build-complete"
]


@dataclass(frozen=True)
class StageResult:
    name: str
    status: StageStatus
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"name": self.name, "status": self.status, "message": self.message}


@dataclass(frozen=True)
class BuildRun:
    """Complete Phase 2 build analysis and dispatch report."""

    mode: BuildMode
    analysis: ProjectAnalysis
    detection: LanguageDetection
    dependencies: ResolvedDependencies
    plans: tuple[DispatchPlan, ...]
    stages: tuple[StageResult, ...]
    diagnostics: tuple[BuildDiagnostic, ...]
    generated_at: str

    @property
    def errors(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def warnings(self) -> tuple[BuildDiagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "warning")

    @property
    def blockers(self) -> tuple[DependencyCheck, ...]:
        return self.dependencies.blockers

    @property
    def outcome(self) -> BuildOutcome:
        if self.errors:
            return "blocked"
        if self.mode == "analyze":
            return "analysis-complete"
        compile_stage = next(
            (stage for stage in self.stages if stage.name == "compile"),
            None,
        )
        if compile_stage is not None and compile_stage.status == "not-implemented":
            return "not-implemented"
        return "build-complete"

    def to_dict(self) -> dict[str, Any]:
        payload = self.analysis.to_dict()
        payload.update(
            {
                "mode": self.mode,
                "outcome": self.outcome,
                "generated_at": self.generated_at,
                "languages": [usage.to_dict() for usage in self.detection.languages],
                "dependencies": self.dependencies.to_dict(),
                "dispatch_plan": [plan.to_dict() for plan in self.plans],
                "stages": [stage.to_dict() for stage in self.stages],
                "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
                "summary": {
                    "errors": len(self.errors),
                    "warnings": len(self.warnings),
                    "blockers": len(self.blockers),
                },
            }
        )
        return payload


def _status_for(
    diagnostics: Sequence[BuildDiagnostic],
    *,
    default: StageStatus = "ok",
) -> StageStatus:
    if any(item.severity == "error" for item in diagnostics):
        return "error"
    if any(item.severity == "warning" for item in diagnostics):
        return "warning"
    return default


class BuildPipeline:
    """Run analyzer, detector, resolver, and dispatcher stages in order."""

    def __init__(
        self,
        project: LoadedProject,
        *,
        target_override: str | None = None,
        configuration_override: str | None = None,
        adapters: Sequence[CompilerAdapter] | None = None,
        sdk_status: AppleToolchainStatus | None = None,
    ) -> None:
        self.project = project
        self.target_override = target_override
        self.configuration_override = configuration_override
        self._adapters = tuple(adapters) if adapters is not None else get_adapters()
        self._sdk_status = sdk_status

    def run(self, *, analyze_only: bool) -> BuildRun:
        analysis = analyze_project(
            self.project,
            target_override=self.target_override,
            configuration_override=self.configuration_override,
        )
        stages: list[StageResult] = [
            StageResult(
                name="analyze",
                status=_status_for(analysis.diagnostics),
                message=(
                    f"{len(analysis.sources)} source file(s), "
                    f"{len(analysis.headers)} header(s); "
                    f"target iOS {analysis.target.version}, "
                    f"{analysis.configuration}"
                ),
            )
        ]

        detection = detect_languages(analysis, self._adapters)
        stages.append(
            StageResult(
                name="detect",
                status=_status_for(detection.diagnostics),
                message=f"{len(detection.languages)} language(s) detected",
            )
        )

        dependencies = resolve_dependencies(
            analysis,
            detection,
            self._adapters,
            sdk_status=self._sdk_status,
        )
        stages.append(
            StageResult(
                name="resolve",
                status=_status_for(dependencies.diagnostics),
                message=(
                    f"{len(dependencies.checks)} dependency check(s), "
                    f"{len(dependencies.blockers)} blocker(s)"
                ),
            )
        )

        dispatcher = CompilerDispatcher(analysis, detection)
        plans = dispatcher.plan()
        ready = sum(1 for plan in plans if plan.status == "ready")
        dispatch_status: StageStatus = "ok" if ready == len(plans) else "warning"
        stages.append(
            StageResult(
                name="dispatch",
                status=dispatch_status,
                message=f"{len(plans)} dispatch plan(s), {ready} ready for compiler execution",
            )
        )

        diagnostics: list[BuildDiagnostic] = [
            *analysis.diagnostics,
            *detection.diagnostics,
            *dependencies.diagnostics,
        ]

        if analyze_only:
            stages.append(
                StageResult(
                    name="compile",
                    status="skipped",
                    message="Analysis mode; compiler execution was not requested.",
                )
            )
        elif any(item.severity == "error" for item in diagnostics):
            stages.append(
                StageResult(
                    name="compile",
                    status="skipped",
                    message="Blocked by analysis errors; compiler execution was not attempted.",
                )
            )
        else:
            try:
                dispatcher.execute(plans)
            except NotImplementedFeatureError as exc:
                stages.append(
                    StageResult(
                        name="compile",
                        status="not-implemented",
                        message=exc.message,
                    )
                )
                diagnostics.append(
                    BuildDiagnostic(
                        severity="info",
                        code="build.execution-not-implemented",
                        message=exc.message,
                        hint=exc.hint,
                        stage="compile",
                    )
                )

        return BuildRun(
            mode="analyze" if analyze_only else "build",
            analysis=analysis,
            detection=detection,
            dependencies=dependencies,
            plans=plans,
            stages=tuple(stages),
            diagnostics=tuple(diagnostics),
            generated_at=datetime.now(UTC).isoformat(),
        )
