"""Filesystem helpers with conservative path checks."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from dsap.core.errors import CleanError


def format_size(size: int) -> str:
    """Format a byte count using the units shown in the specification."""

    if size < 0:
        raise ValueError("size must not be negative")
    if size < 1024:
        return f"{size} B"
    value = float(size)
    for unit in ("KB", "MB", "GB", "TB"):
        value /= 1024.0
        if value < 1024.0 or unit == "TB":
            return f"{value:.2f} {unit}"
    raise AssertionError("unreachable")


def is_reparse_point(path: Path) -> bool:
    """Return True for symlinks, junctions, and other reparse points.

    ``Path.is_symlink()`` alone does not detect Windows junctions on Python 3.11.
    """

    if path.is_symlink():
        return True
    try:
        metadata = os.lstat(path)
    except OSError:
        return False
    attributes = getattr(metadata, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & reparse_flag)


def require_within(path: Path, root: Path, *, label: str) -> Path:
    """Resolve *path* and refuse it if it escapes *root*.

    ``Path.resolve()`` follows symlinks and junctions, which keeps the check
    meaningful on Windows as well.
    """

    resolved_root = root.resolve()
    resolved_path = path.resolve()
    if resolved_path == resolved_root or not resolved_path.is_relative_to(resolved_root):
        raise CleanError(
            f"Refusing to operate on {label} outside the project root: {path}",
            hint="Paths in dsap.toml must stay inside the project directory.",
        )
    return resolved_path
