from __future__ import annotations

from dsap.build import (
    CompilerDispatcher,
    analyze_project,
    detect_languages,
    resolve_dependencies,
    select_adapter,
)
from dsap.compilers import get_adapter
from dsap.sdk import AppleToolchainStatus


def _relative_sources(analysis) -> set[str]:
    return {source.relative_path.as_posix() for source in analysis.sources}


def test_discover_sources_and_exclusions(project_factory) -> None:
    project = project_factory(
        sources={
            "App.swift": "print(1)",
            "Sources/main.swift": "print(2)",
            "Sources/Bridge.m": "int bridge(void) { return 0; }",
            "Sources/Helper.cpp": "int helper() { return 0; }",
            "Sources/lib.rs": "pub fn lib() {}",
            "Sources/Program.cs": "class Program {}",
            "Sources/bridge.h": "int bridge(void);",
            "Resources/ignored.swift": "print(3)",
            "dist/ignored.swift": "print(4)",
            "build/ignored.c": "int ignored(void) { return 0; }",
            ".git/ignored.swift": "print(5)",
            ".hidden/ignored.swift": "print(6)",
            "node_modules/ignored.c": "int ignored(void) { return 0; }",
        }
    )

    analysis = analyze_project(project)

    assert _relative_sources(analysis) == {
        "App.swift",
        "Sources/main.swift",
        "Sources/Bridge.m",
        "Sources/Helper.cpp",
        "Sources/lib.rs",
        "Sources/Program.cs",
    }
    assert [header.relative_path.as_posix() for header in analysis.headers] == ["Sources/bridge.h"]
    assert not [item for item in analysis.diagnostics if item.code == "build.no-sources"]


def test_no_sources_is_an_error(project_factory) -> None:
    project = project_factory(sources={"README.md": "no code"})
    analysis = analyze_project(project)

    assert analysis.sources == ()
    assert any(
        item.code == "build.no-sources" and item.severity == "error"
        for item in analysis.diagnostics
    )


def test_reparse_point_sources_are_skipped(project_factory, monkeypatch) -> None:
    project = project_factory(
        sources={
            "Sources/main.swift": "print(1)",
            "Sources/link.swift": "print(2)",
        }
    )

    def fake_reparse(path) -> bool:
        return path.name == "link.swift"

    monkeypatch.setattr("dsap.build.analyzer.is_reparse_point", fake_reparse)
    analysis = analyze_project(project)

    assert _relative_sources(analysis) == {"Sources/main.swift"}
    assert any(item.code == "build.source-link-skipped" for item in analysis.diagnostics)


