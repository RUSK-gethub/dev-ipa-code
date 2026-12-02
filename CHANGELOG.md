# Changelog

All notable changes to Dev ipa code are documented here.

The project uses `MAJOR.MINOR.PATCH` semantic versioning.

## [0.3.0] - 2026-12-02

### Added

- Phase 3 compile-only support for C, C++, Objective-C, Swift, and Rust.
- Compiler adapters now build real commands with `arm64-apple-ios<version>`
  (clang/Swift) or `aarch64-apple-ios` (Rust), an explicit iPhoneOS SDK sysroot,
  include directories, and debug/release flags.
- Shell-free compiler execution with a working directory, timeout, captured
  stdout/stderr, return code, duration, and command list.
- Object-file verification: an exit code of zero without every expected object
  file is reported as a failure.
- Swift multi-file module compilation using `-output-file-map`; single-source
  builds use `-o`.
- Rust crate-root handling (`main.rs`/`lib.rs`, or each file when no root
  exists), direct `rustc` invocation, and `--emit=obj`.
- iPhoneOS SDK discovery through `SDKROOT`, `xcrun --show-sdk-path`, and
  `DEVELOPER_DIR`; `SDKSettings.json` or directory names provide the version.
- SDK-version checks against the project target (`build.sdk-too-old`).
- Compiler-driver checks that reject GCC and MSVC as iOS compilers.
- Build reports include compilation results, commands, logs, object paths, and
  an `objects` summary count.
- `compile-complete` outcome: object compilation succeeded, then the pipeline
  stops before linking with exit code 3.
- C# future-adapter design document.
- Unit and integration tests for command construction, real fake-compiler
  process execution, failure modes, missing output, SDK detection, and
  end-to-end CLI object compilation (151 tests).

### Changed

- Plain `dsap build` now attempts compile-only execution when a compiler and
  iPhoneOS SDK are available. Missing dependencies block the build with exit
  code 1 instead of returning a not-implemented message.
- `dsap build --analyze` remains compiler-free.
- `dsap doctor` and `dsap languages` report SDK discovery and compile-only
  support without claiming linking or signing readiness.
- Version bumped to `0.3.0`.

### Not implemented

- Linking, app-bundle assembly, resource processing, IPA packaging, and IPA
  validation.
- Code signing, provisioning, notarization, and device installation.
- Real iOS compilation validation on the v0.3 development machine, which has no
  compiler or Apple SDK; automated tests use fake compiler processes.
- `dsap inspect`, `dsap licenses`, `dsap extensions`, and `dsap gui` still
  return exit code 3 with an explicit message.
- GUI IDE, integrated terminal, extension runtime, and Windows installer.

## [0.2.0] - 2026-12-02

### Added

- Phase 2 build-analysis foundation in `dsap/build/`: project analyzer,
  language detector, dependency resolver, compiler dispatch planner, and
  pipeline orchestration.
- `dsap build --analyze` (alias `--dry-run`) inventories sources, validates the
  target and configuration, resolves toolchain dependencies, and produces a
  dispatch plan without executing a compiler.
- `dsap build --json` structured build report including sources, languages,
  dependencies, dispatch plans, stages, diagnostics, and a summary.
- iOS 17+ target validation with supported `--target` forms such as `ios17`,
  `ios18.1`, and `ios18.1.2`.
- `--configuration debug|release` override with project-default fallback.
- Structured build diagnostics with severity, code, hint, and stage fields.
- Source discovery that skips VCS metadata, virtual environments, caches,
  `build/`, the configured output directory, the resource directory, hidden
  directories, symlinks, and junctions.
- Apple toolchain presence detection in `dsap/sdk/`; presence is reported as
  unverified and never as build readiness.
- Unit and integration tests for targets, analysis, languages, dependencies,
  dispatch planning, pipeline behavior, and CLI JSON output (119 tests).

### Changed

- `dsap build` now runs the Phase 2 pipeline and stops at the compilation stage
  with exit code 3, because compiler invocation is not implemented.
- CLI help and documentation separate build analysis from compilation.
- Version bumped to `0.2.0`.

### Not implemented

- Compiler invocation, linking, app bundle creation, IPA packaging, and IPA
  validation.
- Code signing, provisioning, notarization, and device installation.
- `dsap inspect`, `dsap licenses`, `dsap extensions`, and `dsap gui` still
  return exit code 3 with an explicit message.
- GUI IDE, integrated terminal, extension runtime, and Windows installer.

## [0.1.0] - 2026-12-02

### Added

- Python package skeleton for the `dsap` CLI (`dsap/`).
- `dsap --help` and `dsap --version`.
- `dsap init NAME` project scaffold with validated `dsap.toml`.
- `dsap doctor` environment diagnostics, including JSON output.
- `dsap report` diagnostic report, including JSON output.
- `dsap clean` safe removal of configured output and `build/`.
- `dsap languages` compiler-adapter discovery.
- `dsap credits` project, license, and repository information.
- `dsap hash` streaming SHA-1 and SHA-256 generation.
- `dsap hash verify` case-insensitive digest verification.
- Multi-file hashing, `--all`, `--json`, `--quiet`, and interactive progress.
- Compiler adapter interfaces for C, C++, Objective-C, Swift, and Rust.
- Pydantic-validated project configuration with path traversal checks.
- Unit and integration tests (78 tests).
- GPL-3.0-only `LICENSE`, third-party notices, and license texts.
- Architecture, CLI, configuration, hashing, roadmap, and troubleshooting docs.
- GitHub Actions CI for Windows, linting, typing, tests, and package builds.

### Not implemented

- Compilation, linking, app bundling, IPA packaging, signing, and validation.
- `dsap build`, `dsap inspect`, `dsap licenses`, `dsap extensions`, and `dsap gui`
  return a clear "not implemented in v0.1.0" error (exit code 3).
- GUI IDE, integrated terminal, extension runtime, and Windows installer.
- Real iOS device installation or execution. These require Apple tooling,
  signing, and distribution workflows that Windows alone does not provide.

### Notes

- SHA-1 is supported for compatibility and identifier checks only. Use SHA-256
  for integrity checks.
- A matching hash does not prove the authenticity of a download source.
