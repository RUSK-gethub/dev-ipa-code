"""Compiler Dispatcher: selection, dispatch planning, and execution boundary."""

from __future__ import annotations

from collections.abc import Sequence
from typing import NoReturn

from dsap.build.models import (
    DispatchPlan,
    LanguageDetection,
    PlanStatus,
    ProjectAnalysis,
)
from dsap.core.errors import NotImplementedFeatureError


class CompilerDispatcher:
    """Build a dispatch plan and gate compiler execution.

    Phase 2 implements adapter selection and plan generation. Phase 3 owns
    compiler argument construction, execution, and log capture.
    """

    def __init__(self, analysis: ProjectAnalysis, detection: LanguageDetection) -> None:
        self.analysis = analysis
        self.detection = detection

    def plan(self) -> tuple[DispatchPlan, ...]:
        plans: list[DispatchPlan] = []
        for usage in self.detection.languages:
            status: PlanStatus
            if usage.adapter_id is None:
                status = "unsupported"
                note = "No compiler adapter is available in Phase 2."
            elif usage.executable is None:
                status = "missing-tool"
                note = "Compiler executable not found; execution is impossible."
            else:
                status = "ready"
                note = "Plan only; compiler execution is planned for Phase 3."

            plans.append(
                DispatchPlan(
                    language=usage.language,
                    adapter_id=usage.adapter_id,
                    adapter_name=usage.adapter_name,
                    executable=usage.executable,
                    source_count=usage.file_count,
                    status=status,
                    note=note,
                )
            )
        return tuple(plans)

    def execute(self, plans: Sequence[DispatchPlan] | None = None) -> NoReturn:
        """Refuse to execute until Phase 3 implements compiler invocation."""

        selected = tuple(plans) if plans is not None else self.plan()
        ready = sum(1 for plan in selected if plan.status == "ready")
        raise NotImplementedFeatureError(
            (
                "Compiler execution is not implemented in v0.2.0 (Phase 2). "
                f"{ready} dispatch plan(s) are ready for Phase 3."
            ),
            hint=(
                "Use 'dsap build --analyze' to inspect source, language, dependency, "
                "and dispatch diagnostics. See docs/build-system.md and docs/roadmap.md."
            ),
        )