def test_analysis_applies_target_and_configuration_override(project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(
        project,
        target_override="ios18.2",
        configuration_override="debug",
    )

    assert analysis.target.version == "18.2"
    assert analysis.configuration == "debug"


def test_detects_languages_and_selects_adapters(project_factory, adapter_factory) -> None:
    project = project_factory(
        languages=["swift", "c", "cpp", "objc", "rust"],
        sources={
            "Sources/main.swift": "",
            "Sources/main.c": "",
            "Sources/main.cpp": "",
            "Sources/main.m": "",
            "Sources/main.rs": "",
        },
    )
    analysis = analyze_project(project)
    adapters = [
        adapter_factory("swift", "swift", "C:/fake/swiftc.exe"),
        adapter_factory("c", "c", "C:/fake/clang.exe"),
        adapter_factory("cpp", "cpp", None),
        adapter_factory("objc", "objc", "C:/fake/clang.exe"),
        adapter_factory("rust", "rust", None),
    ]

    detection = detect_languages(analysis, adapters)

    assert [usage.language for usage in detection.languages] == [
        "swift",
        "c",
        "cpp",
        "objc",
        "rust",
    ]
    assert all(usage.enabled for usage in detection.languages)
    assert [usage.detected for usage in detection.languages] == [
        True,
        True,
        False,
        True,
        False,
    ]
    assert not detection.diagnostics


def test_language_not_enabled_is_strict_error(project_factory, adapter_factory) -> None:
    project = project_factory(
        languages=["c"],
        sources={"Sources/main.swift": ""},
        strict=True,
    )
    analysis = analyze_project(project)
    detection = detect_languages(analysis, [adapter_factory("swift", "swift")])

    assert detection.diagnostics
    assert detection.diagnostics[0].code == "build.language-not-enabled"
    assert detection.diagnostics[0].severity == "error"


def test_language_not_enabled_is_warning_when_not_strict(project_factory, adapter_factory) -> None:
    project = project_factory(
        languages=["c"],
        sources={"Sources/main.swift": ""},
        strict=False,
    )
    analysis = analyze_project(project)
    detection = detect_languages(analysis, [adapter_factory("swift", "swift")])

    assert detection.diagnostics[0].code == "build.language-not-enabled"
    assert detection.diagnostics[0].severity == "warning"


def test_unsupported_language_is_an_error(project_factory) -> None:
    project = project_factory(
        languages=["csharp"],
        sources={"Sources/Program.cs": ""},
    )
    analysis = analyze_project(project)
    detection = detect_languages(analysis, [])

    assert detection.languages[0].adapter_id is None
    assert detection.diagnostics[0].code == "build.language-unsupported"
    assert detection.diagnostics[0].severity == "error"


def test_select_adapter_prefers_detected_executable(adapter_factory) -> None:
    missing = adapter_factory("missing", "swift")
    detected = adapter_factory("detected", "swift", "C:/fake/swiftc.exe")

    assert select_adapter([missing], "swift") is missing
    assert select_adapter([missing, detected], "swift") is detected
    assert select_adapter([], "swift") is None


def test_missing_compiler_and_apple_toolchain_are_blockers(
    project_factory, adapter_factory
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    detection = detect_languages(analysis, [adapter_factory("swift", "swift")])
    sdk = AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
    )

    dependencies = resolve_dependencies(
        analysis,
        detection,
        [adapter_factory("swift", "swift")],
        sdk_status=sdk,
    )

    blocker_keys = {check.key for check in dependencies.blockers}
    assert blocker_keys == {"compiler.swift", "apple.ios-sdk"}
    codes = {item.code for item in dependencies.diagnostics}
    assert "build.dependency-missing" in codes
    assert "build.apple-toolchain-missing" in codes


def test_detected_compiler_and_apple_toolchain_are_reported(
    project_factory, adapter_factory, tmp_path
) -> None:
    project = project_factory(sources={"Sources/main.swift": ""})
    analysis = analyze_project(project)
    adapter = adapter_factory("swift", "swift", "C:/fake/swiftc.exe")
    detection = detect_languages(analysis, [adapter])
    sdk_directory = tmp_path / "iPhoneOS17.0.sdk"
    sdk_directory.mkdir()
    sdk = AppleToolchainStatus(
        xcrun="C:/fake/xcrun.exe",
        xcodebuild="C:/fake/xcodebuild.exe",
        codesign="C:/fake/codesign.exe",
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(sdk_directory),
        sdk_version="17.0",
    )

    dependencies = resolve_dependencies(
        analysis,
        detection,
        [adapter],
        sdk_status=sdk,
    )

    assert not dependencies.blockers
    compiler = next(check for check in dependencies.checks if check.key == "compiler.swift")
    assert compiler.found is True
    assert compiler.version == "fake 1.0"
    sdk_check = next(check for check in dependencies.checks if check.key == "apple.ios-sdk")
    assert sdk_check.found is True
    codes = {item.code for item in dependencies.diagnostics}
    assert "build.apple-toolchain-unverified" in codes
    assert "build.ios-compatibility-unverified" in codes


def test_incompatible_compiler_driver_is_a_blocker(project_factory, tmp_path, monkeypatch) -> None:
    project = project_factory(sources={"Sources/main.c": ""})
    analysis = analyze_project(project)
    adapter = get_adapter("c")
    assert adapter is not None
    executable = tmp_path / "gcc.exe"
    monkeypatch.setattr(type(adapter), "executable_path", property(lambda self: executable))
    detection = detect_languages(analysis, [adapter])
    sdk_directory = tmp_path / "iPhoneOS17.0.sdk"
    sdk_directory.mkdir()
    sdk = AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(sdk_directory),
        sdk_version="17.0",
    )

    dependencies = resolve_dependencies(
        analysis,
        detection,
        [adapter],
        sdk_status=sdk,
    )
    dispatcher = CompilerDispatcher(
        analysis,
        detection,
        adapters=[adapter],
        sdk_status=sdk,
    )

    compiler = next(check for check in dependencies.checks if check.key == "compiler.c")
    assert compiler.found is False
    assert "not usable for iOS" in compiler.detail
    assert any(check.key == "compiler.c" for check in dependencies.blockers)
    assert any(
        item.code == "build.compiler-target-unsupported" for item in dependencies.diagnostics
    )
    assert dispatcher.plan()[0].status == "unsupported"


