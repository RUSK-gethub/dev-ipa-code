# GitHub Integration

## Canonical repository

These values are the single public identity for the project. They are defined in
`dsap/__init__.py` and repeated in `pyproject.toml` where package metadata needs
them.

| Field | Value |
|---|---|
| GitHub account display name | `RUSK` |
| Repository owner | `RUSK-gethub` |
| Repository name | `dev-ipa-code` |
| Repository URL | https://github.com/RUSK-gethub/dev-ipa-code |
| README URL | https://github.com/RUSK-gethub/dev-ipa-code/blob/main/README.md |
| License | GPL-3.0-only |
| Default branch | `main` |

### Repository description

Use this text exactly:

> Project: IPA packaging on Windows, built for devs. Early dev; public release
> once ready. Built with AI—not just assisted by it. Using AI isn't bad, but
> faking pure solo craft and denying AI when called out is a hard no.

## Publication state

As of 2026-12-21, the canonical GitHub repository is public and contains the
full repository tree for the v0.13.0 release (source, documentation, installer,
scripts, tests, workflows, and license/notice files), not only `README.md` and
`LICENSE`. **v0.13.0 is the only published release** (published 2026-12-13),
with unsigned `Dev-ipa-code-Setup.exe`, `Dev-ipa-code-Portable.zip`, and
`checksums.txt`. The published v0.13.0 artifacts do not include the v0.14.0
`dsap update` command.

As of 2026-12-21, the local development checkout contains later **v0.14.0
development commits** that have not been pushed, tagged, or released. The v0.14.0 Windows artifacts
(installer, portable archive, wheel, sdist, combined `checksums.txt`, and
release documents) are built and verified locally in `release/`; `dsap update`,
the SDK-free build reproduction docs, and the signing/install research memo are
included in those local commits. Local commits, test results, and builds in
`dist/` and `release/` are not public release artifacts for v0.14.0. Do not
link to a v0.14.0 release until it has been published and its assets are
actually available.

## Link policy

- Use the canonical repository and README URLs above. Do not invent a different
  owner, repository name, branch, or release URL.
- The CLI, GUI, and package metadata read the repository values from
  `dsap/__init__.py` instead of duplicating them.
- Run the offline link check before committing documentation or metadata:

  ```powershell
  .\.venv\Scripts\python.exe scripts\check_github_links.py
  ```

  The check compares `dsap` metadata and `pyproject.toml` URLs with the
  canonical values, requires canonical links in key files, and rejects
  non-canonical project URLs in the scanned documentation tree. It does not
  prove that a live GitHub page or release exists.

## Continuous integration

`.github/workflows/ci.yml` runs on pushes and pull requests on `windows-latest`
for Python 3.11, 3.12, and 3.13. It performs:

1. editable installation with the `dev` and `gui` extras
2. Ruff lint and formatting checks
3. mypy over `dsap` and `ide`
4. license-ledger verification
5. GitHub link consistency verification
6. the pytest suite with `QT_QPA_PLATFORM=offscreen`
7. package build
8. SHA-256 checksum generation and verification for `dist/`
9. CLI and headless GUI smoke tests
10. upload of the package and `checksums.txt` as workflow artifacts

A separate `windows-distribution` job installs Inno Setup 6 and the project
with the `dev`, `gui`, and `packaging` extras, builds the wheel and sdist,
builds the frozen CLI/GUI plus the portable archive and installer, runs the
full release verification, and uploads `release/` as a workflow artifact.

CI uses fake compiler and linker processes for build tests. A passing CI run does
not prove real iOS compilation, code signing, provisioning, device installation,
or behavior on every Windows machine.

## Release checksums

The release helper uses the same streaming hash core and atomic writer as
`dsap hash`:

```powershell
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist --verify
```

The default output is `dist/checksums.txt` with SHA-256 digests in the portable
`DIGEST  FILE` format. Other release directories can be supplied explicitly:

```powershell
python scripts\generate_release_checksums.py release --output release\checksums.txt
python scripts\generate_release_checksums.py --verify --output release\checksums.txt
```

`--base-dir DIR` overrides the directory used for relative names and
verification. `--algorithm sha1` is available for compatibility only; SHA-256 is
the release default. Verification rejects absolute paths, `..` traversal,
missing files, malformed manifests, and digest mismatches. A matching checksum
proves that the bytes match the recorded digest. It does **not** prove who
published the file or that an Apple signature is valid.

`dsap update` (v0.14.0) uses the same `DIGEST  FILE` format
for `checksums.txt` attached to releases: it fetches the manifest, requires the
selected asset's SHA-256 entry, verifies the download, and only then applies the
update. The manifest comes from the same release, so it proves integrity against
that release, not signer identity. See [Automatic update](update.md).

## Release workflow

`.github/workflows/release.yml` is triggered by a tag matching `v*`. It:

1. verifies that the tag equals `v` plus `dsap.__version__`
2. builds the sdist and wheel
3. builds the frozen Windows CLI/GUI, portable ZIP, and per-user installer
4. generates one combined `release/checksums.txt` and verifies it
5. runs the portable, install, upgrade, `PATH`, CLI, GUI, data-retention, and
   uninstall verification
6. installs the built wheel and runs `dsap --version`
7. creates a **draft** GitHub Release with the installer, portable archive,
   package assets, release documents, and one checksum manifest

A human must review the draft, verify the checksums through a trusted channel,
and publish it. **Release procedure**: before publishing, include the SHA-256
digests from `release/checksums.txt` (installer, portable archive, package files
if attached, and `checksums.txt`) in the GitHub Release body, in addition to the
attached manifest. Note in the body that the digests prove integrity only and
that the binaries are unsigned. Do not publish a release created locally by
automation; automation in this repository only creates a draft and never signs
or publishes it. Create the tag only after CI passes; the release workflow builds
and smoke-tests the wheel and the Windows distribution but does not re-run the
full test matrix. The workflow ran successfully for the `v0.13.0` tag and has
not been run for `v0.14.0`. The published v0.13.0 release body predates the
body-digest procedure and contains only the generated changelog link; verify its
assets against the attached `checksums.txt`, which proves integrity against
that manifest, not publisher identity.

Do not add `Dev-ipa-code-Setup.exe` or `Dev-ipa-code-Portable.zip` placeholders to
a release. The files must exist and pass `scripts/verify_windows_release.py`
before they are attached to a draft.

## Current limits

- v0.13.0 is published on GitHub Releases. No v0.14.0 tag, release, or package
  registry entry exists yet; v0.14.0 artifacts exist only in the local ignored
  `release/` directory until a release is explicitly published.
- As of 2026-12-21, the local v0.14.0 development commits have not been pushed.
  Publishing v0.14.0 requires a manual tag/push and release publication; local
  automation never pushes, tags, signs, or publishes.
- `dsap update` (v0.14.0 development build) calls the public GitHub Releases API
  to check the latest release and download release assets. It does not create
  issues, pull requests, tags, or releases.
- Release assets are unsigned. Code signing, provisioning, notarization, App
  Store validation, and device installation are not implemented. Signing and
  device transfer are separate steps; `dsap inspect` is structural only.
- The link checker and release workflow are automation guards, not independent
  security audits.

## AI involvement

The GitHub-facing documentation, link checker, release checksum helper, CI
changes, and release workflow were prepared with an AI coding agent (DeepSeek
V4.1 Flash Free in the OpenCode harness) under human direction. The human
operator must review the workflow and any draft release before publication.
