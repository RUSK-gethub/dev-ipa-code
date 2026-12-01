"""Build target parsing and validation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal, TypeAlias

from dsap.config.models import ProjectConfig
from dsap.core.errors import ConfigError, UsageError

BuildConfiguration: TypeAlias = Literal["debug", "release"]

_TARGET_RE = re.compile(
    r"^ios[-_ ]?(?P<major>\d+)(?:\.(?P<minor>\d+))?(?:\.(?P<patch>\d+))?$",
    re.IGNORECASE,
)
_VERSION_RE = re.compile(r"^(?P<major>\d+)(?:\.(?P<minor>\d+))?(?:\.(?P<patch>\d+))?$")

MINIMUM_IOS_VERSION = "17.0"


@dataclass(frozen=True)
class BuildTarget:
    """A validated iOS build target."""

    platform: str
    version: str
    raw: str

    def to_dict(self) -> dict[str, str]:
        return {
            "platform": self.platform,
            "version": self.version,
            "raw": self.raw,
        }


def version_tuple(value: str) -> tuple[int, int, int]:
    """Convert ``MAJOR[.MINOR[.PATCH]]`` into a comparable tuple."""

    match = _VERSION_RE.fullmatch(value.strip())
    if match is None:
        raise UsageError(
            f"Invalid iOS version: {value!r}",
            hint="Use a numeric version such as 17.0 or 18.1.2.",
        )
    return (
        int(match.group("major")),
        int(match.group("minor") or 0),
        int(match.group("patch") or 0),
    )


def format_version(parts: tuple[int, int, int]) -> str:
    major, minor, patch = parts
    if patch:
        return f"{major}.{minor}.{patch}"
    return f"{major}.{minor}"


def parse_target(value: str) -> BuildTarget:
    """Parse a target such as ``ios17`` or ``ios18.1``."""

    stripped = value.strip()
    match = _TARGET_RE.fullmatch(stripped)
    if match is None:
        raise UsageError(
            f"Invalid target: {value!r}",
            hint="Use an iOS target such as 'ios17' or 'ios18.1'.",
        )

    parts = (
        int(match.group("major")),
        int(match.group("minor") or 0),
        int(match.group("patch") or 0),
    )
    version = format_version(parts)
    if parts < version_tuple(MINIMUM_IOS_VERSION):
        raise UsageError(
            f"Unsupported target: {value!r}",
            hint=f"Dev ipa code targets iOS {MINIMUM_IOS_VERSION} and later.",
        )
    return BuildTarget(platform="ios", version=version, raw=stripped)


def resolve_target(
    config: ProjectConfig,
    override: str | None = None,
) -> BuildTarget:
    """Combine the project target with an optional CLI override."""

    configured = version_tuple(config.target.minimum_version)
    minimum = version_tuple(MINIMUM_IOS_VERSION)
    if configured < minimum:
        raise ConfigError(
            f"Unsupported project target: iOS {config.target.minimum_version}",
            hint=(
                f"Dev ipa code targets iOS {MINIMUM_IOS_VERSION} and later. "
                "Update target.minimum_version in dsap.toml."
            ),
        )

    if override is None:
        return BuildTarget(
            platform=config.target.platform,
            version=format_version(configured),
            raw=config.target.minimum_version,
        )

    parsed = parse_target(override)
    if version_tuple(parsed.version) < configured:
        raise UsageError(
            f"Target {parsed.raw!r} is below the project minimum iOS {format_version(configured)}.",
            hint="Use a target at or above target.minimum_version in dsap.toml.",
        )
    return parsed


def resolve_configuration(
    config: ProjectConfig,
    override: str | None = None,
) -> BuildConfiguration:
    """Return the selected build configuration, validating CLI input."""

    if override is None:
        return config.build.configuration
    if override == "debug":
        return "debug"
    if override == "release":
        return "release"
    raise UsageError(
        f"Invalid build configuration: {override!r}",
        hint="Use 'debug' or 'release'.",
    )
