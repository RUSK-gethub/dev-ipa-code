# Build System

## Status: analysis foundation only (v0.2.0)

`dsap build` implements the Phase 2 analysis pipeline. It reads `dsap.toml`,
validates the target and configuration, inventories source and header files,
detects languages, resolves dependency requirements, and produces a compiler
dispatch plan.

It does **not** invoke a compiler, link objects, create an app bundle, package
an IPA, sign it, or install it on a device. Without `--analyze`, the command
runs the same pipeline and then stops at the compilation stage with exit code 3.

```powershell
dsap build --analyze
dsap build --analyze --json
dsap build --target ios18.1 --configuration debug --analyze
dsap build
```

`--analyze` is also available as `--dry-run`. `--json` emits the structured
report instead of the human-readable summary.

## Implemented pipeline

```text
SOURCE CODE
    |
PROJECT ANALYZER        implemented
    |
LANGUAGE DETECTOR       implemented
    |
DEPENDENCY RESOLVER     implemented (presence checks only)
    |
COMPILER DISPATCHER     planning implemented; execution stops at Phase 3
    |
COMPILATION             not implemented
    |
LINKER                  not implemented
    |
APP BUILDER             not implemented
    |
RESOURCE PROCESSOR      not implemented
    |
IPA PACKAGER            not implemented
    |
IPA VALIDATOR           not implemented
    |
BUILD REPORT            JSON and human reports implemented for analysis
```

## Implemented stage responsibilities

| Stage | Responsibility |
|---|---|
| Project analyzer | read `dsap.toml`, validate the iOS 17+ target, apply overrides, inventory sources/headers, skip generated and hidden directories |
| Language detector | map extensions to Swift, C, C++, Objective-C, Rust, or C#; check `languages.enabled`; select a compiler adapter |
| Dependency resolver | check selected compiler executables, Apple toolchain presence, and the resource directory; report blockers separately from warnings |
| Compiler dispatcher | produce a per-language dispatch plan (`ready`, `missing-tool`, `unsupported`) without running anything |
| Pipeline | run stages in order, collect diagnostics, and report `analysis-complete`, `blocked`, or `not-implemented` |
| Build report | structured JSON with sources, languages, dependencies, dispatch plans, stages, diagnostics, and summary counts |

## Analysis behavior

- Source extensions: `.swift`, `.c`, `.cc`, `.cpp`, `.cxx`, `.c++`, `.m`,
  `.mm`, `.rs`, `.cs`.
- Header extensions: `.h`, `.hh`, `.hpp`, `.hxx`, `.h++`, `.pch`.
- Excluded from scanning: VCS metadata, virtual environments, caches,
  `node_modules`, hidden directories, `build/`, the configured `build.output`,
  and the resource directory.
- Reparse points (symlinks and junctions) are not followed. Source links are
  skipped with a diagnostic.
- Finding no supported sources is an error and blocks the analysis.
- A source language missing from `languages.enabled` is an error when
  `compiler.strict = true`, otherwise a warning.
- A language with no registered adapter is an error; C# is recognized but has no
  adapter yet.

## Dependency meaning

A dependency check is a presence check, not a compatibility proof.

| Check | Meaning |
|---|---|
| Swift compiler | `swiftc` found on `PATH` |
| C / C++ / Objective-C compiler | a candidate executable found on `PATH` |
| Rust compiler | `rustc` found on `PATH` |
| Apple iOS toolchain | `xcrun`, `xcodebuild`, `codesign`, `SDKROOT`, or `DEVELOPER_DIR` was found |
| Resource directory | the configured directory exists |

Compiler presence does **not** prove that the compiler can target iOS, that the
Apple SDK and linker are compatible, that signing identities exist, or that a
device install will work. The report states this explicitly.

## Exit codes

| Situation | Exit code |
|---|---|
| Analysis completed, with or without warnings | 0 |
| Analysis blocked by errors (for example, no sources) | 1 |
| Invalid target, configuration, or project configuration | 2 |
| Build requested; compilation not implemented | 3 |

## Non-negotiable boundaries

- Do not claim an IPA is installable on a normal iPhone when signing and Apple
  requirements are not satisfied.
- Do not bypass code signing, sandboxing, or distribution controls.
- Validation must not report success for checks it cannot perform.
- Compiler detection alone is not build support.
- GUI and CLI must call the same build service, not separate implementations.
- Phase 2 planning must never be described as a successful compile or package.
