# v0.2 Implementation Report

Date: 2026-12-02

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 2 adds a build-analysis foundation:

- Project Analyzer
- Language Detector
- Dependency Resolver
- Compiler Dispatcher planning
- Build Pipeline
- Structured build diagnostics and reports

It does not add compiler execution. Actual language compilation remains a
Phase 3 task, and packaging, signing, validation, and device installation remain
later-phase tasks.

## Environment

| Item | Result |
|---|---|
| OS | Windows 11 (build 26300) |
| Python | CPython 3.11.0 (64-bit) |
| Git | 2.56.1.windows.1 |
| Compilers on PATH | no `clang`, `gcc`, `swiftc`, `rustc`, or `cl` |
| Apple iOS SDK | not present; no `xcrun` or `xcodebuild` |
| PySide6 | not installed in the project venv |

Because no Apple toolchain or iOS-capable compiler is present, Phase 2 was
validated through unit/integration tests and CLI analysis runs. No compilation,
IPA creation, signing, or device install was performed or claimed.

## Implemented in v0.2.0

- `dsap build --analyze` and `--dry-run` analysis mode
- `dsap build --json` structured build report
- `--target` parsing and iOS 17+ validation
- `--configuration debug|release` override
- Source and header discovery with exclusion rules
- Reparse-point/symlink skipping with diagnostics
- Language detection for Swift, C, C++, Objective-C, Rust, and C#
- `languages.enabled` validation with strict-mode behavior
- Compiler adapter selection for dispatch planning
- Compiler, Apple toolchain, and resource dependency checks
- Explicit distinction between analysis warnings and blockers
- Dispatch plans with `ready`, `missing-tool`, and `unsupported` statuses
- Pipeline stages: analyze, detect, resolve, dispatch, compile
- Plain `dsap build` stops at the compile stage with exit code 3
- Pydantic configuration validation remains in force

## Not implemented

- compiler invocation and argument construction
- object-file generation, linking, and app bundle creation
- resource processing
- IPA packaging, validation, and inspection
- code signing, provisioning, notarization, and device install
- `dsap inspect`, `dsap licenses`, `dsap extensions`, `dsap gui`
- GUI, terminal, extension runtime, and Windows installer

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy dsap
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
| Ruff format check | 104 files already formatted |
| mypy | no issues in 56 source files |
| pytest | 119 passed |
| package build | sdist and wheel built successfully |
| license ledger | `[OK]` |
| analysis smoke test | source inventory, language table, dependency table, dispatch plan, stages, and JSON output verified |
| failure-path smoke test | invalid target returns exit code 2; no sources blocks analysis |
| plain build smoke test | exit code 3 with an explicit compiler-execution message |

The built artifacts are `dist/dev_ipa_code-0.2.0.tar.gz` and
`dist/dev_ipa_code-0.2.0-py3-none-any.whl`. They are local build outputs, not
published releases. The `dist/` and `build/` directories are ignored by Git.

## Deviations and notes

- The public `README.md` was intentionally left unchanged because the public
  repository still contains only `README.md` and `LICENSE`, and source release
  remains out of scope for this step.
- No GitHub content was pushed or modified.
- Compiler detection and dispatch readiness are explicitly labelled as planning,
  not compilation or iOS compatibility proof.
- A local Git commit records this work. Nothing was pushed.
