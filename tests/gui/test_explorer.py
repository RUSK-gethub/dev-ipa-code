from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.widgets.explorer import ExplorerPage  # noqa: E402


def test_explorer_builds_tree_and_opens_files(qapp, project_factory) -> None:
    project = project_factory(
        sources={
            "Sources/main.swift": "print(1)\n",
            "Sources/Support/helper.c": "int helper(void) { return 1; }\n",
        }
    )
    page = ExplorerPage()
    opened: list[str] = []
    page.file_open_requested.connect(opened.append)
    try:
        page.set_project(project)

        source = project.root / "Sources" / "main.swift"
        item = page.find_item(source)
        assert item is not None
        assert page.tree.topLevelItemCount() == 1
        assert "Demo" in page.project_label.text()
        assert project.root.as_posix() in page.project_label.text()

        page._on_item_double_clicked(item, 0)
        assert opened == [str(source)]

        assert page.reveal_path(source) is True
        assert page.tree.currentItem() is item
    finally:
        page.deleteLater()


def test_explorer_handles_missing_project(qapp) -> None:
    page = ExplorerPage()
    try:
        page.set_project(None)
        assert "No dsap.toml" in page.project_label.text()
        assert page.refresh_button.isEnabled() is False
        assert page.tree.topLevelItemCount() == 0
    finally:
        page.deleteLater()
