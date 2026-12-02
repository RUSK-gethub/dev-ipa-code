from __future__ import annotations

import json
from pathlib import Path

import pytest
from dsap.build import BuildPipeline
from dsap.core.errors import ConfigError
from dsap.sdk import AppleToolchainStatus

MISSING_SDK = AppleToolchainStatus(
    xcrun=None,
    xcodebuild=None,
    codesign=None,
    sdkroot=None,
    developer_dir=None,
)


def _sdk(tmp_path: Path) -> AppleToolchainStatus:
    directory = tmp_path / "iPhoneOS17.0.sdk"
    directory.mkdir(exist_ok=True)
    return AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(directory),
        sdk_version="17.0",
    )


def test_analyze_pipeline_completes_with_toolchain_blockers(
    project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift")],
        sdk_status=MISSING_SDK,
    )

    report = pipeline.run(analyze_only=True)

    assert report.outcome == "analysis-complete"
    assert report.errors == ()
    assert len(report.blockers) == 2
    assert [stage.name for stage in report.stages] == [
        "analyze",
        "detect",
        "resolve",
        "dispatch",
        "compile",
    ]
    assert report.stages[-1].status == "skipped"
    assert report.mode == "analyze"
    assert report.compilations == ()


def test_analyze_mode_never_executes_a_compiler(project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[
            adapter_factory(
                "swift",
                "swift",
                "C:/fake/swiftc.exe",
                compile_error="must not run",
            )
        ],
        sdk_status=MISSING_SDK,
    )

    report = pipeline.run(analyze_only=True)

    assert report.outcome == "analysis-complete"
    assert report.compilations == ()
    assert not any(item.code == "build.compile-failed" for item in report.diagnostics)


def test_build_blocks_when_dependencies_are_missing(project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        sdk_status=MISSING_SDK,
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "blocked"
    assert report.stages[-1].status == "skipped"
    assert any(item.code == "build.dependencies-blocked" for item in report.errors)
    assert report.compilations == ()


def test_build_compiles_objects_and_stops_before_linking(
    project_factory, adapter_factory, tmp_path
) -> None:
    project = project_factory(
        sources={
            "Sources/main.swift": "",
            "Sources/Model.swift": "",
        }
    )
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "compile-complete"
    assert report.errors == ()
    assert report.object_count == 2
    assert [result.status for result in report.compilations] == ["ok"]
    assert [stage.name for stage in report.stages] == [
        "analyze",
        "detect",
        "resolve",
        "dispatch",
        "compile",
        "link",
    ]
    assert report.stages[-2].status == "ok"
    assert report.stages[-1].status == "not-implemented"
    assert any(item.code == "build.link-not-implemented" for item in report.diagnostics)


def test_compile_failure_blocks_the_build(project_factory, adapter_factory, tmp_path) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[
            adapter_factory(
                "swift",
                "swift",
                "C:/fake/swiftc.exe",
                compile_error="synthetic compile failure",
            )
        ],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "blocked"
    assert report.stages[-1].name == "compile"
    assert report.stages[-1].status == "error"
    assert any(item.code == "build.compile-failed" for item in report.errors)


def test_pipeline_without_sources_is_blocked(project_factory) -> None:
    project = project_factory(sources={"README.md": "nothing"})
    pipeline = BuildPipeline(project, adapters=[], sdk_status=MISSING_SDK)

    report = pipeline.run(analyze_only=True)

    assert report.outcome == "blocked"
    assert any(item.code == "build.no-sources" for item in report.errors)
    assert report.stages[-1].status == "skipped"


def test_pipeline_applies_target_override(project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        target_override="ios18.2",
        configuration_override="debug",
        adapters=[adapter_factory("swift", "swift")],
        sdk_status=MISSING_SDK,
    )

    report = pipeline.run(analyze_only=True)

    assert report.analysis.target.version == "18.2"
    assert report.analysis.configuration == "debug"


def test_pipeline_rejects_project_below_ios17(project_factory) -> None:
    project = project_factory(
        minimum_version="16.4",
        sources={"Sources/main.swift": ""},
    )
    pipeline = BuildPipeline(project, adapters=[], sdk_status=MISSING_SDK)

    with pytest.raises(ConfigError):
        pipeline.run(analyze_only=True)


def test_report_is_json_serializable(project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    report = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift")],
        sdk_status=MISSING_SDK,
    ).run(analyze_only=True)

    payload = report.to_dict()
    encoded = json.dumps(payload)
    decoded = json.loads(encoded)

    assert decoded["mode"] == "analyze"
    assert decoded["outcome"] == "analysis-complete"
    assert decoded["summary"]["blockers"] == 2
    assert decoded["sources"]["count"] == 1
    assert decoded["dispatch_plan"][0]["language"] == "swift"
    assert decoded["compilation"] == []


def test_build_report_contains_compilation_details(
    project_factory, adapter_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    report = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        sdk_status=_sdk(tmp_path),
    ).run(analyze_only=False)

    decoded = json.loads(json.dumps(report.to_dict()))

    assert decoded["outcome"] == "compile-complete"
    assert decoded["summary"]["objects"] == 1
    assert decoded["compilation"][0]["status"] == "ok"
    assert decoded["stages"][-1]["name"] == "link"
