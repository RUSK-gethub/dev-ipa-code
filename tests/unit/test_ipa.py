from __future__ import annotations

import json
import plistlib
import stat
import zipfile
from pathlib import Path

import pytest
from dsap.build.analyzer import analyze_project
from dsap.build.models import BuildDiagnostic
from dsap.bundle import build_info_plist, serialise_info_plist
from dsap.compilers.toolchain import sanitize_identifier
from dsap.packager import IpaPackager
from dsap.validator import IpaValidationResult, validate_ipa

MACHO_ARM64 = bytes.fromhex("cffaedfe0c000001000000000200000000000000000000000000000000000000")


def _analysis(project_factory, *, name: str = "IpaDemo", **kwargs):
    return analyze_project(project_factory(name=name, sources={"Sources/main.swift": ""}, **kwargs))


def _bundle(
    project_factory,
    *,
    name: str = "IpaDemo",
    executable: bytes | None = MACHO_ARM64,
    include_plist: bool = True,
    include_pkginfo: bool = True,
    include_executable: bool = True,
):
    analysis = _analysis(project_factory, name=name)
    executable_name = sanitize_identifier(name)
    bundle = analysis.project.root / "build" / "app" / "release" / f"{executable_name}.app"
    bundle.mkdir(parents=True)
    if include_plist:
        payload = build_info_plist(
            analysis.project.config,
            analysis.target,
            executable_name=executable_name,
        )
        (bundle / "Info.plist").write_bytes(serialise_info_plist(payload))
    if include_pkginfo:
        (bundle / "PkgInfo").write_bytes(b"APPL????")
    if include_executable:
        (bundle / executable_name).write_bytes(executable or b"")
    resources = bundle / "Resources"
    resources.mkdir()
    (resources / "data.txt").write_text("hello", encoding="utf-8")
    return analysis, bundle


def _diagnostic_codes(diagnostics) -> list[str]:
    return [item.code for item in diagnostics]


def _plist(
    *,
    bundle_id: str = "com.example.demo",
    executable: str = "App",
    version: str = "0.1.0",
    minimum: str = "17.0",
) -> bytes:
    return plistlib.dumps(
        {
            "CFBundleIdentifier": bundle_id,
            "CFBundleExecutable": executable,
            "CFBundlePackageType": "APPL",
            "CFBundleInfoDictionaryVersion": "6.0",
            "CFBundleShortVersionString": version,
            "CFBundleVersion": version,
            "MinimumOSVersion": minimum,
            "LSRequiresIPhoneOS": True,
            "CFBundleSupportedPlatforms": ["iPhoneOS"],
            "UIRequiredDeviceCapabilities": ["arm64"],
            "UIDeviceFamily": [1, 2],
            "UISupportedInterfaceOrientations": ["UIInterfaceOrientationPortrait"],
            "UILaunchStoryboardName": "LaunchScreen",
            "CFBundleName": "Demo",
        }
    )


def _base_entries(*, executable: bytes = MACHO_ARM64) -> list[tuple[str, bytes]]:
    return [
        ("Payload/", b""),
        ("Payload/App.app/", b""),
        ("Payload/App.app/Info.plist", _plist()),
        ("Payload/App.app/PkgInfo", b"APPL????"),
        ("Payload/App.app/App", executable),
        ("Payload/App.app/Resources/data.txt", b"hello"),
    ]


def _write_ipa(
    path: Path,
    entries: list[tuple[str, bytes]],
    *,
    modes: dict[str, int] | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries:
            info = zipfile.ZipInfo(name)
            if modes and name in modes:
                info.external_attr = modes[name] << 16
            archive.writestr(info, data)
    return path


def test_packager_creates_structurally_valid_unsigned_ipa(project_factory) -> None:
    analysis, bundle = _bundle(project_factory)

    packager = IpaPackager(analysis)
    plan = packager.plan()
    assert plan.status == "ready", plan.diagnostics
    assert plan.output_path == analysis.project.root / "dist" / "IpaDemo.ipa"
    assert plan.executable_name == "IpaDemo"

    result = packager.package(plan)

    assert result.succeeded, result.diagnostics
    assert result.ipa_path == plan.output_path
    assert result.ipa_path.is_file()
    assert result.size > 0
    assert result.entry_count == 4
    assert result.sha256 is not None and len(result.sha256) == 64
    assert result.validation is not None
    assert result.validation.valid
    assert result.validation.signature_verified is False
    assert "ipa.unsigned" in _diagnostic_codes(result.diagnostics)
    assert "ipa.signature-unverified" in _diagnostic_codes(result.diagnostics)

    validation = validate_ipa(result.ipa_path)
    assert validation.valid
    assert validation.bundle_id == analysis.project.config.project.bundle_id
    assert validation.executable_name == "IpaDemo"

    with zipfile.ZipFile(result.ipa_path) as archive:
        names = archive.namelist()
        assert "Payload/IpaDemo.app/Info.plist" in names
        assert "Payload/IpaDemo.app/PkgInfo" in names
        assert "Payload/IpaDemo.app/IpaDemo" in names
        assert "Payload/IpaDemo.app/Resources/data.txt" in names
        executable_info = archive.getinfo("Payload/IpaDemo.app/IpaDemo")
        resource_info = archive.getinfo("Payload/IpaDemo.app/Resources/data.txt")
        assert stat.S_IMODE(executable_info.external_attr >> 16) == 0o755
        assert stat.S_IMODE(resource_info.external_attr >> 16) == 0o644
        assert executable_info.create_system == 3
        assert resource_info.create_system == 3


def test_packager_plan_blocks_missing_bundle(project_factory) -> None:
    analysis = _analysis(project_factory)
    packager = IpaPackager(analysis)

    plan = packager.plan()
    result = packager.package(plan)

    assert plan.status == "blocked"
    assert "ipa.bundle-missing" in _diagnostic_codes(plan.diagnostics)
    assert not result.succeeded
    assert result.ipa_path is None
    assert not plan.output_path.exists()


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"include_plist": False}, "ipa.info-plist-missing"),
        ({"include_pkginfo": False}, "ipa.pkginfo-missing"),
        ({"include_executable": False}, "ipa.executable-missing"),
        ({"executable": b""}, "ipa.executable-empty"),
    ],
)
def test_packager_plan_blocks_incomplete_bundle(
    project_factory, kwargs: dict[str, object], code: str
) -> None:
    analysis, _ = _bundle(project_factory, **kwargs)

    plan = IpaPackager(analysis).plan()

    assert plan.status == "blocked"
    assert code in _diagnostic_codes(plan.diagnostics)


