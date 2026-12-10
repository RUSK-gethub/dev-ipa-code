"""Integrated terminal panel with tabbed PowerShell and cmd.exe sessions."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QFont, QKeyEvent
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.terminal.session import TerminalSession
from ide.terminal.shells import (
    TerminalShell,
    candidate_shells,
    default_shell,
    default_terminal_cwd,
    shell_by_id,
)

_MAX_OUTPUT_BLOCKS = 5_000
_MAX_HISTORY = 200


class CommandLineEdit(QLineEdit):
    """Line edit that forwards Up/Down history navigation to the terminal."""

    history_previous = Signal()
    history_next = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt API name
        if event.key() == Qt.Key.Key_Up:
            self.history_previous.emit()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Down:
            self.history_next.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class TerminalWidget(QWidget):
    """One terminal tab: output view, command input, and one shell session."""

    status_message = Signal(str)

    def __init__(
        self,
        shell: TerminalShell,
        cwd: Path,
        parent: QWidget | None = None,
        *,
        theme: str = "dark",
        autostart: bool = True,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("terminalWidget")
        self._shell = shell
        self._cwd = cwd
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self._language = normalise_language(language)
        self._session: TerminalSession | None = None
        self._state = "stopped"
        self._history: list[str] = []
        self._history_index = 0
        self._draft = ""

        self.shell_label = QLabel(shell.label, self)
        self.shell_label.setObjectName("terminalShellLabel")

        self.status_label = QLabel("", self)
        self.status_label.setObjectName("terminalStatus")

        self.output = QPlainTextEdit(self)
        self.output.setObjectName("terminalOutput")
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.output.setMaximumBlockCount(_MAX_OUTPUT_BLOCKS)
        self.output.setUndoRedoEnabled(False)
        font = QFont("Consolas")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        font.setPointSize(10)
        self.output.setFont(font)

        self.prompt_label = QLabel(shell.prompt, self)
        self.prompt_label.setObjectName("terminalPrompt")

        self.input = CommandLineEdit(self)
        self.input.setObjectName("terminalInput")
        self.input.history_previous.connect(self._history_previous)
        self.input.history_next.connect(self._history_next)

        self.run_button = QPushButton(self)
        self.run_button.setObjectName("terminalRunButton")
        self.clear_button = QPushButton(self)
        self.clear_button.setObjectName("terminalClearButton")
        self.stop_button = QPushButton(self)
        self.stop_button.setObjectName("terminalStopButton")
        self.restart_button = QPushButton(self)
        self.restart_button.setObjectName("terminalRestartButton")

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(6)
        controls.addWidget(self.shell_label)
        controls.addWidget(self.status_label)
        controls.addStretch(1)
        controls.addWidget(self.clear_button)
        controls.addWidget(self.restart_button)
        controls.addWidget(self.stop_button)

        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(6)
        input_row.addWidget(self.prompt_label)
        input_row.addWidget(self.input, 1)
        input_row.addWidget(self.run_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(6)
        layout.addLayout(controls)
        layout.addWidget(self.output, 1)
        layout.addLayout(input_row)

        self.run_button.clicked.connect(self._submit)
        self.clear_button.clicked.connect(self.clear_output)
        self.stop_button.clicked.connect(self.stop)
        self.restart_button.clicked.connect(self.restart)
        self.input.returnPressed.connect(self._submit)

        self.retranslate(self._language)
        self._append_banner()
        if autostart:
            self.start()

    @property
    def shell(self) -> TerminalShell:
        return self._shell

    @property
    def cwd(self) -> Path:
        return self._cwd

    @property
    def theme(self) -> str:
        return self._theme

    @property
    def session(self) -> TerminalSession | None:
        return self._session

    @property
    def is_running(self) -> bool:
        return self._session is not None and self._session.is_running

    @property
    def output_text(self) -> str:
        return self.output.toPlainText()

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    def set_theme(self, theme: str) -> None:
        """Remember the theme; the application stylesheet repaints the widgets."""

        self._theme = theme if theme in {"dark", "light"} else "dark"

    def retranslate(self, language: str) -> None:
        """Update application-owned terminal labels for *language*."""

        self._language = normalise_language(language)
        self.input.setPlaceholderText(tr(self._language, "terminal.input_placeholder"))
        self.run_button.setText(tr(self._language, "terminal.run"))
        self.clear_button.setText(tr(self._language, "terminal.clear"))
        self.stop_button.setText(tr(self._language, "terminal.stop"))
        self.restart_button.setText(tr(self._language, "terminal.restart"))
        self._update_controls(self._state)

    def start(self) -> None:
        """Start a fresh shell session for this tab."""

        if self._session is not None and self._session.state in {"starting", "running"}:
            return
        self._dispose_session()
        self._session = TerminalSession(self._shell, self._cwd, self)
        self._session.output_received.connect(self._on_output)
        self._session.state_changed.connect(self._on_state_changed)
        self._session.finished.connect(self._on_finished)
        self._append(
            tr(
                self._language,
                "terminal.starting",
                shell=self._shell.label,
            )
        )
        self._session.start()
        self.status_message.emit(
            tr(
                self._language,
                "terminal.starting_message",
                shell=self._shell.label,
            )
        )

    def stop(self) -> None:
        """Terminate the current shell process."""

        if self._session is None:
            self.status_message.emit(tr(self._language, "terminal.not_running"))
            return
        self._session.stop()
        self.status_message.emit(tr(self._language, "terminal.stopped_message"))

    def restart(self) -> None:
        """Replace the current session with a new shell process."""

        self._dispose_session()
        self._append(tr(self._language, "terminal.restarting"))
        self.start()

    def run_command(self, command: str) -> bool:
        """Send *command* to the shell and echo it in the transcript."""

        if self._session is None or self._session.state not in {"starting", "running"}:
            self._append(tr(self._language, "terminal.shell_not_running"))
            self.status_message.emit(tr(self._language, "terminal.not_running"))
            return False
        self._remember(command)
        self._append(f"{self._shell.prompt} {command}\n")
        if not self._session.send_command(command):
            self._append(tr(self._language, "terminal.command_not_sent"))
            return False
        self.input.clear()
        self._history_index = len(self._history)
        return True

    def prefill_input(self, text: str) -> None:
        """Put *text* in the input field and focus it without running it."""

        self.input.setText(text)
        self.input.setCursorPosition(len(text))
        self.input.setFocus()

    def clear_output(self) -> None:
        """Clear the transcript without stopping the shell."""

        self.output.clear()
        self.status_message.emit(tr(self._language, "terminal.cleared"))

    def focus_input(self) -> None:
        self.input.setFocus()

    def shutdown(self) -> None:
        """Stop the shell and detach its signals before the widget is deleted."""

        self._dispose_session()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt API name
        self.shutdown()
        super().closeEvent(event)

    def _dispose_session(self) -> None:
        if self._session is None:
            return
        self._session.stop()
        self._session.deleteLater()
        self._session = None

    def _append_banner(self) -> None:
        self._append(
            tr(
                self._language,
                "terminal.banner",
                shell=self._shell.label,
                cwd=self._cwd,
            )
        )

    def _append(self, text: str) -> None:
        if not text:
            return
        bar = self.output.verticalScrollBar()
        at_bottom = bar.value() >= bar.maximum() - 4
        cursor = self.output.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.output.setTextCursor(cursor)
        self.output.insertPlainText(text)
        if at_bottom:
            bar.setValue(bar.maximum())

    def _submit(self) -> None:
        command = self.input.text()
        if not command.strip():
            return
        self.run_command(command)

    def _remember(self, command: str) -> None:
        if command and (not self._history or self._history[-1] != command):
            self._history.append(command)
            if len(self._history) > _MAX_HISTORY:
                del self._history[0]

    def _history_previous(self) -> None:
        if not self._history:
            return
        if self._history_index == len(self._history):
            self._draft = self.input.text()
        if self._history_index > 0:
            self._history_index -= 1
        self.input.setText(self._history[self._history_index])
        self.input.setCursorPosition(len(self.input.text()))

    def _history_next(self) -> None:
        if not self._history or self._history_index >= len(self._history):
            return
        self._history_index += 1
        if self._history_index == len(self._history):
            self.input.setText(self._draft)
        else:
            self.input.setText(self._history[self._history_index])
        self.input.setCursorPosition(len(self.input.text()))

    def _on_output(self, text: str) -> None:
        self._append(text)

    def _on_state_changed(self, state: str) -> None:
        self._update_controls(state)
        if state == "running":
            self.status_message.emit(
                tr(
                    self._language,
                    "terminal.ready",
                    shell=self._shell.label,
                )
            )
            self.input.setFocus()

    def _on_finished(self, exit_code: int) -> None:
        self._append(
            tr(
                self._language,
                "terminal.process_exited",
                code=exit_code,
            )
        )
        self.status_message.emit(
            tr(
                self._language,
                "terminal.exited",
                shell=self._shell.label,
            )
        )

    def _update_controls(self, state: str) -> None:
        self._state = state
        running = state == "running"
        starting = state == "starting"
        key = f"terminal.status.{state}"
        text = tr(self._language, key)
        self.status_label.setText(text if text != key else state)
        self.input.setEnabled(running)
        self.run_button.setEnabled(running)
        self.stop_button.setEnabled(running or starting)
        self.restart_button.setEnabled(not starting)


class TerminalPanel(QWidget):
    """Tabbed terminal area with shell selection and dsap CLI shortcuts."""

    status_message = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        project_root: Path | None = None,
        theme: str = "dark",
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("terminalPanel")
        self._shells = candidate_shells()
        self._project_root = default_terminal_cwd(project_root)
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self._language = normalise_language(language)

        self.title_label = QLabel(self)
        self.title_label.setObjectName("terminalTitle")

        self.shell_combo = QComboBox(self)
        self.shell_combo.setObjectName("terminalShellCombo")
        for shell in self._shells:
            self.shell_combo.addItem(shell.label, shell.id)

        self.new_button = QPushButton(self)
        self.new_button.setObjectName("newTerminalButton")
        self.dsap_button = QPushButton("dsap", self)
        self.dsap_button.setObjectName("terminalDsapButton")

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)
        header.addWidget(self.title_label)
        header.addWidget(self.shell_combo)
        header.addWidget(self.new_button)
        header.addWidget(self.dsap_button)
        header.addStretch(1)

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("terminalTabs")
        self.tabs.setDocumentMode(True)
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_terminal)

        self.empty_label = QLabel(self)
        self.empty_label.setObjectName("terminalEmpty")
        self.empty_label.setWordWrap(True)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.stack = QStackedWidget(self)
        self.stack.setObjectName("terminalStack")
        self.stack.addWidget(self.empty_label)
        self.stack.addWidget(self.tabs)
        self.stack.setCurrentWidget(self.empty_label)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(6)
        layout.addLayout(header)
        layout.addWidget(self.stack, 1)

        self.new_button.clicked.connect(lambda: self.new_terminal())
        self.dsap_button.clicked.connect(self.prefill_dsap)

        if not self._shells:
            self.shell_combo.setEnabled(False)
            self.new_button.setEnabled(False)
            self.dsap_button.setEnabled(False)

        self.retranslate(self._language)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    def retranslate(self, language: str) -> None:
        """Update static labels, empty state, and open terminals."""

        self._language = normalise_language(language)
        self.title_label.setText(tr(self._language, "terminal.title"))
        self.new_button.setText(tr(self._language, "terminal.new"))
        self.dsap_button.setToolTip(tr(self._language, "terminal.dsap_tooltip"))
        self.empty_label.setText(
            tr(
                self._language,
                "terminal.no_shell" if not self._shells else "terminal.empty",
            )
        )
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, TerminalWidget):
                widget.retranslate(self._language)

    @property
    def shells(self) -> tuple[TerminalShell, ...]:
        return self._shells

    @property
    def terminal_count(self) -> int:
        return self.tabs.count()

    @property
    def project_root(self) -> Path:
        return self._project_root

    @property
    def theme(self) -> str:
        return self._theme

    def new_terminal(self, shell_id: str | None = None) -> TerminalWidget | None:
        """Create and start a terminal tab for *shell_id* (or the selected shell)."""

        shell = self._resolve_shell(shell_id)
        if shell is None:
            self.status_message.emit(tr(self._language, "terminal.no_shell_message"))
            return None

        widget = TerminalWidget(
            shell,
            self._project_root,
            self.tabs,
            theme=self._theme,
            autostart=False,
            language=self._language,
        )
        widget.status_message.connect(self.status_message)
        index = self.tabs.addTab(widget, self._unique_title(shell))
        self.tabs.setTabToolTip(index, f"{shell.executable}\n{self._project_root}")
        self.tabs.setCurrentIndex(index)
        self.stack.setCurrentWidget(self.tabs)
        widget.start()
        self.status_message.emit(
            tr(
                self._language,
                "terminal.started_message",
                shell=shell.label,
            )
        )
        return widget

    def ensure_terminal(self) -> TerminalWidget | None:
        """Return the active terminal, creating a default one when empty."""

        if self.tabs.count() == 0:
            return self.new_terminal()
        return self.active_terminal()

    def active_terminal(self) -> TerminalWidget | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, TerminalWidget) else None

    def close_terminal(self, index: int) -> None:
        """Close one terminal tab and stop its shell."""

        widget = self.tabs.widget(index)
        if isinstance(widget, TerminalWidget):
            widget.shutdown()
        self.tabs.removeTab(index)
        if widget is not None:
            widget.deleteLater()
        if self.tabs.count() == 0:
            self.stack.setCurrentWidget(self.empty_label)
        self.status_message.emit(tr(self._language, "terminal.closed"))

    def close_all(self) -> None:
        """Stop every shell and close all terminal tabs."""

        for index in range(self.tabs.count() - 1, -1, -1):
            self.close_terminal(index)

    def run_command(self, command: str) -> bool:
        """Run *command* in the active terminal, creating one if needed."""

        terminal = self.ensure_terminal()
        if terminal is None:
            return False
        return terminal.run_command(command)

    def run_dsap(self, arguments: str = "") -> bool:
        """Run the ``dsap`` CLI with *arguments* in the active terminal."""

        suffix = arguments.strip()
        command = f"dsap {suffix}" if suffix else "dsap"
        return self.run_command(command)

    def prefill_dsap(self) -> None:
        """Insert ``dsap `` into the active terminal input for editing."""

        terminal = self.ensure_terminal()
        if terminal is None:
            return
        terminal.prefill_input("dsap ")
        self.status_message.emit(tr(self._language, "terminal.prefilled"))

    def set_project_root(self, project_root: Path | None) -> None:
        """Change the working directory used by newly created terminals."""

        self._project_root = default_terminal_cwd(project_root)

    def set_theme(self, theme: str) -> None:
        """Propagate a theme change to every open terminal."""

        self._theme = theme if theme in {"dark", "light"} else "dark"
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, TerminalWidget):
                widget.set_theme(self._theme)

    def _resolve_shell(self, shell_id: str | None) -> TerminalShell | None:
        if not self._shells:
            return None
        if shell_id is not None:
            return shell_by_id(shell_id, self._shells)
        selected = self.shell_combo.currentData()
        if isinstance(selected, str):
            shell = shell_by_id(selected, self._shells)
            if shell is not None:
                return shell
        return default_shell(self._shells)

    def _unique_title(self, shell: TerminalShell) -> str:
        existing = {self.tabs.tabText(index) for index in range(self.tabs.count())}
        if shell.label not in existing:
            return shell.label
        number = 2
        while f"{shell.label} {number}" in existing:
            number += 1
        return f"{shell.label} {number}"


__all__ = ["CommandLineEdit", "TerminalPanel", "TerminalWidget"]
