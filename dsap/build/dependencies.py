"""Dependency Resolver: required tools, Apple SDK, and project paths."""

from __future__ import annotations

from collections.abc import Sequence

from dsap.build.models import (
    BuildDiagnostic,
    DependencyCheck,
    LanguageDetection,
    ProjectAnalysis,
    ResolvedDependencies,
)
from dsap.build.target import version_tuple
from dsap.compilers import CompilerAdapter
from dsap.core.errors import DsapError
from dsap.sdk import AppleToolchainStatus, StubToolchain, detect_apple_toolchain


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

        version = adapter.get_version()
        compatibility = adapter.target_compatibility_issue()
        detail = f"detected at {executable}" if version is None else f"{version} at {executable}"
        usable = compatibility is None
        if usable:
            any_detected = True
        if compatibility is not None:
            detail = f"{detail}; not usable for iOS: {compatibility}"
            diagnostics.append(
                BuildDiagnostic(
                    severity="warning",
                    code="build.compiler-target-unsupported",
                    message=(
                        f"{adapter.display_name} at {executable} cannot target iOS "
                        "with the current driver."
                    ),
                    hint=compatibility,
                    stage="resolve",
                )
            )
        checks.append(
            DependencyCheck(
                key=f"compiler.{usage.language}",
                label=adapter.display_name,
                kind="compiler",
                required=True,
                found=usable,
                detail=detail,
                version=version,
            )
        )

    return checks, diagnostics, any_detected


def _apple_checks(
    analysis: ProjectAnalysis,
    apple: AppleToolchainStatus,
    *,
    stub_mode: bool = False,
    llvm_detail: str | None = None,
) -> tuple[list[DependencyCheck], list[BuildDiagnostic]]:
    checks: list[DependencyCheck] = [
        DependencyCheck(
            key="apple.toolchain",
            label="Apple toolchain entries",
            kind="sdk",
            required=False,
            found=apple.found,
            detail=apple.detail,
        ),
        DependencyCheck(
            key="apple.ios-sdk",
            label="iPhoneOS SDK",
            kind="sdk",
            required=not stub_mode,
            found=apple.sdk_available,
            detail=(
                f"{apple.sdk_path} (version {apple.sdk_version})"
                if apple.sdk_available and apple.sdk_version
                else (
                    apple.sdk_path
                    if apple.sdk_available and apple.sdk_path
                    else (
                        "Not found; SDK-free stub mode is active"
                        if stub_mode
                        else "No usable iPhoneOS SDK directory was located"
                    )
                )
            ),
        ),
    ]
    if stub_mode:
        checks.append(
            DependencyCheck(
                key="apple.stub-toolchain",
                label="LLVM stub toolchain (clang + ld64.lld)",
                kind="sdk",
                required=True,
                found=True,
                detail=llvm_detail or "clang and ld64.lld detected",
            )
        )
    diagnostics: list[BuildDiagnostic] = []

    if stub_mode:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.stub-mode",
                message=(
                    "No usable iPhoneOS SDK was found. Building with generated TBD "
                    "stubs and minimal headers; the resulting IPA is unsigned and "
                    "uses Apple framework declarations only."
                ),
                hint=(
                    "Install LLVM with clang and ld64.lld. To use a real SDK, set "
                    "SDKROOT to an iPhoneOS SDK directory. Signing and device install "
                    "remain separate steps."
                ),
                stage="resolve",
            )
        )
        return checks, diagnostics

    if apple.sdk_available:
        if apple.sdk_version is None:
            diagnostics.append(
                BuildDiagnostic(
                    severity="warning",
                    code="build.sdk-version-unknown",
                    message=(
                        f"iPhoneOS SDK at {apple.sdk_path} was found, but its "
                        "version could not be read."
                    ),
                    hint=(
                        "The compiler will validate headers during compilation; "
                        "SDK-version compatibility is not assumed."
                    ),
                    stage="resolve",
                )
            )
        else:
            sdk_version: tuple[int, int, int] | None
            try:
                sdk_version = version_tuple(apple.sdk_version)
            except DsapError:
                sdk_version = None
            target_version = version_tuple(analysis.target.version)
            if sdk_version is not None and sdk_version < target_version:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="build.sdk-too-old",
                        message=(
                            f"iPhoneOS SDK {apple.sdk_version} is older than the "
                            f"project target iOS {analysis.target.version}."
                        ),
                        hint=(
                            "Use an SDK that supports the configured deployment target, "
                            "or lower target.minimum_version if the project truly "
                            "supports an older iOS version."
                        ),
                        stage="resolve",
                    )
                )
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.apple-toolchain-unverified",
                message=(
                    "An iPhoneOS SDK was found, but real linking, signing, and device "
                    "installation are not verified."
                ),
                hint=(
                    "Compilation and link planning use this SDK. Apple's linker driver, "
                    "signing identities, provisioning profiles, and device installation "
                    "still require separate validation."
                ),
                stage="resolve",
            )
        )
    else:
        message = (
            "Apple toolchain entries were found, but no usable iPhoneOS SDK directory was located."
            if apple.found
            else "Apple iOS SDK / toolchain was not found."
        )
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.apple-toolchain-missing",
                message=message,
                hint=(
                    "Set SDKROOT to an iPhoneOS SDK directory, or run on a machine "
                    "with Apple command-line tools. Windows alone cannot provide the "
                    "official iOS SDK, linker, signing, or device installation."
                ),
                stage="resolve",
            )
        )

    return checks, diagnostics


def resolve_dependencies(
    analysis: ProjectAnalysis,
    detection: LanguageDetection,
    adapters: Sequence[CompilerAdapter],
    *,
    sdk_status: AppleToolchainStatus | None = None,
    stub_toolchain: StubToolchain | None = None,
    llvm_detail: str | None = None,
) -> ResolvedDependencies:
    """Resolve compiler, SDK, and project dependencies."""

    checks, diagnostics, any_compiler_detected = _compiler_checks(detection, adapters)

    apple = sdk_status if sdk_status is not None else detect_apple_toolchain()
    stub_mode = stub_toolchain is not None and not apple.sdk_available
    apple_checks, apple_diagnostics = _apple_checks(
        analysis,
        apple,
        stub_mode=stub_mode,
        llvm_detail=llvm_detail,
    )
    checks.extend(apple_checks)
    diagnostics.extend(apple_diagnostics)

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
                    "Resource copying is part of app-bundle assembly."
                ),
                stage="resolve",
            )
        )

    if any_compiler_detected:
        diagnostics.append(
            BuildDiagnostic(
                severity="warning",
                code="build.ios-compatibility-unverified",
                message=(
                    "A compiler executable was detected; object compilation will "
                    "exercise the target and SDK. Linking is attempted only with an "
                    "Apple linker driver and SDK; signing and device support remain "
                    "unverified."
                ),
                hint=(
                    "Successful object compilation does not prove that an executable "
                    "can be linked, signed, or installed."
                ),
                stage="resolve",
            )
        )

    return ResolvedDependencies(
        checks=tuple(checks),
        diagnostics=tuple(diagnostics),
    )
