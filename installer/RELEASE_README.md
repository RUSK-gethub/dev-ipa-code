# Dev ipa code $version release artifacts

This directory contains the local Windows distribution for Dev ipa code
$version. Nothing here has been signed or published.

## Artifacts

| File | Purpose |
|---|---|
| `Dev-ipa-code-Setup.exe` | Per-user Windows installer; no administrator rights required |
| `Dev-ipa-code-Portable.zip` | Extract-and-run portable CLI/GUI distribution |
| `dev_ipa_code-$version-py3-none-any.whl` | Python wheel, when built with `--include-dist` |
| `dev_ipa_code-$version.tar.gz` | Python source distribution, when built with `--include-dist` |
| `checksums.txt` | SHA-256 digests for every artifact in this directory |
| `LICENSE` | GPL-3.0-only license text |
| `THIRD_PARTY_NOTICES.md` | Third-party component and license inventory |

The installer and portable archive contain the frozen Python runtime, PySide6,
pydantic, the PyInstaller bootloader, and their license texts.

## Installer behaviour

- Installs under `%LOCALAPPDATA%\Programs\Dev ipa code` by default.
- Adds the install directory to the current user's PATH only when the optional
  **Add dsap to the user PATH** task is selected.
- Creates Start Menu shortcuts and an optional desktop shortcut.
- Registers a standard uninstaller. User settings and extensions under
  `%APPDATA%\dev-ipa-code` are intentionally not removed.
- The installer is unsigned; Windows may show a SmartScreen warning.
- The GUI launcher requires .NET Framework 4.x, which is included with
  supported Windows versions.

## Verify

From this directory:

```powershell
python scripts\generate_release_checksums.py . --output checksums.txt --verify
```

Or use any SHA-256 tool and compare against `checksums.txt`.

## Limits

- No code signing, provisioning, notarization, App Store validation, or device
  installation.
- No automatic update mechanism.
- Builds produce an unsigned IPA, not an installable app.
- Build pipeline, compiler, linker, extension-provided, and terminal output is
  not translated.
- The artifacts were built locally unless a CI run or GitHub Release explicitly
  says otherwise.
