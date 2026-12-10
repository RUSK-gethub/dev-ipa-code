"""Verify the minimum GPL and third-party license ledger for CI."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_LICENSE_TEXTS = (
    "pydantic",
    "pydantic-core",
    "annotated-types",
    "typing-extensions",
    "typing-inspection",
    "PySide6",
    "shiboken6",
    "python",
    "pyinstaller",
)


def fail(message: str) -> None:
    print(f"[FAIL] {message}")
    raise SystemExit(1)


def main() -> int:
    license_path = ROOT / "LICENSE"
    if not license_path.is_file():
        fail("LICENSE is missing")

    license_text = license_path.read_text(encoding="utf-8")
    if "GNU GENERAL PUBLIC LICENSE" not in license_text:
        fail("LICENSE does not contain the GNU GPL heading")
    if "Version 3, 29 June 2007" not in license_text:
        fail("LICENSE is not the GPL version 3 text")

    notices_path = ROOT / "THIRD_PARTY_NOTICES.md"
    if not notices_path.is_file():
        fail("THIRD_PARTY_NOTICES.md is missing")
    notices = notices_path.read_text(encoding="utf-8")
    for package in (
        "pydantic",
        "typing-extensions",
        "PySide6",
        "shiboken6",
        "Python",
        "PyInstaller",
    ):
        if package not in notices:
            fail(f"THIRD_PARTY_NOTICES.md does not mention {package}")

    license_root = ROOT / "THIRD_PARTY_LICENSES"
    for package in REQUIRED_LICENSE_TEXTS:
        package_license = license_root / package / "LICENSE"
        if not package_license.is_file():
            fail(f"Missing third-party license text: {package_license}")

    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    if 'license = "GPL-3.0-only"' not in pyproject:
        fail("pyproject.toml does not declare GPL-3.0-only")

    print("[OK] LICENSE, third-party notices, license texts, and metadata are present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
