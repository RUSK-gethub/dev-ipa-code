"""``dsap build`` - analysis, compilation, linking, and app-bundle assembly."""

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
from dsap.core.fs import format_size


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


def _print_link(console: Console, run: BuildRun, *, verbose: bool) -> None:
    console.heading("Link")
    plan = run.link_plan
    if plan is None:
        console.detail("No link plan was produced.")
        return

    console.table(
        ["Status", "Adapter", "Objects", "Target", "Output"],
        [
            [
                plan.status,
                plan.adapter_name or "-",
                str(plan.object_count),
                plan.target_triple,
                str(plan.output_path) if plan.output_path is not None else "-",
            ]
        ],
    )
    if plan.dependencies:
        console.table(
            ["Status", "Dependency", "Detail"],
            [
                [dependency.status.upper(), dependency.label, dependency.detail]
                for dependency in plan.dependencies
            ],
        )
    if verbose and plan.command:
        console.detail("$ " + " ".join(plan.command))

    result = run.link_result
    if result is not None:
        console.table(
            ["Status", "Return code", "Duration", "Output size", "Error"],
            [
                [
                    result.status,
                    str(result.returncode) if result.returncode is not None else "-",
                    f"{result.duration_seconds:.2f}s",
                    f"{result.output_size} B",
                    result.error or "-",
                ]
            ],
        )
        if verbose and result.stderr:
            console.detail(result.stderr)
    elif plan.status != "ready":
        console.detail("No linker process was started.")


def _print_bundle(console: Console, run: BuildRun, *, verbose: bool) -> None:
    console.heading("App bundle")
    plan = run.bundle_plan
    if plan is None:
        console.detail("No app-bundle plan was produced.")
        return

    console.table(
        ["Status", "Bundle", "Executable", "Resources", "Info.plist"],
        [
            [
                plan.status,
                str(plan.bundle_path),
                plan.executable_name,
                str(plan.resources.file_count),
                str(plan.info_plist_path),
            ]
        ],
    )
    if plan.status == "planned":
        console.detail("A linked executable is required before the app bundle can be assembled.")

    result = run.bundle_result
    if result is not None:
        console.table(
            ["Status", "Bundle", "Resources", "Error"],
            [
                [
                    result.status,
                    str(result.bundle_path) if result.bundle_path is not None else "-",
                    str(result.resource_count),
                    result.error or "-",
                ]
            ],
        )
    if verbose and plan.resources.entries:
        for entry in plan.resources.entries:
            console.detail(f"resource: {entry.destination.as_posix()} ({entry.size} B)")


def _print_ipa(console: Console, run: BuildRun, *, verbose: bool) -> None:
    console.heading("IPA")
    plan = run.ipa_plan
    if plan is None:
        console.detail("No IPA packaging plan was produced.")
        return

    console.table(
        ["Status", "Bundle", "Output", "App", "Executable"],
        [
            [
                plan.status,
                str(plan.bundle_path),
                str(plan.output_path),
                plan.app_name,
                plan.executable_name or "-",
            ]
        ],
    )
    if plan.status != "ready":
        console.detail("IPA packaging is blocked by bundle or output validation errors.")

    result = run.ipa_result
    if result is not None:
        console.table(
            ["Status", "IPA", "Entries", "Size", "SHA-256", "Error"],
            [
                [
                    result.status,
                    str(result.ipa_path) if result.ipa_path is not None else "-",
                    str(result.entry_count),
                    format_size(result.size) if result.size else "-",
                    result.sha256 or "-",
                    result.error or "-",
                ]
            ],
        )
        if result.validation is not None:
            console.detail(f"Structural validation: {result.validation.status}")
        if verbose:
            for item in result.diagnostics:
                console.detail(f"{item.severity}: {item.code}: {item.message}")
    else:
        console.detail("No IPA was packaged.")
    console.detail(
        "Code signing, provisioning, notarization, and device installation were not performed."
    )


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
        _print_link(console, run, verbose=verbose)
        console.blank()
        _print_bundle(console, run, verbose=verbose)
        console.blank()
        _print_ipa(console, run, verbose=verbose)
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
    linked = run.link_result is not None and run.link_result.succeeded
    bundled = run.bundle_result is not None and run.bundle_result.succeeded
    packaged = run.ipa_result is not None and run.ipa_result.succeeded
    console.print(
        f"Summary: {len(run.errors)} error(s), {len(run.warnings)} warning(s), "
        f"{len(run.blockers)} toolchain blocker(s), {run.object_count} object(s), "
        f"{int(linked)} linked, {int(bundled)} app bundle, {int(packaged)} unsigned IPA"
    )

    if run.errors:
        console.fail("Build is blocked by errors; no IPA was produced.")
    elif run.mode == "analyze":
        console.success("Build analysis complete. No compiler was executed.")
    elif run.outcome == "compile-complete":
        console.success(f"Object compilation complete: {run.object_count} object file(s).")
        console.warn("Linking was not attempted; no executable, app bundle, or IPA was produced.")
    elif run.outcome == "link-complete":
        console.success("Executable linked successfully.")
        console.warn("App-bundle assembly did not complete. No IPA was produced.")
    elif run.outcome == "app-bundle-complete":
        bundle_path = (
            run.bundle_result.bundle_path
            if run.bundle_result is not None and run.bundle_result.bundle_path is not None
            else "build/app"
        )
        console.success(f"App bundle assembled: {bundle_path}")
        console.warn(
            "IPA packaging did not complete. No IPA was produced; signing, "
            "provisioning, and device installation were not performed."
        )
    elif run.outcome == "ipa-complete":
        ipa_path = (
            run.ipa_result.ipa_path
            if run.ipa_result is not None and run.ipa_result.ipa_path is not None
            else "dist"
        )
        console.success(f"Unsigned IPA packaged and structurally validated: {ipa_path}")
        console.warn(
            "Code signing, provisioning, notarization, and device installation were not "
            "performed. The IPA is not installable on a device."
        )
    elif run.outcome == "build-complete":
        console.success("Build completed.")
    else:
        console.error("Build did not complete.")
        console.hint("Run 'dsap build --analyze' to inspect the dependency and dispatch report.")


def _exit_code(run: BuildRun) -> int:
    if run.outcome == "blocked":
        return int(ExitCode.ERROR)
    if run.outcome == "analysis-complete":
        return int(ExitCode.OK)
    if run.outcome in {"not-implemented", "compile-complete", "link-complete"}:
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
            console.print("analysis-complete")
        elif report.outcome == "compile-complete":
            console.print(
                f"compile-complete: {report.object_count} object(s); linking was not attempted"
            )
        elif report.outcome == "link-complete":
            console.print("link-complete: executable linked; app bundle not assembled")
        elif report.outcome == "app-bundle-complete":
            bundle_path = (
                report.bundle_result.bundle_path if report.bundle_result is not None else None
            )
            console.print(f"app-bundle-complete: {bundle_path}")
        elif report.outcome == "ipa-complete":
            ipa_path = report.ipa_result.ipa_path if report.ipa_result is not None else None
            console.print(f"ipa-complete: {ipa_path} (unsigned; signing not performed)")
        else:
            console.error("Build did not complete.")
        return _exit_code(report)

    _print_report(console, report, verbose=bool(getattr(args, "verbose", False)))
    return _exit_code(report)
