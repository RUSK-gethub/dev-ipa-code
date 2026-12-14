from __future__ import annotations

import json
import plistlib
from pathlib import Path

import pytest
from dsap.build.analyzer import analyze_project
from dsap.bundle import (
    AppBundleBuilder,
    ResourceEntry,
    ResourcePlan,
    build_info_plist,
    bundle_version,
    copy_resources,
    load_info_plist,
    plan_resources,
    serialise_info_plist,
    validate_info_plist,
)
from dsap.core.errors import DsapError

MACHO_ARM64 = bytes.fromhex("cffaedfe0c000001000000000200000000000000000000000000000000000000")


def _analysis(project_factory, **kwargs):
    return analyze_project(project_factory(**kwargs))


def _valid_plist(project_factory):
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    payload = build_info_plist(
        analysis.project.config,
        analysis.target,
        executable_name="Demo",
    )
    return analysis, payload


def _diagnostic_codes(diagnostics) -> list[str]:
    return [item.code for item in diagnostics]


def test_build_info_plist_contains_required_keys(project_factory) -> None:
    analysis, payload = _valid_plist(project_factory)

    assert payload["CFBundleIdentifier"] == analysis.project.config.project.bundle_id
    assert payload["CFBundleExecutable"] == "Demo"
    assert payload["CFBundlePackageType"] == "APPL"
    assert payload["MinimumOSVersion"] == "17.0"
    assert payload["LSRequiresIPhoneOS"] is True
    assert payload["CFBundleSupportedPlatforms"] == ["iPhoneOS"]
    assert payload["UIRequiredDeviceCapabilities"] == ["arm64"]
    assert payload["UIDeviceFamily"] == [1, 2]
    assert payload["UILaunchStoryboardName"] == "LaunchScreen"

    decoded = plistlib.loads(serialise_info_plist(payload))
    assert decoded == payload

    diagnostics = validate_info_plist(
        payload,
        expected_bundle_id=analysis.project.config.project.bundle_id,
        expected_version=analysis.project.config.project.version,
        expected_minimum_version=analysis.target.version,
        expected_executable="Demo",
    )
    assert diagnostics == ()


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("0.1.0", "0.1.0"),
        ("1.2.3-beta", "1.2.3"),
        ("2.0.0+build.7", "2.0.0"),
        ("3.4", "3.4"),
        ("not-a-version", "1"),
    ],
)
def test_bundle_version_uses_numeric_prefix(version: str, expected: str) -> None:
    assert bundle_version(version) == expected


def test_info_plist_validation_reports_missing_key(project_factory) -> None:
    analysis, payload = _valid_plist(project_factory)
    del payload["CFBundleIdentifier"]

    diagnostics = validate_info_plist(
        payload,
        expected_bundle_id=analysis.project.config.project.bundle_id,
        expected_version=analysis.project.config.project.version,
        expected_minimum_version=analysis.target.version,
        expected_executable="Demo",
    )

    assert "bundle.plist-key-missing" in _diagnostic_codes(diagnostics)


@pytest.mark.parametrize(
    ("key", "value", "code"),
    [
        ("CFBundleIdentifier", "com.example.other", "bundle.plist-bundle-id"),
        ("CFBundleExecutable", "../Demo", "bundle.plist-executable"),
        ("CFBundlePackageType", "APPLX", "bundle.plist-package-type"),
        ("CFBundleInfoDictionaryVersion", "5.0", "bundle.plist-info-version"),
        ("CFBundleShortVersionString", "9.9.9", "bundle.plist-version"),
        ("CFBundleVersion", "build-seven", "bundle.plist-build-version"),
        ("MinimumOSVersion", "16.4", "bundle.plist-minimum-version"),
        ("LSRequiresIPhoneOS", False, "bundle.plist-requires-ios"),
        ("CFBundleSupportedPlatforms", ["MacOSX"], "bundle.plist-platforms"),
        ("UIRequiredDeviceCapabilities", ["x86_64"], "bundle.plist-capabilities"),
        ("UIDeviceFamily", [3], "bundle.plist-device-family"),
        ("UIDeviceFamily", [True], "bundle.plist-device-family"),
        ("UISupportedInterfaceOrientations", ["Sideways"], "bundle.plist-orientations"),
        ("CFBundleName", "   ", "bundle.plist-name"),
    ],
)
def test_info_plist_validation_rejects_invalid_values(
    project_factory, key: str, value: object, code: str
) -> None:
    analysis, payload = _valid_plist(project_factory)
    payload[key] = value

    diagnostics = validate_info_plist(
        payload,
        expected_bundle_id=analysis.project.config.project.bundle_id,
        expected_version=analysis.project.config.project.version,
        expected_minimum_version=analysis.target.version,
        expected_executable="Demo",
    )

    assert code in _diagnostic_codes(diagnostics)


