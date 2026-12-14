from __future__ import annotations

import json
import plistlib
import zipfile
from pathlib import Path

import pytest
from dsap import __version__
from dsap.cli.main import main

MACHO_ARM64 = bytes.fromhex("cffaedfe0c000001000000000200000000000000000000000000000000000000")


def _write_valid_ipa(path: Path) -> Path:
    payload = plistlib.dumps(
        {
            "CFBundleIdentifier": "com.example.demo",
            "CFBundleExecutable": "App",
            "CFBundlePackageType": "APPL",
            "CFBundleInfoDictionaryVersion": "6.0",
            "CFBundleShortVersionString": "0.1.0",
            "CFBundleVersion": "0.1.0",
            "MinimumOSVersion": "17.0",
            "LSRequiresIPhoneOS": True,
            "CFBundleSupportedPlatforms": ["iPhoneOS"],
            "UIRequiredDeviceCapabilities": ["arm64"],
            "UIDeviceFamily": [1, 2],
            "UISupportedInterfaceOrientations": ["UIInterfaceOrientationPortrait"],
            "UILaunchStoryboardName": "LaunchScreen",
            "CFBundleName": "Demo",
        }
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Payload/App.app/Info.plist", payload)
        archive.writestr("Payload/App.app/PkgInfo", b"APPL????")
        archive.writestr("Payload/App.app/App", MACHO_ARM64)
    return path


def _missing_toolchain(*_args, **_kwargs):
    from dsap.sdk import AppleToolchainStatus, BuildToolchainSelection
    from dsap.sdk.llvm import LlvmToolchain

    return BuildToolchainSelection(
        sdk=AppleToolchainStatus(
            xcrun=None,
            xcodebuild=None,
            codesign=None,
            sdkroot=None,
            developer_dir=None,
        ),
        llvm=LlvmToolchain(clang=None, clangxx=None, ld64_lld=None, source="not found"),
        stub=None,
        reason="No usable iPhoneOS SDK and the LLVM stub toolchain is incomplete.",
    )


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
    assert f"Dev ipa code {__version__}" in output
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
        ["licenses", "scan"],
        ["licenses", "report"],
        ["licenses", "check"],
    ],
)
def test_unimplemented_commands_return_exit_code_three(args: list[str], capsys) -> None:
    assert main(args) == 3
    output = capsys.readouterr()
    assert "[ERROR]" in output.err
    assert f"not implemented in v{__version__}" in output.err


def test_gui_command_routes_to_launcher(monkeypatch) -> None:
    from ide.app import application

    calls: dict[str, object] = {}

    def fake_launch(*, smoke_test: bool = False, project_root=None) -> int:
        calls["smoke_test"] = smoke_test
        calls["project_root"] = project_root
        return 0

    monkeypatch.setattr(application, "launch", fake_launch)

    assert main(["gui", "--smoke-test"]) == 0
    assert calls == {"smoke_test": True, "project_root": None}


def test_gui_missing_dependency_returns_error(monkeypatch, capsys) -> None:
    from ide.app import application

    def fail_launch(*, smoke_test: bool = False, project_root=None) -> int:
        raise application.GuiUnavailableError(
            "The GUI requires PySide6, which could not be imported.",
            hint='Install the GUI extra: pip install "dev-ipa-code[gui]".',
        )

    monkeypatch.setattr(application, "launch", fail_launch)

    assert main(["gui"]) == 1
    captured = capsys.readouterr()
    assert "PySide6" in captured.err
    assert "dev-ipa-code[gui]" in captured.err


def test_gui_help_lists_smoke_test(capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["gui", "--help"])

    assert exc_info.value.code == 0
    assert "--smoke-test" in capsys.readouterr().out


def test_inspect_valid_ipa_succeeds(tmp_path: Path, capsys) -> None:
    path = _write_valid_ipa(tmp_path / "App.ipa")

    assert main(["inspect", str(path)]) == 0

    output = capsys.readouterr().out
    assert "Structural status: VALID" in output
    assert "com.example.demo" in output
    assert "Signature verified  no" in output
    assert "Code signature, provisioning profile" in output


def test_inspect_valid_ipa_json(tmp_path: Path, capsys) -> None:
    path = _write_valid_ipa(tmp_path / "App.ipa")

    assert main(["inspect", str(path), "--json"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "valid"
    assert payload["app_name"] == "App.app"
    assert payload["bundle_id"] == "com.example.demo"
    assert payload["signature_verified"] is False
    assert payload["sha256"] is not None


def test_inspect_missing_ipa_returns_error(tmp_path: Path, capsys) -> None:
    path = tmp_path / "missing.ipa"

    assert main(["inspect", str(path), "--json"]) == 1

    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "invalid"
    assert any(item["code"] == "ipa.missing" for item in payload["diagnostics"])


def test_inspect_invalid_ipa_reports_failure(tmp_path: Path, capsys) -> None:
    path = tmp_path / "broken.ipa"
    path.write_text("not a zip", encoding="utf-8")

    assert main(["inspect", str(path)]) == 1

    output = capsys.readouterr().out
    assert "Structural status: INVALID" in output
    assert "ipa.not-zip" in output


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
    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    monkeypatch.chdir(project.root)
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "dsap.build.pipeline.resolve_build_toolchain",
        _missing_toolchain,
    )

    assert main(["build"]) == 1

    captured = capsys.readouterr()
    assert "build.dependencies-blocked" in captured.out
    assert "Build is blocked by errors" in captured.out


def test_build_json_reports_blocked_dependencies(project_factory, monkeypatch, capsys) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    monkeypatch.chdir(project.root)
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "dsap.build.pipeline.resolve_build_toolchain",
        _missing_toolchain,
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
