from __future__ import annotations

import pytest
from dsap.cli.main import main


def test_no_command_prints_help(capsys) -> None:
    assert main([]) == 0
    output = capsys.readouterr().out
    assert "commands:" in output
    assert "init" in output


def test_version_exits_successfully(capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])

    assert exc_info.value.code == 0
    output = capsys.readouterr().out
    assert "Dev ipa code 0.1.0" in output
    assert "https://github.com/RUSK-gethub/dev-ipa-code" in output
    assert "GPL-3.0-only" in output


def test_credits_contains_public_references(capsys) -> None:
    assert main(["credits"]) == 0
    output = capsys.readouterr().out
    assert "RUSK" in output
    assert "https://github.com/RUSK-gethub/dev-ipa-code" in output
    assert "GNU General Public License v3.0" in output


@pytest.mark.parametrize(
    "args",
    [
        ["build"],
        ["build", "--target", "ios17"],
        ["inspect", "example.ipa"],
        ["licenses", "scan"],
        ["licenses", "report"],
        ["licenses", "check"],
        ["extensions", "list"],
        ["extensions", "install", "example.extension"],
        ["gui"],
    ],
)
def test_unimplemented_commands_return_exit_code_three(args: list[str], capsys) -> None:
    assert main(args) == 3
    output = capsys.readouterr()
    assert "[ERROR]" in output.err
    assert "not implemented in v0.1.0" in output.err


def test_unknown_command_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["does-not-exist"])

    assert exc_info.value.code == 2


def test_hash_help_exits_successfully(capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["hash", "--help"])

    assert exc_info.value.code == 0
    assert "--algorithm" in capsys.readouterr().out


def test_hash_missing_file_returns_error(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["hash", "missing.bin"]) == 1
    assert "File not found" in capsys.readouterr().err
