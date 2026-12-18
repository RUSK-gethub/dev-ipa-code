"""Structured build logs for the shared CLI/GUI build pipeline.

Each pipeline stage records its start/end time, duration, command, return code,
captured output, and outcome.  A run writes both human-readable and JSON logs
below ``build/logs`` so a failed build can be inspected after the fact.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypeAlias

BuildLogStatus: TypeAlias = Literal["ok", "warning", "error", "skipped", "not-implemented"]


def _iso_now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class BuildLogEntry:
    """One recorded build stage."""

    name: str
    status: BuildLogStatus
    message: str
    started_at: str
    finished_at: str
    duration_seconds: float = 0.0
    commands: tuple[tuple[str, ...], ...] = ()
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status,
            "message": self.message,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": round(self.duration_seconds, 3),
            "commands": [list(command) for command in self.commands],
            "returncode": self.returncode,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "error": self.error,
        }

    def render(self) -> str:
        """Render one entry as a readable, labelled log block."""

        labels = {
            "ok": "[OK]",
            "warning": "[WARN]",
            "error": "[ERROR]",
            "skipped": "[SKIPPED]",
            "not-implemented": "[NOT IMPLEMENTED]",
        }
        lines = [
            f"{labels[self.status]} {self.name.upper()} "
            f"({self.duration_seconds:.3f}s)",
            f"  started: {self.started_at}",
            f"  finished: {self.finished_at}",
            f"  {self.message}",
        ]
        for command in self.commands:
            lines.append("  $ " + " ".join(command))
        if self.returncode is not None:
            lines.append(f"  exit code: {self.returncode}")
        if self.error:
            lines.append(f"  error: {self.error}")
        if self.stdout.strip():
            lines.append("  stdout:")
            lines.extend("    " + line for line in self.stdout.strip().splitlines())
        if self.stderr.strip():
            lines.append("  stderr:")
            lines.extend("    " + line for line in self.stderr.strip().splitlines())
        return "\n".join(lines)


@dataclass
class BuildLog:
    """An ordered collection of stage records for one build run."""

    entries: list[BuildLogEntry] = field(default_factory=list)
    started_at: str = field(default_factory=_iso_now)
    finished_at: str | None = None
    paths: tuple[Path, ...] = ()

    def add(
        self,
        *,
        name: str,
        status: BuildLogStatus,
        message: str,
        started: float,
        duration_seconds: float = 0.0,
        commands: tuple[tuple[str, ...], ...] = (),
        returncode: int | None = None,
        stdout: str = "",
        stderr: str = "",
        error: str | None = None,
    ) -> BuildLogEntry:
        now = datetime.now(UTC)
        from datetime import timedelta

        entry = BuildLogEntry(
            name=name,
            status=status,
            message=message,
            started_at=(now - timedelta(seconds=duration_seconds)).isoformat(),
            finished_at=now.isoformat(),
            duration_seconds=duration_seconds,
            commands=commands,
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
            error=error,
        )
        self.entries.append(entry)
        return entry

    def summary(self) -> dict[str, int]:
        counts = {"ok": 0, "warning": 0, "error": 0, "skipped": 0, "not-implemented": 0}
        for entry in self.entries:
            counts[entry.status] += 1
        return counts

    def failed_entry(self) -> BuildLogEntry | None:
        return next((entry for entry in self.entries if entry.status == "error"), None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "summary": self.summary(),
            "entries": [entry.to_dict() for entry in self.entries],
            "paths": [str(path) for path in self.paths],
        }

    def render(self) -> str:
        header = f"Dev ipa code build log (started {self.started_at})"
        body = "\n\n".join(entry.render() for entry in self.entries)
        return header + "\n\n" + body + "\n"

    def write(self, directory: Path) -> tuple[Path, Path]:
        """Write a text and JSON log below *directory* and return both paths."""

        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        base = directory / f"build-{stamp}"
        text_path = base.with_suffix(".log")
        json_path = base.with_suffix(".json")
        self.finished_at = self.finished_at or _iso_now()
        text_path.write_text(self.render(), encoding="utf-8", newline="\n")
        json_path.write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        self.paths = (text_path, json_path)
        return text_path, json_path


__all__ = ["BuildLog", "BuildLogEntry", "BuildLogStatus"]
