"""Minimal example extension for the Phase 10 extension system."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsap.extensions import ExtensionContext


def activate(context: ExtensionContext) -> None:
    """Send one message to the GUI status bar when the extension is enabled."""

    context.ui.show_message("Hello from the example extension.")
