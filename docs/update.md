# Automatic update (`dsap update`)

Implemented in the v0.14.0 development build (not yet published). The published
v0.13.0 artifacts do not contain this command.

`dsap update` checks the latest GitHub Release for
`RUSK-gethub/dev-ipa-code`, compares its tag with the running version, and after
explicit user confirmation downloads the release asset together with
`checksums.txt`, verifies the SHA-256 digest, and updates the installation. It
never downloads or installs a newer version without confirmation, and it does
not run automatic background downloads on startup. In v0.14.0 the update flow is
available through the `dsap update` CLI (the installed `dsap.exe` or a source
checkout); the GUI has no dedicated update menu yet.

## Usage

```powershell
dsap update --check
dsap update --check --json
dsap update
dsap update --yes
dsap update --asset portable --install-dir C:\Tools\Dev-ipa-code --yes
dsap update --asset installer --run-installer
```

Options:

| Option | Meaning |
|---|---|
| `--check` | Only report whether a newer release exists. Never downloads or installs. |
| `--yes` | Skip the interactive confirmation prompt. Required in non-interactive environments. |
| `--json` | Emit a JSON report. Without `--yes` it only reports the available update and does not download. |
| `--asset auto\|installer\|portable` | Choose the release asset. `auto` (default) uses the installer for the frozen installed build when available, the portable ZIP for source runs, and the portable ZIP when `--install-dir` is given. |
| `--download-dir DIR` | Directory for the verified download. Defaults to `%LOCALAPPDATA%\dev-ipa-code\updates\<version>\`. |
| `--install-dir DIR` | Apply `Dev-ipa-code-Portable.zip` into `DIR` with a backup and rollback. Requires the portable asset. |
| `--run-installer` | Launch the verified `Dev-ipa-code-Setup.exe` after confirmation. Requires the installer asset. |

Exit code `4` on a SHA-256 mismatch. The existing installation is not modified
when verification fails.

## Flow

1. Query the latest GitHub Release API (`/releases/latest`) and validate the tag
   and metadata. A fresh check is performed when `dsap update` is invoked; there
   is no background polling.
2. Compare the release version with the running `dsap.__version__` using SemVer
   rules (pre-releases sort before the corresponding release).
3. If a newer version is available, ask for confirmation unless `--yes` was
   given. Non-interactive use without `--yes` fails rather than assuming yes.
   `--json` without `--yes` only reports `update-available`.
4. Download the release's `checksums.txt` and read the expected digest for the
   selected asset. The update is refused if the manifest or digest is missing or
   malformed.
5. Stream the asset to the download directory, verify its SHA-256 against the
   manifest, and stop on mismatch. Nothing is applied before verification.
6. Apply the verified update:
   - **Portable (`--install-dir`)**: the existing directory is copied to
     `<install-dir>.update-backup` (or the specified backup path) before files
     are replaced. Each file replacement is atomic via a sibling temp file. If
     any replacement fails, the original installation is restored from the
     backup and the error is reported. Archive entries are checked for path
     traversal, absolute paths, symlinks, and duplicate/nested issues; the
     archive must contain `dsap.exe`.
   - **Installer (`Dev-ipa-code-Setup.exe`)**: the verified installer is launched
     with `/SILENT /SUPPRESSMSGBOXES /NORESTART`. Its own Inno Setup logic
     performs the upgrade; `dsap`'s explicit backup/rollback applies to the
     portable path. The installer is never launched before SHA-256 verification.

## Security limits

- `checksums.txt` is fetched from the same GitHub Release as the asset. A
  matching SHA-256 proves the downloaded bytes match that manifest; it does not
  independently prove who controls the release or that the build is signed.
- The installer and portable build are unsigned. SmartScreen warnings remain
  expected.
- Automatic updates are implemented, but code signing, provisioning, and device
  installation are not. See [Signing and install research](signing-install-research.md).
- Offline unit tests cover version comparison, manifest parsing, SHA-256
  verification, download atomicity, archive safety, portable apply backup and
  rollback, and CLI confirmation behavior. No real-network update test is run.
