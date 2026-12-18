"""Checksum manifest parsing and SHA-256 verification for downloaded updates."""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Mapping
from pathlib import Path

from dsap.hash import hash_file
from dsap.update.errors import UpdateError, UpdateVerificationError

_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def parse_checksums(text: str) -> dict[str, str]:
    """Parse ``DIGEST  FILE`` lines into a ``filename -> lowercase digest`` map."""

    entries: dict[str, str] = {}
    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            raise UpdateVerificationError(
                f"Malformed checksum line {line_number}: {raw!r}",
                hint="Expected 'SHA256_DIGEST  FILENAME' lines in checksums.txt.",
            )
        digest, name = parts
        name = name.strip()
        if name.startswith("*"):
            name = name[1:]
        if not _SHA256_RE.fullmatch(digest):
            raise UpdateVerificationError(
                f"Invalid SHA-256 digest on checksum line {line_number}: {digest!r}",
            )
        entries[name] = digest.lower()
    return entries


def expected_sha256(manifest: Mapping[str, str], filename: str) -> str:
    """Return the expected digest for *filename* from a parsed manifest."""

    digest = manifest.get(filename)
    if digest is None:
        raise UpdateVerificationError(
            f"checksums.txt does not list {filename}",
            hint="Refusing to install an asset without a published SHA-256 digest.",
        )
    return digest.lower()


def sha256_file(path: Path) -> str:
    """Return the lowercase SHA-256 digest of *path* using the shared hash core."""

    try:
        return hash_file(Path(path), ("sha256",)).hashes["sha256"].lower()
    except Exception as exc:  # HashError and filesystem errors share one message
        raise UpdateVerificationError(f"Could not hash {path}: {exc}") from exc


def verify_sha256(path: Path, expected: str) -> str:
    """Verify *path* matches *expected* and return the digest; raise on mismatch."""

    normalised = expected.strip().lower()
    if not _SHA256_RE.fullmatch(normalised):
        raise UpdateVerificationError(f"Expected digest is not a SHA-256 value: {expected!r}")
    actual = sha256_file(Path(path))
    if not hmac.compare_digest(actual, normalised):
        raise UpdateVerificationError(
            f"SHA-256 mismatch for {Path(path).name}: expected {normalised}, got {actual}",
            hint="The download was discarded; the existing installation was not changed.",
        )
    return actual


def stream_sha256(path: Path, *, chunk_size: int = 1024 * 1024) -> str:
    """Hash *path* without loading it into memory."""

    digest = hashlib.sha256()
    try:
        with Path(path).open("rb") as handle:
            while chunk := handle.read(chunk_size):
                digest.update(chunk)
    except OSError as exc:
        raise UpdateError(f"Could not read {path}: {exc}") from exc
    return digest.hexdigest()


__all__ = [
    "expected_sha256",
    "parse_checksums",
    "sha256_file",
    "stream_sha256",
    "verify_sha256",
]
