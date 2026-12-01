from __future__ import annotations

import json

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


def test_build_pipeline_stops_at_not_implemented(project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        sdk_status=MISSING_SDK,
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "not-implemented"
    assert report.errors == ()
    assert report.stages[-1].status == "not-implemented"
    assert any(item.code == "build.execution-not-implemented" for item in report.diagnostics)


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
