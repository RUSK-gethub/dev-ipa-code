# Installer

Phase 13 implements the Windows installer, portable archive, and release
checksums. v0.13.0 is published on GitHub Releases; the current local source is
the unreleased v0.14.0 development build, which adds `dsap update` and the
release-body checksum procedure below. The build script never signs, tags,
uploads, or publishes anything.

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
    dev_ipa_code-0.14.0-py3-none-any.whl
    dev_ipa_code-0.14.0.tar.gz
    checksums.txt
    README.md
    LICENSE
    THIRD_PARTY_NOTICES.md
```

`release/` is ignored by Git. The script never signs, uploads, tags, or
publishes anything.

## Auto-update (v0.14.0 development build)

The installed distribution includes `dsap.exe`, which provides `dsap update`:

```powershell
dsap update --check
dsap update
dsap update --asset portable --install-dir C:\Tools\Dev-ipa-code
dsap update --asset installer --run-installer
```

- Checks the latest GitHub Release (`/releases/latest`) and compares SemVer
  versions. There is no startup or background polling/download.
- Asks for user confirmation before downloading. Non-interactive use requires
  `--yes`; `--json` without `--yes` only reports the available update.
- Downloads the release's `checksums.txt` and the selected asset, then verifies
  SHA-256 before applying anything. A mismatch exits with code 4 and leaves the
  existing installation unchanged.
- Portable updates (`--install-dir`) copy the existing installation to
  `<install-dir>.update-backup` and replace files atomically; a failure restores
  the original installation. Archives are checked for traversal, symlinks, and
  missing `dsap.exe`.
- Installer updates launch the verified `Dev-ipa-code-Setup.exe` with silent
  Inno Setup arguments. The installer's own upgrade logic handles files; the
  explicit backup/rollback is for the portable path.
- The SHA-256 manifest is fetched from the same GitHub Release, so matching
  proves integrity against that release, not signer identity.

The published v0.13.0 artifacts do not include `dsap update`. See
[`docs/update.md`](../docs/update.md) for the full flow.

## Release procedure

The release workflow only creates a **draft** GitHub Release. A human must
review and publish it. Before publishing:

1. Verify the draft's assets against `release/checksums.txt`.
2. Add the SHA-256 digests from `release/checksums.txt` (installer, portable
   archive, wheel, sdist, and `checksums.txt`) to the GitHub Release body in a
   `SHA-256` section.
3. State in the body that the digests prove integrity only, that the binaries
   are unsigned, and that signing/device installation are separate steps.
4. Publish only after verifying the release contents through a trusted channel.

Do not publish a release from local automation, and do not create or upload
release assets as part of a normal build or test run.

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

- The installer and portable archive are unsigned; SmartScreen warnings are
  expected.
- `dsap update` is present in v0.14.0 development builds, not in the published
  v0.13.0 artifacts. Updates are only downloaded after user confirmation and
  SHA-256 verification; there is no silent background update.
- No code signing, notarization, provisioning, App Store validation, or device
  installation is provided. Signing and device transfer are separate steps.
- `dsap inspect` is structural only and does not verify signatures or device
  behavior.
- No public release is created by local builds. Release drafts are created only
  by the tag-triggered CI workflow and require human review/publication; include
  SHA-256 digests in the release body before publishing.
