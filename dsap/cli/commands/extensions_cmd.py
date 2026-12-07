"""``dsap extensions`` - list and manage installed extensions."""

from __future__ import annotations

import argparse
from pathlib import Path

from dsap.core.console import Console
from dsap.core.errors import UsageError
from dsap.extensions import ExtensionManager, ExtensionRecord


def _manager(args: argparse.Namespace) -> ExtensionManager:
    root = getattr(args, "root", None)
    return ExtensionManager(Path(root).expanduser() if root else None)


def _print_list(
    console: Console, manager: ExtensionManager, records: tuple[ExtensionRecord, ...]
) -> None:
    console.heading("Extensions")
    console.print(f"Directory: {manager.root}")
    if not records:
        console.info("No extensions are installed.")
        console.hint("Install a local extension directory with: dsap extensions install PATH")
        return

    rows: list[list[str]] = []
    for record in records:
        version = record.manifest.version if record.manifest is not None else "-"
        status = record.status + (" (loaded)" if record.loaded else "")
        rows.append([record.id, version, status, record.name])
    console.table(["ID", "Version", "Status", "Name"], rows)

    for record in records:
        if record.error:
            console.warn(f"{record.id}: {record.error}")


def run(args: argparse.Namespace, console: Console) -> int:
    """Dispatch one extensions subcommand."""

    action = getattr(args, "extensions_command", None)
    if action is None:
        raise UsageError(
            "Specify an extensions action.",
            hint="Use one of: list, install, enable, disable, remove.",
        )

    manager = _manager(args)

    if action == "list":
        records = manager.list_extensions()
        if manager.discovery_error:
            console.error(manager.discovery_error)
            return 1
        if getattr(args, "json", False):
            console.json(
                {
                    "root": str(manager.root),
                    "extensions": [record.to_dict() for record in records],
                }
            )
        else:
            _print_list(console, manager, records)
        return 0

    if action == "install":
        record = manager.install(Path(args.source), force=bool(getattr(args, "force", False)))
        version = record.manifest.version if record.manifest is not None else "?"
        console.success(f"Installed {record.id} {version} (disabled).")
        console.hint(f"Enable it with: dsap extensions enable {record.id}")
        return 0

    if action == "enable":
        unsubscribe = manager.add_ui_listener(
            lambda extension_id, message: console.info(f"{extension_id}: {message}")
        )
        try:
            record = manager.enable(args.name)
        finally:
            unsubscribe()
        if record.error:
            console.error(f"Could not enable {args.name}: {record.error}")
            return 1
        console.success(f"Enabled {record.id}.")
        return 0

    if action == "disable":
        record = manager.disable(args.name)
        if record.error:
            console.warn(f"{record.id}: {record.error}")
        console.success(f"Disabled {record.id}.")
        return 0

    if action == "remove":
        manager.remove(args.name)
        console.success(f"Removed {args.name}.")
        return 0

    raise UsageError(
        f"Unknown extensions action: {action}",
        hint="Use one of: list, install, enable, disable, remove.",
    )


__all__ = ["run"]
