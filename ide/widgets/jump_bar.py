"""Xcode-style jump bar showing the project and the active file."""

from __future__ import annotations

from pathlib import Path

from dsap.config import LoadedProject
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QToolButton,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.icons import file_icon, folder_icon, themed_icon


class JumpBar(QWidget):
    """Compact breadcrumb control used at the centre of the main toolbar.

    The project segment returns to the Explorer and the file segment opens a
    menu of currently open editor tabs.
    """

    project_activated = Signal()
    file_selected = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
        theme: str = "dark",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("jumpBar")
        self.setMinimumWidth(260)
        self.setMaximumWidth(560)
        self.setMinimumHeight(26)
        self.setMaximumHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._language = normalise_language(language)
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self._project: LoadedProject | None = None
        self._project_error: str | None = None
        self._file_path: Path | None = None
        self._file_modified = False
        self._open_paths: tuple[Path, ...] = ()

        self.project_button = QToolButton(self)
        self.project_button.setObjectName("jumpBarProject")
        self.project_button.setAutoRaise(True)
        self.project_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.project_button.setIconSize(QSize(14, 14))
        self.project_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.project_button.clicked.connect(lambda: self.project_activated.emit())

        self._first_separator = QLabel("\u203a", self)
        self._first_separator.setObjectName("jumpBarSeparator")

        self.path_label = QLabel("", self)
        self.path_label.setObjectName("jumpBarMuted")
        self.path_label.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Preferred,
        )
        self.path_label.setMaximumWidth(220)

        self._second_separator = QLabel("\u203a", self)
        self._second_separator.setObjectName("jumpBarSeparator")

        self.file_button = QToolButton(self)
        self.file_button.setObjectName("jumpBarFile")
        self.file_button.setAutoRaise(True)
        self.file_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.file_button.setIconSize(QSize(14, 14))
        self.file_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.file_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._file_menu = QMenu(self.file_button)
        self._file_menu.triggered.connect(self._on_file_action)
        self.file_button.setMenu(self._file_menu)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(7, 2, 7, 2)
        layout.setSpacing(2)
        layout.addWidget(self.project_button)
        layout.addWidget(self._first_separator)
        layout.addWidget(self.path_label)
        layout.addWidget(self._second_separator)
        layout.addWidget(self.file_button)

        self.set_project(None, None)
        self.retranslate(self._language)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def theme(self) -> str:
        """Return the current presentation theme name."""

        return self._theme

    @property
    def project_text(self) -> str:
        """Return the project segment text."""

        return self.project_button.text()

    @property
    def path_text(self) -> str:
        """Return the relative directory segment text."""

        return self.path_label.text()

    @property
    def file_text(self) -> str:
        """Return the file segment text."""

        return self.file_button.text()

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the project segment."""

        self._project = project
        self._project_error = error
        if project is not None:
            self.project_button.setText(project.config.project.name)
            self.project_button.setToolTip(str(project.root))
            self.project_button.setEnabled(True)
        elif error is not None:
            self.project_button.setText(tr(self._language, "jump_bar.invalid_project"))
            self.project_button.setToolTip(error)
            self.project_button.setEnabled(False)
        else:
            self.project_button.setText(tr(self._language, "jump_bar.no_project"))
            self.project_button.setToolTip(tr(self._language, "jump_bar.no_project_tooltip"))
            self.project_button.setEnabled(False)
        self.project_button.setIcon(folder_icon(theme=self._theme, size=14))
        self._refresh_file_segment()

    def set_file(
        self,
        path: Path | None,
        *,
        modified: bool = False,
    ) -> None:
        """Update the file segment and its relative directory."""

        self._file_path = path
        self._file_modified = modified
        self._refresh_file_segment()

    def set_open_files(self, paths: tuple[Path, ...]) -> None:
        """Replace the menu of open editor tabs."""

        self._open_paths = tuple(paths)
        self._rebuild_file_menu()

    def set_theme(self, theme: str) -> None:
        """Re-tint the jump bar icons for *theme*."""

        self._theme = theme if theme in {"dark", "light"} else "dark"
        self.project_button.setIcon(folder_icon(theme=self._theme, size=14))
        self._refresh_file_segment()
        self._rebuild_file_menu()

    def retranslate(self, language: str) -> None:
        """Update the empty-state text for *language*."""

        self._language = normalise_language(language)
        if self._project is None:
            self.project_button.setText(
                tr(
                    self._language,
                    "jump_bar.invalid_project"
                    if self._project_error is not None
                    else "jump_bar.no_project",
                )
            )
        if self._project is not None:
            tooltip = str(self._project.root)
        elif self._project_error is not None:
            tooltip = self._project_error
        else:
            tooltip = tr(self._language, "jump_bar.no_project_tooltip")
        self.project_button.setToolTip(tooltip)
        self._refresh_file_segment()
        self._rebuild_file_menu()

    def _refresh_file_segment(self) -> None:
        path = self._file_path
        if path is None:
            self.path_label.setText("")
            self.path_label.hide()
            self._first_separator.hide()
            self._second_separator.hide()
            self.file_button.setText(tr(self._language, "jump_bar.no_file"))
            self.file_button.setIcon(themed_icon("file-generic", self._theme, size=14))
            self.file_button.setToolTip(tr(self._language, "jump_bar.no_file_tooltip"))
            self.file_button.setEnabled(False)
            return

        project_root = self._project.root if self._project is not None else None
        directory = ""
        if project_root is not None:
            try:
                relative = path.relative_to(project_root)
            except ValueError:
                relative = Path(path.name)
            directory = "" if relative.parent == Path(".") else relative.parent.as_posix()
        else:
            directory = path.parent.as_posix()

        self.path_label.setText(directory)
        self.path_label.setToolTip(directory)
        self.path_label.setVisible(bool(directory))
        self._first_separator.setVisible(bool(directory))
        self._second_separator.setVisible(True)
        suffix = " *" if self._file_modified else ""
        self.file_button.setText(path.name + suffix)
        self.file_button.setToolTip(str(path))
        self.file_button.setIcon(file_icon(path, theme=self._theme, size=14))
        self.file_button.setEnabled(True)

    def _rebuild_file_menu(self) -> None:
        self._file_menu.clear()
        if not self._open_paths:
            empty = self._file_menu.addAction(tr(self._language, "jump_bar.no_open_files"))
            empty.setEnabled(False)
            return
        for path in self._open_paths:
            action = self._file_menu.addAction(
                file_icon(path, theme=self._theme, size=14),
                path.name,
            )
            action.setData(str(path))
            action.setToolTip(str(path))

    def _on_file_action(self, action: QAction) -> None:
        data = action.data()
        if isinstance(data, str) and data:
            self.file_selected.emit(data)


__all__ = ["JumpBar"]
