"""Default locations for installed extensions."""

from __future__ import annotations

import os
from pathlib import Path


def default_extensions_dir() -> Path:
    """Return the per-user extension directory for the current platform.

    ``DSAP_EXTENSIONS_DIR`` overrides the location for tests and portable
    installations.
    """

    override = os.environ.get("DSAP_EXTENSIONS_DIR")
    if override:
        return Path(override)

    if os.name == "nt":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base) / "dev-ipa-code" / "extensions"

    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / "dev-ipa-code" / "extensions"
    return Path.home() / ".local" / "share" / "dev-ipa-code" / "extensions"


__all__ = ["default_extensions_dir"]
