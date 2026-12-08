# v0.12 Implementation Report

## Summary

Phase 12 adds GitHub integration work around the existing application: canonical
link checking, CI release checksum generation, a tag-triggered draft release
workflow, and release documentation. It does not change the build pipeline or
add GUI controls. The GUI keeps the Phase 11 analysis and build workflow.

The public repository was verified on 2026-12-09. It is public, uses the
canonical owner/name and description, and listed only `README.md` and `LICENSE`.
It had no published tags, releases, packages, installer, or portable archive.
The local development commits in this repository have not been pushed.

- Version: `0.12.0`
- Phase: 12 (GitHub integration, CI, releases, documentation)
- Previous local commit: `fc2c111` (Phase 11)
- Verification platform: Windows, Python 3.11, Qt offscreen tests
- Local commit only; nothing was pushed and no release was published

## Public repository state

Checked against the canonical GitHub URL and API on 2026-12-09:

- repository owner/name: `RUSK-gethub/dev-ipa-code`
- visibility: public
- default branch: `main`
- description: matches the required text in `docs/github-integration.md`
- license: GPL-3.0
- published files at verification time: `README.md` and `LICENSE`
- published releases, tags, packages, installer, and portable archive: none

The published README says the source is unreleased and in early development,
which matches the public repository contents. The local repository contains
later development commits and is not a public release.

## Design

### Canonical links and offline checker

`scripts/check_github_links.py` makes the repository's GitHub surface testable
without network access:

- compares `dsap` metadata with the canonical owner, repository, repository URL,
  and README URL
- requires canonical URLs in `pyproject.toml`, `SECURITY.md`,
  `docs/installation.md`, `THIRD_PARTY_NOTICES.md`, and
  `docs/github-integration.md`
- scans project-owned Markdown, Python, TOML, YAML, and text files for
  non-canonical project URLs
- rejects wrong owners, wrong repositories, and non-canonical casing
- allows unrelated third-party GitHub links

The checker is a consistency guard. It does not prove that a page or release
exists, and it does not call the GitHub API.

### Release checksum helper

`scripts/generate_release_checksums.py` reuses the existing streaming
`dsap.hash` core and the atomic `write_checksum_manifest` writer:

- with no paths, it discovers regular files under `dist/`
- it excludes the manifest being written and hidden files
- it names entries relative to the artifacts' common parent
- generation writes `dist/checksums.txt` with SHA-256 by default
- `--verify` reads an existing manifest and verifies every entry
- verification rejects absolute paths, `..` traversal, missing files, malformed
  lines, unsupported algorithm names, and digest mismatches
- SHA-1 remains available for compatibility, but SHA-256 is the release default

No new hashing or manifest format was introduced. The helper orchestrates the
same core used by `dsap hash`.

### CI

`.github/workflows/ci.yml` keeps the existing Windows matrix for Python 3.11,
3.12, and 3.13 and adds:

- the offline GitHub link check after the license ledger check
- SHA-256 generation for built `dist/` artifacts
- immediate verification of the generated manifest
- upload of the package and `checksums.txt`
- a 30-minute job timeout

CI still runs Ruff, mypy, the license ledger check, the full pytest suite with
Qt offscreen, package build, and CLI/GUI smoke tests. Build tests use fake
compiler and linker processes; CI success is not evidence of real iOS
compilation or device installation.

### Draft release workflow

`.github/workflows/release.yml` runs when a `v*` tag is pushed. It:

1. installs the project and build tools
2. verifies that the tag equals `v` plus `dsap.__version__`
3. builds the sdist and wheel
4. generates and verifies `dist/checksums.txt`
5. installs the built wheel and runs `dsap --version`
6. creates a **draft** GitHub Release with the generated notes and `dist/` assets

The workflow has `contents: write` permission only to create the draft. It does
not publish the release, sign artifacts, or create an installer. A human must
review the draft, verify the checksums, and publish it. The workflow was added
and its YAML was parsed locally, but it was not executed on GitHub in this
local-only phase.

### Documentation and version

`docs/github-integration.md` records the canonical links, exact description,
publication state, link policy, CI scope, release steps, and limits. Related
pages were updated for v0.12, including architecture, hash, installation,
roadmap, GUI, language, compiler, terminal, licensing, security, and contribution
guidance. The GUI About/welcome text reports the Phase 12 scope while keeping the
Phase 11 build workflow.

## Tests

New and updated automated coverage:

- `tests/unit/test_release_checksums.py`: generation, default `dist/` discovery,
  manifest exclusion, SHA-1 compatibility, missing and empty inputs, base-dir
  rejection, changed/missing artifacts, traversal and absolute paths, malformed
  and non-UTF-8 manifests, verification against a directory base, invalid
  `--verify` combinations, and cross-drive rejection
- `tests/unit/test_github_links.py`: canonical metadata, accepted canonical and
  third-party links, wrong owner/repository/casing, required-file checks, and a
  check of the actual repository
- `tests/gui/test_main_window.py`: Phase 12 About and welcome text
- existing CLI, hash, build, extension, terminal, and GUI tests for regressions

No real Apple toolchain, code signing, provisioning, notarization, device
installation, or GitHub release execution was exercised.

## Verification

Commands run on Windows with Python 3.11:

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist --verify
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\python.exe scripts\check_github_links.py
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe gui --smoke-test
```

Results:

- `ruff format --check .`: passed, 220 files already formatted
- `ruff check .`: passed, no lint findings
- `mypy`: passed, no issues in 122 source files
- `pytest` with Qt offscreen: passed, 561 passed, 3 skipped, 1 warning
  - the 3 skips are file-symlink tests blocked by Windows account privileges
  - the warning is the existing duplicate-name warning in an extension archive test
- package build: passed; produced `dev_ipa_code-0.12.0.tar.gz` and
  `dev_ipa_code-0.12.0-py3-none-any.whl`
- checksum generation and verification: passed, 2 SHA-256 entries in
  `dist/checksums.txt`:
  - wheel: `940a4b4ef73a9b8b9f9130d8663ff17fae84d3111fcd2aa7582bc41305694aef`
  - sdist: `7e4560e271074fe9b5f0d6673149b5975dbb69688195ffac8372e32e40b7545b`
- license ledger: passed
- GitHub link check: passed
- `dsap --version`: `Dev ipa code 0.12.0`
- `dsap gui --smoke-test`: exit code 0
- workflow YAML parsing: passed for `ci.yml` and `release.yml` with a temporary
  local PyYAML install; GitHub Actions execution was not performed

## AI involvement

This phase was designed and implemented with an AI coding agent (DeepSeek V4.1
Flash Free in the OpenCode harness). The agent inspected the existing repository,
verified the public GitHub state, implemented the link checker and release
checksum helper, updated CI and documentation, added tests, and ran the
verification commands. The human operator set the phase requirements and must
review the commit, the draft release workflow, and any future public release.
AI-assisted tests and documentation are not independent security audits.

## Not implemented

- pushing a tag or publishing a GitHub Release; local commits remain unpushed
- executing the draft release workflow on GitHub during this local phase
- a GitHub API client inside `dsap` for issues, pull requests, tags, or releases
- the Windows installer and portable archive (Phase 13)
- signed release assets, notarization, or App Store validation
- code signing, provisioning, device installation, and licensing inventory
  commands
- automatic release publication without human review

`checksums.txt` proves integrity only. It does not prove publisher identity,
download authenticity, or Apple code-signature validity.
