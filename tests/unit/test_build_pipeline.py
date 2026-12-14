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
        "environment",
        "sdk",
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


def test_build_compiles_objects_and_skips_link_without_linker(
    project_factory, adapter_factory, linker_factory, tmp_path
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
        linker_adapters=[linker_factory(executable=None)],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "compile-complete"
    assert report.errors == ()
    assert report.object_count == 2
    assert [result.status for result in report.compilations] == ["ok"]
    assert [stage.name for stage in report.stages] == [
        "environment",
        "sdk",
        "analyze",
        "detect",
        "resolve",
        "dispatch",
        "compile",
        "link",
    ]
    assert report.stages[-2].status == "ok"
    assert report.stages[-1].status == "warning"
    assert report.link_plan is not None
    assert report.link_plan.status == "blocked"
    assert report.link_result is None
    assert report.bundle_result is None
    assert any(item.code == "link.linker-missing" for item in report.diagnostics)


def test_build_links_assembles_and_packages_an_unsigned_ipa(
    project_factory, adapter_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": 'print("hello")\n'})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "ipa-complete"
    assert report.errors == ()
    assert report.link_plan is not None
    assert report.link_plan.status == "ready"
    assert report.link_result is not None
    assert report.link_result.succeeded
    assert report.bundle_plan is not None
    assert report.bundle_plan.status == "ready"
    assert report.bundle_result is not None
    assert report.bundle_result.succeeded
    assert report.ipa_plan is not None
    assert report.ipa_plan.status == "ready"
    assert report.ipa_result is not None
    assert report.ipa_result.succeeded
    assert report.ipa_result.validation is not None
    assert report.ipa_result.validation.valid
    assert [stage.name for stage in report.stages] == [
        "environment",
        "sdk",
        "analyze",
        "detect",
        "resolve",
        "dispatch",
        "compile",
        "link",
        "bundle",
        "package",
        "validate",
    ]
    assert [stage.status for stage in report.stages][-3:] == ["ok", "ok", "ok"]

    bundle_path = report.bundle_result.bundle_path
    assert bundle_path is not None
    assert (bundle_path / "Info.plist").is_file()
    assert (bundle_path / "PkgInfo").is_file()
    assert (bundle_path / report.bundle_plan.executable_name).is_file()
    assert report.bundle_result.resource_count == 0

    ipa_path = report.ipa_result.ipa_path
    assert ipa_path is not None
    assert ipa_path.is_file()
    assert ipa_path.parent == project.root / "dist"

    decoded = json.loads(json.dumps(report.to_dict()))
    assert decoded["summary"]["linked"] == 1
    assert decoded["summary"]["app_bundle"] == 1
    assert decoded["summary"]["ipa"] == 1
    assert decoded["link_plan"]["status"] == "ready"
    assert decoded["link_result"]["status"] == "ok"
    assert decoded["bundle_plan"]["status"] == "ready"
    assert decoded["bundle_result"]["status"] == "ok"
    assert decoded["ipa_plan"]["status"] == "ready"
    assert decoded["ipa_result"]["status"] == "ok"
    assert decoded["ipa_result"]["validation"]["status"] == "valid"
    assert decoded["ipa_result"]["validation"]["signature_verified"] is False


def test_build_reports_packaging_failure(
    project_factory, adapter_factory, linker_factory, tmp_path, monkeypatch
) -> None:
    from dsap.build.models import BuildDiagnostic
    from dsap.packager.models import IpaResult

    project = project_factory(sources={"Sources/main.swift": 'print("hello")\n'})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )

    def fail_package(self, plan):
        return IpaResult(
            status="failed",
            diagnostics=(
                BuildDiagnostic(
                    severity="error",
                    code="ipa.synthetic",
                    message="synthetic packaging failure",
                    stage="package",
                ),
            ),
            error="synthetic packaging failure",
        )

    monkeypatch.setattr("dsap.packager.builder.IpaPackager.package", fail_package)

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "blocked"
    assert report.bundle_result is not None and report.bundle_result.succeeded
    assert report.ipa_result is not None and not report.ipa_result.succeeded
    assert [stage.name for stage in report.stages][-2:] == ["package", "validate"]
    assert [stage.status for stage in report.stages][-2:] == ["error", "skipped"]
    assert any(item.code == "ipa.packaging-failed" for item in report.errors)


def test_build_reports_link_failure(
    project_factory, adapter_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory(exit_code=7)],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "blocked"
    assert report.link_result is not None
    assert report.link_result.status == "failed"
    assert report.link_result.returncode == 7
    assert report.bundle_result is None
    assert [stage.name for stage in report.stages][-1] == "link"
    assert report.stages[-1].status == "error"
    assert any(item.code == "link.failed" for item in report.errors)


def test_build_rejects_linker_success_without_valid_macho(
    project_factory, adapter_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory(output_bytes=b"not a mach-o file")],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "blocked"
    assert report.link_result is not None
    assert report.link_result.status == "failed"
    assert "arm64 Mach-O" in (report.link_result.error or "")
    assert report.bundle_result is None
    assert any(item.code == "link.failed" for item in report.errors)


def test_build_blocks_on_bundle_preflight_error(
    project_factory, adapter_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(
        sources={"Sources/main.swift": ""},
        resources=False,
    )
    (project.root / "Resources").mkdir()
    (project.root / "Resources" / "Info.plist").write_text("conflict", encoding="utf-8")
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "blocked"
    assert report.compilations == ()
    assert any(item.code == "bundle.resource-reserved-name" for item in report.errors)
    assert report.stages[-1].name == "compile"
    assert report.stages[-1].status == "skipped"


def test_rust_objects_stop_before_linking(project_factory, adapter_factory, tmp_path) -> None:
    project = project_factory(
        sources={"Sources/main.rs": "fn main() {}\\n"},
        languages=["rust"],
    )
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("rust", "rust", "C:/fake/rustc.exe")],
        linker_adapters=[],
        sdk_status=_sdk(tmp_path),
    )

    report = pipeline.run(analyze_only=False)

    assert report.outcome == "compile-complete"
    assert report.errors == ()
    assert report.link_result is None
    assert report.stages[-1].name == "link"
    assert report.stages[-1].status == "warning"
    assert any(item.code == "link.rust-unsupported" for item in report.diagnostics)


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


