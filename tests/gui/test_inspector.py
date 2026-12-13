from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.widgets.inspector import InspectorPane  # noqa: E402


def test_inspector_starts_with_an_empty_selection(qapp) -> None:
    pane = InspectorPane(language="en")
    try:
        assert pane.title_text == "Inspector"
        assert pane.empty_label.isHidden() is False
        assert pane.file_form.isHidden() is True
        assert pane.project_text == "No project"
    finally:
        pane.deleteLater()


def test_inspector_shows_file_metadata(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    path = project.root / "Sources" / "main.swift"
    pane = InspectorPane(language="en")
    try:
        pane.set_project(project)
        pane.set_file(
            path,
            language="swift",
            line_count=12,
            modified=True,
            has_bom=False,
        )

        assert pane.path_text == path.as_posix()
        assert pane.language_text == "Swift"
        assert pane.lines_text == "12"
        assert pane.encoding_text == "UTF-8"
        assert pane.project_text == project.config.project.name
        assert pane.empty_label.isHidden() is True
        assert pane.file_form.isHidden() is False
    finally:
        pane.deleteLater()


def test_inspector_marks_bom_and_modified_state(qapp, tmp_path) -> None:
    pane = InspectorPane(language="en")
    try:
        pane.set_file(
            tmp_path / "main.swift",
            language="swift",
            line_count=3,
            modified=False,
            has_bom=True,
        )

        assert pane.encoding_text == "UTF-8 with BOM"
        assert pane.state_value.text() == "Saved"

        pane.set_file(
            tmp_path / "main.swift",
            language="swift",
            line_count=3,
            modified=True,
            has_bom=True,
        )
        assert pane.state_value.text() == "Modified"
    finally:
        pane.deleteLater()


def test_inspector_is_translated(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    pane = InspectorPane(language="en")
    try:
        pane.set_project(project)
        pane.retranslate("ja")

        assert pane.title_text == "インスペクタ"
        assert pane.file_section_label.text() == "ファイル"
        assert pane.project_section_label.text() == "プロジェクト"
        assert pane.empty_label.text().startswith("ファイルが選択されていません。")
        assert pane.project_name_key.text() == "名前"
    finally:
        pane.deleteLater()


def test_inspector_reports_an_invalid_project(qapp) -> None:
    pane = InspectorPane(language="en")
    try:
        pane.set_project(None, "broken dsap.toml")

        assert pane.project_text == "Invalid configuration"
    finally:
        pane.deleteLater()
