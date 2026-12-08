"""Bottom panel with terminal, output, and build-log tabs.

The terminal and Build Log are functional.  The Output tab remains an honest
placeholder: the GUI shows build progress and results, but it does not provide a
separate artifact viewer.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QPlainTextEdit,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ide.widgets.terminal_panel import TerminalPanel

_OUTPUT_PLACEHOLDER = """\
The Output tab does not host a separate artifact viewer in v0.12.

Build progress and results are written to the Build Log tab. Use the integrated
terminal or the CLI for inspection and hashing:
  dsap inspect FILE.ipa
  dsap hash FILE.ipa
"""

_BUILD_LOG_PLACEHOLDER = """\
No build has been run from the GUI.

Use Build > Analyze Project or Build > Build Project, or the buttons in the Build
page. Progress events and results appear here. Code signing is never performed.
"""


class BottomPanel(QWidget):
    """Tabbed bottom panel hosting the integrated terminal."""

    status_message = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        project_root: Path | None = None,
        theme: str = "dark",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("bottomPanel")
        self.setMinimumHeight(120)

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("bottomPanelTabs")
        self.tabs.setDocumentMode(True)

        self.terminal = TerminalPanel(
            self,
            project_root=project_root,
            theme=theme,
        )
        self.terminal.status_message.connect(self.status_message)

        self.output = QPlainTextEdit(self)
        self.output.setObjectName("outputView")
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.output.setPlainText(_OUTPUT_PLACEHOLDER)

        self.build_log = QPlainTextEdit(self)
        self.build_log.setObjectName("buildLogView")
        self.build_log.setReadOnly(True)
        self.build_log.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.build_log.setPlainText(_BUILD_LOG_PLACEHOLDER)

        self.tabs.addTab(self.terminal, "Terminal")
        self.tabs.addTab(self.output, "Output")
        self.tabs.addTab(self.build_log, "Build Log")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.tabs)

    @property
    def theme(self) -> str:
        return self.terminal.theme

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
        self.terminal.set_theme(theme)

    def append_output(self, text: str) -> None:
        """Append text to the read-only Output tab."""

        if not text:
            return
        self.output.moveCursor(QTextCursor.MoveOperation.End)
        self.output.insertPlainText(text)

    def append_build_log(self, text: str) -> None:
        """Append text to the read-only Build Log tab."""

        if not text:
            return
        self.build_log.moveCursor(QTextCursor.MoveOperation.End)
        self.build_log.insertPlainText(text)

    def clear_build_log(self) -> None:
        """Clear the Build Log tab before a new run."""

        self.build_log.clear()

    def close_all(self) -> None:
        """Stop every shell process owned by the panel."""

        self.terminal.close_all()


__all__ = ["BottomPanel"]
