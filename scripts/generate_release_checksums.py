"""Generate and verify SHA-256 checksums for release artifacts.

The script uses the same streaming hash core and atomic manifest writer as
``dsap hash``.  It does not publish artifacts, sign them, or prove where they
came from.  A matching digest proves integrity only.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from dsap.core.errors import DsapError, UsageError
from dsap.hash import (
    SUPPORTED_ALGORITHMS,
    ChecksumManifest,
    build_checksum_manifest,
    verify_file,
    write_checksum_manifest,
)

DEFAULT_OUTPUT = Path("dist") / "checksums.txt"


def collect_artifacts(paths: Sequence[Path], *, output: Path) -> list[Path]:
    """Return regular files to hash, excluding the manifest being written."""

    requested = [Path(path) for path in paths] or [Path("dist")]
    output_resolved = Path(output).resolve()
    collected: list[Path] = []
    seen: set[Path] = set()

    for path in requested:
        if path.is_dir():
            candidates = sorted(
                (candidate for candidate in path.rglob("*") if candidate.is_file()),
                key=lambda candidate: candidate.as_posix().casefold(),
            )
        elif path.is_file():
            candidates = [path]
        else:
            raise UsageError(f"Release artifact not found: {path}")

        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved == output_resolved or candidate.name.startswith("."):
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            collected.append(candidate)

    if not collected:
        raise UsageError(
            "No release artifacts were found.",
            hint="Build the package first or pass one or more artifact paths.",
        )
    return collected


def common_base_dir(artifacts: Sequence[Path]) -> Path | None:
    """Return a common parent for manifest names, or None across drives."""

    parents = {artifact.resolve().parent for artifact in artifacts}
    if not parents:
        return None
    if len(parents) == 1:
        return next(iter(parents))
    try:
        return Path(os.path.commonpath([str(parent) for parent in parents]))
    except ValueError:
        return None


def parse_checksum_manifest(text: str) -> list[tuple[int, str, str]]:
    """Parse ``DIGEST  FILE`` lines into ``(line_number, digest, name)``."""

    entries: list[tuple[int, str, str]] = []
    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise UsageError(f"Malformed checksum manifest line {line_number}: {raw!r}")
        digest, name = parts
        if name.startswith("*"):
            name = name[1:]
        if not name:
            raise UsageError(f"Checksum manifest line {line_number} has no file name.")
        entries.append((line_number, digest, name))

    if not entries:
        raise UsageError("Checksum manifest contains no entries.")
    return entries


def _resolve_entry(root: Path, name: str) -> Path | None:
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        return None
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def verify_manifest(
    manifest_path: Path,
    *,
    algorithm: str,
    base_dir: Path | None = None,
) -> tuple[int, list[str]]:
    """Verify every manifest entry and return ``(checked, failures)``."""

    manifest_path = Path(manifest_path)
    if not manifest_path.is_file():
        raise UsageError(f"Checksum manifest not found: {manifest_path}")

    root = Path(base_dir) if base_dir is not None else manifest_path.parent
    if not root.is_dir():
        raise UsageError(f"Checksum base directory not found: {root}")

    try:
        text = manifest_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise UsageError(f"Checksum manifest is not valid UTF-8: {manifest_path}") from exc

    entries = parse_checksum_manifest(text)
    failures: list[str] = []
    for line_number, digest, name in entries:
        candidate = _resolve_entry(root, name)
        if candidate is None:
            failures.append(f"line {line_number}: unsafe path in manifest: {name!r}")
            continue
        try:
            result = verify_file(candidate, algorithm, digest)
        except DsapError as exc:
            failures.append(f"line {line_number}: {name}: {exc.message}")
            continue
        if not result.matches:
            failures.append(
                f"line {line_number}: {name}: expected {result.expected}, got {result.actual}"
            )

    return len(entries), failures


def generate_manifest(
    artifacts: Sequence[Path],
    *,
    output: Path,
    algorithm: str,
    base_dir: Path | None = None,
) -> ChecksumManifest:
    """Hash artifacts, write an atomic manifest, and return it."""

    selected_base = Path(base_dir) if base_dir is not None else common_base_dir(artifacts)
    if selected_base is None:
        raise UsageError(
            "Release artifacts do not share a common directory.",
            hint="Pass --base-dir with a directory that contains every artifact.",
        )
    manifest = build_checksum_manifest(artifacts, (algorithm,), base_dir=selected_base)
    write_checksum_manifest(output, manifest)
    return manifest


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate or verify SHA-256 checksums for release artifacts. "
            "With no artifact paths, files under dist/ are used."
        )
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help=(
            "artifact files or directories (default: dist); with --verify, "
            "one directory may name the artifact base"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="manifest path (default: dist/checksums.txt)",
    )
    parser.add_argument(
        "--algorithm",
        choices=SUPPORTED_ALGORITHMS,
        default="sha256",
        help="digest algorithm (default: sha256)",
    )
    parser.add_argument(
        "--base-dir",
        type=Path,
        help="directory used for relative names and verification",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="verify an existing manifest instead of generating one",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.verify:
            if len(args.paths) > 1:
                raise UsageError(
                    "--verify accepts at most one path: the directory containing the artifacts."
                )
            base_dir = args.base_dir
            if args.paths:
                path = args.paths[0]
                if not path.is_dir():
                    raise UsageError(
                        "--verify accepts a directory path for the artifact base, "
                        "not individual files."
                    )
                if base_dir is not None:
                    raise UsageError("Use either a verification directory or --base-dir, not both.")
                base_dir = path
            checked, failures = verify_manifest(
                args.output,
                algorithm=args.algorithm,
                base_dir=base_dir,
            )
            for failure in failures:
                print(f"[FAIL] {failure}", file=sys.stderr)
            if failures:
                print(f"[FAIL] {len(failures)} checksum entr(y/ies) failed.", file=sys.stderr)
                return 1
            print(f"[OK] Verified {checked} checksum entries in {args.output}")
            return 0

        artifacts = collect_artifacts(args.paths, output=args.output)
        manifest = generate_manifest(
            artifacts,
            output=args.output,
            algorithm=args.algorithm,
            base_dir=args.base_dir,
        )
        print(
            f"[OK] Wrote {len(manifest.lines)} checksum entries for "
            f"{len(artifacts)} artifact(s) to {args.output}"
        )
        return 0
    except DsapError as exc:
        print(f"[FAIL] {exc.message}", file=sys.stderr)
        if exc.hint:
            print(f"Hint: {exc.hint}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
