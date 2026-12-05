"""Main window for the Phase 7 GUI foundation."""

from __future__ import annotations

from pathlib import Path

from dsap import __project_name__, __version__
from dsap.config import LoadedProject, load_project
from dsap.core.errors import DsapError, ProjectNotFoundError
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QWidget,
)

from ide.app.activities import ACTIVITY_BY_ID
from ide.app.application import about_text
from ide.widgets.activity_bar import ActivityBar
from ide.widgets.editor_area import EditorArea
from ide.widgets.sidebar import Sidebar
from ide.widgets.status_bar import StatusBar

_WELCOME_HEADER = """\
Welcome to {project} {version}

This release is a GUI foundation, not a complete IDE.

Implemented in Phase 7:
  - main window
  - Activity Bar
  - Sidebar
  - Editor Area with a read-only welcome tab
  - Status Bar

Not implemented yet:
  - code editing, file tree, search, and multiple editor tabs
  - integrated terminal and GUI build execution
  - extension management
  - code signing, provisioning, notarization, App Store validation,
    and device installation

Use the tested CLI for build, inspection, and hash workflows:
  dsap build --analyze
  dsap inspect FILE.ipa
  dsap hash FILE.ipa
"""


class MainWindow(QMainWindow):
    """Top-level GUI window with the Phase 7 layout."""

    def __init__(
        self,
        project_root: Path | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("MainWindow")
        self.setWindowTitle(f"{__project_name__} {__version__}")
        self.resize(1280, 800)
        self.setMinimumSize(900, 600)

        self.project: LoadedProject | None = None
        self.project_error: str | None = None

        self.activity_bar = ActivityBar(self)
        self.sidebar = Sidebar(self)
        self.editor_area = EditorArea(self)
        self.status_bar = StatusBar(self)

        self._build_layout()
        self._build_menus()
        self.setStatusBar(self.status_bar)

        self.activity_bar.activity_changed.connect(self._on_activity_changed)
        self._load_project(project_root)
        self._refresh_welcome()

    def _build_layout(self) -> None:
        central = QWidget(self)
        central.setObjectName("centralWidget")
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, central)
        self.splitter.setObjectName("mainSplitter")
        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.editor_area)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([260, 1000])

        layout.addWidget(self.activity_bar, 0)
        layout.addWidget(self.splitter, 1)
        self.setCentralWidget(central)

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = self.menuBar().addMenu("&View")
        self._toggle_sidebar_action = QAction("Toggle &Sidebar", self)
        self._toggle_sidebar_action.setCheckable(True)
        self._toggle_sidebar_action.setChecked(True)
        self._toggle_sidebar_action.setShortcut(QKeySequence("Ctrl+B"))
        self._toggle_sidebar_action.triggered.connect(self._set_sidebar_visible)
        view_menu.addAction(self._toggle_sidebar_action)

        help_menu = self.menuBar().addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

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
        if self.project_error is not None:
            self.status_bar.set_message("Project configuration error")
        elif self.project is None:
            self.status_bar.set_message("Ready (no project)")
        else:
            self.status_bar.set_message("Ready")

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

    def _set_sidebar_visible(self, visible: bool) -> None:
        self.sidebar.setVisible(visible)
        self._toggle_sidebar_action.setChecked(visible)

    def toggle_sidebar(self) -> None:
        """Toggle sidebar visibility, matching the View menu action."""

        self._set_sidebar_visible(not self.sidebar.isVisible())

    def show_about(self) -> None:
        """Show the About dialog with the tested scope and limitations."""

        QMessageBox.about(self, f"About {__project_name__}", about_text())


__all__ = ["MainWindow"]
