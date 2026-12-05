"""``dsap languages`` - supported language and adapter detection status."""

from __future__ import annotations

import argparse

from dsap import __version__
from dsap.compilers import CompilerAdapter, get_adapters
from dsap.core.console import Console


def _adapter_row(adapter: CompilerAdapter) -> dict[str, object]:
    executable = adapter.executable_path
    version = adapter.get_version() if executable is not None else None

    return {
        "language": adapter.adapter_id,
        "priority": adapter.priority,
        "adapter": adapter.display_name,
        "executable": str(executable) if executable is not None else None,
        "version": version,
        "detected": executable is not None,
        "ios_ready": False,
        "ios_object_compilation": executable is not None,
        "note": (
            "detected; object compilation requires an iPhoneOS SDK"
            if executable is not None
            else f"not found ({', '.join(adapter.executable_names)})"
        ),
    }


def run(args: argparse.Namespace, console: Console) -> int:
    rows = [_adapter_row(adapter) for adapter in get_adapters()]
    rows.append(
        {
            "language": "csharp",
            "priority": "future",
            "adapter": "-",
            "executable": None,
            "version": None,
            "detected": False,
            "ios_ready": False,
            "note": "future support; not implemented",
        }
    )

    if args.json:
        console.json(rows)
        return 0

    console.heading("Dev ipa code Languages")
    console.print(
        f"Supported language adapters (v{__version__}: compilation and Apple-driver linking)"
    )
    console.blank()
    table_rows = []
    for row in rows:
        table_rows.append(
            [
                str(row["language"]),
                str(row["priority"]),
                str(row["adapter"]),
                str(row["version"] or row["note"]),
            ]
        )
    console.table(["Language", "Priority", "Adapter", "Tool / status"], table_rows)
    console.blank()
    console.info(
        "Detection and object compilation only. A found compiler is not proof that "
        "the configured SDK, linker, signing, or device install will work."
    )
    return 0
