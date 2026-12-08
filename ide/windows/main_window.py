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
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSplitter,
    QWidget,
)

from ide.app.activities import ACTIVITY_BY_ID
from ide.app.application import about_text
from ide.editors.code_editor import CodeEditor
from ide.editors.find_replace import FindReplaceDialog
from ide.files import FileAccessError
from ide.settings import GuiSettings, SettingsError, SettingsStore
from ide.themes import stylesheet_for
from ide.widgets.activity_bar import ActivityBar
from ide.widgets.bottom_panel import BottomPanel
from ide.widgets.editor_area import EditorArea
from ide.widgets.sidebar import Sidebar
from ide.widgets.status_bar import StatusBar
from ide.widgets.terminal_panel import TerminalWidget

_WELCOME_HEADER = """\
Welcome to {project} {version}

This release adds GitHub integration, release checksum automation, and
repository documentation. The Phase 11 GUI build workflow is unchanged.

Implemented:
  - code editing with syntax highlighting and line numbers
  - project file tree
  - project-wide search and replace
  - multiple editor tabs with dirty tracking
  - word-based completion (Ctrl+Space)
  - project diagnostics and shared build execution in the Build page
  - streaming Build Log output for analysis and builds
  - repository link checks and SHA-256 checksum generation for releases
  - save/autosave settings, keyboard shortcuts, and theme switching
  - integrated terminal tabs for PowerShell and Command Prompt
  - extension install, enable, disable, and removal from the sidebar
  - API-level permission checks for extension file, process, network,
    build, and status-message access

Not implemented:
  - operating-system sandboxing for extensions
  - code signing, provisioning, notarization, App Store validation,
    and device installation
  - file/line compiler diagnostics that jump to source positions
  - full-screen console programs in the line-oriented terminal

Builds still require the declared compiler, Apple-compatible linker driver,
and iPhoneOS SDK. A successful build produces an unsigned IPA, not an
installable app.
"""


