"""Verify the local Windows release artifacts.

This script checks the portable ZIP, the frozen executables, SHA-256 manifests,
and optionally the silent install/reinstall/uninstall path of the Inno Setup
installer. It does not sign, upload, or publish anything.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from dsap import __project_name__, __version__

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RELEASE_DIR = ROOT / "release"
STAGE_NAME = "Dev-ipa-code"
PORTABLE_NAME = "Dev-ipa-code-Portable.zip"
SETUP_NAME = "Dev-ipa-code-Setup.exe"
UNINSTALLER_NAME = "unins000.exe"
UNINSTALL_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    r"\{B43D0008-B0A9-4437-B9A1-A01640CEC49C}_is1"
)


class VerificationError(RuntimeError):
    """A release check failed with an actionable message."""

    def __init__(self, message: str, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


def _required(path: Path, label: str) -> Path:
    if not path.is_file():
        raise VerificationError(f"{label} is missing: {path}")
    if path.stat().st_size == 0:
        raise VerificationError(f"{label} is empty: {path}")
    return path


def verify_checksums(release_dir: Path) -> None:
    """Run the tested release checksum verifier against ``release_dir``."""

    script = ROOT / "scripts" / "generate_release_checksums.py"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            str(release_dir),
            "--output",
            str(release_dir / "checksums.txt"),
            "--verify",
        ],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise VerificationError(
            "Release checksum verification failed.",
            result.stdout + result.stderr,
        )


def _zip_members(archive: Path) -> list[zipfile.ZipInfo]:
    with zipfile.ZipFile(archive) as handle:
        members = handle.infolist()
    if not members:
        raise VerificationError(f"Portable archive is empty: {archive}")
    seen: set[str] = set()
    for member in members:
        name = member.filename.replace("\\", "/")
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts:
            raise VerificationError(f"Unsafe path in portable archive: {member.filename}")
        if not name.startswith(f"{STAGE_NAME}/"):
            raise VerificationError(
                f"Portable archive must contain one top-level {STAGE_NAME}/ directory: "
                f"{member.filename}"
            )
        if name in seen:
            raise VerificationError(f"Duplicate path in portable archive: {name}")
        seen.add(name)
        mode = member.external_attr >> 16
        if mode and (mode & 0o170000) == 0o120000:
            raise VerificationError(f"Symbolic link in portable archive: {name}")
    return members


def inspect_portable(archive: Path) -> None:
    """Check the portable archive layout and required files."""

    names = {member.filename.replace("\\", "/") for member in _zip_members(archive)}
    required = {
        f"{STAGE_NAME}/dsap.exe",
        f"{STAGE_NAME}/Dev-ipa-code.exe",
        f"{STAGE_NAME}/PORTABLE_README.txt",
        f"{STAGE_NAME}/LICENSE",
        f"{STAGE_NAME}/THIRD_PARTY_NOTICES.md",
    }
    missing = sorted(required - names)
    if missing:
        raise VerificationError(f"Portable archive is missing: {', '.join(missing)}")
    internal = [name for name in names if name.startswith(f"{STAGE_NAME}/_internal/")]
    if not any(name.casefold().endswith("python311.dll") for name in internal):
        raise VerificationError("Portable archive does not contain python311.dll.")
    if not any("/PySide6/" in name for name in internal):
        raise VerificationError("Portable archive does not contain PySide6.")
    if not any("/pydantic_core/" in name for name in internal):
        raise VerificationError("Portable archive does not contain pydantic_core.")


def extract_portable(archive: Path, destination: Path) -> Path:
    """Extract a validated archive and return the application directory."""

    inspect_portable(archive)
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as handle:
        handle.extractall(destination)
    return destination / STAGE_NAME


def _run(
    executable: Path,
    arguments: list[str],
    *,
    workdir: Path,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    if extra_env:
        env.update(extra_env)
    result = subprocess.run(
        [str(executable), *arguments],
        cwd=workdir,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        raise VerificationError(
            f"Command failed with exit code {result.returncode}: "
            f"{executable.name} {' '.join(arguments)}",
            result.stdout + result.stderr,
        )
    return result


def smoke_test_distribution(application_dir: Path, *, version: str, data_dir: Path) -> None:
    """Run the CLI and GUI smoke checks against a frozen distribution."""

    executable = application_dir / "dsap.exe"
    _required(executable, "Frozen dsap.exe")
    _required(application_dir / "Dev-ipa-code.exe", "GUI launcher")
    settings = data_dir / "gui-settings.json"
    extensions = data_dir / "extensions"
    env = {
        "DSAP_GUI_SETTINGS": str(settings),
        "DSAP_EXTENSIONS_DIR": str(extensions),
    }

    version_result = _run(executable, ["--version"], workdir=application_dir, extra_env=env)
    if f"{__project_name__} {version}" not in version_result.stdout:
        raise VerificationError(
            f"Frozen executable did not report {__project_name__} {version}.",
            version_result.stdout,
        )
    _run(executable, ["--help"], workdir=application_dir, extra_env=env)
    doctor = _run(executable, ["doctor", "--json"], workdir=application_dir, extra_env=env)
    try:
        json.loads(doctor.stdout)
    except json.JSONDecodeError as exc:
        raise VerificationError("doctor --json did not return valid JSON.", exc.msg) from exc
    _run(executable, ["gui", "--smoke-test"], workdir=application_dir, extra_env=env)


def _read_user_path() -> tuple[str, int]:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, kind = winreg.QueryValueEx(key, "Path")
    except FileNotFoundError:
        return "", winreg.REG_SZ
    if not isinstance(value, str):
        raise VerificationError("The user PATH value is not a string.")
    return value, int(kind)


def _write_user_path(value: str, kind: int) -> None:
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "Environment") as key:
        winreg.SetValueEx(key, "Path", 0, kind, value)


def _uninstall_key_exists() -> bool:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY):
            return True
    except FileNotFoundError:
        return False


def _start_menu_group() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise VerificationError("APPDATA is not set; cannot locate the Start Menu.")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Dev ipa code"


def _path_contains(value: str, entry: Path) -> bool:
    wanted = os.path.normcase(os.path.normpath(str(entry))).strip('"')
    for part in value.split(";"):
        candidate = os.path.normcase(os.path.normpath(part.strip().strip('"'))).strip('"')
        if candidate and candidate == wanted:
            return True
    return False


def _wait_for(predicate: Callable[[], bool], *, timeout: float, description: str) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.25)
    raise VerificationError(f"Timed out waiting for {description}.")


def _run_installer(setup: Path, install_dir: Path, log_path: Path, tasks: str) -> None:
    # Pass raw values. Windows quotes the whole argument when the path contains
    # spaces; embedding additional quotes makes Inno Setup treat them literally.
    result = subprocess.run(
        [
            str(setup),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
            f"/DIR={install_dir}",
            f"/MERGETASKS={tasks}",
            f"/LOG={log_path}",
        ],
        cwd=setup.parent,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=300,
    )
    if result.returncode != 0:
        raise VerificationError(
            f"Installer failed with exit code {result.returncode}.",
            result.stdout + result.stderr,
        )


def _run_uninstaller(install_dir: Path) -> None:
    uninstaller = install_dir / UNINSTALLER_NAME
    if not uninstaller.is_file():
        raise VerificationError(f"Uninstaller is missing: {uninstaller}")
    result = subprocess.run(
        [
            str(uninstaller),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
        ],
        cwd=install_dir,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=300,
    )
    if result.returncode != 0:
        raise VerificationError(
            f"Uninstaller failed with exit code {result.returncode}.",
            result.stdout + result.stderr,
        )


def verify_installer(
    setup: Path,
    *,
    version: str,
    work_dir: Path,
    test_path: bool,
) -> None:
    """Exercise clean install, reinstall, GUI/CLI smoke tests, and uninstall."""

    install_dir = work_dir / "installed"
    logs = work_dir / "installer-logs"
    logs.mkdir(parents=True, exist_ok=True)
    data_dir = work_dir / "data"
    original_path, path_kind = _read_user_path()
    try:
        tasks = "addtopath" if test_path else "!addtopath,!desktopicon"
        _run_installer(setup, install_dir, logs / "install.log", tasks)
        _required(install_dir / "dsap.exe", "Installed dsap.exe")
        if not _uninstall_key_exists():
            raise VerificationError("Installer did not register an uninstall entry.")
        start_menu = _start_menu_group()
        if not start_menu.is_dir():
            raise VerificationError(f"Installer did not create the Start Menu group: {start_menu}")
        smoke_test_distribution(install_dir, version=version, data_dir=data_dir)

        # User data lives outside the install directory and must survive both
        # an in-place upgrade and uninstall.
        settings = data_dir / "gui-settings.json"
        settings.write_text('{"theme": "light", "language": "ja"}\n', encoding="utf-8")
        extension_marker = data_dir / "extensions" / "keep-me.txt"
        extension_marker.parent.mkdir(parents=True, exist_ok=True)
        extension_marker.write_text("keep\n", encoding="utf-8")

        if test_path:
            _wait_for(
                lambda: _path_contains(_read_user_path()[0], install_dir),
                timeout=30,
                description="PATH to contain the install directory",
            )
            path_value = os.path.expandvars(_read_user_path()[0])
            # Resolve dsap in a fresh cmd shell. CreateProcess resolves a bare
            # executable using the parent's PATH, so passing PATH in the child
            # environment alone would not test the new entry.
            command_prompt = Path(os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"))
            path_result = _run(
                command_prompt,
                ["/d", "/c", "dsap --version"],
                workdir=work_dir,
                extra_env={"PATH": path_value},
            )
            if f"{__project_name__} {version}" not in path_result.stdout:
                raise VerificationError(
                    "dsap.exe resolved through the updated PATH did not report the expected version.",
                    path_result.stdout,
                )

        # Reinstall in place: this exercises the upgrade path without changing
        # the install directory or user settings.
        _run_installer(setup, install_dir, logs / "upgrade.log", tasks)
        smoke_test_distribution(install_dir, version=version, data_dir=data_dir)

        _run_uninstaller(install_dir)
        _wait_for(
            lambda: not install_dir.exists(),
            timeout=120,
            description="the install directory to be removed",
        )
        if not settings.is_file():
            raise VerificationError(
                "Uninstall removed the user GUI settings outside the install directory."
            )
        if not extension_marker.is_file():
            raise VerificationError(
                "Uninstall removed the user extension directory outside the install directory."
            )
        _wait_for(
            lambda: not _uninstall_key_exists(),
            timeout=30,
            description="the uninstall registry entry to be removed",
        )
        _wait_for(
            lambda: not start_menu.exists(),
            timeout=30,
            description="the Start Menu group to be removed",
        )
        if test_path:
            _wait_for(
                lambda: not _path_contains(_read_user_path()[0], install_dir),
                timeout=30,
                description="PATH to be cleaned",
            )
    finally:
        _write_user_path(original_path, path_kind)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify release checksums, the portable ZIP, frozen CLI/GUI smoke tests, "
            "and optionally the installer lifecycle. No files are published."
        )
    )
    parser.add_argument("--release-dir", type=Path, default=DEFAULT_RELEASE_DIR)
    parser.add_argument("--version", default=__version__)
    parser.add_argument(
        "--portable-only",
        action="store_true",
        help="skip the installer lifecycle test",
    )
    parser.add_argument(
        "--no-path-test",
        action="store_true",
        help="install without changing the user PATH",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="keep the extracted/install test directory",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    release = Path(args.release_dir)
    try:
        _required(release / PORTABLE_NAME, "Portable archive")
        _required(release / "checksums.txt", "Checksum manifest")
        _required(release / "README.md", "Release README")
        _required(release / "LICENSE", "License")
        _required(release / "THIRD_PARTY_NOTICES.md", "Third-party notices")
        verify_checksums(release)

        if args.keep_temp:
            work_dir = Path(tempfile.mkdtemp(prefix="dsap-release-"))
            print(f"[INFO] Keeping verification directory: {work_dir}")
        else:
            work_dir = Path(tempfile.mkdtemp(prefix="dsap-release-"))

        try:
            portable_dir = extract_portable(release / PORTABLE_NAME, work_dir / "portable")
            smoke_test_distribution(
                portable_dir,
                version=args.version,
                data_dir=work_dir / "portable-data",
            )
            print("[OK] Portable archive layout, CLI, doctor, and GUI smoke test passed")

            if not args.portable_only:
                setup = _required(release / SETUP_NAME, "Installer")
                verify_installer(
                    setup,
                    version=args.version,
                    work_dir=work_dir,
                    test_path=not args.no_path_test,
                )
                print("[OK] Installer clean install, upgrade, PATH, CLI, GUI, and uninstall passed")
        finally:
            if not args.keep_temp:
                shutil.rmtree(work_dir, ignore_errors=True)
    except VerificationError as exc:
        print(f"[FAIL] {exc.message}", file=sys.stderr)
        if exc.hint:
            print(exc.hint, file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    print("[OK] All requested release checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
