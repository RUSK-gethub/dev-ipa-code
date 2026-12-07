"""Validation for ``extension.json`` manifests.

The manifest is untrusted input.  Validation is deliberately strict: unknown
fields are rejected, paths must stay inside the extension directory, and
symlinks/junctions are refused before any extension code is imported.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from dsap.core.errors import CleanError
from dsap.core.fs import is_reparse_point, require_within
from dsap.extensions.errors import ExtensionManifestError
from dsap.extensions.permissions import Permission

MANIFEST_FILENAME = "extension.json"
SUPPORTED_API_VERSION = 1
MAX_MANIFEST_BYTES = 64 * 1024

_ID_PATTERN = r"^[a-z0-9]+(?:[._-][a-z0-9]+)*$"
_VERSION_PATTERN = r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
_LICENSE_PATTERN = r"^[A-Za-z0-9.+-]+$"
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{index}" for index in range(1, 10)),
        *(f"lpt{index}" for index in range(1, 10)),
    }
)


class ExtensionManifest(BaseModel):
    """The validated contents of one ``extension.json`` file."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
    )

    id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    name: str = Field(min_length=1, max_length=100)
    version: str = Field(pattern=_VERSION_PATTERN)
    author: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    main: str = Field(min_length=1, max_length=260)
    api_version: int
    license: str = Field(min_length=1, max_length=64, pattern=_LICENSE_PATTERN)
    permissions: tuple[Permission, ...] = Field(default_factory=tuple)

    @field_validator("name", "author", "description")
    @classmethod
    def _reject_control_characters(cls, value: str) -> str:
        if _CONTROL_CHARACTERS.search(value):
            raise ValueError("must not contain control characters")
        return value

    @field_validator("main")
    @classmethod
    def _validate_main(cls, value: str) -> str:
        if _CONTROL_CHARACTERS.search(value):
            raise ValueError("main must not contain control characters")
        if "\\" in value:
            raise ValueError("main must use '/' separators")
        if ":" in value:
            raise ValueError("main must not contain a drive letter or alternate data stream")
        path = PurePosixPath(value)
        if path.is_absolute():
            raise ValueError("main must be a relative path")
        segments = value.split("/")
        if not segments or any(segment in {"", ".", ".."} for segment in segments):
            raise ValueError("main must not contain empty, '.' or '..' segments")
        for segment in segments:
            if segment.endswith((" ", ".")):
                raise ValueError("main must not contain Windows-unsafe path segments")
            if segment.split(".", 1)[0].lower() in _WINDOWS_RESERVED_NAMES:
                raise ValueError("main must not contain Windows-reserved names")
        if path.suffix.lower() != ".py":
            raise ValueError("main must point to a .py file")
        return value

    @field_validator("api_version", mode="before")
    @classmethod
    def _validate_api_version(cls, value: object) -> int:
        if isinstance(value, bool):
            raise ValueError("api_version must be an integer")
        if isinstance(value, int):
            version = value
        elif isinstance(value, str) and value.isdigit():
            version = int(value)
        else:
            raise ValueError("api_version must be an integer or numeric string")
        if version != SUPPORTED_API_VERSION:
            raise ValueError(
                f"unsupported extension API version {version}; "
                f"this release supports API version {SUPPORTED_API_VERSION}"
            )
        return version

    @field_validator("permissions")
    @classmethod
    def _reject_duplicate_permissions(cls, value: tuple[Permission, ...]) -> tuple[Permission, ...]:
        if len(set(value)) != len(value):
            raise ValueError("permissions must not contain duplicates")
        return value

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serialisable representation."""

        return self.model_dump(mode="json")


@dataclass(frozen=True, slots=True)
class ValidatedExtension:
    """A manifest and its resolved, safe entry-point paths."""

    manifest: ExtensionManifest
    root: Path
    manifest_path: Path
    main_path: Path


def _format_validation_error(exc: ValidationError) -> str:
    details: list[str] = []
    for error in exc.errors()[:5]:
        location = ".".join(str(part) for part in error["loc"])
        message = str(error["msg"])
        details.append(f"{location}: {message}" if location else message)
    return "; ".join(details)


def load_manifest(path: Path) -> ExtensionManifest:
    """Read and validate one manifest file."""

    if is_reparse_point(path):
        raise ExtensionManifestError(
            f"Refusing to read extension manifest through a symlink or junction: {path}",
            hint="Extension manifests must be regular files inside the extension directory.",
        )
    if not path.is_file():
        raise ExtensionManifestError(
            f"Extension manifest was not found: {path}",
            hint=f"Each extension directory must contain {MANIFEST_FILENAME}.",
        )
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise ExtensionManifestError(f"Could not inspect extension manifest {path}: {exc}") from exc
    if size > MAX_MANIFEST_BYTES:
        raise ExtensionManifestError(
            f"Extension manifest is too large ({size} bytes): {path}",
            hint=f"The manifest must be at most {MAX_MANIFEST_BYTES} bytes.",
        )

    try:
        raw = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ExtensionManifestError(
            f"Could not read extension manifest {path}: {exc}",
            hint="The manifest must be a UTF-8 JSON file.",
        ) from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ExtensionManifestError(
            f"Extension manifest is not valid JSON ({path}): {exc.msg} "
            f"at line {exc.lineno}, column {exc.colno}.",
        ) from exc

    if not isinstance(payload, dict):
        raise ExtensionManifestError(
            f"Extension manifest must contain a JSON object: {path}",
        )

    try:
        return ExtensionManifest.model_validate(payload)
    except ValidationError as exc:
        raise ExtensionManifestError(
            f"Invalid extension manifest {path}: {_format_validation_error(exc)}",
            hint="Check the required fields, API version, permissions, and main path.",
        ) from exc


def _resolve_entry_point(root: Path, relative: str) -> Path:
    parts = PurePosixPath(relative).parts
    current = root
    for part in parts:
        current = current / part
        if is_reparse_point(current):
            raise ExtensionManifestError(
                f"Refusing an extension entry point through a symlink or junction: {current}",
                hint="The main file and every parent directory must be regular filesystem entries.",
            )

    try:
        resolved = require_within(current, root, label="extension entry point")
    except CleanError as exc:
        raise ExtensionManifestError(
            f"Extension entry point escapes the extension directory: {relative}",
            hint="main must be a relative path that stays inside the extension directory.",
        ) from exc

    if not resolved.is_file():
        raise ExtensionManifestError(
            f"Extension entry point does not exist: {resolved}",
            hint="main must point to a Python file that is present in the extension directory.",
        )
    return resolved


def validate_extension_directory(root: Path) -> ValidatedExtension:
    """Validate one extension directory and return its safe paths."""

    if is_reparse_point(root):
        raise ExtensionManifestError(
            f"Refusing an extension directory that is a symlink or junction: {root}",
            hint="Install a regular directory instead of a link or junction.",
        )
    if not root.is_dir():
        raise ExtensionManifestError(f"Extension directory was not found: {root}")

    manifest_path = root / MANIFEST_FILENAME
    manifest = load_manifest(manifest_path)
    main_path = _resolve_entry_point(root, manifest.main)
    return ValidatedExtension(
        manifest=manifest,
        root=root.resolve(),
        manifest_path=manifest_path.resolve(),
        main_path=main_path,
    )


__all__ = [
    "MANIFEST_FILENAME",
    "MAX_MANIFEST_BYTES",
    "SUPPORTED_API_VERSION",
    "ExtensionManifest",
    "ValidatedExtension",
    "load_manifest",
    "validate_extension_directory",
]
