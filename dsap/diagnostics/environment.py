"""Environment checks used by ``dsap doctor`` and ``dsap report``."""

from __future__ import annotations

import os
import platform
import shutil
import struct
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, TypeAlias

from dsap.compilers import get_adapters
from dsap.config import LoadedProject
from dsap.core.fs import format_size
from dsap.linker import get_linker_adapters
from dsap.sdk import detect_apple_toolchain
from dsap.utils.process import CommandError, run_command

CheckStatus: TypeAlias = Literal["ok", "warn", "fail", "info"]


@dataclass(frozen=True)
class CheckResult:
    key: str
    status: CheckStatus
    label: str
    detail: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _windows_name_and_build() -> tuple[str, int]:
    if platform.system() != "Windows":
        return platform.system(), 0
    try:
        build = int(platform.version().split(".")[2])
    except (IndexError, ValueError):
        build = 0
    name = "Windows 11" if build >= 22000 else "Windows 10"
    return name, build


def _python_check() -> CheckResult:
    version = platform.python_version()
    bits = struct.calcsize("P") * 8
    implementation = platform.python_implementation()
    ok = sys.version_info >= (3, 11)
    return CheckResult(
        key="python",
        status="ok" if ok else "fail",
        label="Python",
        detail=f"{implementation} {version} ({bits}-bit) at {sys.executable}",
    )


def _git_check() -> CheckResult:
    executable = shutil.which("git")
    if executable is None:
        return CheckResult(
            key="git",
            status="warn",
            label="Git",
            detail="not found on PATH",
        )
    try:
        version = run_command((executable, "--version"), timeout=5.0).first_line
    except CommandError as exc:
        return CheckResult(
            key="git",
            status="warn",
            label="Git",
            detail=f"found at {executable}, but version lookup failed: {exc.message}",
        )
    return CheckResult(
        key="git",
        status="ok",
        label="Git",
        detail=f"{version} at {executable}",
    )


def _powershell_check() -> CheckResult:
    executable = shutil.which("pwsh") or shutil.which("powershell")
    if executable is None:
        return CheckResult(
            key="powershell",
            status="warn",
            label="PowerShell",
            detail="not found on PATH",
        )
    return CheckResult(
        key="powershell",
        status="info",
        label="PowerShell",
        detail=f"found at {executable} (used for terminal commands in the GUI)",
    )


def _apple_toolchain_check() -> CheckResult:
    status = detect_apple_toolchain()
    if status.sdk_available:
        return CheckResult(
            key="apple_toolchain",
            status="info",
            label="Apple toolchain",
            detail=(
                f"{status.detail}. Object compilation and link planning can use this SDK; "
                "a real link, signing, and device install remain unverified"
            ),
        )
    found = [tool for tool in ("xcrun", "xcodebuild") if shutil.which(tool)]
    sdkroot = os.environ.get("SDKROOT")
    if found or sdkroot:
        entries = ", ".join(found + ([f"SDKROOT={sdkroot}"] if sdkroot else []))
        return CheckResult(
            key="apple_toolchain",
            status="info",
            label="Apple toolchain",
            detail=(
                f"entries found ({entries}); no complete iPhoneOS SDK. "
                "A partial SDK is not mixed with stubs."
            ),
        )
    return CheckResult(
        key="apple_toolchain",
        status="info",
        label="Apple toolchain",
        detail=(
            "iPhoneOS SDK / xcrun / xcodebuild not found. On Windows, dsap uses "
            "LLVM clang + ld64.lld with generated TBD stubs for unsigned builds; "
            "signing and device installation require separate tooling."
        ),
    )


def _llvm_check() -> CheckResult:
    from dsap.sdk.llvm import detect_llvm_toolchain

    llvm = detect_llvm_toolchain()
    if llvm.usable:
        return CheckResult(
            key="llvm",
            status="ok",
            label="LLVM stub toolchain",
            detail=f"{llvm.detail}; SDK-free unsigned builds are available",
        )
    return CheckResult(
        key="llvm",
        status="warn",
        label="LLVM stub toolchain",
        detail=(
            f"{llvm.detail}. Install LLVM for Windows (for example "
            "`winget install LLVM.LLVM`) to enable SDK-free unsigned builds."
        ),
    )


