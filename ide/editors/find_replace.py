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

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.widgets.editor_area import EditorArea


class FindReplaceDialog(QDialog):
    """Find and replace within the active editor tab."""

    def __init__(
        self,
        editor_area: EditorArea,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("findReplaceDialog")
        self.setModal(False)
        self._editor_area = editor_area
        self._language = normalise_language(language)
        self._status_key: str | None = None
        self._status_values: dict[str, object] = {}

        self.find_input = QLineEdit(self)
        self.find_input.setObjectName("findInput")
        self.replace_input = QLineEdit(self)
        self.replace_input.setObjectName("replaceInput")

        self.case_checkbox = QCheckBox(self)
        self.case_checkbox.setObjectName("findCaseSensitive")
        self.whole_word_checkbox = QCheckBox(self)
        self.whole_word_checkbox.setObjectName("findWholeWord")

        self.status_label = QLabel("", self)
        self.status_label.setObjectName("findStatus")

        self.find_label = QLabel(self)
        self.replace_label = QLabel(self)
        self.find_next_button = QPushButton(self)
        self.find_next_button.setObjectName("findNextButton")
        self.find_previous_button = QPushButton(self)
        self.find_previous_button.setObjectName("findPreviousButton")
        self.replace_button = QPushButton(self)
        self.replace_button.setObjectName("replaceButton")
        self.replace_all_button = QPushButton(self)
        self.replace_all_button.setObjectName("replaceAllButton")
        self.close_button = QPushButton(self)
        self.close_button.setObjectName("closeFindButton")

        layout = QGridLayout(self)
        layout.addWidget(self.find_label, 0, 0)
        layout.addWidget(self.find_input, 0, 1, 1, 3)
        layout.addWidget(self.replace_label, 1, 0)
        layout.addWidget(self.replace_input, 1, 1, 1, 3)
        layout.addWidget(self.case_checkbox, 2, 1)
        layout.addWidget(self.whole_word_checkbox, 2, 2)
        layout.addWidget(self.find_next_button, 3, 1)
        layout.addWidget(self.find_previous_button, 3, 2)
        layout.addWidget(self.replace_button, 3, 3)
        layout.addWidget(self.replace_all_button, 4, 1, 1, 2)
        layout.addWidget(self.close_button, 4, 3)
        layout.addWidget(self.status_label, 5, 0, 1, 4)

        self.find_next_button.clicked.connect(self.find_next)
        self.find_previous_button.clicked.connect(self.find_previous)
        self.replace_button.clicked.connect(self.replace_current)
        self.replace_all_button.clicked.connect(self.replace_all)
        self.close_button.clicked.connect(self.close)
        self.find_input.returnPressed.connect(self.find_next)
        self.replace_input.returnPressed.connect(self.replace_current)

        self.retranslate(self._language)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def status_text(self) -> str:
        return self.status_label.text()

    def retranslate(self, language: str) -> None:
        """Update all application-owned text for *language*."""

        self._language = normalise_language(language)
        self.setWindowTitle(tr(self._language, "find.title"))
        self.find_input.setPlaceholderText(tr(self._language, "find.find_placeholder"))
        self.replace_input.setPlaceholderText(tr(self._language, "find.replace_placeholder"))
        self.find_label.setText(tr(self._language, "find.find_label"))
        self.replace_label.setText(tr(self._language, "find.replace_label"))
        self.case_checkbox.setText(tr(self._language, "find.match_case"))
        self.whole_word_checkbox.setText(tr(self._language, "find.whole_word"))
        self.find_next_button.setText(tr(self._language, "find.find_next"))
        self.find_previous_button.setText(tr(self._language, "find.find_previous"))
        self.replace_button.setText(tr(self._language, "find.replace"))
        self.replace_all_button.setText(tr(self._language, "find.replace_all"))
        self.close_button.setText(tr(self._language, "find.close"))
        self._render_status()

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

    def _set_status(self, key: str, **values: object) -> None:
        self._status_key = key
        self._status_values = values
        self._render_status()

    def _render_status(self) -> None:
        if self._status_key is None:
            self.status_label.clear()
            return
        self.status_label.setText(tr(self._language, self._status_key, **self._status_values))

    def find_next(self) -> bool:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("find.open_file")
            return False
        term = self.find_input.text()
        case_sensitive, whole_word = self._options()
        found = editor.find_next(
            term,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        self._set_status("find.no_matches" if not found else "")
        return found

    def find_previous(self) -> bool:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("find.open_file")
            return False
        term = self.find_input.text()
        case_sensitive, whole_word = self._options()
        found = editor.find_previous(
            term,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        self._set_status("find.no_matches" if not found else "")
        return found

    def replace_current(self) -> bool:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("find.open_file")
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
        self._set_status("find.replaced" if replaced else "find.no_matches")
        return replaced

    def replace_all(self) -> int:
        editor = self._editor_area.current_editor()
        if editor is None:
            self._set_status("find.open_file")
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
        if count:
            self._set_status("find.replaced_count", count=count)
        else:
            self._set_status("find.no_matches")
        return count


__all__ = ["FindReplaceDialog"]
