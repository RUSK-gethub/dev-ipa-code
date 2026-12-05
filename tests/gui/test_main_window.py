from __future__ import annotations

import builtins
from pathlib import Path

import pytest
from dsap import __version__
from dsap.config import LoadedProject
from ide.app import application

pytest.importorskip("PySide6")

from ide.app.activities import ACTIVITIES  # noqa: E402
from ide.windows.main_window import MainWindow  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402


def _project_label(window: MainWindow) -> QLabel:
    label = window.sidebar.findChild(QLabel, "explorerProject")
    assert label is not None
    return label


def test_main_window_composition_without_project(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    window = MainWindow()
    try:
        assert window.objectName() == "MainWindow"
        assert __version__ in window.windowTitle()
        assert window.activity_bar.current_activity == "explorer"
        assert window.sidebar.current_activity == "explorer"
        assert window.editor_area.count() == 1
        assert window.editor_area.tabText(0) == "Welcome"
        assert "GUI foundation" in window.editor_area.welcome_text()
        assert "No dsap.toml" in window.editor_area.welcome_text()
        assert window.status_bar.version_text == f"v{__version__}"
        assert window.status_bar.activity_text == "Explorer"
        assert window.status_bar.project_text == "No project"
        assert window.status_bar.message_text == "Ready (no project)"
        for activity in ACTIVITIES:
            assert window.activity_bar.button(activity.id).text() == activity.short_label
    finally:
        window.close()


def test_activity_bar_switches_sidebar_and_status(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    window = MainWindow()
    try:
        window.activity_bar.button("build").click()
        qapp.processEvents()

        assert window.activity_bar.current_activity == "build"
        assert window.sidebar.current_activity == "build"
        assert window.status_bar.activity_text == "Build"
        build_description = window.sidebar.findChild(QLabel, "sidebarDescription_build")
        assert build_description is not None
        assert "GUI build execution is not implemented" in build_description.text()
    finally:
        window.close()


def test_project_information_is_loaded_through_core_api(qapp, project_factory, monkeypatch) -> None:
    project: LoadedProject = project_factory(
        sources={"Sources/main.swift": "print(1)"},
    )

    window = MainWindow(project_root=project.root)
    try:
        assert window.project is not None
        assert window.project.config.project.name == project.config.project.name
        assert window.status_bar.project_text == f"Project: {project.config.project.name}"
        assert window.status_bar.message_text == "Ready"
        project_text = _project_label(window).text()
        assert project.config.project.bundle_id in project_text
        assert str(project.root) in project_text
        assert project.config.target.minimum_version in window.editor_area.welcome_text()
    finally:
        window.close()


def test_invalid_project_is_reported_instead_of_hidden(qapp, tmp_path) -> None:
    (tmp_path / "dsap.toml").write_text(
        """\
[project]
name = "Broken"
bundle_id = "not valid"
""",
        encoding="utf-8",
    )

    window = MainWindow(project_root=tmp_path)
    try:
        assert window.project is None
        assert window.project_error is not None
        assert window.status_bar.project_text == "Project: invalid configuration"
        assert "Project configuration error" in _project_label(window).text()
        assert "Project configuration error" in window.editor_area.welcome_text()
    finally:
        window.close()


def test_sidebar_can_be_toggled(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    window = MainWindow()
    try:
        window.show()
        qapp.processEvents()
        assert window.sidebar.isVisible()
        window.toggle_sidebar()
        assert not window.sidebar.isVisible()
        window.toggle_sidebar()
        assert window.sidebar.isVisible()
    finally:
        window.close()


def test_about_text_reports_implemented_scope_and_limits() -> None:
    text = application.about_text()

    assert __version__ in text
    assert "GUI foundation" in text
    assert "Activity Bar" in text
    assert "Not implemented" in text
    assert "code signing" in text
    assert "provisioning" in text
    assert "notarization" in text


def test_create_application_reuses_the_existing_instance(qapp) -> None:
    assert application.create_application() is qapp
    assert QApplication.instance() is qapp


def test_launch_smoke_test_constructs_and_closes_window(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert application.launch(smoke_test=True) == 0


def test_missing_pyside6_is_a_user_facing_error(monkeypatch) -> None:
    real_import = builtins.__import__

    def fake_import(name: str, *args, **kwargs):
        if name.startswith("PySide6"):
            raise ImportError("simulated missing PySide6")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    with pytest.raises(application.GuiUnavailableError) as exc_info:
        application._import_qt()

    assert "PySide6" in exc_info.value.message
    assert "dev-ipa-code[gui]" in (exc_info.value.hint or "")
    assert exc_info.value.exit_code == 1


def test_project_root_argument_is_used(qapp, project_factory) -> None:
    project: LoadedProject = project_factory()

    window = MainWindow(project_root=Path(project.root))
    try:
        assert window.project is not None
        assert window.project.root == project.root
    finally:
        window.close()
