# Hash Verification

## Purpose

`dsap hash` identifies files, checks download integrity, and supports release
checksum workflows. v0.5 implements file hashing only; automatic release
checksum files are planned for a later phase.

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
```

The output includes the file, size, digest, and status:

```text
Dev ipa code Hash Utility

File: MyApp.ipa
Size: 125.40 MB

SHA-256:
0123...cdef

Status: HASH GENERATED
```

`--quiet` prints only `DIGEST  FILE` lines. `--json` prints a JSON array.

## Verify

```powershell
dsap hash verify MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
```

Behavior:

- accepts uppercase or lowercase hexadecimal
- accepts an optional `0x` prefix
- validates the digest length and characters before reading the file
- compares with a constant-time comparison
- exits 0 on match, 4 on mismatch, 2 on malformed input, 1 on file errors
- supports multiple files with the same expected digest

## Streaming and progress

Files are read in 1 MiB chunks, so memory use stays bounded for large IPAs.
When stderr is an interactive terminal, progress is shown. It is disabled
automatically for redirected output or with `--no-progress`.

## Security limits

A matching hash proves that the bytes match the expected digest. It does **not**
prove that the file came from the official publisher, because an attacker who
controls the download can also publish a matching checksum. Compare checksums
through a trusted channel and prefer signed releases when available.

## Future release integration

The roadmap includes:

```text
release/
    Dev-ipa-code-Setup.exe
    Dev-ipa-code-Portable.zip
    checksums.txt
```

`checksums.txt` will record SHA-256 values by default, with SHA-1 only for
compatibility where needed. This is not implemented yet.
