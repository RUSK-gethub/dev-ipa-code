"""``dsap build`` - analysis, dispatch planning, and object compilation."""

from __future__ import annotations

import argparse

from dsap.build import (
    LANGUAGE_ORDER,
    BuildDiagnostic,
    BuildPipeline,
    BuildRun,
    CompilationResult,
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


def _print_compilation(
    console: Console,
    compilations: tuple[CompilationResult, ...],
    *,
    verbose: bool,
) -> None:
    console.heading("Compilation")
    if not compilations:
        console.detail("No compiler process was executed.")
        return

    console.table(
        ["Language", "Status", "Sources", "Objects", "Detail"],
        [
            [
                result.language,
                result.status,
                str(result.source_count),
                str(len(result.output_files)),
                result.error or f"{result.duration_seconds:.2f}s",
            ]
            for result in compilations
        ],
    )
    if verbose:
        for result in compilations:
            for command in result.commands:
                console.detail("$ " + " ".join(command))
            for path in result.output_files:
                console.detail(f"object: {path}")
            if result.stderr:
                console.detail(result.stderr)


def _print_report(console: Console, run: BuildRun, *, verbose: bool = False) -> None:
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

    if run.mode == "build":
        _print_compilation(console, run.compilations, verbose=verbose)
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
        f"{len(run.blockers)} toolchain blocker(s), {run.object_count} object(s)"
    )

    if run.errors:
        console.fail("Build is blocked by errors; no IPA was produced.")
    elif run.mode == "analyze":
        console.success("Build analysis complete. No compiler was executed.")
    elif run.outcome == "compile-complete":
        console.success(f"Object compilation complete: {run.object_count} object file(s).")
        console.warn(
            "Linking, app-bundle assembly, packaging, and signing are not implemented. "
            "No IPA was produced."
        )
    elif run.outcome == "build-complete":
        console.success("Build completed.")
    else:
        console.error("Compiler execution did not complete.")
        console.hint("Run 'dsap build --analyze' to inspect the dependency and dispatch report.")


def _exit_code(run: BuildRun) -> int:
    if run.outcome == "blocked":
        return int(ExitCode.ERROR)
    if run.outcome == "analysis-complete":
        return int(ExitCode.OK)
    if run.outcome in {"not-implemented", "compile-complete"}:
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
        elif report.mode == "analyze":
            console.print(f"analysis-complete: {report.outcome}")
        elif report.outcome == "compile-complete":
            console.print(
                f"compile-complete: {report.object_count} object(s); "
                "linking and packaging are not implemented"
            )
        else:
            console.error("Compiler execution did not complete.")
        return _exit_code(report)

    _print_report(console, report, verbose=bool(getattr(args, "verbose", False)))
    return _exit_code(report)
