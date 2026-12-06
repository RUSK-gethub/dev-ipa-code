"""One line-oriented shell session backed by :class:`QProcess`.

The terminal is deliberately line-oriented rather than a full Windows pseudo
console.  Commands typed by the user are sent to the shell's standard input and
merged output is shown in the terminal view.  Full-screen interactive programs
that require a real console handle are not supported; the terminal does not
pretend otherwise.
"""

from __future__ import annotations

import codecs
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, Signal

from ide.terminal.shells import TerminalShell, terminal_environment_path


class TerminalSession(QObject):
    """Manage one shell process and expose its output as Qt signals."""

    output_received = Signal(str)
    state_changed = Signal(str)
    finished = Signal(int)

    def __init__(
        self,
        shell: TerminalShell,
        cwd: Path,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._shell = shell
        self._cwd = cwd
        self._state = "idle"
        self._decoder = codecs.getincrementaldecoder(shell.encoding)(errors="replace")
        self._pending_commands: list[str] = []

        self._process = QProcess(self)
        self._process.setProgram(shell.executable)
        self._process.setArguments(list(shell.arguments))
        self._process.setWorkingDirectory(str(cwd))
        self._process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)

        environment = QProcessEnvironment.systemEnvironment()
        current_path = environment.value("PATH")
        environment.insert("PATH", terminal_environment_path(current_path))
        environment.insert("PYTHONIOENCODING", "utf-8")
        environment.insert("NO_COLOR", "1")
        self._process.setProcessEnvironment(environment)

        self._process.started.connect(self._on_started)
        self._process.readyReadStandardOutput.connect(self._read_output)
        self._process.finished.connect(self._on_finished)
        self._process.errorOccurred.connect(self._on_error)

    @property
    def shell(self) -> TerminalShell:
        return self._shell

    @property
    def cwd(self) -> Path:
        return self._cwd

    @property
    def state(self) -> str:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state == "running" and self._process.state() == QProcess.ProcessState.Running

    @property
    def process_id(self) -> int:
        return int(self._process.processId())

    def start(self) -> None:
        """Start the shell process if it is not already starting or running."""

        if self._state in {"starting", "running"}:
            return
        self._set_state("starting")
        self._process.start()

    def send_command(self, command: str) -> bool:
        """Send one command line to the shell; return ``False`` when stopped.

        Commands sent while the process is still starting are queued and written
        after the shell reports that it has started.
        """

        if self._state == "starting":
            self._pending_commands.append(command)
            return True
        if not self.is_running:
            return False
        self._write(command)
        return True

    def stop(self) -> None:
        """Terminate the shell process and wait briefly for it to exit."""

        self._pending_commands.clear()
        if self._process.state() == QProcess.ProcessState.NotRunning:
            return
        self._process.kill()
        self._process.waitForFinished(2_000)

    def _write(self, text: str) -> None:
        self._process.write((text + "\r\n").encode("utf-8"))

    def _on_started(self) -> None:
        self._set_state("running")
        for command in self._shell.init_commands:
            self._write(command)
        pending = self._pending_commands
        self._pending_commands = []
        for command in pending:
            self._write(command)

    def _read_output(self) -> None:
        data = self._process.readAllStandardOutput().data()
        if not data:
            return
        text = self._decoder.decode(data)
        if text:
            self.output_received.emit(text)

    def _on_finished(self, exit_code: int, exit_status: QProcess.ExitStatus) -> None:
        del exit_status
        remainder = self._decoder.decode(b"", final=True)
        if remainder:
            self.output_received.emit(remainder)
        self._set_state("stopped")
        self.finished.emit(int(exit_code))

    def _on_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._set_state("error")
            self.output_received.emit(
                f"[terminal] Could not start {self._shell.executable}.\n"
                "Check that the shell is installed and on PATH.\n"
            )
        elif self._state == "running":
            self.output_received.emit(f"[terminal] Process error: {error.name}\n")

    def _set_state(self, state: str) -> None:
        if state == self._state:
            return
        self._state = state
        self.state_changed.emit(state)


__all__ = ["TerminalSession"]