def test_packager_plan_blocks_metadata_mismatch(project_factory) -> None:
    analysis, bundle = _bundle(project_factory)
    payload = plistlib.loads((bundle / "Info.plist").read_bytes())
    payload["CFBundleExecutable"] = "OtherApp"
    (bundle / "Info.plist").write_bytes(plistlib.dumps(payload))

    plan = IpaPackager(analysis).plan()

    assert plan.status == "blocked"
    assert "bundle.plist-executable" in _diagnostic_codes(plan.diagnostics)


def test_packager_replaces_an_existing_ipa(project_factory) -> None:
    analysis, _ = _bundle(project_factory)
    output = analysis.project.root / "dist" / "IpaDemo.ipa"
    output.parent.mkdir()
    output.write_bytes(b"old artifact")

    packager = IpaPackager(analysis)
    plan = packager.plan()
    result = packager.package(plan)

    assert result.succeeded, result.diagnostics
    assert output.read_bytes().startswith(b"PK")
    assert validate_ipa(output).valid


def test_packager_blocks_when_output_directory_is_a_file(project_factory) -> None:
    analysis, _ = _bundle(project_factory)
    (analysis.project.root / "dist").write_bytes(b"not a directory")

    plan = IpaPackager(analysis).plan()

    assert plan.status == "blocked"
    assert "ipa.output-not-directory" in _diagnostic_codes(plan.diagnostics)


def test_packager_rejects_bundle_outside_the_project(project_factory, tmp_path) -> None:
    analysis, _ = _bundle(project_factory)
    outside = tmp_path / "Outside.app"
    outside.mkdir()

    plan = IpaPackager(analysis).plan(outside)

    assert plan.status == "blocked"
    assert "ipa.bundle-outside-project" in _diagnostic_codes(plan.diagnostics)


def test_packager_removes_ipa_when_validation_fails(project_factory, monkeypatch) -> None:
    analysis, _ = _bundle(project_factory)
    packager = IpaPackager(analysis)
    plan = packager.plan()
    invalid = IpaValidationResult(
        status="invalid",
        path=plan.output_path,
        diagnostics=(
            BuildDiagnostic(
                severity="error",
                code="ipa.synthetic",
                message="synthetic validation failure",
                stage="validate",
            ),
        ),
    )
    monkeypatch.setattr("dsap.packager.builder.validate_ipa", lambda *args, **kwargs: invalid)

    result = packager.package(plan)

    assert not result.succeeded
    assert result.ipa_path is None
    assert not plan.output_path.exists()
    assert "ipa.validation-failed" in _diagnostic_codes(result.diagnostics)


def test_packager_cleans_up_temporary_file_on_replace_failure(project_factory, monkeypatch) -> None:
    analysis, _ = _bundle(project_factory)
    packager = IpaPackager(analysis)
    plan = packager.plan()

    def fail_replace(*args, **kwargs):
        raise OSError("synthetic replace failure")

    monkeypatch.setattr("dsap.packager.builder.os.replace", fail_replace)

    result = packager.package(plan)

    assert not result.succeeded
    assert "ipa.package-failed" in _diagnostic_codes(result.diagnostics)
    assert list(plan.output_path.parent.glob("*.ipa.tmp")) == []


def test_validator_rejects_missing_file(tmp_path: Path) -> None:
    result = validate_ipa(tmp_path / "missing.ipa")

    assert not result.valid
    assert "ipa.missing" in _diagnostic_codes(result.diagnostics)
    assert result.sha256 is None


