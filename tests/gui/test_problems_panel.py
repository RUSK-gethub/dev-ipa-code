from __future__ import annotations

import threading
from dataclasses import replace

import pytest

pytest.importorskip("PySide6")

from dsap.build import BuildRequest, BuildRun, run_build  # noqa: E402
from dsap.core.errors import DsapError  # noqa: E402
from dsap.sdk import AppleToolchainStatus  # noqa: E402
from ide.widgets.problems_panel import ProblemsPanel  # noqa: E402

MISSING_SDK = AppleToolchainStatus(
    xcrun=None,
    xcodebuild=None,
    codesign=None,
    sdkroot=None,
    developer_dir=None,
)


def _runner(adapter, *, error: str | None = None):
    def run(request: BuildRequest, *, on_event=None):
        if error is not None:
            raise DsapError(error, hint="Check the Build Log.")
        return run_build(
            replace(request, adapters=(adapter,), sdk_status=MISSING_SDK),
            on_event=on_event,
        )

    return run


def _wait_for_panel(panel: ProblemsPanel, qapp) -> None:
    worker = panel._worker
    if worker is not None:
        assert worker.wait(10_000)
    for _ in range(5):
        qapp.processEvents()


def test_problems_panel_shows_missing_source_error(qapp, project_factory) -> None:
    project = project_factory()
    panel = ProblemsPanel()
    try:
        panel.set_project(project)

        assert len(panel.diagnostics) == 1
        assert panel.diagnostics[0].code == "build.no-sources"
        assert panel.tree.topLevelItemCount() == 1
        assert "1 error(s)" in panel.status_label.text()

        item = panel.tree.topLevelItem(0)
        panel.tree.setCurrentItem(item)
        assert "No supported source files" in panel.detail_label.text()
        assert "Stage: analyze" in panel.detail_label.text()
    finally:
        panel.deleteLater()


def test_problems_panel_reports_clean_analysis(qapp, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    panel = ProblemsPanel()
    try:
        panel.set_project(project)

        assert panel.diagnostics == ()
        assert panel.tree.topLevelItemCount() == 0
        assert "No problems found" in panel.status_label.text()
        assert "1 source file(s)" in panel.status_label.text()
    finally:
        panel.deleteLater()


def test_problems_panel_without_project_is_disabled(qapp) -> None:
    panel = ProblemsPanel()
    try:
        panel.set_project(None)
        assert panel.refresh_button.isEnabled() is False
        assert "Open a project" in panel.status_label.text()
    finally:
        panel.deleteLater()


def test_problems_panel_runs_analysis_and_streams_events(
    qapp, project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    panel = ProblemsPanel(build_runner=_runner(adapter_factory("swift", "swift")))
    logs: list[str] = []
    finished: list[BuildRun] = []
    panel.build_log.connect(logs.append)
    panel.build_finished.connect(finished.append)
    try:
        panel.set_project(project)
        assert panel.start_analysis() is True
        assert panel.is_running is True
        assert panel.analyze_button.isEnabled() is False
        assert panel.build_button.isEnabled() is False

        _wait_for_panel(panel, qapp)

        assert panel.is_running is False
        assert panel.analyze_button.isEnabled() is True
        assert len(finished) == 1
        assert finished[0].mode == "analyze"
        assert any("Starting build analysis" in line for line in logs)
        assert any("finish" in line.lower() or "outcome" in line for line in logs)
        assert "Analysis complete" in panel.build_status.text()
        assert panel.diagnostics
        assert all(item.severity == "warning" for item in panel.diagnostics)
    finally:
        _wait_for_panel(panel, qapp)
        panel.deleteLater()


def test_problems_panel_build_reports_blocked_dependencies(
    qapp, project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    panel = ProblemsPanel(
        build_runner=_runner(adapter_factory("swift", "swift", "C:/fake/swiftc.exe"))
    )
    logs: list[str] = []
    finished: list[BuildRun] = []
    panel.build_log.connect(logs.append)
    panel.build_finished.connect(finished.append)
    try:
        panel.set_project(project)
        assert panel.start_build() is True

        _wait_for_panel(panel, qapp)

        assert len(finished) == 1
        assert finished[0].outcome == "blocked"
        assert len(panel.diagnostics) == panel.tree.topLevelItemCount()
        assert any(item.code == "build.dependencies-blocked" for item in panel.diagnostics)
        assert "Build blocked" in panel.build_status.text()
        assert any("[SKIPPED] compile" in line for line in logs)
        assert any("build.dependencies-blocked" in line for line in logs)
    finally:
        _wait_for_panel(panel, qapp)
        panel.deleteLater()


def test_problems_panel_reports_worker_failure(qapp, project_factory, adapter_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    panel = ProblemsPanel(
        build_runner=_runner(
            adapter_factory("swift", "swift", "C:/fake/swiftc.exe"),
            error="synthetic build failure",
        )
    )
    logs: list[str] = []
    finished: list[BuildRun] = []
    panel.build_log.connect(logs.append)
    panel.build_finished.connect(finished.append)
    try:
        panel.set_project(project)
        assert panel.start_build() is True

        _wait_for_panel(panel, qapp)

        text = "".join(logs)
        assert "ERROR: synthetic build failure" in text
        assert "Hint: Check the Build Log." in text
        assert "Build failed" in panel.build_status.text()
        assert finished == []
        assert panel.tree.topLevelItemCount() == 0
    finally:
        _wait_for_panel(panel, qapp)
        panel.deleteLater()


def test_problems_panel_rejects_a_second_concurrent_run(
    qapp, project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    adapter = adapter_factory("swift", "swift")
    release = threading.Event()
    started = threading.Event()

    def blocking_runner(request: BuildRequest, *, on_event=None):
        started.set()
        assert release.wait(10)
        return run_build(
            replace(request, adapters=(adapter,), sdk_status=MISSING_SDK),
            on_event=on_event,
        )

    panel = ProblemsPanel(build_runner=blocking_runner)
    messages: list[str] = []
    panel.status_message.connect(messages.append)
    try:
        panel.set_project(project)
        assert panel.start_build() is True
        assert started.wait(10)
        assert panel.is_running is True
        assert panel.start_build() is False
        assert messages[-1] == "A build is already running"

        release.set()
        _wait_for_panel(panel, qapp)
        assert panel.is_running is False
    finally:
        release.set()
        _wait_for_panel(panel, qapp)
        panel.deleteLater()
