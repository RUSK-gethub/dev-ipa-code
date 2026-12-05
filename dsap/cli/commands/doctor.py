"""``dsap doctor`` - report the local development environment."""

from __future__ import annotations

import argparse

from dsap import __version__
from dsap.config import LoadedProject, load_project
from dsap.core.console import Console
from dsap.core.errors import DsapError, ProjectNotFoundError
from dsap.diagnostics import CheckResult, build_report, collect_checks, summarise


def load_project_safely() -> tuple[LoadedProject | None, str | None]:
    try:
        return load_project(), None
    except ProjectNotFoundError:
        return None, None
    except DsapError as exc:
        return None, exc.message


def print_checks(console: Console, checks: list[CheckResult]) -> None:
    for check in checks:
        console.status(check.status.upper(), f"{check.label}: {check.detail}")


def run(args: argparse.Namespace, console: Console) -> int:
    project, project_error = load_project_safely()
    checks = collect_checks(project, project_error)

    if args.json:
        console.json(build_report(checks, project, project_error))
    else:
        console.heading("Dev ipa code Doctor")
        console.print(f"Version: {__version__}")
        console.rule()
        print_checks(console, checks)
        console.rule()
        summary = summarise(checks)
        console.print(
            f"Summary: {summary['ok']} ok, {summary['warn']} warn, "
            f"{summary['fail']} fail, {summary['info']} info"
        )
        console.blank()
        console.info(
            "Compiler and linker detection does not prove iOS compatibility. "
            "Object compilation, linking with an Apple-compatible driver, app-bundle "
            "assembly, unsigned IPA packaging, and structural IPA validation are "
            "implemented. Code signing, provisioning, notarization, and device install "
            f"are not implemented in v{__version__}."
        )

    return 1 if any(check.status == "fail" for check in checks) else 0
