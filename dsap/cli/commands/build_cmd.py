"""``dsap build`` - Phase 2 build analysis and dispatch planning."""

from __future__ import annotations

import argparse

from dsap.build import (
    LANGUAGE_ORDER,
    BuildDiagnostic,
    BuildPipeline,
    BuildRun,
)
from dsap.config import load_project
from dsap.core.console import Console
from dsap.core.exit_codes import ExitCode


def _source_counts(run: BuildRun) -> dict[str, int]:
    counts: dict[str, int] = {}
    for source in run.analysis.sources:
        if source.language is not None:
            counts[source.language] = counts.get(source.language, 0) + 1
    return counts


def _print_diagnostics(console: Console, diagnostics: tuple[BuildDiagnostic, ...]) -> None:
    if not diagnostics:
        console.success("No diagnostics.")
        return
    labels = {"error": "FAIL", "warning": "WARN", "info": "INFO"}
    for item in diagnostics:
        console.status(labels[item.severity], f"{item.code}: {item.message}")
        if item.hint:
            console.detail(f"Hint: {item.hint}")


def _print_report(console: Console, run: BuildRun) -> None:
    analysis = run.analysis
    config = analysis.project.config

    console.heading(
        "Dev ipa code Build Analysis" if run.mode == "analyze" else "Dev ipa code Build"
    )
    console.print(f"Project: {config.project.name} ({config.project.bundle_id})")
    console.print(f"Root: {analysis.project.root}")
    console.print(f"Target: iOS {analysis.target.version} ({analysis.configuration})")
    console.print(f"Mode: {run.mode}")
    console.blank()

    console.heading("Sources")
    console.print(f"{len(analysis.sources)} source file(s), {len(analysis.headers)} header(s)")
    counts = _source_counts(run)
    for language in LANGUAGE_ORDER:
        count = counts.get(language, 0)
        if count:
            console.detail(f"{language}: {count}")
    if not analysis.sources:
        console.warn("No supported source files were found.")
    console.blank()

    console.heading("Languages")
    if run.detection.languages:
        console.table(
            ["Language", "Files", "Enabled", "Adapter", "Tool"],
            [
                [
                    usage.language,
                    str(usage.file_count),
                    "yes" if usage.enabled else "no",
                    usage.adapter_name or "-",
                    usage.executable or "not found",
                ]
                for usage in run.detection.languages
            ],
        )
    else:
        console.detail("No languages detected.")
    console.blank()

    console.heading("Dependencies")
    console.table(
        ["Status", "Dependency", "Detail"],
        [[check.status.upper(), check.label, check.detail] for check in run.dependencies.checks],
    )
    console.blank()

    console.heading("Dispatch plan")
    if run.plans:
        console.table(
            ["Language", "Status", "Adapter", "Sources"],
            [
                [
                    plan.language,
                    plan.status,
                    plan.adapter_name or "-",
                    str(plan.source_count),
                ]
                for plan in run.plans
            ],
        )
    else:
        console.detail("No dispatch plans.")
    console.blank()

    console.heading("Stages")
    console.table(
        ["Stage", "Status", "Detail"],
        [[stage.name, stage.status, stage.message] for stage in run.stages],
    )
    console.blank()

    console.heading("Diagnostics")
    _print_diagnostics(console, run.diagnostics)
    console.blank()
    console.rule()
    console.print(
        f"Summary: {len(run.errors)} error(s), {len(run.warnings)} warning(s), "
        f"{len(run.blockers)} toolchain blocker(s)"
    )

    if run.errors:
        console.fail("Build analysis is blocked by errors.")
    elif run.mode == "analyze":
        console.success("Build analysis complete. No compiler was executed.")
    else:
        console.error("Compiler execution is not implemented in v0.2.0 (Phase 2).")
        console.hint(
            "Use 'dsap build --analyze' to inspect the plan. "
            "Compiler invocation is planned for Phase 3."
        )


def _exit_code(run: BuildRun) -> int:
    if run.outcome == "blocked":
        return int(ExitCode.ERROR)
    if run.outcome == "analysis-complete":
        return int(ExitCode.OK)
    if run.outcome == "not-implemented":
        return int(ExitCode.NOT_IMPLEMENTED)
    return int(ExitCode.OK)


def run(args: argparse.Namespace, console: Console) -> int:
    project = load_project()
    pipeline = BuildPipeline(
        project,
        target_override=args.target,
        configuration_override=args.configuration,
    )
    report = pipeline.run(analyze_only=bool(args.analyze))

    if args.json:
        console.json(report.to_dict())
        return _exit_code(report)

    if getattr(args, "quiet", False):
        if report.errors:
            for item in report.errors:
                console.error(f"{item.code}: {item.message}")
        elif report.mode == "build":
            console.error("Compiler execution is not implemented in v0.2.0 (Phase 2).")
        else:
            console.print(f"analysis-complete: {report.outcome}")
        return _exit_code(report)

    _print_report(console, report)
    return _exit_code(report)
