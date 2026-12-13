from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.widgets.jump_bar import JumpBar  # noqa: E402


def test_jump_bar_reports_no_project_and_no_file(qapp) -> None:
    bar = JumpBar(language="en")
    try:
        assert bar.project_text == "No Project"
        assert bar.file_text == "No File"
        assert bar.project_button.isEnabled() is False
        assert bar.file_button.isEnabled() is False

        bar.retranslate("ja")
        assert bar.project_text == "プロジェクトなし"
        assert bar.file_text == "ファイルなし"
    finally:
        bar.deleteLater()


def test_jump_bar_shows_project_and_active_file(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    path = project.root / "Sources" / "main.swift"
    bar = JumpBar(language="en")
    try:
        bar.set_project(project)
        bar.set_file(path, modified=True)

        assert bar.project_text == project.config.project.name
        assert bar.path_text == "Sources"
        assert bar.file_text == "main.swift *"
        assert bar.project_button.isEnabled() is True
        assert bar.file_button.isEnabled() is True
    finally:
        bar.deleteLater()


def test_jump_bar_lists_open_files_and_emits_selection(qapp, project_factory) -> None:
    project = project_factory(
        sources={
            "Sources/main.swift": "print(1)\n",
            "Sources/helper.c": "int helper(void) { return 1; }\n",
        }
    )
    first = project.root / "Sources" / "main.swift"
    second = project.root / "Sources" / "helper.c"
    bar = JumpBar(language="en")
    selected: list[str] = []
    bar.file_selected.connect(selected.append)
    try:
        bar.set_project(project)
        bar.set_open_files((first, second))

        actions = bar.file_button.menu().actions()
        assert [action.text() for action in actions] == ["main.swift", "helper.c"]
        actions[1].trigger()

        assert selected == [str(second)]
    finally:
        bar.deleteLater()


def test_jump_bar_keeps_the_directory_visible(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/Views/main.swift": "print(1)\n"})
    path = project.root / "Sources" / "Views" / "main.swift"
    bar = JumpBar(language="en")
    try:
        bar.set_project(project)
        bar.set_file(path)
        bar.show()
        qapp.processEvents()

        assert bar.path_text == "Sources/Views"
        assert bar.path_label.width() > 0
        assert bar.width() <= bar.maximumWidth()
    finally:
        bar.deleteLater()


def test_jump_bar_reports_an_invalid_project(qapp) -> None:
    bar = JumpBar(language="en")
    try:
        bar.set_project(None, "broken dsap.toml")

        assert bar.project_text == "Invalid Project"
        assert bar.project_button.toolTip() == "broken dsap.toml"
        assert bar.project_button.isEnabled() is False
    finally:
        bar.deleteLater()
