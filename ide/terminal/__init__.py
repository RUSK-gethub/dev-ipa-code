"""Integrated terminal support for the PySide6 GUI.

The Qt-free shell metadata lives in :mod:`ide.terminal.shells`; the process
wrapper and widgets are imported only by the GUI code so the rest of the
package remains usable without a display server.
"""

from __future__ import annotations

from ide.terminal.shells import (
    TerminalShell,
    candidate_shells,
    default_shell,
    default_terminal_cwd,
    shell_by_id,
    terminal_environment_path,
    terminal_path_entries,
)

__all__ = [
    "TerminalShell",
    "candidate_shells",
    "default_shell",
    "default_terminal_cwd",
    "shell_by_id",
    "terminal_environment_path",
    "terminal_path_entries",
]
