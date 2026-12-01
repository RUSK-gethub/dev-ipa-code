# Roadmap

Status reflects the local v0.2 implementation. Public source release and release
artifacts are still pending.

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundation, architecture, directory structure, GPL policy, GitHub references | done locally |
| 1 | CLI foundation: `--help`, `--version`, `init`, `doctor`, `clean`, TOML, logging | done |
| 2 | Core build system: project analyzer, language detector, dependency resolver, dispatcher, diagnostics | analysis and dispatch planning done locally; compiler execution pending |
| 3 | Compiler support: C, C++, Objective-C, Swift, Rust | discovery only |
| 4 | Linker and app builder | not started |
| 5 | IPA packaging, validation, build report | analysis report done; packaging and validation not started |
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
- `dsap build --analyze`; plain `dsap build` stops honestly at exit code 3

Deliberately not implemented:

- compiler invocation, linking, app bundle, IPA packaging, IPA validation
- signing and device install
- GUI, terminal, extensions
- Windows installer/portable distribution
- automated license scanning and release checksums

## Next milestones

### v0.3 candidate: compiler execution

- construct compiler arguments for supported adapters
- execute with timeouts and capture stdout/stderr
- verify target triples, SDK sysroot, and linker requirements before claiming
  iOS compatibility
- keep dispatch planning and diagnostics as the shared core API
- still no false claim of iOS packaging or device install

### v0.4+ candidates

- linker integration where legally and technically possible
- IPA structure packager and validator
- release checksums and installer experiments
- GUI shell on the shared core API

## Rules for status updates

- A command is "implemented" only when normal and error paths are tested.
- A feature is not "done" because an interface or placeholder file exists.
- Windows-only limitations are documented before release.
- GitHub README, description, docs, and actual artifacts must stay consistent.
