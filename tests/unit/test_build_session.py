from __future__ import annotations

from pathlib import Path

import pytest
from dsap.build import BuildRequest, run_build
from dsap.core.errors import ProjectNotFoundError
from dsap.sdk import AppleToolchainStatus

MISSING_SDK = AppleToolchainStatus(
    xcrun=None,
    xcodebuild=None,
    codesign=None,
    sdkroot=None,
    developer_dir=None,
)


def test_run_build_loads_the_project_and_forwards_events(project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    events = []

    report = run_build(
        BuildRequest(
            project_root=project.root,
            analyze_only=True,
            adapters=(adapter_factory("swift", "swift"),),
            sdk_status=MISSING_SDK,
        ),
        on_event=events.append,
    )

    assert report.mode == "analyze"
    assert report.outcome == "analysis-complete"
    assert report.analysis.sources[0].relative_path == Path("Sources") / "main.swift"
    assert events[0].kind == "start"
    assert events[-1].kind == "finish"


def test_run_build_applies_target_and_configuration_overrides(
    project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})

    report = run_build(
        BuildRequest(
            project_root=project.root,
            analyze_only=True,
            target="ios18.2",
            configuration="debug",
            adapters=(adapter_factory("swift", "swift"),),
            sdk_status=MISSING_SDK,
        )
    )

    assert report.analysis.target.version == "18.2"
    assert report.analysis.configuration == "debug"


def test_run_build_requires_a_project(tmp_path: Path) -> None:
    with pytest.raises(ProjectNotFoundError):
        run_build(BuildRequest(project_root=tmp_path))
