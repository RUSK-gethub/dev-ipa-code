from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.widgets.problems_panel import ProblemsPanel  # noqa: E402


def test_problems_panel_shows_missing_source_error(qapp, project_factory) -> None:
    project = project_factory()
    panel = ProblemsPanel()
    try:
        panel.set_project(project)

        assert len(panel.diagnostics) == 1
        assert panel.diagnostics[0].code == "build.no-sources"
        assert panel.tree.topLevelItemCount() == 1
        assert "1 error(s)" in panel.status_label.text()

        item = panel.tree.topLevelItem(0)
        panel.tree.setCurrentItem(item)
        assert "No supported source files" in panel.detail_label.text()
        assert "Stage: analyze" in panel.detail_label.text()
    finally:
        panel.deleteLater()


def test_problems_panel_reports_clean_analysis(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    panel = ProblemsPanel()
    try:
        panel.set_project(project)

        assert panel.diagnostics == ()
        assert panel.tree.topLevelItemCount() == 0
        assert "No problems found" in panel.status_label.text()
        assert "1 source file(s)" in panel.status_label.text()
    finally:
        panel.deleteLater()


def test_problems_panel_without_project_is_disabled(qapp) -> None:
    panel = ProblemsPanel()
    try:
        panel.set_project(None)
        assert panel.refresh_button.isEnabled() is False
        assert "Open a project" in panel.status_label.text()
    finally:
        panel.deleteLater()
