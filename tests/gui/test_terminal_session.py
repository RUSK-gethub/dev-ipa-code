from __future__ import annotations

import sys
import time
from collections.abc import Callable

import pytest

pytest.importorskip("PySide6")

from ide.terminal.session import TerminalSession  # noqa: E402
from ide.terminal.shells import TerminalShell  # noqa: E402

_FAKE_SHELL_SCRIPT = (
    "import sys\n"
    "for line in sys.stdin:\n"
    "    line = line.rstrip('\\r\\n')\n"
    "    if line == 'exit':\n"
    "        break\n"
    "    print('echo:' + line, flush=True)\n"
)


def _fake_shell() -> TerminalShell:
    return TerminalShell(
        id="fake",
        label="Fake shell",
        executable=sys.executable,
        arguments=("-u", "-c", _FAKE_SHELL_SCRIPT),
        prompt=">",
        encoding="utf-8",
    )


def _wait_for(qapp, predicate: Callable[[], bool], timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        qapp.processEvents()
        if predicate():
            return True
        time.sleep(0.01)
    return False


def test_terminal_session_round_trip(qapp, tmp_path) -> None:
    session = TerminalSession(_fake_shell(), tmp_path)
    chunks: list[str] = []
    states: list[str] = []
    session.output_received.connect(chunks.append)
    session.state_changed.connect(states.append)

    session.start()

    assert session.send_command("early") is True
    assert _wait_for(qapp, lambda: session.is_running)
    assert session.state == "running"
    assert session.process_id > 0
    assert "starting" in states
    assert _wait_for(qapp, lambda: "echo:early" in "".join(chunks))

    assert session.send_command("hello") is True
    assert _wait_for(qapp, lambda: "echo:hello" in "".join(chunks))

    session.stop()

    assert _wait_for(qapp, lambda: session.state == "stopped")
    assert "stopped" in states


def test_terminal_session_queues_commands_while_starting(qapp, tmp_path, monkeypatch) -> None:
    shell = TerminalShell(
        id="fake",
        label="Fake shell",
        executable=sys.executable,
        arguments=(),
        prompt=">",
        encoding="utf-8",
    )
    session = TerminalSession(shell, tmp_path)
    writes: list[str] = []
    monkeypatch.setattr(session, "_write", writes.append)

    session._set_state("starting")
    assert session.send_command("queued") is True
    assert writes == []

    session._on_started()

    assert writes == ["queued"]
    assert session.state == "running"


def test_terminal_session_refuses_commands_before_start(qapp, tmp_path) -> None:
    session = TerminalSession(_fake_shell(), tmp_path)

    assert session.send_command("hello") is False
    assert session.is_running is False
    assert session.state == "idle"


def test_terminal_session_reports_a_missing_shell(qapp, tmp_path) -> None:
    shell = TerminalShell(
        id="missing",
        label="Missing shell",
        executable=str(tmp_path / "does-not-exist.exe"),
        arguments=(),
        prompt=">",
    )
    session = TerminalSession(shell, tmp_path)
    chunks: list[str] = []
    session.output_received.connect(chunks.append)

    session.start()

    assert _wait_for(qapp, lambda: session.state == "error")
    assert "Could not start" in "".join(chunks)
    assert session.is_running is False
