"""Build the frozen Windows distribution, portable archive, and installer.

The script is intentionally a thin orchestrator: PyInstaller freezes the tested
``dsap`` CLI, the C# launcher starts the GUI without a console window, Inno Setup
wraps the staged files into a per-user installer, and the existing release
checksum helper hashes the result.  It does not sign anything or publish a
release.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from string import Template

from dsap import __project_name__, __version__

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUILD_DIR = ROOT / "build" / "windows"
DEFAULT_RELEASE_DIR = ROOT / "release"
STAGE_NAME = "Dev-ipa-code"
APP_EXE = "dsap.exe"
GUI_EXE = "Dev-ipa-code.exe"
SETUP_NAME = "Dev-ipa-code-Setup.exe"
PORTABLE_NAME = "Dev-ipa-code-Portable.zip"
EXCLUDED_MODULES = (
    "_pytest",
    "mypy",
    "mypy_extensions",
    "pkg_resources",
    "pytest",
    "ruff",
    "setuptools",
    "PySide6.QtNetwork",
    "PySide6.QtOpenGL",
    "PySide6.QtPdf",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets",
)


class DistributionError(RuntimeError):
    """A distribution build step failed with an actionable message."""

    def __init__(self, message: str, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


@dataclass(frozen=True)
class DistributionPaths:
    """Files and directories used by one distribution build."""

    build_dir: Path
    release_dir: Path
    stage_dir: Path
    pyinstaller_dist: Path
    pyinstaller_work: Path
    launcher_exe: Path
    log_path: Path
    installer_script: Path
    entrypoint: Path
    launcher_source: Path
    portable_readme: Path
    release_readme: Path


def distribution_paths(
    *,
    build_dir: Path = DEFAULT_BUILD_DIR,
    release_dir: Path = DEFAULT_RELEASE_DIR,
) -> DistributionPaths:
    """Return the standard paths without touching the filesystem."""

    build = Path(build_dir)
    release = Path(release_dir)
    return DistributionPaths(
        build_dir=build,
        release_dir=release,
        stage_dir=build / "stage" / STAGE_NAME,
        pyinstaller_dist=build / "pyinstaller-dist",
        pyinstaller_work=build / "pyinstaller-work",
        launcher_exe=build / "launcher" / GUI_EXE,
        log_path=build / "pyinstaller.log",
        installer_script=ROOT / "installer" / "dev-ipa-code.iss",
        entrypoint=ROOT / "installer" / "entrypoint.py",
        launcher_source=ROOT / "installer" / "gui_launcher.cs",
        portable_readme=ROOT / "installer" / "PORTABLE_README.txt",
        release_readme=ROOT / "installer" / "RELEASE_README.md",
    )


def find_iscc(explicit: Path | None = None) -> Path:
    """Find the Inno Setup command-line compiler or raise a clear error."""

    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env_value = os.environ.get("INNO_SETUP_ISCC")
    if env_value:
        candidates.append(Path(env_value))
    for name in ("ISCC", "iscc"):
        located = shutil.which(name)
        if located:
            candidates.append(Path(located))
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Programs" / "Inno Setup 6" / "ISCC.exe")
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(variable)
        if base:
            candidates.append(Path(base) / "Inno Setup 6" / "ISCC.exe")

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise DistributionError(
        "Inno Setup 6 ISCC.exe was not found.",
        "Install Inno Setup 6 or set INNO_SETUP_ISCC to the compiler path.",
    )


def find_csc(explicit: Path | None = None) -> Path:
    """Find the .NET Framework C# compiler used for the GUI launcher."""

    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env_value = os.environ.get("CSC")
    if env_value:
        candidates.append(Path(env_value))
    located = shutil.which("csc")
    if located:
        candidates.append(Path(located))
    windows_dir = os.environ.get("WINDIR", r"C:\Windows")
    for framework in ("Framework64", "Framework"):
        candidates.append(
            Path(windows_dir) / "Microsoft.NET" / framework / "v4.0.30319" / "csc.exe"
        )

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise DistributionError(
        "The .NET Framework C# compiler (csc.exe) was not found.",
        "Enable .NET Framework 4.x or set CSC to csc.exe.",
    )


def numeric_version(version: str) -> tuple[int, int, int, int]:
    """Return a four-part numeric tuple for Windows version resources."""

    parts = version.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise DistributionError(f"Version must be MAJOR.MINOR.PATCH, got {version!r}.")
    major, minor, patch = (int(part) for part in parts)
    return major, minor, patch, 0


