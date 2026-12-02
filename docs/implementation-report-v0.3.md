# v0.3 Implementation Report

Date: 2026-12-02

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 3 adds compile-only compiler support:

- compiler command construction for C, C++, Objective-C, Swift, and Rust
- iPhoneOS SDK discovery and version checks
- shell-free compiler execution with captured output
- object-file generation and verification
- compile-stage reporting in human and JSON output

It does not add linking, app-bundle assembly, resource processing, IPA
packaging, code signing, validation, or device installation. A successful
compile-only build produces object files, not an app or IPA.

C# remains recognized by the analyzer but has no adapter. A separate
[C# adapter design](csharp-adapter-design.md) records the constraints for
future work.

## Environment

| Item | Result |
|---|---|
| OS | Windows 11 (build 26300) |
| Python | CPython 3.11.0 (64-bit) |
| Git | 2.56.1.windows.1 |
| Compilers on PATH | no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` |
| Apple iOS SDK | not present; no `xcrun` or `xcodebuild` |
| PySide6 | not installed in the project venv |

Because no iOS-capable compiler or Apple SDK is present, no real iOS
compilation was performed. The execution path was tested with fake compiler
processes and fake SDK directories. Those tests exercise `dsap`'s process
execution, parsing, output verification, and failure handling; they are not
evidence that a real Apple toolchain works with this build system.

## Implemented in v0.3.0

- C, C++, and Objective-C clang-style command construction:
  - `-target arm64-apple-ios<version>`
  - `-isysroot <SDK>`
  - `-x c`, `-x c++`, `-x objective-c`, or `-x objective-c++`
  - `-c` and an explicit `-o` object path
- Swift module compilation:
  - single source uses `-o`
  - multiple sources use a generated `-output-file-map`
  - module name derived from the project name and sanitised
- Rust direct `rustc` invocation:
  - `--target aarch64-apple-ios`
  - `--emit=obj`
  - `main.rs`/`lib.rs` crate roots, or each file when no conventional root
    exists
- Debug and release flags for each language.
- Deterministic object paths under
  `build/objects/<configuration>/<language>/<source>.o`.
- iPhoneOS SDK discovery through:
  1. `SDKROOT`
  2. `xcrun --sdk iphoneos --show-sdk-path`
  3. the newest `iPhoneOS*.sdk` below `DEVELOPER_DIR`
- SDK version reading from `SDKSettings.json` or the directory name.
- `build.sdk-too-old` when the SDK predates the project deployment target.
- Dependency blockers for missing compilers and a missing SDK. Compilation is
  not attempted while any blocker exists.
- GCC and MSVC are detected for diagnostics but rejected as iOS compilers.
- Shell-free process execution with a timeout, working directory, and captured
  stdout/stderr, return code, duration, and command list.
- Post-compilation verification that every expected object exists and is
  non-empty; exit code 0 with missing output is a failure.
- `compile-complete` pipeline outcome. The pipeline stops before linking and
  returns exit code 3.
- Human and JSON compilation reports with commands, output, object paths, and
  an object count.
- `--verbose` build output exposes commands and output paths.
- Updated `doctor` and `languages` output that distinguishes compiler detection
  and object compilation from linking and signing readiness.

## Not implemented

- linking and linker invocation
- app-bundle assembly and resource processing
- IPA packaging, inspection, and structural validation
- code signing, provisioning, notarization, and device installation
- real-toolchain iOS compilation validation on this machine
- incremental and parallel builds
- C# compilation
- `dsap inspect`, `dsap licenses`, `dsap extensions`, `dsap gui`
- GUI, terminal, extension runtime, and Windows installer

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
```

Final results on this machine:

| Check | Result |
|---|---|
| Ruff lint | all checks passed |
| Ruff format check | 109 files already formatted |
| mypy | no issues in 58 source files |
| pytest | 151 passed |
| package build | sdist and wheel built successfully |
| license ledger | `[OK]` |
| analysis smoke test | 1 Swift source analyzed; 2 blockers reported; exit code 0 |
| plain build smoke test | blocked before execution by missing compiler and SDK; exit code 1 |
| JSON smoke test | `analysis-complete`, 1 source, 0 objects |
| fake-toolchain tests | real subprocess execution, output creation, nonzero exit, and missing-output failure covered |

The built artifacts are `dist/dev_ipa_code-0.3.0.tar.gz` and
`dist/dev_ipa_code-0.3.0-py3-none-any.whl`. They are local build outputs, not
published releases. The `dist/` and `build/` directories are ignored by Git.

## Deviations and notes

- The public `README.md` was intentionally left unchanged because the public
  repository still contains only `README.md` and `LICENSE`, and source release
  remains out of scope for this step.
- No GitHub content was pushed or modified.
- Compiler detection, command construction, and object generation are not proof
  of a complete iOS build. Linking, packaging, and signing remain required.
- The fake compiler used by the test suite is a Windows `.cmd` wrapper around
  Python. It writes object files and can simulate failures; it does not parse
  source code or produce Mach-O objects.
- A local Git commit records this work. Nothing was pushed.
