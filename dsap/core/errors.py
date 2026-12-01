"""Typed errors with stable process exit codes."""

from __future__ import annotations

from typing import ClassVar


class DsapError(Exception):
    """Base class for expected, user-facing errors."""

    exit_code: ClassVar[int] = 1

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


class UsageError(DsapError):
    """The command line or user input is invalid."""

    exit_code = 2


class ConfigError(UsageError):
    """``dsap.toml`` is missing data or contains invalid values."""


class ProjectNotFoundError(UsageError):
    """No ``dsap.toml`` could be found for a project-scoped command."""


class InvalidHashValueError(UsageError):
    """An expected hash value is malformed."""


class NotImplementedFeatureError(DsapError):
    """A command exists in the CLI surface but is not implemented yet."""

    exit_code = 3


class HashError(DsapError):
    """A file could not be read or hashed."""


class CleanError(DsapError):
    """A clean operation would touch an unsafe path."""
