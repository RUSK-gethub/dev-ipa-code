from __future__ import annotations

import sys
import time
from collections.abc import Callable

import pytest

pytest.importorskip("PySide6")

import ide.widgets.terminal_panel as terminal_panel  # noqa: E402
from ide.terminal.shells import TerminalShell  # noqa: E402
from ide.widgets.terminal_panel import TerminalPanel, TerminalWidget  # noqa: E402

_FAKE_SHELL_SCRIPT = (
    "import sys\n"
    "for line in sys.stdin:\n"
    "    line = line.rstrip('\\r\\n')\n"
    "    if line == 'exit':\n"
    "        break\n"
    "    print('echo:' + line, flush=True)\n"
)


def _shell(shell_id: str = "fake", label: str = "Fake") -> TerminalShell:
    return TerminalShell(
        id=shell_id,
        label=label,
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


def test_terminal_panel_reports_when_no_shell_is_available(qapp, monkeypatch) -> None:
    monkeypatch.setattr(terminal_panel, "candidate_shells", lambda: ())

    panel = TerminalPanel()
    try:
        assert panel.shells == ()
        assert panel.shell_combo.isEnabled() is False
        assert panel.new_button.isEnabled() is False
        assert panel.dsap_button.isEnabled() is False
        assert "No supported shell" in panel.empty_label.text()
        assert panel.new_terminal() is None
        assert panel.ensure_terminal() is None
        assert panel.run_dsap("--version") is False
    finally:
        panel.close_all()


def test_terminal_panel_creates_tabbed_shells(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        terminal_panel,
        "candidate_shells",
        lambda: (_shell("fake", "Fake"), _shell("second", "Second")),
    )
    panel = TerminalPanel(project_root=tmp_path)
    try:
        assert panel.shell_combo.count() == 2
        assert panel.terminal_count == 0
        assert panel.stack.currentWidget() is panel.empty_label

        first = panel.new_terminal("fake")
        assert first is not None
        assert panel.terminal_count == 1
        assert panel.tabs.tabText(0) == "Fake"
        assert panel.active_terminal() is first
        assert panel.stack.currentWidget() is panel.tabs
        assert _wait_for(qapp, lambda: first.is_running)
        assert first.cwd == tmp_path.resolve()

        second = panel.new_terminal("second")
        assert second is not None
        assert panel.terminal_count == 2
        assert panel.tabs.tabText(1) == "Second"
        assert panel.active_terminal() is second

        third = panel.new_terminal("fake")
        assert third is not None
        assert panel.tabs.tabText(2) == "Fake 2"

        assert panel.run_command("hello") is True
        assert _wait_for(qapp, lambda: "echo:hello" in panel.active_terminal().output_text)
    finally:
        panel.close_all()


def test_terminal_panel_runs_dsap_immediately_after_creation(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        terminal_panel,
        "candidate_shells",
        lambda: (_shell(),),
    )
    panel = TerminalPanel(project_root=tmp_path)
    try:
        terminal = panel.new_terminal()
        assert terminal is not None

        assert panel.run_dsap("--version") is True
        assert _wait_for(qapp, lambda: "echo:dsap --version" in terminal.output_text)
    finally:
        panel.close_all()


def test_terminal_panel_prefills_dsap_command(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        terminal_panel,
        "candidate_shells",
        lambda: (_shell(),),
    )
    panel = TerminalPanel(project_root=tmp_path)
    try:
        panel.prefill_dsap()
        terminal = panel.active_terminal()
        assert terminal is not None
        assert terminal.input.text() == "dsap "
        assert _wait_for(qapp, lambda: terminal.is_running)
        assert terminal.input.isEnabled() is True
    finally:
        panel.close_all()


def test_terminal_panel_closes_tabs_and_stops_shells(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        terminal_panel,
        "candidate_shells",
        lambda: (_shell(),),
    )
    panel = TerminalPanel(project_root=tmp_path)
    try:
        first = panel.new_terminal()
        second = panel.new_terminal()
        assert first is not None
        assert second is not None
        assert _wait_for(qapp, lambda: first.is_running and second.is_running)

        panel.close_terminal(0)
        assert panel.terminal_count == 1
        assert first.is_running is False

        panel.close_all()
        assert panel.terminal_count == 0
        assert panel.stack.currentWidget() is panel.empty_label
        assert second.is_running is False
    finally:
        panel.close_all()


def test_terminal_panel_updates_project_root_and_theme(qapp, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        terminal_panel,
        "candidate_shells",
        lambda: (_shell(),),
    )
    panel = TerminalPanel(project_root=tmp_path, theme="dark")
    try:
        assert panel.theme == "dark"
        panel.set_theme("light")
        assert panel.theme == "light"

        other = tmp_path / "other"
        other.mkdir()
        panel.set_project_root(other)
        assert panel.project_root == other.resolve()

        terminal = panel.new_terminal()
        assert terminal is not None
        assert terminal.theme == "light"
        assert terminal.cwd == other.resolve()
    finally:
        panel.close_all()


def test_terminal_widget_history_and_clear(qapp, tmp_path) -> None:
    widget = TerminalWidget(_shell(), tmp_path, autostart=False)
    try:
        assert widget.is_running is False
        assert widget.input.isEnabled() is False
        assert widget.run_command("hello") is False
        assert "not running" in widget.output_text

        widget.start()
        assert _wait_for(qapp, lambda: widget.is_running)
        assert widget.input.isEnabled() is True

        assert widget.run_command("one") is True
        assert _wait_for(qapp, lambda: "echo:one" in widget.output_text)

        widget.input.setText("draft")
        widget._history_previous()
        assert widget.input.text() == "one"
        widget._history_next()
        assert widget.input.text() == "draft"

        widget.prefill_input("dsap doctor")
        assert widget.input.text() == "dsap doctor"

        widget.clear_output()
        assert widget.output_text == ""
    finally:
        widget.shutdown()
