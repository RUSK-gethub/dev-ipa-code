"""``dsap update`` - check GitHub Releases and install verified updates."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from dsap import __version__
from dsap.core.console import Console
from dsap.update import (
    CHECKSUMS_ASSET_NAME,
    PORTABLE_ASSET_NAME,
    SETUP_ASSET_NAME,
    ReleaseInfo,
    UpdateError,
    apply_portable_update,
    check_for_update,
    download_file,
    expected_sha256,
    fetch_text,
    parse_checksums,
    verify_sha256,
)

INSTALLER_ARGUMENTS = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART")


def _default_download_dir(version: str) -> Path:
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return Path(base) / "dev-ipa-code" / "updates" / version


def _select_asset_name(release: ReleaseInfo, args: argparse.Namespace) -> str:
    choice = str(getattr(args, "asset", "auto"))
    if choice == "portable":
        return PORTABLE_ASSET_NAME
    if choice == "installer":
        return SETUP_ASSET_NAME
    if getattr(args, "install_dir", None):
        return PORTABLE_ASSET_NAME
    if release.asset(SETUP_ASSET_NAME) is not None and getattr(sys, "frozen", False):
        return SETUP_ASSET_NAME
    if release.asset(PORTABLE_ASSET_NAME) is not None:
        return PORTABLE_ASSET_NAME
    return SETUP_ASSET_NAME


def _print_check(console: Console, report: dict[str, object]) -> None:
    current = report["current_version"]
    latest = report["latest_version"]
    if report["update_available"]:
        console.info(f"Update available: {current} -> {latest}")
        console.detail(f"Release: {report['release_url']}")
    else:
        console.success(f"Already up to date: {current}")


def run(args: argparse.Namespace, console: Console) -> int:
    check = check_for_update(__version__)
    report: dict[str, object] = {
        "current_version": check.current_version,
        "latest_version": check.latest_version,
        "update_available": check.update_available,
        "tag": check.release.tag,
        "release_url": check.release.html_url,
        "downloaded": None,
        "sha256": None,
        "verified": False,
        "installed": False,
        "backup_dir": None,
        "asset": None,
    }

    if not check.update_available or args.check:
        report["action"] = "check"
        if args.json:
            console.json(report)
        else:
            _print_check(console, report)
        return 0

    asset_name = _select_asset_name(check.release, args)
    asset = check.release.asset(asset_name)
    if asset is None:
        raise UpdateError(
            f"Release {check.release.tag} does not provide {asset_name}.",
            hint=f"Open {check.release.html_url} to download an update manually.",
        )
    checksums_asset = check.release.asset(CHECKSUMS_ASSET_NAME)
    if checksums_asset is None:
        raise UpdateError(
            f"Release {check.release.tag} does not provide {CHECKSUMS_ASSET_NAME}.",
            hint="Refusing to download an update that cannot be verified.",
        )
    if getattr(args, "install_dir", None) and asset.name != PORTABLE_ASSET_NAME:
        raise UpdateError(
            "--install-dir requires the portable archive.",
            hint="Use --asset portable with --install-dir.",
        )
    if getattr(args, "run_installer", False) and asset.name != SETUP_ASSET_NAME:
        raise UpdateError(
            "--run-installer requires Dev-ipa-code-Setup.exe.",
            hint="Use --asset installer with --run-installer.",
        )
    report["asset"] = asset.name

    if args.json and not args.yes:
        report["action"] = "update-available"
        console.json(report)
        return 0

    if not args.yes:
        if not sys.stdin.isatty():
            raise UpdateError(
                "Confirmation is required before downloading an update.",
                hint="Re-run with --yes in non-interactive environments.",
            )
        console.print(
            f"Download and verify {asset.name} ({check.latest_version})? [y/N] ",
        )
        answer = input().strip().lower()
        if answer not in {"y", "yes"}:
            report["action"] = "cancelled"
            if args.json:
                console.json(report)
            else:
                console.info("Update cancelled.")
            return 0

    checksums_text = fetch_text(checksums_asset.download_url)
    manifest = parse_checksums(checksums_text)
    expected = expected_sha256(manifest, asset.name)

    download_dir = (
        Path(args.download_dir)
        if getattr(args, "download_dir", None)
        else _default_download_dir(check.latest_version)
    )
    console.info(f"Downloading {asset.name} ({check.latest_version})...")
    downloaded = download_file(asset.download_url, download_dir / asset.name)
    actual = verify_sha256(downloaded, expected)
    report["downloaded"] = str(downloaded)
    report["sha256"] = actual
    report["verified"] = True
    report["action"] = "downloaded"

    if getattr(args, "install_dir", None):
        result = apply_portable_update(downloaded, Path(args.install_dir))
        report["installed"] = True
        report["action"] = "portable-installed"
        report["install_dir"] = str(result.install_dir)
        report["backup_dir"] = str(result.backup_dir) if result.backup_dir else None
        report["installed_files"] = len(result.installed_files)
        report["updated_files"] = len(result.updated_files)
    elif args.run_installer or (
        asset.name == SETUP_ASSET_NAME and getattr(sys, "frozen", False) and not args.json
    ):
        console.info("Launching the verified installer...")
        try:
            subprocess.Popen([str(downloaded), *INSTALLER_ARGUMENTS])
        except OSError as exc:
            raise UpdateError(
                f"Could not launch {downloaded}: {exc}",
                hint="Run the downloaded installer manually.",
            ) from exc
        report["installed"] = True
        report["action"] = "installer-launched"

    if args.json:
        console.json(report)
    else:
        console.success(f"Verified SHA-256 and saved {asset.name} to {downloaded}")
        if report["action"] == "portable-installed":
            console.detail(f"Installed into: {report['install_dir']}")
            if report["backup_dir"]:
                console.detail(f"Previous files backed up to: {report['backup_dir']}")
        elif report["action"] == "installer-launched":
            console.detail("The installer was started; follow its prompts to finish updating.")
        else:
            console.detail(
                "Run the downloaded installer (or re-run with --run-installer) to update."
            )
    return 0


__all__ = ["run"]
