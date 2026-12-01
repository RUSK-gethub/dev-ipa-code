"""``dsap clean`` - remove generated build output safely."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from dsap.config import load_project
from dsap.core.console import Console
from dsap.core.errors import CleanError
from dsap.core.fs import is_reparse_point, require_within


def _candidate_paths(project_root: Path, configured_output: str) -> list[tuple[str, Path]]:
    candidates = [
        ("configured output", project_root / configured_output),
        ("build directory", project_root / "build"),
    ]
    unique: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    for label, path in candidates:
        resolved = path.resolve()
        if resolved not in seen:
            unique.append((label, path))
            seen.add(resolved)
    return unique


def run(args: argparse.Namespace, console: Console) -> int:
    project = load_project()
    removed: list[Path] = []

    for label, path in _candidate_paths(project.root, project.config.build.output):
        if is_reparse_point(path):
            raise CleanError(
                f"Refusing to clean a symbolic link or junction: {path}",
                hint="Remove the link manually after checking where it points.",
            )
        resolved = require_within(path, project.root, label=label)
        if not resolved.exists():
            continue
        if not resolved.is_dir():
            raise CleanError(
                f"Refusing to remove a non-directory: {resolved}",
                hint="Check the build.output setting in dsap.toml.",
            )

        if args.dry_run:
            console.info(f"Would remove: {resolved}")
            continue

        try:
            shutil.rmtree(resolved)
        except OSError as exc:
            raise CleanError(f"Could not remove {resolved}: {exc}") from exc
        removed.append(resolved)
        console.success(f"Removed: {resolved}")

    if not removed and not args.dry_run:
        console.info("Nothing to clean.")
    return 0
