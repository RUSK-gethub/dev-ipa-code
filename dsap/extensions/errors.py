"""Typed errors for the extension system."""

from __future__ import annotations

from dsap.core.errors import DsapError


class ExtensionError(DsapError):
    """Base class for expected extension-system failures."""

    exit_code = 1


class ExtensionManifestError(ExtensionError):
    """``extension.json`` is missing, malformed, or unsafe."""


class ExtensionInstallError(ExtensionError):
    """An extension could not be installed or removed safely."""


class ExtensionNotFoundError(ExtensionError):
    """No installed extension matches the requested identifier."""


class ExtensionLoadError(ExtensionError):
    """An extension module could not be loaded or activated."""


class ExtensionPermissionError(ExtensionError):
    """An extension called an API without declaring the required permission."""


class ExtensionContextError(ExtensionError):
    """An extension API call was invalid or could not be completed."""


class ExtensionStateError(ExtensionError):
    """The extension enabled/disabled state could not be read or written."""


__all__ = [
    "ExtensionContextError",
    "ExtensionError",
    "ExtensionInstallError",
    "ExtensionLoadError",
    "ExtensionManifestError",
    "ExtensionNotFoundError",
    "ExtensionPermissionError",
    "ExtensionStateError",
]
