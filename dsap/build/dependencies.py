"""Dependency Resolver: required tools, SDK entries, and project paths."""

from __future__ import annotations

from collections.abc import Sequence

from dsap.build.models import (
    BuildDiagnostic,
    DependencyCheck,
    LanguageDetection,
    ProjectAnalysis,
    ResolvedDependencies,
)
from dsap.compilers import CompilerAdapter
from dsap.sdk import AppleToolchainStatus, detect_apple_toolchain


def _compiler_checks(
    detection: LanguageDetection,
    adapters: Sequence[CompilerAdapter],
) -> tuple[list[DependencyCheck], list[BuildDiagnostic], bool]:
    adapter_by_id = {adapter.adapter_id: adapter for adapter in adapters}
    checks: list[DependencyCheck] = []
    diagnostics: list[BuildDiagnostic] = []
    any_detected = False

    for usage in detection.languages:
        if usage.adapter_id is None:
            continue
        adapter = adapter_by_id.get(usage.adapter_id)
        if adapter is None:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="build.adapter-missing",
                    message=(
                        f"Adapter '{usage.adapter_id}' was selected for "
                        f"{usage.language}, but it is not registered."
                    ),
                    hint="This is an internal inconsistency; report it as a bug.",
                    stage="resolve",
                )
            )
            continue

        executable = adapter.executable_path
        if executable is None:
            checks.append(
                DependencyCheck(
                    key=f"compiler.{usage.language}",
                    label=adapter.display_name,
                    kind="compiler",
                    required=True,
                    found=False,
                    detail=("not found (looked for: " + ", ".join(adapter.executable_names) + ")"),
                )
            )
            diagnostics.append(
                BuildDiagnostic(
                    severity="warning",
                    code="build.dependency-missing",
                    message=(f"{adapter.display_name} for {usage.language} was not found."),
                    hint=(
                        "Install a compatible toolchain and make sure it is on PATH. "
                        "Compiler presence alone does not prove iOS compatibility."
                    ),
                    stage="resolve",
                )
            )
            continue

        any_detected = True
        version = adapter.get_version()
        checks.append(
            DependencyCheck(
                key=f"compiler.{usage.language}",
                label=adapter.display_name,
                kind="compiler",
                required=True,
                found=True,
                detail=(
                    f"detected at {executable}" if version is None else f"{version} at {executable}"
                ),
                version=version,
            )
        )

    return checks, diagnostics, any_detected


def resolve_dependencies(
    analysis: ProjectAnalysis,
    detection: LanguageDetection,
    adapters: Sequence[CompilerAdapter],
    *,
    sdk_status: AppleToolchainStatus | None = None,
) -> ResolvedDependencies:
    """Resolve compiler, SDK, and project dependencies."""

    checks, diagnostics, any_compiler_detected = _compiler_checks(detection, adapters)

    apple = sdk_status if sdk_status is not None else detect_apple_toolchain()
    checks.append(
        DependencyCheck(
            key="apple.toolchain",
            label="Apple iOS toolchain",
            kind="sdk",
            required=True,
            found=apple.found,
            detail=apple.detail,
        )
    )
    if apple.found:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.apple-toolchain-unverified",
                message="Apple toolchain entries were found, but build readiness is unverified.",
                hint=(
                    "SDK version, linker compatibility, signing identities, "
                    "provisioning profiles, and device install are not validated in v0.2.0."
                ),
                stage="resolve",
            )
        )
    else:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.apple-toolchain-missing",
                message="Apple iOS SDK / toolchain was not found.",
                hint=(
                    "Windows alone cannot provide the official iOS SDK, Apple linker, "
                    "code signing, or device installation. Those requirements remain."
                ),
                stage="resolve",
            )
        )

    resources_path = analysis.project.root / analysis.project.config.resources.directory
    resources_found = resources_path.is_dir()
    checks.append(
        DependencyCheck(
            key="project.resources",
            label="Resource directory",
            kind="project",
            required=False,
            found=resources_found,
            detail=str(resources_path) if resources_found else f"missing: {resources_path}",
        )
    )
    if not resources_found:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.resources-missing",
                message=f"Resource directory not found: {resources_path}",
                hint=(
                    "Create the directory or update resources.directory in dsap.toml. "
                    "Resource processing is planned for Phase 4."
                ),
                stage="resolve",
            )
        )

    if any_compiler_detected:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.ios-compatibility-unverified",
                message="A compiler executable was detected, but iOS target compatibility is not verified.",
                hint=(
                    "Compiler discovery does not validate the Apple SDK, target triple, "
                    "linker, runtime libraries, signing, or device installation."
                ),
                stage="resolve",
            )
        )

    return ResolvedDependencies(
        checks=tuple(checks),
        diagnostics=tuple(diagnostics),
    )
