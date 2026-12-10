"""Search page with project-wide literal search and replacement."""

from __future__ import annotations

from pathlib import Path

from dsap.config import LoadedProject
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.search import (
    ReplaceOutcome,
    SearchOptions,
    SearchResults,
    replace_in_files,
    search_project,
)


class SearchPanel(QWidget):
    """Literal project search with a replace-all action."""

    result_activated = Signal(str, int, int)
    files_replaced = Signal(object)
    status_message = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("searchPage")
        self._language = normalise_language(language)
        self._project: LoadedProject | None = None
        self._excluded_paths: tuple[Path, ...] = ()
        self._last_results: SearchResults | None = None
        self._status_key: str | None = None
        self._status_values: dict[str, object] = {}

        self.query_input = QLineEdit(self)
        self.query_input.setObjectName("searchQuery")
        self.replace_input = QLineEdit(self)
        self.replace_input.setObjectName("searchReplace")

        self.case_checkbox = QCheckBox(self)
        self.case_checkbox.setObjectName("searchCaseSensitive")
        self.whole_word_checkbox = QCheckBox(self)
        self.whole_word_checkbox.setObjectName("searchWholeWord")

        self.search_button = QPushButton(self)
        self.search_button.setObjectName("searchButton")
        self.replace_button = QPushButton(self)
        self.replace_button.setObjectName("replaceAllInFilesButton")

        self.status_label = QLabel(self)
        self.status_label.setObjectName("searchStatus")
        self.status_label.setWordWrap(True)

        self.results = QTreeWidget(self)
        self.results.setObjectName("searchResults")
        self.results.setHeaderHidden(True)
        self.results.setColumnCount(1)
        self.results.setIndentation(14)
        self.results.setAnimated(False)
        self.results.setUniformRowHeights(True)
        self.results.itemDoubleClicked.connect(self._on_item_double_clicked)

        query_row = QHBoxLayout()
        query_row.setContentsMargins(0, 0, 0, 0)
        query_row.addWidget(self.query_input, 1)
        query_row.addWidget(self.search_button)

        replace_row = QHBoxLayout()
        replace_row.setContentsMargins(0, 0, 0, 0)
        replace_row.addWidget(self.replace_input, 1)
        replace_row.addWidget(self.replace_button)

        options_row = QHBoxLayout()
        options_row.setContentsMargins(0, 0, 0, 0)
        options_row.addWidget(self.case_checkbox)
        options_row.addWidget(self.whole_word_checkbox)
        options_row.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(8)
        layout.addLayout(query_row)
        layout.addLayout(replace_row)
        layout.addLayout(options_row)
        layout.addWidget(self.status_label)
        layout.addWidget(self.results, 1)

        self.search_button.clicked.connect(self.search)
        self.replace_button.clicked.connect(self.replace_all)
        self.query_input.returnPressed.connect(self.search)
        self.retranslate(self._language)
        self._set_enabled(False)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def status_text(self) -> str:
        return self.status_label.text()

    @property
    def last_results(self) -> SearchResults | None:
        return self._last_results

    def set_project(self, project: LoadedProject | None) -> None:
        self._project = project
        self._last_results = None
        self.results.clear()
        if project is None:
            self._excluded_paths = ()
            self._set_status("search.open_project")
            self._set_enabled(False)
            return

        self._excluded_paths = (
            project.root / project.config.build.output,
            project.root / "build",
        )
        self._set_status("search.enter_query_and_press")
        self._set_enabled(True)

    def retranslate(self, language: str) -> None:
        """Update labels, results, and the latest status for *language*."""

        self._language = normalise_language(language)
        self.query_input.setPlaceholderText(tr(self._language, "search.query_placeholder"))
        self.replace_input.setPlaceholderText(tr(self._language, "search.replace_placeholder"))
        self.case_checkbox.setText(tr(self._language, "search.match_case"))
        self.whole_word_checkbox.setText(tr(self._language, "search.whole_word"))
        self.search_button.setText(tr(self._language, "search.search"))
        self.replace_button.setText(tr(self._language, "search.replace_all"))
        if self._last_results is not None and self._project is not None:
            self._populate(self._last_results)
        if self._status_key is not None:
            self._render_status()
        elif self._project is None:
            self._set_status("search.open_project")
        else:
            self._set_status("search.enter_query_and_press")

    def _set_enabled(self, enabled: bool) -> None:
        for widget in (
            self.query_input,
            self.replace_input,
            self.case_checkbox,
            self.whole_word_checkbox,
            self.search_button,
            self.replace_button,
        ):
            widget.setEnabled(enabled)

    def _options(self) -> SearchOptions:
        return SearchOptions(
            case_sensitive=self.case_checkbox.isChecked(),
            whole_word=self.whole_word_checkbox.isChecked(),
        )

    def search(self) -> SearchResults | None:
        """Run the current query and populate the result tree."""

        query = self.query_input.text()
        if not query:
            self._last_results = None
            self.results.clear()
            self._set_status("search.enter_query")
            return None
        if self._project is None:
            self._set_status("search.open_project")
            return None

        results = search_project(
            self._project.root,
            query,
            options=self._options(),
            excluded_paths=self._excluded_paths,
        )
        self._last_results = results
        self._populate(results)
        if results.match_count == 0:
            self._set_status("search.no_matches")
        elif results.truncated:
            self._set_status(
                "search.truncated",
                count=results.match_count,
                files=results.file_count,
            )
        else:
            self._set_status(
                "search.summary",
                count=results.match_count,
                files=results.file_count,
            )
        return results

    def _populate(self, results: SearchResults) -> None:
        self.results.clear()
        assert self._project is not None
        root = self._project.root
        for file_result in results.files:
            try:
                relative = file_result.path.relative_to(root).as_posix()
            except ValueError:
                relative = str(file_result.path)
            file_item = QTreeWidgetItem([relative])
            file_item.setToolTip(0, str(file_result.path))
            for match in file_result.matches:
                child = QTreeWidgetItem(
                    [
                        tr(
                            self._language,
                            "search.result_location",
                            line=match.line,
                            column=match.column,
                            preview=match.preview,
                        )
                    ]
                )
                child.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    (str(match.path), match.line, match.column),
                )
                child.setToolTip(0, str(match.path))
                file_item.addChild(child)
            self.results.addTopLevelItem(file_item)
            file_item.setExpanded(True)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        del column
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(data, tuple) and len(data) == 3:
            path, line, match_column = data
            self.result_activated.emit(str(path), int(line), int(match_column))

    def confirm_replace(self, query: str) -> bool:
        """Ask before a project-wide replacement.  Tests override this."""

        answer = QMessageBox.question(
            self,
            tr(self._language, "search.confirm_title"),
            tr(self._language, "search.confirm_text", query=query),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def replace_all(self) -> ReplaceOutcome | None:
        """Replace every literal match in project files after confirmation."""

        query = self.query_input.text()
        if not query:
            self._set_status("search.enter_query")
            return None
        if self._project is None:
            self._set_status("search.open_project")
            return None
        if not self.confirm_replace(query):
            return None

        outcome = replace_in_files(
            self._project.root,
            query,
            self.replace_input.text(),
            options=self._options(),
            excluded_paths=self._excluded_paths,
        )
        self.files_replaced.emit(outcome.changed_paths)
        if outcome.errors:
            summary_key = "search.replaced_with_errors"
            summary_values: dict[str, object] = {
                "count": outcome.replacements,
                "files": outcome.files_changed,
                "errors": len(outcome.errors),
            }
        elif outcome.replacements == 0:
            summary_key = "search.no_matches"
            summary_values = {}
        else:
            summary_key = "search.replaced"
            summary_values = {
                "count": outcome.replacements,
                "files": outcome.files_changed,
            }
        self.search()
        self._set_status(summary_key, **summary_values)
        return outcome

    def _set_status(self, key: str, **values: object) -> None:
        self._status_key = key
        self._status_values = values
        self._render_status()

    def _render_status(self) -> None:
        if self._status_key is None:
            return
        text = tr(self._language, self._status_key, **self._status_values)
        self.status_label.setText(text)
        self.status_message.emit(text)


__all__ = ["SearchPanel"]