class MainWindow(QMainWindow):
    """Top-level GUI window with the Phase 8-11 layout, terminal, extensions, and builds."""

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
        self.setMinimumSize(900, 600)

        self.settings_store = settings_store or SettingsStore()
        self.settings = self.settings_store.load()
        self.project: LoadedProject | None = None
        self.project_error: str | None = None
        self.extension_manager = extension_manager or ExtensionManager(project_root=project_root)

        self.activity_bar = ActivityBar(self)
        self.sidebar = Sidebar(
            self,
            settings=self.settings,
            extension_manager=self.extension_manager,
            build_runner=build_runner,
        )
        self.editor_area = EditorArea(self, theme=self.settings.theme)
        self.bottom_panel = BottomPanel(
            self,
            project_root=project_root,
            theme=self.settings.theme,
        )
        self.status_bar = StatusBar(self)
        self.find_dialog = FindReplaceDialog(self.editor_area, self)
        self.find_dialog.hide()

        self._autosave_timer = QTimer(self)
        self._autosave_timer.timeout.connect(self._autosave)

        self._build_layout()
        self._build_menus()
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

        self.splitter = QSplitter(Qt.Orientation.Horizontal, central)
        self.splitter.setObjectName("mainSplitter")
        self.splitter.addWidget(self.sidebar)

        self.editor_splitter = QSplitter(Qt.Orientation.Vertical, central)
        self.editor_splitter.setObjectName("editorSplitter")
        self.editor_splitter.addWidget(self.editor_area)
        self.editor_splitter.addWidget(self.bottom_panel)
        self.editor_splitter.setStretchFactor(0, 1)
        self.editor_splitter.setStretchFactor(1, 0)
        self.editor_splitter.setSizes([620, 180])
        self.bottom_panel.hide()

        self.splitter.addWidget(self.editor_splitter)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([320, 960])

        layout.addWidget(self.activity_bar, 0)
        layout.addWidget(self.splitter, 1)
        self.setCentralWidget(central)

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        self._add_action(
            file_menu,
            "&Open File...",
            self._choose_file,
            QKeySequence.StandardKey.Open,
        )
        self._add_action(
            file_menu,
            "&Save",
            self._save_current_action,
            QKeySequence.StandardKey.Save,
        )
        self._add_action(
            file_menu,
            "Save &All",
            self._save_all_action,
            QKeySequence("Ctrl+Shift+S"),
        )
        self._add_action(
            file_menu,
            "&Close Tab",
            self._close_tab_action,
            QKeySequence.StandardKey.Close,
        )
        file_menu.addSeparator()
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        edit_menu = self.menuBar().addMenu("&Edit")
        self._add_action(
            edit_menu,
            "&Undo",
            lambda: self._editor_method("undo"),
            QKeySequence.StandardKey.Undo,
        )
        self._add_action(
            edit_menu,
            "&Redo",
            lambda: self._editor_method("redo"),
            QKeySequence.StandardKey.Redo,
        )
        edit_menu.addSeparator()
        self._add_action(
            edit_menu,
            "Cu&t",
            lambda: self._editor_method("cut"),
            QKeySequence.StandardKey.Cut,
        )
        self._add_action(
            edit_menu,
            "&Copy",
            lambda: self._editor_method("copy"),
            QKeySequence.StandardKey.Copy,
        )
        self._add_action(
            edit_menu,
            "&Paste",
            lambda: self._editor_method("paste"),
            QKeySequence.StandardKey.Paste,
        )
        edit_menu.addSeparator()
        self._add_action(edit_menu, "&Find", self.show_find, QKeySequence.StandardKey.Find)
        self._add_action(
            edit_menu,
            "&Replace",
            self.show_replace,
            QKeySequence("Ctrl+H"),
        )
        self._add_action(
            edit_menu,
            "&Go to Line...",
            self._goto_line_action,
            QKeySequence("Ctrl+G"),
        )
        self._add_action(
            edit_menu,
            "&Complete",
            self.complete_current,
            QKeySequence("Ctrl+Space"),
        )

        view_menu = self.menuBar().addMenu("&View")
        self._toggle_sidebar_action = QAction("Toggle &Sidebar", self)
        self._toggle_sidebar_action.setCheckable(True)
        self._toggle_sidebar_action.setChecked(True)
        self._toggle_sidebar_action.setShortcut(QKeySequence("Ctrl+B"))
        self._toggle_sidebar_action.triggered.connect(self._set_sidebar_visible)
        view_menu.addAction(self._toggle_sidebar_action)

        self._toggle_terminal_action = QAction("Toggle &Terminal", self)
        self._toggle_terminal_action.setCheckable(True)
        self._toggle_terminal_action.setShortcut(QKeySequence("Ctrl+`"))
        self._toggle_terminal_action.triggered.connect(self.toggle_terminal)
        view_menu.addAction(self._toggle_terminal_action)

        self._toggle_bottom_panel_action = QAction("Toggle &Bottom Panel", self)
        self._toggle_bottom_panel_action.setCheckable(True)
        self._toggle_bottom_panel_action.setShortcut(QKeySequence("Ctrl+J"))
        self._toggle_bottom_panel_action.triggered.connect(self.toggle_bottom_panel)
        view_menu.addAction(self._toggle_bottom_panel_action)

        theme_menu = view_menu.addMenu("&Theme")
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_actions: dict[str, QAction] = {}
        for theme, label in (("dark", "&Dark"), ("light", "&Light")):
            action = QAction(label, self)
            action.setCheckable(True)
            action.setData(theme)
            action.triggered.connect(
                lambda _checked=False, selected=theme: self.set_theme(selected)
            )
            self._theme_group.addAction(action)
            theme_menu.addAction(action)
            self._theme_actions[theme] = action

        view_menu.addSeparator()
        self._add_action(
            view_menu,
            "&Next Tab",
            self.next_tab,
            QKeySequence("Ctrl+Tab"),
        )
        self._add_action(
            view_menu,
            "&Previous Tab",
            self.previous_tab,
            QKeySequence("Ctrl+Shift+Tab"),
        )

        terminal_menu = self.menuBar().addMenu("&Terminal")
        self._add_action(
            terminal_menu,
            "&New Terminal",
            self.new_terminal_action,
            QKeySequence("Ctrl+Shift+`"),
        )
        self._add_action(
            terminal_menu,
            "Run &dsap Command...",
            self.run_dsap_command_action,
            QKeySequence("Ctrl+Shift+D"),
        )
        self._add_action(
            terminal_menu,
            "Run dsap --&version",
            self.run_dsap_version,
        )
        self._add_action(
            terminal_menu,
            "Run dsap &doctor",
            self.run_dsap_doctor,
        )
        terminal_menu.addSeparator()
        self._add_action(
            terminal_menu,
            "&Clear Active Terminal",
            self.clear_terminal,
        )
        self._add_action(
            terminal_menu,
            "&Stop Active Terminal",
            self.stop_terminal,
        )
        self._add_action(
            terminal_menu,
            "Close &All Terminals",
            self.close_all_terminals,
        )

        build_menu = self.menuBar().addMenu("&Build")
        self._add_action(
            build_menu,
            "&Analyze Project",
            self.start_analysis,
            QKeySequence("Ctrl+Shift+A"),
        )
        self._add_action(
            build_menu,
            "&Build Project",
            self.start_build,
            QKeySequence("Ctrl+Shift+B"),
        )
        self._add_action(
            build_menu,
            "Show Build &Log",
            self.show_build_log,
        )

        help_menu = self.menuBar().addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def _add_action(
        self,
        menu: QMenu,
        text: str,
        callback: Callable[..., object],
        shortcut: QKeySequence | QKeySequence.StandardKey | None = None,
    ) -> QAction:
        action = QAction(text, self)
        if shortcut is not None:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)
        return action

    def _connect_signals(self) -> None:
        self.activity_bar.activity_changed.connect(self._on_activity_changed)
        self.sidebar.explorer.file_open_requested.connect(self._open_path_from_string)
        self.sidebar.search_panel.result_activated.connect(self.open_location)
        self.sidebar.search_panel.files_replaced.connect(self._on_files_replaced)
        self.sidebar.settings_page.settings_changed.connect(self._on_settings_changed)
        self.sidebar.extensions_page.status_message.connect(self.status_bar.set_message)
        self.sidebar.problems.status_message.connect(self.status_bar.set_message)
        self.sidebar.problems.build_started.connect(self._on_build_started)
        self.sidebar.problems.build_log.connect(self._on_build_log)
        self.sidebar.problems.build_finished.connect(self._on_build_finished)
        self.sidebar.problems.show_log_requested.connect(self.show_build_log)

        self.editor_area.cursor_position_changed.connect(self.status_bar.set_cursor_position)
        self.editor_area.current_file_changed.connect(self._on_current_file_changed)
        self.editor_area.dirty_changed.connect(self._on_dirty_changed)
        self.editor_area.file_saved.connect(self._on_file_saved)
        self.editor_area.save_error.connect(self._on_save_error)
        self.editor_area.reload_conflict.connect(self._on_reload_conflict)

        self.bottom_panel.status_message.connect(self.status_bar.set_message)
        self.bottom_panel.tabs.currentChanged.connect(self._sync_panel_actions)
        self._extension_unsubscribe = self.extension_manager.add_ui_listener(
            self._on_extension_ui_message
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
        self.status_bar.set_project(self.project, self.project_error)
        self.bottom_panel.set_project_root(self.project.root if self.project is not None else None)
        self.extension_manager.set_project_root(
            self.project.root if self.project is not None else None
        )
        if self.project_error is not None:
            self.status_bar.set_message("Project configuration error")
        elif self.project is None:
            self.status_bar.set_message("Ready (no project)")
        else:
            self.status_bar.set_message("Ready")

    def _load_extensions(self) -> None:
        try:
            self.extension_manager.load_enabled()
        except DsapError as exc:
            self.status_bar.set_message(f"Extensions: {exc.message}")
        self.sidebar.extensions_page.refresh()

    def _on_extension_ui_message(self, extension_id: str, message: str) -> None:
        self.status_bar.set_message(f"{extension_id}: {message}")

    def _refresh_welcome(self) -> None:
        header = _WELCOME_HEADER.format(project=__project_name__, version=__version__)
        if self.project is not None:
            config = self.project.config
            project_line = (
                f"\nProject: {config.project.name}\n"
                f"Bundle: {config.project.bundle_id}\n"
                f"Target: iOS {config.target.minimum_version}\n"
                f"Root: {self.project.root}\n"
            )
        elif self.project_error is not None:
            project_line = f"\nProject configuration error:\n{self.project_error}\n"
        else:
            project_line = (
                "\nNo dsap.toml was found from the current directory.\n"
                "Run 'dsap init NAME' or start the GUI inside a project.\n"
            )
        self.editor_area.set_welcome_text(header + project_line)

    def _on_activity_changed(self, activity_id: str) -> None:
        activity = ACTIVITY_BY_ID.get(activity_id)
        if activity is None:
            return
        self.sidebar.set_activity(activity_id)
        self.status_bar.set_activity(activity.label)
        if activity_id == "build" and not self.sidebar.problems.is_running:
            self.sidebar.problems.refresh()

    def start_analysis(self) -> bool:
        """Run the shared build pipeline in analysis mode."""

        if self.project is None:
            self.status_bar.set_message("Open a project before analyzing")
            return False
        return self.sidebar.problems.start_analysis()

    def start_build(self) -> bool:
        """Run the shared build pipeline from the GUI."""

        if self.project is None:
            self.status_bar.set_message("Open a project before building")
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
        self.bottom_panel.append_build_log(f"=== Build {mode} started ===\n")

    def _on_build_log(self, text: str) -> None:
        self.bottom_panel.append_build_log(text)

    def _on_build_finished(self, result: object) -> None:
        if not isinstance(result, BuildRun):
            return
        path = result.ipa_result.ipa_path if result.ipa_result is not None else None
        if path is not None and result.ipa_result is not None and result.ipa_result.succeeded:
            self.status_bar.set_message(f"Unsigned IPA packaged: {path}")
        elif result.errors:
            self.status_bar.set_message(f"Build blocked: {len(result.errors)} error(s)")
        else:
            self.status_bar.set_message(f"Build finished: {result.outcome}")

    # -- files ------------------------------------------------------------

    def _choose_file(self) -> None:
        start = str(self.project.root) if self.project is not None else str(Path.cwd())
        path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Open File",
            start,
            "Text files (*.swift *.c *.h *.cpp *.hpp *.m *.mm *.rs *.py *.toml *.json "
            "*.md *.yaml *.yml *.sh *.ps1);;All files (*)",
        )
        if path:
            self.open_path(Path(path))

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
            self.status_bar.set_message(f"Could not open {path.name}")
            QMessageBox.warning(self, "Could not open file", detail)
            return None

        self.sidebar.explorer.reveal_path(editor.path)
        self.status_bar.set_message(f"Opened {editor.path.name}")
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
            self.status_bar.set_message("No file is open")
            return False
        return self.editor_area.save_current()

    def save_all(self) -> tuple[Path, ...]:
        """Save every modified editor tab."""

        saved = self.editor_area.save_all()
        if saved:
            self.status_bar.set_message(f"Saved {len(saved)} file(s)")
        else:
            self.status_bar.set_message("No unsaved changes")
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
            self.status_bar.set_message("No file is open")
            return
        getattr(editor, name)()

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
            self.status_bar.set_message("No file is open")
            return False
        line, accepted = QInputDialog.getInt(
            self,
            "Go to Line",
            "Line number:",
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
            self.status_bar.set_message("No file is open")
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
            "Run dsap Command",
            "Arguments (for example: build --analyze):",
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
            self.status_bar.set_message("No terminal is open")
            return
        terminal.clear_output()

    def stop_terminal(self) -> None:
        """Stop the shell in the active terminal."""

        terminal = self.bottom_panel.terminal.active_terminal()
        if terminal is None:
            self.status_bar.set_message("No terminal is open")
            return
        terminal.stop()

    def close_all_terminals(self) -> None:
        """Stop every shell and close all terminal tabs."""

        self.bottom_panel.terminal.close_all()
        self.status_bar.set_message("All terminals closed")
        self._sync_panel_actions()

    # -- settings and theme ----------------------------------------------

    def set_theme(self, theme: str) -> None:
        """Switch the GUI theme and persist the choice."""

        self._on_settings_changed(
            GuiSettings(
                theme=theme,
                autosave_enabled=self.settings.autosave_enabled,
                autosave_delay_ms=self.settings.autosave_delay_ms,
            )
        )

    def _on_settings_changed(self, settings: object) -> None:
        if not isinstance(settings, GuiSettings):
            return
        self.settings = settings.normalised()
        self.sidebar.settings_page.set_settings(self.settings)
        self._apply_theme()
        self._configure_autosave()
        try:
            self.settings_store.save(self.settings)
        except SettingsError as exc:
            self.status_bar.set_message(f"Settings not saved: {exc.message}")
        else:
            self.status_bar.set_message("Settings saved")

    def _apply_theme(self) -> None:
        application = QApplication.instance()
        if isinstance(application, QApplication):
            application.setStyleSheet(stylesheet_for(self.settings.theme))
        self.editor_area.set_theme(self.settings.theme)
        self.bottom_panel.set_theme(self.settings.theme)
        for theme, action in self._theme_actions.items():
            action.setChecked(theme == self.settings.theme)

    def _configure_autosave(self) -> None:
        self._autosave_timer.stop()
        if self.settings.autosave_enabled:
            self._autosave_timer.start(self.settings.autosave_delay_ms)

    def _autosave(self) -> None:
        if not self.editor_area.has_unsaved_changes():
            return
        saved = self.editor_area.save_all()
        if saved:
            self.status_bar.set_message(f"Autosaved {len(saved)} file(s)")

    # -- editor signals ---------------------------------------------------

    def _on_current_file_changed(self, path: str) -> None:
        self.status_bar.set_file(path or None)
        self._update_window_title()

    def _on_dirty_changed(self, dirty: bool) -> None:
        del dirty
        self._update_window_title()

    def _on_file_saved(self, path: str) -> None:
        name = Path(path).name
        self.status_bar.set_message(f"Saved {name}")
        self._update_window_title()

    def _on_save_error(self, path: str, detail: str) -> None:
        self.status_bar.set_message(f"Could not save {Path(path).name}")
        QMessageBox.warning(self, "Could not save file", detail)

    def _on_reload_conflict(self, path: str) -> None:
        self.status_bar.set_message(f"Not reloaded {Path(path).name}: the tab has unsaved changes")

    def _on_files_replaced(self, paths: object) -> None:
        if not isinstance(paths, tuple):
            return
        reloaded = self.editor_area.reload_paths(paths)
        self.sidebar.explorer.refresh()
        self.status_bar.set_message(
            f"Replaced text in {len(paths)} file(s); reloaded {len(reloaded)} open tab(s)"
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

        self._set_sidebar_visible(not self.sidebar.isVisible())

    def show_about(self) -> None:
        """Show the About dialog with the tested scope and limitations."""

        QMessageBox.about(self, f"About {__project_name__}", about_text())

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt API name
        if self.sidebar.problems.is_running:
            self.status_bar.set_message("A build is running")
            QMessageBox.warning(
                self,
                "Build in progress",
                "A build or analysis is still running. Wait for it to finish before "
                "closing the window.",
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