def test_info_plist_validation_rejects_wrong_type(project_factory) -> None:
    analysis, payload = _valid_plist(project_factory)
    payload["CFBundleIdentifier"] = 42

    diagnostics = validate_info_plist(
        payload,
        expected_bundle_id=analysis.project.config.project.bundle_id,
        expected_version=analysis.project.config.project.version,
        expected_minimum_version=analysis.target.version,
        expected_executable="Demo",
    )

    assert "bundle.plist-key-type" in _diagnostic_codes(diagnostics)


def test_load_info_plist_rejects_malformed_file(tmp_path: Path) -> None:
    path = tmp_path / "Info.plist"
    path.write_text("not a plist", encoding="utf-8")

    with pytest.raises(DsapError):
        load_info_plist(path)


def test_plan_resources_inventories_files(project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    resources = project.root / "Resources"
    (resources / "Images").mkdir()
    (resources / "Images" / "icon.png").write_bytes(b"png")
    (resources / "data.json").write_text("{}", encoding="utf-8")
    (resources / ".gitkeep").write_text("", encoding="utf-8")
    (resources / ".DS_Store").write_text("", encoding="utf-8")

    plan = plan_resources(resources)

    assert plan.errors == ()
    assert plan.file_count == 2
    assert [entry.destination.as_posix() for entry in plan.entries] == [
        "data.json",
        "Images/icon.png",
    ]
    assert plan.total_size == 5


def test_plan_resources_missing_directory_warns(project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""}, resources=False)

    plan = plan_resources(project.root / "Resources")

    assert plan.entries == ()
    assert plan.source_directory is None
    assert [item.code for item in plan.diagnostics] == ["bundle.resources-missing"]
    assert plan.diagnostics[0].severity == "warning"


