"""``dsap gui`` - launch the PySide6 GUI foundation."""

from __future__ import annotations

import argparse

from ide.app import application

from dsap.core.console import Console


def run(args: argparse.Namespace, console: Console) -> int:
    """Launch the GUI, or run a headless startup smoke test."""

    del console
    return application.launch(smoke_test=bool(getattr(args, "smoke_test", False)))


__all__ = ["run"]
