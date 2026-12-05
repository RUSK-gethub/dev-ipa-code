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
_LINK_ITEM_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.+-]*$")
_LIBRARY_SUFFIXES = (".tbd", ".dylib", ".a")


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


def _validate_link_names(value: list[str], field_name: str, *, suffix: str) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for raw in value:
        name = raw.strip()
        if suffix:
            if name.lower().endswith(suffix):
                name = name[: -len(suffix)]
        else:
            if name.lower().startswith("lib"):
                name = name[3:]
            for library_suffix in _LIBRARY_SUFFIXES:
                if name.lower().endswith(library_suffix):
                    name = name[: -len(library_suffix)]
                    break
        if not name or not _LINK_ITEM_RE.fullmatch(name):
            raise ValueError(
                f"{field_name} entries must be names such as 'UIKit' or 'z' "
                "without paths or linker flags"
            )
        key = name.casefold()
        if key in seen:
            raise ValueError(f"{field_name} must not contain duplicates")
        seen.add(key)
        names.append(name)
    return names


class LinkerSection(_StrictModel):
    """Declared frameworks, libraries, and their project-relative search paths."""

    frameworks: list[str] = Field(default_factory=list)
    libraries: list[str] = Field(default_factory=list)
    framework_search_paths: list[str] = Field(default_factory=list)
    library_search_paths: list[str] = Field(default_factory=list)

    @field_validator("frameworks")
    @classmethod
    def _validate_frameworks(cls, value: list[str]) -> list[str]:
        return _validate_link_names(value, "linker.frameworks", suffix=".framework")

    @field_validator("libraries")
    @classmethod
    def _validate_libraries(cls, value: list[str]) -> list[str]:
        return _validate_link_names(value, "linker.libraries", suffix="")

    @field_validator("framework_search_paths")
    @classmethod
    def _validate_framework_search_paths(cls, value: list[str]) -> list[str]:
        return [_validate_relative_path(item, "linker.framework_search_paths") for item in value]

    @field_validator("library_search_paths")
    @classmethod
    def _validate_library_search_paths(cls, value: list[str]) -> list[str]:
        return [_validate_relative_path(item, "linker.library_search_paths") for item in value]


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
    linker: LinkerSection = Field(default_factory=LinkerSection)
    compiler: CompilerSection = Field(default_factory=CompilerSection)
    logging: LoggingSection = Field(default_factory=LoggingSection)