def test_pipeline_emits_progress_events(
    project_factory, adapter_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})
    events = []
    pipeline = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory()],
        sdk_status=_sdk(tmp_path),
        event_sink=events.append,
    )

    report = pipeline.run(analyze_only=False)

    assert events[0].kind == "start"
    assert "Starting build" in events[0].message
    assert events[-1].kind == "finish"
    assert report.outcome in events[-1].message
    stage_events = [event.stage for event in events if event.kind == "stage"]
    assert stage_events
    assert [stage.name for stage in stage_events if stage is not None] == [
        stage.name for stage in report.stages
    ]
    diagnostic_events = [event.diagnostic for event in events if event.kind == "diagnostic"]
    assert diagnostic_events == list(report.diagnostics)
    assert any(event.kind == "status" for event in events)


def test_pipeline_emits_skipped_compile_event_in_analysis_mode(
    project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    events = []
    report = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift")],
        sdk_status=MISSING_SDK,
        event_sink=events.append,
    ).run(analyze_only=True)

    compile_events = [
        event.stage
        for event in events
        if event.kind == "stage" and event.stage is not None and event.stage.name == "compile"
    ]
    assert len(compile_events) == 1
    assert compile_events[0].status == "skipped"
    assert report.mode == "analyze"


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
    project_factory, adapter_factory, linker_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    report = BuildPipeline(
        project,
        adapters=[adapter_factory("swift", "swift", "C:/fake/swiftc.exe")],
        linker_adapters=[linker_factory(executable=None)],
        sdk_status=_sdk(tmp_path),
    ).run(analyze_only=False)

    decoded = json.loads(json.dumps(report.to_dict()))

    assert decoded["outcome"] == "compile-complete"
    assert decoded["summary"]["objects"] == 1
    assert decoded["compilation"][0]["status"] == "ok"
    assert decoded["stages"][-1]["name"] == "link"
    assert decoded["link_plan"]["status"] == "blocked"
    assert decoded["link_result"] is None
    assert decoded["bundle_plan"]["status"] == "planned"
