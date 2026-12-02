from __future__ import annotations

import json
from pathlib import Path

from dsap.sdk import AppleToolchainStatus, detect_apple_toolchain
from dsap.utils.process import CommandResult


def test_sdkroot_is_detected_as_iphoneos_sdk(tmp_path, monkeypatch) -> None:
    sdk = tmp_path / "iPhoneOS17.2.sdk"
    sdk.mkdir()
    (sdk / "SDKSettings.json").write_text(
        json.dumps({"Version": "17.2", "CanonicalName": "iphoneos17.2"}),
        encoding="utf-8",
    )
    monkeypatch.setenv("SDKROOT", str(sdk))
    monkeypatch.delenv("DEVELOPER_DIR", raising=False)
    monkeypatch.setattr("dsap.sdk.shutil.which", lambda _name: None)

    status = detect_apple_toolchain()

    assert status.sdk_available is True
    assert status.sdk_path == str(sdk)
    assert status.sdk_version == "17.2"
    assert "iPhoneOS SDK (version 17.2)" in status.detail


def test_xcrun_reports_the_sdk_path_on_stdout(tmp_path, monkeypatch) -> None:
    sdk = tmp_path / "iPhoneOS17.1.sdk"
    sdk.mkdir()
    monkeypatch.delenv("SDKROOT", raising=False)
    monkeypatch.delenv("DEVELOPER_DIR", raising=False)
    monkeypatch.setattr(
        "dsap.sdk.shutil.which",
        lambda name: "C:/fake/xcrun.exe" if name == "xcrun" else None,
    )

    def fake_run(args, *, timeout):
        return CommandResult(
            args=tuple(args),
            returncode=0,
            stdout=f"{sdk}\n",
            stderr="xcrun warning that is not a path\n",
        )

    monkeypatch.setattr("dsap.sdk.run_command", fake_run)

    status = detect_apple_toolchain()

    assert status.sdk_path == str(sdk.resolve())
    assert status.sdk_version == "17.1"


def test_developer_dir_fallback_picks_latest_sdk(tmp_path, monkeypatch) -> None:
    developer = tmp_path / "Xcode.app" / "Contents" / "Developer"
    sdk_root = developer / "Platforms" / "iPhoneOS.platform" / "Developer" / "SDKs"
    older = sdk_root / "iPhoneOS16.4.sdk"
    newer = sdk_root / "iPhoneOS18.0.sdk"
    older.mkdir(parents=True)
    newer.mkdir()
    monkeypatch.delenv("SDKROOT", raising=False)
    monkeypatch.setenv("DEVELOPER_DIR", str(developer))
    monkeypatch.setattr("dsap.sdk.shutil.which", lambda _name: None)

    status = detect_apple_toolchain()

    assert status.sdk_path == str(newer)
    assert status.sdk_version == "18.0"


def test_missing_sdk_is_not_reported_as_available(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SDKROOT", str(tmp_path / "missing.sdk"))
    monkeypatch.delenv("DEVELOPER_DIR", raising=False)
    monkeypatch.setattr("dsap.sdk.shutil.which", lambda _name: None)

    status = detect_apple_toolchain()

    assert status.sdk_available is False
    assert status.sdk_directory is None
    assert "no usable iPhoneOS SDK" in status.detail


def test_relative_sdkroot_is_resolved_to_an_absolute_path(tmp_path, monkeypatch) -> None:
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SDKROOT", "iPhoneOS17.0.sdk")
    monkeypatch.setenv("DEVELOPER_DIR", "")
    monkeypatch.setattr("dsap.sdk.shutil.which", lambda _name: None)

    status = detect_apple_toolchain()

    assert status.sdk_path == str(sdk.resolve())
    assert status.sdk_available is True


def test_blank_sdkroot_is_ignored(monkeypatch) -> None:
    monkeypatch.setenv("SDKROOT", "")
    monkeypatch.setenv("DEVELOPER_DIR", "")
    monkeypatch.setattr("dsap.sdk.shutil.which", lambda _name: None)

    status = detect_apple_toolchain()

    assert status.sdk_available is False
    assert status.sdk_path is None


def test_removed_sdk_directory_is_not_available(tmp_path) -> None:
    sdk = tmp_path / "iPhoneOS17.0.sdk"
    sdk.mkdir()
    status = AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(sdk),
    )
    assert status.sdk_available is True

    sdk.rmdir()

    assert status.sdk_available is False
    assert "no usable iPhoneOS SDK" in status.detail


def test_sdk_version_can_fall_back_to_directory_name(tmp_path, monkeypatch) -> None:
    sdk: Path = tmp_path / "iPhoneOS17.4.sdk"
    sdk.mkdir()
    monkeypatch.setenv("SDKROOT", str(sdk))
    monkeypatch.delenv("DEVELOPER_DIR", raising=False)
    monkeypatch.setattr("dsap.sdk.shutil.which", lambda _name: None)

    status = detect_apple_toolchain()

    assert status.sdk_version == "17.4"