def test_plan_resources_rejects_generated_info_plist(project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    (project.root / "Resources" / "info.plist").write_text("{}", encoding="utf-8")

    plan = plan_resources(project.root / "Resources")

    assert plan.entries == ()
    assert [item.code for item in plan.diagnostics] == ["bundle.resource-reserved-name"]


def test_plan_resources_skips_reparse_points(project_factory, monkeypatch) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    resources = project.root / "Resources"
    (resources / "linked.bin").write_bytes(b"data")
    (resources / "linked-dir").mkdir()
    (resources / "linked-dir" / "nested.bin").write_bytes(b"data")
    monkeypatch.setattr(
        "dsap.bundle.resources.is_reparse_point",
        lambda path: path.name in {"linked.bin", "linked-dir"},
    )

    plan = plan_resources(resources)

    assert plan.entries == ()
    assert {item.code for item in plan.diagnostics} == {"bundle.resource-link-skipped"}


def test_copy_resources_copies_and_verifies(project_factory, tmp_path: Path) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    resources = project.root / "Resources"
    (resources / "data.bin").write_bytes(b"payload")
    plan = plan_resources(resources)
    bundle = tmp_path / "Demo.app"
    bundle.mkdir()

    diagnostics = copy_resources(plan, bundle)

    assert diagnostics == ()
    assert (bundle / "data.bin").read_bytes() == b"payload"


def test_copy_resources_rejects_destination_escape(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"data")
    plan = ResourcePlan(
        source_directory=tmp_path,
        entries=(
            ResourceEntry(
                source=source,
                destination=Path("..") / "escape.bin",
                size=4,
            ),
        ),
        diagnostics=(),
    )
    bundle = tmp_path / "Demo.app"
    bundle.mkdir()

    diagnostics = copy_resources(plan, bundle)

    assert [item.code for item in diagnostics] == ["bundle.resource-escape"]
    assert not (tmp_path / "escape.bin").exists()


def test_copy_resources_reports_size_mismatch(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"data")
    plan = ResourcePlan(
        source_directory=tmp_path,
        entries=(ResourceEntry(source=source, destination=Path("source.bin"), size=999),),
        diagnostics=(),
    )
    bundle = tmp_path / "Demo.app"
    bundle.mkdir()

    diagnostics = copy_resources(plan, bundle)

    assert [item.code for item in diagnostics] == ["bundle.resource-size-mismatch"]


def test_bundle_plan_without_executable_is_planned(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    builder = AppBundleBuilder(analysis)

    plan = builder.plan()

    assert plan.status == "planned"
    assert plan.errors == ()
    assert plan.executable_path is None
    assert plan.bundle_path.name.endswith(".app")
    assert plan.info_plist_path.name == "Info.plist"


def test_bundle_assemble_requires_executable(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    builder = AppBundleBuilder(analysis)
    plan = builder.plan()

    result = builder.assemble(plan)

    assert result.status == "failed"
    assert "linked executable is required" in (result.error or "")
    assert not plan.bundle_path.exists()


def test_bundle_assemble_creates_layout(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    resources = analysis.project.root / "Resources"
    (resources / "data.bin").write_bytes(b"payload")
    executable = analysis.project.root / "build" / "link" / "release" / "Demo"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(MACHO_ARM64)
    builder = AppBundleBuilder(analysis)
    plan = builder.plan(executable_path=executable)

    result = builder.assemble(plan)

    assert plan.status == "ready"
    assert result.status == "ok"
    assert result.bundle_path is not None
    bundle = result.bundle_path
    assert (bundle / "Info.plist").is_file()
    assert (bundle / "PkgInfo").read_bytes() == b"APPL????"
    assert (bundle / plan.executable_name).read_bytes() == MACHO_ARM64
    assert (bundle / "data.bin").read_bytes() == b"payload"
    assert result.resource_count == 1

    written = load_info_plist(bundle / "Info.plist")
    assert written["CFBundleIdentifier"] == analysis.project.config.project.bundle_id


def test_bundle_assemble_replaces_stale_bundle(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    executable = analysis.project.root / "build" / "link" / "release" / "Demo"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(MACHO_ARM64)
    builder = AppBundleBuilder(analysis)
    plan = builder.plan(executable_path=executable)
    plan.bundle_path.mkdir(parents=True)
    (plan.bundle_path / "stale.txt").write_text("old", encoding="utf-8")

    result = builder.assemble(plan)

    assert result.status == "ok"
    assert not (plan.bundle_path / "stale.txt").exists()


def test_bundle_plan_blocks_on_resource_info_plist(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    (analysis.project.root / "Resources" / "Info.plist").write_text("{}", encoding="utf-8")
    builder = AppBundleBuilder(analysis)

    plan = builder.plan()

    assert plan.status == "blocked"
    assert "bundle.resource-reserved-name" in _diagnostic_codes(plan.diagnostics)


def test_bundle_assemble_refuses_reparse_point(project_factory, monkeypatch) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    executable = analysis.project.root / "build" / "link" / "release" / "Demo"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(MACHO_ARM64)
    builder = AppBundleBuilder(analysis)
    plan = builder.plan(executable_path=executable)
    monkeypatch.setattr("dsap.bundle.builder.is_reparse_point", lambda path: True)

    result = builder.assemble(plan)

    assert result.status == "failed"
    assert "reparse point" in (result.error or "")


def test_bundle_assemble_detects_resource_change(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    resource = analysis.project.root / "Resources" / "data.bin"
    resource.write_bytes(b"before")
    executable = analysis.project.root / "build" / "link" / "release" / "Demo"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(MACHO_ARM64)
    builder = AppBundleBuilder(analysis)
    plan = builder.plan(executable_path=executable)
    resource.write_bytes(b"after-and-longer")

    result = builder.assemble(plan)

    assert result.status == "failed"
    assert "bundle.resource-size-mismatch" in _diagnostic_codes(result.diagnostics)


def test_bundle_plan_and_result_are_json_serializable(project_factory) -> None:
    analysis = _analysis(project_factory, sources={"Sources/main.swift": ""})
    executable = analysis.project.root / "build" / "link" / "release" / "Demo"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(MACHO_ARM64)
    builder = AppBundleBuilder(analysis)
    plan = builder.plan(executable_path=executable)
    result = builder.assemble(plan)

    decoded_plan = json.loads(json.dumps(plan.to_dict()))
    decoded_result = json.loads(json.dumps(result.to_dict()))

    assert decoded_plan["status"] == "ready"
    assert decoded_plan["info_plist"]["CFBundlePackageType"] == "APPL"
    assert decoded_result["status"] == "ok"
    assert decoded_result["resource_count"] == 0
