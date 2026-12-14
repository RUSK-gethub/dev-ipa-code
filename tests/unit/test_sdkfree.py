"""Tests for the SDK-free (generated TBD stub) build path."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from dsap.build import BuildPipeline
from dsap.build.analyzer import analyze_project
from dsap.bundle.builder import AppBundleBuilder
from dsap.bundle.info_plist import build_info_plist
from dsap.config import load_project
from dsap.linker.models import LinkContext
from dsap.linker.stub import StubLinkerAdapter
from dsap.sdk.llvm import LlvmToolchain, detect_llvm_toolchain
from dsap.sdk.stub import (
    launch_screen_storyboard,
    sample_main_source,
    write_stub_toolchain,
)


def test_stub_toolchain_writes_tbd_v4_arm64_ios_files(tmp_path: Path) -> None:
    stub = write_stub_toolchain(tmp_path / "stubs", ios_version="17.0")

    assert stub.include_directory == tmp_path / "stubs" / "include"
    assert (stub.include_directory / "Foundation" / "Foundation.h").is_file()
    assert (stub.include_directory / "UIKit" / "UIKit.h").is_file()
    assert len(stub.libraries) == 4
    for library in stub.libraries:
        text = library.read_text(encoding="utf-8")
        assert "tbd-version: 4" in text
        assert "targets: [ arm64-ios ]" in text
        assert "exports:" in text
    assert stub.clang_arguments == ("-I", str(stub.include_directory))


def test_stub_toolchain_is_idempotent(tmp_path: Path) -> None:
    first = write_stub_toolchain(tmp_path / "stubs", ios_version="17.0")
    before = {path: path.stat().st_mtime_ns for path in first.libraries}

    second = write_stub_toolchain(tmp_path / "stubs", ios_version="17.0")

    assert first.libraries == second.libraries
    assert {path: path.stat().st_mtime_ns for path in second.libraries} == before


def test_sample_source_and_launch_screen_are_usable() -> None:
    source = sample_main_source()
    assert "#import <UIKit/UIKit.h>" in source
    assert "int main(" in source
    assert "UIApplicationMain" in source

    storyboard = launch_screen_storyboard()
    assert 'launchScreen="YES"' in storyboard
    assert "launch-view-controller" in storyboard


def test_stub_linker_plan_uses_arch_platform_and_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = StubLinkerAdapter()
    stub = write_stub_toolchain(tmp_path / "stubs", ios_version="17.0")
    object_file = tmp_path / "main.o"
    object_file.write_bytes(b"object")
    output = tmp_path / "Demo"
    context = LinkContext(
        objects=(object_file,),
        output_path=output,
        target="17.0",
        target_triple="arm64-apple-ios17.0",
        configuration="release",
        sdk_path=None,
        project_root=tmp_path,
        project_name="Demo",
        executable_name="Demo",
        stub_mode=True,
        stub_libraries=stub.libraries,
    )

    monkeypatch.setattr(type(adapter), "executable_path", property(lambda self: None))
    from dsap.core.errors import DsapError

    with pytest.raises(DsapError, match="ld64.lld"):
        adapter.plan_invocation(context)

    monkeypatch.setattr(
        type(adapter), "executable_path", property(lambda self: Path("ld64.lld"))
    )
    invocation = adapter.plan_invocation(context)

    command = invocation.command
    assert command[0] == "ld64.lld"
    assert command[1:3] == ("-arch", "arm64")
    assert "-platform_version" in command
    assert "ios" in command
    assert "-e" in command
    assert "_main" in command
    for library in stub.libraries:
        assert str(library) in command


def test_generated_info_plist_references_launch_storyboard(project_factory) -> None:
    project = project_factory(sources={})
    analysis = analyze_project(project)
    payload = build_info_plist(
        analysis.project.config, analysis.target, executable_name="Demo"
    )

    assert payload["UILaunchStoryboardName"] == "LaunchScreen"
    assert "UILaunchScreen" not in payload


def _llvm_available() -> bool:
    llvm = detect_llvm_toolchain()
    return llvm.usable


@pytest.mark.skipif(not _llvm_available(), reason="clang and ld64.lld are not installed")
def test_sdk_free_build_produces_structurally_valid_ipa(tmp_path: Path) -> None:
    root = tmp_path / "Hello"
    root.mkdir()
    (root / "Sources").mkdir()
    (root / "Sources" / "main.m").write_text(sample_main_source(), encoding="utf-8")
    (root / "Resources").mkdir()
    (root / "dsap.toml").write_text(
        """\
[project]
name = "Hello"
bundle_id = "com.example.hello"
version = "0.1.0"

[target]
platform = "ios"
minimum_version = "17.0"

[build]
configuration = "release"
output = "dist"

[languages]
enabled = ["objc"]

[resources]
directory = "Resources"
""",
        encoding="utf-8",
    )
    project = load_project(root)

    report = BuildPipeline(project).run(analyze_only=False)

    assert report.outcome == "ipa-complete", [
        item.message for item in report.errors
    ]
    assert report.toolchain is not None
    assert report.toolchain.stub_mode is True
    assert report.ipa_result is not None and report.ipa_result.succeeded
    assert report.ipa_result.validation is not None
    assert report.ipa_result.validation.valid

    bundle_path = report.bundle_result.bundle_path
    assert (bundle_path / "LaunchScreen.storyboard").is_file()
    assert (bundle_path / "PkgInfo").read_bytes() == b"APPL????"

    logs = sorted((root / "build" / "logs").glob("build-*.json"))
    assert logs
    payload = json.loads(logs[-1].read_text(encoding="utf-8"))
    stages = [entry["name"] for entry in payload["entries"]]
    assert "environment" in stages
    assert "sdk" in stages
    assert "compile" in stages
    assert "link" in stages
    assert "validate" in stages
    link_entry = next(entry for entry in payload["entries"] if entry["name"] == "link")
    assert link_entry["returncode"] == 0
    assert link_entry["commands"]


def test_bundle_assembly_writes_launch_storyboard(project_factory) -> None:
    project = project_factory(
        sources={"Sources/main.swift": "print(1)\n"},
        resources=False,
    )

    analysis = analyze_project(project)
    executable = project.root / "Demo"
    executable.write_bytes(bytes.fromhex("cffaedfe0c0000010000000002000000"))
    builder = AppBundleBuilder(analysis)
    plan = builder.plan(executable_path=executable)
    assert plan.status == "ready", plan.diagnostics

    result = builder.assemble(plan)

    assert result.succeeded, result.diagnostics
    assert result.bundle_path is not None
    assert (result.bundle_path / "LaunchScreen.storyboard").is_file()
    assert (result.bundle_path / "PkgInfo").read_bytes() == b"APPL????"


def test_llvm_toolchain_reports_missing_tools(monkeypatch) -> None:
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    from dsap.sdk import llvm as llvm_module

    monkeypatch.setattr(llvm_module, "_candidate_directories", lambda: [])

    toolchain = detect_llvm_toolchain()

    assert isinstance(toolchain, LlvmToolchain)
    assert toolchain.usable is False
    assert "clang" in toolchain.detail
    assert "ld64.lld" in toolchain.detail
