"""Bottom panel with Problems, Output (Build Log), and Terminal tabs.

The Output tab hosts the structured Build Log streamed by the shared build
pipeline.  The Problems tab mirrors project diagnostics and shows error/warning
count badges.  The Terminal tab hosts the integrated shell sessions.
"""

from __future__ import annotations

from pathlib import Path

from dsap import __version__
from dsap.build import BuildDiagnostic
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QTabBar,
    QTabWidget,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.icons import themed_icon
from ide.widgets.terminal_panel import TerminalPanel

_LOG_COLORS = {
    "ERROR": "#e06c75",
    "WARN": "#e5c07b",
    "OK": "#98c379",
    "SKIPPED": "#7f848e",
    "SKIP": "#7f848e",
    "INFO": "#61afef",
    "NOT IMPLEMENTED": "#c678dd",
}
_LOG_STATUS_PREFIXES = tuple(
    f"[{label}]" for label in sorted(_LOG_COLORS, key=len, reverse=True)
)
_SEVERITY_ICON_COLOURS = {
    "error": "#e06c75",
    "warning": "#e5c07b",
    "info": "#61afef",
}


class BottomPanel(QWidget):
    """Tabbed bottom panel hosting Problems, the Build Log, and the terminal."""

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
        self._project_root = project_root
        self._build_log_shows_placeholder = True
        self._diagnostics: tuple[BuildDiagnostic, ...] = ()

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

        self.problems_view = QWidget(self)
        self.problems_view.setObjectName("bottomProblemsView")
        problems_layout = QVBoxLayout(self.problems_view)
        problems_layout.setContentsMargins(6, 4, 6, 4)
        problems_layout.setSpacing(4)
        self.problems_summary = QLabel("", self.problems_view)
        self.problems_summary.setObjectName("bottomProblemsSummary")
        self.problems_tree = QTreeWidget(self.problems_view)
        self.problems_tree.setObjectName("bottomProblemsTree")
        self.problems_tree.setRootIsDecorated(False)
        self.problems_tree.setAlternatingRowColors(True)
        self.problems_tree.setUniformRowHeights(True)
        self.problems_tree.setColumnCount(3)
        self.problems_tree.setColumnWidth(0, 72)
        self.problems_tree.setColumnWidth(1, 170)
        self.problems_tree.setIconSize(QSize(14, 14))
        problems_layout.addWidget(self.problems_summary)
        problems_layout.addWidget(self.problems_tree, 1)

        self.terminal = TerminalPanel(
            self,
            project_root=project_root,
            theme=theme,
            language=self._language,
        )
        self.terminal.status_message.connect(self.status_message)

        self.build_log = QPlainTextEdit(self)
        self.build_log.setObjectName("buildLogView")
        self.build_log.setReadOnly(True)
        self.build_log.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        # Preserve the historical Output attribute as an alias of the Build Log
        # tab now that the two panels are combined.
        self.output = self.build_log

        self.tabs.addTab(self.problems_view, "")
        self.tabs.addTab(self.build_log, "")
        self.tabs.addTab(self.terminal, "")

        self.build_log_controls = QWidget(self)
        self.build_log_controls.setObjectName("buildLogControls")
        controls_layout = QHBoxLayout(self.build_log_controls)
        controls_layout.setContentsMargins(6, 2, 6, 2)
        controls_layout.setSpacing(4)

        self.copy_log_button = QToolButton(self.build_log_controls)
        self.copy_log_button.setObjectName("copyBuildLog")
        self.copy_log_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_log_button.clicked.connect(self.copy_build_log)

        self.clear_log_button = QToolButton(self.build_log_controls)
        self.clear_log_button.setObjectName("clearBuildLog")
        self.clear_log_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_log_button.clicked.connect(self.clear_build_log)

        self.save_log_button = QToolButton(self.build_log_controls)
        self.save_log_button.setObjectName("saveBuildLog")
        self.save_log_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_log_button.clicked.connect(self.save_build_log)

        controls_layout.addWidget(self.copy_log_button)
        controls_layout.addWidget(self.clear_log_button)
        controls_layout.addWidget(self.save_log_button)
        controls_layout.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.build_log_controls)
        layout.addWidget(self.tabs)

        self._build_problems_badge()
        self._update_tab_icons()
        self._update_close_button()
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.retranslate(self._language)
        self._render_problems()
        self._on_tab_changed(self.tabs.currentIndex())

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def theme(self) -> str:
        return self._theme

    @property
    def diagnostics(self) -> tuple[BuildDiagnostic, ...]:
        """Return the diagnostics shown in the Problems tab."""

        return self._diagnostics

    @property
    def problem_counts(self) -> tuple[int, int]:
        """Return the (errors, warnings) counts shown in the Problems badge."""

        errors = sum(1 for item in self._diagnostics if item.severity == "error")
        warnings = sum(1 for item in self._diagnostics if item.severity == "warning")
        return errors, warnings

    def _build_problems_badge(self) -> None:
        self.problems_badge = QWidget(self.tabs.tabBar())
        self.problems_badge.setObjectName("problemsBadge")
        badge_layout = QHBoxLayout(self.problems_badge)
        badge_layout.setContentsMargins(0, 0, 4, 0)
        badge_layout.setSpacing(3)
        self.problems_error_badge = QLabel("", self.problems_badge)
        self.problems_error_badge.setObjectName("problemsErrorBadge")
        self.problems_error_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.problems_warning_badge = QLabel("", self.problems_badge)
        self.problems_warning_badge.setObjectName("problemsWarningBadge")
        self.problems_warning_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge_layout.addWidget(self.problems_error_badge)
        badge_layout.addWidget(self.problems_warning_badge)
        self.tabs.tabBar().setTabButton(
            0,
            QTabBar.ButtonPosition.RightSide,
            self.problems_badge,
        )

    def retranslate(self, language: str) -> None:
        """Update tab labels, placeholders, and terminal text."""

        self._language = normalise_language(language)
        self.tabs.setTabText(0, tr(self._language, "bottom_panel.problems_tab"))
        self.tabs.setTabText(1, tr(self._language, "bottom_panel.output_tab"))
        self.tabs.setTabText(2, tr(self._language, "bottom_panel.terminal_tab"))
        self.tabs.setTabToolTip(0, tr(self._language, "bottom_panel.problems_tab_tooltip"))
        self.tabs.setTabToolTip(1, tr(self._language, "bottom_panel.output_tab_tooltip"))
        self.tabs.setTabToolTip(2, tr(self._language, "bottom_panel.terminal_tab_tooltip"))
        self.copy_log_button.setText(tr(self._language, "bottom_panel.copy_build_log"))
        self.copy_log_button.setToolTip(
            tr(self._language, "bottom_panel.copy_build_log_tooltip")
        )
        self.clear_log_button.setText(tr(self._language, "bottom_panel.clear_build_log"))
        self.clear_log_button.setToolTip(
            tr(self._language, "bottom_panel.clear_build_log_tooltip")
        )
        self.save_log_button.setText(tr(self._language, "bottom_panel.save_build_log"))
        self.save_log_button.setToolTip(
            tr(self._language, "bottom_panel.save_build_log_tooltip")
        )
        self.problems_tree.setHeaderLabels(
            [
                tr(self._language, "bottom_panel.problems_header_severity"),
                tr(self._language, "bottom_panel.problems_header_code"),
                tr(self._language, "bottom_panel.problems_header_message"),
            ]
        )
        self._update_close_button()
        self._render_problems()
        self.terminal.retranslate(self._language)
        if self._build_log_shows_placeholder:
            self.build_log.setPlainText(
                tr(
                    self._language,
                    "bottom_panel.build_log_placeholder",
                )
            )

    def _on_tab_changed(self, index: int) -> None:
        del index
        self._sync_log_controls()

    def _sync_log_controls(self) -> None:
        showing_log = self.tabs.currentWidget() is self.build_log
        self.build_log_controls.setVisible(showing_log)

    def show_problems(self) -> None:
        """Select the Problems tab."""

        self.tabs.setCurrentWidget(self.problems_view)

    def show_terminal(self) -> None:
        """Select the Terminal tab and create a shell when none is open."""

        self.tabs.setCurrentWidget(self.terminal)
        self.terminal.ensure_terminal()

    def show_build_log(self) -> None:
        """Select the Output (Build Log) tab."""

        self.tabs.setCurrentWidget(self.build_log)

    def set_project_root(self, project_root: Path | None) -> None:
        self._project_root = project_root
        self.terminal.set_project_root(project_root)

    def set_theme(self, theme: str) -> None:
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self.terminal.set_theme(self._theme)
        self._update_tab_icons()
        self._update_close_button()
        self._render_problems()

    def _update_tab_icons(self) -> None:
        self.tabs.setTabIcon(
            0,
            themed_icon("toolbar-analyze", self._theme, size=14),
        )
        self.tabs.setTabIcon(
            1,
            themed_icon("output", self._theme, size=14),
        )
        self.tabs.setTabIcon(
            2,
            themed_icon("toolbar-terminal", self._theme, size=14),
        )

    def _update_close_button(self) -> None:
        self.close_button.setIcon(themed_icon("close", self._theme, size=14))
        self.close_button.setToolTip(tr(self._language, "bottom_panel.hide"))
        self.close_button.setAccessibleName(tr(self._language, "bottom_panel.hide"))

    def set_problems(self, diagnostics: tuple[BuildDiagnostic, ...] | list[BuildDiagnostic]) -> None:
        """Show *diagnostics* in the Problems tab and update the tab badge."""

        self._diagnostics = tuple(diagnostics)
        self._render_problems()

    def _render_problems(self) -> None:
        self.problems_tree.clear()
        for diagnostic in self._diagnostics:
            severity = tr(self._language, f"problems.severity.{diagnostic.severity}")
            item = QTreeWidgetItem([severity, diagnostic.code, diagnostic.message])
            colour = _SEVERITY_ICON_COLOURS.get(diagnostic.severity)
            if colour is not None:
                item.setForeground(0, QColor(colour))
            detail = diagnostic.message
            if diagnostic.hint:
                detail += "\n\n" + tr(self._language, "problems.hint", hint=diagnostic.hint)
            item.setToolTip(0, detail)
            item.setToolTip(1, detail)
            item.setToolTip(2, detail)
            self.problems_tree.addTopLevelItem(item)
        errors, warnings = self.problem_counts
        if errors or warnings:
            self.problems_summary.setText(
                tr(
                    self._language,
                    "bottom_panel.problems_summary",
                    errors=errors,
                    warnings=warnings,
                )
            )
        else:
            self.problems_summary.setText(tr(self._language, "bottom_panel.no_problems"))
        tooltip = tr(
            self._language,
            "bottom_panel.problems_badge_tooltip",
            errors=errors,
            warnings=warnings,
        )
        self.problems_error_badge.setText(str(errors))
        self.problems_error_badge.setToolTip(tooltip)
        self.problems_error_badge.setVisible(errors > 0)
        self.problems_warning_badge.setText(str(warnings))
        self.problems_warning_badge.setToolTip(tooltip)
        self.problems_warning_badge.setVisible(warnings > 0)
        self.problems_badge.setToolTip(tooltip)
        self.problems_badge.setVisible(bool(errors or warnings))

    def append_output(self, text: str) -> None:
        """Append text to the read-only Output (Build Log) tab."""

        self.append_build_log(text)

    def append_build_log(self, text: str) -> None:
        """Append text to the read-only Output (Build Log) tab with colors."""

        if not text:
            return
        if self._build_log_shows_placeholder:
            self.build_log.clear()
            self._build_log_shows_placeholder = False
        cursor = self.build_log.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        for line in text.splitlines(keepends=True):
            cursor.insertText(line, self._log_format(line))
        self.build_log.setTextCursor(cursor)
        self.build_log.ensureCursorVisible()

    def _log_format(self, line: str) -> QTextCharFormat:
        stripped = line.lstrip()
        for prefix in _LOG_STATUS_PREFIXES:
            if stripped.startswith(prefix):
                label = prefix[1:-1]
                fmt = QTextCharFormat()
                fmt.setForeground(QColor(_LOG_COLORS[label]))
                fmt.setFontWeight(700)
                return fmt
        if stripped.startswith(("===", "---")):
            fmt = QTextCharFormat()
            fmt.setForeground(QColor("#56b6c2"))
            fmt.setFontWeight(700)
            return fmt
        return QTextCharFormat()

    def clear_build_log(self) -> None:
        """Clear the Output (Build Log) tab before a new run."""

        self.build_log.clear()
        self._build_log_shows_placeholder = False

    def copy_build_log(self) -> None:
        """Copy the entire Build Log to the clipboard."""

        text = self.build_log.toPlainText()
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.status_message.emit(tr(self._language, "bottom_panel.copy_build_log"))

    def save_build_log(self) -> Path | None:
        """Prompt for a path and write the Build Log as UTF-8."""

        text = self.build_log.toPlainText()
        if not text:
            return None
        start = (
            str(self._project_root / "build" / "logs")
            if self._project_root is not None
            else str(Path.cwd())
        )
        path, _selected_filter = QFileDialog.getSaveFileName(
            self,
            tr(self._language, "dialog.save_build_log.title"),
            str(Path(start) / "build.log"),
            tr(self._language, "dialog.save_build_log.filter"),
        )
        if not path:
            return None
        target = Path(path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
        except OSError as exc:
            self.status_message.emit(
                tr(self._language, "bottom_panel.save_build_log_failed", message=exc)
            )
            return None
        self.status_message.emit(tr(self._language, "bottom_panel.saved_build_log", path=target))
        return target

    def close_all(self) -> None:
        """Stop every shell process owned by the panel."""

        self.terminal.close_all()


__all__ = ["BottomPanel"]
