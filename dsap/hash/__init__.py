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

__all__ = [
    "DEFAULT_ALGORITHM",
    "SUPPORTED_ALGORITHMS",
    "FileHashes",
    "HashAlgorithm",
    "HashVerificationResult",
    "get_algorithm",
    "hash_file",
    "hash_files",
    "normalise_expected_hash",
    "verify_file",
]
