"""Target-triple and output-path helpers shared by compiler adapters."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

IOS_ARCHITECTURE = "arm64"
RUST_IOS_TARGET = "aarch64-apple-ios"

_IOS_PREFIX_RE = re.compile(r"^ios[-_ ]?", re.IGNORECASE)
_VERSION_RE = re.compile(r"^(?P<major>\d+)(?:\.(?P<minor>\d+))?(?:\.(?P<patch>\d+))?$")
_UNSAFE_NAME_RE = re.compile(r"[^0-9A-Za-z_]")


def normalise_ios_version(value: str) -> str:
    """Return an iOS version without the ``ios`` prefix, always MAJOR.MINOR."""

    text = _IOS_PREFIX_RE.sub("", value.strip())
    match = _VERSION_RE.fullmatch(text)
    if match is None:
        raise ValueError(f"invalid iOS target: {value!r}")

    major = int(match.group("major"))
    minor = int(match.group("minor") or 0)
    patch = int(match.group("patch") or 0)
    if patch:
        return f"{major}.{minor}.{patch}"
    return f"{major}.{minor}"


def apple_target_triple(target: str) -> str:
    """Build a clang/Swift Apple triple such as ``arm64-apple-ios17.0``."""

    return f"{IOS_ARCHITECTURE}-apple-ios{normalise_ios_version(target)}"


def sanitize_identifier(value: str, *, fallback: str = "App") -> str:
    """Turn a project name into a stable Swift module or Rust crate name."""

    cleaned = _UNSAFE_NAME_RE.sub("_", value.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        return fallback
    if cleaned[0].isdigit():
        cleaned = f"_{cleaned}"
    return cleaned[:120]


def source_relative_path(source: Path, project_root: Path | None) -> Path:
    """Return a source path relative to the project root when possible."""

    if project_root is not None:
        try:
            relative = source.resolve().relative_to(project_root.resolve())
        except ValueError:
            relative = Path(source.name)
    else:
        relative = Path(source.name)

    if relative.is_absolute() or ".." in relative.parts:
        relative = Path(source.name)
    return relative


def object_relative_path(source: Path, project_root: Path | None) -> Path:
    """Map a source path to a stable relative object path."""

    return source_relative_path(source, project_root).with_suffix(".o")


def object_paths(
    sources: tuple[Path, ...],
    output_directory: Path,
    project_root: Path | None,
) -> tuple[Path, ...]:
    """Return object paths, retaining the extension when names would collide."""

    source_paths = [source_relative_path(source, project_root) for source in sources]
    object_relative_paths = [path.with_suffix(".o") for path in source_paths]
    counts = Counter(path.as_posix().casefold() for path in object_relative_paths)
    objects: list[Path] = []
    for source_path, object_path in zip(source_paths, object_relative_paths, strict=True):
        if counts[object_path.as_posix().casefold()] > 1:
            object_path = object_path.with_name(f"{source_path.name}.o")
        objects.append(output_directory / object_path)
    return tuple(objects)


def unique_directories(paths: tuple[Path, ...]) -> tuple[Path, ...]:
    """Deduplicate directories case-insensitively, preserving order."""

    seen: set[str] = set()
    unique: list[Path] = []
    for path in paths:
        key = str(path.resolve()).casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(path)
    return tuple(unique)
