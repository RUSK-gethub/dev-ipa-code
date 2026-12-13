from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from ide.widgets.editor_area import EditorArea  # noqa: E402
from PySide6.QtGui import QTextCursor  # noqa: E402
from PySide6.QtWidgets import QTabBar, QToolButton  # noqa: E402


def test_editor_area_opens_reuses_and_closes_tabs(qapp, tmp_path: Path) -> None:
    first = tmp_path / "First.swift"
    second = tmp_path / "Second.swift"
    first.write_text("let first = 1\n", encoding="utf-8")
    second.write_text("let second = 2\n", encoding="utf-8")

    area = EditorArea()
    try:
        assert area.count() == 1
        assert area.tabText(0) == "Welcome"

        editor = area.open_file(first)
        assert area.count() == 1
        assert area.tabText(0) == "First.swift"
        assert area.current_editor() is editor
        assert area.open_file(first) is editor
        assert area.count() == 1

        area.open_file(second)
        assert area.count() == 2
        assert area.open_paths() == (first.resolve(), second.resolve())

        editor.moveCursor(QTextCursor.MoveOperation.End)
        editor.insertPlainText("// changed\n")
        assert area.has_unsaved_changes() is True
        assert area.tabText(0).endswith(" *")

        saved = area.save_all()
        assert saved == (first.resolve(),)
        assert first.read_text(encoding="utf-8").endswith("// changed\n")
        assert area.has_unsaved_changes() is False

        assert area.close_tab(area.currentIndex()) is True
        assert area.count() == 1
        assert area.close_tab(0) is True
        assert area.count() == 1
        assert area.tabText(0) == "Welcome"
    finally:
        area.close_all(prompt=False)


def test_editor_area_reloads_unmodified_files(qapp, tmp_path: Path) -> None:
    path = tmp_path / "main.swift"
    path.write_text("let value = 1\n", encoding="utf-8")
    area = EditorArea()
    try:
        editor = area.open_file(path)
        path.write_text("let value = 2\n", encoding="utf-8")

        reloaded = area.reload_paths((path,))

        assert reloaded == (path.resolve(),)
        assert editor.toPlainText() == "let value = 2\n"

        conflicts: list[str] = []
        area.reload_conflict.connect(conflicts.append)
        editor.insertPlainText("// dirty\n")
        path.write_text("let value = 3\n", encoding="utf-8")

        assert area.reload_paths((path,)) == ()
        assert conflicts == [str(path.resolve())]
    finally:
        area.close_all(prompt=False)


def test_editor_area_switches_theme_for_open_editors(qapp, tmp_path: Path) -> None:
    path = tmp_path / "main.swift"
    path.write_text("let value = 1\n", encoding="utf-8")
    area = EditorArea()
    try:
        editor = area.open_file(path)
        area.set_theme("light")
        assert editor.theme == "light"
    finally:
        area.close_all(prompt=False)


def test_editor_tabs_use_a_theme_aware_close_button(qapp, tmp_path: Path) -> None:
    path = tmp_path / "main.swift"
    path.write_text("let value = 1\n", encoding="utf-8")
    area = EditorArea(language="en")
    try:
        editor = area.open_file(path)
        index = area.indexOf(editor)
        button = area.tabBar().tabButton(
            index,
            QTabBar.ButtonPosition.RightSide,
        )

        assert isinstance(button, QToolButton)
        assert button.objectName() == "editorTabCloseButton"
        assert button.toolTip() == "Close Tab"
        assert button.accessibleName() == "Close Tab"
        assert not button.icon().isNull()

        dark_key = button.icon().cacheKey()
        area.set_theme("light")
        assert button.icon().cacheKey() != dark_key

        area.retranslate("ja")
        assert button.toolTip() == "タブを閉じる"
        assert button.accessibleName() == "タブを閉じる"

        button.click()
        assert area.current_editor() is None
    finally:
        area.close_all(prompt=False)
