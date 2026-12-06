from __future__ import annotations

import codecs
from pathlib import Path

import pytest
from ide.files import (
    MAX_EDITABLE_BYTES,
    FileAccessError,
    build_file_tree,
    iter_file_tree,
    preview_text,
    read_editable_file,
    write_editable_text,
)


def test_build_file_tree_sorts_directories_first_and_ignores_noise(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.swift").write_text("print(1)\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# demo\n", encoding="utf-8")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("ignored", encoding="utf-8")
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "artifact").write_text("ignored", encoding="utf-8")

    tree = build_file_tree(tmp_path)

    names = [node.name for node in tree.children]
    assert names == ["src", "README.md"]
    paths = {node.path.name for node in iter_file_tree(tree)}
    assert "main.swift" in paths
    assert "config" not in paths
    assert "artifact" not in paths


def test_build_file_tree_rejects_missing_root(tmp_path: Path) -> None:
    with pytest.raises(FileAccessError):
        build_file_tree(tmp_path / "missing")


def test_read_and_write_preserve_bom_and_crlf(tmp_path: Path) -> None:
    path = tmp_path / "Source.swift"
    path.write_bytes(codecs.BOM_UTF8 + b"let value = 1\r\nprint(value)\r\n")

    editable = read_editable_file(path)

    assert editable.has_bom is True
    assert editable.newline == "\r\n"
    assert editable.text == "let value = 1\nprint(value)\n"

    write_editable_text(
        path,
        "let value = 2\nprint(value)\n",
        has_bom=editable.has_bom,
        newline=editable.newline,
    )

    data = path.read_bytes()
    assert data.startswith(codecs.BOM_UTF8)
    assert b"let value = 2\r\nprint(value)\r\n" in data


def test_read_editable_file_rejects_binary_and_invalid_utf8(tmp_path: Path) -> None:
    binary = tmp_path / "image.bin"
    binary.write_bytes(b"\x00\x01\x02")
    with pytest.raises(FileAccessError, match="Binary files"):
        read_editable_file(binary)

    invalid = tmp_path / "invalid.txt"
    invalid.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(FileAccessError):
        read_editable_file(invalid)


def test_read_editable_file_rejects_large_files(tmp_path: Path) -> None:
    path = tmp_path / "large.txt"
    path.write_bytes(b"a" * (MAX_EDITABLE_BYTES + 1))
    with pytest.raises(FileAccessError, match="too large"):
        read_editable_file(path)


def test_read_editable_file_rejects_directories(tmp_path: Path) -> None:
    with pytest.raises(FileAccessError, match="Not a regular file"):
        read_editable_file(tmp_path)


def test_preview_text_collapses_whitespace_and_truncates() -> None:
    assert preview_text("  one\n two\tthree  ") == "one two three"
    preview = preview_text("a" * 50, limit=10)
    assert len(preview) == 10
    assert preview.endswith("…")
