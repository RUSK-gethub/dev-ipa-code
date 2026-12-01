# v0.1 Implementation Report

Date: 2026-12-02

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Environment survey

| Item | Result |
|---|---|
| OS | Windows 11 (build 26300) |
| Python | CPython 3.11.0 (64-bit) |
| Git | 2.56.1.windows.1 |
| .NET SDK | 10.0.404 |
| Visual Studio | `C:\Program Files\Microsoft Visual Studio\18\Community` exists, but no MSVC C++ tools (`cl.exe`) found |
| Compilers on PATH | no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` |
| Apple iOS SDK | not present; no `xcrun` or `xcodebuild` |
| PySide6 | 6.11.2 available in the system Python, not installed in the project venv |
| gh CLI | installed, but not authenticated |
| Local project folder before work | only `prompt` and `README.md`; not a git repository |

## GitHub state verified before implementation

- Repository: https://github.com/RUSK-gethub/dev-ipa-code
- Visibility: public
- Description matches the exact required text
- License detected as GNU GPL v3.0; remote `LICENSE` is the official 35,149-byte text
- Remote contents: only `LICENSE` and `README.md`
- Public README says the source code is unreleased and still in early development,
  which matches the repository state
- No release artifacts are published

No public repository content was uploaded or modified during this work.

## Implemented in v0.1.0

- `dsap --help`, `dsap --version`
- `dsap init NAME` with validated `dsap.toml`, `Sources/`, `Resources/`,
  `README.md`, and `.gitignore`
- `dsap doctor` human and JSON diagnostics
- `dsap report` human and JSON diagnostics
- `dsap languages` adapter/tool detection
- `dsap clean` with dry-run and path safety
- `dsap credits`
- `dsap hash` with streaming SHA-1/SHA-256, multiple files, progress, JSON, quiet
- `dsap hash verify` with case-insensitive comparison and exit code 4 on mismatch
- Pydantic configuration validation, including path traversal rejection
- Compiler adapter interfaces and discovery for C, C++, Objective-C, Swift, Rust
- Safe subprocess helper with no shell
- GPL-3.0-only licence, third-party notices, and license texts
- Documentation, changelog, CI workflow, and license-ledger check
- 78 unit/integration tests

## Not implemented

- compilation, linking, app bundle creation, IPA packaging, IPA validation
- signing, provisioning, notarization, device install
- `dsap build`, `dsap inspect`, `dsap licenses`, `dsap extensions`, `dsap gui`
  (exit code 3 with an explicit message)
- GUI IDE, integrated terminal, extension runtime
- Windows installer, portable build, published release artifacts
- automatic release `checksums.txt`

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy dsap
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\dsap.exe --help
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe doctor --json
```

Final results on this machine:

| Check | Result |
|---|---|
| Ruff lint | all checks passed |
| Ruff format check | 91 files already formatted |
| mypy | no issues in 47 source files |
| pytest | 78 passed in 10.62 s |
| package build | sdist and wheel built successfully |
| license ledger | `[OK]` |
| CLI smoke tests | help, version, doctor, init, hash, clean verified |
| hash self-check | `LICENSE` SHA-256 `3972dc97...b36986` generated |

The built artifacts are `dist/dev_ipa_code-0.1.0.tar.gz` and
`dist/dev_ipa_code-0.1.0-py3-none-any.whl`. They are local build outputs, not
published releases. The `dist/` and `build/` directories are ignored by Git.

## Deviations and notes

- The public `README.md` was intentionally left unchanged: it already matches the
  actual public state (source unreleased) and the required project description.
- The Windows installer and portable archive do not exist; no links were created
  for them.
- Compiler discovery is not compiler support and is labelled that way in the CLI
  and docs.
- A local Git repository and `main` commit now exist, based on the public
  `origin/main` history. Nothing was pushed to GitHub in this step.
