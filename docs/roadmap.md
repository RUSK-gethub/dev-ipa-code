# Roadmap

Status reflects the local v0.3 implementation. Public source release and release
artifacts are still pending.

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundation, architecture, directory structure, GPL policy, GitHub references | done locally |
| 1 | CLI foundation: `--help`, `--version`, `init`, `doctor`, `clean`, TOML, logging | done |
| 2 | Core build system: project analyzer, language detector, dependency resolver, dispatcher, diagnostics | done locally |
| 3 | Compiler support: C, C++, Objective-C, Swift, Rust | compile-only implemented and tested with fake compiler processes; no real Apple toolchain on this machine |
| 4 | Linker and app builder | not started |
| 5 | IPA packaging, validation, build report | analysis/compile report done; packaging and validation not started |
| 6 | Hash system: SHA-1, SHA-256, file verification, release checksums | hashing and verification done; release checksum files pending |
| 7 | GUI foundation (PySide6) | not started |
| 8 | IDE features | not started |
| 9 | Integrated terminal | not started |
| 10 | Extension system | not started |
| 11 | Licensing system and `dsap licenses` | notices manual; command not implemented |
| 12 | GitHub integration, CI, releases, docs | CI and docs added; no release published |
| 13 | Windows installer and portable build | not started |
| 14 | Stable 1.0 | not started |
| 15 | Future expansion (LSP, debugging, themes, speed) | not started |

## v0.1.0 scope

Implemented and tested:

- CLI parser and error boundary
- project scaffold and validated configuration
- environment diagnostics and JSON reports
- compiler detection (no compilation)
- safe cleanup
- streaming SHA-1 / SHA-256 generation and verification
- credits and public project metadata
- unit/integration tests, lint, type check, package build

## v0.2.0 scope

Implemented and tested:

- project analyzer with source/header inventory and exclusion rules
- iOS 17+ target validation and `--target` / `--configuration` overrides
- language detector with `languages.enabled` and strict-mode diagnostics
- dependency resolver for compilers, Apple toolchain presence, and resources
- compiler dispatch planning without execution
- build pipeline stages and structured diagnostics
- human-readable and JSON build reports
- `dsap build --analyze`

## v0.3.0 scope

Implemented and tested:

- compile-only adapters for C, C++, Objective-C, Swift, and Rust
- Apple target triples (`arm64-apple-ios<version>`, `aarch64-apple-ios` for Rust)
- iPhoneOS SDK discovery through `SDKROOT`, `xcrun`, and `DEVELOPER_DIR`
- SDK version reading and target-version checks
- shell-free compiler execution with timeouts and captured stdout/stderr
- object-file verification; exit code 0 without output is a failure
- debug/release compiler flags and per-source object layout
- Swift module builds using `-output-file-map` for multiple files
- Rust crate-root selection and direct `rustc` invocation
- compiler diagnostics in human and JSON reports
- explicit stop before linking; `compile-complete` returns exit code 3
- C# future-adapter design document

Verified with:

- unit tests for command construction and preflight validation
- fake compiler processes for real subprocess execution, failure, and missing
  output cases
- end-to-end CLI test with a fake `swiftc` and SDK

Deliberately not implemented:

- real-toolchain iOS compilation validation on this machine (no compiler or
  Apple SDK is installed here)
- linking, app bundle, resource processing, IPA packaging, IPA validation
- signing and device install
- GUI, terminal, extensions
- Windows installer/portable distribution
- automated license scanning and release checksums

## Next milestones

### v0.4 candidate: linker and app builder

- object-file inventory and linker invocation where a compatible toolchain exists
- library and framework dependency handling
- app bundle layout and resource placement
- keep signing and packaging behind separate, explicit boundaries
- still no false claim that a Windows-only setup produces an installable app

### v0.5+ candidates

- IPA structure packager and validator
- release checksums and installer experiments
- GUI shell on the shared core API
- C# adapter only after a legally and technically validated AOT path exists

## Rules for status updates

- A command is "implemented" only when normal and error paths are tested.
- A feature is not "done" because an interface or placeholder file exists.
- Fake-toolchain tests are labelled as such; they are not evidence of real iOS
  compilation.
- Windows-only limitations are documented before release.
- GitHub README, description, docs, and actual artifacts must stay consistent.
