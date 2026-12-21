# Roadmap

Status reflects the local v0.14.0 development build. v0.13.0 is published on
GitHub Releases (unsigned installer, portable archive, and checksums). The
v0.14.0 changes — `dsap update`, SDK-free build reproduction docs, and the
signing/install research memo — are implemented locally; its Windows artifacts
are built and verified in `release/` but not pushed or released. Signing and
device installation remain unimplemented.

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundation, architecture, directory structure, GPL policy, GitHub references | done locally |
| 1 | CLI foundation: `--help`, `--version`, `init`, `doctor`, `clean`, TOML, logging | done |
| 2 | Core build system: project analyzer, language detector, dependency resolver, dispatcher, diagnostics | done locally |
| 3 | Compiler support: C, C++, Objective-C, Swift, Rust | compile-only implemented in v0.3 and tested with fake compiler processes; no real Apple toolchain on this machine |
| 4 | Linker and app builder | link planning/execution, Mach-O verification, Info.plist, resources, and `.app` assembly implemented and tested with fake linker output; no real Apple toolchain on this machine |
| 5 | IPA packaging, validation, build report | unsigned IPA packaging and structural validation implemented and tested with fake artifacts; no real Apple toolchain on this machine |
| 6 | Hash system: SHA-1, SHA-256, file verification, release checksums | done locally in v0.6; CI checksum generation and draft release automation added in v0.12; release checksums published with v0.13.0; `dsap update` verifies release SHA-256 in v0.14.0 |
| 7 | GUI foundation (PySide6) | main window, Activity Bar, Sidebar, Editor Area, and Status Bar implemented and headless-tested in v0.7 |
| 8 | IDE features | code editing, tabs, file tree, search/replace, completion, project diagnostics, autosave, shortcuts, and theme switching implemented and tested in v0.8; file/line compiler diagnostics pending; GUI build execution added in v0.11 |
| 9 | Integrated terminal | PowerShell 7, Windows PowerShell, and `cmd.exe` tabs, project-root working directories, command history, and `dsap` CLI shortcuts implemented and tested in v0.9; GUI build execution added in v0.11 |
| 10 | Extension system | manifest validation, loader, API permission guards, CLI commands, and GUI manager implemented and tested in v0.10; no OS sandbox, registry, signature verification, or auto-update |
| 11 | GUI build execution (user-directed iteration; the master specification's licensing scope is deferred) | shared `run_build` service, background GUI worker, and streaming Build Log implemented and tested in v0.11 with fake toolchains; licensing command remains unimplemented |
| 12 | GitHub integration, CI, releases, docs | public repository and exact description verified; link checks, CI checksum generation, and a tag-triggered draft release workflow added in v0.12; v0.13.0 published on GitHub Releases (2026-12-13); v0.14.0 release artifacts verified locally |
| 12.1 | GUI usability and English/Japanese interface (user-directed follow-up to Phase 12) | translated application-owned GUI text, persisted language setting, immediate switching, and catalogue/regression tests added in v0.12.1; build, compiler, linker, extension, and terminal output remains untranslated |
| 13 | Windows installer and portable build | per-user Inno Setup installer, one-folder PyInstaller build, console-free GUI launcher, portable ZIP, combined checksums, build/verification scripts, CI job, and validation implemented in v0.13.0. v0.14.0 adds `dsap update` with confirmation, SHA-256 verification, and portable backup/rollback; the v0.14.0 artifacts are built and verified locally |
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

## v0.4.0 scope

Implemented and tested:

- object-file collection and validation from successful compilations
- link input validation for objects, SDK presence, frameworks, and libraries
- link command planning for Apple clang (`clang++`/`clang`) and Swift (`swiftc`)
- shell-free linker execution with captured output, return code, and duration
- arm64 Mach-O executable verification; exit code 0 alone is not success
- `[linker]` configuration for frameworks, libraries, and search paths
- framework and library dependency resolution against project paths and the SDK
- `Info.plist` generation and structural validation
- numeric bundle-version sanitisation (`1.2.3-beta` -> `1.2.3`)
- resource inventory, reparse-point skipping, collision detection, safe copy,
  and size verification
- app-bundle assembly with `Info.plist`, `PkgInfo`, executable, and resources
- pipeline outcomes `compile-complete`, `link-complete`, and
  `app-bundle-complete`
- human and JSON reports for link plans, link results, bundle plans, and bundle
  results
- `dsap doctor` linker-driver checks
- Rust linking remains explicitly unsupported

Verified with:

- unit tests for collection, dependency checks, adapter commands, Mach-O
  detection, plist validation, resource safety, and bundle assembly
- fake linker processes for success, non-zero exit, missing output, and invalid
  output
- end-to-end CLI tests with a fake `swiftc` that writes a valid arm64 Mach-O
  header

Deliberately not implemented:

- real-toolchain iOS linking and app-bundle validation on this machine (no
  compiler, Apple linker, or iPhoneOS SDK is installed here)
- IPA packaging, IPA validation, signing, provisioning, notarization, and device
  installation
- Rust executable linking
- C++ runtime libraries, custom linker flags, entitlements, and rpaths
- GUI, terminal, extensions
- Windows installer/portable distribution
- automated license scanning and release checksums

## v0.5.0 scope

Implemented and tested:

- IPA planning from an assembled `.app` bundle, including bundle metadata,
  `PkgInfo`, executable, and output-path validation
- unsigned IPA creation with `Payload/<App>.app` ZIP layout under `build.output`
- deterministic entry ordering, executable permissions, atomic replacement, and
  refusal of reparse points and unsafe paths
- structural IPA validation for ZIP layout, safe paths, duplicate entries,
  symbolic-link entries, `Info.plist`, `PkgInfo`, the bundle executable, and
  SHA-256 generation
- `dsap inspect FILE` for standalone structural validation
- pipeline `package` and `validate` stages with the `ipa-complete` outcome
- human and JSON reports for IPA plans, results, validation, and summaries
- removal of an invalid archive instead of leaving a misleading artifact
- normal, error, boundary, and fake-toolchain end-to-end tests

Verified with:

- unit tests for packaging plans, ZIP contents and permissions, output safety,
  validation failures, temporary-file cleanup, and malformed archives
- end-to-end CLI tests with a fake `swiftc` that writes a valid arm64 Mach-O
  header, followed by bundle assembly, IPA packaging, and `dsap inspect`

Deliberately not implemented:

- real-toolchain IPA validation on this machine (no Apple toolchain is
  installed here)
- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- Rust executable linking
- GUI, terminal, extensions
- Windows installer/portable distribution
- automated license scanning and release checksums

## v0.6.0 scope

Implemented and tested:

- streaming SHA-1 and SHA-256 generation for single and multiple files
- case-insensitive verification with optional `0x` prefixes
- `dsap hash verify` JSON output with match status, digest values, size, and
  duration
- `dsap hash --checksums PATH` generation in the standard `DIGEST  FILE` format
- optional `--base-dir DIR` for release-relative manifest paths
- atomic manifest writes and refusal to write a partial manifest after a file
  error
- `build_checksum_manifest`, `manifest_from_hashes`, `write_checksum_manifest`,
  and `write_checksums` public APIs for build reports and release tooling
- normal and error tests for multiple files, known vectors, large streaming
  input, case-insensitive comparison, mismatch, missing files, directories,
  invalid algorithms, invalid digests, and manifest safety

Verified with:

- unit tests for hash vectors, chunked streaming, progress, manifest formatting,
  relative paths, outside-base rejection, and atomic replacement
- subprocess CLI tests for multi-file JSON, checksum manifests, verify JSON,
  mismatch exit code 4, missing files, directories, and invalid algorithms

Deliberately not implemented:

- publishing release artifacts or `checksums.txt` through GitHub Releases
- CI automation for release checksum generation
- SHA-512
- claims that a matching hash proves publisher identity, distribution
  authenticity, Apple code-signature validity, or device installability

## v0.7.0 scope

Implemented and tested:

- PySide6 GUI foundation launched by `dsap gui`
- main window with menu bar, Activity Bar, Sidebar, Editor Area, and Status Bar
- Activity Bar entries for Explorer, Search, Source Control, Extensions, Build,
  and Settings
- Sidebar page switching and project information loaded through
  `dsap.config.load_project`
- read-only Welcome tab and explicit in-app scope/limitation text
- Status Bar with activity, message, project, and version state
- `Ctrl+B` sidebar toggle and About dialog
- fixed neutral dark theme
- `dsap gui --smoke-test` for headless startup checks
- missing-PySide6 error with an install hint
- offscreen widget tests and a subprocess CLI smoke test
- optional `gui` extra and third-party license ledger entries

Verified with:

- unit tests for activity definitions, widget composition, activity switching,
  project loading, invalid configuration, sidebar toggling, About text,
  application reuse, and missing-dependency handling
- a subprocess `dsap gui --smoke-test` run with `QT_QPA_PLATFORM=offscreen`
- the full existing CLI/build/hash test suite

Deliberately not implemented:

- code editing, file tree, search/replace, multiple editor tabs, syntax
  highlighting, completion, and error markers
- integrated terminal and GUI build execution
- extension management and theme switching
- visual or accessibility certification on every Windows display configuration
- code signing, provisioning, notarization, App Store validation, and device
  installation

## v0.8.0 scope

Implemented and tested:

- editable multi-tab editor with dirty-tab tracking and close prompts
- line numbers, current-line highlighting, and syntax highlighting for Swift, C,
  C++, Objective-C, Rust, Python, TOML, JSON, Markdown, YAML, shell, and
  PowerShell
- word-based completion from keywords, common types, and document identifiers
- project file tree with ignored build/VCS directories, refresh, and reveal
- literal project-wide search and replace with case/whole-word options, result
  previews, truncation reporting, and atomic writes
- in-editor find/replace dialog
- project diagnostics in the Build page, reusing the shared Project Analyzer
- dark/light themes, persisted settings, and optional autosave
- keyboard shortcuts, cursor position, and open-file indicators
- tests for the Qt-free helpers, widgets, editor behaviour, and main-window
  integration

Verified with:

- the full CLI/build/hash test suite
- offscreen GUI tests with `QT_QPA_PLATFORM=offscreen`
- Ruff formatting/lint, mypy, package build, license ledger, and
  `dsap gui --smoke-test`

Deliberately not implemented:

- integrated PowerShell/cmd terminal and terminal tabs
- GUI build execution and build logs
- extension management and Source Control views
- file/line compiler diagnostics and editor error markers
- visual or accessibility certification on every Windows display configuration
- code signing, provisioning, notarization, App Store validation, and device
  installation

## v0.9.0 scope

Implemented and tested:

- integrated terminal tabs for PowerShell 7, Windows PowerShell, and `cmd.exe`
- explicit shell discovery and argument lists; no `shell=True` command strings
- one `QProcess` per tab with merged stdout/stderr and incremental decoding
- project-root working directories for new terminals
- PATH injection so the running `dsap` entry point is reachable
- command input, in-memory Up/Down history, Clear, Restart, Stop, and Run
- `dsap` prefill, `Run dsap Command...`, `dsap --version`, and `dsap doctor`
- Bottom Panel with Terminal, Output, and Build Log tabs; Output and Build Log
  remain read-only placeholders
- terminal-aware dark/light theme styles
- tests for shell discovery, PATH handling, terminal sessions, tabs, history,
  missing shells, the Bottom Panel, and main-window integration

Verified with:

- the full CLI/build/hash test suite
- offscreen GUI tests with `QT_QPA_PLATFORM=offscreen`
- Ruff formatting/lint, mypy, package build, license ledger, and
  `dsap gui --smoke-test`

Deliberately not implemented:

- GUI build execution, streaming build logs, and build output views
- full-screen console programs, ConPTY, terminal profiles, split panes,
  persistent history, and shell integration that tracks directory changes
- non-ASCII command input guarantees for `cmd.exe`
- extension management and Source Control views
- file/line compiler diagnostics and editor error markers
- visual or accessibility certification on every Windows display configuration
- code signing, provisioning, notarization, App Store validation, and device
  installation

## v0.10.0 scope

Implemented and tested:

- strict `extension.json` validation for IDs, names, semantic versions, authors,
  descriptions, entry points, API version `1`, licenses, and permissions
- disabled-by-default installation and explicit enablement
- shared `dsap/extensions/` core used by both the CLI and the GUI
- detection, in-process loading, activation, deactivation, unload, removal, and
  persisted enabled state
- API-level permission guards for project files, processes, network access,
  Status Bar messages, and the shared build core
- path-traversal, absolute-path, alternate-data-stream, symlink, junction, and
  Windows-reserved-name rejection
- local directory and ZIP installation; ZIP extraction rejects traversal,
  backslashes, symlink and encrypted entries, duplicates, and oversized content
- failure isolation: one extension cannot prevent other extensions or the
  CLI/GUI from continuing
- `dsap extensions list|install|enable|disable|remove` with `--json` for `list`
  and `--root` overrides
- GUI Extensions page with install, ZIP install, enable, disable, remove, details,
  permissions, startup loading, Status Bar messages, and close-time unload
- sample `extensions/example-hello/` extension
- unit, archive, context, manager, CLI, integration, and GUI tests for normal and
  malicious cases

Verified with:

- the full CLI/build/hash/GUI test suite
- offscreen GUI tests with `QT_QPA_PLATFORM=offscreen`
- Ruff formatting/lint, mypy, package build, license ledger, and
  `dsap gui --smoke-test`

Deliberately not implemented:

- operating-system sandboxing, separate-process execution, restricted Python
  imports, extension signature verification, registry or URL installation,
  automatic updates, and dependency isolation
- arbitrary extension UI panels, commands, themes, language grammars, and debug
  adapters
- GUI build execution and streaming build logs
- Source Control views and file/line compiler diagnostics
- visual or accessibility certification on every Windows display configuration
- code signing, provisioning, notarization, App Store validation, and device
  installation

## v0.11.0 scope

Implemented and tested:

- Qt-free `BuildRequest` / `run_build` service in `dsap/build/session.py`, shared
  by the CLI build command and the GUI
- `BuildPipeline` progress events for start, status, stage, diagnostic, and finish
  messages, including per-language compile starts
- GUI Build page Analyze and Build actions that run the shared service in a
  background `QThread`
- streaming Build Log output with stage results, diagnostics and hints, and
  final outcomes
- diagnostics tree refresh from the finished `BuildRun`
- failure reporting for project-loading and pipeline errors without crashing Qt
- one active build at a time; controls disable while running and window close is
  refused until the worker finishes
- Build menu actions for Analyze, Build, and Show Build Log, with `Ctrl+Shift+A`
  and `Ctrl+Shift+B`
- unit, session, GUI worker, CLI regression, and failure-path tests
- documentation for the shared build service and GUI build workflow

Verified with:

- the full CLI/build/hash/GUI test suite
- offscreen GUI tests with `QT_QPA_PLATFORM=offscreen`
- Ruff formatting/lint, mypy, package build, license ledger, and
  `dsap gui --smoke-test`

Deliberately not implemented:

- code signing, provisioning, entitlements, notarization, App Store validation,
  and device installation
- a separate build-artifact or IPA output view
- file/line compiler diagnostics and editor error markers
- cancellation of an in-flight compiler or linker process from the GUI
- real iOS compilation, signing, or installation verification on this machine
- licensing inventory commands and licensing release checks
- Source Control views

## v0.12.0 scope

Implemented and tested:

- canonical GitHub repository metadata and an offline link checker for
  `pyproject.toml`, key documentation, and the scanned documentation tree
- release checksum helper that discovers `dist/` artifacts, reuses the streaming
  hash core, writes an atomic SHA-256 `checksums.txt`, and verifies existing
  manifests with traversal and mismatch checks
- CI steps for GitHub link consistency and release checksum generation and
  verification on Windows for Python 3.11, 3.12, and 3.13
- tag-triggered draft release workflow that verifies the tag against
  `dsap.__version__`, builds the package, checksums it, smoke-tests the wheel,
  and creates a draft GitHub Release
- GitHub integration documentation with canonical URLs, publication state, CI
  scope, release steps, and explicit limits
- unit tests for checksum generation, verification, traversal rejection, and the
  link checker, plus the existing full suite

Verified with:

- the full CLI/build/hash/GUI test suite
- offline link checking against the canonical metadata and repository files
- local checksum generation and verification for built package artifacts
- workflow YAML parsing; the release workflow was not executed on GitHub
- Ruff formatting/lint, mypy, package build, license ledger, and
  `dsap gui --smoke-test`

Deliberately not implemented:

- pushing a tag or publishing a GitHub Release; local commits remain unpushed
- executing the draft release workflow on GitHub
- a GitHub API client inside `dsap` for issues, pull requests, tags, or releases
- installer and portable artifacts (Phase 13)
- signed release assets, notarization, or App Store validation
- licensing inventory commands and licensing release checks

## v0.12.1 scope

Phase 12 UI follow-up, implemented and tested:

- Qt-free English and Japanese text catalogue in `ide/i18n.py` with formatting,
  unknown-language fallback, and per-key fallback
- persisted `language` setting with invalid-value normalisation and corrupt-file
  recovery
- language selector in the Settings page that applies immediately without a
  restart and keeps English as the default
- translated menus and actions, Activity Bar tooltips and accessible names,
  Explorer, Search, Build, Extensions, Settings, Status Bar, Find/Replace,
  editor welcome tab, About dialog, file prompts, terminal labels, and Bottom
  Panel tabs
- clearer Settings, welcome, About, and Build descriptions
- catalogue coverage, placeholder parity, English regression, Japanese
  rendering, persistence, and live language-switching tests

Verified with:

- targeted GUI tests and the full CLI/build/hash/GUI test suite
- Ruff formatting/lint, mypy, package build, license ledger, and
  `dsap gui --smoke-test`
- documentation review that distinguishes translated GUI text from untranslated
  technical output

Deliberately not implemented:

- interface languages other than English and Japanese
- translation of build pipeline, compiler, linker, extension-provided, or
  terminal output
- a public release, tag, installer, or portable artifact
- licensing inventory commands and licensing release checks

## v0.13.0 scope

Windows installer and portable distribution, implemented and tested locally:

- one-folder PyInstaller build of the tested `dsap` CLI, including PySide6 and
  pydantic
- console-free .NET Framework launcher for the GUI
- Inno Setup 6 per-user installer with a fixed application ID, Start Menu and
  optional desktop shortcuts, optional current-user `PATH` modification,
  standard uninstall registration, and data-preserving upgrade/uninstall
- portable ZIP with one top-level directory and no registry or `PATH` changes
- version resources for the frozen CLI and installer
- combined SHA-256 `checksums.txt` for the installer, portable archive, wheel,
  sdist, and release documents
- `scripts/build_windows_distribution.py` and
  `scripts/verify_windows_release.py`, the PyInstaller packaging extra, and a
  Windows distribution CI job
- Python and PyInstaller license texts in the third-party ledger

Verified with:

- a local build of `Dev-ipa-code-Setup.exe`, `Dev-ipa-code-Portable.zip`, wheel,
  sdist, release documents, and `checksums.txt`
- checksum verification, portable archive inspection, frozen `dsap --version`,
  `--help`, `doctor --json`, and `gui --smoke-test`
- silent clean install, in-place reinstall, optional `PATH` addition and removal,
  CLI/GUI launch from the installed directory, user-data retention, Start Menu
  and registry registration, and uninstall cleanup
- the full test suite, Ruff, mypy, package build, license ledger, link checks,
  and version consistency checks

Deliberately not implemented or not performed:

- pushing a commit, creating a tag, uploading artifacts, or publishing a
  GitHub Release
- code signing, notarization, provisioning, App Store validation, or device
  installation
- automatic updates or a package-registry release
- a real Apple toolchain run on this machine

## Next milestones

### v0.13+ candidates

- additional interface languages on top of the English/Japanese catalogue, once
  native review is available
- licensing inventory commands and licensing release checks
- signing and provisioning research that does not bypass Apple controls
- review the locally built Phase 13 artifacts and, only after an explicit
  publication decision, create a tag, execute the draft release workflow, and
  publish a human-reviewed release
- extension process isolation or a restricted API host, if demand justifies the
  additional complexity
- C# adapter only after a legally and technically validated AOT path exists

## Rules for status updates

- A command is "implemented" only when normal and error paths are tested.
- A feature is not "done" because an interface or placeholder file exists.
- Fake-toolchain tests are labelled as such; they are not evidence of real iOS
  compilation.
- Windows-only limitations are documented before release.
- GitHub README, description, docs, and actual artifacts must stay consistent.
