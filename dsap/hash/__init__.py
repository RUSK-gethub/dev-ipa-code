"""SHA-1 / SHA-256 generation and verification."""

from __future__ import annotations

from dsap.hash.algorithms import (
    DEFAULT_ALGORITHM,
    SUPPORTED_ALGORITHMS,
    HashAlgorithm,
    get_algorithm,
)
from dsap.hash.core import (
    FileHashes,
    HashVerificationResult,
    hash_file,
    hash_files,
    normalise_expected_hash,
    verify_file,
)
from dsap.hash.manifest import (
    ChecksumLine,
    ChecksumManifest,
    build_checksum_manifest,
    manifest_from_hashes,
    write_checksum_manifest,
    write_checksums,
)

__all__ = [
    "DEFAULT_ALGORITHM",
    "SUPPORTED_ALGORITHMS",
    "ChecksumLine",
    "ChecksumManifest",
    "FileHashes",
    "HashAlgorithm",
    "HashVerificationResult",
    "build_checksum_manifest",
    "get_algorithm",
    "hash_file",
    "hash_files",
    "manifest_from_hashes",
    "normalise_expected_hash",
    "verify_file",
    "write_checksum_manifest",
    "write_checksums",
]
