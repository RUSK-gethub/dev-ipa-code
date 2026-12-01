"""Shared primitives used by the CLI and the future GUI."""

from __future__ import annotations

from dsap.core.console import Console
from dsap.core.errors import (
    CleanError,
    ConfigError,
    DsapError,
    HashError,
    InvalidHashValueError,
    NotImplementedFeatureError,
    ProjectNotFoundError,
    UsageError,
)
from dsap.core.exit_codes import ExitCode

__all__ = [
    "CleanError",
    "ConfigError",
    "Console",
    "DsapError",
    "ExitCode",
    "HashError",
    "InvalidHashValueError",
    "NotImplementedFeatureError",
    "ProjectNotFoundError",
    "UsageError",
]
