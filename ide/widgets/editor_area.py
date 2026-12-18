"""Multi-tab editor area for the Phase 8 IDE features."""

from __future__ import annotations

from collections.abc import Iterable
from functools import partial
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QMessageBox,
    QPlainTextEdit,
    QTabBar,
    QTabWidget,
    QToolButton,
    QWidget,
)

from ide.editors.code_editor import CodeEditor
from ide.files import FileAccessError, read_editable_file
from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.icons import app_icon, file_icon, themed_icon


class EditorArea(QTabWidget):
    """Tabbed editor with a read-only welcome tab and one tab per open file."""

    file_opened = Signal(str)
    file_saved = Signal(str)
    dirty_changed = Signal(bool)
    current_file_changed = Signal(str)
    cursor_position_changed = Signal(int, int)
    line_count_changed = Signal(int)
    save_error = Signal(str, str)
    reload_conflict = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        theme: str = "dark",
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("editorArea")
        self.setDocumentMode(True)
        self.setMovable(True)
        self.setTabsClosable(False)
        self.setIconSize(QSize(15, 15))
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.tabBar().setExpanding(False)

        self._theme = theme
        self._language = normalise_language(language)
        self._editors: dict[Path, CodeEditor] = {}
        self._welcome = QPlainTextEdit(self)
        self._welcome.setObjectName("welcomeEditor")
        self._welcome.setReadOnly(True)
        self._welcome.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._welcome_visible = False
        self._show_welcome()

        self.tabCloseRequested.connect(self.close_tab)
        self.currentChanged.connect(self._on_current_changed)

    # -- welcome ----------------------------------------------------------

    def _show_welcome(self) -> None:
        if self._welcome_visible:
            return
        self.insertTab(
            0,
            self._welcome,
            app_icon(),
            tr(self._language, "editor.welcome_tab"),
        )
        self.setTabsClosable(False)
        self._welcome_visible = True
        self.setCurrentWidget(self._welcome)

    @property
    def welcome_editor(self) -> QPlainTextEdit:
        return self._welcome

    def set_welcome_text(self, text: str) -> None:
        self._welcome.setPlainText(text)

    def welcome_text(self) -> str:
        return self._welcome.toPlainText()

    def retranslate(self, language: str) -> None:
        """Update the welcome tab title for *language*."""

        self._language = normalise_language(language)
        if self._welcome_visible:
            index = self.indexOf(self._welcome)
            if index >= 0:
                self.setTabText(
                    index,
                    tr(self._language, "editor.welcome_tab"),
                )
        self._refresh_close_buttons()

    # -- open and save ----------------------------------------------------

    def open_file(self, path: Path) -> CodeEditor:
        """Open *path* in a tab, reusing an existing tab when possible."""

        resolved = path.resolve()
        existing = self._editors.get(resolved)
        if existing is not None:
            self.setCurrentWidget(existing)
            return existing

        editable = read_editable_file(resolved)
        editor = CodeEditor(editable, self, theme=self._theme)
        self._editors[resolved] = editor
        editor.modified_state_changed.connect(partial(self._on_editor_modified, editor))
        editor.cursor_position_changed.connect(self._on_editor_cursor_moved)
        editor.blockCountChanged.connect(partial(self._on_editor_block_count_changed, editor))

        if self._welcome_visible:
            welcome_index = self.indexOf(self._welcome)
            if welcome_index >= 0:
                self.removeTab(welcome_index)
            self._welcome_visible = False
        self.setTabsClosable(True)

        index = self.addTab(editor, resolved.name)
        self.setTabIcon(index, file_icon(resolved, theme=self._theme))
        self.setTabToolTip(index, str(resolved))
        self._install_close_button(index, editor)
        self.setCurrentWidget(editor)
        self.file_opened.emit(str(resolved))
        self._update_dirty_state()
        self._on_current_changed(self.currentIndex())
        return editor

    def editor_for_path(self, path: Path) -> CodeEditor | None:
        try:
            return self._editors.get(path.resolve())
        except OSError:
            return self._editors.get(path)

    def current_editor(self) -> CodeEditor | None:
        widget = self.currentWidget()
        return widget if isinstance(widget, CodeEditor) else None

    def set_theme(self, theme: str) -> None:
        """Apply *theme* to every open editor and its tab icon."""

        self._theme = theme if theme in {"dark", "light"} else "dark"
        for editor in self._editors.values():
            editor.set_theme(self._theme)
            self._refresh_tab_icon(editor)
        welcome_index = self.indexOf(self._welcome)
        if welcome_index >= 0:
            self.setTabIcon(welcome_index, app_icon())
        self._refresh_close_buttons()

    def _refresh_close_buttons(self) -> None:
        for index in range(self.count()):
            button = self.tabBar().tabButton(
                index,
                QTabBar.ButtonPosition.RightSide,
            )
            if not isinstance(button, QToolButton):
                continue
            if button.objectName() != "editorTabCloseButton":
                continue
            button.setIcon(themed_icon("close", self._theme, size=10, role="muted"))
            button.setToolTip(tr(self._language, "editor.close_tab_tooltip"))
            button.setAccessibleName(tr(self._language, "editor.close_tab_tooltip"))

    def _install_close_button(self, index: int, editor: CodeEditor) -> None:
        button = QToolButton(self.tabBar())
        button.setObjectName("editorTabCloseButton")
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        button.setIconSize(QSize(10, 10))
        button.setFixedSize(16, 16)
        button.setIcon(themed_icon("close", self._theme, size=10, role="muted"))
        button.setToolTip(tr(self._language, "editor.close_tab_tooltip"))
        button.setAccessibleName(tr(self._language, "editor.close_tab_tooltip"))
        button.clicked.connect(partial(self._close_editor_tab, editor))
        self.tabBar().setTabButton(index, QTabBar.ButtonPosition.RightSide, button)

    def _close_editor_tab(self, editor: CodeEditor) -> None:
        index = self.indexOf(editor)
        if index >= 0:
            self.close_tab(index)

    def _refresh_tab_icon(self, editor: CodeEditor) -> None:
        index = self.indexOf(editor)
        if index >= 0:
            self.setTabIcon(index, file_icon(editor.path, theme=self._theme))

    def open_paths(self) -> tuple[Path, ...]:
        return tuple(self._editors)

    def has_unsaved_changes(self) -> bool:
        return any(editor.is_modified for editor in self._editors.values())

    def save_current(self) -> bool:
        editor = self.current_editor()
        if editor is None:
            return False
        return self._save_editor(editor)

    def save_path(self, path: Path) -> bool:
        """Save one open editor by path."""

        editor = self.editor_for_path(path)
        if editor is None:
            return False
        return self._save_editor(editor)

    def save_all(self) -> tuple[Path, ...]:
        saved: list[Path] = []
        for editor in tuple(self._editors.values()):
            if not editor.is_modified:
                continue
            if self._save_editor(editor):
                saved.append(editor.path)
        return tuple(saved)

    def _save_editor(self, editor: CodeEditor) -> bool:
        try:
            editor.save()
        except FileAccessError as exc:
            detail = exc.message
            if exc.hint:
                detail = f"{detail}\n\n{exc.hint}"
            self.save_error.emit(str(editor.path), detail)
            return False
        self._update_tab_text(editor)
        self.file_saved.emit(str(editor.path))
        self._update_dirty_state()
        return True

    # -- close and reload -------------------------------------------------

    def close_tab(self, index: int, *, prompt: bool = True) -> bool:
        """Close the tab at *index*, optionally asking about unsaved changes."""

        widget = self.widget(index)
        if not isinstance(widget, CodeEditor):
            self.removeTab(index)
            self._maybe_restore_welcome()
            return True

        if prompt and widget.is_modified:
            answer = QMessageBox.question(
                self,
                tr(self._language, "dialog.unsaved_changes.title"),
                tr(
                    self._language,
                    "dialog.unsaved_changes.text",
                    name=widget.path.name,
                ),
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return False
            if answer == QMessageBox.StandardButton.Save and not self._save_editor(widget):
                return False

        self._editors.pop(widget.path, None)
        self.removeTab(index)
        widget.deleteLater()
        self._maybe_restore_welcome()
        self._update_dirty_state()
        self._on_current_changed(self.currentIndex())
        return True

    def close_all(self, *, prompt: bool = True) -> bool:
        """Close every file tab.  The welcome tab is restored afterwards."""

        for index in range(self.count() - 1, -1, -1):
            widget = self.widget(index)
            if widget is self._welcome:
                continue
            if not self.close_tab(index, prompt=prompt):
                return False
        self._show_welcome()
        return True

    def reload_paths(self, paths: Iterable[Path]) -> tuple[Path, ...]:
        """Reload open, unmodified editors after a project-wide replacement."""

        reloaded: list[Path] = []
        for path in paths:
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            editor = self._editors.get(resolved)
            if editor is None:
                continue
            if editor.is_modified:
                self.reload_conflict.emit(str(resolved))
                continue
            try:
                editable = read_editable_file(resolved)
            except FileAccessError as exc:
                detail = exc.message
                if exc.hint:
                    detail = f"{detail}\n\n{exc.hint}"
                self.save_error.emit(str(resolved), detail)
                continue
            editor.setPlainText(editable.text)
            editor.has_bom = editable.has_bom
            editor.newline = editable.newline
            editor.document().setModified(False)
            reloaded.append(resolved)
        return tuple(reloaded)

    # -- signals ----------------------------------------------------------

    def _maybe_restore_welcome(self) -> None:
        if self.count() == 0:
            self._show_welcome()

    def _update_tab_text(self, editor: CodeEditor) -> None:
        index = self.indexOf(editor)
        if index < 0:
            return
        suffix = " *" if editor.is_modified else ""
        self.setTabText(index, editor.path.name + suffix)

    def _on_editor_modified(self, editor: CodeEditor, modified: bool) -> None:
        self._update_tab_text(editor)
        self._update_dirty_state()

    def _on_editor_block_count_changed(
        self,
        editor: CodeEditor,
        block_count: int,
    ) -> None:
        del block_count
        if self.currentWidget() is editor:
            self.line_count_changed.emit(editor.line_count)

    def modified_paths(self) -> tuple[Path, ...]:
        """Return the paths of all editor tabs with unsaved changes."""

        return tuple(
            editor.path for editor in self._editors.values() if editor.is_modified
        )

    def _update_dirty_state(self) -> None:
        self.dirty_changed.emit(self.has_unsaved_changes())

    def _on_editor_cursor_moved(self, line: int, column: int) -> None:
        if self.sender() is self.current_editor():
            self.cursor_position_changed.emit(line, column)

    def _on_current_changed(self, index: int) -> None:
        del index
        editor = self.current_editor()
        self.current_file_changed.emit(str(editor.path) if editor is not None else "")
        if editor is None:
            self.cursor_position_changed.emit(1, 1)
            return
        cursor = editor.textCursor()
        self.cursor_position_changed.emit(
            cursor.blockNumber() + 1,
            cursor.columnNumber() + 1,
        )


__all__ = ["EditorArea"]