def test_validator_rejects_non_zip_file(tmp_path: Path) -> None:
    path = tmp_path / "broken.ipa"
    path.write_text("not a zip", encoding="utf-8")

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.not-zip" in _diagnostic_codes(result.diagnostics)
    assert result.sha256 is not None


def test_validator_rejects_empty_archive(tmp_path: Path) -> None:
    path = tmp_path / "empty.ipa"
    with zipfile.ZipFile(path, "w"):
        pass

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.empty" in _diagnostic_codes(result.diagnostics)


def test_validator_accepts_directory_entries(tmp_path: Path) -> None:
    path = _write_ipa(tmp_path / "valid.ipa", _base_entries())

    result = validate_ipa(path)

    assert result.valid, result.diagnostics
    assert result.app_name == "App.app"
    assert result.executable_name == "App"
    assert result.entry_count == 4


def test_validator_rejects_unsafe_path(tmp_path: Path) -> None:
    path = _write_ipa(tmp_path / "unsafe.ipa", [*_base_entries(), ("../evil.txt", b"x")])

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.unsafe-path" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_duplicate_case_insensitive_entry(tmp_path: Path) -> None:
    with pytest.warns(UserWarning, match="Duplicate name"):
        path = _write_ipa(
            tmp_path / "duplicate.ipa",
            [
                *_base_entries(),
                ("Payload/App.app/Resources/Data.txt", b"first"),
                ("Payload/App.app/Resources/data.txt", b"second"),
            ],
        )

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.duplicate-entry" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_multiple_apps(tmp_path: Path) -> None:
    path = _write_ipa(
        tmp_path / "multiple.ipa",
        [
            *_base_entries(),
            ("Payload/Other.app/Info.plist", _plist(executable="Other")),
            ("Payload/Other.app/PkgInfo", b"APPL????"),
            ("Payload/Other.app/Other", MACHO_ARM64),
        ],
    )

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.multiple-apps" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_entry_outside_payload(tmp_path: Path) -> None:
    path = _write_ipa(tmp_path / "outside.ipa", [*_base_entries(), ("Other/file.txt", b"x")])

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.unexpected-path" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_missing_info_plist(tmp_path: Path) -> None:
    entries = [item for item in _base_entries() if item[0] != "Payload/App.app/Info.plist"]
    path = _write_ipa(tmp_path / "no-plist.ipa", entries)

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.info-plist-missing" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_invalid_info_plist(tmp_path: Path) -> None:
    entries = [
        (name, b"<plist><dict>" if name == "Payload/App.app/Info.plist" else data)
        for name, data in _base_entries()
    ]
    path = _write_ipa(tmp_path / "bad-plist.ipa", entries)

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.info-plist-invalid" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_invalid_pkginfo(tmp_path: Path) -> None:
    entries = [
        (name, b"APPL" if name == "Payload/App.app/PkgInfo" else data)
        for name, data in _base_entries()
    ]
    path = _write_ipa(tmp_path / "bad-pkginfo.ipa", entries)

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.pkginfo-invalid" in _diagnostic_codes(result.diagnostics)


def test_validator_rejects_missing_and_empty_executable(tmp_path: Path) -> None:
    missing = _write_ipa(
        tmp_path / "missing-executable.ipa",
        [item for item in _base_entries() if item[0] != "Payload/App.app/App"],
    )
    empty = _write_ipa(
        tmp_path / "empty-executable.ipa",
        [(name, b"" if name == "Payload/App.app/App" else data) for name, data in _base_entries()],
    )

    missing_result = validate_ipa(missing)
    empty_result = validate_ipa(empty)

    assert "ipa.executable-missing" in _diagnostic_codes(missing_result.diagnostics)
    assert "ipa.executable-empty" in _diagnostic_codes(empty_result.diagnostics)


def test_validator_rejects_symlink_entry(tmp_path: Path) -> None:
    path = _write_ipa(
        tmp_path / "symlink.ipa",
        [*_base_entries(), ("Payload/App.app/link", b"target")],
        modes={"Payload/App.app/link": stat.S_IFLNK | 0o777},
    )

    result = validate_ipa(path)

    assert not result.valid
    assert "ipa.symlink-entry" in _diagnostic_codes(result.diagnostics)


def test_validator_reports_expected_metadata_mismatch(tmp_path: Path) -> None:
    path = _write_ipa(tmp_path / "mismatch.ipa", _base_entries())

    result = validate_ipa(
        path,
        expected_bundle_id="com.example.other",
        expected_executable="Other",
        expected_version="9.9.9",
        expected_minimum_version="18.0",
    )

    codes = _diagnostic_codes(result.diagnostics)
    assert not result.valid
    assert "bundle.plist-bundle-id" in codes
    assert "bundle.plist-executable" in codes
    assert "bundle.plist-version" in codes
    assert "bundle.plist-minimum-version" in codes


def test_validator_result_is_json_serializable(tmp_path: Path) -> None:
    path = _write_ipa(tmp_path / "valid.ipa", _base_entries())

    payload = json.loads(json.dumps(validate_ipa(path).to_dict()))

    assert payload["status"] == "valid"
    assert payload["signature_verified"] is False
    assert payload["sha256"] is not None
    assert isinstance(payload["diagnostics"], list)
