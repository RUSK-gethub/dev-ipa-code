"""Safe extraction of local extension ZIP archives.

ZIP files are untrusted input.  Extraction refuses absolute paths, parent
segments, Windows reserved names, alternate data streams, symlink entries, and
encrypted entries.  A size and entry-count budget protects against archive
bombs before any extension code is imported.
"""

from __future__ import annotations

import stat
import zipfile
from pathlib import Path

from dsap.extensions.errors import ExtensionInstallError
from dsap.extensions.manifest import MANIFEST_FILENAME

MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 2_000
MAX_PATH_LENGTH = 1_000
_READ_CHUNK_SIZE = 64 * 1024
_IGNORED_ARCHIVE_NAMES = frozenset({".DS_Store"})
_IGNORED_ARCHIVE_PREFIXES = ("__MACOSX", "__pycache__")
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


def _safe_entry_parts(name: str) -> tuple[str, ...]:
    """Validate one ZIP entry name and return its path segments."""

    if not name or "\x00" in name:
        raise ExtensionInstallError("The extension archive contains an invalid entry name.")
    if any(character < " " or character == "\x7f" for character in name):
        raise ExtensionInstallError(
            f"The extension archive contains a control character in an entry name: {name!r}"
        )
    if "\\" in name:
        raise ExtensionInstallError(f"The extension archive contains a backslash path: {name!r}")
    if ":" in name:
        raise ExtensionInstallError(
            f"The extension archive contains a drive letter or alternate data stream: {name!r}"
        )
    if len(name) > MAX_PATH_LENGTH:
        raise ExtensionInstallError("The extension archive contains an overlong path.")

    trimmed = name[:-1] if name.endswith("/") else name
    segments = tuple(trimmed.split("/"))
    if not segments or any(segment in {"", ".", ".."} for segment in segments):
        raise ExtensionInstallError(f"The extension archive contains an unsafe path: {name!r}")
    for segment in segments:
        if segment.endswith((" ", ".")):
            raise ExtensionInstallError(
                f"The extension archive contains a Windows-unsafe path: {name!r}"
            )
        stem = segment.split(".", 1)[0].lower()
        if stem in _WINDOWS_RESERVED_NAMES:
            raise ExtensionInstallError(
                f"The extension archive contains a Windows-reserved name: {name!r}"
            )
    return segments


def _entry_is_directory(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0xFFFF
    return info.is_dir() or stat.S_IFMT(mode) == stat.S_IFDIR


def _validate_entry(info: zipfile.ZipInfo) -> tuple[tuple[str, ...], bool, bool]:
    """Return path segments, directory flag, and ignored flag."""

    parts = _safe_entry_parts(info.filename)
    if parts[0] in _IGNORED_ARCHIVE_PREFIXES or parts[-1] in _IGNORED_ARCHIVE_NAMES:
        return parts, True, True

    if info.flag_bits & 0x1:
        raise ExtensionInstallError(
            f"The extension archive contains an encrypted entry: {info.filename!r}"
        )

    mode = (info.external_attr >> 16) & 0xFFFF
    file_type = stat.S_IFMT(mode)
    if file_type == stat.S_IFLNK:
        raise ExtensionInstallError(
            f"The extension archive contains a symlink entry: {info.filename!r}"
        )
    if file_type not in {0, stat.S_IFREG, stat.S_IFDIR}:
        raise ExtensionInstallError(
            f"The extension archive contains an unsupported filesystem entry: {info.filename!r}"
        )
    return parts, _entry_is_directory(info), False


def find_archive_extension_root(destination: Path) -> Path:
    """Return the directory that contains ``extension.json`` inside *destination*."""

    if (destination / MANIFEST_FILENAME).is_file():
        return destination
    children = sorted(
        (
            entry
            for entry in destination.iterdir()
            if entry.is_dir() and entry.name not in _IGNORED_ARCHIVE_PREFIXES
        ),
        key=lambda entry: entry.name.lower(),
    )
    if len(children) == 1 and (children[0] / MANIFEST_FILENAME).is_file():
        return children[0]
    raise ExtensionInstallError(
        "The extension archive must contain extension.json at its top level "
        "or inside a single top-level directory.",
    )


def extract_extension_archive(archive: Path, destination: Path) -> Path:
    """Extract *archive* into *destination* and return the extension root."""

    if not archive.is_file():
        raise ExtensionInstallError(f"Extension archive was not found: {archive}")
    try:
        archive_size = archive.stat().st_size
    except OSError as exc:
        raise ExtensionInstallError(
            f"Could not inspect extension archive {archive}: {exc}"
        ) from exc
    if archive_size > MAX_ARCHIVE_BYTES:
        raise ExtensionInstallError(
            f"Extension archive is too large ({archive_size} bytes): {archive}",
            hint=f"The archive must be at most {MAX_ARCHIVE_BYTES} bytes.",
        )

    try:
        destination.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ExtensionInstallError(
            f"Could not create the extension extraction directory {destination}: {exc}"
        ) from exc

    try:
        with zipfile.ZipFile(archive) as package:
            infos = package.infolist()
            if not infos:
                raise ExtensionInstallError("The extension archive is empty.")
            if len(infos) > MAX_ARCHIVE_ENTRIES:
                raise ExtensionInstallError(
                    f"The extension archive contains too many entries ({len(infos)}).",
                    hint=f"An archive may contain at most {MAX_ARCHIVE_ENTRIES} entries.",
                )

            validated: list[tuple[zipfile.ZipInfo, tuple[str, ...], bool]] = []
            seen: set[str] = set()
            declared_total = 0
            for info in infos:
                parts, is_directory, ignored = _validate_entry(info)
                if ignored:
                    continue
                key = "/".join(parts)
                duplicate_key = key.casefold()
                if duplicate_key in seen:
                    raise ExtensionInstallError(
                        f"The extension archive contains a duplicate entry: {key!r}"
                    )
                seen.add(duplicate_key)
                if not is_directory:
                    declared_total += info.file_size
                    if declared_total > MAX_EXTRACTED_BYTES:
                        raise ExtensionInstallError(
                            "The extension archive expands beyond the size limit.",
                            hint=(
                                "The extracted contents must be at most "
                                f"{MAX_EXTRACTED_BYTES} bytes."
                            ),
                        )
                validated.append((info, parts, is_directory))

            written_total = 0
            for info, parts, is_directory in validated:
                target = destination.joinpath(*parts)
                if is_directory:
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with package.open(info) as source, target.open("wb") as sink:
                    while chunk := source.read(_READ_CHUNK_SIZE):
                        written_total += len(chunk)
                        if written_total > MAX_EXTRACTED_BYTES:
                            raise ExtensionInstallError(
                                "The extension archive expands beyond the size limit.",
                            )
                        sink.write(chunk)
    except ExtensionInstallError:
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise ExtensionInstallError(
            f"Could not extract the extension archive {archive}: {exc}",
            hint="The archive must be a valid, unencrypted ZIP file.",
        ) from exc

    return find_archive_extension_root(destination)


__all__ = [
    "MAX_ARCHIVE_BYTES",
    "MAX_ARCHIVE_ENTRIES",
    "MAX_EXTRACTED_BYTES",
    "extract_extension_archive",
    "find_archive_extension_root",
]
