from __future__ import annotations

import json
from pathlib import Path

from dsap import __version__
from dsap.cli.main import main


def test_doctor_without_project_succeeds(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["doctor", "--json"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["product"]["version"] == __version__
    assert payload["project"] is None
    assert payload["project_error"] is None
    assert payload["summary"]["fail"] == 0
    assert any(item["key"] == "python" for item in payload["environment"])
    assert any(item["key"].startswith("linker.") for item in payload["environment"])


def test_doctor_with_invalid_project_fails(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "dsap.toml").write_text(
        """\
[project]
name = "Broken"
bundle_id = "not valid"
""",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    assert main(["doctor", "--json"]) == 1

    payload = json.loads(capsys.readouterr().out)
    assert payload["project"] is None
    assert payload["project_error"]
    assert payload["summary"]["fail"] == 1


def test_report_json_without_project(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["report", "--json"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["fail"] == 0
    assert "environment" in payload


def test_report_human_output(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["report"]) == 0

    output = capsys.readouterr().out
    assert "Dev ipa code Report" in output
    assert "Environment" in output
