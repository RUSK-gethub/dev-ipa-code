# Changelog

All notable changes to Dev ipa code are documented here.

The project uses `MAJOR.MINOR.PATCH` semantic versioning.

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
