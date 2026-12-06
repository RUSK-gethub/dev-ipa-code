"""Filesystem helpers for the project tree and the built-in editor.

This module deliberately has no Qt imports.  The GUI widgets use these helpers
so file discovery, text loading, and safe writes can be tested without a display
server.  Only UTF-8 text is editable; binary and oversized files are rejected
with a user-facing error instead of being silently corrupted.
"""

from __future__ import annotations

import codecs
import contextlib
import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from dsap.core.errors import DsapError
from dsap.core.fs import is_reparse_point

MAX_EDITABLE_BYTES = 2 * 1024 * 1024
MAX_PREVIEW_CHARACTERS = 200

#: Directories that are never shown in the project tree or searched.  Build
#: output directories configured in ``dsap.toml`` are added by the caller.
IGNORED_DIRECTORY_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        ".idea",
        ".vscode",
        "build",
        "dist",
    }
)


class FileAccessError(DsapError):
    """A file could not be opened, decoded, or saved."""


@dataclass(frozen=True, slots=True)
class FileNode:
    """One entry in the project file tree."""

    name: str
    path: Path
    is_directory: bool
    children: tuple[FileNode, ...] = ()


@dataclass(frozen=True, slots=True)
class EditableFile:
    """Text loaded from disk together with its original byte conventions."""

    path: Path
    text: str
    has_bom: bool
    newline: str


def _normalised(path: Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _excluded_set(paths: Iterable[Path]) -> frozenset[str]:
    return frozenset(_normalised(path) for path in paths)


def _sort_key(node: FileNode) -> tuple[bool, str]:
    return (not node.is_directory, node.name.casefold())


def build_file_tree(
    root: Path,
    *,
    excluded_paths: Iterable[Path] = (),
    excluded_names: Iterable[str] = (),
) -> FileNode:
    """Return a deterministic tree of files and directories under *root*.

    Reparse points are skipped.  Read errors are treated as an empty directory
    so one inaccessible folder does not hide the rest of the project.
    """

    try:
        resolved_root = root.resolve()
    except OSError as exc:
        raise FileAccessError(
            f"Could not resolve project root {root}: {exc}",
            hint="Check that the project directory exists and is readable.",
        ) from exc

    if not resolved_root.is_dir():
        raise FileAccessError(
            f"Project root is not a directory: {resolved_root}",
            hint="Open a directory that contains dsap.toml.",
        )

    excluded = _excluded_set(excluded_paths)
    ignored = IGNORED_DIRECTORY_NAMES | frozenset(excluded_names)

    def scan(directory: Path) -> tuple[FileNode, ...]:
        try:
            entries = list(os.scandir(directory))
        except OSError:
            return ()

        nodes: list[FileNode] = []
        for entry in entries:
            name = entry.name
            path = Path(entry.path)
            try:
                is_directory = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError:
                continue

            if is_directory:
                if name in ignored or is_reparse_point(path):
                    continue
                if _normalised(path) in excluded:
                    continue
                nodes.append(
                    FileNode(
                        name=name,
                        path=path,
                        is_directory=True,
                        children=scan(path),
                    )
                )
            elif is_file and not is_reparse_point(path):
                nodes.append(FileNode(name=name, path=path, is_directory=False))

        nodes.sort(key=_sort_key)
        return tuple(nodes)

    children = scan(resolved_root)
    return FileNode(
        name=resolved_root.name or str(resolved_root),
        path=resolved_root,
        is_directory=True,
        children=children,
    )


def iter_file_tree(node: FileNode) -> Iterator[FileNode]:
    """Yield *node* and every descendant in tree order."""

    yield node
    for child in node.children:
        yield from iter_file_tree(child)


def read_editable_file(path: Path) -> EditableFile:
    """Read a UTF-8 text file for the editor.

    Files larger than :data:`MAX_EDITABLE_BYTES`, files containing NUL bytes,
    and files that are not valid UTF-8 are rejected with a user-facing error.
    The returned text always uses ``\\n`` line endings; the original BOM and
    newline convention are kept so a later save can restore them.
    """

    try:
        metadata = path.stat()
    except OSError as exc:
        raise FileAccessError(
            f"Could not read {path}: {exc}",
            hint="Check that the file exists and is readable.",
        ) from exc

    if not path.is_file():
        raise FileAccessError(
            f"Not a regular file: {path}",
            hint="Open a text file from the project tree.",
        )
    if metadata.st_size > MAX_EDITABLE_BYTES:
        raise FileAccessError(
            f"File is too large to edit: {path} ({metadata.st_size} bytes)",
            hint=(
                "The built-in editor is limited to "
                f"{MAX_EDITABLE_BYTES // (1024 * 1024)} MB files. Use an external "
                "editor for larger files."
            ),
        )

    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise FileAccessError(
            f"Could not read {path}: {exc}",
            hint="Check the file permissions and try again.",
        ) from exc

    if b"\x00" in raw:
        raise FileAccessError(
            f"Binary files are not supported by the editor: {path}",
            hint="Use an external tool for binary files.",
        )

    has_bom = raw.startswith(codecs.BOM_UTF8)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise FileAccessError(
            f"File is not valid UTF-8: {path}",
            hint="The built-in editor currently supports UTF-8 text only.",
        ) from exc

    newline = "\r\n" if b"\r\n" in raw else "\n"
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    return EditableFile(path=path, text=normalised, has_bom=has_bom, newline=newline)


def write_editable_text(
    path: Path,
    text: str,
    *,
    has_bom: bool,
    newline: str,
) -> None:
    """Write editor text back to *path* using an atomic replacement."""

    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    if newline not in {"\n", "\r\n"}:
        raise ValueError("newline must be '\\n' or '\\r\\n'")
    if newline != "\n":
        normalised = normalised.replace("\n", newline)

    data = normalised.encode("utf-8")
    if has_bom:
        data = codecs.BOM_UTF8 + data

    temporary = path.with_name(f".{path.name}.dsap-save")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    except OSError as exc:
        with contextlib.suppress(OSError):
            temporary.unlink(missing_ok=True)
        raise FileAccessError(
            f"Could not save {path}: {exc}",
            hint="Check the file permissions and that the directory still exists.",
        ) from exc


def preview_text(text: str, *, limit: int = MAX_PREVIEW_CHARACTERS) -> str:
    """Return a single-line preview for a search result or tree tooltip."""

    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1] + "…"


__all__ = [
    "IGNORED_DIRECTORY_NAMES",
    "MAX_EDITABLE_BYTES",
    "EditableFile",
    "FileAccessError",
    "FileNode",
    "build_file_tree",
    "iter_file_tree",
    "preview_text",
    "read_editable_file",
    "write_editable_text",
]
