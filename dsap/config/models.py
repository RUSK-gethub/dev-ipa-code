"""Validated data model for ``dsap.toml``."""

from __future__ import annotations

import re
from pathlib import PureWindowsPath
from typing import Literal, TypeAlias

from pydantic import BaseModel, ConfigDict, Field, field_validator

LanguageName: TypeAlias = Literal["swift", "c", "cpp", "objc", "rust", "csharp"]
LogLevel: TypeAlias = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

SUPPORTED_LANGUAGES: tuple[str, ...] = ("swift", "c", "cpp", "objc", "rust", "csharp")

_BUNDLE_ID_RE = re.compile(r"^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
_IOS_VERSION_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


def _validate_relative_path(value: str, field_name: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")

    windows_path = PureWindowsPath(value)
    if (
        windows_path.is_absolute()
        or windows_path.drive
        or windows_path.root
        or any(part == ".." for part in windows_path.parts)
        or ":" in value
    ):
        raise ValueError(f"{field_name} must be a relative path inside the project")

    if value in {".", ""}:
        raise ValueError(f"{field_name} must not point at the project root")
    return value


class ProjectSection(_StrictModel):
    name: str = Field(min_length=1, max_length=128)
    bundle_id: str
    version: str = "0.1.0"

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("project.name must not be blank")
        return value

    @field_validator("bundle_id")
    @classmethod
    def _validate_bundle_id(cls, value: str) -> str:
        value = value.strip()
        if not _BUNDLE_ID_RE.fullmatch(value):
            raise ValueError(
                "project.bundle_id must look like 'com.example.app' "
                "(letters, digits, and hyphens separated by dots)"
            )
        return value

    @field_validator("version")
    @classmethod
    def _validate_version(cls, value: str) -> str:
        value = value.strip()
        if not _VERSION_RE.fullmatch(value):
            raise ValueError("project.version must use MAJOR.MINOR.PATCH format")
        return value


class TargetSection(_StrictModel):
    platform: Literal["ios"] = "ios"
    minimum_version: str = "17.0"

    @field_validator("minimum_version")
    @classmethod
    def _validate_minimum_version(cls, value: str) -> str:
        value = value.strip()
        if not _IOS_VERSION_RE.fullmatch(value):
            raise ValueError("target.minimum_version must look like '17.0'")
        return value


class BuildSection(_StrictModel):
    configuration: Literal["debug", "release"] = "release"
    output: str = "dist"

    @field_validator("output")
    @classmethod
    def _validate_output(cls, value: str) -> str:
        return _validate_relative_path(value, "build.output")


def _default_languages() -> list[LanguageName]:
    return ["swift", "c", "cpp", "objc"]


class LanguagesSection(_StrictModel):
    enabled: list[LanguageName] = Field(
        default_factory=_default_languages,
        min_length=1,
    )

    @field_validator("enabled")
    @classmethod
    def _validate_unique(cls, value: list[LanguageName]) -> list[LanguageName]:
        if len(set(value)) != len(value):
            raise ValueError("languages.enabled must not contain duplicates")
        return value


class ResourcesSection(_StrictModel):
    directory: str = "Resources"

    @field_validator("directory")
    @classmethod
    def _validate_directory(cls, value: str) -> str:
        return _validate_relative_path(value, "resources.directory")


class CompilerSection(_StrictModel):
    strict: bool = True


class LoggingSection(_StrictModel):
    level: LogLevel = "INFO"

    @field_validator("level", mode="before")
    @classmethod
    def _normalise_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class ProjectConfig(_StrictModel):
    project: ProjectSection
    target: TargetSection = Field(default_factory=TargetSection)
    build: BuildSection = Field(default_factory=BuildSection)
    languages: LanguagesSection = Field(default_factory=LanguagesSection)
    resources: ResourcesSection = Field(default_factory=ResourcesSection)
    compiler: CompilerSection = Field(default_factory=CompilerSection)
    logging: LoggingSection = Field(default_factory=LoggingSection)
