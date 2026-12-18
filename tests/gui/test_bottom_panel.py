from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

import ide.widgets.terminal_panel as terminal_panel  # noqa: E402
from ide.widgets.bottom_panel import BottomPanel  # noqa: E402


def test_bottom_panel_tabs_and_placeholders(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(terminal_panel, "candidate_shells", lambda: ())

    panel = BottomPanel(project_root=tmp_path, theme="dark")
    try:
        assert panel.tabs.count() == 3
        assert [panel.tabs.tabText(index) for index in range(3)] == [
            "Problems",
            "Output (Build Log)",
            "Terminal",
        ]
        assert panel.output is panel.build_log
        assert "No build has been run" in panel.build_log.toPlainText()
        assert panel.problem_counts == (0, 0)
        assert panel.terminal.project_root == tmp_path.resolve()
        assert panel.theme == "dark"

        panel.append_output("one\n")
        panel.append_build_log("two\n")
        assert panel.build_log.toPlainText().endswith("one\ntwo\n")

        panel.show_build_log()
        assert panel.tabs.currentWidget() is panel.build_log
        assert panel.build_log_controls.isVisibleTo(panel)
        panel.show_problems()
        assert panel.tabs.currentWidget() is panel.problems_view

        panel.set_theme("light")
        assert panel.theme == "light"

        panel.show_terminal()
        assert panel.tabs.currentWidget() is panel.terminal
        assert panel.terminal.terminal_count == 0
    finally:
        panel.close_all()


def test_bottom_panel_updates_the_terminal_project_root(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(terminal_panel, "candidate_shells", lambda: ())

    panel = BottomPanel(project_root=tmp_path)
    try:
        other = tmp_path / "other"
        other.mkdir()
        panel.set_project_root(other)
        assert panel.terminal.project_root == other.resolve()

        panel.set_project_root(None)
        assert panel.terminal.project_root.exists()
    finally:
        panel.close_all()
