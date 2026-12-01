"""``dsap report`` - printable diagnostic report."""

from __future__ import annotations

import argparse

from dsap import __version__
from dsap.cli.commands.doctor import load_project_safely, print_checks
from dsap.core.console import Console
from dsap.diagnostics import build_report, collect_checks, summarise


def run(args: argparse.Namespace, console: Console) -> int:
    project, project_error = load_project_safely()
    checks = collect_checks(project, project_error)

    if args.json:
        console.json(build_report(checks, project, project_error))
        return 1 if any(check.status == "fail" for check in checks) else 0

    console.heading("Dev ipa code Report")
    console.print(f"Version: {__version__}")
    console.rule()

    if project is not None:
        config = project.config
        console.print(f"Project: {config.project.name}")
        console.print(f"Bundle ID: {config.project.bundle_id}")
        console.print(f"Target: iOS {config.target.minimum_version}")
        console.print(f"Configuration: {config.build.configuration}")
        console.print(f"Root: {project.root}")
    elif project_error is not None:
        console.fail(f"Project configuration: {project_error}")
    else:
        console.warn("No dsap.toml found; report contains environment checks only.")

    console.blank()
    console.heading("Environment")
    print_checks(console, checks)
    console.rule()
    summary = summarise(checks)
    console.print(
        f"Summary: {summary['ok']} ok, {summary['warn']} warn, "
        f"{summary['fail']} fail, {summary['info']} info"
    )
    return 1 if any(check.status == "fail" for check in checks) else 0
