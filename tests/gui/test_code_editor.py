from __future__ import annotations

import codecs
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from ide.editors.code_editor import CodeEditor  # noqa: E402
from ide.files import read_editable_file  # noqa: E402
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent, QTextCursor  # noqa: E402


def _editor(tmp_path: Path, text: str = "let value = 1\nprint(value)\n") -> CodeEditor:
    path = tmp_path / "main.swift"
    path.write_text(text, encoding="utf-8")
    return CodeEditor(read_editable_file(path))


def test_editor_exposes_language_line_numbers_and_completion(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path, "let value = 1\nprint(value)\n")

    assert editor.language == "swift"
    assert editor.blockCount() == 3
    assert editor.line_count == 2
    assert editor.line_number_area_width() > 0
    assert "let" in editor.completion_words
    assert "String" in editor.completion_words
    assert "value" in editor.completion_words

    editor.refresh_completer("val")
    assert editor._completer.completionCount() >= 1


def test_editor_tracks_modification_and_cursor(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path, "one\ntwo\n")
    modified: list[bool] = []
    positions: list[tuple[int, int]] = []
    editor.modified_state_changed.connect(modified.append)
    editor.cursor_position_changed.connect(lambda line, column: positions.append((line, column)))

    editor.moveCursor(QTextCursor.MoveOperation.End)
    editor.insertPlainText("!")

    assert editor.is_modified is True
    assert modified[-1] is True
    assert positions[-1] == (3, 2)


def test_editor_goto_line_find_and_replace(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path, "alpha beta\nalpha gamma\n")

    assert editor.goto_line(2) is True
    assert editor.textCursor().blockNumber() == 1

    assert editor.find_next("alpha") is True
    assert editor.textCursor().selectedText() == "alpha"
    assert editor.find_previous("alpha") is True
    assert editor.textCursor().selectedText() == "alpha"

    assert editor.replace_all("alpha", "omega") == 2
    assert editor.toPlainText() == "omega beta\nomega gamma\n"
    assert editor.is_modified is True


def test_editor_replace_current_respects_whole_word(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path, "value values value\n")
    editor.goto_line(1)

    assert editor.replace_current("value", "result", whole_word=True) is True
    assert editor.toPlainText().startswith("result values")


def test_editor_insert_completion_replaces_prefix(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path, "val")
    editor.moveCursor(QTextCursor.MoveOperation.End)

    editor._insert_completion("value")

    assert editor.toPlainText() == "value"


def test_editor_save_preserves_bom_and_crlf(qapp, tmp_path: Path) -> None:
    path = tmp_path / "main.swift"
    path.write_bytes(codecs.BOM_UTF8 + b"let value = 1\r\n")
    editor = CodeEditor(read_editable_file(path))

    editor.setPlainText("let value = 2\n")
    editor.save()

    data = path.read_bytes()
    assert data.startswith(codecs.BOM_UTF8)
    assert data.endswith(b"let value = 2\r\n")
    assert editor.is_modified is False


def test_editor_theme_switch_updates_highlighter(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path)

    assert editor.theme == "dark"
    assert editor._highlighter.theme == "dark"

    editor.set_theme("light")

    assert editor.theme == "light"
    assert editor._highlighter.theme == "light"

    editor.set_theme("unknown")
    assert editor.theme == "dark"


def test_editor_autoindent_on_return(qapp, tmp_path: Path) -> None:
    editor = _editor(tmp_path, "    let value = 1")
    editor.moveCursor(QTextCursor.MoveOperation.End)

    event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Return,
        Qt.KeyboardModifier.NoModifier,
    )
    qapp.sendEvent(editor, event)

    assert editor.toPlainText() == "    let value = 1\n    "
