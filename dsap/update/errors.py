"""Errors raised by the automatic update helpers."""

from __future__ import annotations

from dsap.core.errors import DsapError
from dsap.core.exit_codes import ExitCode


class UpdateError(DsapError):
    """The update check or download could not be completed."""


class InvalidVersionError(UpdateError):
    """A version string cannot be compared."""


class UpdateVerificationError(UpdateError):
    """A downloaded update failed integrity verification."""

    exit_code = int(ExitCode.VERIFICATION_FAILED)


class UpdateApplyError(UpdateError):
    """A verified update could not be applied safely."""


__all__ = [
    "InvalidVersionError",
    "UpdateApplyError",
    "UpdateError",
    "UpdateVerificationError",
]
