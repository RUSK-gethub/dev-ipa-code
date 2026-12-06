"""Shell discovery and command metadata for the integrated terminal.

This module has no Qt imports.  The terminal widget uses it to decide which
shells are available, how to start them, and which environment entries make the
``dsap`` CLI reachable.  Shells are always started with an explicit executable
and argument list; no user-controlled command string is passed to a hidden
shell.
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class TerminalShell:
    """One shell profile that can be started in a terminal tab."""

    id: str
    label: str
    executable: str
    arguments: tuple[str, ...]
    prompt: str
    init_commands: tuple[str, ...] = ()
    encoding: str = "utf-8"


_POWERSHELL_INIT = (
    "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8",
    "$OutputEncoding = [System.Text.Encoding]::UTF8",
)
_CMD_INIT = ("prompt $g",)


def _powershell_arguments() -> tuple[str, ...]:
    return ("-NoLogo", "-NoProfile", "-NoExit", "-Command", "-")


def candidate_shells() -> tuple[TerminalShell, ...]:
    """Return supported shells that are installed on this machine.

    PowerShell 7 is preferred when present; Windows PowerShell and Command
    Prompt are listed separately.  Non-Windows platforms return an empty tuple
    because the project targets Windows shells.
    """

    if os.name != "nt":
        return ()

    shells: list[TerminalShell] = []
    pwsh = shutil.which("pwsh.exe") or shutil.which("pwsh")
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    cmd = shutil.which("cmd.exe") or shutil.which("cmd")

    if pwsh is not None:
        shells.append(
            TerminalShell(
                id="powershell",
                label="PowerShell",
                executable=pwsh,
                arguments=_powershell_arguments(),
                prompt="PS>",
                init_commands=_POWERSHELL_INIT,
            )
        )
    if powershell is not None:
        shells.append(
            TerminalShell(
                id="windows-powershell",
                label="Windows PowerShell",
                executable=powershell,
                arguments=_powershell_arguments(),
                prompt="PS>",
                init_commands=_POWERSHELL_INIT,
            )
        )
    if cmd is not None:
        shells.append(
            TerminalShell(
                id="cmd",
                label="Command Prompt",
                executable=cmd,
                arguments=("/U", "/Q", "/K"),
                prompt=">",
                init_commands=_CMD_INIT,
                encoding="utf-16-le",
            )
        )
    return tuple(shells)


def default_shell(shells: tuple[TerminalShell, ...] | None = None) -> TerminalShell | None:
    """Return the first available shell, or ``None`` when none is installed."""

    available = candidate_shells() if shells is None else shells
    return available[0] if available else None


def shell_by_id(
    shell_id: str,
    shells: tuple[TerminalShell, ...] | None = None,
) -> TerminalShell | None:
    """Look up a shell profile by id."""

    available = candidate_shells() if shells is None else shells
    for shell in available:
        if shell.id == shell_id:
            return shell
    return None


def terminal_path_entries() -> tuple[str, ...]:
    """Return PATH entries that make the running ``dsap`` installation reachable.

    The GUI may be launched through ``.venv\\Scripts\\dsap.exe`` without an
    activated shell, so the interpreter's script directory is added explicitly.
    """

    entries: list[str] = []
    scripts = Path(sys.executable).resolve().parent
    if (scripts / "dsap.exe").exists() or (scripts / "dsap").exists():
        entries.append(str(scripts))

    found = shutil.which("dsap")
    if found is not None:
        entries.append(str(Path(found).resolve().parent))

    return tuple(dict.fromkeys(entries))


def terminal_environment_path(current: str | None) -> str:
    """Prepend the terminal PATH entries to *current* without duplicates."""

    entries = terminal_path_entries()
    if not entries:
        return current or ""
    if not current:
        return os.pathsep.join(entries)
    return os.pathsep.join([*entries, current])


def default_terminal_cwd(project_root: Path | None) -> Path:
    """Use the project root when it exists, otherwise the process directory."""

    if project_root is not None:
        try:
            if project_root.is_dir():
                return project_root.resolve()
        except OSError:
            pass
    return Path.cwd()


__all__ = [
    "TerminalShell",
    "candidate_shells",
    "default_shell",
    "default_terminal_cwd",
    "shell_by_id",
    "terminal_environment_path",
    "terminal_path_entries",
]
