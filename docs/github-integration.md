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

As of 2026-12-10, the canonical GitHub repository is public and its description
matches the text above. The public repository listed only `README.md` and
`LICENSE`; it had no published releases, tags, packages, installer, or portable
archive. Its README says that the source is unreleased and still in early
development, which matches that published state.

This local repository contains later development commits that have not been
pushed. Local commits, test results, package builds in `dist/`, and the Phase 13
installer and portable archive in `release/` are not public release artifacts.
Do not link to a release until it has been published and its assets are actually
available.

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

A separate `windows-distribution` job installs PyInstaller, PySide6, and Inno
Setup 6, builds the frozen CLI/GUI plus the portable archive and installer, runs
the full release verification, and uploads `release/` as a workflow artifact.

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
and publish it. Create the tag only after CI passes; the release workflow builds
and smoke-tests the wheel and the Windows distribution but does not re-run the
full test matrix. The workflow does not sign artifacts or bypass any human
review. It was not executed on GitHub during this local-only phase.

Do not add `Dev-ipa-code-Setup.exe` or `Dev-ipa-code-Portable.zip` placeholders to
a release. The files must exist and pass `scripts/verify_windows_release.py`
before they are attached to a draft.

## Current limits

- No tag, GitHub Release, package registry entry, installer, or portable archive
  is published. Phase 13 artifacts exist only in the local ignored `release/`
  directory.
- The local repository has not been pushed after the Phase 12.1 commit.
- The repository contains no in-app GitHub API client. `dsap` does not create
  issues, pull requests, tags, or releases.
- Release assets are unsigned. Code signing, notarization, and App Store
  validation are not implemented.
- The link checker and release workflow are automation guards, not independent
  security audits.

## AI involvement

The GitHub-facing documentation, link checker, release checksum helper, CI
changes, and release workflow were prepared with an AI coding agent (DeepSeek
V4.1 Flash Free in the OpenCode harness) under human direction. The human
operator must review the workflow and any draft release before publication.
