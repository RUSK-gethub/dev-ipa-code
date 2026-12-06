from __future__ import annotations

import codecs
from pathlib import Path

from ide.search import SearchOptions, replace_in_files, search_project


def _project_files(root: Path) -> None:
    (root / "Sources").mkdir()
    (root / "Sources" / "main.swift").write_text(
        "let value = 1\nprint(value)\nlet other = Value\n",
        encoding="utf-8",
    )
    (root / "notes.md").write_text("values in a markdown file\n", encoding="utf-8")
    (root / "build").mkdir()
    (root / "build" / "generated.swift").write_text("value ignored\n", encoding="utf-8")


def test_search_project_finds_literal_matches_case_insensitively(tmp_path: Path) -> None:
    _project_files(tmp_path)

    results = search_project(tmp_path, "value")

    assert results.match_count == 4
    assert results.file_count == 2
    assert results.truncated is False
    assert results.scanned_files >= 2
    first = results.files[0]
    assert first.matches[0].line == 1
    assert first.matches[0].column == 5


def test_search_project_whole_word_and_case_sensitivity(tmp_path: Path) -> None:
    _project_files(tmp_path)

    whole = search_project(
        tmp_path,
        "value",
        options=SearchOptions(whole_word=True),
    )
    assert whole.match_count == 3

    sensitive = search_project(
        tmp_path,
        "Value",
        options=SearchOptions(case_sensitive=True),
    )
    assert sensitive.match_count == 1


def test_search_project_treats_regex_characters_literally(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("a+b a+b aaab\n", encoding="utf-8")

    results = search_project(tmp_path, "a+b")

    assert results.match_count == 2


def test_search_project_reports_truncation(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("match\n" * 10, encoding="utf-8")

    results = search_project(
        tmp_path,
        "match",
        options=SearchOptions(max_results=3),
    )

    assert results.match_count == 3
    assert results.truncated is True


def test_search_project_skips_binary_and_oversized_files(tmp_path: Path) -> None:
    (tmp_path / "binary.bin").write_bytes(b"match\x00")
    (tmp_path / "large.txt").write_text("match\n" * 20, encoding="utf-8")

    results = search_project(
        tmp_path,
        "match",
        options=SearchOptions(max_file_bytes=10),
    )

    assert results.match_count == 0
    assert results.scanned_files == 0


def test_replace_in_files_preserves_bom_and_reports_changed_paths(tmp_path: Path) -> None:
    path = tmp_path / "main.swift"
    path.write_bytes(codecs.BOM_UTF8 + b"let value = 1\r\nprint(value)\r\n")

    outcome = replace_in_files(tmp_path, "value", "result")

    assert outcome.replacements == 2
    assert outcome.files_changed == 1
    assert outcome.errors == ()
    assert outcome.changed_paths == (path,)
    data = path.read_bytes()
    assert data.startswith(codecs.BOM_UTF8)
    assert b"let result = 1\r\nprint(result)\r\n" in data


def test_replace_in_files_with_no_matches_changes_nothing(tmp_path: Path) -> None:
    _project_files(tmp_path)
    before = (tmp_path / "Sources" / "main.swift").read_text(encoding="utf-8")

    outcome = replace_in_files(tmp_path, "absent", "replacement")

    assert outcome.replacements == 0
    assert outcome.files_changed == 0
    assert outcome.changed_paths == ()
    assert (tmp_path / "Sources" / "main.swift").read_text(encoding="utf-8") == before


def test_empty_search_returns_empty_results(tmp_path: Path) -> None:
    results = search_project(tmp_path, "")
    assert results.match_count == 0
    assert results.scanned_files == 0