def write_version_file(path: Path, version: str) -> None:
    """Write a PyInstaller Windows version resource for ``dsap.exe``."""

    major, minor, patch, build = numeric_version(version)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, {patch}, {build}),
    prodvers=({major}, {minor}, {patch}, {build}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0),
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          '040904B0',
          [
            StringStruct('CompanyName', 'RUSK'),
            StringStruct('FileDescription', {__project_name__!r}),
            StringStruct('FileVersion', '{version}'),
            StringStruct('InternalName', 'dsap'),
            StringStruct('LegalCopyright', 'Copyright (C) 2026 RUSK'),
            StringStruct('OriginalFilename', 'dsap.exe'),
            StringStruct('ProductName', {__project_name__!r}),
            StringStruct('ProductVersion', '{version}'),
          ],
        )
      ]
    ),
    VarFileInfo([VarStruct('Translation', [1033, 1200])]),
  ],
)
""",
        encoding="utf-8",
    )


def pyinstaller_command(paths: DistributionPaths, *, version: str) -> list[str]:
    """Return the PyInstaller command for the frozen CLI."""

    version_file = paths.build_dir / "dsap-version.txt"
    write_version_file(version_file, version)
    icon_file = ROOT / "ide" / "resources" / "app.ico"
    resources_dir = ROOT / "ide" / "resources"
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--console",
        "--noupx",
        "--log-level=INFO",
        "--name",
        "dsap",
        "--paths",
        str(ROOT),
        "--icon",
        str(icon_file),
        "--add-data",
        f"{resources_dir}{os.pathsep}ide/resources",
        "--distpath",
        str(paths.pyinstaller_dist),
        "--workpath",
        str(paths.pyinstaller_work),
        "--specpath",
        str(paths.pyinstaller_work),
        "--version-file",
        str(version_file),
    ]
    for module in EXCLUDED_MODULES:
        command.extend(["--exclude-module", module])
    command.append(str(paths.entrypoint))
    return command


def run_logged(command: list[str], *, log_path: Path, cwd: Path = ROOT) -> None:
    """Run a command, keep its full log, and report a short failure tail."""

    log_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    log_path.write_text(
        "$ " + " ".join(command) + "\n\n" + result.stdout + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != 0:
        tail = "\n".join((result.stdout + result.stderr).splitlines()[-20:])
        raise DistributionError(
            f"Command failed with exit code {result.returncode}: {' '.join(command)}",
            f"See {log_path}. Last output:\n{tail}",
        )


def compile_launcher(csc: Path, source: Path, output: Path, *, log_path: Path) -> None:
    """Compile the tiny windowed GUI launcher with the .NET Framework compiler."""

    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(csc),
        "/nologo",
        "/target:winexe",
        "/platform:anycpu",
        f"/out:{output}",
        f"/win32icon:{ROOT / 'ide' / 'resources' / 'app.ico'}",
        "/r:System.Windows.Forms.dll",
        str(source),
    ]
    run_logged(command, log_path=log_path)


def render_template(source: Path, destination: Path, *, version: str) -> None:
    """Copy a release text template with its version placeholder replaced."""

    destination.parent.mkdir(parents=True, exist_ok=True)
    text = Template(source.read_text(encoding="utf-8")).substitute(
        version=version,
        project=__project_name__,
    )
    destination.write_text(text, encoding="utf-8")


def copy_tree_contents(source: Path, destination: Path) -> None:
    """Replace ``destination`` with the contents of ``source``."""

    if not source.is_dir():
        raise DistributionError(f"Distribution directory not found: {source}")
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)


def stage_distribution(paths: DistributionPaths, *, version: str) -> Path:
    """Assemble the directory shipped by the ZIP and installer."""

    frozen = paths.pyinstaller_dist / "dsap"
    copy_tree_contents(frozen, paths.stage_dir)
    if not (paths.stage_dir / APP_EXE).is_file():
        raise DistributionError(f"Frozen {APP_EXE} is missing from {paths.stage_dir}.")
    if not paths.launcher_exe.is_file():
        raise DistributionError(f"GUI launcher is missing: {paths.launcher_exe}")
    shutil.copy2(paths.launcher_exe, paths.stage_dir / GUI_EXE)

    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "CHANGELOG.md"):
        source = ROOT / name
        if not source.is_file():
            raise DistributionError(f"Required distribution file is missing: {source}")
        shutil.copy2(source, paths.stage_dir / name)

    licenses = ROOT / "THIRD_PARTY_LICENSES"
    if not licenses.is_dir():
        raise DistributionError(f"Third-party license directory is missing: {licenses}")
    if (paths.stage_dir / "THIRD_PARTY_LICENSES").exists():
        shutil.rmtree(paths.stage_dir / "THIRD_PARTY_LICENSES")
    shutil.copytree(licenses, paths.stage_dir / "THIRD_PARTY_LICENSES")

    render_template(
        paths.portable_readme,
        paths.stage_dir / "PORTABLE_README.txt",
        version=version,
    )
    return paths.stage_dir


def create_portable_zip(stage_dir: Path, output: Path) -> Path:
    """Create a deterministic-order ZIP with one top-level directory."""

    output.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(
        (path for path in stage_dir.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(stage_dir).as_posix().casefold(),
    )
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            relative = path.relative_to(stage_dir)
            info = zipfile.ZipInfo.from_file(path, f"{STAGE_NAME}/{relative.as_posix()}")
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with path.open("rb") as stream:
                archive.writestr(info, stream.read())
    return output


def compile_installer(
    iscc: Path,
    paths: DistributionPaths,
    *,
    version: str,
) -> Path:
    """Compile the Inno Setup installer into the release directory."""

    paths.release_dir.mkdir(parents=True, exist_ok=True)
    command = [
        str(iscc),
        "/Qp",
        f"/DSourceDir={paths.stage_dir}",
        f"/DOutputDir={paths.release_dir}",
        f"/DMyAppVersion={version}",
        str(paths.installer_script),
    ]
    run_logged(command, log_path=paths.build_dir / "iscc.log")
    setup = paths.release_dir / SETUP_NAME
    if not setup.is_file():
        raise DistributionError(f"Inno Setup did not create {setup}.")
    return setup


def copy_package_artifacts(dist_dir: Path, release_dir: Path) -> list[Path]:
    """Copy built wheel and sdist files into the release directory."""

    copied: list[Path] = []
    for pattern in ("*.whl", "*.tar.gz"):
        for source in sorted(dist_dir.glob(pattern)):
            destination = release_dir / source.name
            shutil.copy2(source, destination)
            copied.append(destination)
    if not copied:
        raise DistributionError(
            f"No wheel or sdist was found in {dist_dir}.",
            "Run 'python -m build' first or omit --include-dist.",
        )
    return copied


def generate_checksums(release_dir: Path) -> Path:
    """Generate and verify checksums with the existing release helper."""

    script = ROOT / "scripts" / "generate_release_checksums.py"
    output = release_dir / "checksums.txt"
    for extra in ((), ("--verify",)):
        command = [
            sys.executable,
            str(script),
            str(release_dir),
            "--output",
            str(output),
            *extra,
        ]
        result = subprocess.run(
            command,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise DistributionError(
                f"Checksum step failed: {' '.join(command)}",
                result.stdout + result.stderr,
            )
    return output


def build_distribution(
    *,
    build_dir: Path,
    release_dir: Path,
    skip_pyinstaller: bool = False,
    skip_installer: bool = False,
    include_dist: bool = False,
    iscc: Path | None = None,
    csc: Path | None = None,
) -> list[Path]:
    """Run every requested build step and return the release artifacts."""

    if os.name != "nt":
        raise DistributionError("The Windows distribution can only be built on Windows.")

    paths = distribution_paths(build_dir=build_dir, release_dir=release_dir)
    paths.build_dir.mkdir(parents=True, exist_ok=True)
    if paths.release_dir.exists():
        shutil.rmtree(paths.release_dir)
    paths.release_dir.mkdir(parents=True, exist_ok=True)

    compiler = find_csc(csc)
    compile_launcher(
        compiler,
        paths.launcher_source,
        paths.launcher_exe,
        log_path=paths.build_dir / "csc.log",
    )

    if not skip_pyinstaller:
        command = pyinstaller_command(paths, version=__version__)
        run_logged(command, log_path=paths.log_path)

    stage = stage_distribution(paths, version=__version__)
    portable = create_portable_zip(stage, paths.release_dir / PORTABLE_NAME)

    artifacts: list[Path] = [portable]
    if not skip_installer:
        artifacts.append(compile_installer(find_iscc(iscc), paths, version=__version__))

    render_template(
        paths.release_readme,
        paths.release_dir / "README.md",
        version=__version__,
    )
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(ROOT / name, paths.release_dir / name)

    if include_dist:
        artifacts.extend(copy_package_artifacts(ROOT / "dist", paths.release_dir))

    generate_checksums(paths.release_dir)
    artifacts.extend(
        path
        for path in (
            paths.release_dir / "README.md",
            paths.release_dir / "LICENSE",
            paths.release_dir / "THIRD_PARTY_NOTICES.md",
            paths.release_dir / "checksums.txt",
        )
        if path.is_file()
    )
    return artifacts


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build the frozen Windows CLI/GUI, portable ZIP, and per-user installer. "
            "Artifacts are written to release/ and are not published."
        )
    )
    parser.add_argument("--build-dir", type=Path, default=DEFAULT_BUILD_DIR)
    parser.add_argument("--release-dir", type=Path, default=DEFAULT_RELEASE_DIR)
    parser.add_argument(
        "--skip-pyinstaller",
        action="store_true",
        help="reuse the existing PyInstaller output under the build directory",
    )
    parser.add_argument(
        "--skip-installer",
        action="store_true",
        help="build only the portable distribution",
    )
    parser.add_argument(
        "--include-dist",
        action="store_true",
        help="copy dist/*.whl and dist/*.tar.gz into the release directory",
    )
    parser.add_argument("--iscc", type=Path, help="path to Inno Setup ISCC.exe")
    parser.add_argument("--csc", type=Path, help="path to the .NET Framework csc.exe")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        artifacts = build_distribution(
            build_dir=args.build_dir,
            release_dir=args.release_dir,
            skip_pyinstaller=args.skip_pyinstaller,
            skip_installer=args.skip_installer,
            include_dist=args.include_dist,
            iscc=args.iscc,
            csc=args.csc,
        )
    except DistributionError as exc:
        print(f"[FAIL] {exc.message}", file=sys.stderr)
        if exc.hint:
            print(f"Hint: {exc.hint}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print(f"[OK] Built {len(artifacts)} release artifact(s) in {args.release_dir}")
    for artifact in artifacts:
        print(f"  {artifact.name} ({artifact.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
