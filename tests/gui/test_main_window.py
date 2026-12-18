from __future__ import annotations

import builtins
import os
import subprocess
import sys
import threading
from dataclasses import replace
from pathlib import Path

import pytest
from dsap import __project_name__, __version__
from dsap.build import BuildRequest, run_build
from dsap.config import LoadedProject
from dsap.sdk import AppleToolchainStatus
from ide.app import application
from ide.settings import GuiSettings, SettingsStore

pytest.importorskip("PySide6")

from ide.app.activities import ACTIVITIES  # noqa: E402
from ide.windows.main_window import MainWindow  # noqa: E402
from PySide6.QtGui import QCloseEvent, QTextCursor  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox  # noqa: E402

MISSING_SDK = AppleToolchainStatus(
    xcrun=None,
    xcodebuild=None,
    codesign=None,
    sdkroot=None,
    developer_dir=None,
)


def _store(tmp_path: Path) -> SettingsStore:
    return SettingsStore(tmp_path / "gui-settings.json")


def _project_label(window: MainWindow) -> QLabel:
    label = window.sidebar.findChild(QLabel, "explorerProject")
    assert label is not None
    return label


def test_main_window_composition_without_project(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    window = MainWindow(settings_store=_store(tmp_path))
    try:
        assert window.objectName() == "MainWindow"
        assert window.windowTitle() == f"{__project_name__} {__version__}"
        assert window.activity_bar.current_activity == "explorer"
        assert window.sidebar.current_activity == "explorer"
        assert window.editor_area.count() == 1
        assert window.editor_area.tabText(0) == "Welcome"
        assert "Windows installer and portable distribution" in (window.editor_area.welcome_text())
        assert "No dsap.toml" in window.editor_area.welcome_text()
        assert window.status_bar.version_text == f"v{__version__}"
        assert window.status_bar.activity_text == "Explorer"
        assert window.status_bar.project_text == "No project"
        assert window.status_bar.message_text == "Ready (no project)"
        assert window.status_bar.file_text == "No file"
        assert window.status_bar.cursor_text == "Ln 1, Col 1"
        for activity in ACTIVITIES:
            assert window.activity_bar.button(activity.id).text() == activity.short_label
    finally:
        window.close()


def test_activity_bar_switches_sidebar_and_status(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.activity_bar.button("build").click()
        qapp.processEvents()

        assert window.activity_bar.current_activity == "build"
        assert window.sidebar.current_activity == "build"
        assert window.status_bar.activity_text == "Build"
        build_description = window.sidebar.findChild(QLabel, "sidebarDescription_build")
        assert build_description is not None
        assert "shared build pipeline" in build_description.text()
        assert "Signing is never performed" in build_description.text()
    finally:
        window.close()


def test_project_information_is_loaded_through_core_api(qapp, project_factory, tmp_path) -> None:
    project: LoadedProject = project_factory(
        sources={"Sources/main.swift": "print(1)"},
    )

    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        assert window.project is not None
        assert window.project.config.project.name == project.config.project.name
        assert window.status_bar.project_text == f"Project: {project.config.project.name}"
        assert window.status_bar.message_text == "Ready"
        project_text = _project_label(window).text()
        assert project.config.project.bundle_id in project_text
        assert project.root.as_posix() in project_text
        assert project.config.target.minimum_version in window.editor_area.welcome_text()
        assert window.sidebar.search_panel.query_input.isEnabled() is True
        assert window.sidebar.problems.refresh_button.isEnabled() is True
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

    window = MainWindow(project_root=tmp_path, settings_store=_store(tmp_path))
    try:
        assert window.project is None
        assert window.project_error is not None
        assert window.status_bar.project_text == "Project: invalid configuration"
        assert "Project configuration error" in _project_label(window).text()
        assert "Project configuration error" in window.editor_area.welcome_text()
        assert window.sidebar.problems.refresh_button.isEnabled() is False
    finally:
        window.close()


def test_sidebar_can_be_toggled(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    window = MainWindow(settings_store=_store(tmp_path))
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


def test_open_edit_save_and_close_file(qapp, project_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\n"})
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    path = project.root / "Sources" / "main.swift"
    try:
        editor = window.open_path(path)
        assert editor is not None
        assert window.editor_area.count() == 1
        assert window.editor_area.tabText(0) == "main.swift"
        assert window.status_bar.file_text == "main.swift"
        assert window.status_bar.message_text == "Opened main.swift"

        editor.moveCursor(QTextCursor.MoveOperation.End)
        editor.insertPlainText("// changed\n")
        assert window.editor_area.has_unsaved_changes() is True
        assert window.windowTitle().endswith("*")

        assert window.save_current() is True
        assert path.read_text(encoding="utf-8").endswith("// changed\n")
        assert window.editor_area.has_unsaved_changes() is False
        assert window.status_bar.message_text == "Saved main.swift"

        assert window.close_current_tab() is True
        assert window.editor_area.count() == 1
        assert window.editor_area.tabText(0) == "Welcome"
    finally:
        window.close()


def test_theme_switch_is_applied_and_persisted(qapp, project_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    store = _store(tmp_path)
    window = MainWindow(project_root=project.root, settings_store=store)
    try:
        editor = window.open_path(project.root / "Sources" / "main.swift")
        assert editor is not None
        assert editor.theme == "dark"

        window.set_theme("light")

        assert window.settings.theme == "light"
        assert store.load().theme == "light"
        assert editor.theme == "light"
        assert window._theme_actions["light"].isChecked() is True
        assert "Settings saved" in window.status_bar.message_text
    finally:
        window.close()


def test_saved_settings_are_loaded_at_startup(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    store = _store(tmp_path)
    store.save(GuiSettings(theme="light", autosave_enabled=True, autosave_delay_ms=5000))

    window = MainWindow(settings_store=store)
    try:
        assert window.settings.theme == "light"
        assert window.sidebar.settings_page.settings.theme == "light"
        assert window._autosave_timer.isActive() is True
        assert window._autosave_timer.interval() == 5000
    finally:
        window.close()


def test_saved_language_is_loaded_at_startup(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    store = _store(tmp_path)
    store.save(GuiSettings(language="ja"))

    window = MainWindow(settings_store=store)
    try:
        assert window.settings.language == "ja"
        assert window.sidebar.settings_page.language == "ja"
        assert window.activity_bar.language == "ja"
        assert window.status_bar.message_text == "準備完了（プロジェクトなし）"
        assert window.sidebar.title_text == "エクスプローラー"
        assert window.editor_area.tabText(0) == "ようこそ"
    finally:
        window.close()


def test_language_can_be_switched_at_runtime_and_persists(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    store = _store(tmp_path)
    window = MainWindow(settings_store=store)
    try:
        combo = window.sidebar.settings_page.language_combo
        combo.setCurrentIndex(combo.findData("ja"))
        qapp.processEvents()

        assert window.settings.language == "ja"
        assert store.load().language == "ja"
        assert window.sidebar.language == "ja"
        assert window.status_bar.message_text == "表示言語を日本語に変更しました"
        assert window.status_bar.project_text == "プロジェクトなし"
        assert window.status_bar.file_text == "ファイルなし"
        assert window.sidebar.title_text == "エクスプローラー"
        assert window.activity_bar.button("explorer").toolTip() == "エクスプローラー"
        assert window.editor_area.tabText(0) == "ようこそ"
        assert window.find_dialog.windowTitle() == "検索と置換"
        assert window.bottom_panel.tabs.tabText(0) == "問題"
        assert window.bottom_panel.tabs.tabText(1) == "出力（ビルドログ）"
        assert window.bottom_panel.tabs.tabText(2) == "ターミナル"
        assert window._menus["file"].title() == "ファイル(&F)"
        assert window._actions["action.save"].text() == "保存(&S)"
        assert "ようこそ" in window.editor_area.welcome_text()

        combo.setCurrentIndex(combo.findData("en"))
        qapp.processEvents()

        assert window.settings.language == "en"
        assert store.load().language == "en"
        assert window.status_bar.message_text == "Language changed to English"
        assert window.status_bar.project_text == "No project"
        assert window.sidebar.title_text == "Explorer"
        assert window.editor_area.tabText(0) == "Welcome"
        assert window.find_dialog.windowTitle() == "Find and Replace"
        assert window._menus["file"].title() == "&File"
    finally:
        window.close()


def test_autosave_writes_modified_files(qapp, project_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\n"})
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    path = project.root / "Sources" / "main.swift"
    try:
        editor = window.open_path(path)
        assert editor is not None
        window._on_settings_changed(GuiSettings(autosave_enabled=True, autosave_delay_ms=1000))
        editor.moveCursor(QTextCursor.MoveOperation.End)
        editor.insertPlainText("// autosaved\n")

        window._autosave()

        assert path.read_text(encoding="utf-8").endswith("// autosaved\n")
        assert "Autosaved 1 file(s)" in window.status_bar.message_text
        assert window.editor_area.has_unsaved_changes() is False
    finally:
        window.close()


def test_search_result_opens_file_at_location(qapp, project_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\nprint(value)\n"})
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        panel = window.sidebar.search_panel
        panel.query_input.setText("print")
        assert panel.search() is not None
        file_item = panel.results.topLevelItem(0)
        assert file_item is not None
        panel._on_item_double_clicked(file_item.child(0), 0)

        editor = window.editor_area.current_editor()
        assert editor is not None
        assert editor.path.name == "main.swift"
        assert editor.textCursor().blockNumber() == 1
    finally:
        window.close()


def test_find_replace_dialog_targets_active_editor(qapp, project_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\nprint(value)\n"})
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        editor = window.open_path(project.root / "Sources" / "main.swift")
        assert editor is not None
        dialog = window.find_dialog
        dialog.find_input.setText("value")
        dialog.replace_input.setText("result")

        assert dialog.find_next() is True
        assert editor.textCursor().selectedText() == "value"
        assert dialog.replace_current() is True
        assert editor.toPlainText().startswith("let result = 1")
        assert dialog.replace_all() == 1
        assert editor.toPlainText().endswith("print(result)\n")
        assert "Replaced 1 occurrence(s)" in dialog.status_text
        window.save_all()
    finally:
        window.close()


def test_toolbar_hosts_navigation_actions_and_the_jump_bar(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.show()
        qapp.processEvents()

        assert window.toolbar.objectName() == "mainToolBar"
        assert window.toolbar.isMovable() is False
        for key in (
            "action.open_file",
            "action.save",
            "action.toggle_sidebar",
            "action.toggle_inspector",
            "action.toggle_bottom_panel",
            "action.analyze",
            "action.build",
        ):
            assert window.toolbar.widgetForAction(window._actions[key]) is not None

        assert window.splitter.widget(0) is window.navigator
        assert window.splitter.widget(1) is window.editor_splitter
        assert window.splitter.widget(2) is window.inspector
        assert window.activity_bar.parentWidget() is window.navigator
        assert window.inspector.isHidden() is True
        assert window._toggle_inspector_action.isChecked() is False

        window.toggle_inspector()
        assert window.inspector.isHidden() is False
        assert window._toggle_inspector_action.isChecked() is True

        window.toggle_inspector()
        assert window.inspector.isHidden() is True
        assert window._toggle_inspector_action.isChecked() is False
    finally:
        window.close()


def test_jump_bar_and_inspector_follow_the_active_editor(qapp, project_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": "let value = 1\n"})
    path = project.root / "Sources" / "main.swift"
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        assert window.jump_bar.project_text == project.config.project.name
        assert window.jump_bar.file_text == "No File"
        assert window.inspector.project_text == project.config.project.name

        editor = window.open_path(path)
        assert editor is not None
        assert window.jump_bar.path_text == "Sources"
        assert window.jump_bar.file_text == "main.swift"
        assert window.inspector.path_text == path.as_posix()
        assert window.inspector.language_text == "Swift"
        assert window.inspector.lines_text == "1"
        assert window.inspector.encoding_text == "UTF-8"
        assert window.inspector.state_value.text() == "Saved"

        editor.insertPlainText("// changed\n")
        assert window.jump_bar.file_text == "main.swift *"
        assert window.inspector.state_value.text() == "Modified"
        assert window.inspector.lines_text == "2"

        assert window.save_current() is True
        assert window.jump_bar.file_text == "main.swift"
        assert window.inspector.state_value.text() == "Saved"

        assert window.close_current_tab() is True
        assert window.jump_bar.file_text == "No File"
        assert window.inspector.path_text == ""
    finally:
        window.close()


def test_jump_bar_menu_switches_open_editor_tabs(qapp, project_factory, tmp_path) -> None:
    project = project_factory(
        sources={
            "Sources/main.swift": "print(1)\n",
            "Sources/helper.c": "int helper(void) { return 1; }\n",
        }
    )
    first = project.root / "Sources" / "main.swift"
    second = project.root / "Sources" / "helper.c"
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        window.open_path(first)
        window.open_path(second)

        actions = window.jump_bar.file_button.menu().actions()
        assert [action.text() for action in actions] == ["main.swift", "helper.c"]
        actions[0].trigger()

        editor = window.editor_area.current_editor()
        assert editor is not None
        assert editor.path == first.resolve()
    finally:
        window.close()


def test_jump_bar_project_button_restores_the_explorer(qapp, project_factory, tmp_path) -> None:
    project = project_factory()
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        window.show()
        qapp.processEvents()
        window.activity_bar.button("build").click()
        window._set_sidebar_visible(False)
        assert window.sidebar.current_activity == "build"

        window.jump_bar.project_button.click()
        qapp.processEvents()

        assert window.sidebar.isHidden() is False
        assert window.activity_bar.current_activity == "explorer"
        assert window.sidebar.current_activity == "explorer"
        assert window.status_bar.activity_text == "Explorer"
    finally:
        window.close()


def test_theme_switch_updates_icons_for_the_whole_shell(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.set_theme("light")

        assert window.activity_bar.theme == "light"
        assert window.sidebar.theme == "light"
        assert window.jump_bar.theme == "light"
        assert window.inspector.theme == "light"
        assert window.bottom_panel.theme == "light"
        for key in (
            "action.open_file",
            "action.save",
            "action.toggle_inspector",
            "action.analyze",
            "action.build",
        ):
            assert not window._actions[key].icon().isNull(), key
    finally:
        window.close()


def test_language_switch_updates_jump_bar_and_inspector(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window._apply_language("ja")

        assert window.jump_bar.language == "ja"
        assert window.jump_bar.file_text == "ファイルなし"
        assert window.inspector.language == "ja"
        assert window.inspector.title_text == "インスペクタ"
        assert window._actions["action.toggle_inspector"].text() == "インスペクタ表示(&I)"
    finally:
        window.close()


def test_about_text_reports_implemented_scope_and_limits() -> None:
    text = application.about_text()

    assert __version__ in text
    assert "Phase" not in text
    assert "Windows installer" in text
    assert "portable ZIP" in text
    assert "release checksums" in text
    assert "API-level permission checks" in text
    assert "syntax highlighting" in text
    assert "Not implemented" in text
    assert "operating-system extension sandboxing" in text
    assert "file/line compiler diagnostics" in text
    assert "code signing" in text
    assert "provisioning" in text
    assert "notarization" in text


def test_create_application_reuses_the_existing_instance(qapp) -> None:
    assert application.create_application() is qapp
    assert QApplication.instance() is qapp


def test_application_display_name_is_empty_to_avoid_duplicate_titles() -> None:
    script = (
        "from ide.app.application import create_application\n"
        "app = create_application([])\n"
        "print(repr(app.applicationDisplayName()))\n"
    )
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[2],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip() == "''"


def test_launch_smoke_test_constructs_and_closes_window(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DSAP_GUI_SETTINGS", str(tmp_path / "gui-settings.json"))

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


def test_project_root_argument_is_used(qapp, project_factory, tmp_path) -> None:
    project: LoadedProject = project_factory()

    window = MainWindow(project_root=Path(project.root), settings_store=_store(tmp_path))
    try:
        assert window.project is not None
        assert window.project.root == project.root
    finally:
        window.close()


def test_terminal_panel_is_hidden_until_toggled(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    ensure_calls: list[bool] = []

    def fake_ensure():
        ensure_calls.append(True)
        return None

    monkeypatch.setattr(window.bottom_panel.terminal, "ensure_terminal", fake_ensure)
    try:
        assert window.bottom_panel.isHidden() is True
        assert window._toggle_terminal_action.isChecked() is False

        window.toggle_terminal()
        assert window.bottom_panel.isHidden() is False
        assert window.bottom_panel.tabs.currentWidget() is window.bottom_panel.terminal
        assert window._toggle_terminal_action.isChecked() is True
        assert window._toggle_bottom_panel_action.isChecked() is True
        assert ensure_calls == [True]

        window.toggle_terminal()
        assert window.bottom_panel.isHidden() is True
        assert window._toggle_terminal_action.isChecked() is False
    finally:
        window.close()


def test_toggle_bottom_panel_keeps_the_selected_tab(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.bottom_panel.tabs.setCurrentWidget(window.bottom_panel.output)
        window.toggle_bottom_panel()
        assert window.bottom_panel.isHidden() is False
        assert window.bottom_panel.tabs.currentWidget() is window.bottom_panel.output
        assert window._toggle_bottom_panel_action.isChecked() is True

        window.toggle_bottom_panel()
        assert window.bottom_panel.isHidden() is True
    finally:
        window.close()


def test_bottom_panel_close_button_hides_the_debug_area(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.toggle_bottom_panel()
        assert window.bottom_panel.isHidden() is False

        window.bottom_panel.close_button.click()

        assert window.bottom_panel.isHidden() is True
        assert window._toggle_bottom_panel_action.isChecked() is False
        assert window._toggle_terminal_action.isChecked() is False
    finally:
        window.close()


def test_new_terminal_action_opens_and_focuses_a_terminal(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    focused: list[bool] = []

    class StubTerminal:
        def focus_input(self) -> None:
            focused.append(True)

    stub = StubTerminal()
    monkeypatch.setattr(window.bottom_panel.terminal, "new_terminal", lambda: stub)
    try:
        assert window.new_terminal_action() is stub
        assert focused == [True]
        assert window.bottom_panel.isHidden() is False
        assert window.bottom_panel.tabs.currentWidget() is window.bottom_panel.terminal
    finally:
        window.close()


def test_run_dsap_uses_the_active_terminal(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    calls: list[str] = []

    def fake_run(arguments: str) -> bool:
        calls.append(arguments)
        return True

    monkeypatch.setattr(window.bottom_panel.terminal, "run_dsap", fake_run)
    try:
        assert window.run_dsap("doctor") is True
        assert window.run_dsap_version() is True
        assert calls == ["doctor", "--version"]
        assert window.bottom_panel.isHidden() is False
        assert window.bottom_panel.tabs.currentWidget() is window.bottom_panel.terminal
    finally:
        window.close()


def test_terminal_actions_report_when_no_terminal_is_open(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.clear_terminal()
        assert window.status_bar.message_text == "No terminal is open"

        window.stop_terminal()
        assert window.status_bar.message_text == "No terminal is open"

        window.close_all_terminals()
        assert window.status_bar.message_text == "All terminals closed"
    finally:
        window.close()


def test_terminal_working_directory_follows_the_project(qapp, project_factory, tmp_path) -> None:
    project: LoadedProject = project_factory()
    window = MainWindow(project_root=project.root, settings_store=_store(tmp_path))
    try:
        assert window.bottom_panel.terminal.project_root == project.root.resolve()
        assert window.bottom_panel.terminal.terminal_count == 0
    finally:
        window.close()


def test_theme_switch_propagates_to_the_terminal_panel(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    try:
        window.set_theme("light")
        assert window.bottom_panel.theme == "light"
        window.set_theme("dark")
        assert window.bottom_panel.theme == "dark"
    finally:
        window.close()


def test_closing_the_window_stops_terminal_processes(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    window = MainWindow(settings_store=_store(tmp_path))
    stopped: list[bool] = []

    monkeypatch.setattr(window.bottom_panel, "close_all", lambda: stopped.append(True))
    window.close()

    assert stopped == [True]


def _core_runner(adapter, requests: list[BuildRequest]):
    def run(request: BuildRequest, *, on_event=None):
        requests.append(request)
        return run_build(
            replace(request, adapters=(adapter,), sdk_status=MISSING_SDK),
            on_event=on_event,
        )

    return run


def test_build_menu_streams_analysis_into_the_build_log(
    qapp, project_factory, adapter_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    requests: list[BuildRequest] = []
    window = MainWindow(
        project_root=project.root,
        settings_store=_store(tmp_path),
        build_runner=_core_runner(adapter_factory("swift", "swift"), requests),
    )
    try:
        assert window.start_analysis() is True
        worker = window.sidebar.problems._worker
        assert worker is not None
        assert worker.wait(10_000)
        for _ in range(5):
            qapp.processEvents()

        assert len(requests) == 1
        assert requests[0].project_root == project.root
        assert requests[0].analyze_only is True
        assert window.sidebar.problems.is_running is False
        assert window.bottom_panel.isHidden() is False
        assert window.bottom_panel.tabs.currentWidget() is window.bottom_panel.build_log
        log = window.bottom_panel.build_log.toPlainText()
        assert "=== Build analysis started ===" in log
        assert "Starting build analysis" in log
        assert "analysis-complete" in log
    finally:
        worker = window.sidebar.problems._worker
        if worker is not None:
            worker.wait(10_000)
        for _ in range(5):
            qapp.processEvents()
        window.close()


def test_close_event_is_refused_while_a_build_is_running(
    qapp, project_factory, adapter_factory, tmp_path, monkeypatch
) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    adapter = adapter_factory("swift", "swift")
    release = threading.Event()
    started = threading.Event()

    def blocking_runner(request: BuildRequest, *, on_event=None):
        started.set()
        assert release.wait(10)
        return run_build(
            replace(request, adapters=(adapter,), sdk_status=MISSING_SDK),
            on_event=on_event,
        )

    window = MainWindow(
        project_root=project.root,
        settings_store=_store(tmp_path),
        build_runner=blocking_runner,
    )
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: None)
    try:
        assert window.start_build() is True
        assert started.wait(10)

        event = QCloseEvent()
        window.closeEvent(event)

        assert event.isAccepted() is False
        assert window.status_bar.message_text == "A build is running"
    finally:
        release.set()
        worker = window.sidebar.problems._worker
        if worker is not None:
            worker.wait(10_000)
        for _ in range(5):
            qapp.processEvents()
        window.close()
