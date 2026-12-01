"""Small, dependency-free console output helper.

The CLI deliberately avoids a rich-text dependency so that output is stable
in CI logs and easy to test.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping, Sequence
from typing import IO, Any

_ANSI_RESET = "\x1b[0m"
_ANSI_BOLD = "\x1b[1m"
_ANSI_DIM = "\x1b[2m"
_ANSI_RED = "\x1b[31m"
_ANSI_GREEN = "\x1b[32m"
_ANSI_YELLOW = "\x1b[33m"
_ANSI_CYAN = "\x1b[36m"

_STATUS_STYLES: Mapping[str, tuple[str, str]] = {
    "OK": (_ANSI_GREEN, "OK"),
    "WARN": (_ANSI_YELLOW, "WARN"),
    "FAIL": (_ANSI_RED, "FAIL"),
    "INFO": (_ANSI_CYAN, "INFO"),
}


def _stream_supports_color(stream: IO[str]) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


class Console:
    """Write human-readable command output to stdout/stderr."""

    def __init__(
        self,
        stream: IO[str] | None = None,
        error_stream: IO[str] | None = None,
        *,
        color: bool | None = None,
    ) -> None:
        self.stream: IO[str] = stream if stream is not None else sys.stdout
        self.error_stream: IO[str] = error_stream if error_stream is not None else sys.stderr
        self.color = _stream_supports_color(self.stream) if color is None else color

    def _style(self, text: str, code: str) -> str:
        if not self.color:
            return text
        return f"{code}{text}{_ANSI_RESET}"

    def print(self, message: str = "") -> None:
        print(message, file=self.stream)

    def blank(self) -> None:
        self.print()

    def heading(self, text: str) -> None:
        self.print(self._style(text, _ANSI_BOLD))

    def rule(self, character: str = "-", width: int = 64) -> None:
        self.print(character * width)

    def detail(self, text: str, *, indent: int = 4) -> None:
        prefix = " " * indent
        for line in text.splitlines() or [""]:
            self.print(f"{prefix}{line}")

    def status(self, status: str, message: str) -> None:
        style, label = _STATUS_STYLES.get(status.upper(), (_ANSI_DIM, status.upper()))
        tag = self._style(f"[{label}]", style)
        self.print(f"{tag} {message}")

    def success(self, message: str) -> None:
        self.status("OK", message)

    def warn(self, message: str) -> None:
        self.status("WARN", message)

    def info(self, message: str) -> None:
        self.status("INFO", message)

    def fail(self, message: str) -> None:
        self.status("FAIL", message)

    def error(self, message: str) -> None:
        tag = self._style("[ERROR]", _ANSI_RED)
        print(f"{tag} {message}", file=self.error_stream)

    def hint(self, message: str) -> None:
        prefix = self._style("Hint:", _ANSI_DIM)
        for line in message.splitlines() or [""]:
            print(f"{prefix} {line}" if line else prefix, file=self.error_stream)

    def json(self, data: Any) -> None:
        self.print(json.dumps(data, indent=2, ensure_ascii=False))

    def table(self, headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
        """Print a simple aligned table without relying on external packages."""

        string_rows = [[str(cell) for cell in row] for row in rows]
        widths = [len(header) for header in headers]
        for row in string_rows:
            for index, cell in enumerate(row):
                widths[index] = max(widths[index], len(cell))

        header = "  ".join(value.ljust(widths[index]) for index, value in enumerate(headers))
        self.print(header.rstrip())
        self.print("  ".join("-" * width for width in widths))
        for row in string_rows:
            self.print(
                "  ".join(value.ljust(widths[index]) for index, value in enumerate(row)).rstrip()
            )
