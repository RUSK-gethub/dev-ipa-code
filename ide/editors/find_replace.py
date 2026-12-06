"""Modeless find/replace dialog for the active editor."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)

from ide.widgets.editor_area import EditorArea


class FindReplaceDialog(QDialog):
    """Find and replace within the active editor tab."""

    def __init__(self, editor_area: EditorArea, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("findReplaceDialog")
        self.setWindowTitle("Find and Replace")
        self.setModal(False)
        self._editor_area = editor_area

        self.find_input = QLineEdit(self)
        self.find_input.setObjectName("findInput")
        self.find_input.setPlaceholderText("Find")
        self.replace_input = QLineEdit(self)
        self.replace_input.setObjectName("replaceInput")
        self.replace_input.setPlaceholderText("Replace with")

        self.case_checkbox = QCheckBox("Match case", self)
        self.case_checkbox.setObjectName("findCaseSensitive")
        self.whole_word_checkbox = QCheckBox("Whole word", self)
        self.whole_word_checkbox.setObjectName("findWholeWord")

        self.status_label = QLabel("", self)
        self.status_label.setObjectName("findStatus")

        find_next = QPushButton("Find Next", self)
        find_next.setObjectName("findNextButton")
        find_previous = QPushButton("Find Previous", self)
        find_previous.setObjectName("findPreviousButton")
        replace = QPushButton("Replace", self)
        replace.setObjectName("replaceButton")
        replace_all = QPushButton("Replace All", self)
        replace_all.setObjectName("replaceAllButton")
        close = QPushButton("Close", self)
        close.setObjectName("closeFindButton")

        layout = QGridLayout(self)
        layout.addWidget(QLabel("Find:", self), 0, 0)
        layout.addWidget(self.find_input, 0, 1, 1, 3)
        layout.addWidget(QLabel("Replace:", self), 1, 0)
        layout.addWidget(self.replace_input, 1, 1, 1, 3)
        layout.addWidget(self.case_checkbox, 2, 1)
        layout.addWidget(self.whole_word_checkbox, 2, 2)
        layout.addWidget(find_next, 3, 1)
        layout.addWidget(find_previous, 3, 2)
        layout.addWidget(replace, 3, 3)
        layout.addWidget(replace_all, 4, 1, 1, 2)
        layout.addWidget(close, 4, 3)
        layout.addWidget(self.status_label, 5, 0, 1, 4)

        find_next.clicked.connect(self.find_next)
        find_previous.clicked.connect(self.find_previous)
        replace.clicked.connect(self.replace_current)
        replace_all.clicked.connect(self.replace_all)
        close.clicked.connect(self.close)
        self.find_input.returnPressed.connect(self.find_next)
        self.replace_input.returnPressed.connect(self.replace_current)

    @property
    def status_text(self) -> str:
        return self.status_label.text()

    def set_replace_mode(self, enabled: bool) -> None:
        """Focus the find or replace field when the dialog is shown."""

        if enabled:
            self.replace_input.setFocus()
            self.replace_input.selectAll()
        else:
            self.find_input.setFocus()
            self.find_input.selectAll()

    def _options(self) -> tuple[bool, bool]:
        return self.case_checkbox.isChecked(), self.whole_word_checkbox.isChecked()

    def _set_status(self, text: str) -> None:
        self.status_label.setText(text)

    def find_next(self) -> bool:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("Open a file first.")
            return False
        term = self.find_input.text()
        case_sensitive, whole_word = self._options()
        found = editor.find_next(
            term,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        self._set_status("" if found else "No matches.")
        return found

    def find_previous(self) -> bool:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("Open a file first.")
            return False
        term = self.find_input.text()
        case_sensitive, whole_word = self._options()
        found = editor.find_previous(
            term,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        self._set_status("" if found else "No matches.")
        return found

    def replace_current(self) -> bool:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("Open a file first.")
            return False
        term = self.find_input.text()
        replacement = self.replace_input.text()
        case_sensitive, whole_word = self._options()
        replaced = editor.replace_current(
            term,
            replacement,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        self._set_status("Replaced." if replaced else "No matches.")
        return replaced

    def replace_all(self) -> int:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("Open a file first.")
            return 0
        term = self.find_input.text()
        replacement = self.replace_input.text()
        case_sensitive, whole_word = self._options()
        count = editor.replace_all(
            term,
            replacement,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        self._set_status(f"Replaced {count} occurrence(s)." if count else "No matches.")
        return count


__all__ = ["FindReplaceDialog"]
