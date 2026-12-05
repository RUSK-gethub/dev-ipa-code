# v0.4 Implementation Report

Date: 2026-12-02 (verified)

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 4 adds the linker and app-builder stages:

- object-file collection and validation from successful compilations
- link input validation for objects, SDK presence, frameworks, and libraries
- linker command planning for Apple clang and Swift drivers
- shell-free linker execution with captured output
- arm64 Mach-O executable verification
- `[linker]` project configuration
- `Info.plist` generation and structural validation
- resource planning, safe copying, and size verification
- basic `.app` assembly with `Info.plist`, `PkgInfo`, the executable, and
  resources
- human and JSON reporting for link and bundle stages

It does not add IPA packaging, IPA inspection or validation, code signing,
provisioning, notarization, or device installation. A successful Phase 4 build
produces an unsigned `.app` directory, not an installable IPA.

## Environment

| Item | Result |
|---|---|
| OS | Windows 11 (build 26300) |
| Python | CPython 3.11.0 (64-bit) |
| Git | 2.56.1.windows.1 |
| Compilers on PATH | no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` |
| Linkers on PATH | no Apple-compatible `clang`/`clang++` or `swiftc` |
| Apple iOS SDK | not present; no `xcrun`, `xcodebuild`, or `codesign` |
| PySide6 | not installed in the project venv |

Because no iOS-capable compiler, Apple linker, or iPhoneOS SDK is present, no
real iOS compilation or linking was performed. The execution paths were tested
with fake compiler/linker processes and fake SDK directories. Those tests
exercise `dsap`'s process execution, parsing, output verification, bundle
assembly, and failure handling; they are not evidence that a real Apple
toolchain works with this build system.

## Implemented in v0.4.0

### Configuration

- `[linker]` section with `frameworks`, `libraries`, `framework_search_paths`,
  and `library_search_paths`.
- Framework names accept a trailing `.framework`; library names accept a `lib`
  prefix and `.tbd`/`.dylib`/`.a` suffix.
- Duplicates are rejected case-insensitively. Paths, linker flags, absolute
  paths, drive letters, UNC paths, and `..` segments are rejected.
- Search paths are project-relative and must exist before linking.

### Object collection and link validation

- Only successful compilation results contribute objects.
- Each object must exist, be non-empty, use the `.o` suffix, resolve inside the
  project, and not be listed twice.
- A missing or invalid object is an error; an empty successful collection
  reports `link.no-objects`.
- Declared frameworks are searched in configured framework paths and
  `<SDK>/System/Library/Frameworks`.
- Declared libraries are searched for `lib<name>.tbd`, `.dylib`, and `.a` in
  configured library paths and `<SDK>/usr/lib`.
- With an SDK present, a missing framework or library is an error. Without an
  SDK, it is a warning because it cannot be verified, but the link plan remains
  blocked and no linker process starts.
- Missing SDK, missing linker driver, unsupported driver, invalid environment,
  and command-planning failures are reported with explicit diagnostics.

### Linker adapters

- `AppleClangLinkerAdapter` uses `clang++` or `clang`, `-target`,
  `-isysroot`, `-o`, objects, `-framework`, `-F`, `-L`, and `-l`.
- `SwiftLinkerAdapter` uses `swiftc`, `-target`, `-sdk`, `-emit-executable`,
  `-o`, objects, and dependency flags.
- Mixed Swift/C/C++/Objective-C object sets select the Swift driver.
- Rust executable linking is not implemented. A Rust-only build reports
  `link.rust-unsupported` and stops after object compilation.
- Commands are argument lists executed with `shell=False`, a working directory,
  and a timeout. No shell string is constructed from project data.
- Link planning is separate from execution. A plan can be serialised and
  inspected without starting a process.

### Link execution and verification

- A zero exit code is not accepted on its own.
- The output must exist, be non-empty, and begin with a little-endian arm64
  Mach-O executable header.
- Non-zero exit, missing output, empty output, and invalid output are failures.
- Captured data includes commands, stdout, stderr, return code, duration, and
  output size.

### App bundle

- Deterministic layout:
  `build/app/<configuration>/<Executable>.app/`.
- Generated `Info.plist` with bundle identifier, executable name, display name,
  numeric versions, package type, minimum iOS version, iPhoneOS platform, arm64
  capability, device families, and orientations.
- Numeric version sanitisation: `1.2.3-beta` becomes `1.2.3`.
- Structural plist validation for required keys, types, expected values,
  consistency with `dsap.toml`, and the iOS 17.0 minimum.
- `PkgInfo` contains `APPL????`.
- The linked executable is copied into the bundle and verified.
- An existing bundle directory is replaced; a non-directory or reparse point at
  the bundle path is refused.

### Resources

- Recursive inventory with deterministic ordering.
- `.gitkeep` and `.DS_Store` are ignored.
- A resource named `Info.plist` in any case is rejected because the plist is
  generated.
- Reparse points (symlinks and junctions) are skipped with a warning.
- Windows case-insensitive destination collisions are detected.
- Destinations that escape the bundle are rejected.
- Copied files are verified against the planned size; a source change during
  the build is an error.
- A missing resource directory is a warning.

### Pipeline and reporting

- Bundle preflight runs before compilation so metadata and resource problems
  are visible in analysis mode. A bundle preflight error blocks the build.
- After successful compilation, a link plan is produced. If ready, it is
  executed. If the link succeeds, the bundle is planned with the executable and
  assembled.
- Outcomes:
  - `compile-complete` when linking was not attempted (exit code 3)
  - `link-complete` when an executable exists but no bundle was assembled
    (exit code 3; not produced by the default pipeline after a bundle failure,
    which is reported as `blocked`)
  - `app-bundle-complete` when the bundle was assembled and validated
    (exit code 0)
  - `blocked` for compiler, linker, or bundle failures (exit code 1)
- JSON reports include `link_plan`, `link_result`, `bundle_plan`,
  `bundle_result`, dependency checks, object details, resource entries, and
  `linked`/`app_bundle` summary counters.
- Human reports include Link and App bundle sections; `--verbose` prints link
  commands, object paths, and resource entries.
- `dsap doctor` reports `linker.swift` and `linker.apple-clang` availability
  separately from compilers.

### Tests

New and updated tests cover:

- object collection: success, no objects, failed compilation, missing, empty,
  wrong suffix, outside project, duplicate
- Mach-O detection: valid arm64 header and invalid/truncated files
- dependency resolution: found frameworks/libraries, missing dependencies with
  and without an SDK, missing search paths
- adapter command construction for clang and Swift
- non-Apple driver rejection, adapter selection, Rust unsupported
- link execution: success, non-zero exit, invalid output, missing output,
  missing SDK
- manager planning without execution, blocked plans, execute refusal, JSON
  serialisation
- Info.plist keys, numeric versions, missing keys, invalid types and values,
  boolean rejection in `UIDeviceFamily`, malformed plist files
- resource inventory, missing directory, reserved name, reparse points, escape,
  size mismatch
- bundle planning, assembly, stale bundle replacement, reparse-point refusal,
  resource changes, JSON serialisation
- pipeline link failure, invalid Mach-O, bundle preflight error, Rust stop
- end-to-end CLI linking and bundling with a fake `swiftc`, linker failure, and
  invalid Mach-O output

## Not implemented

- real iOS linking and app-bundle validation on this machine
- IPA packaging, inspection, structural validation, signing, provisioning,
  notarization, and device installation
- Rust executable linking
- automatic C++ runtime libraries, custom linker flags, `-ObjC`, `-all_load`,
  rpaths, bitcode, entitlements, and bridging headers
- incremental and parallel builds
- C# compilation
- `dsap inspect`, `dsap licenses`, `dsap extensions`, `dsap gui`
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
| Ruff format check | 124 files already formatted |
| mypy | no issues in 70 source files |
| pytest | 241 passed |
| package build | sdist and wheel built successfully |
| license ledger | `[OK]` |
| `dsap --version` | `Dev ipa code 0.4.0` |
| `dsap build --help` | describes compilation, linking, and `.app` assembly; no IPA claim |
| `dsap doctor --json` | reports `linker.swift` and `linker.apple-clang`; version `0.4.0` |
| fake-toolchain build | exit 0, `app-bundle-complete`, 2 objects, link ok, `Info.plist`/`PkgInfo`/executable present |
| fake linker failure | exit 1, `blocked`, link failed, no app bundle |
| fake invalid Mach-O | exit 1, `blocked`, arm64 Mach-O rejection, no app bundle |

The built artifacts are `dist/dev_ipa_code-0.4.0.tar.gz` and
`dist/dev_ipa_code-0.4.0-py3-none-any.whl`. They are local build outputs, not
published releases.

## Boundary statement

An `app-bundle-complete` result means that `dsap` compiled objects, ran an
Apple-compatible linker driver, verified an arm64 Mach-O executable header, and
assembled a structurally valid `.app` directory. It does **not** mean that the
app is signed, provisioned, installable on a device, or accepted by Apple.

On this machine, without a real Apple toolchain, the honest result is
`compile-complete` or a blocked build, never `app-bundle-complete`. The
fake-toolchain tests verify `dsap`'s own logic and process handling, not Apple's
toolchain.
