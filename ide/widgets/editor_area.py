"""Editor area foundation with a read-only welcome tab."""

from __future__ import annotations

from PySide6.QtWidgets import QPlainTextEdit, QTabWidget, QWidget


class EditorArea(QTabWidget):
    """Tabbed editor area.

    Phase 7 only provides the tab container and a read-only welcome document.
    File editing, syntax highlighting, line numbers, search/replace, and
    multiple project tabs are later-phase features.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("editorArea")
        self.setDocumentMode(True)
        self.setTabsClosable(False)
        self.setMovable(True)

        self._welcome = QPlainTextEdit(self)
        self._welcome.setObjectName("welcomeEditor")
        self._welcome.setReadOnly(True)
        self._welcome.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.addTab(self._welcome, "Welcome")

    @property
    def welcome_editor(self) -> QPlainTextEdit:
        """Return the welcome document widget."""

        return self._welcome

    def set_welcome_text(self, text: str) -> None:
        """Replace the welcome document text."""

        self._welcome.setPlainText(text)

    def welcome_text(self) -> str:
        """Return the current welcome document text."""

        return self._welcome.toPlainText()


__all__ = ["EditorArea"]
