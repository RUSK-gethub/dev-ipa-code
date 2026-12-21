# Hash Verification

## Purpose

`dsap hash` identifies files, checks download integrity, and supports release
checksum workflows. v0.6 completes SHA-1 / SHA-256 batch hashing and
`checksums.txt` generation for build reports and release artifacts, and expands
verification JSON output while keeping the integrity-only security boundary
explicit.

## Algorithms

| Algorithm | Digest length | Status | Use |
|---|---|---|---|
| SHA-1 | 40 hex characters | supported | compatibility and legacy identifiers only |
| SHA-256 | 64 hex characters | supported, recommended | integrity checks |
| SHA-512 | 128 hex characters | not implemented | future candidate |

SHA-1 has insufficient collision resistance for new security designs. Do not use
it to authenticate content. Use SHA-256 or stronger for integrity-sensitive work.

## Generate

```powershell
dsap hash MyApp.ipa
dsap hash MyApp.ipa --algorithm sha1
dsap hash MyApp.ipa --all
dsap hash MyApp.ipa --all --json
dsap hash first.ipa second.ipa --algorithm sha256
```

The output includes the file, size, digest, and status:

```text
Dev ipa code Hash Utility

File: MyApp.ipa
Size: 125.40 MB

SHA-256:
0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef

Status: HASH GENERATED
```

Multiple files are processed in the order supplied. `--quiet` prints only
`DIGEST  FILE` lines. `--json` prints an array with one object per file:

```json
[
  {
    "file": "dist/MyApp.ipa",
    "size_bytes": 131492352,
    "hashes": {
      "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    },
    "duration_seconds": 0.842,
    "status": "generated"
  }
]
```

## Checksum manifests

Generate a `checksums.txt`-style manifest while hashing:

```powershell
dsap hash .\dist\MyApp.ipa --checksums .\dist\checksums.txt
dsap hash .\dist\assets\MyApp.ipa --algorithm sha1 --checksums .\dist\checksums.txt
dsap hash .\dist\assets\MyApp.ipa --checksums .\dist\checksums.txt --base-dir .\dist
```

The file uses the standard `sha256sum` / `sha1sum` format with two spaces between
the digest and the path:

```text
0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef  MyApp.ipa
```

- SHA-256 is recorded by default.
- `--base-dir DIR` stores paths relative to `DIR`; paths outside that directory
  are rejected.
- `--checksums` records one digest per file, so it cannot be combined with
  `--all`. Use `--algorithm sha1` or `--algorithm sha256`.
- The manifest is written atomically. It is not written when any requested file
  cannot be hashed, so a partial manifest is never presented as complete.
- `--checksums` is valid only for hash generation, not for `hash verify`.

The same behavior is available as a Python API:

```python
from pathlib import Path

from dsap.hash import build_checksum_manifest, write_checksum_manifest

paths = [Path("dist/MyApp.ipa"), Path("dist/MyApp.dSYM.zip")]
manifest = build_checksum_manifest(
    paths,
    ("sha256",),
    base_dir=Path("dist"),
)
write_checksum_manifest(Path("dist/checksums.txt"), manifest)
```

Callers that already hashed files can use `manifest_from_hashes(results, ...)`
to avoid reading large artifacts twice. Build reports can embed
`ChecksumManifest.to_dict()`; the IPA pipeline already records a SHA-256 digest
in its JSON report.

## Verify

```powershell
dsap hash verify MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
dsap hash verify first.ipa second.ipa --algorithm sha1 --value EXPECTED_HASH
dsap hash verify MyApp.ipa --algorithm sha256 --value EXPECTED_HASH --json
```

Behavior:

- accepts uppercase or lowercase hexadecimal
- accepts an optional `0x` prefix
- validates the digest length and characters before reading the file
- compares with a constant-time comparison
- exits 0 on match, 4 on mismatch, 2 on malformed input, 1 on file errors
- supports multiple files with the same expected digest
- rejects `--all`, `--checksums`, and `--base-dir`

JSON verification output:

```json
[
  {
    "file": "dist/MyApp.ipa",
    "algorithm": "sha256",
    "expected": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    "actual": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    "match": true,
    "size_bytes": 131492352,
    "duration_seconds": 0.842,
    "status": "match"
  }
]
```

A mismatch uses `"match": false` and `"status": "mismatch"`.

## Streaming and progress

Files are read in 1 MiB chunks with `hashlib`, so memory use stays bounded for
large IPAs. When stderr is an interactive terminal, progress is shown. It is
disabled automatically for redirected output or with `--no-progress`.

## Security limits

A matching hash proves that the bytes match the expected digest. It does **not**
prove that the file came from the official publisher, because an attacker who
controls the download can also publish a matching checksum. It also does not
prove that an Apple code signature is valid or that an IPA is installable on a
device. Compare checksums through a trusted channel and prefer signed releases
when available.

## Release integration

CI generates and verifies a SHA-256 `checksums.txt` for the built sdist and
wheel. The tag-triggered workflow also builds the Windows installer and
portable archive, writes one combined `release/checksums.txt`, verifies the
distribution, and attaches the files to a **draft** GitHub Release; a human must
review and publish it.

Release procedure: before publishing, the human reviewer must include the
SHA-256 digests from `release/checksums.txt` in the GitHub Release body (in
addition to attaching `checksums.txt`). The body should state that the digests
prove integrity only and that the binaries are unsigned. Automation in this
repository only creates a draft and never publishes or signs releases.

The v0.14.0 development build (not yet published) adds `dsap update`, which
downloads the latest release's `checksums.txt` and selected asset, parses the
same `DIGEST  FILE` format, compares the SHA-256 digest, and applies the update
only after
verification succeeds. A mismatch exits with code 4 and leaves the existing
installation unchanged. Because the manifest is fetched from the same release,
this proves integrity against that release, not publisher identity. See
[Automatic update](update.md).

The release helper uses the same streaming hash core and atomic writer as
`dsap hash`:

```powershell
python -m build
python scripts/generate_release_checksums.py dist
python scripts/generate_release_checksums.py dist --verify
```

The default output is `dist/checksums.txt`. Manifest names are relative to the
common artifact directory, normally `dist/`. To hash explicit files outside that
directory, pass `--base-dir DIR` or let the helper choose the common parent.
Verification rejects absolute paths, `..` traversal, missing files, malformed
manifests, and digest mismatches.

For the Phase 13 Windows distribution, the build script writes and verifies the
combined manifest, and the verification script checks it again before exercising
the installer and portable archive:

```powershell
python scripts\build_windows_distribution.py --include-dist
python scripts\verify_windows_release.py
```

`checksums.txt` records SHA-256 by default. SHA-1 can be written separately for
compatibility where needed; it is not a substitute for SHA-256. A matching hash
proves integrity only, not publisher identity or code-signature validity.
`dsap inspect` verifies structure only; it does not validate signatures.
