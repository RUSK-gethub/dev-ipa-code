from __future__ import annotations

import hashlib
import json
import os
import zipfile
from pathlib import Path

import pytest
from dsap import __version__


def test_help_and_version_via_subprocess(run_cli) -> None:
    help_result = run_cli("--help")
    assert help_result.returncode == 0
    assert "init" in help_result.stdout
    assert "hash" in help_result.stdout

    version_result = run_cli("--version")
    assert version_result.returncode == 0
    assert f"Dev ipa code {__version__}" in version_result.stdout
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
    (project / "Sources" / "main.m").unlink()
    (project / "Sources" / "main.swift").write_text('print("hello")\n', encoding="utf-8")

    analyze_result = run_cli("build", "--analyze", "--json", cwd=project)
    assert analyze_result.returncode == 0, analyze_result.stderr
    payload = json.loads(analyze_result.stdout)
    assert payload["mode"] == "analyze"
    assert payload["outcome"] == "analysis-complete"
    assert payload["sources"]["count"] == 1
    assert payload["target"]["version"] == "17.0"
    assert [stage["name"] for stage in payload["stages"]] == [
        "environment",
        "sdk",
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


def test_build_links_and_assembles_app_bundle_with_fake_swift_toolchain(
    run_cli, tmp_path: Path, fake_compiler
) -> None:
    if os.name != "nt":
        pytest.skip("fake compiler wrappers use Windows .cmd files")

    init_result = run_cli("init", "CompileDemo", cwd=tmp_path)
    assert init_result.returncode == 0, init_result.stderr

    project = tmp_path / "CompileDemo"
    sources = project / "Sources"
    (sources / "main.m").unlink()
    (sources / "main.swift").write_text('print("hello")\n', encoding="utf-8")
    (sources / "Model.swift").write_text("struct Model {}\n", encoding="utf-8")

    fake_compiler.make("swiftc")
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir()
    (sdk / "SDKSettings.json").write_text('{"Version": "17.0"}', encoding="utf-8")
    log = tmp_path / "toolchain.log"
    environment = {
        "PATH": str(fake_compiler.bin_dir) + os.pathsep + os.environ.get("PATH", ""),
        "SDKROOT": str(sdk),
        "DEVELOPER_DIR": "",
        "FAKE_COMPILER_LOG": str(log),
    }

    result = run_cli("build", "--json", cwd=project, extra_env=environment)

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["outcome"] == "ipa-complete"
    assert payload["summary"]["objects"] == 2
    assert payload["summary"]["linked"] == 1
    assert payload["summary"]["app_bundle"] == 1
    assert payload["summary"]["ipa"] == 1
    assert payload["compilation"][0]["status"] == "ok"
    assert payload["link_plan"]["status"] == "ready"
    assert payload["link_result"]["status"] == "ok"
    assert payload["bundle_result"]["status"] == "ok"
    assert payload["ipa_plan"]["status"] == "ready"
    assert payload["ipa_result"]["status"] == "ok"
    assert payload["ipa_result"]["validation"]["status"] == "valid"
    assert payload["ipa_result"]["validation"]["signature_verified"] is False
    assert [stage["name"] for stage in payload["stages"]][-4:] == [
        "link",
        "bundle",
        "package",
        "validate",
    ]
    assert [stage["status"] for stage in payload["stages"]][-4:] == ["ok", "ok", "ok", "ok"]

    objects = list((project / "build" / "objects" / "release" / "swift").rglob("*.o"))
    assert len(objects) == 2
    assert all(path.stat().st_size > 0 for path in objects)

    bundle = project / "build" / "app" / "release" / "CompileDemo.app"
    assert (bundle / "Info.plist").is_file()
    assert (bundle / "PkgInfo").is_file()
    assert (bundle / "CompileDemo").is_file()
    assert (bundle / "CompileDemo").stat().st_size == 32

    ipa = project / "dist" / "CompileDemo.ipa"
    assert ipa.is_file()
    with zipfile.ZipFile(ipa) as archive:
        names = archive.namelist()
        assert "Payload/CompileDemo.app/Info.plist" in names
        assert "Payload/CompileDemo.app/PkgInfo" in names
        assert "Payload/CompileDemo.app/CompileDemo" in names

    inspect_result = run_cli("inspect", str(ipa), "--json", cwd=project)
    assert inspect_result.returncode == 0, inspect_result.stderr
    inspect_payload = json.loads(inspect_result.stdout)
    assert inspect_payload["status"] == "valid"
    assert inspect_payload["app_name"] == "CompileDemo.app"
    assert inspect_payload["signature_verified"] is False

    logged = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    link_commands = [args for args in logged if "-emit-executable" in args]
    assert len(link_commands) == 1
    assert "-sdk" in link_commands[0]
    assert "-target" in link_commands[0]

    human = run_cli("build", cwd=project, extra_env=environment)
    assert human.returncode == 0, human.stderr
    assert "Unsigned IPA packaged and structurally validated" in human.stdout
    assert "not installable on a device" in human.stdout


def test_build_reports_linker_failure(run_cli, tmp_path: Path, fake_compiler) -> None:
    if os.name != "nt":
        pytest.skip("fake compiler wrappers use Windows .cmd files")

    init_result = run_cli("init", "LinkFailDemo", cwd=tmp_path)
    assert init_result.returncode == 0, init_result.stderr

    project = tmp_path / "LinkFailDemo"
    (project / "Sources" / "main.m").unlink()
    (project / "Sources" / "main.swift").write_text('print("hello")\n', encoding="utf-8")

    fake_compiler.make("swiftc")
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir()
    (sdk / "SDKSettings.json").write_text('{"Version": "17.0"}', encoding="utf-8")
    environment = {
        "PATH": str(fake_compiler.bin_dir) + os.pathsep + os.environ.get("PATH", ""),
        "SDKROOT": str(sdk),
        "DEVELOPER_DIR": "",
        "FAKE_LINKER_EXIT": "9",
    }

    result = run_cli("build", "--json", cwd=project, extra_env=environment)

    assert result.returncode == 1, result.stderr
    payload = json.loads(result.stdout)
    assert payload["outcome"] == "blocked"
    assert payload["link_result"]["status"] == "failed"
    assert payload["link_result"]["returncode"] == 9
    assert payload["bundle_result"] is None
    assert any(item["code"] == "link.failed" for item in payload["diagnostics"])
    assert not (project / "build" / "app").exists()


def test_build_rejects_invalid_linker_output(run_cli, tmp_path: Path, fake_compiler) -> None:
    if os.name != "nt":
        pytest.skip("fake compiler wrappers use Windows .cmd files")

    init_result = run_cli("init", "BadLinkDemo", cwd=tmp_path)
    assert init_result.returncode == 0, init_result.stderr

    project = tmp_path / "BadLinkDemo"
    (project / "Sources" / "main.m").unlink()
    (project / "Sources" / "main.swift").write_text('print("hello")\n', encoding="utf-8")

    fake_compiler.make("swiftc")
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir()
    (sdk / "SDKSettings.json").write_text('{"Version": "17.0"}', encoding="utf-8")
    environment = {
        "PATH": str(fake_compiler.bin_dir) + os.pathsep + os.environ.get("PATH", ""),
        "SDKROOT": str(sdk),
        "DEVELOPER_DIR": "",
        "FAKE_LINKER_INVALID_OUTPUT": "1",
    }

    result = run_cli("build", "--json", cwd=project, extra_env=environment)

    assert result.returncode == 1, result.stderr
    payload = json.loads(result.stdout)
    assert payload["outcome"] == "blocked"
    assert payload["link_result"]["status"] == "failed"
    assert "arm64 Mach-O" in payload["link_result"]["error"]
    assert payload["bundle_result"] is None
    assert not (project / "build" / "app").exists()


def test_stub_commands_return_exit_code_three(run_cli) -> None:
    result = run_cli("licenses", "scan")
    assert result.returncode == 3, (result.stdout, result.stderr)
    assert f"not implemented in v{__version__}" in result.stderr


def test_extension_management_workflow_via_subprocess(
    run_cli,
    tmp_path: Path,
    extension_factory,
) -> None:
    root = tmp_path / "installed-extensions"
    source = extension_factory(
        main_source=(
            "from pathlib import Path\n"
            "def activate(context):\n"
            "    Path(__file__).with_name('activated.txt').write_text(\n"
            "        'yes', encoding='utf-8'\n"
            "    )\n"
        )
    )

    install_result = run_cli(
        "extensions",
        "install",
        str(source),
        "--root",
        str(root),
    )
    assert install_result.returncode == 0, install_result.stderr
    assert "Installed example.hello" in install_result.stdout

    listed = run_cli("extensions", "list", "--root", str(root), "--json")
    assert listed.returncode == 0, listed.stderr
    payload = json.loads(listed.stdout)
    assert payload["extensions"][0]["status"] == "disabled"
    assert payload["extensions"][0]["loaded"] is False

    enable_result = run_cli("extensions", "enable", "example.hello", "--root", str(root))
    assert enable_result.returncode == 0, enable_result.stderr
    assert (root / "example.hello" / "activated.txt").is_file()

    disable_result = run_cli("extensions", "disable", "example.hello", "--root", str(root))
    assert disable_result.returncode == 0, disable_result.stderr

    remove_result = run_cli("extensions", "remove", "example.hello", "--root", str(root))
    assert remove_result.returncode == 0, remove_result.stderr
    assert not (root / "example.hello").exists()


def test_gui_smoke_test_via_subprocess(run_cli, tmp_path: Path) -> None:
    pytest.importorskip("PySide6")

    result = run_cli(
        "gui",
        "--smoke-test",
        cwd=tmp_path,
        extra_env={
            "QT_QPA_PLATFORM": "offscreen",
            "DSAP_GUI_SETTINGS": str(tmp_path / "gui-settings.json"),
        },
    )

    assert result.returncode == 0, result.stderr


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


def test_hash_generates_multiple_files_as_json(run_cli, tmp_path: Path) -> None:
    first = tmp_path / "first.bin"
    second = tmp_path / "second.bin"
    first.write_bytes(b"first")
    second.write_bytes(b"second")

    result = run_cli("hash", str(first), str(second), "--all", "--json")
    assert result.returncode == 0, result.stderr

    payload = json.loads(result.stdout)
    assert [Path(item["file"]).name for item in payload] == ["first.bin", "second.bin"]
    assert all(item["status"] == "generated" for item in payload)
    assert all(set(item["hashes"]) == {"sha1", "sha256"} for item in payload)


def test_hash_writes_checksums_manifest(run_cli, tmp_path: Path) -> None:
    first = tmp_path / "first.bin"
    second = tmp_path / "second.bin"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    output = tmp_path / "release" / "checksums.txt"

    result = run_cli(
        "hash",
        str(first),
        str(second),
        "--checksums",
        str(output),
        "--json",
    )
    assert result.returncode == 0, result.stderr
    assert "Checksum manifest written" not in result.stdout

    expected = (
        f"{hashlib.sha256(b'first').hexdigest()}  first.bin\n"
        f"{hashlib.sha256(b'second').hexdigest()}  second.bin\n"
    )
    assert output.read_text(encoding="utf-8") == expected


def test_hash_checksums_manifest_supports_sha1(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    source.write_bytes(b"data")
    output = tmp_path / "checksums.txt"

    result = run_cli(
        "hash",
        str(source),
        "--algorithm",
        "sha1",
        "--checksums",
        str(output),
    )
    assert result.returncode == 0, result.stderr
    assert output.read_text(encoding="utf-8") == (
        f"{hashlib.sha1(b'data').hexdigest()}  file.bin\n"
    )


def test_hash_checksums_manifest_uses_base_dir_names(run_cli, tmp_path: Path) -> None:
    release = tmp_path / "release"
    artifact = release / "assets" / "MyApp.ipa"
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"ipa bytes")
    output = tmp_path / "checksums.txt"

    result = run_cli(
        "hash",
        str(artifact),
        "--checksums",
        str(output),
        "--base-dir",
        str(release),
    )
    assert result.returncode == 0, result.stderr
    assert output.read_text(encoding="utf-8") == (
        f"{hashlib.sha256(b'ipa bytes').hexdigest()}  assets/MyApp.ipa\n"
    )


def test_hash_checksums_requires_single_algorithm(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    source.write_bytes(b"data")
    output = tmp_path / "checksums.txt"

    result = run_cli(
        "hash",
        str(source),
        "--all",
        "--checksums",
        str(output),
    )
    assert result.returncode == 2
    assert "choose --algorithm sha1 or sha256" in result.stderr
    assert not output.exists()


def test_hash_base_dir_requires_checksums(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    source.write_bytes(b"data")

    result = run_cli("hash", str(source), "--base-dir", str(tmp_path))
    assert result.returncode == 2
    assert "--base-dir is only valid with --checksums" in result.stderr


def test_hash_does_not_write_partial_checksums_manifest(run_cli, tmp_path: Path) -> None:
    existing = tmp_path / "file.bin"
    existing.write_bytes(b"data")
    missing = tmp_path / "missing.bin"
    output = tmp_path / "checksums.txt"

    result = run_cli(
        "hash",
        str(missing),
        str(existing),
        "--checksums",
        str(output),
    )
    assert result.returncode == 1
    assert "File not found" in result.stderr
    assert "Checksum manifest was not written" in result.stderr
    assert not output.exists()


def test_hash_verify_json_is_case_insensitive(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    payload = b"data"
    source.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()

    result = run_cli(
        "hash",
        "verify",
        str(source),
        "--algorithm",
        "sha256",
        "--value",
        expected.upper(),
        "--json",
    )
    assert result.returncode == 0, result.stderr

    verification = json.loads(result.stdout)[0]
    assert verification["match"] is True
    assert verification["status"] == "match"
    assert verification["expected"] == expected
    assert verification["actual"] == expected
    assert verification["size_bytes"] == len(payload)


def test_hash_verify_json_reports_mismatch(run_cli, tmp_path: Path) -> None:
    source = tmp_path / "file.bin"
    source.write_bytes(b"data")

    result = run_cli(
        "hash",
        "verify",
        str(source),
        "--algorithm",
        "sha1",
        "--value",
        "0" * 40,
        "--json",
    )
    assert result.returncode == 4

    verification = json.loads(result.stdout)[0]
    assert verification["match"] is False
    assert verification["status"] == "mismatch"


def test_hash_rejects_directory_and_invalid_algorithm(run_cli, tmp_path: Path) -> None:
    directory_result = run_cli("hash", str(tmp_path))
    assert directory_result.returncode == 1
    assert "Not a regular file" in directory_result.stderr

    source = tmp_path / "file.bin"
    source.write_bytes(b"data")
    algorithm_result = run_cli("hash", str(source), "--algorithm", "md5")
    assert algorithm_result.returncode == 2
    assert "invalid choice" in algorithm_result.stderr
