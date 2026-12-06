"""Project-wide literal search and replace for the GUI.

The engine is Qt-free and testable on its own.  It scans UTF-8 text files under
a project root, skips binary/oversized files and ignored directories, and writes
replacements atomically.  Queries are treated as literal text, not regular
expressions, so user input cannot accidentally become a pattern.
"""

from __future__ import annotations

import codecs
import contextlib
import os
import re
from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ide.files import (
    MAX_EDITABLE_BYTES,
    build_file_tree,
    iter_file_tree,
    preview_text,
)

DEFAULT_MAX_RESULTS = 200


@dataclass(frozen=True, slots=True)
class SearchOptions:
    """Options controlling a project search or replacement."""

    case_sensitive: bool = False
    whole_word: bool = False
    max_results: int = DEFAULT_MAX_RESULTS
    max_file_bytes: int = MAX_EDITABLE_BYTES


@dataclass(frozen=True, slots=True)
class SearchMatch:
    """One match inside a file."""

    path: Path
    line: int
    column: int
    preview: str


@dataclass(frozen=True, slots=True)
class FileSearchResult:
    """All matches found in one file."""

    path: Path
    matches: tuple[SearchMatch, ...]


@dataclass(frozen=True, slots=True)
class SearchResults:
    """Outcome of a project-wide search."""

    query: str
    files: tuple[FileSearchResult, ...]
    truncated: bool
    scanned_files: int

    @property
    def match_count(self) -> int:
        return sum(len(result.matches) for result in self.files)

    @property
    def file_count(self) -> int:
        return len(self.files)


@dataclass(frozen=True, slots=True)
class ReplaceOutcome:
    """Outcome of a project-wide replace operation."""

    query: str
    replacement: str
    replacements: int
    files_changed: int
    errors: tuple[str, ...]
    changed_paths: tuple[Path, ...] = ()


@dataclass(frozen=True, slots=True)
class _SearchFile:
    path: Path
    text: str
    has_bom: bool


def _is_word_character(character: str) -> bool:
    return character.isalnum() or character == "_"


def _compile_pattern(query: str, options: SearchOptions) -> re.Pattern[str]:
    escaped = re.escape(query)
    if options.whole_word:
        prefix = r"(?<!\w)" if _is_word_character(query[0]) else ""
        suffix = r"(?!\w)" if _is_word_character(query[-1]) else ""
        escaped = prefix + escaped + suffix
    flags = 0 if options.case_sensitive else re.IGNORECASE
    return re.compile(escaped, flags)


def _line_starts(text: str) -> list[int]:
    starts = [0]
    starts.extend(index + 1 for index, character in enumerate(text) if character == "\n")
    return starts


def _location(starts: list[int], index: int) -> tuple[int, int]:
    line_index = bisect_right(starts, index) - 1
    return line_index + 1, index - starts[line_index] + 1


def _preview_for_match(text: str, starts: list[int], line: int) -> str:
    start = starts[line - 1]
    end = text.find("\n", start)
    if end < 0:
        end = len(text)
    return preview_text(text[start:end].rstrip("\r"))


def _read_searchable(path: Path, options: SearchOptions) -> _SearchFile | None:
    try:
        metadata = path.stat()
    except OSError:
        return None
    if metadata.st_size > options.max_file_bytes:
        return None

    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw:
        return None

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None

    return _SearchFile(path=path, text=text, has_bom=raw.startswith(codecs.BOM_UTF8))


def _project_files(
    root: Path,
    excluded_paths: Iterable[Path],
) -> list[Path]:
    tree = build_file_tree(root, excluded_paths=excluded_paths)
    return [node.path for node in iter_file_tree(tree) if not node.is_directory]


def search_project(
    root: Path,
    query: str,
    *,
    options: SearchOptions | None = None,
    excluded_paths: Iterable[Path] = (),
) -> SearchResults:
    """Search UTF-8 text files under *root* for the literal *query*."""

    if not query:
        return SearchResults(query=query, files=(), truncated=False, scanned_files=0)

    effective = options or SearchOptions()
    if effective.max_results <= 0:
        raise ValueError("max_results must be positive")

    pattern = _compile_pattern(query, effective)
    results: list[FileSearchResult] = []
    scanned_files = 0
    total_matches = 0
    truncated = False

    for path in _project_files(root, excluded_paths):
        searchable = _read_searchable(path, effective)
        if searchable is None:
            continue
        scanned_files += 1

        starts = _line_starts(searchable.text)
        matches: list[SearchMatch] = []
        for match in pattern.finditer(searchable.text):
            if total_matches >= effective.max_results:
                truncated = True
                break
            line, column = _location(starts, match.start())
            matches.append(
                SearchMatch(
                    path=path,
                    line=line,
                    column=column,
                    preview=_preview_for_match(searchable.text, starts, line),
                )
            )
            total_matches += 1

        if matches:
            results.append(FileSearchResult(path=path, matches=tuple(matches)))
        if truncated:
            break

    return SearchResults(
        query=query,
        files=tuple(results),
        truncated=truncated,
        scanned_files=scanned_files,
    )


def _write_atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(f".{path.name}.dsap-search-save")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    except OSError:
        with contextlib.suppress(OSError):
            temporary.unlink(missing_ok=True)
        raise


def replace_in_files(
    root: Path,
    query: str,
    replacement: str,
    *,
    options: SearchOptions | None = None,
    excluded_paths: Iterable[Path] = (),
) -> ReplaceOutcome:
    """Replace literal *query* with *replacement* in project text files.

    Files are written atomically.  A failure on one file does not stop the
    remaining files; the error is reported in :attr:`ReplaceOutcome.errors`.
    """

    if not query:
        return ReplaceOutcome(
            query=query,
            replacement=replacement,
            replacements=0,
            files_changed=0,
            errors=(),
        )

    effective = options or SearchOptions()
    pattern = _compile_pattern(query, effective)
    replacements = 0
    files_changed = 0
    errors: list[str] = []
    changed_paths: list[Path] = []

    for path in _project_files(root, excluded_paths):
        searchable = _read_searchable(path, effective)
        if searchable is None:
            continue

        match_count = sum(1 for _ in pattern.finditer(searchable.text))
        if match_count == 0:
            continue

        new_text = pattern.sub(lambda _match: replacement, searchable.text)
        replacements += match_count
        if new_text == searchable.text:
            continue

        data = new_text.encode("utf-8")
        if searchable.has_bom:
            data = codecs.BOM_UTF8 + data
        try:
            _write_atomic(path, data)
        except OSError as exc:
            errors.append(f"Could not save {path}: {exc}")
            continue
        files_changed += 1
        changed_paths.append(path)

    return ReplaceOutcome(
        query=query,
        replacement=replacement,
        replacements=replacements,
        files_changed=files_changed,
        errors=tuple(errors),
        changed_paths=tuple(changed_paths),
    )


__all__ = [
    "DEFAULT_MAX_RESULTS",
    "FileSearchResult",
    "ReplaceOutcome",
    "SearchMatch",
    "SearchOptions",
    "SearchResults",
    "replace_in_files",
    "search_project",
]
