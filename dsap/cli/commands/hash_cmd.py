"""``dsap hash`` - stream SHA-1 / SHA-256 generation and verification."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import IO

from dsap.core.console import Console
from dsap.core.errors import HashError, UsageError
from dsap.core.exit_codes import ExitCode
from dsap.core.fs import format_size
from dsap.hash import (
    DEFAULT_ALGORITHM,
    SUPPORTED_ALGORITHMS,
    FileHashes,
    HashVerificationResult,
    get_algorithm,
    hash_file,
    manifest_from_hashes,
    normalise_expected_hash,
    verify_file,
    write_checksum_manifest,
)


class _Progress:
    def __init__(self, stream: IO[str], enabled: bool) -> None:
        self.stream = stream
        self.enabled = enabled
        self._last_percent = -1
        self._current: Path | None = None

    def __call__(self, path: Path, done: int, total: int) -> None:
        if not self.enabled or total <= 0:
            return
        if path != self._current:
            self._current = path
            self._last_percent = -1

        percent = min(100, (done * 100) // total)
        if percent == self._last_percent:
            return
        self._last_percent = percent
        self.stream.write(f"\rHashing {path.name}: {percent:3d}%")
        self.stream.flush()
        if done >= total:
            self.stream.write("\n")
            self.stream.flush()


def _selected_algorithms(args: argparse.Namespace) -> tuple[str, ...]:
    if args.all:
        if args.algorithm is not None:
            raise UsageError("Use either --all or --algorithm, not both.")
        return tuple(SUPPORTED_ALGORITHMS)
    return (args.algorithm or DEFAULT_ALGORITHM,)


def _print_generated(console: Console, result: FileHashes, algorithms: tuple[str, ...]) -> None:
    console.print(f"File: {result.path}")
    console.print(f"Size: {format_size(result.size)}")
    console.blank()
    for algorithm_name in algorithms:
        algorithm = get_algorithm(algorithm_name)
        console.print(f"{algorithm.label}:")
        console.print(result.hashes[algorithm.name])
        console.blank()
    console.print("Status: HASH GENERATED")


def _print_verification(
    console: Console,
    result: HashVerificationResult,
) -> None:
    console.print(f"File: {result.path}")
    console.print(f"Algorithm: {result.algorithm.label}")
    console.print(f"Expected: {result.expected}")
    console.print(f"Actual:   {result.actual}")
    console.print(f"Verification: {'MATCH' if result.matches else 'MISMATCH'}")
    console.print(f"Status: {'HASH VERIFIED' if result.matches else 'HASH MISMATCH'}")


def _run_generate(args: argparse.Namespace, console: Console) -> int:
    algorithms = _selected_algorithms(args)
    checksums = getattr(args, "checksums", None)
    base_dir = Path(args.base_dir) if getattr(args, "base_dir", None) else None

    if checksums is None and base_dir is not None:
        raise UsageError(
            "--base-dir is only valid with --checksums.",
            hint="Usage: dsap hash FILE --checksums checksums.txt --base-dir DIR",
        )
    if checksums is not None and args.all:
        raise UsageError(
            "--checksums records one digest per file; choose --algorithm sha1 or sha256 "
            "instead of --all.",
        )

    quiet = bool(getattr(args, "quiet", False))
    progress = _Progress(
        console.error_stream,
        enabled=(
            not args.no_progress
            and not quiet
            and bool(getattr(console.error_stream, "isatty", lambda: False)())
        ),
    )

    results: list[FileHashes] = []
    had_error = False
    for value in args.paths:
        try:
            results.append(hash_file(Path(value), algorithms, progress=progress))
        except HashError as exc:
            console.error(exc.message)
            had_error = True

    manifest_path: Path | None = None
    if checksums is not None:
        if had_error:
            console.error(
                "Checksum manifest was not written because one or more files could not be hashed."
            )
        else:
            manifest = manifest_from_hashes(results, algorithms, base_dir=base_dir)
            manifest_path = write_checksum_manifest(Path(checksums), manifest)

    if args.json:
        console.json([result.to_dict() for result in results])
    elif quiet:
        for result in results:
            for algorithm in algorithms:
                console.print(f"{result.hashes[algorithm]}  {result.path}")
    else:
        if results:
            console.heading("Dev ipa code Hash Utility")
            console.blank()
        for index, result in enumerate(results):
            if index:
                console.blank()
            _print_generated(console, result, algorithms)
        if manifest_path is not None:
            console.blank()
            console.success(f"Checksum manifest written: {manifest_path}")

    return int(ExitCode.ERROR) if had_error else int(ExitCode.OK)


def _run_verify(args: argparse.Namespace, console: Console, files: list[str]) -> int:
    if not files:
        raise UsageError(
            "No file supplied for verification.",
            hint="Usage: dsap hash verify FILE --value EXPECTED_HASH",
        )
    if args.value is None:
        raise UsageError(
            "Verification requires --value EXPECTED_HASH.",
            hint="Usage: dsap hash verify FILE --value EXPECTED_HASH",
        )
    if args.all:
        raise UsageError("--all cannot be used with hash verify; choose one algorithm.")
    if getattr(args, "checksums", None) is not None or getattr(args, "base_dir", None) is not None:
        raise UsageError("--checksums and --base-dir are only valid with hash generation.")

    algorithm = get_algorithm(args.algorithm or DEFAULT_ALGORITHM)
    expected = normalise_expected_hash(args.value, algorithm)
    quiet = bool(getattr(args, "quiet", False))
    progress = _Progress(
        console.error_stream,
        enabled=(
            not args.no_progress
            and not quiet
            and bool(getattr(console.error_stream, "isatty", lambda: False)())
        ),
    )

    results: list[HashVerificationResult] = []
    had_error = False
    for value in files:
        try:
            results.append(verify_file(Path(value), algorithm.name, expected, progress=progress))
        except HashError as exc:
            console.error(exc.message)
            had_error = True

    if args.json:
        console.json([result.to_dict() for result in results])
    elif quiet:
        for result in results:
            console.print(f"{'MATCH' if result.matches else 'MISMATCH'}  {result.path}")
    else:
        if results:
            console.heading("Dev ipa code Hash Utility")
            console.blank()
        for index, result in enumerate(results):
            if index:
                console.blank()
            _print_verification(console, result)

    if had_error:
        return int(ExitCode.ERROR)
    if any(not result.matches for result in results):
        return int(ExitCode.VERIFICATION_FAILED)
    return int(ExitCode.OK)


def run(args: argparse.Namespace, console: Console) -> int:
    paths: list[str] = list(args.paths)
    verify_mode = bool(paths) and paths[0].lower() == "verify"

    if verify_mode:
        return _run_verify(args, console, paths[1:])

    if args.value is not None:
        raise UsageError(
            "--value is only valid with the verify form.",
            hint="Usage: dsap hash verify FILE --value EXPECTED_HASH",
        )
    return _run_generate(args, console)
