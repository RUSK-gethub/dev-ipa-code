"""Apple toolchain discovery.

v0.2 detects the presence of Apple command-line entries and SDK environment
variables. Detection is not verification: the iOS SDK version, linker
compatibility, signing identities, provisioning profiles, and device install
support are not validated here.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AppleToolchainStatus:
    """Detected Apple toolchain entries, without claiming build readiness."""

    xcrun: str | None
    xcodebuild: str | None
    codesign: str | None
    sdkroot: str | None
    developer_dir: str | None

    @property
    def entries(self) -> tuple[str, ...]:
        found: list[str] = []
        if self.xcrun:
            found.append(f"xcrun at {self.xcrun}")
        if self.xcodebuild:
            found.append(f"xcodebuild at {self.xcodebuild}")
        if self.codesign:
            found.append(f"codesign at {self.codesign}")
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
                self.sdkroot,
                self.developer_dir,
            )
        )

    @property
    def detail(self) -> str:
        if not self.found:
            return "iOS SDK / xcrun / xcodebuild not found"
        return (
            "entries found ("
            + ", ".join(self.entries)
            + "); SDK compatibility and signing identities are not verified"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "found": self.found,
            "detail": self.detail,
            "xcrun": self.xcrun,
            "xcodebuild": self.xcodebuild,
            "codesign": self.codesign,
            "sdkroot": self.sdkroot,
            "developer_dir": self.developer_dir,
        }


def detect_apple_toolchain() -> AppleToolchainStatus:
    """Detect Apple tooling without treating presence as build readiness."""

    return AppleToolchainStatus(
        xcrun=shutil.which("xcrun"),
        xcodebuild=shutil.which("xcodebuild"),
        codesign=shutil.which("codesign"),
        sdkroot=os.environ.get("SDKROOT"),
        developer_dir=os.environ.get("DEVELOPER_DIR"),
    )
