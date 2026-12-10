# Installer

Phase 13 implements the Windows installer, portable archive, and release
checksums. The artifacts are built and validated locally; no GitHub Release or
public download is published yet.

## Sources

| File | Purpose |
|---|---|
| `entrypoint.py` | PyInstaller entry point for the frozen `dsap.exe` CLI |
| `gui_launcher.cs` | Console-free launcher that starts `dsap.exe gui` |
| `dev-ipa-code.iss` | Inno Setup 6 per-user installer script |
| `PORTABLE_README.txt` | Version-templated readme placed in the portable archive |
| `RELEASE_README.md` | Version-templated readme placed in the release directory |

## Build

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui,packaging]"
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\build_windows_distribution.py --include-dist
.\.venv\Scripts\python.exe scripts\verify_windows_release.py
```

Requirements:

- Windows 10 or Windows 11, 64-bit
- Inno Setup 6 (`ISCC.exe`); set `INNO_SETUP_ISCC` or pass `--iscc` if it is not
  in a standard location
- .NET Framework 4.x `csc.exe`; set `CSC` or pass `--csc` if needed
- PySide6 installed through the `gui` extra so the frozen GUI is complete

`--skip-pyinstaller` reuses an existing PyInstaller output under the build
directory. `--skip-installer` builds only the portable archive and checksums.
`--include-dist` copies the wheel and sdist into the release directory before
hashing.

## Release layout

```text
release/
    Dev-ipa-code-Setup.exe
    Dev-ipa-code-Portable.zip
    dev_ipa_code-0.13.0-py3-none-any.whl
    dev_ipa_code-0.13.0.tar.gz
    checksums.txt
    README.md
    LICENSE
    THIRD_PARTY_NOTICES.md
```

`release/` is ignored by Git. The script never signs, uploads, tags, or
publishes anything.

## Validation

`scripts/verify_windows_release.py` verifies:

- SHA-256 checksums with the shared release helper
- one safe top-level directory in the portable ZIP
- required executables, documents, Python runtime, PySide6, and pydantic
- frozen `dsap --version`, `--help`, `doctor --json`, and `gui --smoke-test`
- clean silent install and in-place reinstall
- registry uninstall entry and Start Menu group creation
- optional `PATH` addition and removal
- CLI and GUI behavior from the installed directory
- retention of `%APPDATA%\dev-ipa-code` settings and extensions through upgrade
  and uninstall
- uninstaller removal of the install directory, registry entry, and Start Menu
  group

The test temporarily edits the current user's `PATH` and restores it. Use
`--no-path-test` to skip that part, `--portable-only` to skip the installer
lifecycle, and `--keep-temp` to inspect extracted or installed files.

## Limits

- The installer is unsigned; SmartScreen warnings are expected.
- No automatic update, code signing, notarization, provisioning, App Store
  validation, or device installation is provided.
- No public release exists until a human uploads the artifacts and publishes the
  draft release.
