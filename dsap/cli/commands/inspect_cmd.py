"""``dsap inspect`` - structural IPA validation."""

from __future__ import annotations

import argparse
from pathlib import Path

from dsap.core.console import Console
from dsap.core.exit_codes import ExitCode
from dsap.core.fs import format_size
from dsap.validator import IpaValidationResult, validate_ipa


def _print_result(console: Console, result: IpaValidationResult) -> None:
    console.heading("Dev ipa code IPA Inspection")
    console.print(f"Path: {result.path}")
    console.print(f"Structural status: {result.status.upper()}")
    console.blank()

    console.table(
        ["Property", "Value"],
        [
            ["App bundle", result.app_name or "-"],
            ["Executable", result.executable_name or "-"],
            ["Bundle ID", result.bundle_id or "-"],
            ["Version", result.version or "-"],
            ["Minimum iOS", result.minimum_ios_version or "-"],
            ["Archive entries", str(result.entry_count)],
            ["Uncompressed size", format_size(result.total_size)],
            ["SHA-256", result.sha256 or "-"],
            ["Signature verified", "no"],
        ],
    )
    console.blank()

    console.heading("Diagnostics")
    if not result.diagnostics:
        console.success("No diagnostics.")
    else:
        labels = {"error": "FAIL", "warning": "WARN", "info": "INFO"}
        for item in result.diagnostics:
            console.status(labels[item.severity], f"{item.code}: {item.message}")
            if item.hint:
                console.detail(f"Hint: {item.hint}")
    console.blank()
    console.rule()
    if result.valid:
        console.success(
            "IPA structure is valid. Code signature, provisioning profile, "
            "entitlements, notarization, and device installation were not verified."
        )
    else:
        console.fail(
            "IPA structure is invalid. Code signature, provisioning profile, "
            "entitlements, notarization, and device installation were not verified."
        )


def run(args: argparse.Namespace, console: Console) -> int:
    result = validate_ipa(Path(args.path))

    if args.json:
        console.json(result.to_dict())
    else:
        _print_result(console, result)

    return int(ExitCode.OK) if result.valid else int(ExitCode.ERROR)
