"""Main window for the Dev ipa code GUI."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from pathlib import Path

from dsap import __project_name__, __version__
from dsap.build import BuildRun, BuildRunner
from dsap.config import LoadedProject, load_project
from dsap.core.errors import DsapError, ProjectNotFoundError
from dsap.extensions import ExtensionManager
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSizePolicy,
    QSplitter,
    QToolBar,
    QWidget,
)

from ide.app.activities import activity_for
from ide.app.application import about_text
from ide.editors.code_editor import CodeEditor
from ide.editors.find_replace import FindReplaceDialog
from ide.files import FileAccessError
from ide.i18n import language_name, normalise_language, tr
from ide.icons import app_icon, themed_icon
from ide.settings import GuiSettings, SettingsError, SettingsStore
from ide.themes import stylesheet_for
from ide.widgets.activity_bar import ActivityBar
from ide.widgets.bottom_panel import BottomPanel
from ide.widgets.editor_area import EditorArea
from ide.widgets.inspector import InspectorPane
from ide.widgets.jump_bar import JumpBar
from ide.widgets.sidebar import Sidebar
from ide.widgets.status_bar import StatusBar
from ide.widgets.terminal_panel import TerminalWidget

_TOOLBAR_ICONS: dict[str, str] = {
    "action.open_file": "toolbar-open",
    "action.open_folder": "folder",
    "action.save": "toolbar-save",
    "action.toggle_sidebar": "toolbar-sidebar",
    "action.toggle_inspector": "toolbar-inspector",
    "action.toggle_bottom_panel": "toolbar-bottom-panel",
    "action.analyze": "toolbar-analyze",
    "action.build": "activity-build",
}


class MainWindow(QMainWindow):
    """Top-level GUI window with editing, terminals, extensions, and builds."""

    def __init__(
        self,
        project_root: Path | None = None,
        parent: QWidget | None = None,
        *,
        settings_store: SettingsStore | None = None,
        extension_manager: ExtensionManager | None = None,
        build_runner: BuildRunner | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("MainWindow")
        self.resize(1280, 800)
        self.setMinimumSize(800, 520)

        self.settings_store = settings_store or SettingsStore()
        self.settings = self.settings_store.load()
        self._language = normalise_language(self.settings.language)
        theme = self.settings.theme
        self._message_key: str | None = None
        self._message_values: dict[str, object] = {}
        self.project: LoadedProject | None = None
        self.project_error: str | None = None
        self.extension_manager = extension_manager or ExtensionManager(project_root=project_root)

        self.setWindowIcon(app_icon())
        self.activity_bar = ActivityBar(self, language=self._language, theme=theme)
        self.sidebar = Sidebar(
            self,
            settings=self.settings,
            extension_manager=self.extension_manager,
            build_runner=build_runner,
            language=self._language,
            theme=theme,
        )
        self.editor_area = EditorArea(
            self,
            theme=theme,
            language=self._language,
        )
        self.bottom_panel = BottomPanel(
            self,
            project_root=project_root,
            theme=theme,
            language=self._language,
        )
        self.inspector = InspectorPane(
            self,
            language=self._language,
            theme=theme,
        )
        self.jump_bar = JumpBar(
            self,
            language=self._language,
            theme=theme,
        )
        self.status_bar = StatusBar(self, language=self._language)
        self.find_dialog = FindReplaceDialog(
            self.editor_area,
            self,
            language=self._language,
        )
        self.find_dialog.hide()

        self._autosave_timer = QTimer(self)
        self._autosave_timer.timeout.connect(self._autosave)

        self._build_menus()
        self._build_layout()
        self._build_toolbar()
        self.setStatusBar(self.status_bar)
        self._connect_signals()

        self._load_project(project_root)
        self._load_extensions()
        self._refresh_welcome()
        self._apply_theme()
        self._configure_autosave()
        self._update_window_title()

    # -- construction -----------------------------------------------------

    def _build_layout(self) -> None:
        central = QWidget(self)
        central.setObjectName("centralWidget")
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.navigator = QWidget(central)
        self.navigator.setObjectName("navigator")
        navigator_layout = QHBoxLayout(self.navigator)
        navigator_layout.setContentsMargins(0, 0, 0, 0)
        navigator_layout.setSpacing(0)
        navigator_layout.addWidget(self.activity_bar)
        navigator_layout.addWidget(self.sidebar, 1)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, central)
        self.splitter.setObjectName("mainSplitter")
        self.splitter.addWidget(self.navigator)

        self.editor_splitter = QSplitter(Qt.Orientation.Vertical, central)
        self.editor_splitter.setObjectName("editorSplitter")
        self.editor_splitter.addWidget(self.editor_area)
        self.editor_splitter.addWidget(self.bottom_panel)
        self.editor_splitter.setStretchFactor(0, 1)
        self.editor_splitter.setStretchFactor(1, 0)
        self.editor_splitter.setSizes([620, 180])
        self.bottom_panel.hide()

        self.splitter.addWidget(self.editor_splitter)
        self.splitter.addWidget(self.inspector)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)
        self.splitter.setSizes([300, 980, 280])
        self.inspector.hide()

        layout.addWidget(self.splitter, 1)
        self.setCentralWidget(central)

    def _build_toolbar(self) -> None:
        self.toolbar = QToolBar(self)
        self.toolbar.setObjectName("mainToolBar")
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.toolbar.setIconSize(QSize(18, 18))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        for key in ("action.open_file", "action.open_folder", "action.save"):
            self.toolbar.addAction(self._actions[key])
        self.toolbar.addSeparator()
        for key in (
            "action.toggle_sidebar",
            "action.toggle_inspector",
            "action.toggle_bottom_panel",
        ):
            self.toolbar.addAction(self._actions[key])
        self.toolbar.addSeparator()
        self.toolbar.addWidget(self._toolbar_stretch())
        self.toolbar.addWidget(self.jump_bar)
        self.toolbar.addWidget(self._toolbar_stretch())
        self.toolbar.addSeparator()
        for key in ("action.analyze", "action.build"):
            self.toolbar.addAction(self._actions[key])
        self._update_toolbar_icons()

    def _toolbar_stretch(self) -> QWidget:
        spacer = QWidget(self)
        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        return spacer

    def _build_menus(self) -> None:
        self._menus: dict[str, QMenu] = {}
        self._actions: dict[str, QAction] = {}

        file_menu = self.menuBar().addMenu("")
        self._menus["file"] = file_menu
        self._add_action(
            file_menu,
            "action.open_file",
            self._choose_file,
            QKeySequence.StandardKey.Open,
        )
        self._add_action(
            file_menu,
            "action.open_folder",
            self._choose_folder,
            QKeySequence("Ctrl+Shift+O"),
        )
        self._add_action(
            file_menu,
            "action.save",
            self._save_current_action,
            QKeySequence.StandardKey.Save,
        )
        self._add_action(
            file_menu,
            "action.save_all",
            self._save_all_action,
            QKeySequence("Ctrl+Shift+S"),
        )
        self._add_action(
            file_menu,
            "action.close_tab",
            self._close_tab_action,
            QKeySequence.StandardKey.Close,
        )
        file_menu.addSeparator()
        exit_action = QAction("", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        self._actions["action.exit"] = exit_action

        edit_menu = self.menuBar().addMenu("")
        self._menus["edit"] = edit_menu
        self._add_action(
            edit_menu,
            "action.undo",
            self._edit_undo,
            QKeySequence.StandardKey.Undo,
        )
        self._add_action(
            edit_menu,
            "action.redo",
            self._edit_redo,
            QKeySequence.StandardKey.Redo,
        )
        edit_menu.addSeparator()
        self._add_action(
            edit_menu,
            "action.cut",
            self._edit_cut,
            QKeySequence.StandardKey.Cut,
        )
        self._add_action(
            edit_menu,
            "action.copy",
            self._edit_copy,
            QKeySequence.StandardKey.Copy,
        )
        self._add_action(
            edit_menu,
            "action.paste",
            self._edit_paste,
            QKeySequence.StandardKey.Paste,
        )
        edit_menu.addSeparator()
        self._add_action(
            edit_menu,
            "action.find",
            self.show_find,
            QKeySequence.StandardKey.Find,
        )
        self._add_action(
            edit_menu,
            "action.replace",
            self.show_replace,
            QKeySequence("Ctrl+H"),
        )
        self._add_action(
            edit_menu,
            "action.goto_line",
            self._goto_line_action,
            QKeySequence("Ctrl+G"),
        )
        self._add_action(
            edit_menu,
            "action.complete",
            self.complete_current,
            QKeySequence("Ctrl+Space"),
        )

        view_menu = self.menuBar().addMenu("")
        self._menus["view"] = view_menu
        self._toggle_sidebar_action = QAction("", self)
        self._toggle_sidebar_action.setCheckable(True)
        self._toggle_sidebar_action.setChecked(True)
        self._toggle_sidebar_action.setShortcut(QKeySequence("Ctrl+Alt+B"))
        self._toggle_sidebar_action.triggered.connect(self._set_sidebar_visible)
        view_menu.addAction(self._toggle_sidebar_action)
        self._actions["action.toggle_sidebar"] = self._toggle_sidebar_action

        self._toggle_inspector_action = QAction("", self)
        self._toggle_inspector_action.setCheckable(True)
        self._toggle_inspector_action.setChecked(False)
        self._toggle_inspector_action.setShortcut(QKeySequence("Ctrl+Alt+I"))
        self._toggle_inspector_action.triggered.connect(self._set_inspector_visible)
        view_menu.addAction(self._toggle_inspector_action)
        self._actions["action.toggle_inspector"] = self._toggle_inspector_action

        self._toggle_terminal_action = QAction("", self)
        self._toggle_terminal_action.setCheckable(True)
        self._toggle_terminal_action.setShortcut(QKeySequence("Ctrl+J"))
        self._toggle_terminal_action.triggered.connect(self.toggle_terminal)
        view_menu.addAction(self._toggle_terminal_action)
        self._actions["action.toggle_terminal"] = self._toggle_terminal_action

        self._toggle_bottom_panel_action = QAction("", self)
        self._toggle_bottom_panel_action.setCheckable(True)
        self._toggle_bottom_panel_action.setShortcut(QKeySequence("Ctrl+`"))
        self._toggle_bottom_panel_action.triggered.connect(self.toggle_bottom_panel)
        view_menu.addAction(self._toggle_bottom_panel_action)
        self._actions["action.toggle_bottom_panel"] = self._toggle_bottom_panel_action

        theme_menu = view_menu.addMenu("")
        self._menus["theme"] = theme_menu
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_actions: dict[str, QAction] = {}
        for theme in ("dark", "light"):
            action = QAction("", self)
            action.setCheckable(True)
            action.setData(theme)
            action.triggered.connect(self._on_theme_action_triggered)
            self._theme_group.addAction(action)
            theme_menu.addAction(action)
            self._theme_actions[theme] = action

        view_menu.addSeparator()
        self._add_action(
            view_menu,
            "action.next_tab",
            self.next_tab,
            QKeySequence("Ctrl+Tab"),
        )
        self._add_action(
            view_menu,
            "action.previous_tab",
            self.previous_tab,
            QKeySequence("Ctrl+Shift+Tab"),
        )

        terminal_menu = self.menuBar().addMenu("")
        self._menus["terminal"] = terminal_menu
        self._add_action(
            terminal_menu,
            "action.new_terminal",
            self.new_terminal_action,
            QKeySequence("Ctrl+Shift+`"),
        )
        self._add_action(
            terminal_menu,
            "action.run_dsap_command",
            self.run_dsap_command_action,
            QKeySequence("Ctrl+Shift+D"),
        )
        self._add_action(
            terminal_menu,
            "action.run_version",
            self.run_dsap_version,
        )
        self._add_action(
            terminal_menu,
            "action.run_doctor",
            self.run_dsap_doctor,
        )
        terminal_menu.addSeparator()
        self._add_action(
            terminal_menu,
            "action.clear_terminal",
            self.clear_terminal,
        )
        self._add_action(
            terminal_menu,
            "action.stop_terminal",
            self.stop_terminal,
        )
        self._add_action(
            terminal_menu,
            "action.close_all_terminals",
            self.close_all_terminals,
        )

        build_menu = self.menuBar().addMenu("")
        self._menus["build"] = build_menu
        self._add_action(
            build_menu,
            "action.analyze",
            self.start_analysis,
            QKeySequence("Ctrl+Shift+A"),
        )
        self._add_action(
            build_menu,
            "action.build",
            self.start_build,
            QKeySequence("Ctrl+B"),
        )
        self._add_action(
            build_menu,
            "action.show_build_log",
            self.show_build_log,
        )

        help_menu = self.menuBar().addMenu("")
        self._menus["help"] = help_menu
        self._about_action = QAction("", self)
        self._about_action.triggered.connect(self.show_about)
        help_menu.addAction(self._about_action)
        self._actions["action.about"] = self._about_action

        self._retranslate_menus()

    def _add_action(
        self,
        menu: QMenu,
        key: str,
        callback: Callable[..., object],
        shortcut: QKeySequence | QKeySequence.StandardKey | None = None,
    ) -> QAction:
        action = QAction("", self)
        if shortcut is not None:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)
        self._actions[key] = action
        return action

    def _retranslate_menus(self) -> None:
        for name, key in (
            ("file", "menu.file"),
            ("edit", "menu.edit"),
            ("view", "menu.view"),
            ("theme", "menu.theme"),
            ("terminal", "menu.terminal"),
            ("build", "menu.build"),
            ("help", "menu.help"),
        ):
            self._menus[name].setTitle(tr(self._language, key))
        for key, action in self._actions.items():
            text = tr(self._language, key)
            action.setText(text)
            action.setToolTip(text.replace("&", ""))
        for theme, action in self._theme_actions.items():
            text = tr(self._language, f"action.theme_{theme}")
            action.setText(text)
            action.setToolTip(text.replace("&", ""))

    def _connect_signals(self) -> None:
        self.activity_bar.activity_changed.connect(self._on_activity_changed)
        self.jump_bar.project_activated.connect(self._show_explorer)
        self.jump_bar.file_selected.connect(self._on_jump_bar_file_selected)
        self.inspector.hide_requested.connect(self._on_inspector_hide_requested)
        self.sidebar.explorer.file_open_requested.connect(self._open_path_from_string)
        self.sidebar.search_panel.result_activated.connect(self.open_location)
        self.sidebar.search_panel.files_replaced.connect(self._on_files_replaced)
        self.sidebar.settings_page.settings_changed.connect(self._on_settings_changed)
        self.sidebar.extensions_page.status_message.connect(self._on_status_message)
        self.sidebar.problems.status_message.connect(self._on_status_message)
        self.sidebar.problems.build_started.connect(self._on_build_started)
        self.sidebar.problems.build_log.connect(self._on_build_log)
        self.sidebar.problems.build_finished.connect(self._on_build_finished)
        self.sidebar.problems.build_failed.connect(self._on_build_failed)
        self.sidebar.problems.build_progress.connect(self._on_build_progress)
        self.sidebar.problems.toolchain_changed.connect(self._on_toolchain_changed)
        self.sidebar.problems.diagnostics_changed.connect(self._on_diagnostics_changed)
        self.sidebar.problems.show_log_requested.connect(self.show_build_log)

        self.editor_area.cursor_position_changed.connect(self.status_bar.set_cursor_position)
        self.editor_area.current_file_changed.connect(self._on_current_file_changed)
        self.editor_area.line_count_changed.connect(self._on_line_count_changed)
        self.editor_area.dirty_changed.connect(self._on_dirty_changed)
        self.editor_area.file_saved.connect(self._on_file_saved)
        self.editor_area.save_error.connect(self._on_save_error)
        self.editor_area.reload_conflict.connect(self._on_reload_conflict)

        self.bottom_panel.status_message.connect(self._on_status_message)
        self.bottom_panel.hide_requested.connect(self._on_bottom_panel_hide_requested)
        self.bottom_panel.tabs.currentChanged.connect(self._sync_panel_actions)
        self._extension_unsubscribe = self.extension_manager.add_ui_listener(
            self._on_extension_ui_message
        )

    # -- status messages --------------------------------------------------

    def _set_status_message(self, key: str, **values: object) -> None:
        """Show a translatable status message and remember it for retranslation."""

        self._message_key = key
        self._message_values = values
        self.status_bar.set_message(tr(self._language, key, **values))

    def _clear_status_message(self) -> None:
        self._message_key = None
        self._message_values = {}

    def _on_status_message(self, text: str) -> None:
        """Show a message that was already translated by its source widget."""

        self._clear_status_message()
        self.status_bar.set_message(text)

    def _refresh_status_message(self) -> None:
        if self._message_key is not None:
            self.status_bar.set_message(
                tr(self._language, self._message_key, **self._message_values)
            )

    # -- project ----------------------------------------------------------

    def _load_project(self, project_root: Path | None) -> None:
        try:
            project = load_project(project_root)
        except ProjectNotFoundError:
            self.project = None
            self.project_error = None
        except DsapError as exc:
            self.project = None
            self.project_error = exc.message
        else:
            self.project = project
            self.project_error = None

        self.sidebar.set_project(self.project, self.project_error)
        self.jump_bar.set_project(self.project, self.project_error)
        self.inspector.set_project(self.project, self.project_error)
        self.status_bar.set_project(self.project, self.project_error)
        self.status_bar.set_build_mode(None)
        self.status_bar.set_build_state("idle")
        self.bottom_panel.set_project_root(self.project.root if self.project is not None else None)
        self.extension_manager.set_project_root(
            self.project.root if self.project is not None else None
        )
        if self.project_error is not None:
            self._set_status_message("status.project_error")
        elif self.project is None:
            self._set_status_message("status.ready_no_project")
        else:
            self._set_status_message("status.ready")

    def _load_extensions(self) -> None:
        try:
            self.extension_manager.load_enabled()
        except DsapError as exc:
            self._set_status_message("status.extensions", message=exc.message)
        self.sidebar.extensions_page.refresh()

    def _on_extension_ui_message(self, extension_id: str, message: str) -> None:
        self._clear_status_message()
        self.status_bar.set_message(f"{extension_id}: {message}")

    def _refresh_welcome(self) -> None:
        header = tr(
            self._language,
            "welcome.header",
            project=__project_name__,
            version=__version__,
        )
        if self.project is not None:
            config = self.project.config
            project_line = tr(
                self._language,
                "welcome.project",
                name=config.project.name,
                bundle=config.project.bundle_id,
                target=config.target.minimum_version,
                root=self.project.root,
            )
        elif self.project_error is not None:
            project_line = tr(
                self._language,
                "welcome.project_error",
                error=self.project_error,
            )
        else:
            project_line = tr(self._language, "welcome.no_project")
        self.editor_area.set_welcome_text(header + project_line)

    def _on_activity_changed(self, activity_id: str) -> None:
        activity = activity_for(activity_id, self._language)
        if activity is None:
            return
        if self.sidebar.isHidden():
            self._set_sidebar_visible(True)
        self.sidebar.set_activity(activity_id)
        self.status_bar.set_activity(activity_id)
        if activity_id == "build" and not self.sidebar.problems.is_running:
            self.sidebar.problems.refresh()

    def start_analysis(self) -> bool:
        """Run the shared build pipeline in analysis mode."""

        if self.project is None:
            self._set_status_message("status.open_project_before_analyzing")
            return False
        return self.sidebar.problems.start_analysis()

    def start_build(self) -> bool:
        """Run the shared build pipeline from the GUI."""

        if self.project is None:
            self._set_status_message("status.open_project_before_building")
            return False
        return self.sidebar.problems.start_build()

    def show_build_log(self) -> None:
        """Show the Bottom Panel with the Build Log tab selected."""

        self.bottom_panel.show_build_log()
        self._set_bottom_panel_visible(True)
        self._sync_panel_actions()

    def _on_build_started(self, mode: str) -> None:
        self.show_build_log()
        self.bottom_panel.clear_build_log()
        mode_text = tr(
            self._language,
            "mode.analysis" if mode == "analysis" else "mode.build",
        )
        self.bottom_panel.append_build_log(
            tr(self._language, "status.build_started", mode=mode_text)
        )
        self.status_bar.set_build_state("running")

    def _on_build_log(self, text: str) -> None:
        self.bottom_panel.append_build_log(text)

    def _on_build_progress(self, running: bool, stage: str) -> None:
        if running:
            self.status_bar.set_build_state("running", stage=stage or None)

    def _on_toolchain_changed(self, mode: str) -> None:
        self.status_bar.set_build_mode(mode)

    def _on_diagnostics_changed(self, diagnostics: object) -> None:
        if not isinstance(diagnostics, tuple):
            diagnostics = tuple(diagnostics) if isinstance(diagnostics, list) else ()
        self.bottom_panel.set_problems(diagnostics)
        errors = sum(1 for item in diagnostics if item.severity == "error")
        warnings = sum(1 for item in diagnostics if item.severity == "warning")
        self.status_bar.set_diagnostics_counts(errors, warnings)

    def _on_build_failed(self, message: str) -> None:
        del message
        self.status_bar.set_build_state("failed")

    def _on_build_finished(self, result: object) -> None:
        if not isinstance(result, BuildRun):
            return
        if result.toolchain is not None:
            self.status_bar.set_build_mode(result.toolchain.mode_label)
        else:
            self.status_bar.set_build_mode(None)
        failed = (
            bool(result.errors)
            or result.outcome == "blocked"
            or any(stage.status == "error" for stage in result.stages)
        )
        self.status_bar.set_build_state("failed" if failed else "succeeded")
        path = result.ipa_result.ipa_path if result.ipa_result is not None else None
        if path is not None and result.ipa_result is not None and result.ipa_result.succeeded:
            self._set_status_message("status.unsigned_ipa_packaged", path=path)
        elif result.errors:
            self._set_status_message(
                "status.build_blocked",
                count=len(result.errors),
            )
        else:
            self._set_status_message(
                "status.build_finished",
                outcome=result.outcome,
            )

    # -- files ------------------------------------------------------------

    def _choose_file(self) -> None:
        start = str(self.project.root) if self.project is not None else str(Path.cwd())
        path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            tr(self._language, "dialog.open_file.title"),
            start,
            tr(self._language, "dialog.open_file.filter"),
        )
        if path:
            self.open_path(Path(path))

    def _choose_folder(self) -> None:
        start = str(self.project.root) if self.project is not None else str(Path.cwd())
        directory = QFileDialog.getExistingDirectory(
            self,
            tr(self._language, "dialog.open_folder.title"),
            start,
        )
        if directory:
            self.open_folder(Path(directory))

    def open_folder(self, path: Path) -> bool:
        """Load the project rooted at *path* and refresh the shell."""

        self._load_project(path)
        self._refresh_welcome()
        self._update_window_title()
        self._show_explorer()
        if self.project is None:
            if self.project_error is not None:
                QMessageBox.warning(
                    self,
                    tr(self._language, "dialog.open_folder.title"),
                    self.project_error,
                )
                self._set_status_message("status.project_error")
            else:
                self._set_status_message("status.opened_folder_no_project", name=path.name)
            return False
        self.sidebar.explorer.select_project_root()
        self._set_status_message("status.opened_folder", name=self.project.root.name)
        return True

    def _open_path_from_string(self, path: str) -> None:
        self.open_path(Path(path))

    def open_path(self, path: Path) -> CodeEditor | None:
        """Open *path* in an editor tab and report failures without crashing."""

        try:
            editor = self.editor_area.open_file(path)
        except FileAccessError as exc:
            detail = exc.message
            if exc.hint:
                detail = f"{detail}\n\n{exc.hint}"
            self._set_status_message("status.could_not_open", name=path.name)
            QMessageBox.warning(
                self,
                tr(self._language, "dialog.open_file.error_title"),
                detail,
            )
            return None

        self.sidebar.explorer.reveal_path(editor.path)
        self._set_status_message("status.opened", name=editor.path.name)
        self._update_window_title()
        return editor

    def open_location(self, path: str, line: int, column: int) -> CodeEditor | None:
        """Open a file and move to a one-based line and column."""

        editor = self.open_path(Path(path))
        if editor is not None:
            editor.goto_line(line, column)
        return editor

    def save_current(self) -> bool:
        """Save the active editor tab."""

        if self.editor_area.current_editor() is None:
            self._set_status_message("status.no_file_open")
            return False
        return self.editor_area.save_current()

    def save_all(self) -> tuple[Path, ...]:
        """Save every modified editor tab."""

        saved = self.editor_area.save_all()
        if saved:
            self._set_status_message("status.saved_count", count=len(saved))
        else:
            self._set_status_message("status.no_unsaved_changes")
        return saved

    def close_current_tab(self) -> bool:
        """Close the active tab, prompting when it has unsaved changes."""

        index = self.editor_area.currentIndex()
        if index < 0:
            return False
        return self.editor_area.close_tab(index)

    # -- editor actions ---------------------------------------------------

    def _save_current_action(self) -> None:
        self.save_current()

    def _save_all_action(self) -> None:
        self.save_all()

    def _close_tab_action(self) -> None:
        self.close_current_tab()

    def _goto_line_action(self) -> None:
        self.goto_line()

    def _editor_method(self, name: str) -> None:
        editor = self.editor_area.current_editor()
        if editor is None:
            self._set_status_message("status.no_file_open")
            return
        getattr(editor, name)()

    def _edit_undo(self) -> None:
        self._editor_method("undo")

    def _edit_redo(self) -> None:
        self._editor_method("redo")

    def _edit_cut(self) -> None:
        self._editor_method("cut")

    def _edit_copy(self) -> None:
        self._editor_method("copy")

    def _edit_paste(self) -> None:
        self._editor_method("paste")

    def _on_theme_action_triggered(self, checked: bool = False) -> None:
        del checked
        action = self.sender()
        if isinstance(action, QAction):
            theme = action.data()
            if isinstance(theme, str):
                self.set_theme(theme)

    def show_find(self) -> None:
        """Show the find/replace dialog in find mode."""

        self.find_dialog.set_replace_mode(False)
        self.find_dialog.show()
        self.find_dialog.raise_()
        self.find_dialog.activateWindow()

    def show_replace(self) -> None:
        """Show the find/replace dialog in replace mode."""

        self.find_dialog.set_replace_mode(True)
        self.find_dialog.show()
        self.find_dialog.raise_()
        self.find_dialog.activateWindow()

    def goto_line(self) -> bool:
        """Prompt for a line number and move the active editor there."""

        editor = self.editor_area.current_editor()
        if editor is None:
            self._set_status_message("status.no_file_open")
            return False
        line, accepted = QInputDialog.getInt(
            self,
            tr(self._language, "dialog.goto_line.title"),
            tr(self._language, "dialog.goto_line.label"),
            editor.textCursor().blockNumber() + 1,
            1,
            max(1, editor.blockCount()),
        )
        if not accepted:
            return False
        return editor.goto_line(line)

    def complete_current(self) -> None:
        """Open word completion for the active editor."""

        editor = self.editor_area.current_editor()
        if editor is None:
            self._set_status_message("status.no_file_open")
            return
        editor.complete()

    def next_tab(self) -> None:
        if self.editor_area.count() > 1:
            self.editor_area.setCurrentIndex(
                (self.editor_area.currentIndex() + 1) % self.editor_area.count()
            )

    def previous_tab(self) -> None:
        if self.editor_area.count() > 1:
            self.editor_area.setCurrentIndex(
                (self.editor_area.currentIndex() - 1) % self.editor_area.count()
            )

    # -- terminal ---------------------------------------------------------

    def toggle_terminal(self) -> None:
        """Show or hide the bottom panel with the Terminal tab selected."""

        terminal_visible = (
            not self.bottom_panel.isHidden()
            and self.bottom_panel.tabs.currentWidget() is self.bottom_panel.terminal
        )
        if terminal_visible:
            self._set_bottom_panel_visible(False)
            return
        self._set_bottom_panel_visible(True)
        self.bottom_panel.show_terminal()
        terminal = self.bottom_panel.terminal.active_terminal()
        if terminal is not None:
            terminal.focus_input()
        self._sync_panel_actions()

    def toggle_bottom_panel(self) -> None:
        """Show or hide the bottom panel without changing the selected tab."""

        self._set_bottom_panel_visible(self.bottom_panel.isHidden())

    def _on_bottom_panel_hide_requested(self) -> None:
        self._set_bottom_panel_visible(False)

    def _set_bottom_panel_visible(self, visible: bool) -> None:
        self.bottom_panel.setVisible(visible)
        self._sync_panel_actions()

    def _sync_panel_actions(self) -> None:
        visible = not self.bottom_panel.isHidden()
        terminal_visible = (
            visible and self.bottom_panel.tabs.currentWidget() is self.bottom_panel.terminal
        )
        self._toggle_terminal_action.setChecked(terminal_visible)
        self._toggle_bottom_panel_action.setChecked(visible)

    def new_terminal_action(self) -> TerminalWidget | None:
        """Open a new terminal tab in the selected shell."""

        self._set_bottom_panel_visible(True)
        self.bottom_panel.tabs.setCurrentWidget(self.bottom_panel.terminal)
        terminal = self.bottom_panel.terminal.new_terminal()
        if terminal is not None:
            terminal.focus_input()
        self._sync_panel_actions()
        return terminal

    def run_dsap_command_action(self) -> bool:
        """Prompt for arguments and run the dsap CLI in the active terminal."""

        arguments, accepted = QInputDialog.getText(
            self,
            tr(self._language, "dialog.run_dsap.title"),
            tr(self._language, "dialog.run_dsap.label"),
            text="--version",
        )
        if not accepted:
            return False
        return self.run_dsap(arguments)

    def run_dsap(self, arguments: str) -> bool:
        """Run ``dsap`` with *arguments* in the active terminal."""

        self._set_bottom_panel_visible(True)
        self.bottom_panel.tabs.setCurrentWidget(self.bottom_panel.terminal)
        started = self.bottom_panel.terminal.run_dsap(arguments)
        self._sync_panel_actions()
        return started

    def run_dsap_version(self) -> bool:
        return self.run_dsap("--version")

    def run_dsap_doctor(self) -> bool:
        return self.run_dsap("doctor")

    def clear_terminal(self) -> None:
        """Clear the transcript of the active terminal."""

        terminal = self.bottom_panel.terminal.active_terminal()
        if terminal is None:
            self._set_status_message("status.no_terminal_open")
            return
        terminal.clear_output()

    def stop_terminal(self) -> None:
        """Stop the shell in the active terminal."""

        terminal = self.bottom_panel.terminal.active_terminal()
        if terminal is None:
            self._set_status_message("status.no_terminal_open")
            return
        terminal.stop()

    def close_all_terminals(self) -> None:
        """Stop every shell and close all terminal tabs."""

        self.bottom_panel.terminal.close_all()
        self._set_status_message("status.all_terminals_closed")
        self._sync_panel_actions()

    # -- settings, language, and theme -----------------------------------

    def set_theme(self, theme: str) -> None:
        """Switch the GUI theme and persist the choice."""

        self._on_settings_changed(
            GuiSettings(
                theme=theme,
                language=self._language,
                autosave_enabled=self.settings.autosave_enabled,
                autosave_delay_ms=self.settings.autosave_delay_ms,
            )
        )

    def _on_settings_changed(self, settings: object) -> None:
        if not isinstance(settings, GuiSettings):
            return
        previous_language = self._language
        self.settings = settings.normalised()
        self.sidebar.settings_page.set_settings(self.settings)
        self._apply_theme()
        self._configure_autosave()
        language_changed = self.settings.language != previous_language
        if language_changed:
            self._apply_language(self.settings.language)
        try:
            self.settings_store.save(self.settings)
        except SettingsError as exc:
            self._set_status_message("status.settings_not_saved", message=exc.message)
        else:
            if language_changed:
                self._set_status_message(
                    "status.language_changed",
                    language=language_name(self._language),
                )
            else:
                self._set_status_message("status.settings_saved")

    def _apply_language(self, language: str) -> None:
        """Apply *language* to every GUI surface without restarting."""

        self._language = normalise_language(language)
        self.activity_bar.retranslate(self._language)
        self.sidebar.retranslate(self._language)
        self.jump_bar.retranslate(self._language)
        self.inspector.retranslate(self._language)
        self.editor_area.retranslate(self._language)
        self.bottom_panel.retranslate(self._language)
        self.status_bar.retranslate(self._language)
        self.find_dialog.retranslate(self._language)
        self._retranslate_menus()
        self._refresh_welcome()
        self._refresh_status_message()
        self._update_window_title()

    def _apply_theme(self) -> None:
        application = QApplication.instance()
        if isinstance(application, QApplication):
            application.setStyleSheet(stylesheet_for(self.settings.theme))
        self.activity_bar.set_theme(self.settings.theme)
        self.sidebar.set_theme(self.settings.theme)
        self.jump_bar.set_theme(self.settings.theme)
        self.inspector.set_theme(self.settings.theme)
        self.editor_area.set_theme(self.settings.theme)
        self.bottom_panel.set_theme(self.settings.theme)
        self._update_toolbar_icons()
        for theme, action in self._theme_actions.items():
            action.setChecked(theme == self.settings.theme)

    def _update_toolbar_icons(self) -> None:
        for key, icon_name in _TOOLBAR_ICONS.items():
            action = self._actions.get(key)
            if action is not None:
                action.setIcon(themed_icon(icon_name, self.settings.theme, size=18))

    def _configure_autosave(self) -> None:
        self._autosave_timer.stop()
        if self.settings.autosave_enabled:
            self._autosave_timer.start(self.settings.autosave_delay_ms)

    def _autosave(self) -> None:
        if not self.editor_area.has_unsaved_changes():
            return
        saved = self.editor_area.save_all()
        if saved:
            self._set_status_message("status.autosaved_count", count=len(saved))

    # -- editor signals ---------------------------------------------------

    def _on_current_file_changed(self, path: str) -> None:
        self.status_bar.set_file(path or None)
        self._refresh_location_widgets()
        self._update_window_title()

    def _refresh_location_widgets(self) -> None:
        """Keep the jump bar, inspector, explorer, and status bar in sync."""

        editor = self.editor_area.current_editor()
        self.jump_bar.set_open_files(self.editor_area.open_paths())
        self.sidebar.explorer.set_dirty_paths(self.editor_area.modified_paths())
        if editor is None:
            self.jump_bar.set_file(None)
            self.inspector.set_file(None)
            self.status_bar.set_encoding(None, None)
            return
        self.jump_bar.set_file(editor.path, modified=editor.is_modified)
        self.inspector.set_file(
            editor.path,
            language=editor.language,
            line_count=editor.line_count,
            modified=editor.is_modified,
            has_bom=editor.has_bom,
        )
        self.status_bar.set_encoding(editor.has_bom, editor.newline)

    def _on_dirty_changed(self, dirty: bool) -> None:
        del dirty
        self._refresh_location_widgets()
        self._update_window_title()

    def _on_line_count_changed(self, line_count: int) -> None:
        del line_count
        self._refresh_location_widgets()

    def _on_file_saved(self, path: str) -> None:
        self._set_status_message("status.saved_file", name=Path(path).name)
        self._update_window_title()

    def _on_save_error(self, path: str, detail: str) -> None:
        self._set_status_message("status.could_not_save", name=Path(path).name)
        QMessageBox.warning(
            self,
            tr(self._language, "dialog.save_file.error_title"),
            detail,
        )

    def _on_reload_conflict(self, path: str) -> None:
        self._set_status_message(
            "status.reload_conflict",
            name=Path(path).name,
        )

    def _on_files_replaced(self, paths: object) -> None:
        if not isinstance(paths, tuple):
            return
        reloaded = self.editor_area.reload_paths(paths)
        self.sidebar.explorer.refresh()
        self._set_status_message(
            "status.replaced_summary",
            count=len(paths),
            tabs=len(reloaded),
        )

    def _update_window_title(self) -> None:
        title = f"{__project_name__} {__version__}"
        editor = self.editor_area.current_editor()
        if editor is not None:
            title = f"{title} - {editor.path.name}"
            if editor.is_modified:
                title = f"{title} *"
        self.setWindowTitle(title)

    # -- window -----------------------------------------------------------

    def _set_sidebar_visible(self, visible: bool) -> None:
        self.sidebar.setVisible(visible)
        self._toggle_sidebar_action.setChecked(visible)

    def toggle_sidebar(self) -> None:
        """Toggle sidebar visibility, matching the View menu action."""

        self._set_sidebar_visible(self.sidebar.isHidden())

    def _on_inspector_hide_requested(self) -> None:
        self._set_inspector_visible(False)

    def _set_inspector_visible(self, visible: bool) -> None:
        self.inspector.setVisible(visible)
        self._toggle_inspector_action.setChecked(visible)
        if visible:
            sizes = self.splitter.sizes()
            if len(sizes) >= 3 and sizes[2] == 0:
                width = 280
                sizes[2] = width
                sizes[1] = max(320, sizes[1] - width)
                self.splitter.setSizes(sizes)

    def toggle_inspector(self) -> None:
        """Toggle the right-hand inspector, matching the View menu action."""

        self._set_inspector_visible(self.inspector.isHidden())

    def _show_explorer(self) -> None:
        self._set_sidebar_visible(True)
        self.activity_bar.set_activity("explorer")
        self.sidebar.set_activity("explorer")
        self.status_bar.set_activity("explorer")

    def _on_jump_bar_file_selected(self, path: str) -> None:
        self.open_path(Path(path))

    def show_about(self) -> None:
        """Show the About dialog with the tested scope and limitations."""

        QMessageBox.about(
            self,
            tr(
                self._language,
                "dialog.about.title",
                project=__project_name__,
            ),
            about_text(self._language),
        )

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt API name
        if self.sidebar.problems.is_running:
            self._set_status_message("status.build_running")
            QMessageBox.warning(
                self,
                tr(self._language, "dialog.build_in_progress.title"),
                tr(self._language, "dialog.build_in_progress.text"),
            )
            event.ignore()
            return
        if not self.editor_area.close_all(prompt=True):
            event.ignore()
            return
        self.bottom_panel.close_all()
        self._extension_unsubscribe()
        self.extension_manager.unload_all()
        with contextlib.suppress(SettingsError):
            self.settings_store.save(self.settings)
        super().closeEvent(event)


__all__ = ["MainWindow"]
