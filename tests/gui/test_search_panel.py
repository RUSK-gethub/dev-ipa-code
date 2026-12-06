from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.widgets.search_panel import SearchPanel  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402


def test_search_panel_finds_and_activates_results(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\nprint(value)\n"})
    panel = SearchPanel()
    activated: list[tuple[str, int, int]] = []
    panel.result_activated.connect(
        lambda path, line, column: activated.append((path, line, column))
    )
    try:
        panel.set_project(project)
        panel.query_input.setText("value")

        results = panel.search()

        assert results is not None
        assert results.match_count == 2
        assert panel.results.topLevelItemCount() == 1
        file_item = panel.results.topLevelItem(0)
        assert file_item.childCount() == 2
        panel._on_item_double_clicked(file_item.child(0), 0)
        assert activated[0][0].endswith("main.swift")
        assert activated[0][1] == 1
        assert activated[0][2] == 5
    finally:
        panel.deleteLater()


def test_search_panel_replace_all_updates_files(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\nprint(value)\n"})
    panel = SearchPanel()
    changed: list[object] = []
    panel.files_replaced.connect(changed.append)
    panel.confirm_replace = lambda query: True  # type: ignore[method-assign]
    try:
        panel.set_project(project)
        panel.query_input.setText("value")
        panel.replace_input.setText("result")

        outcome = panel.replace_all()

        assert outcome is not None
        assert outcome.replacements == 2
        assert changed and len(changed[0]) == 1
        content = (project.root / "Sources" / "main.swift").read_text(encoding="utf-8")
        assert content == "let result = 1\nprint(result)\n"
        assert "Replaced 2 occurrence(s)" in panel.status_text
    finally:
        panel.deleteLater()


def test_search_panel_requires_a_query(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    panel = SearchPanel()
    try:
        panel.set_project(project)
        assert panel.search() is None
        assert "Enter a search query" in panel.status_text
        panel.query_input.setText("print")
        results = panel.search()
        assert results is not None
        assert panel.results.topLevelItemCount() == 1
        assert panel.results.topLevelItem(0).data(0, Qt.ItemDataRole.UserRole) is None
    finally:
        panel.deleteLater()
