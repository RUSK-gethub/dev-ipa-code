# v0.13.0 Implementation Report

> Historical record: this report documents the v0.13.0 implementation and its
> release preparation. Later changes, including v0.14.0 development work, are
> tracked in `CHANGELOG.md` and the other project documentation.

## Summary

Phase 13 implements the Windows installer and portable distribution. It freezes
the tested `dsap` CLI and PySide6 GUI with PyInstaller, adds a console-free GUI
launcher, packages a per-user Inno Setup installer and a portable ZIP, and
verifies the release lifecycle with SHA-256 checksums.

- Version: `0.13.0`
- Status: implemented, verified locally, and published as v0.13.0
- Publication state: published on GitHub Releases on 2026-12-13 with unsigned
  `Dev-ipa-code-Setup.exe`, `Dev-ipa-code-Portable.zip`, and `checksums.txt`;
  the tag-triggered draft release workflow ran successfully for `v0.13.0`
- Artifact location: local `release/` directory during preparation (ignored by
  Git); published assets are on GitHub Releases

## Artifacts

A local build produced:

| Artifact | Approximate size | Purpose |
|---|---:|---|
| `Dev-ipa-code-Setup.exe` | 36.6 MB | per-user Windows installer |
| `Dev-ipa-code-Portable.zip` | 50.4 MB | extract-and-run CLI/GUI distribution |
| `dev_ipa_code-0.13.0-py3-none-any.whl` | 223 KB | Python wheel |
| `dev_ipa_code-0.13.0.tar.gz` | 414 KB | Python source distribution |
| `checksums.txt` | 616 bytes | combined SHA-256 manifest |
| `README.md` | 2.1 KB | release notes for the local directory |
| `LICENSE` | 35 KB | GPL-3.0-only text |
| `THIRD_PARTY_NOTICES.md` | 5.9 KB | component and license inventory |

The installer and portable archive contain the same frozen application:
`dsap.exe`, `Dev-ipa-code.exe`, `_internal/` with Python 3.11, PySide6,
pydantic, and pydantic-core, plus `LICENSE`, `THIRD_PARTY_NOTICES.md`,
`THIRD_PARTY_LICENSES/`, `CHANGELOG.md`, and `PORTABLE_README.txt`.

## Implementation

### Frozen CLI

`installer/entrypoint.py` is a thin wrapper around
`dsap.cli.main.entrypoint`. PyInstaller runs in one-folder mode with a Windows
version resource generated from `dsap.__version__`. Development-only modules
(`pytest`, `mypy`, `ruff`, `setuptools`, `pkg_resources`) and unused Qt modules
(Qml, Quick, WebEngine, Pdf) are excluded. The CLI remains the single argument
parser and command dispatcher.

### GUI launcher

`installer/gui_launcher.cs` is a small .NET Framework WinForms launcher compiled
with `csc.exe` as `Dev-ipa-code.exe`. It starts `dsap.exe gui` with
`CreateNoWindow` so a normal GUI launch does not open a console window. It shows
an error dialog if the frozen CLI is missing or exits with a non-zero code.

### Installer

`installer/dev-ipa-code.iss` uses Inno Setup 6 and:

- installs per user under `%LOCALAPPDATA%\Programs\Dev ipa code` by default
- requires Windows 10 or later on x64-compatible systems
- creates Start Menu shortcuts and an optional desktop shortcut
- adds the install directory to the current user's `PATH` only when the
  default-checked task is selected, prepending it so the installed `dsap` wins
  over an older copy
- registers a standard uninstaller and removes its `PATH` entry and Start Menu
  group on uninstall
- intentionally leaves `%APPDATA%\dev-ipa-code` settings and extensions intact
- uses a fixed application ID so a reinstall upgrades the same installation
- is unsigned

The Start Menu GUI shortcut and post-install launch use the windowed launcher.
A separate command-prompt shortcut opens `cmd.exe` with the installed directory
as its working directory.

### Portable archive

`scripts/build_windows_distribution.py` stages one `Dev-ipa-code` directory,
renders the versioned portable readme, and writes a ZIP with a validated
single top-level directory and no symlinks. The portable build does not modify
`PATH` or the registry. Settings still default to `%APPDATA%\dev-ipa-code`;
`DSAP_GUI_SETTINGS` and `DSAP_EXTENSIONS_DIR` redirect them.