def _project_check(
    project: LoadedProject | None,
    project_error: str | None,
) -> CheckResult:
    if project_error is not None:
        return CheckResult(
            key="project",
            status="fail",
            label="Project configuration",
            detail=project_error,
        )
    if project is None:
        return CheckResult(
            key="project",
            status="warn",
            label="Project configuration",
            detail="No dsap.toml found from the current directory upward",
        )
    return CheckResult(
        key="project",
        status="ok",
        label="Project configuration",
        detail=(
            f"{project.config.project.name} "
            f"(bundle {project.config.project.bundle_id}) at {project.config_path}"
        ),
    )


def _writable_check(path: Path) -> CheckResult:
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=".dsap-write-test-", dir=path)
        try:
            os.close(descriptor)
        finally:
            Path(temporary).unlink(missing_ok=True)
    except OSError as exc:
        return CheckResult(
            key="writable",
            status="fail",
            label="Write access",
            detail=f"cannot write to {path}: {exc}",
        )
    return CheckResult(
        key="writable",
        status="ok",
        label="Write access",
        detail=str(path),
    )


def _disk_check(path: Path) -> CheckResult:
    try:
        usage = shutil.disk_usage(path)
    except OSError as exc:
        return CheckResult(
            key="disk",
            status="warn",
            label="Disk space",
            detail=f"could not read disk usage for {path}: {exc}",
        )
    return CheckResult(
        key="disk",
        status="info",
        label="Disk space",
        detail=(
            f"{format_size(usage.free)} free of {format_size(usage.total)} on {path.anchor or path}"
        ),
    )


def _compiler_checks() -> list[CheckResult]:
    checks: list[CheckResult] = []
    for adapter in get_adapters():
        executable = adapter.executable_path
        if executable is None:
            checks.append(
                CheckResult(
                    key=f"compiler.{adapter.adapter_id}",
                    status="warn",
                    label=adapter.display_name,
                    detail=f"not found (looked for: {', '.join(adapter.executable_names)})",
                )
            )
            continue

        version = adapter.get_version() or "version unavailable"
        checks.append(
            CheckResult(
                key=f"compiler.{adapter.adapter_id}",
                status="info",
                label=adapter.display_name,
                detail=(
                    f"{version} at {executable}; object compilation requires an "
                    "iPhoneOS SDK and is verified during build"
                ),
            )
        )
    return checks


def _linker_checks() -> list[CheckResult]:
    checks: list[CheckResult] = []
    for adapter in get_linker_adapters():
        executable = adapter.executable_path
        if executable is None:
            checks.append(
                CheckResult(
                    key=f"linker.{adapter.adapter_id}",
                    status="warn",
                    label=adapter.display_name,
                    detail=(
                        f"not found (looked for: {', '.join(adapter.executable_names)}); "
                        "linking cannot be attempted"
                    ),
                )
            )
            continue

        checks.append(
            CheckResult(
                key=f"linker.{adapter.adapter_id}",
                status="info",
                label=adapter.display_name,
                detail=(
                    f"found at {executable}; linking also requires a compatible iPhoneOS "
                    "SDK and is verified during build"
                ),
            )
        )
    return checks


def collect_checks(
    project: LoadedProject | None = None,
    project_error: str | None = None,
) -> list[CheckResult]:
    """Collect environment checks in display order."""

    name, build = _windows_name_and_build()
    checks: list[CheckResult] = [
        CheckResult(
            key="os",
            status="ok" if platform.system() == "Windows" else "warn",
            label="Operating system",
            detail=(f"{name} (build {build})" if build else f"{name} {platform.release()}"),
        ),
        _python_check(),
        _git_check(),
        _powershell_check(),
        _apple_toolchain_check(),
        _llvm_check(),
        _project_check(project, project_error),
    ]

    writable_root = project.root if project is not None else Path.cwd()
    checks.append(_writable_check(writable_root))
    checks.append(_disk_check(writable_root))
    checks.extend(_compiler_checks())
    checks.extend(_linker_checks())
    return checks


def summarise(checks: list[CheckResult]) -> dict[str, int]:
    summary = {"ok": 0, "warn": 0, "fail": 0, "info": 0}
    for check in checks:
        summary[check.status] += 1
    return summary
