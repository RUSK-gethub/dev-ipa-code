from __future__ import annotations

import json
from pathlib import Path


def test_help_and_version_via_subprocess(run_cli) -> None:
    help_result = run_cli("--help")
    assert help_result.returncode == 0
    assert "init" in help_result.stdout
    assert "hash" in help_result.stdout

    version_result = run_cli("--version")
    assert version_result.returncode == 0
    assert "Dev ipa code 0.2.0" in version_result.stdout
    assert "https://github.com/RUSK-gethub/dev-ipa-code" in version_result.stdout


def test_init_doctor_hash_clean_workflow(run_cli, tmp_path: Path) -> None:
    init_result = run_cli("init", "MyApp", cwd=tmp_path)
    assert init_result.returncode == 0, init_result.stderr

    project = tmp_path / "MyApp"
    doctor_result = run_cli("doctor", "--json", cwd=project)
    assert doctor_result.returncode == 0, doctor_result.stderr
    doctor_payload = json.loads(doctor_result.stdout)
    assert doctor_payload["project"]["config"]["project"]["name"] == "MyApp"
    assert doctor_payload["summary"]["fail"] == 0

    source = project / "dsap.toml"
    hash_result = run_cli("hash", str(source), "--all", "--json", cwd=project)
    assert hash_result.returncode == 0, hash_result.stderr
    hash_payload = json.loads(hash_result.stdout)
    assert len(hash_payload) == 1
    hashes = hash_payload[0]["hashes"]
    assert set(hashes) == {"sha1", "sha256"}
    assert len(hashes["sha1"]) == 40
    assert len(hashes["sha256"]) == 64

    verify_result = run_cli(
        "hash",
        "verify",
        str(source),
        "--algorithm",
        "sha1",
        "--value",
        hashes["sha1"].upper(),
        cwd=project,
    )
    assert verify_result.returncode == 0, verify_result.stderr
    assert "MATCH" in verify_result.stdout

    mismatch_result = run_cli(
        "hash",
        "verify",
        str(source),
        "--algorithm",
        "sha256",
        "--value",
        "0" * 64,
        cwd=project,
    )
    assert mismatch_result.returncode == 4
    assert "MISMATCH" in mismatch_result.stdout

    (project / "dist").mkdir()
    (project / "dist" / "artifact.bin").write_bytes(b"artifact")
    (project / "build").mkdir()
    (project / "build" / "object.o").write_bytes(b"object")

    dry_run = run_cli("clean", "--dry-run", cwd=project)
    assert dry_run.returncode == 0
    assert (project / "dist" / "artifact.bin").is_file()

    clean_result = run_cli("clean", cwd=project)
    assert clean_result.returncode == 0, clean_result.stderr
    assert not (project / "dist").exists()
    assert not (project / "build").exists()


def test_build_analysis_workflow(run_cli, tmp_path: Path) -> None:
    init_result = run_cli("init", "BuildDemo", cwd=tmp_path)
    assert init_result.returncode == 0, init_result.stderr

    project = tmp_path / "BuildDemo"
    (project / "Sources" / "main.swift").write_text('print("hello")\n', encoding="utf-8")

    analyze_result = run_cli("build", "--analyze", "--json", cwd=project)
    assert analyze_result.returncode == 0, analyze_result.stderr
    payload = json.loads(analyze_result.stdout)
    assert payload["mode"] == "analyze"
    assert payload["outcome"] == "analysis-complete"
    assert payload["sources"]["count"] == 1
    assert payload["target"]["version"] == "17.0"
    assert [stage["name"] for stage in payload["stages"]] == [
        "analyze",
        "detect",
        "resolve",
        "dispatch",
        "compile",
    ]
    assert payload["stages"][-1]["status"] == "skipped"

    human_result = run_cli("build", "--analyze", cwd=project)
    assert human_result.returncode == 0, human_result.stderr
    assert "Build analysis complete" in human_result.stdout
    assert "No compiler was executed" in human_result.stdout

    build_result = run_cli("build", cwd=project)
    assert build_result.returncode == 3, build_result.stderr
    assert "not-implemented" in build_result.stdout
    assert "Compiler execution is not implemented in v0.2.0" in build_result.stderr

    target_result = run_cli("build", "--target", "ios16", cwd=project)
    assert target_result.returncode == 2
    assert "Unsupported target" in target_result.stderr


def test_stub_commands_return_exit_code_three(run_cli) -> None:
    for args in (
        ("inspect", "example.ipa"),
        ("licenses", "scan"),
        ("extensions", "list"),
        ("gui",),
    ):
        result = run_cli(*args)
        assert result.returncode == 3, (args, result.stdout, result.stderr)
        assert "not implemented in v0.2.0" in result.stderr


def test_unknown_command_returns_usage_error(run_cli) -> None:
    result = run_cli("does-not-exist")
    assert result.returncode == 2
    assert "invalid choice" in result.stderr


def test_hash_verify_requires_value(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    source.write_bytes(b"data")

    result = run_cli("hash", "verify", str(source))
    assert result.returncode == 2
    assert "requires --value" in result.stderr


def test_hash_value_without_verify_is_rejected(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    source.write_bytes(b"data")

    result = run_cli(
        "hash",
        str(source),
        "--value",
        "0" * 64,
    )
    assert result.returncode == 2
    assert "only valid with the verify form" in result.stderr
