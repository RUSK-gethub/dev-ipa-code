"""Version parsing and comparison for release checks."""

from __future__ import annotations

import re
from dataclasses import dataclass

from dsap.update.errors import InvalidVersionError

_VERSION_RE = re.compile(
    r"^[vV]?(?P<major>\d+)(?:\.(?P<minor>\d+))?(?:\.(?P<patch>\d+))?"
    r"(?:-(?P<prerelease>[0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$"
)


@dataclass(frozen=True)
class SemVer:
    """A parsed dotted version with optional pre-release identifiers."""

    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] = ()

    @property
    def is_prerelease(self) -> bool:
        return bool(self.prerelease)

    def __str__(self) -> str:
        text = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            text += "-" + ".".join(self.prerelease)
        return text


def parse_version(text: object) -> SemVer:
    """Parse ``v1.2.3``, ``1.2``, or ``1.2.3-beta.1`` into a :class:`SemVer`."""

    if not isinstance(text, str) or not text.strip():
        raise InvalidVersionError(f"Invalid version: {text!r}")
    match = _VERSION_RE.fullmatch(text.strip())
    if match is None:
        raise InvalidVersionError(f"Invalid version: {text!r}")
    prerelease_text = match.group("prerelease")
    prerelease = tuple(prerelease_text.split(".")) if prerelease_text else ()
    return SemVer(
        major=int(match.group("major")),
        minor=int(match.group("minor") or 0),
        patch=int(match.group("patch") or 0),
        prerelease=prerelease,
    )


def _compare_prerelease(left: tuple[str, ...], right: tuple[str, ...]) -> int:
    if not left and not right:
        return 0
    # A release sorts after any pre-release of the same core version.
    if not left:
        return 1
    if not right:
        return -1
    for left_part, right_part in zip(left, right, strict=False):
        if left_part == right_part:
            continue
        left_numeric = left_part.isdigit()
        right_numeric = right_part.isdigit()
        if left_numeric and right_numeric:
            return -1 if int(left_part) < int(right_part) else 1
        if left_numeric != right_numeric:
            # Numeric identifiers have lower precedence than alphanumeric ones.
            return -1 if left_numeric else 1
        return -1 if left_part < right_part else 1
    if len(left) == len(right):
        return 0
    return -1 if len(left) < len(right) else 1


def compare_versions(left: str, right: str) -> int:
    """Return -1, 0, or 1 when *left* is older than, equal to, or newer than *right*."""

    a = parse_version(left)
    b = parse_version(right)
    core_a = (a.major, a.minor, a.patch)
    core_b = (b.major, b.minor, b.patch)
    if core_a != core_b:
        return -1 if core_a < core_b else 1
    return _compare_prerelease(a.prerelease, b.prerelease)


def is_newer(candidate: str, current: str) -> bool:
    """Return True when *candidate* is a strictly newer version than *current*."""

    return compare_versions(candidate, current) > 0


__all__ = ["SemVer", "compare_versions", "is_newer", "parse_version"]
