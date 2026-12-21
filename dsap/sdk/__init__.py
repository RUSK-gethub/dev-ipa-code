"""Apple toolchain discovery.

This module detects Apple command-line entries and an iPhoneOS SDK sysroot.
Detection is not verification: signing identities, provisioning profiles, the
linker, and device installation support are outside this module. The build
pipeline uses ``sdk_path`` to pass an explicit ``-isysroot``/``-sdk`` to a
compiler and lets the compiler itself validate headers and modules.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dsap.sdk.llvm import LlvmToolchain, detect_llvm_toolchain
from dsap.sdk.stub import StubToolchain, write_stub_toolchain
from dsap.utils.process import CommandError, run_command

_SDK_NAME_RE = re.compile(r"iPhoneOS(?P<version>\d+(?:\.\d+)*)\.sdk$", re.IGNORECASE)
_CANONICAL_NAME_RE = re.compile(r"iphoneos(?P<version>\d+(?:\.\d+)*)$", re.IGNORECASE)


@dataclass(frozen=True)
class AppleToolchainStatus:
    """Detected Apple toolchain entries, without claiming signing readiness."""

    xcrun: str | None
    xcodebuild: str | None
    codesign: str | None
    sdkroot: str | None
    developer_dir: str | None
    sdk_path: str | None = None
    sdk_version: str | None = None

    @property
    def sdk_directory(self) -> Path | None:
        """Return the detected iPhoneOS SDK directory, if it still exists."""

        if self.sdk_path is None:
            return None
        path = Path(self.sdk_path)
        try:
            return path if path.is_dir() else None
        except OSError:
            return None

    @property
    def sdk_available(self) -> bool:
        return self.sdk_directory is not None

    @property
    def entries(self) -> tuple[str, ...]:
        found: list[str] = []
        if self.xcrun:
            found.append(f"xcrun at {self.xcrun}")
        if self.xcodebuild:
            found.append(f"xcodebuild at {self.xcodebuild}")
        if self.codesign:
            found.append(f"codesign at {self.codesign}")
        if self.sdk_path:
            found.append(f"SDK at {self.sdk_path}")
        if self.sdkroot:
            found.append(f"SDKROOT={self.sdkroot}")
        if self.developer_dir:
            found.append(f"DEVELOPER_DIR={self.developer_dir}")
        return tuple(found)

    @property
    def found(self) -> bool:
        return any(
            (
                self.xcrun,
                self.xcodebuild,
                self.sdk_path,
                self.sdkroot,
                self.developer_dir,
            )
        )

    @property
    def detail(self) -> str:
        if not self.found:
            return "iOS SDK / xcrun / xcodebuild not found"
        if not self.sdk_available:
            return (
                "toolchain entries found ("
                + ", ".join(self.entries)
                + "); no usable iPhoneOS SDK directory was located"
            )
        version = f" (version {self.sdk_version})" if self.sdk_version else ""
        return (
            f"iPhoneOS SDK{version} at {self.sdk_path}; "
            "linker, signing identities, provisioning, and device install are not verified"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "found": self.found,
            "sdk_available": self.sdk_available,
            "detail": self.detail,
            "xcrun": self.xcrun,
            "xcodebuild": self.xcodebuild,
            "codesign": self.codesign,
            "sdkroot": self.sdkroot,
            "developer_dir": self.developer_dir,
            "sdk_path": self.sdk_path,
            "sdk_version": self.sdk_version,
        }


def _existing_directory(value: str | Path | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    path = Path(text)
    try:
        if path.is_dir():
            return str(path.resolve())
    except OSError:
        return None
    return None


def _sdk_path_from_xcrun(xcrun: str | None) -> str | None:
    if xcrun is None:
        return None
    try:
        result = run_command(
            (xcrun, "--sdk", "iphoneos", "--show-sdk-path"),
            timeout=10.0,
        )
    except CommandError:
        return None
    if result.returncode != 0:
        return None
    for line in result.stdout.splitlines():
        candidate = line.strip()
        if candidate:
            return _existing_directory(candidate)
    return None


def _version_from_path(path: Path) -> str | None:
    match = _SDK_NAME_RE.search(path.name)
    return match.group("version") if match is not None else None


def _sdk_path_from_developer_dir(developer_dir: str | None) -> str | None:
    if developer_dir is None:
        return None
    text = developer_dir.strip()
    if not text:
        return None
    sdk_root = Path(text) / "Platforms" / "iPhoneOS.platform" / "Developer" / "SDKs"
    try:
        candidates = [path for path in sdk_root.glob("iPhoneOS*.sdk") if path.is_dir()]
    except OSError:
        return None

    def sort_key(path: Path) -> tuple[int, ...]:
        version = _version_from_path(path)
        if version is None:
            return ()
        return tuple(int(part) for part in version.split("."))

    if not candidates:
        return None
    try:
        return str(max(candidates, key=sort_key).resolve())
    except OSError:
        return None


def _read_sdk_version(sdk_path: str | None) -> str | None:
    if sdk_path is None:
        return None
    directory = Path(sdk_path)
    settings = directory / "SDKSettings.json"
    try:
        payload = json.loads(settings.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        payload = None

    if isinstance(payload, dict):
        version = payload.get("Version")
        if isinstance(version, str) and version.strip():
            return version.strip()
        canonical = payload.get("CanonicalName")
        if isinstance(canonical, str):
            match = _CANONICAL_NAME_RE.fullmatch(canonical.strip())
            if match is not None:
                return match.group("version")

    return _version_from_path(directory)


@dataclass(frozen=True)
class BuildToolchainSelection:
    """How this build will compile and link: SDK mode or generated stub mode."""

    sdk: AppleToolchainStatus
    llvm: LlvmToolchain
    stub: StubToolchain | None
    reason: str

    @property
    def stub_mode(self) -> bool:
        return self.stub is not None

    @property
    def mode_label(self) -> str:
        return "stub" if self.stub_mode else "sdk"

    @property
    def summary(self) -> str:
        if self.stub_mode:
            return "SDK-free mode: generated TBD stubs, unsigned output"
        return "iPhoneOS SDK mode"

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode_label,
            "summary": self.summary,
            "reason": self.reason,
            "sdk": self.sdk.to_dict(),
            "llvm": self.llvm.to_dict(),
            "stub": self.stub.to_dict() if self.stub is not None else None,
        }


def resolve_build_toolchain(
    project_root: Path,
    *,
    sdk_status: AppleToolchainStatus | None = None,
    ios_version: str = "17.0",
    allow_stub: bool = True,
) -> BuildToolchainSelection:
    """Select the SDK when usable, otherwise prepare the LLVM stub toolchain.

    A partially present SDK is never mixed with stubs.  When the SDK directory
    is missing, the reason lists the paths and environment variables that were
    inspected.  Stub mode requires both clang and ld64.lld.
    """

    sdk = sdk_status if sdk_status is not None else detect_apple_toolchain()
    llvm = detect_llvm_toolchain()
    if sdk.sdk_available:
        return BuildToolchainSelection(
            sdk=sdk,
            llvm=llvm,
            stub=None,
            reason=f"Using iPhoneOS SDK at {sdk.sdk_path}.",
        )

    checked = [
        f"SDKROOT={os.environ.get('SDKROOT')!r}",
        f"DEVELOPER_DIR={os.environ.get('DEVELOPER_DIR')!r}",
        f"xcrun={sdk.xcrun!r}",
    ]
    if not llvm.usable:
        return BuildToolchainSelection(
            sdk=sdk,
            llvm=llvm,
            stub=None,
            reason=(
                "No usable iPhoneOS SDK and the LLVM stub toolchain is incomplete. "
                + llvm.detail
                + "; checked: "
                + ", ".join(checked)
            ),
        )
    if not allow_stub:
        return BuildToolchainSelection(
            sdk=sdk,
            llvm=llvm,
            stub=None,
            reason=(
                "No usable iPhoneOS SDK was found. Stub fallback is disabled for "
                f"this run. Checked: {', '.join(checked)}"
            ),
        )

    stub = write_stub_toolchain(
        project_root / "build" / "toolchain" / "stubs", ios_version=ios_version
    )
    return BuildToolchainSelection(
        sdk=sdk,
        llvm=llvm,
        stub=stub,
        reason=(
            "No usable iPhoneOS SDK was found; using generated TBD stubs and a "
            f"minimal header set. {llvm.detail}. Checked: {', '.join(checked)}"
        ),
    )


def detect_apple_toolchain() -> AppleToolchainStatus:
    """Detect Apple tooling and a usable iPhoneOS SDK directory."""

    sdkroot = os.environ.get("SDKROOT")
    developer_dir = os.environ.get("DEVELOPER_DIR")
    xcrun = shutil.which("xcrun")

    sdk_path = (
        _existing_directory(sdkroot)
        or _sdk_path_from_xcrun(xcrun)
        or _sdk_path_from_developer_dir(developer_dir)
    )
    return AppleToolchainStatus(
        xcrun=xcrun,
        xcodebuild=shutil.which("xcodebuild"),
        codesign=shutil.which("codesign"),
        sdkroot=sdkroot,
        developer_dir=developer_dir,
        sdk_path=sdk_path,
        sdk_version=_read_sdk_version(sdk_path),
    )


__all__ = [
    "AppleToolchainStatus",
    "BuildToolchainSelection",
    "LlvmToolchain",
    "StubToolchain",
    "detect_apple_toolchain",
    "detect_llvm_toolchain",
    "resolve_build_toolchain",
    "write_stub_toolchain",
]
