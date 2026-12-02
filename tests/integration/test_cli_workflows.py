from __future__ import annotations

import json
import os
from pathlib import Path

import pytest


def test_help_and_version_via_subprocess(run_cli) -> None:
    help_result = run_cli("--help")
    assert help_result.returncode == 0
    assert "init" in help_result.stdout
    assert "hash" in help_result.stdout

    version_result = run_cli("--version")
    assert version_result.returncode == 0
    assert "Dev ipa code 0.3.0" in version_result.stdout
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

    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    portable_env = {
        "PATH": str(empty_bin),
        "SDKROOT": "",
        "DEVELOPER_DIR": "",
    }
    build_result = run_cli("build", cwd=project, extra_env=portable_env)
    assert build_result.returncode == 1, build_result.stderr
    assert "build.dependencies-blocked" in build_result.stdout
    assert "Build is blocked by errors" in build_result.stdout

    target_result = run_cli("build", "--target", "ios16", cwd=project)
    assert target_result.returncode == 2
    assert "Unsupported target" in target_result.stderr


def test_build_compiles_objects_with_fake_swift_toolchain(
    run_cli, tmp_path: Path, fake_compiler
) -> None:
    if os.name != "nt":
        pytest.skip("fake compiler wrappers use Windows .cmd files")

    init_result = run_cli("init", "CompileDemo", cwd=tmp_path)
    assert init_result.returncode == 0, init_result.stderr

    project = tmp_path / "CompileDemo"
    sources = project / "Sources"
    (sources / "main.swift").write_text('print("hello")\n', encoding="utf-8")
    (sources / "Model.swift").write_text("struct Model {}\n", encoding="utf-8")

    fake_compiler.make("swiftc")
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir()
    (sdk / "SDKSettings.json").write_text('{"Version": "17.0"}', encoding="utf-8")
    environment = {
        "PATH": str(fake_compiler.bin_dir) + os.pathsep + os.environ.get("PATH", ""),
        "SDKROOT": str(sdk),
        "DEVELOPER_DIR": "",
    }

    result = run_cli("build", "--json", cwd=project, extra_env=environment)

    assert result.returncode == 3, result.stderr
    payload = json.loads(result.stdout)
    assert payload["outcome"] == "compile-complete"
    assert payload["summary"]["objects"] == 2
    assert payload["compilation"][0]["status"] == "ok"
    assert payload["stages"][-1]["name"] == "link"
    assert payload["stages"][-1]["status"] == "not-implemented"
    objects = list((project / "build" / "objects" / "release" / "swift").rglob("*.o"))
    assert len(objects) == 2
    assert all(path.stat().st_size > 0 for path in objects)

    human = run_cli("build", cwd=project, extra_env=environment)
    assert human.returncode == 3, human.stderr
    assert "Object compilation complete" in human.stdout
    assert "Linking, app-bundle assembly, packaging, and signing are not implemented" in (
        human.stdout
    )
    assert "No IPA was produced" in human.stdout


def test_stub_commands_return_exit_code_three(run_cli) -> None:
    for args in (
        ("inspect", "example.ipa"),
        ("licenses", "scan"),
        ("extensions", "list"),
        ("gui",),
    ):
        result = run_cli(*args)
        assert result.returncode == 3, (args, result.stdout, result.stderr)
        assert "not implemented in v0.3.0" in result.stderr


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
