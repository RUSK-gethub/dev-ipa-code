from __future__ import annotations

import os
from pathlib import Path

import pytest
from ide.terminal import shells

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows shell discovery")


def test_candidate_shells_prefers_powershell_and_includes_cmd(monkeypatch) -> None:
    paths = {
        "pwsh.exe": r"C:\Program Files\PowerShell\pwsh.exe",
        "powershell.exe": r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
        "cmd.exe": r"C:\Windows\System32\cmd.exe",
    }
    monkeypatch.setattr(shells.shutil, "which", lambda name: paths.get(name))

    found = shells.candidate_shells()

    assert [shell.id for shell in found] == ["powershell", "windows-powershell", "cmd"]
    assert found[0].executable == paths["pwsh.exe"]
    assert found[0].arguments == ("-NoLogo", "-NoProfile", "-NoExit", "-Command", "-")
    assert found[0].encoding == "utf-8"
    assert found[2].executable == paths["cmd.exe"]
    assert found[2].arguments == ("/U", "/Q", "/K")
    assert found[2].encoding == "utf-16-le"
    assert found[2].init_commands == ("prompt $g",)


def test_candidate_shells_falls_back_to_command_prompt(monkeypatch) -> None:
    paths = {"cmd.exe": r"C:\Windows\System32\cmd.exe"}
    monkeypatch.setattr(shells.shutil, "which", lambda name: paths.get(name))

    found = shells.candidate_shells()

    assert [shell.id for shell in found] == ["cmd"]


def test_candidate_shells_returns_empty_when_nothing_is_installed(monkeypatch) -> None:
    monkeypatch.setattr(shells.shutil, "which", lambda name: None)

    assert shells.candidate_shells() == ()
    assert shells.default_shell(()) is None


def test_shell_lookup_helpers() -> None:
    first = shells.TerminalShell(
        id="first",
        label="First",
        executable="first.exe",
        arguments=(),
        prompt=">",
    )
    second = shells.TerminalShell(
        id="second",
        label="Second",
        executable="second.exe",
        arguments=(),
        prompt=">",
    )
    available = (first, second)

    assert shells.default_shell(available) is first
    assert shells.shell_by_id("second", available) is second
    assert shells.shell_by_id("missing", available) is None


def test_terminal_path_entries_prepend_the_venv_scripts(tmp_path, monkeypatch) -> None:
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "dsap.exe").write_bytes(b"")
    monkeypatch.setattr(shells.sys, "executable", str(scripts / "python.exe"))
    monkeypatch.setattr(shells.shutil, "which", lambda name: None)

    entries = shells.terminal_path_entries()

    assert entries == (str(scripts.resolve()),)
    assert shells.terminal_environment_path(None) == entries[0]
    assert shells.terminal_environment_path(r"C:\Windows") == os.pathsep.join(
        [entries[0], r"C:\Windows"]
    )


def test_terminal_path_entries_deduplicate_the_same_directory(tmp_path, monkeypatch) -> None:
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "dsap.exe").write_bytes(b"")
    monkeypatch.setattr(shells.sys, "executable", str(scripts / "python.exe"))
    monkeypatch.setattr(
        shells.shutil,
        "which",
        lambda name: str(scripts / "dsap.exe") if name == "dsap" else None,
    )

    assert shells.terminal_path_entries() == (str(scripts.resolve()),)


def test_default_terminal_cwd_uses_an_existing_project_root(tmp_path) -> None:
    assert shells.default_terminal_cwd(tmp_path) == tmp_path.resolve()

    missing = tmp_path / "missing"
    assert shells.default_terminal_cwd(missing) == Path.cwd()
