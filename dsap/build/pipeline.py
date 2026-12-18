"""Build pipeline orchestration from analysis through unsigned IPA packaging."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Literal, TypeAlias

from dsap.build.analyzer import analyze_project
from dsap.build.dependencies import resolve_dependencies
from dsap.build.dispatcher import CompilerDispatcher
from dsap.build.languages import detect_languages
from dsap.build.log import BuildLog, BuildLogEntry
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
from dsap.sdk import (
    AppleToolchainStatus,
    BuildToolchainSelection,
    resolve_build_toolchain,
)

if TYPE_CHECKING:
    from dsap.bundle.models import BundlePlan, BundleResult
    from dsap.linker.adapter import LinkerAdapter
    from dsap.linker.models import LinkPlan, LinkResult
    from dsap.packager.models import IpaPlan, IpaResult

StageStatus: TypeAlias = Literal["ok", "warning", "error", "skipped", "not-implemented"]
BuildMode: TypeAlias = Literal["analyze", "build"]
BuildOutcome: TypeAlias = Literal[
    "analysis-complete",
    "blocked",
    "not-implemented",
    "compile-complete",
    "link-complete",
    "app-bundle-complete",
    "ipa-complete",
    "build-complete",
]


@dataclass(frozen=True)
class StageResult:
    name: str
    status: StageStatus
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"name": self.name, "status": self.status, "message": self.message}


BuildEventKind: TypeAlias = Literal["start", "status", "stage", "diagnostic", "finish"]


@dataclass(frozen=True, slots=True)
class BuildEvent:
    """A Qt-free progress event emitted while a build is running."""

    kind: BuildEventKind
    message: str
    stage: StageResult | None = None
    diagnostic: BuildDiagnostic | None = None
    log_entry: BuildLogEntry | None = None


BuildEventSink: TypeAlias = Callable[[BuildEvent], None]


@dataclass(frozen=True)
class BuildRun:
    """Complete build analysis, compilation, linking, bundling, and IPA report."""

    mode: BuildMode
    analysis: ProjectAnalysis
    detection: LanguageDetection
    dependencies: ResolvedDependencies
    plans: tuple[DispatchPlan, ...]
    stages: tuple[StageResult, ...]
    diagnostics: tuple[BuildDiagnostic, ...]
    generated_at: str
    compilations: tuple[CompilationResult, ...] = ()
    link_plan: LinkPlan | None = None
    link_result: LinkResult | None = None
    bundle_plan: BundlePlan | None = None
    bundle_result: BundleResult | None = None
    ipa_plan: IpaPlan | None = None
    ipa_result: IpaResult | None = None
    toolchain: BuildToolchainSelection | None = None
    build_log: BuildLog | None = None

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
        if compile_stage.status != "ok":
            return "blocked"

        link_stage = next(
            (stage for stage in self.stages if stage.name == "link"),
            None,
        )
        if link_stage is None:
            return "not-implemented"
        if link_stage.status in {"not-implemented", "skipped", "warning"}:
            return "compile-complete"
        if link_stage.status == "ok":
            if self.bundle_result is not None and self.bundle_result.succeeded:
                if self.ipa_result is not None and self.ipa_result.succeeded:
                    return "ipa-complete"
                return "app-bundle-complete"
            return "link-complete"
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
                "link_plan": self.link_plan.to_dict() if self.link_plan is not None else None,
                "link_result": (
                    self.link_result.to_dict() if self.link_result is not None else None
                ),
                "bundle_plan": (
                    self.bundle_plan.to_dict() if self.bundle_plan is not None else None
                ),
                "bundle_result": (
                    self.bundle_result.to_dict() if self.bundle_result is not None else None
                ),
                "ipa_plan": self.ipa_plan.to_dict() if self.ipa_plan is not None else None,
                "ipa_result": (self.ipa_result.to_dict() if self.ipa_result is not None else None),
                "toolchain": self.toolchain.to_dict() if self.toolchain is not None else None,
                "build_log": self.build_log.to_dict() if self.build_log is not None else None,
                "stages": [stage.to_dict() for stage in self.stages],
                "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
                "summary": {
                    "errors": len(self.errors),
                    "warnings": len(self.warnings),
                    "blockers": len(self.blockers),
                    "objects": self.object_count,
                    "linked": int(self.link_result is not None and self.link_result.succeeded),
                    "app_bundle": int(
                        self.bundle_result is not None and self.bundle_result.succeeded
                    ),
                    "ipa": int(self.ipa_result is not None and self.ipa_result.succeeded),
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


def _extend_unique(
    diagnostics: list[BuildDiagnostic],
    additions: Sequence[BuildDiagnostic],
) -> None:
    """Append diagnostics without repeating the bundle preflight messages."""

    existing = {(item.severity, item.code, item.message) for item in diagnostics}
    for item in additions:
        key = (item.severity, item.code, item.message)
        if key in existing:
            continue
        diagnostics.append(item)
        existing.add(key)


class BuildPipeline:
    """Run analysis, planning, compilation, linking, and bundle assembly in order."""

    def __init__(
        self,
        project: LoadedProject,
        *,
        target_override: str | None = None,
        configuration_override: str | None = None,
        adapters: Sequence[CompilerAdapter] | None = None,
        linker_adapters: Sequence[LinkerAdapter] | None = None,
        sdk_status: AppleToolchainStatus | None = None,
        event_sink: BuildEventSink | None = None,
    ) -> None:
        self.project = project
        self.target_override = target_override
        self.configuration_override = configuration_override
        self._adapters = tuple(adapters) if adapters is not None else get_adapters()
        self._linker_adapters = linker_adapters
        self._sdk_status = sdk_status
        self._event_sink = event_sink

    def _emit(
        self,
        kind: BuildEventKind,
        message: str,
        *,
        stage: StageResult | None = None,
        diagnostic: BuildDiagnostic | None = None,
        log_entry: BuildLogEntry | None = None,
    ) -> None:
        if self._event_sink is None:
            return
        self._event_sink(
            BuildEvent(
                kind=kind,
                message=message,
                stage=stage,
                diagnostic=diagnostic,
                log_entry=log_entry,
            )
        )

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
        from dsap.bundle import AppBundleBuilder
        from dsap.linker import LinkerManager
        from dsap.packager import IpaPackager

        mode_label = "build analysis" if analyze_only else "build"
        self._emit(
            "start",
            f"Starting {mode_label} for {self.project.config.project.name} at {self.project.root}",
        )
        self._emit("status", "Analyzing project sources...")
        analysis = analyze_project(
            self.project,
            target_override=self.target_override,
            configuration_override=self.configuration_override,
        )
        bundle_builder = AppBundleBuilder(analysis)
        bundle_plan: BundlePlan | None = bundle_builder.plan()
        bundle_result: BundleResult | None = None
        link_plan: LinkPlan | None = None
        link_result: LinkResult | None = None
        ipa_plan: IpaPlan | None = None
        ipa_result: IpaResult | None = None
        stages: list[StageResult] = []
        build_log = BuildLog()

        def record_stage(
            name: str,
            status: StageStatus,
            message: str,
            *,
            duration_seconds: float = 0.0,
            commands: tuple[tuple[str, ...], ...] = (),
            returncode: int | None = None,
            stdout: str = "",
            stderr: str = "",
            error: str | None = None,
        ) -> StageResult:
            stage = StageResult(name=name, status=status, message=message)
            stages.append(stage)
            entry = build_log.add(
                name=name,
                status=status,
                message=message,
                started=0.0,
                duration_seconds=duration_seconds,
                commands=commands,
                returncode=returncode,
                stdout=stdout,
                stderr=stderr,
                error=error,
            )
            self._emit(
                "stage",
                f"{stage.name}: {stage.status} - {stage.message}",
                stage=stage,
                log_entry=entry,
            )
            return stage

        self._emit("status", "Detecting LLVM and SDK toolchain...")
        toolchain_started = time.perf_counter()
        toolchain = resolve_build_toolchain(
            analysis.project.root,
            sdk_status=self._sdk_status,
            ios_version=analysis.target.version,
            allow_stub=self._sdk_status is None,
        )
        toolchain_duration = time.perf_counter() - toolchain_started
        record_stage(
            "environment",
            "ok" if toolchain.llvm.usable else "warning",
            toolchain.llvm.detail,
            duration_seconds=toolchain_duration,
        )
        record_stage(
            "sdk",
            "ok" if not toolchain.stub_mode else "warning",
            toolchain.reason,
            duration_seconds=toolchain_duration,
        )

        record_stage(
            "analyze",
            _status_for(analysis.diagnostics),
            (
                f"{len(analysis.sources)} source file(s), "
                f"{len(analysis.headers)} header(s); "
                f"target iOS {analysis.target.version}, "
                f"{analysis.configuration}"
            ),
        )

        self._emit("status", "Detecting source languages...")
        detection = detect_languages(analysis, self._adapters)
        record_stage(
            "detect",
            _status_for(detection.diagnostics),
            f"{len(detection.languages)} language(s) detected",
        )

        self._emit("status", "Resolving compiler, SDK, and project dependencies...")
        sdk = toolchain.sdk
        dependencies = resolve_dependencies(
            analysis,
            detection,
            self._adapters,
            sdk_status=sdk,
            stub_toolchain=toolchain.stub,
            llvm_detail=toolchain.llvm.detail,
        )
        record_stage(
            "resolve",
            _status_for(dependencies.diagnostics),
            (
                f"{len(dependencies.checks)} dependency check(s), "
                f"{len(dependencies.blockers)} blocker(s)"
            ),
        )

        self._emit("status", "Planning compiler dispatch...")
        dispatcher = CompilerDispatcher(
            analysis,
            detection,
            adapters=self._adapters,
            sdk_status=sdk,
            stub_toolchain=toolchain.stub,
        )
        plans = dispatcher.plan()
        ready = sum(1 for plan in plans if plan.status == "ready")
        dispatch_status: StageStatus = "ok" if ready == len(plans) else "warning"
        record_stage(
            "dispatch",
            dispatch_status,
            f"{len(plans)} dispatch plan(s), {ready} ready for compiler execution",
        )

        diagnostics: list[BuildDiagnostic] = [
            *analysis.diagnostics,
            *detection.diagnostics,
            *dependencies.diagnostics,
        ]
        if bundle_plan is not None:
            _extend_unique(diagnostics, bundle_plan.diagnostics)
        compilations: tuple[CompilationResult, ...] = ()

        if analyze_only:
            record_stage(
                "compile",
                "skipped",
                "Analysis mode; compiler execution was not requested.",
            )
        elif any(item.severity == "error" for item in diagnostics):
            record_stage(
                "compile",
                "skipped",
                "Blocked by analysis errors; compiler execution was not attempted.",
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
            record_stage(
                "compile",
                "skipped",
                "Blocked by missing compiler or SDK dependencies.",
            )
        else:
            self._emit("status", f"Compiling {len(plans)} language plan(s)...")
            compilations = dispatcher.execute(
                plans,
                on_plan=lambda plan: self._emit(
                    "status",
                    f"Compiling {plan.language}: {plan.source_count} source(s)"
                    + ("" if plan.status == "ready" else f" ({plan.status})"),
                ),
            )
            for compilation in compilations:
                self._emit(
                    "status",
                    f"Compilation {compilation.language}: {compilation.status}"
                    + (f" - {compilation.error}" if compilation.error else ""),
                )
            compile_diagnostics = self._compile_diagnostics(compilations)
            diagnostics.extend(compile_diagnostics)
            if compilations and not compile_diagnostics:
                record_stage(
                    "compile",
                    "ok",
                    (
                        f"Compiled {sum(len(result.output_files) for result in compilations)} "
                        f"object file(s) from {len(analysis.sources)} source file(s)."
                    ),
                    duration_seconds=sum(result.duration_seconds for result in compilations),
                    commands=tuple(
                        command for result in compilations for command in result.commands
                    ),
                    returncode=0,
                    stdout="\n".join(result.stdout for result in compilations if result.stdout),
                    stderr="\n".join(result.stderr for result in compilations if result.stderr),
                )

                self._emit("status", "Planning linker execution...")
                link_manager = LinkerManager(
                    analysis,
                    adapters=self._linker_adapters,
                    sdk_status=sdk,
                    stub_toolchain=toolchain.stub,
                )
                link_plan = link_manager.plan(compilations)
                diagnostics.extend(link_plan.diagnostics)

                if link_plan.status == "ready":
                    self._emit("status", "Linking executable...")
                    link_result = link_manager.execute(link_plan)
                    if link_result.succeeded:
                        record_stage(
                            "link",
                            "ok",
                            (
                                f"Linked {link_plan.object_count} object file(s) into "
                                f"{link_result.output_path}."
                            ),
                            duration_seconds=link_result.duration_seconds,
                            commands=link_result.commands,
                            returncode=link_result.returncode,
                            stdout=link_result.stdout,
                            stderr=link_result.stderr,
                        )
                        bundle_plan = bundle_builder.plan(executable_path=link_result.output_path)
                        _extend_unique(diagnostics, bundle_plan.diagnostics)
                        if bundle_plan.status == "ready":
                            self._emit("status", "Assembling app bundle...")
                            bundle_result = bundle_builder.assemble(bundle_plan)
                            diagnostics.extend(bundle_result.diagnostics)
                            if bundle_result.succeeded:
                                record_stage(
                                    "bundle",
                                    "ok",
                                    (
                                        f"Assembled app bundle at "
                                        f"{bundle_result.bundle_path} with "
                                        f"{bundle_result.resource_count} resource(s)."
                                    ),
                                )
                                ipa_packager = IpaPackager(analysis)
                                ipa_plan = ipa_packager.plan(bundle_result.bundle_path)
                                _extend_unique(diagnostics, ipa_plan.diagnostics)
                                if ipa_plan.status == "ready":
                                    self._emit("status", "Packaging unsigned IPA...")
                                    package_started = time.perf_counter()
                                    ipa_result = ipa_packager.package(ipa_plan)
                                    package_duration = time.perf_counter() - package_started
                                    _extend_unique(diagnostics, ipa_result.diagnostics)
                                    if ipa_result.succeeded:
                                        record_stage(
                                            "package",
                                            "ok",
                                            (
                                                f"Created unsigned IPA at "
                                                f"{ipa_result.ipa_path} with "
                                                f"{ipa_result.entry_count} entry(ies), "
                                                f"{ipa_result.size} B."
                                            ),
                                            duration_seconds=package_duration,
                                        )
                                        record_stage(
                                            "validate",
                                            "ok",
                                            (
                                                "IPA structure validated. Code signing, "
                                                "provisioning, notarization, and device "
                                                "installation were not verified."
                                            ),
                                            duration_seconds=package_duration,
                                            commands=(
                                                ("dsap", "inspect", str(ipa_result.ipa_path)),
                                            ),
                                            returncode=0,
                                        )
                                    else:
                                        record_stage(
                                            "package",
                                            "error",
                                            (
                                                "IPA packaging failed: "
                                                f"{ipa_result.error or 'unknown error'}"
                                            ),
                                            duration_seconds=package_duration,
                                            error=ipa_result.error,
                                        )
                                        if (
                                            ipa_result.validation is not None
                                            and not ipa_result.validation.valid
                                        ):
                                            validate_status: StageStatus = "error"
                                            validate_message = (
                                                "IPA structural validation failed; the "
                                                "invalid archive was not kept."
                                            )
                                        else:
                                            validate_status = "skipped"
                                            validate_message = (
                                                "No valid IPA was available for validation."
                                            )
                                        record_stage(
                                            "validate",
                                            validate_status,
                                            validate_message,
                                        )
                                        diagnostics.append(
                                            BuildDiagnostic(
                                                severity="error",
                                                code="ipa.packaging-failed",
                                                message=(
                                                    "IPA packaging did not produce a valid "
                                                    "archive: "
                                                    f"{ipa_result.error or 'unknown error'}"
                                                ),
                                                hint=(
                                                    "Inspect the IPA diagnostics. No IPA is "
                                                    "reported as produced."
                                                ),
                                                stage="package",
                                            )
                                        )
                                else:
                                    record_stage(
                                        "package",
                                        "error",
                                        ("IPA packaging plan is blocked by validation errors."),
                                    )
                                    record_stage(
                                        "validate",
                                        "skipped",
                                        "No IPA was produced.",
                                    )
                            else:
                                record_stage(
                                    "bundle",
                                    "error",
                                    (
                                        "App bundle assembly failed: "
                                        f"{bundle_result.error or 'unknown error'}"
                                    ),
                                )
                                diagnostics.append(
                                    BuildDiagnostic(
                                        severity="error",
                                        code="bundle.assembly-failed",
                                        message=(
                                            "App bundle assembly failed: "
                                            f"{bundle_result.error or 'unknown error'}"
                                        ),
                                        hint=(
                                            "Inspect the bundle diagnostics and retry. No IPA "
                                            "was produced."
                                        ),
                                        stage="bundle",
                                    )
                                )
                        else:
                            record_stage(
                                "bundle",
                                "error",
                                "App bundle plan is blocked by validation errors.",
                            )
                    else:
                        record_stage(
                            "link",
                            "error",
                            (f"Linker execution failed: {link_result.error or 'unknown error'}"),
                            duration_seconds=link_result.duration_seconds,
                            commands=link_result.commands,
                            returncode=link_result.returncode,
                            stdout=link_result.stdout,
                            stderr=link_result.stderr,
                            error=link_result.error,
                        )
                        detail = link_result.error or "Linker execution did not complete."
                        if link_result.stderr:
                            detail = f"{detail} {_output_tail(link_result.stderr)}"
                        diagnostics.append(
                            BuildDiagnostic(
                                severity="error",
                                code="link.failed",
                                message=f"Linking failed: {detail}",
                                hint=(
                                    "Review the linker output, declared frameworks and "
                                    "libraries, and the Apple toolchain. No app bundle or "
                                    "IPA was produced."
                                ),
                                stage="link",
                            )
                        )
                else:
                    has_link_errors = bool(link_plan.errors)
                    has_link_warnings = bool(link_plan.diagnostics)
                    if has_link_errors:
                        link_status: StageStatus = "error"
                        link_message = "Link plan is blocked by validation errors."
                    elif has_link_warnings:
                        link_status = "warning"
                        link_message = (
                            "Object compilation succeeded, but the link plan is not "
                            "ready. No linker process was started; no executable or app "
                            "bundle was produced."
                        )
                    else:
                        link_status = "skipped"
                        link_message = (
                            "Object compilation succeeded, but no linker process was "
                            "started. No executable or app bundle was produced."
                        )
                    record_stage(
                        "link",
                        link_status,
                        link_message,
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
                record_stage(
                    "compile",
                    "error",
                    f"{len(compile_diagnostics)} language compilation(s) failed.",
                    duration_seconds=sum(result.duration_seconds for result in compilations),
                    commands=tuple(
                        command for result in compilations for command in result.commands
                    ),
                    returncode=next(
                        (
                            result.returncode
                            for result in compilations
                            if result.returncode is not None
                        ),
                        None,
                    ),
                    stdout="\n".join(result.stdout for result in compilations if result.stdout),
                    stderr="\n".join(result.stderr for result in compilations if result.stderr),
                    error=compile_diagnostics[0].message if compile_diagnostics else None,
                )

        for diagnostic in diagnostics:
            self._emit(
                "diagnostic",
                f"{diagnostic.severity.upper()} {diagnostic.code}: {diagnostic.message}",
                diagnostic=diagnostic,
            )

        build_log.finished_at = datetime.now(UTC).isoformat()
        try:
            build_log.write(analysis.project.root / "build" / "logs")
        except OSError as exc:
            diagnostics.append(
                BuildDiagnostic(
                    severity="warning",
                    code="build.log-write-failed",
                    message=f"Build log could not be saved: {exc}",
                    hint="Check permissions for the project build directory.",
                    stage="logging",
                )
            )

        result = BuildRun(
            mode="analyze" if analyze_only else "build",
            analysis=analysis,
            detection=detection,
            dependencies=dependencies,
            plans=plans,
            stages=tuple(stages),
            diagnostics=tuple(diagnostics),
            generated_at=datetime.now(UTC).isoformat(),
            compilations=compilations,
            link_plan=link_plan,
            link_result=link_result,
            bundle_plan=bundle_plan,
            bundle_result=bundle_result,
            ipa_plan=ipa_plan,
            ipa_result=ipa_result,
            toolchain=toolchain,
            build_log=build_log,
        )
        self._emit(
            "finish",
            (
                f"Build {result.mode} finished with outcome {result.outcome}: "
                f"{len(result.errors)} error(s), {len(result.warnings)} warning(s)."
                + (
                    f" Log: {build_log.paths[0]}"
                    if build_log.paths
                    else ""
                )
            ),
        )
        return result


