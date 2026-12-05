# v0.5 Implementation Report

Date: 2026-12-05 (verified)

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 5 adds unsigned IPA packaging, structural IPA validation, and the final
packaging stages of the build report:

- IPA planning from an assembled `.app` bundle
- `Info.plist`, `PkgInfo`, executable, and output-path validation before writing
- unsigned IPA creation at `<build.output>/<App>.ipa` with the
  `Payload/<App>.app` ZIP layout
- deterministic entry ordering, executable permissions, and atomic replacement
- structural validation of ZIP layout, paths, metadata, and the bundle
  executable
- `dsap inspect FILE` for standalone structural validation
- pipeline `package` and `validate` stages with the `ipa-complete` outcome
- human and JSON reporting for IPA plans, results, validation, and summaries

It does not add code signing, provisioning profiles, entitlements,
notarization, App Store validation, or device installation. A successful Phase
5 build produces an unsigned, structurally valid IPA, not an installable app.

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

Because no iOS-capable compiler, Apple linker, iPhoneOS SDK, signing identity,
or provisioning profile is present, no real iOS compilation, linking, IPA
packaging, or signed-IPA validation was performed. The execution paths were
tested with fake compiler/linker processes and fake SDK directories, and the
packager/validator were tested with synthetic Mach-O headers and ZIP archives.
Those tests exercise `dsap`'s process execution, output verification, archive
layout, validation, and failure handling; they are not evidence that a real
Apple toolchain works with this build system.

## Implemented in v0.5.0

### IPA planning

- The packager plans from the assembled bundle at
  `build/app/<configuration>/<Executable>.app` by default.
- The plan validates the bundle name, directory, `Info.plist`, `PkgInfo`, and
  the executable named by `CFBundleExecutable`.
- `Info.plist` is checked against `dsap.toml` for bundle identifier, executable,
  version, and minimum iOS version.
- The executable must be a single file name, exist, be non-empty, and not be a
  symbolic link or junction.
- The output path is derived from `build.output` and the app name, for example
  `dist/MyApp.ipa`.
- Bundles and outputs outside the project are refused.
- Reparse points at the bundle, executable, output file, or output directory
  are refused.
- An existing non-directory output file is allowed and replaced; a directory at
  the output path is an error.

### IPA creation

- The archive layout is `Payload/<App>.app/...`.
- File entries are sorted by relative path for deterministic output.
- The bundle executable is stored with mode `0755`; other files use `0644`.
- ZIP entries use Unix creator metadata (`create_system = 3`).
- The archive is written to a temporary file in the output directory and moved
  into place with `os.replace`.
- A failed write removes the temporary file.
- A bundle containing unsafe relative paths or links is refused before writing.
- The packager runs structural validation on the finished archive.
- An invalid archive is deleted; it is never returned as a successful IPA.

### Structural IPA validation

- Missing files and non-ZIP files are reported as invalid without raising.
- ZIP entries are checked for absolute paths, backslashes, `..` segments,
  empty segments, and NUL bytes.
- Duplicate entries are detected case-insensitively.
- Encrypted entries and symbolic-link entries are rejected.
- Exactly one `Payload/<App>.app` bundle is required.
- Entries outside `Payload/<App>.app` are rejected.
- `Info.plist` must be a valid property list with the required keys and types.
- `PkgInfo` must contain `APPL????`.
- The executable named by `Info.plist` must exist and be non-empty.
- A SHA-256 digest and uncompressed size are reported when possible.
- `signature_verified` is always `false`; the validator does not check code
  signatures, provisioning profiles, entitlements, notarization, or Apple
  distribution requirements.

### `dsap inspect`

- `dsap inspect FILE` runs the structural validator without a project.
- `--json` emits the validation result, diagnostics, metadata, entry count,
  total size, SHA-256, and `signature_verified: false`.
- Exit code 0 means the structure is valid; exit code 1 means missing,
  unreadable, or structurally invalid.
- Human output states that code signatures, provisioning profiles,
  entitlements, notarization, and device installation were not verified.

### Pipeline and reporting

- The default build pipeline runs `package` and `validate` after a successful
  app-bundle assembly.
