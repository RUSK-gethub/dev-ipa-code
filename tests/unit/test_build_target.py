from __future__ import annotations

import pytest
from dsap.build import (
    format_version,
    parse_target,
    resolve_configuration,
    resolve_target,
    version_tuple,
)
from dsap.core.errors import ConfigError, UsageError


@pytest.mark.parametrize(
    ("value", "version"),
    [
        ("ios17", "17.0"),
        ("ios17.0", "17.0"),
        ("iOS18.1", "18.1"),
        ("ios-18.1.2", "18.1.2"),
        ("ios 19", "19.0"),
    ],
)
def test_parse_target_accepts_supported_forms(value: str, version: str) -> None:
    target = parse_target(value)
    assert target.platform == "ios"
    assert target.version == version


@pytest.mark.parametrize("value", ["17", "android17", "ios", "iosx", "ios16", "ios16.4"])
def test_parse_target_rejects_invalid_or_old_targets(value: str) -> None:
    with pytest.raises(UsageError):
        parse_target(value)


def test_version_tuple_handles_short_versions() -> None:
    assert version_tuple("17") == (17, 0, 0)
    assert version_tuple("17.1") == (17, 1, 0)
    assert version_tuple("18.1.2") == (18, 1, 2)


def test_format_version_omits_zero_patch() -> None:
    assert format_version((17, 0, 0)) == "17.0"
    assert format_version((18, 1, 2)) == "18.1.2"


def test_resolve_target_uses_project_default(project_factory) -> None:
    project = project_factory()
    target = resolve_target(project.config)
    assert target.version == "17.0"


def test_resolve_target_accepts_override_at_or_above_project_minimum(project_factory) -> None:
    project = project_factory(minimum_version="18.0")
    target = resolve_target(project.config, "ios19.1")
    assert target.version == "19.1"


def test_resolve_target_rejects_override_below_project_minimum(project_factory) -> None:
    project = project_factory(minimum_version="18.0")
    with pytest.raises(UsageError):
        resolve_target(project.config, "ios17")


def test_resolve_target_rejects_project_below_ios17(project_factory) -> None:
    project = project_factory(minimum_version="16.4")
    with pytest.raises(ConfigError):
        resolve_target(project.config)


def test_resolve_configuration_uses_default_and_override(project_factory) -> None:
    project = project_factory()
    assert resolve_configuration(project.config) == "release"
    assert resolve_configuration(project.config, "debug") == "debug"
    with pytest.raises(UsageError):
        resolve_configuration(project.config, "fast")
