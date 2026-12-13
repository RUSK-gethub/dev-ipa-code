"""Bottom panel with terminal, output, and build-log tabs.

The terminal and Build Log are functional.  The Output tab remains an honest
placeholder: the GUI shows build progress and results, but it does not provide a
separate artifact viewer.
"""

from __future__ import annotations

from pathlib import Path

from dsap import __version__
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QPlainTextEdit,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.icons import themed_icon
from ide.widgets.terminal_panel import TerminalPanel


class BottomPanel(QWidget):
    """Tabbed bottom panel hosting the integrated terminal."""

    status_message = Signal(str)
    hide_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        project_root: Path | None = None,
        theme: str = "dark",
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("bottomPanel")
        self.setMinimumHeight(120)
        self._language = normalise_language(language)
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self._output_shows_placeholder = True
        self._build_log_shows_placeholder = True

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("bottomPanelTabs")
        self.tabs.setDocumentMode(True)
        self.tabs.setIconSize(QSize(14, 14))

        self.close_button = QToolButton(self)
        self.close_button.setObjectName("panelCloseButton")
        self.close_button.setAutoRaise(True)
        self.close_button.setIconSize(QSize(14, 14))
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.clicked.connect(self.hide_requested)
        self.tabs.setCornerWidget(self.close_button, Qt.Corner.TopRightCorner)

        self.terminal = TerminalPanel(
            self,
            project_root=project_root,
            theme=theme,
            language=self._language,
        )
        self.terminal.status_message.connect(self.status_message)

        self.output = QPlainTextEdit(self)
        self.output.setObjectName("outputView")
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        self.build_log = QPlainTextEdit(self)
        self.build_log.setObjectName("buildLogView")
        self.build_log.setReadOnly(True)
        self.build_log.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        self.tabs.addTab(self.terminal, "")
        self.tabs.addTab(self.output, "")
        self.tabs.addTab(self.build_log, "")
        self._update_tab_icons()
        self._update_close_button()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.tabs)

        self.retranslate(self._language)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def theme(self) -> str:
        return self._theme

    def retranslate(self, language: str) -> None:
        """Update tab labels, placeholders, and terminal text."""

        self._language = normalise_language(language)
        self.tabs.setTabText(0, tr(self._language, "bottom_panel.terminal_tab"))
        self.tabs.setTabText(1, tr(self._language, "bottom_panel.output_tab"))
        self.tabs.setTabText(2, tr(self._language, "bottom_panel.build_log_tab"))
        self._update_close_button()
        self.terminal.retranslate(self._language)
        if self._output_shows_placeholder:
            self.output.setPlainText(
                tr(
                    self._language,
                    "bottom_panel.output_placeholder",
                    version=__version__,
                )
            )
        if self._build_log_shows_placeholder:
            self.build_log.setPlainText(
                tr(
                    self._language,
                    "bottom_panel.build_log_placeholder",
                )
            )

    def show_terminal(self) -> None:
        """Select the Terminal tab and create a shell when none is open."""

        self.tabs.setCurrentWidget(self.terminal)
        self.terminal.ensure_terminal()

    def show_build_log(self) -> None:
        """Select the Build Log tab."""

        self.tabs.setCurrentWidget(self.build_log)

    def set_project_root(self, project_root: Path | None) -> None:
        self.terminal.set_project_root(project_root)

    def set_theme(self, theme: str) -> None:
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self.terminal.set_theme(self._theme)
        self._update_tab_icons()
        self._update_close_button()

    def _update_tab_icons(self) -> None:
        self.tabs.setTabIcon(
            0,
            themed_icon("toolbar-terminal", self._theme, size=14),
        )
        self.tabs.setTabIcon(
            1,
            themed_icon("output", self._theme, size=14),
        )
        self.tabs.setTabIcon(
            2,
            themed_icon("activity-build", self._theme, size=14),
        )

    def _update_close_button(self) -> None:
        self.close_button.setIcon(themed_icon("close", self._theme, size=14))
        self.close_button.setToolTip(tr(self._language, "bottom_panel.hide"))

    def append_output(self, text: str) -> None:
        """Append text to the read-only Output tab."""

        if not text:
            return
        if self._output_shows_placeholder:
            self.output.clear()
            self._output_shows_placeholder = False
        self.output.moveCursor(QTextCursor.MoveOperation.End)
        self.output.insertPlainText(text)

    def append_build_log(self, text: str) -> None:
        """Append text to the read-only Build Log tab."""

        if not text:
            return
        if self._build_log_shows_placeholder:
            self.build_log.clear()
            self._build_log_shows_placeholder = False
        self.build_log.moveCursor(QTextCursor.MoveOperation.End)
        self.build_log.insertPlainText(text)

    def clear_build_log(self) -> None:
        """Clear the Build Log tab before a new run."""

        self.build_log.clear()
        self._build_log_shows_placeholder = False

    def close_all(self) -> None:
        """Stop every shell process owned by the panel."""

        self.terminal.close_all()


__all__ = ["BottomPanel"]