- Outcomes:
  - `compile-complete` when linking was not attempted (exit code 3)
  - `link-complete` when an executable exists but no bundle was assembled
    (exit code 3)
  - `app-bundle-complete` when the bundle was assembled but no IPA was
    packaged (exit code 0)
  - `ipa-complete` when an unsigned IPA was packaged and structurally validated
    (exit code 0)
  - `blocked` for compiler, linker, bundle, packaging, or IPA validation
    failures (exit code 1)
- JSON reports include `ipa_plan`, `ipa_result`, structural validation details,
  and the `ipa` summary counter.
- Human reports include an IPA section with the plan, output path, entry count,
  size, SHA-256, and validation status.
- Quiet mode prints `ipa-complete: <path> (unsigned; signing not performed)`.
- `build-complete` remains reserved for a future signed artifact.

### Tests

New and updated tests cover:

- packaging success with a synthetic arm64 Mach-O header, including ZIP names,
  entry modes, SHA-256, and validation metadata
- missing bundle, missing `Info.plist`, missing `PkgInfo`, missing/empty
  executable, invalid bundle metadata, and output-path conflicts
- refusal of bundles outside the project and output directories that are files
- replacement of an existing IPA
- cleanup after a replace failure and deletion after synthetic validation
  failure
- missing, non-ZIP, and empty archives
- unsafe paths, duplicate case-insensitive entries, multiple apps, entries
  outside `Payload/<App>.app`, malformed plists, invalid `PkgInfo`, and symlink
  entries
- metadata mismatches for bundle identifier, executable, version, and minimum
  iOS version
- JSON serialisation of validation results
- pipeline `ipa-complete`, package/validate stages, `summary.ipa`, and packaging
  failure handling
- CLI `inspect` success, JSON output, missing file, and invalid archive
- end-to-end CLI link, bundle, package, and `inspect` with a fake `swiftc`
- version and stub wording updates to `0.5.0`

## Not implemented

- real iOS packaging and signed-IPA validation on this machine
- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- Rust executable linking
- automatic C++ runtime libraries, custom linker flags, `-ObjC`, `-all_load`,
  rpaths, bitcode, and bridging headers
- incremental and parallel builds
- C# compilation
- `dsap licenses`, `dsap extensions`, `dsap gui`
- GUI, integrated terminal, extension runtime, automated license scanning,
  release checksums, and the Windows installer

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe build --help
.\.venv\Scripts\dsap.exe doctor --json
```

Final results on this machine:

| Check | Result |
|---|---|
| Ruff lint | all checks passed |
| Ruff format check | 130 files already formatted |
| mypy | no issues in 75 source files |
| pytest | 272 passed |
| integration workflows | 10 passed |
| package build | sdist and wheel built successfully |
| license ledger | `[OK]` |
| `dsap --version` | `Dev ipa code 0.5.0` |
| `dsap build --help` | describes linking, `.app` assembly, unsigned IPA packaging, and the signing boundary |
| `dsap doctor --json` | reports `linker.swift` and `linker.apple-clang`; version `0.5.0` |
| fake-toolchain workflow | exit 0, `ipa-complete`, unsigned IPA packaged, `dsap inspect` reports valid structure |
| packaging failure tests | `blocked` outcome, package error, no IPA claimed |
| invalid-archive tests | invalid status, archive removed or reported invalid |

The built artifacts are `dist/dev_ipa_code-0.5.0.tar.gz` and
`dist/dev_ipa_code-0.5.0-py3-none-any.whl`. They are local build outputs, not
published releases.

## Boundary statement

An `ipa-complete` result means that `dsap` compiled objects, ran an
Apple-compatible linker driver, verified an arm64 Mach-O executable header,
assembled a structurally valid `.app` directory, wrote a `Payload/<App>.app`
ZIP archive, and passed structural validation. It does **not** mean that the
IPA is signed, provisioned, notarized, installable on a device, or accepted by
Apple. The `signature_verified` field is always `false` in v0.5.0.

On this machine, without a real Apple toolchain, the honest result is
`compile-complete` or a blocked build, never `ipa-complete`. The fake-toolchain
tests verify `dsap`'s own logic, archive layout, and process handling, not
Apple's toolchain.
