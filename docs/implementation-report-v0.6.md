# v0.6 Implementation Report

Date: 2026-12-05 (verified)

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 6 completes the hash system and release-checksum workflow. Earlier
releases already provided streaming SHA-1 / SHA-256 generation and
case-insensitive verification; this phase adds batch JSON output, manifest
generation and APIs, and expanded tests:

- streaming SHA-1 and SHA-256 generation for one or more files
- case-insensitive hash verification with optional `0x` prefixes
- human-readable and JSON output for generation and verification
- `checksums.txt` generation in the standard `DIGEST  FILE` format
- release-relative manifest paths through `--base-dir`
- atomic manifest writes with no partial manifest after a file error
- public manifest APIs for build reports and release tooling
- documentation of the integrity-only security boundary

It does not add SHA-512, publish release artifacts, automate GitHub Releases, or
make any claim about Apple code signatures, provisioning, notarization, or
device installation. A matching hash proves byte identity only.

## Environment

| Item | Result |
|---|---|
| OS | Windows 11 (build 26300) |
| Python | CPython 3.11.0 (64-bit) |
| Git | 2.56.1.windows.1 |
| Compilers on PATH | no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` |
| Linkers on PATH | no Apple-compatible `clang`/`clang++` or `swiftc` |
| Apple iOS SDK | not present; no `xcrun`, `xcodebuild`, or `codesign` |
| Signing identity / provisioning profile | not present |
| PySide6 | not installed in the project venv |

The hash system is implemented in pure Python with `hashlib` and does not need
an Apple toolchain. Its tests run on this machine and do not depend on fake
Apple processes.

## Implemented in v0.6.0

### Streaming generation

- `hash_file` reads files in 1 MiB chunks by default and updates every selected
  hasher from the same chunk, so file contents are never loaded as a whole.
- `hash_files` processes inputs in order and accepts the same chunk size and
  progress callback settings.
- SHA-1 and SHA-256 are supported through `hashlib.new`.
- Algorithm names are validated, de-duplicated, and kept in request order.
- Missing paths, directories, unreadable files, empty algorithm lists, and
  non-positive chunk sizes are rejected with clear errors.
- Progress is emitted only when stderr is interactive and `--no-progress` is not
  set.

### Generation CLI and JSON

- `dsap hash FILE...` supports one or more files.
- `--algorithm sha1|sha256` selects one algorithm; SHA-256 is the default.
- `--all` emits both algorithms.
- `--quiet` emits `DIGEST  FILE` lines only.
- `--json` emits one object per file with `file`, `size_bytes`, `hashes`,
  `duration_seconds`, and `status`.
- Per-file read errors are reported and the remaining files are still
  processed; the command exits 1 if any file failed.
- `--checksums PATH` writes a manifest for the successfully hashed files.
- `--base-dir DIR` records manifest paths relative to `DIR` and rejects files
  outside it.
- `--checksums` cannot be combined with `--all`; one digest per file is
  required.
- A failed file prevents manifest writing, so a partial checksum manifest is
  never presented as complete.
- Manifests are written through a temporary file and `os.replace`.

### Verification

- `dsap hash verify FILE... --algorithm ... --value ...` supports one or more
  files against the same expected digest.
- Expected values are validated for hexadecimal characters and exact length
  before the file is read.
- Uppercase, lowercase, and an optional `0x` prefix are accepted.
- Comparison uses `hmac.compare_digest`.
- Exit codes are 0 for a match, 4 for a mismatch, 2 for malformed input or
  usage, and 1 for file errors.
- JSON output includes `file`, `algorithm`, `expected`, `actual`, `match`,
  `size_bytes`, `duration_seconds`, and `status`.
- `--all`, `--checksums`, and `--base-dir` are rejected in verify mode.

### Manifest API

The public `dsap.hash` API now exports:

- `ChecksumLine`
- `ChecksumManifest`
- `build_checksum_manifest`
- `manifest_from_hashes`
- `write_checksum_manifest`
- `write_checksums`

`build_checksum_manifest` hashes files and builds a manifest.
`manifest_from_hashes` reuses `FileHashes` results so a build report or release
tool does not read large artifacts twice. `write_checksum_manifest` writes
atomically, and `write_checksums` combines both steps.

The manifest format is:

```text
<digest>  <relative-or-base-name>
```

SHA-256 is the default. SHA-1 can be written separately for compatibility where
needed; it is not recommended for new integrity or security designs.

## Tests

New and updated tests cover:

- known SHA-1 and SHA-256 vectors for empty and short inputs
- large-file streaming with a 1 KiB chunk size and progress callbacks
- multiple files in one batch
- case-insensitive and `0x`-prefixed verification
- mismatch detection
- malformed expected digests of the wrong length or with non-hex characters
- missing files and directory paths
- invalid algorithms and empty algorithm lists
- invalid chunk sizes
- manifest output, two-space formatting, multiple algorithms, and relative paths
- rejection of files outside the base directory and of missing base directories
- reuse of existing `FileHashes` results without re-hashing
- atomic manifest replacement and clean temporary-file handling
- CLI multi-file JSON, checksum manifests, base-directory names, checksum
  safety, JSON verification, mismatch status, directories, and invalid
  algorithms
- version and stub wording updates to `0.6.0`

## Not implemented

- GitHub Release publishing and CI generation of `checksums.txt`
- SHA-512
- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- Rust executable linking
- GUI, integrated terminal, extension runtime, automated license scanning, and
  the Windows installer
- `dsap licenses`, `dsap extensions`, and `dsap gui`

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe hash --help
.\.venv\Scripts\dsap.exe hash .\dist-check\MyApp.ipa --checksums .\dist-check\checksums.txt --base-dir .\dist-check
.\.venv\Scripts\dsap.exe hash verify .\dist-check\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH --json
```

Final results on this machine:

| Check | Result |
|---|---|
| Ruff lint | all checks passed |
| Ruff format check | 134 files already formatted |
| mypy | no issues in 76 source files |
| pytest | 294 passed |
| unit tests | 274 passed |
| integration workflows | 20 passed |
| package build | sdist and wheel built successfully |
| license ledger | `[OK]` |
| `dsap --version` | `Dev ipa code 0.6.0` |
| `dsap hash --help` | documents algorithms, multi-file input, checksums, and the integrity boundary |
| checksum round trip | manifest written, then verification returned `match: true` |
| mismatch path | exit code 4 with `status: mismatch` |

The built artifacts are `dist/dev_ipa_code-0.6.0.tar.gz` and
`dist/dev_ipa_code-0.6.0-py3-none-any.whl`. They are local build outputs, not
published releases.

## Boundary statement

A hash match means that the bytes read from a file produce the expected digest.
It confirms file identity and integrity for that digest. It does **not** prove
that the file came from the official publisher, that a download source is
authentic, that an Apple code signature is valid, that a provisioning profile
is valid, or that an IPA is installable on a device. An attacker who controls a
download can publish both a modified file and a matching checksum. Compare
checksums through a trusted channel and prefer signed releases when available.

`checksums.txt` generation is implemented locally. GitHub Release publishing,
CI automation, and release signing remain unimplemented.
