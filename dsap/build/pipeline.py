"""Build pipeline orchestration from analysis through object compilation."""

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
    CompilationResult,
    DependencyCheck,
    DispatchPlan,
    LanguageDetection,
    ProjectAnalysis,
    ResolvedDependencies,
)
from dsap.compilers import CompilerAdapter, get_adapters
from dsap.config import LoadedProject
from dsap.sdk import AppleToolchainStatus, detect_apple_toolchain

StageStatus: TypeAlias = Literal["ok", "warning", "error", "skipped", "not-implemented"]
BuildMode: TypeAlias = Literal["analyze", "build"]
BuildOutcome: TypeAlias = Literal[
    "analysis-complete", "blocked", "not-implemented", "compile-complete", "build-complete"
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
    """Complete build analysis, dispatch, and object-compilation report."""

    mode: BuildMode
    analysis: ProjectAnalysis
    detection: LanguageDetection
    dependencies: ResolvedDependencies
    plans: tuple[DispatchPlan, ...]
    stages: tuple[StageResult, ...]
    diagnostics: tuple[BuildDiagnostic, ...]
    generated_at: str
    compilations: tuple[CompilationResult, ...] = ()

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
    def object_count(self) -> int:
        return sum(len(result.output_files) for result in self.compilations)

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
        if compile_stage is None:
            return "not-implemented"
        if compile_stage.status == "not-implemented":
            return "not-implemented"
        if compile_stage.status == "ok":
            link_stage = next(
                (stage for stage in self.stages if stage.name == "link"),
                None,
            )
            if link_stage is not None and link_stage.status == "not-implemented":
                return "compile-complete"
            return "build-complete"
        return "blocked"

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
                "compilation": [result.to_dict() for result in self.compilations],
                "stages": [stage.to_dict() for stage in self.stages],
                "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
                "summary": {
                    "errors": len(self.errors),
                    "warnings": len(self.warnings),
                    "blockers": len(self.blockers),
                    "objects": self.object_count,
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


def _output_tail(value: str, *, limit: int = 1200) -> str:
    stripped = value.strip()
    if len(stripped) <= limit:
        return stripped
    return "..." + stripped[-limit:]


class BuildPipeline:
    """Run analysis, planning, preflight, and compile-only execution in order."""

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

    def _compile_diagnostics(
        self,
        compilations: Sequence[CompilationResult],
    ) -> list[BuildDiagnostic]:
        diagnostics: list[BuildDiagnostic] = []
        adapter_by_id = {adapter.adapter_id: adapter for adapter in self._adapters}
        for result in compilations:
            if result.status == "ok":
                continue
            detail = result.error or "Compiler execution did not complete."
            if result.stderr:
                detail = f"{detail} {_output_tail(result.stderr)}"
            adapter = adapter_by_id.get(result.adapter_id or "")
            hint = adapter.help_hint if adapter is not None else None
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="build.compile-failed",
                    message=f"{result.language} compilation failed: {detail}",
                    hint=(
                        hint
                        or "Review the compiler output, SDK configuration, and source "
                        "code. Linking is not attempted until compilation succeeds."
                    ),
                    stage="compile",
                )
            )
        return diagnostics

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

        sdk = self._sdk_status if self._sdk_status is not None else detect_apple_toolchain()
        dependencies = resolve_dependencies(
            analysis,
            detection,
            self._adapters,
            sdk_status=sdk,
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

        dispatcher = CompilerDispatcher(
            analysis,
            detection,
            adapters=self._adapters,
            sdk_status=sdk,
        )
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
        compilations: tuple[CompilationResult, ...] = ()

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
        elif dependencies.blockers:
            labels = ", ".join(check.label for check in dependencies.blockers)
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="build.dependencies-blocked",
                    message=f"Required build dependencies are missing: {labels}.",
                    hint=(
                        "Compiler execution was not attempted. Run 'dsap build --analyze' "
                        "for the full dependency and dispatch report."
                    ),
                    stage="compile",
                )
            )
            stages.append(
                StageResult(
                    name="compile",
                    status="skipped",
                    message="Blocked by missing compiler or SDK dependencies.",
                )
            )
        else:
            compilations = dispatcher.execute(plans)
            compile_diagnostics = self._compile_diagnostics(compilations)
            diagnostics.extend(compile_diagnostics)
            if compilations and not compile_diagnostics:
                stages.append(
                    StageResult(
                        name="compile",
                        status="ok",
                        message=(
                            f"Compiled {sum(len(result.output_files) for result in compilations)} "
                            f"object file(s) from {len(analysis.sources)} source file(s)."
                        ),
                    )
                )
                stages.append(
                    StageResult(
                        name="link",
                        status="not-implemented",
                        message=(
                            "Object compilation succeeded; linking, app-bundle assembly, "
                            "packaging, and signing are not implemented."
                        ),
                    )
                )
                diagnostics.append(
                    BuildDiagnostic(
                        severity="info",
                        code="build.link-not-implemented",
                        message=(
                            "Object files were produced, but no executable or IPA was "
                            "created. Linking begins in Phase 4."
                        ),
                        hint=(
                            "The build stopped after the compile stage by design. "
                            "Do not treat object files as a runnable iOS app."
                        ),
                        stage="link",
                    )
                )
            else:
                if not compilations:
                    diagnostics.append(
                        BuildDiagnostic(
                            severity="error",
                            code="build.no-compilation-results",
                            message="Compiler execution produced no result.",
                            hint="This is an internal inconsistency; report it as a bug.",
                            stage="compile",
                        )
                    )
                stages.append(
                    StageResult(
                        name="compile",
                        status="error",
                        message=f"{len(compile_diagnostics)} language compilation(s) failed.",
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
            compilations=compilations,
        )
