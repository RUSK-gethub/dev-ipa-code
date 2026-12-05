"""Honest placeholders for commands that are not implemented yet."""

from __future__ import annotations

import argparse

from dsap.core.console import Console
from dsap.core.errors import NotImplementedFeatureError

_FEATURES: dict[str, tuple[str, str, str]] = {
    "gui": ("GUI IDE", "Phase 7-9", "docs/gui-guide.md"),
    "licenses": ("License scanning and reporting", "Phase 11", "docs/licensing.md"),
    "extensions": ("Extension system", "Phase 10", "docs/extension-development.md"),
}


def run(args: argparse.Namespace, console: Console) -> int:
    feature, phase, document = _FEATURES.get(
        args.command,
        ("Requested feature", "a future phase", "docs/roadmap.md"),
    )

    action = getattr(args, "licenses_command", None) or getattr(args, "extensions_command", None)
    suffix = f" ({action})" if action else ""
    raise NotImplementedFeatureError(
        f"{feature}{suffix} is not implemented in v0.6.0.",
        hint=f"Planned for {phase}. See {document} and docs/roadmap.md.",
    )
