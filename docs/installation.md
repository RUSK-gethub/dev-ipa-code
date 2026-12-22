# Installation

## v0.13.0 Windows installer, portable distribution, and v0.14.0 development additions

The latest public release is v0.13.0, available on GitHub Releases with two
Windows distribution formats:

- `Dev-ipa-code-Setup.exe` - a per-user installer
- `Dev-ipa-code-Portable.zip` - an extract-and-run archive

The current source tree is the unreleased v0.14.0 development build. Its
Windows artifacts are built and verified locally in `release/` but not yet
published. v0.14.0 adds `dsap update` (see [Automatic update](#automatic-update))
and the documentation listed in [Documentation](README.md). You can also use the
source installation below or build the distribution from a checkout.

SHA-256 for the prepared (unpublished) v0.14.0 Windows artifacts, from the local
`release/checksums.txt`:

| File | SHA-256 |
|---|---|
| `Dev-ipa-code-Setup.exe` | `340659cc19792d6d0d09b51f12290cb994b3dc24e77c2fda2560ce771606fdeb` |
| `Dev-ipa-code-Portable.zip` | `2b51bcdae05514569162c7e887778803bd3f145043903c05e0fb498d074aa995` |

`checksums.txt` also lists the Python wheel, sdist, and release documents.

### Requirements

- Windows 10 or Windows 11, 64-bit
- No Python installation is required for the frozen installer or portable build
- The windowed GUI launcher uses the .NET Framework 4.x included with supported
  Windows versions
- An iPhoneOS SDK and compatible compilers are needed only for compilation,
  linking, and IPA creation; project analysis and structural IPA inspection do
  not require an Apple SDK

### Installer

Run `Dev-ipa-code-Setup.exe` and choose the install directory. The default is:

```text
%LOCALAPPDATA%\Programs\Dev ipa code
```

The installer:

- does not require administrator rights
- shows setup text in English or Japanese according to the Windows UI language
- creates Start Menu shortcuts by default
- can create a desktop shortcut
- can add the install directory to the current user's `PATH` (selected by
  default on first install)
- registers a standard uninstaller
- preserves user settings and extensions under `%APPDATA%\dev-ipa-code` during
  upgrade and uninstall
- is unsigned, so Windows SmartScreen may show a warning

#### SmartScreen warning

The installer is unsigned, so Windows may show "Windows protected your PC" on
first launch. This is expected for an unsigned build. After confirming the
download source and the SHA-256 digest in `checksums.txt`, choose
**More info** > **Run anyway** (Japanese UI: **詳細情報** > **実行**). Do not
disable SmartScreen or Microsoft Defender.

Launch the GUI from the Start Menu or run the installed `Dev-ipa-code.exe`. Use
`dsap.exe` for the CLI, either from its full path or from a new terminal after
the optional `PATH` change.

Uninstall through **Settings > Apps > Installed apps** or the Start Menu
uninstall shortcut.

### Portable archive

Extract `Dev-ipa-code-Portable.zip` to a directory you control. The archive has
one top-level `Dev-ipa-code` directory. It does not modify `PATH` or the
registry.

```powershell
Expand-Archive .\Dev-ipa-code-Portable.zip -DestinationPath C:\Tools
cd C:\Tools\Dev-ipa-code
.\Dev-ipa-code.exe
.\dsap.exe --version
.\dsap.exe doctor
```

Portable settings and extensions still live under `%APPDATA%\dev-ipa-code` by
default. Redirect them before launching with:

```powershell
$env:DSAP_GUI_SETTINGS = "$PWD\data\gui-settings.json"
$env:DSAP_EXTENSIONS_DIR = "$PWD\data\extensions"
```

### Release checksums

A distribution directory built by the Phase 13 script contains `checksums.txt`
covering the installer, portable archive, Python wheel and sdist (when included),
and the release documents. Compare an artifact with the manifest directly:

```powershell
Get-FileHash .\release\Dev-ipa-code-Setup.exe -Algorithm SHA256
Get-Content .\release\checksums.txt
```

Alternatively, verify the whole directory with the tested helper when Python and
the source checkout are available:

```powershell
python scripts\generate_release_checksums.py release --output release\checksums.txt --verify
```

The manifest is SHA-256 in `DIGEST  FILE` format. A matching digest proves
integrity only; it does not prove who built or signed the artifact. The installer
is not code-signed. A self-signed certificate does not remove SmartScreen
warnings. Removing the warning requires a trusted code-signing certificate and
reputation; free open-source signing programs generally require a public source
repository and CI-based builds.

### Automatic update

The prepared v0.14.0 Windows distribution includes `dsap update` (the published
v0.13.0 artifacts do not). It checks the latest GitHub Release through the API,
compares versions,
and requires user confirmation before downloading. It fetches `checksums.txt`
and the selected release asset, verifies SHA-256, and applies the update only
after verification succeeds.

```powershell
dsap update --check
dsap update
dsap update --asset portable --install-dir C:\Tools\Dev-ipa-code
dsap update --asset installer --run-installer
```

- `--check` only reports whether an update exists.
- Without `--yes`, non-interactive use fails instead of assuming consent.
  `--json` without `--yes` only reports the available update.
- `--install-dir` applies `Dev-ipa-code-Portable.zip` with a backup in
  `<install-dir>.update-backup` and restores the original installation if any
  file replacement fails.
- The installer route launches the verified `Dev-ipa-code-Setup.exe` silently;
  Inno Setup performs the upgrade.
- A SHA-256 mismatch exits with code 4 and leaves the existing installation
  unchanged.

See [Automatic update](update.md) for the full flow and limits. The update
manifest comes from the same release, so SHA-256 still proves integrity against
the release, not signer identity. There is no background download at startup.

### Release procedure: SHA-256 in the GitHub Release body

When a human reviews and publishes a draft GitHub Release, the release
procedure requires the SHA-256 values to appear in the GitHub Release body, in
addition to the attached `checksums.txt`:

1. Download and verify `release/checksums.txt` from the verified workflow
   artifact.
2. Publish the draft with the release notes and a SHA-256 section copied from
   `release/checksums.txt` (installer, portable archive, wheel, sdist, and
   `checksums.txt`).
3. Mention that the values prove integrity only and that the binaries are
   unsigned.

Automation in this repository only creates a draft; it never publishes or
signs releases, and no release is created or published by the local build.
The published v0.13.0 release body predates this body-digest procedure and does
not include a SHA-256 section; use its attached `checksums.txt`. See
[GitHub integration](github-integration.md) for the workflow details.

## Source installation

```powershell
git clone https://github.com/RUSK-gethub/dev-ipa-code.git
cd dev-ipa-code
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui]"
.\.venv\Scripts\dsap.exe --help
```

For a runtime-only install, omit `[dev]`:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

The GUI is optional. Install the `gui` extra to use `dsap gui`:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[gui]"
```

PySide6 is a large download. The CLI, build pipeline, and hash commands do not
need it. Without PySide6, `dsap gui` exits with code 1 and prints an install
hint; it does not start a partial window.

## Building the Windows distribution

Install Inno Setup 6 and the packaging extra:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui,packaging]"
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\build_windows_distribution.py --include-dist
.\.venv\Scripts\python.exe scripts\verify_windows_release.py
```

`build_windows_distribution.py` uses PyInstaller for a one-folder frozen build,
the .NET Framework compiler (`csc.exe`) for the console-free GUI launcher, and
Inno Setup (`ISCC.exe`) for the installer. If `ISCC.exe` or `csc.exe` is not on
`PATH`, pass `--iscc` / `--csc` or set `INNO_SETUP_ISCC` / `CSC`.

The verification script checks SHA-256, the portable archive layout, frozen CLI
commands, the GUI startup smoke test, clean install, in-place upgrade, optional
`PATH` modification, user-data retention, Start Menu registration, uninstall,
and registry cleanup. It temporarily modifies the current user's `PATH`; run it
on a test machine or pass `--no-path-test`.

## Using `dsap` from the project environment

```powershell
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe doctor
```

To make the command available in a shell session:

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
dsap --version
```

## Uninstall

Source installation:

```powershell
.\.venv\Scripts\python.exe -m pip uninstall dev-ipa-code
```

Delete the `.venv` directory to remove the isolated environment.

Installed distribution: use **Settings > Apps > Installed apps** or
`%LOCALAPPDATA%\Programs\Dev ipa code\unins000.exe`. Remove the extracted
portable directory manually. Neither uninstall path removes
`%APPDATA%\dev-ipa-code`; delete it manually if you also want to erase settings
and extensions.

## Limits

- No code signing, provisioning, notarization, App Store validation, or device
  installation is provided. Signing and device transfer are separate steps.
- `dsap inspect` is structural only; it does not verify signatures, provisioning,
  entitlements, or device behavior. Real-device behavior of a signed build is not
  verified in this repository.
- The published v0.13.0 artifacts do not include `dsap update`; the prepared
  v0.14.0 distribution does, and it requires confirmation, verifies SHA-256, and
  keeps a backup/rollback for the portable path. It does not download in the
  background. See [Automatic update](update.md).
- Free Apple ID provisioning is commonly limited to 3 apps at a time and 10 App
  IDs per week (Apple's latest official terms are unverified / 未確認).
- A successful build produces an unsigned IPA, not an installable app.
- Build pipeline, compiler, linker, extension-provided, and terminal output is
  not translated.
- The installer and portable archive are built locally unless a CI run or a
  GitHub Release explicitly says otherwise.

For release automation details and the publication policy, see
[GitHub integration](github-integration.md) and
[Hash verification](hash-verification.md). For reproducible SDK-free build steps,
see [SDK-free iOS builds on Windows](sdk-free-build.md) and
[`examples/hello-ios/`](../examples/hello-ios/). For the signing/install research
memo, see [Signing and install research](signing-install-research.md).
