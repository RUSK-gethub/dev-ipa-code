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

## SmartScreen warning

The installer is not code-signed. On first launch, Windows may show
"Windows protected your PC". This is expected for an unsigned build.

If you obtained the file from the expected source and its SHA-256 digest matches
`checksums.txt`, choose **More info** > **Run anyway**.

署名がないため、初回起動時に SmartScreen の警告が表示されることがあります。
配布元と `checksums.txt` の SHA-256 を確認したうえで、
**詳細情報** > **実行** を選んでください。SmartScreen や Microsoft Defender は
無効化しないでください。

## Verify

Before running the installer, compare its SHA-256 digest with `checksums.txt`:

```powershell
Get-FileHash .\Dev-ipa-code-Setup.exe -Algorithm SHA256
Get-Content .\checksums.txt
```

The repository helper can verify a whole directory when Python and the source
checkout are available:

```powershell
python scripts\generate_release_checksums.py . --output checksums.txt --verify
```

A matching digest proves integrity only; it does not prove who built the
artifact. The installer is not code-signed.

When publishing a GitHub Release, include the SHA-256 digests from
`checksums.txt` (installer, portable archive, package files, and `checksums.txt`)
in the GitHub Release body as well as attaching the manifest.

## Automatic update (current development builds)

The v0.14.0 development build includes `dsap update` (the published v0.13.0
artifacts do not):

```powershell
dsap update --check
dsap update
```

It checks the latest GitHub Release, asks for user confirmation, downloads the
asset and `checksums.txt`, verifies SHA-256, and applies the update only after
verification. The portable route keeps a backup and rolls back on failure; the
installer route launches the verified setup silently. There is no background
download or silent update.

## Limits

- No code signing, provisioning, notarization, App Store validation, or device
  installation. Signing and device transfer are separate steps.
- `dsap inspect` is structural only; it does not verify signatures, provisioning,
  or device behavior.
- The published v0.13.0 release has no automatic update command. Current
  development builds have `dsap update` with user confirmation, SHA-256
  verification, and portable backup/rollback.
- Builds produce an unsigned IPA, not an installable app.
- Build pipeline, compiler, linker, extension-provided, and terminal output is
  not translated.
- The artifacts were built locally unless a CI run or GitHub Release explicitly
  says otherwise. Before publishing a release, include the SHA-256 values from
  `checksums.txt` in the GitHub Release body; the digests prove integrity only.
