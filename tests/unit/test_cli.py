from __future__ import annotations

import json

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
    assert "Dev ipa code 0.3.0" in output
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
    assert "not implemented in v0.3.0" in output.err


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


def test_build_requires_a_project(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["build", "--analyze"]) == 2
    assert "No dsap.toml found" in capsys.readouterr().err


def test_build_analyze_json_succeeds_with_warnings(project_factory, monkeypatch, capsys) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    monkeypatch.chdir(project.root)

    assert main(["build", "--analyze", "--json"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "analyze"
    assert payload["outcome"] == "analysis-complete"
    assert payload["sources"]["count"] == 1
    assert payload["summary"]["errors"] == 0


def test_build_blocks_when_dependencies_are_missing(project_factory, monkeypatch, capsys) -> None:
    from dsap.sdk import AppleToolchainStatus

    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    monkeypatch.chdir(project.root)
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "dsap.build.pipeline.detect_apple_toolchain",
        lambda: AppleToolchainStatus(
            xcrun=None,
            xcodebuild=None,
            codesign=None,
            sdkroot=None,
            developer_dir=None,
        ),
    )

    assert main(["build"]) == 1

    captured = capsys.readouterr()
    assert "build.dependencies-blocked" in captured.out
    assert "Build is blocked by errors" in captured.out


def test_build_json_reports_blocked_dependencies(project_factory, monkeypatch, capsys) -> None:
    from dsap.sdk import AppleToolchainStatus

    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    monkeypatch.chdir(project.root)
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "dsap.build.pipeline.detect_apple_toolchain",
        lambda: AppleToolchainStatus(
            xcrun=None,
            xcodebuild=None,
            codesign=None,
            sdkroot=None,
            developer_dir=None,
        ),
    )

    assert main(["build", "--json"]) == 1

    payload = json.loads(capsys.readouterr().out)
    assert payload["outcome"] == "blocked"
    assert payload["compilation"] == []
    assert any(item["code"] == "build.dependencies-blocked" for item in payload["diagnostics"])


def test_build_analyze_without_sources_is_blocked(project_factory, monkeypatch, capsys) -> None:
    project = project_factory(sources={"README.md": "nothing"})
    monkeypatch.chdir(project.root)

    assert main(["build", "--analyze", "--json"]) == 1

    payload = json.loads(capsys.readouterr().out)
    assert payload["outcome"] == "blocked"
    assert any(item["code"] == "build.no-sources" for item in payload["diagnostics"])


def test_build_rejects_invalid_target(project_factory, monkeypatch, capsys) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    monkeypatch.chdir(project.root)

    assert main(["build", "--target", "ios16"]) == 2
    assert "Unsupported target" in capsys.readouterr().err