### Checksums

The build script copies the wheel and sdist into `release/` when
`--include-dist` is used, then calls the existing
`scripts/generate_release_checksums.py` helper to write and verify one combined
SHA-256 `checksums.txt`. The release workflow attaches that manifest instead of
maintaining separate package and Windows manifests.

### Verification

`scripts/verify_windows_release.py` checks:

- the combined checksum manifest
- one safe top-level portable directory, required executables and documents,
  the Python runtime, PySide6, and pydantic
- frozen `dsap --version`, `--help`, `doctor --json`, and `gui --smoke-test`
- silent clean install and in-place reinstall
- `PATH` addition, a fresh `cmd.exe` resolving `dsap` through `PATH`, and
  `PATH` cleanup
- CLI and GUI startup from the installed directory
- user settings and extension data retention through upgrade and uninstall
- Start Menu group and uninstall registry entry creation and removal
- uninstaller removal of the install directory

The test saves and restores the current user's `PATH` in a `finally` block.

### CI and release workflow

CI now has a separate `windows-distribution` job that installs Inno Setup 6 and
the `packaging` extra, builds the package and Windows distribution, runs the
release verification, and uploads `release/` as a workflow artifact. The
tag-triggered draft release workflow performs the same build and verification,
smoke-tests the wheel, and attaches the installer, portable archive, wheel,
sdist, documents, and `checksums.txt` to a **draft** release.

### License ledger

The frozen distribution bundles Python and the PyInstaller bootloader, so their
license texts and notices were added under `THIRD_PARTY_LICENSES/python/` and
`THIRD_PARTY_LICENSES/pyinstaller/`. The CI ledger check now requires them.

## Verification results

Run on Windows 10.0.26300 with Python 3.11.0:

| Check | Result |
|---|---|
| Ruff lint | passed |
| Ruff format check | passed, 228 files |
| mypy | passed, 123 source files |
| Full pytest | 596 passed, 3 skipped |
| GUI pytest | 124 passed |
| License ledger | passed |
| GitHub link check | passed |
| Version check | `0.13.0` |
| Package build | wheel and sdist built |
| PyInstaller | 6.22.3 one-folder build succeeded |
| Inno Setup | 6.7.3 installer compiled |
| Release checksum verification | passed |
| Portable layout and frozen smoke tests | passed |
| Installer clean install, reinstall, `PATH`, CLI, GUI, data retention, Start Menu, registry, uninstall | passed |
| Windowed launcher process | stayed running and started `dsap.exe gui` |

The three pytest skips are the pre-existing Windows file-symlink privilege
limitations, not Phase 13 failures. PyInstaller's warning file lists missing
Unix-only or optional modules; the frozen CLI, GUI smoke test, and launcher were
verified after the build.

## Limits

- The published v0.13.0 assets are unsigned, and the release body does not
  include a SHA-256 section. Verify downloads against the attached
  `checksums.txt`.
- No cross-version upgrade was tested because no earlier installer exists. The
  in-place reinstall path was tested with the same installer and preserved user
  data.
- The installer is unsigned; Windows SmartScreen warnings are expected.
- No code signing, provisioning, notarization, App Store validation, or device
  installation is provided.
- v0.13.0 has no automatic update mechanism.
- The GUI launcher requires .NET Framework 4.x, which is included with supported
  Windows versions.
- No real Apple compiler, linker, or SDK run was possible on this machine. The
  frozen build does not change the build pipeline's existing toolchain limits.
- `dsap licenses` remains unimplemented.
- Build pipeline, compiler, linker, extension-provided, and terminal output is
  not translated.

## Reproduction

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui,packaging]"
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\build_windows_distribution.py --include-dist
.\.venv\Scripts\python.exe scripts\verify_windows_release.py
```

Inno Setup 6 is required. Set `INNO_SETUP_ISCC` or pass `--iscc` when `ISCC.exe`
is not in a standard location. The .NET Framework compiler (`csc.exe`) is
located automatically; set `CSC` or pass `--csc` if needed.
