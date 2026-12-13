from __future__ import annotations

import importlib.util
import os
import sys
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str) -> ModuleType:
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


distribution = _load_script("build_windows_distribution")
verification = _load_script("verify_windows_release")


def _write_zip(path: Path, members: dict[str, bytes]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    return path


def _valid_portable_members() -> dict[str, bytes]:
    return {
        "Dev-ipa-code/dsap.exe": b"exe",
        "Dev-ipa-code/Dev-ipa-code.exe": b"gui",
        "Dev-ipa-code/PORTABLE_README.txt": b"readme",
        "Dev-ipa-code/LICENSE": b"license",
        "Dev-ipa-code/THIRD_PARTY_NOTICES.md": b"notices",
        "Dev-ipa-code/_internal/python311.dll": b"python",
        "Dev-ipa-code/_internal/PySide6/Qt6Core.dll": b"qt",
        "Dev-ipa-code/_internal/pydantic_core/core.pyd": b"pydantic",
    }


def test_numeric_version_pads_to_four_parts() -> None:
    assert distribution.numeric_version("0.13.0") == (0, 13, 0, 0)
    assert distribution.numeric_version("12.34.56") == (12, 34, 56, 0)


@pytest.mark.parametrize("version", ["0.13", "0.13.0.1", "0.x.0", ""])
def test_numeric_version_rejects_invalid_values(version: str) -> None:
    with pytest.raises(distribution.DistributionError):
        distribution.numeric_version(version)


def test_distribution_paths_use_one_stage_directory(tmp_path: Path) -> None:
    paths = distribution.distribution_paths(
        build_dir=tmp_path / "build", release_dir=tmp_path / "release"
    )

    assert paths.stage_dir == tmp_path / "build" / "stage" / "Dev-ipa-code"
    assert paths.pyinstaller_dist == tmp_path / "build" / "pyinstaller-dist"
    assert paths.entrypoint == ROOT / "installer" / "entrypoint.py"
    assert paths.installer_script == ROOT / "installer" / "dev-ipa-code.iss"
    assert paths.launcher_source == ROOT / "installer" / "gui_launcher.cs"


def test_installer_localizes_user_facing_messages() -> None:
    script = (ROOT / "installer" / "dev-ipa-code.iss").read_text(encoding="utf-8")

    assert "[CustomMessages]" in script
    assert "LanguageDetectionMethod=uilanguage" in script
    for name in (
        "AddToPath",
        "EnvironmentGroup",
        "OpenEditorComment",
        "CommandPromptComment",
        "LaunchApp",
    ):
        assert f"english.{name}=" in script
        assert f"japanese.{name}=" in script

    assert 'Description: "Add dsap to the user PATH"' not in script
    assert 'GroupDescription: "Environment:"' not in script
    assert 'Description: "Launch {#MyAppName}"' not in script


def test_write_version_file_records_product_version(tmp_path: Path) -> None:
    version_file = tmp_path / "version.txt"

    distribution.write_version_file(version_file, "0.13.0")

    content = version_file.read_text(encoding="utf-8")
    assert "filevers=(0, 13, 0, 0)" in content
    assert "prodvers=(0, 13, 0, 0)" in content
    assert "StringStruct('ProductVersion', '0.13.0')" in content


def test_pyinstaller_command_freezes_the_cli_once(tmp_path: Path) -> None:
    paths = distribution.distribution_paths(
        build_dir=tmp_path / "build", release_dir=tmp_path / "release"
    )

    command = distribution.pyinstaller_command(paths, version="0.13.0")

    assert command[1:3] == ["-m", "PyInstaller"]
    assert "--onedir" in command
    assert "--console" in command
    assert "--exclude-module" in command
    assert command.count("--name") == 1
    assert "--icon" in command
    add_data = command[command.index("--add-data") + 1]
    assert "ide/resources" in add_data
    assert command[-1] == str(paths.entrypoint)
    assert (paths.build_dir / "dsap-version.txt").is_file()


def test_gui_icon_assets_are_packaged_for_windows() -> None:
    icon = ROOT / "ide" / "resources" / "app.ico"
    png = ROOT / "ide" / "resources" / "app.png"
    svg = ROOT / "ide" / "resources" / "app-icon.svg"

    assert icon.is_file()
    assert png.is_file()
    assert svg.is_file()
    assert icon.stat().st_size > 0

    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"resources/*.png"' in pyproject
    assert '"resources/*.ico"' in pyproject
    assert '"resources/*.svg"' in pyproject
    assert '"resources/icons/*.svg"' in pyproject

    build_script = (ROOT / "scripts" / "build_windows_distribution.py").read_text(encoding="utf-8")
    assert "/win32icon:" in build_script
    assert "ide" in build_script and "resources" in build_script

    installer = (ROOT / "installer" / "dev-ipa-code.iss").read_text(encoding="utf-8")
    assert "SetupIconFile=..\\ide\\resources\\app.ico" in installer


def test_create_portable_zip_has_one_top_level_directory(tmp_path: Path) -> None:
    stage = tmp_path / "stage" / "Dev-ipa-code"
    (stage / "nested").mkdir(parents=True)
    (stage / "dsap.exe").write_bytes(b"exe")
    (stage / "nested" / "data.txt").write_text("data", encoding="utf-8")
    archive = tmp_path / "portable.zip"

    distribution.create_portable_zip(stage, archive)

    with zipfile.ZipFile(archive) as handle:
        names = handle.namelist()
        assert names == ["Dev-ipa-code/dsap.exe", "Dev-ipa-code/nested/data.txt"]
        assert handle.read("Dev-ipa-code/nested/data.txt") == b"data"


def test_inspect_portable_accepts_a_complete_archive(tmp_path: Path) -> None:
    archive = _write_zip(tmp_path / "portable.zip", _valid_portable_members())

    verification.inspect_portable(archive)


def test_inspect_portable_rejects_a_missing_executable(tmp_path: Path) -> None:
    members = _valid_portable_members()
    del members["Dev-ipa-code/dsap.exe"]
    archive = _write_zip(tmp_path / "portable.zip", members)

    with pytest.raises(verification.VerificationError, match="dsap.exe"):
        verification.inspect_portable(archive)


def test_inspect_portable_rejects_non_zip_paths(tmp_path: Path) -> None:
    archive = _write_zip(
        tmp_path / "portable.zip",
        {"Dev-ipa-code/dsap.exe": b"exe", "Dev-ipa-code/../escape.txt": b"escape"},
    )

    with pytest.raises(verification.VerificationError, match="Unsafe path"):
        verification.inspect_portable(archive)


def test_extract_portable_returns_the_application_directory(tmp_path: Path) -> None:
    archive = _write_zip(tmp_path / "portable.zip", _valid_portable_members())

    application = verification.extract_portable(archive, tmp_path / "extracted")

    assert application == tmp_path / "extracted" / "Dev-ipa-code"
    assert (application / "dsap.exe").read_bytes() == b"exe"


def test_verification_checksums_detect_corruption(tmp_path: Path) -> None:
    release = tmp_path / "release"
    release.mkdir()
    artifact = release / "demo.bin"
    artifact.write_bytes(b"artifact")
    import hashlib

    digest = hashlib.sha256(b"artifact").hexdigest()
    (release / "checksums.txt").write_text(f"{digest}  demo.bin\n", encoding="utf-8")

    verification.verify_checksums(release)

    artifact.write_bytes(b"corrupted")
    with pytest.raises(verification.VerificationError):
        verification.verify_checksums(release)


def test_path_contains_normalises_quotes_and_separators() -> None:
    entry = Path(r"C:\Tools\Dev ipa code")
    value = r'C:\Windows;"C:\Tools\Dev ipa code";C:\Other'

    assert verification._path_contains(value, entry)
    if os.name == "nt":
        assert verification._path_contains(value.upper(), entry)
    assert not verification._path_contains(r"C:\Windows;C:\Tools", entry)


def test_distribution_error_keeps_message_and_hint() -> None:
    error = distribution.DistributionError("failed", "install a tool")

    assert error.message == "failed"
    assert error.hint == "install a tool"
    assert str(error) == "failed"
