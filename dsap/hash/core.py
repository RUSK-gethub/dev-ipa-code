"""Streaming file hashing and verification."""

from __future__ import annotations

import hashlib
import hmac
import string
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dsap.core.errors import HashError, InvalidHashValueError
from dsap.hash.algorithms import DEFAULT_ALGORITHM, HashAlgorithm, get_algorithm

ProgressCallback = Callable[[Path, int, int], None]


@dataclass(frozen=True)
class FileHashes:
    path: Path
    size: int
    hashes: dict[str, str]
    duration_seconds: float

    def get(self, algorithm: str) -> str:
        return self.hashes[get_algorithm(algorithm).name]

    def to_dict(self) -> dict[str, Any]:
        return {
            "file": str(self.path),
            "size_bytes": self.size,
            "hashes": dict(self.hashes),
            "duration_seconds": round(self.duration_seconds, 3),
            "status": "generated",
        }


@dataclass(frozen=True)
class HashVerificationResult:
    path: Path
    algorithm: HashAlgorithm
    expected: str
    actual: str
    matches: bool
    size: int = 0
    duration_seconds: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "file": str(self.path),
            "algorithm": self.algorithm.name,
            "expected": self.expected,
            "actual": self.actual,
            "match": self.matches,
            "size_bytes": self.size,
            "duration_seconds": round(self.duration_seconds, 3),
            "status": "match" if self.matches else "mismatch",
        }


def normalise_algorithms(algorithms: Sequence[str]) -> tuple[HashAlgorithm, ...]:
    """Validate, de-duplicate, and preserve the requested algorithm order."""

    if not algorithms:
        raise ValueError("at least one algorithm is required")

    selected: list[HashAlgorithm] = []
    seen: set[str] = set()
    for name in algorithms:
        algorithm = get_algorithm(name)
        if algorithm.name not in seen:
            selected.append(algorithm)
            seen.add(algorithm.name)
    return tuple(selected)


def hash_file(
    path: Path,
    algorithms: Sequence[str] = (DEFAULT_ALGORITHM,),
    *,
    chunk_size: int = 1024 * 1024,
    progress: ProgressCallback | None = None,
) -> FileHashes:
    """Hash a file without loading the whole file into memory."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    selected = normalise_algorithms(algorithms)
    source = Path(path)

    if not source.exists():
        raise HashError(f"File not found: {source}")
    if not source.is_file():
        raise HashError(f"Not a regular file: {source}")

    try:
        total = source.stat().st_size
    except OSError as exc:
        raise HashError(f"Could not read file metadata for {source}: {exc}") from exc

    hashers = {algorithm.name: hashlib.new(algorithm.name) for algorithm in selected}
    processed = 0
    started = time.perf_counter()

    try:
        with source.open("rb") as handle:
            while chunk := handle.read(chunk_size):
                for hasher in hashers.values():
                    hasher.update(chunk)
                processed += len(chunk)
                if progress is not None:
                    progress(source, processed, total)
    except OSError as exc:
        raise HashError(f"Could not read {source}: {exc}") from exc

    duration = time.perf_counter() - started
    return FileHashes(
        path=source,
        size=processed,
        hashes={name: digest.hexdigest() for name, digest in hashers.items()},
        duration_seconds=duration,
    )


def hash_files(
    paths: Sequence[Path],
    algorithms: Sequence[str] = (DEFAULT_ALGORITHM,),
    *,
    chunk_size: int = 1024 * 1024,
    progress: ProgressCallback | None = None,
) -> list[FileHashes]:
    """Hash multiple files in order using the same streaming settings.

    An error for any file is propagated so callers can decide whether to stop
    the batch or report the failure and continue.  The CLI reports per-file
    failures and continues with the remaining inputs.
    """

    return [hash_file(path, algorithms, chunk_size=chunk_size, progress=progress) for path in paths]


def normalise_expected_hash(value: str, algorithm: HashAlgorithm) -> str:
    """Validate and normalise a user-supplied hexadecimal digest."""

    normalised = value.strip().lower()
    if normalised.startswith("0x"):
        normalised = normalised[2:]

    if len(normalised) != algorithm.hex_length:
        raise InvalidHashValueError(
            f"{algorithm.label} values must be {algorithm.hex_length} hexadecimal characters.",
            hint=f"Received {len(normalised)} characters.",
        )
    if any(character not in string.hexdigits for character in normalised):
        raise InvalidHashValueError(
            f"{algorithm.label} value contains non-hexadecimal characters.",
        )
    return normalised


def verify_file(
    path: Path,
    algorithm: str,
    expected: str,
    *,
    chunk_size: int = 1024 * 1024,
    progress: ProgressCallback | None = None,
) -> HashVerificationResult:
    selected = get_algorithm(algorithm)
    normalised = normalise_expected_hash(expected, selected)
    file_hashes = hash_file(
        path,
        (selected.name,),
        chunk_size=chunk_size,
        progress=progress,
    )
    actual = file_hashes.hashes[selected.name]

    return HashVerificationResult(
        path=file_hashes.path,
        algorithm=selected,
        expected=normalised,
        actual=actual,
        matches=hmac.compare_digest(actual, normalised),
        size=file_hashes.size,
        duration_seconds=file_hashes.duration_seconds,
    )
