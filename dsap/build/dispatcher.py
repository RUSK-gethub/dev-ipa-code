"""Compiler Dispatcher: selection, planning, and object compilation."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from dsap.build.models import (
    CompilationResult,
    DispatchPlan,
    LanguageDetection,
    PlanStatus,
    ProjectAnalysis,
)
from dsap.compilers import CompileContext, CompilerAdapter, get_adapters
from dsap.compilers.toolchain import apple_target_triple, unique_directories
from dsap.core.errors import DsapError
from dsap.sdk import AppleToolchainStatus, StubToolchain, detect_apple_toolchain

_MAX_CAPTURE = 20_000


def _truncate(value: str) -> str:
    if len(value) <= _MAX_CAPTURE:
        return value
    return value[:_MAX_CAPTURE] + "\n[output truncated]"


class CompilerDispatcher:
    """Build dispatch plans and execute compile-only invocations."""

    def __init__(
        self,
        analysis: ProjectAnalysis,
        detection: LanguageDetection,
        *,
        adapters: Sequence[CompilerAdapter] | None = None,
        sdk_status: AppleToolchainStatus | None = None,
        stub_toolchain: StubToolchain | None = None,
    ) -> None:
        self.analysis = analysis
        self.detection = detection
        self._adapters = tuple(adapters) if adapters is not None else get_adapters()
        self._sdk_status = sdk_status
        self._stub_toolchain = stub_toolchain

    def plan(self) -> tuple[DispatchPlan, ...]:
        plans: list[DispatchPlan] = []
        adapter_by_id = {adapter.adapter_id: adapter for adapter in self._adapters}
        for usage in self.detection.languages:
            status: PlanStatus
            adapter = adapter_by_id.get(usage.adapter_id or "")
            compatibility = adapter.target_compatibility_issue() if adapter is not None else None
            if usage.adapter_id is None:
                status = "unsupported"
                note = "No compiler adapter is available; C# remains a future design item."
            elif compatibility is not None:
                status = "unsupported"
                note = f"Compiler driver cannot target iOS: {compatibility}"
            elif usage.executable is None:
                status = "missing-tool"
                note = "Compiler executable not found; compilation is impossible."
            else:
                status = "ready"
                note = (
                    "Compiler executable found; sources will be compiled to objects. "
                    "Linking and packaging remain later phases."
                )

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

    def _sdk(self) -> AppleToolchainStatus:
        if self._sdk_status is None:
            self._sdk_status = detect_apple_toolchain()
        return self._sdk_status

    def _include_directories(self) -> tuple[Path, ...]:
        root = self.analysis.project.root
        candidates = [root]
        candidates.extend(header.path.parent for header in self.analysis.headers)
        candidates.extend(source.path.parent for source in self.analysis.sources)
        return unique_directories(tuple(candidates))

    def execute(
        self,
        plans: Sequence[DispatchPlan] | None = None,
        *,
        on_plan: Callable[[DispatchPlan], None] | None = None,
    ) -> tuple[CompilationResult, ...]:
        """Run each ready plan, capturing commands, output, and object files."""

        selected = tuple(plans) if plans is not None else self.plan()
        adapters = {adapter.adapter_id: adapter for adapter in self._adapters}
        sdk = self._sdk()
        sdk_path = sdk.sdk_directory
        target_triple = apple_target_triple(self.analysis.target.version)
        include_directories = self._include_directories()
        results: list[CompilationResult] = []

        for plan in selected:
            if on_plan is not None:
                on_plan(plan)
            sources = tuple(
                source.path for source in self.analysis.sources if source.language == plan.language
            )
            base: dict[str, Any] = {
                "language": plan.language,
                "adapter_id": plan.adapter_id,
                "adapter_name": plan.adapter_name,
                "executable": plan.executable,
                "target_triple": target_triple,
                "source_count": len(sources),
            }

            if plan.status != "ready" or plan.adapter_id is None:
                results.append(
                    CompilationResult(
                        **base,
                        status="skipped",
                        error=plan.note,
                    )
                )
                continue

            adapter = adapters.get(plan.adapter_id)
            if adapter is None:
                results.append(
                    CompilationResult(
                        **base,
                        status="failed",
                        error=f"Adapter '{plan.adapter_id}' is not registered.",
                    )
                )
                continue
            if not sources:
                results.append(
                    CompilationResult(
                        **base,
                        status="skipped",
                        error="No source files matched the language plan.",
                    )
                )
                continue

            context = CompileContext(
                sources=sources,
                output_directory=(
                    self.analysis.project.root
                    / "build"
                    / "objects"
                    / self.analysis.configuration
                    / plan.language
                ),
                target=self.analysis.target.raw,
                configuration=self.analysis.configuration,
                project_root=self.analysis.project.root,
                project_name=self.analysis.project.config.project.name,
                target_triple=target_triple,
                sdk_path=sdk_path,
                include_directories=include_directories,
                stub_mode=self._stub_toolchain is not None and sdk_path is None,
                stub_include_path=(
                    self._stub_toolchain.include_directory
                    if self._stub_toolchain is not None and sdk_path is None
                    else None
                ),
            )

            try:
                result = adapter.compile(context)
            except DsapError as exc:
                results.append(
                    CompilationResult(
                        **base,
                        status="failed",
                        error=exc.message,
                    )
                )
                continue

            results.append(
                CompilationResult(
                    **base,
                    status="ok" if result.succeeded else "failed",
                    output_files=result.output_files,
                    commands=result.commands,
                    stdout=_truncate(result.stdout),
                    stderr=_truncate(result.stderr),
                    returncode=result.returncode,
                    duration_seconds=result.duration_seconds,
                    error=result.error,
                )
            )

        return tuple(results)
