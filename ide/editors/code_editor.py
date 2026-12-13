"""Plain-text code editor with line numbers, completion, and find/replace."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRect, QSize, QStringListModel, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QPainter,
    QPaintEvent,
    QResizeEvent,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtWidgets import QCompleter, QPlainTextEdit, QTextEdit, QWidget

from ide.editors.completion import current_word_prefix, words_for
from ide.editors.syntax import SyntaxHighlighter
from ide.files import EditableFile, write_editable_text
from ide.languages import language_for_path

_INDENT = " " * 4

_EDITOR_COLOURS: dict[str, dict[str, str]] = {
    "dark": {
        "gutter_background": "#252526",
        "gutter_foreground": "#858585",
        "current_line": "#2a2d2e",
    },
    "light": {
        "gutter_background": "#f3f3f3",
        "gutter_foreground": "#6e7781",
        "current_line": "#f0f0f0",
    },
}


class LineNumberArea(QWidget):
    """Gutter painted by :class:`CodeEditor`."""

    def __init__(self, editor: CodeEditor) -> None:
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt API name
        return QSize(self._editor.line_number_area_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt API name
        self._editor.paint_line_number_area(event)


class CodeEditor(QPlainTextEdit):
    """Editor widget for one UTF-8 text file."""

    cursor_position_changed = Signal(int, int)
    modified_state_changed = Signal(bool)

    def __init__(
        self,
        editable: EditableFile,
        parent: QWidget | None = None,
        *,
        theme: str = "dark",
    ) -> None:
        super().__init__(parent)
        self.path: Path = editable.path
        self.has_bom = editable.has_bom
        self.newline = editable.newline
        self.language = language_for_path(editable.path)
        self._theme = theme if theme in _EDITOR_COLOURS else "dark"

        self.setObjectName("codeEditor")
        self.setPlainText(editable.text)
        self.document().setModified(False)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabChangesFocus(False)

        font = QFont("Consolas")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        font.setPointSize(11)
        self.setFont(font)
        metrics = QFontMetricsF(font)
        self.setTabStopDistance(metrics.horizontalAdvance(" ") * 4)

        self._line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._update_cursor_position)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self.document().modificationChanged.connect(self._on_modification_changed)

        self._highlighter = SyntaxHighlighter(
            self.document(),
            self.language,
            theme=self._theme,
        )
        self._completion_model = QStringListModel(self)
        self._completer = QCompleter(self._completion_model, self)
        self._completer.setWidget(self)
        self._completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.activated.connect(self._insert_completion)

        self._update_line_number_area_width()
        self._highlight_current_line()
        self._update_cursor_position()

    # -- geometry ---------------------------------------------------------

    def line_number_area_width(self) -> int:
        """Return the gutter width for the current block count."""

        digits = max(2, len(str(max(1, self.blockCount()))))
        return 8 + int(self.fontMetrics().horizontalAdvance("9") * digits)

    def _update_line_number_area_width(self) -> None:
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_line_number_area(self, rect: QRect, dy: int) -> None:
        if dy:
            self._line_number_area.scroll(0, dy)
        else:
            self._line_number_area.update(
                0,
                rect.y(),
                self._line_number_area.width(),
                rect.height(),
            )
        if rect.contains(self.viewport().rect()):
            self._update_line_number_area_width()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt API name
        super().resizeEvent(event)
        contents = self.contentsRect()
        self._line_number_area.setGeometry(
            QRect(
                contents.left(),
                contents.top(),
                self.line_number_area_width(),
                contents.height(),
            )
        )

    def paint_line_number_area(self, event: QPaintEvent) -> None:
        colours = _EDITOR_COLOURS[self._theme]
        painter = QPainter(self._line_number_area)
        painter.fillRect(event.rect(), QColor(colours["gutter_background"]))
        painter.setPen(QColor(colours["gutter_foreground"]))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.drawText(
                    0,
                    top,
                    self._line_number_area.width() - 4,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    number,
                )
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1

        painter.end()

    # -- state ------------------------------------------------------------

    @property
    def is_modified(self) -> bool:
        return self.document().isModified()

    @property
    def line_count(self) -> int:
        """Return the number of text lines, ignoring a trailing final newline."""

        count = self.blockCount()
        if count > 1 and self.document().lastBlock().length() == 1:
            count -= 1
        return count

    @property
    def theme(self) -> str:
        return self._theme

    def set_theme(self, theme: str) -> None:
        """Switch the editor gutter and syntax colours."""

        selected = theme if theme in _EDITOR_COLOURS else "dark"
        if selected == self._theme:
            return
        self._theme = selected
        self._highlighter.set_theme(selected)
        self._line_number_area.update()
        self._highlight_current_line()

    def _on_modification_changed(self, modified: bool) -> None:
        self.modified_state_changed.emit(modified)

    def _update_cursor_position(self) -> None:
        cursor = self.textCursor()
        self.cursor_position_changed.emit(
            cursor.blockNumber() + 1,
            cursor.columnNumber() + 1,
        )

    def _highlight_current_line(self) -> None:
        selections: list[QTextEdit.ExtraSelection] = []
        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(QColor(_EDITOR_COLOURS[self._theme]["current_line"]))
            selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            selections.append(selection)
        self.setExtraSelections(selections)

    # -- navigation and editing ------------------------------------------

    def goto_line(self, line: int, column: int = 1) -> bool:
        """Move the cursor to a one-based *line* and *column*."""

        block = self.document().findBlockByNumber(max(0, line - 1))
        if not block.isValid():
            return False
        cursor = QTextCursor(block)
        cursor.movePosition(
            QTextCursor.MoveOperation.Right,
            QTextCursor.MoveMode.MoveAnchor,
            max(0, column - 1),
        )
        self.setTextCursor(cursor)
        self.centerCursor()
        self.setFocus()
        return True

    def _indent_selection(self) -> None:
        cursor = self.textCursor()
        if not cursor.hasSelection():
            cursor.insertText(_INDENT)
            return

        start_block = self.document().findBlock(cursor.selectionStart())
        end_block = self.document().findBlock(cursor.selectionEnd())
        if cursor.selectionEnd() == end_block.position() and end_block != start_block:
            end_block = end_block.previous()

        edit = QTextCursor(start_block)
        edit.beginEditBlock()
        block = start_block
        while True:
            block_cursor = QTextCursor(block)
            block_cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            block_cursor.insertText(_INDENT)
            if block == end_block:
                break
            block = block.next()
        edit.endEditBlock()

    def _unindent_selection(self) -> None:
        cursor = self.textCursor()
        start_block = self.document().findBlock(cursor.selectionStart())
        end_block = self.document().findBlock(cursor.selectionEnd())
        if cursor.selectionEnd() == end_block.position() and end_block != start_block:
            end_block = end_block.previous()

        edit = QTextCursor(start_block)
        edit.beginEditBlock()
        block = start_block
        while True:
            text = block.text()
            remove = 0
            for character in text[:4]:
                if character == " ":
                    remove += 1
                elif character == "\t":
                    remove = 1
                    break
                else:
                    break
            if remove:
                block_cursor = QTextCursor(block)
                block_cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                block_cursor.movePosition(
                    QTextCursor.MoveOperation.Right,
                    QTextCursor.MoveMode.KeepAnchor,
                    remove,
                )
                block_cursor.removeSelectedText()
            if block == end_block:
                break
            block = block.next()
        edit.endEditBlock()

    def _insert_newline_with_indent(self, event: QKeyEvent) -> None:
        cursor = self.textCursor()
        if cursor.hasSelection():
            super().keyPressEvent(event)
            return
        block_text = cursor.block().text()
        indent = block_text[: len(block_text) - len(block_text.lstrip(" \t"))]
        super().keyPressEvent(event)
        if indent:
            self.textCursor().insertText(indent)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt API name
        if (
            event.key() == Qt.Key.Key_Space
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.complete()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Tab and not (
            event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self._indent_selection()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Backtab:
            self._unindent_selection()
            event.accept()
            return
        if event.key() in {Qt.Key.Key_Return, Qt.Key.Key_Enter} and not event.modifiers():
            self._insert_newline_with_indent(event)
            event.accept()
            return
        super().keyPressEvent(event)

    # -- completion -------------------------------------------------------

    @property
    def completion_words(self) -> list[str]:
        return words_for(self.toPlainText(), self.language)

    def refresh_completer(self, prefix: str = "") -> None:
        self._completion_model.setStringList(self.completion_words)
        self._completer.setCompletionPrefix(prefix)

    def complete(self) -> None:
        """Open the word-completion popup for the current prefix."""

        cursor = self.textCursor()
        prefix = current_word_prefix(self.toPlainText(), cursor.position())
        self.refresh_completer(prefix)
        if self._completer.completionCount() == 0:
            return
        rect = self.cursorRect()
        popup = self._completer.popup()
        if popup is not None:
            popup.setCurrentIndex(self._completer.completionModel().index(0, 0))
            rect.setWidth(
                popup.sizeHintForColumn(0) + popup.verticalScrollBar().sizeHint().width() + 8
            )
        self._completer.complete(rect)

    def _insert_completion(self, completion: str) -> None:
        cursor = self.textCursor()
        prefix = current_word_prefix(self.toPlainText(), cursor.position())
        cursor.movePosition(
            QTextCursor.MoveOperation.Left,
            QTextCursor.MoveMode.KeepAnchor,
            len(prefix),
        )
        cursor.insertText(completion)
        self.setTextCursor(cursor)

    # -- find and replace -------------------------------------------------

    @staticmethod
    def _find_flags(
        *,
        case_sensitive: bool,
        whole_word: bool,
        backwards: bool = False,
    ) -> QTextDocument.FindFlag:
        flags = QTextDocument.FindFlag(0)
        if case_sensitive:
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        if whole_word:
            flags |= QTextDocument.FindFlag.FindWholeWords
        if backwards:
            flags |= QTextDocument.FindFlag.FindBackward
        return flags

    def find_next(
        self,
        term: str,
        *,
        case_sensitive: bool = False,
        whole_word: bool = False,
    ) -> bool:
        """Select the next match, wrapping to the start of the document."""

        if not term:
            return False
        flags = self._find_flags(
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        cursor = self.textCursor()
        if cursor.hasSelection():
            cursor.setPosition(cursor.selectionEnd())
        found = self.document().find(term, cursor, flags)
        if found.isNull():
            start = QTextCursor(self.document())
            start.movePosition(QTextCursor.MoveOperation.Start)
            found = self.document().find(term, start, flags)
        if found.isNull():
            return False
        self.setTextCursor(found)
        return True

    def find_previous(
        self,
        term: str,
        *,
        case_sensitive: bool = False,
        whole_word: bool = False,
    ) -> bool:
        """Select the previous match, wrapping to the end of the document."""

        if not term:
            return False
        flags = self._find_flags(
            case_sensitive=case_sensitive,
            whole_word=whole_word,
            backwards=True,
        )
        cursor = self.textCursor()
        if cursor.hasSelection():
            cursor.setPosition(cursor.selectionStart())
        found = self.document().find(term, cursor, flags)
        if found.isNull():
            end = QTextCursor(self.document())
            end.movePosition(QTextCursor.MoveOperation.End)
            found = self.document().find(term, end, flags)
        if found.isNull():
            return False
        self.setTextCursor(found)
        return True

    def replace_current(
        self,
        term: str,
        replacement: str,
        *,
        case_sensitive: bool = False,
        whole_word: bool = False,
    ) -> bool:
        """Replace the current selection if it matches, otherwise find and replace."""

        if not term:
            return False
        cursor = self.textCursor()
        if cursor.hasSelection() and self._selection_matches(
            cursor,
            term,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        ):
            cursor.insertText(replacement)
            self.setTextCursor(cursor)
            return True
        if not self.find_next(
            term,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        ):
            return False
        cursor = self.textCursor()
        cursor.insertText(replacement)
        self.setTextCursor(cursor)
        return True

    def _selection_matches(
        self,
        cursor: QTextCursor,
        term: str,
        *,
        case_sensitive: bool,
        whole_word: bool,
    ) -> bool:
        selected = cursor.selectedText()
        matches = selected == term if case_sensitive else selected.casefold() == term.casefold()
        if not matches:
            return False
        if not whole_word:
            return True

        text = self.toPlainText()
        start = cursor.selectionStart()
        end = cursor.selectionEnd()
        before = text[start - 1] if start > 0 else ""
        after = text[end] if end < len(text) else ""
        return not (before.isalnum() or before == "_") and not (after.isalnum() or after == "_")

    def replace_all(
        self,
        term: str,
        replacement: str,
        *,
        case_sensitive: bool = False,
        whole_word: bool = False,
    ) -> int:
        """Replace every match in the document and return the count."""

        if not term:
            return 0
        flags = self._find_flags(
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )
        original = self.textCursor()
        cursor = QTextCursor(self.document())
        count = 0
        cursor.beginEditBlock()
        while True:
            found = self.document().find(term, cursor, flags)
            if found.isNull():
                break
            found.insertText(replacement)
            cursor = found
            count += 1
        cursor.endEditBlock()
        self.setTextCursor(original)
        return count

    # -- persistence ------------------------------------------------------

    def save(self) -> None:
        """Write the document back to its path, preserving BOM and newlines."""

        write_editable_text(
            self.path,
            self.toPlainText(),
            has_bom=self.has_bom,
            newline=self.newline,
        )
        self.document().setModified(False)


__all__ = ["CodeEditor", "LineNumberArea"]
