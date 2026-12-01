"""Process exit codes shared by all commands."""

from __future__ import annotations

from enum import IntEnum


class ExitCode(IntEnum):
    """Stable exit codes for scripts and CI."""

    OK = 0
    ERROR = 1
    USAGE = 2
    NOT_IMPLEMENTED = 3
    VERIFICATION_FAILED = 4
