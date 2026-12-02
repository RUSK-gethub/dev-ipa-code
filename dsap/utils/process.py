"""Safe external-process execution.

Commands are always passed as an argument list with ``shell=False`` and a
timeout.  This prevents shell metacharacters from being interpreted and keeps
diagnostics bounded.
"""

from __future__ import annotations

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from dsap.core.errors import DsapError


class CommandError(DsapError):
    """An external command could not be started or timed out."""


@dataclass(frozen=True)
class CommandResult:
    args: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        return "\n".join(part for part in (self.stdout, self.stderr) if part.strip()).strip()

    @property
    def first_line(self) -> str:
        for line in self.output.splitlines():
            stripped = line.strip()
            if stripped:
                return stripped
        return "unknown"


def run_command(
    args: Sequence[str],
    *,
    timeout: float = 10.0,
    cwd: Path | None = None,
) -> CommandResult:
    """Run an external command without a shell and capture its output."""

    if not args:
        raise ValueError("args must not be empty")

    command = tuple(str(argument) for argument in args)
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            shell=False,
            cwd=str(cwd) if cwd is not None else None,
        )
    except subprocess.TimeoutExpired as exc:
        raise CommandError(
            f"Command timed out after {timeout:g}s: {command[0]}",
            hint="Check the tool installation or increase the timeout in code.",
        ) from exc
    except OSError as exc:
        raise CommandError(f"Could not run {command[0]}: {exc}") from exc

    return CommandResult(
        args=command,
        returncode=completed.returncode,
        stdout=completed.stdout or "",
        stderr=completed.stderr or "",
    )
