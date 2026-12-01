# Roadmap

Status reflects the local v0.1 implementation. Public source release and release
artifacts are still pending.

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundation, architecture, directory structure, GPL policy, GitHub references | done locally |
| 1 | CLI foundation: `--help`, `--version`, `init`, `doctor`, `clean`, TOML, logging | done |
| 2 | Core build system: project analyzer, language detector, dependency resolver, dispatcher, diagnostics | not started |
| 3 | Compiler support: C, C++, Objective-C, Swift, Rust | discovery only |
| 4 | Linker and app builder | not started |
| 5 | IPA packaging, validation, build report | not started |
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

Deliberately not implemented:

- compile, link, app bundle, IPA packaging, IPA validation
- signing and device install
- GUI, terminal, extensions
- Windows installer/portable distribution
- automated license scanning and release checksums

## Next milestones

### v0.2 candidate: build analysis foundation

- project analyzer and language detector
- compiler adapter capabilities and target validation
- dependency resolver with clear diagnostics
- pipeline stage interfaces and build report model
- still no false claim of iOS packaging or device install

### v0.3+ candidates

- linker integration where legally and technically possible
- IPA structure packager and validator
- release checksums and installer experiments
- GUI shell on the shared core API

## Rules for status updates

- A command is "implemented" only when normal and error paths are tested.
- A feature is not "done" because an interface or placeholder file exists.
- Windows-only limitations are documented before release.
- GitHub README, description, docs, and actual artifacts must stay consistent.