def test_sdk_older_than_target_is_an_error(project_factory, adapter_factory, tmp_path) -> None:
    project = project_factory(
        minimum_version="18.0",
        sources={"Sources/main.swift": ""},
    )
    analysis = analyze_project(project)
    adapter = adapter_factory("swift", "swift", "C:/fake/swiftc.exe")
    detection = detect_languages(analysis, [adapter])
    sdk_directory = tmp_path / "iPhoneOS17.0.sdk"
    sdk_directory.mkdir()
    sdk = AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(sdk_directory),
        sdk_version="17.0",
    )

    dependencies = resolve_dependencies(
        analysis,
        detection,
        [adapter],
        sdk_status=sdk,
    )

    assert any(
        item.code == "build.sdk-too-old" and item.severity == "error"
        for item in dependencies.diagnostics
    )


def test_missing_resource_directory_is_a_warning(project_factory) -> None:
    project = project_factory(
        sources={"Sources/main.swift": ""},
        resources=False,
    )
    analysis = analyze_project(project)
    detection = detect_languages(analysis, [])
    dependencies = resolve_dependencies(analysis, detection, [])

    check = next(check for check in dependencies.checks if check.key == "project.resources")
    assert check.found is False
    assert not check.required
    assert any(item.code == "build.resources-missing" for item in dependencies.diagnostics)


def test_dispatcher_plans_and_executes_ready_adapters(
    project_factory, adapter_factory, tmp_path
) -> None:
    project = project_factory(
        languages=["swift", "c", "csharp"],
        sources={
            "Sources/main.swift": "",
            "Sources/main.c": "",
            "Sources/Program.cs": "",
        },
    )
    analysis = analyze_project(project)
    adapters = [
        adapter_factory("swift", "swift", "C:/fake/swiftc.exe"),
        adapter_factory("c", "c"),
    ]
    detection = detect_languages(analysis, adapters)
    sdk_directory = tmp_path / "iPhoneOS17.0.sdk"
    sdk_directory.mkdir()
    sdk = AppleToolchainStatus(
        xcrun=None,
        xcodebuild=None,
        codesign=None,
        sdkroot=None,
        developer_dir=None,
        sdk_path=str(sdk_directory),
        sdk_version="17.0",
    )
    dispatcher = CompilerDispatcher(
        analysis,
        detection,
        adapters=adapters,
        sdk_status=sdk,
    )
    plans = dispatcher.plan()

    assert [plan.status for plan in plans] == ["ready", "missing-tool", "unsupported"]

    results = dispatcher.execute(plans)
    assert [result.status for result in results] == ["ok", "skipped", "skipped"]
    assert results[0].output_files
    assert results[0].target_triple == "arm64-apple-ios17.0"
    assert results[0].executable is not None
    assert results[0].executable.endswith("swiftc.exe")
