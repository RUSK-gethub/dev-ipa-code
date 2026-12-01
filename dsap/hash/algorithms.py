"""Supported hash algorithms."""

from __future__ import annotations

from dataclasses import dataclass

from dsap.core.errors import UsageError


@dataclass(frozen=True)
class HashAlgorithm:
    name: str
    label: str
    hex_length: int


_ALGORITHMS: dict[str, HashAlgorithm] = {
    "sha1": HashAlgorithm(name="sha1", label="SHA-1", hex_length=40),
    "sha256": HashAlgorithm(name="sha256", label="SHA-256", hex_length=64),
}

SUPPORTED_ALGORITHMS: tuple[str, ...] = tuple(_ALGORITHMS)
DEFAULT_ALGORITHM = "sha256"


def get_algorithm(name: str) -> HashAlgorithm:
    try:
        return _ALGORITHMS[name.lower()]
    except KeyError as exc:
        supported = ", ".join(SUPPORTED_ALGORITHMS)
        raise UsageError(
            f"Unsupported hash algorithm: {name}",
            hint=f"Supported algorithms: {supported}",
        ) from exc
