# Changelog

All notable changes to Dev ipa code are documented here.

The project uses `MAJOR.MINOR.PATCH` semantic versioning.

## [Unreleased]

### Added

- Xcode-inspired GUI shell: a centered toolbar jump bar, a horizontal navigator
  icon strip, file-type and activity icons, a read-only right-hand inspector, and
  a debug-area-style bottom panel.
- Theme-aware application, toolbar, navigator, explorer, tab, and panel icons,
  including a packaged Windows application icon used by the frozen executables
  and installer.
- Inspector and jump-bar regression tests, GUI icon tests, and Windows icon
  packaging checks.

### Changed

- Rearranged the main window so the navigator, editor, and inspector form a
  familiar IDE split, with toolbar and View-menu toggles for the sidebar,
  inspector (`Ctrl+Alt+I`), and bottom panel.
- Refreshed the dark and light stylesheets with Xcode-like toolbars, navigator
  tabs, editor tabs, inspector sections, and bottom-panel tabs.
- Release and installation documentation now explains the expected SmartScreen
  warning for unsigned builds and how to verify SHA-256 digests before running
  the installer or portable archive.

### Fixed

- The Windows installer now localizes task, shortcut, and post-install launch
  text in English and Japanese and follows the Windows UI language.
- The GUI follows the Windows UI language on first launch when no settings file
  exists, while preserving a saved language choice.
- The welcome screen and About text no longer expose internal phase numbers.
- The main window title no longer repeats the product name on Windows.
- The Japanese Build Log placeholder wraps cleanly instead of showing a horizontal
  scrollbar.

## [0.13.0] - 2026-12-10

### Added

- Phase 13 Windows distribution:
  - `installer/entrypoint.py`, a thin PyInstaller entry point for the tested
    `dsap` CLI
  - `installer/gui_launcher.cs`, a small .NET Framework launcher that starts
    `dsap.exe gui` without a console window
  - `installer/dev-ipa-code.iss`, an Inno Setup 6 per-user installer with
    Start Menu and optional desktop shortcuts, optional `PATH` modification,
    standard uninstall registration, and preservation of user data
  - `installer/PORTABLE_README.txt` and `installer/RELEASE_README.md`
  - `scripts/build_windows_distribution.py`, which freezes the CLI with
    PyInstaller, compiles the GUI launcher, stages the distribution, creates
    `Dev-ipa-code-Portable.zip`, compiles `Dev-ipa-code-Setup.exe`, optionally
    includes the wheel and sdist, and writes `checksums.txt`
  - `scripts/verify_windows_release.py`, which verifies checksums, the portable
    archive, frozen CLI/GUI behavior, clean install, upgrade, `PATH` handling,
    data retention, Start Menu and registry registration, and uninstall
  - a `packaging` extra with PyInstaller and a `windows-distribution` CI job
- Python 3.11 runtime and PyInstaller bootloader license texts and notices for
  the frozen distribution.
- [v0.13.0 implementation report](docs/implementation-report-v0.13.0.md).

### Changed

- Version bumped to `0.13.0`.
- The draft release workflow now builds, verifies, and uploads the Windows
  installer, portable archive, wheel, sdist, and one combined `checksums.txt`.
- Installation, installer, roadmap, licensing, hash-verification, and GitHub
  integration documentation describe the local Phase 13 artifacts and their
  limits.
- GUI About and welcome text describe the Windows distribution.

### Verification

- Local build produced `Dev-ipa-code-Setup.exe`,
  `Dev-ipa-code-Portable.zip`, wheel, sdist, release documents, and
  `checksums.txt`.
- The local verification script passed checksum, portable, clean install,
  reinstall, `PATH`, CLI, GUI, data-retention, Start Menu, registry, and
  uninstall checks.

### Limits

- No public tag, GitHub Release, download page, or signed artifact has been
  published. The generated artifacts exist only in the local `release/`
  directory, which is ignored by Git.
- The installer is unsigned; SmartScreen warnings are expected.
- No automatic update, code signing, notarization, provisioning, App Store
  validation, or device installation is provided.
- `dsap licenses` remains unimplemented.
- Build pipeline, compiler, linker, extension-provided, and terminal output is
  not translated.

## [0.12.1] - 2026-12-10

### Added

- Phase 12 UI follow-up: an English/Japanese GUI interface.
  - `ide/i18n.py`, a Qt-free catalogue with English and Japanese text,
    formatting helpers, unknown-language fallback to English, and per-key
    fallback for missing translations
  - a persisted **Language** setting in the Settings page, applied immediately
    without restarting the GUI
  - translated menus, actions, Activity Bar tooltips and accessible names,
    Explorer, Search, Build, Extensions, Settings, Status Bar, Find/Replace,
    editor welcome tab, About dialog, file prompts, terminal labels, and Bottom
    Panel tabs
  - English remains the default; saved settings without a language, unknown
    language codes, and malformed translations fall back safely
- Catalogue coverage tests, English regression tests, Japanese rendering tests,
  language persistence tests, and live language-switching tests.
- [v0.12.1 implementation report](docs/implementation-report-v0.12.1.md).

### Changed

- Version bumped to `0.12.1`.
- `GuiSettings` now stores `language` alongside theme and autosave settings.
- The Settings page description and layout were reworded to explain the
  language selector, immediate application, autosave behaviour, and manual save.
- GUI documentation, the GUI guide status, roadmap, test notes, and About/welcome
  text describe the localization scope and the remaining untranslated output.

### Limits

- Build pipeline, compiler, linker, extension-provided, and terminal output is
  not translated.
- `dsap licenses` remains unimplemented.
- Code signing, provisioning, notarization, App Store validation, and device
  installation remain unimplemented.
- No tag, public release, installer, or release artifact has been published.
  Phase 13 installer work has not started.

## [0.12.0] - 2026-12-09

### Added

- Phase 12 GitHub integration and release checksum automation:
  - `scripts/check_github_links.py`, an offline check for canonical repository
    metadata, `pyproject.toml` URLs, key documentation links, and non-canonical
    project URLs in the scanned documentation tree
  - `scripts/generate_release_checksums.py`, which discovers release artifacts,
    reuses the streaming `dsap.hash` core, writes an atomic SHA-256
    `checksums.txt`, and verifies existing manifests with missing-file,
    traversal, malformed-line, and digest-mismatch checks
  - CI steps for GitHub link consistency and release checksum generation and
    verification on Windows for Python 3.11, 3.12, and 3.13
  - `.github/workflows/release.yml`, a tag-triggered workflow that verifies the
    tag against `dsap.__version__`, builds the package, checksums it, smoke-tests
    the built wheel, and creates a **draft** GitHub Release
  - [GitHub integration](docs/github-integration.md) documentation with canonical
    URLs, repository description, publication state, CI scope, release steps, and
    limits
- Unit tests for checksum generation, verification, traversal rejection, and
  GitHub link consistency.

### Changed

- Version bumped to `0.12.0`.
- The public repository state was verified on 2026-12-09: the repository is
  public, its description matches the canonical text, and it listed only
  `README.md` and `LICENSE` with no tags or releases. Local development commits
  remain unpublished.
- CI now runs the GitHub link check and uploads `dist/` with `checksums.txt`.
- Documentation status, installation, roadmap, hash, GUI, language, compiler,
  terminal, licensing, security, and contribution pages describe v0.12 and the
  release automation.
- GUI About and welcome text report the Phase 12 GitHub/release scope while the
  Phase 11 build workflow remains unchanged.
- The `dsap licenses` placeholder now says it is deferred to a future phase
  instead of claiming Phase 11.

### Not implemented

- pushing a tag or publishing a GitHub Release; local commits remain unpushed
- executing the draft release workflow on GitHub during this local phase
- a GitHub API client inside `dsap` for issues, pull requests, tags, or releases
- the Windows installer and portable archive (Phase 13)
- signed release assets, notarization, and App Store validation
- code signing, provisioning, device installation, and licensing inventory
  commands

The release workflow creates a draft only. A human must review the assets,
verify `checksums.txt` through a trusted channel, and publish the release.

## [0.11.0] - 2026-12-09

### Added

- Phase 11 GUI build execution on the shared Qt-free build core:
  - `dsap/build/session.py` with `BuildRequest`, `BuildRunner`, and `run_build`
    for project loading and pipeline construction
  - `BuildPipeline` progress events (`start`, `status`, `stage`, `diagnostic`,
    `finish`) and per-language compile-start reporting in
    `CompilerDispatcher.execute`
  - `ide/build_worker.py`, a `QThread` wrapper that forwards events, successful
    `BuildRun` reports, and user-facing `DsapError` failures
  - Build page **Analyze** and **Build** actions, a diagnostics refresh, and a
    Build Log shortcut
  - streaming Build Log output for stages, diagnostics and hints, and final
    outcomes
  - Build menu actions with `Ctrl+Shift+A` for analysis and `Ctrl+Shift+B` for
    builds
  - one-active-run enforcement, disabled controls while running, and refusal to
    close the window until the worker finishes
- Unit tests for build events, the shared session service, and failure paths;
  GUI tests for background analysis, blocked builds, worker failures, concurrent
  runs, log streaming, and close-time refusal.

### Changed

- `dsap build` now calls `dsap.build.run_build` instead of constructing
  `BuildPipeline` in the CLI command. CLI output and exit codes are unchanged.
- GUI welcome, About, Settings, Activity, and Build-page text describe Phase 11
  and no longer claim that GUI build execution or build logs are unimplemented.
- Bottom Panel Build Log is functional; the Output tab remains a placeholder.
- Version bumped to `0.11.0`.
- Architecture, build-system, GUI, getting-started, roadmap, IDE, and test
  documentation describe the shared build service and its limits.

### Not implemented

- code signing, provisioning, entitlements, notarization, App Store validation,
  and device installation
- a separate build-artifact or IPA output view
- file/line compiler diagnostics and editor error markers
- cancellation of an in-flight compiler or linker process from the GUI
- real iOS compilation, signing, or installation verification on this machine
- licensing inventory commands and release checks
- Source Control views

The GUI uses the same build core as the CLI, but builds still require the
declared compiler, an Apple-compatible linker driver, and an iPhoneOS SDK. A
successful run produces an unsigned IPA; it is not installable without Apple
signing and provisioning.

## [0.10.0] - 2026-12-07

### Added

- Phase 10 extension system in the Qt-free `dsap/extensions/` package:
  - strict `extension.json` models and validation for IDs, semantic versions,
    API version `1`, licenses, permissions, unknown fields, size limits, and
    relative entry points
  - detection, installation, enabled/disabled state persistence, in-process
    module loading, activation/deactivation, and failure isolation
  - API-level runtime guards for project files, external processes, HTTP/HTTPS
    access, Status Bar messages, and the shared build core
  - safe path handling that rejects traversal, absolute paths, alternate data
    streams, symlinks, and junctions
  - local ZIP installation with traversal, symlink, encryption, duplicate-name,
    entry-count, archive-size, and extracted-size checks
- `dsap extensions list`, `install`, `enable`, `disable`, and `remove`, with JSON
  output for `list` and `--root` overrides. `install` accepts a local directory
  or `.zip` archive.
- GUI Extensions page in the Sidebar with details, declared permissions, Refresh,
  Install, Install ZIP, Enable, Disable, and Remove actions. Enabled extensions
  load at GUI startup, their UI messages go to the Status Bar, and they are
  deactivated when the window closes.
- Sample extension under `extensions/example-hello/`.
- Unit, CLI, integration, and GUI tests for normal and malicious manifests,
  archives, path escapes, permissions, lifecycle failures, duplicate IDs, state
  recovery, and UI error handling.
- Extension development and security documentation, including the explicit
  limit that API guards are not an operating-system sandbox.

### Changed

- `extensions` is no longer a stub; the CLI routes to the shared extension
  manager instead of `NotImplementedFeatureError`.
- GUI welcome/About text and the Extensions Activity now describe Phase 10.
- Version bumped to `0.10.0`.
- Architecture, roadmap, CLI, GUI, installation, getting-started, troubleshooting,
  and licensing documentation describe the Phase 10 scope and limits.

### Not implemented

- operating-system sandboxing, separate-process extension execution, signature
  verification, registry/URL installation, automatic updates, and extension
  dependency isolation
- arbitrary extension UI panels, commands, themes, language grammars, and debug
  adapters
- GUI build execution, streaming build logs, Source Control views, file/line
  compiler diagnostics, code signing, provisioning, entitlements, notarization,
  App Store validation, and device installation
- Windows installer and portable distribution

Enabled extensions run in-process with the user's privileges. The permission
system checks API calls; it does not stop extension code from using the standard
library directly. Install and enable only reviewed, trusted extensions.

## [0.9.0] - 2026-12-07

### Added

- Phase 9 integrated terminal under `ide/terminal/` and
  `ide/widgets/terminal_panel.py`:
  - Qt-free shell discovery for PowerShell 7, Windows PowerShell, and
    `cmd.exe`, with explicit executable and argument lists
  - `QProcess` sessions with merged standard output and standard error,
    incremental decoding, queued commands while starting, restart, stop, and
    shutdown handling
  - tabbed terminals with unique titles, close actions, Clear/Restart/Stop/Run
    controls, and in-memory Up/Down command history
  - project-root working directories for new terminals
  - PATH injection so the running `dsap` entry point is available without
    activating the virtual environment
  - `dsap` command prefill, `Run dsap Command...`, `dsap --version`, and
    `dsap doctor` actions
- Bottom Panel with Terminal, Output, and Build Log tabs. Output and Build Log
  are read-only placeholders that state build execution is not implemented.
- View and Terminal menus with `Ctrl+Backtick`, `Ctrl+J`,
  `Ctrl+Shift+Backtick`, and `Ctrl+Shift+D` shortcuts.
- Terminal-aware dark/light theme styles and About/welcome text for v0.9.
- Tests for shell discovery, PATH injection, terminal sessions, terminal tabs,
  command history, missing shells, the Bottom Panel, and main-window terminal
  integration.

### Changed

- The terminal is part of the GUI; `dsap gui` still does not run builds,
  extensions, signing, provisioning, notarization, or device installation.
- Version bumped to `0.9.0`.
- GUI, architecture, roadmap, getting-started, installation, troubleshooting,
  CLI, and terminal documentation now describe the Phase 9 scope and limits.

### Not implemented

- GUI build execution, streaming build logs, and build output views.
- Extension management and Source Control views.
- Full-screen interactive console programs, terminal profiles, split panes,
  persistent history, and shell integration that tracks directory changes.
- File/line compiler diagnostics that jump to an exact source position.
- Code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation.
- Windows installer and portable distribution.

The terminal is line-oriented rather than a Windows pseudo console. PowerShell
uses UTF-8 output; `cmd.exe` uses `/U` UTF-16LE output. Non-ASCII command input
to `cmd.exe` depends on the system code page and is not guaranteed. GUI tests
verify widget and process behaviour on Qt's offscreen platform; they do not
prove visual quality, accessibility, or behaviour on every Windows display
configuration.

## [0.8.0] - 2026-12-06

### Added

- Phase 8 IDE features under `ide/`:
  - editable multi-tab editor built on `QPlainTextEdit`, with dirty-tab
    tracking, UTF-8 loading, atomic saves, and BOM/CRLF preservation
  - line numbers, current-line highlighting, and regex-based syntax
    highlighting for Swift, C, C++, Objective-C, Rust, Python, TOML, JSON,
    Markdown, YAML, shell, and PowerShell
  - word-based completion from language keywords, common types, and identifiers
    in the open document (`Ctrl+Space`)
  - project file tree with directory-first ordering, ignored build/VCS
    directories, refresh, reveal, and double-click to open
  - project-wide literal search and replace with case and whole-word options,
    result previews, truncation reporting, and atomic file writes
  - multiple editor tabs with close prompts for unsaved changes
  - in-editor find/replace dialog (`Ctrl+F` / `Ctrl+H`)
  - project diagnostics in the Build page, reusing
    `dsap.build.analyzer.analyze_project` rather than duplicating build logic
  - settings page for dark/light theme switching and optional autosave
  - keyboard shortcuts for open, save, save all, close tab, find, replace, go to
    line, completion, sidebar toggle, and tab navigation
  - cursor line/column and open-file indicators in the Status Bar
- Tests for file-tree discovery, safe text loading/saving, literal search and
  replacement, completion, settings persistence, diagnostics, editor behaviour,
  tabs, explorer, search panel, problems panel, settings page, and main-window
  integration.

### Changed

- The GUI is no longer a window shell: the Editor Area, Explorer, Search, Build,
  and Settings pages are functional for the documented scope.
- The welcome text and About dialog now describe the Phase 8 scope and
  limitations.
- The dark theme was expanded and a light theme was added; both are selectable
  and persisted in `gui-settings.json`.
- GUI diagnostics are explicitly project-level because the shared
  `BuildDiagnostic` model has no file/line fields. The GUI does not claim
  compiler or linker validation.
- Version bumped to `0.8.0`.

### Not implemented

- Integrated PowerShell/cmd terminal and terminal tabs.
- GUI build execution and build logs.
- Extension management and Source Control views.
- File/line compiler diagnostics that jump to an exact source position.
- Code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation.
- Windows installer and portable distribution.

The GUI tests verify widget behaviour on Qt's offscreen platform. They do not
prove visual quality, accessibility, or behaviour on every Windows display
configuration.

## [0.7.0] - 2026-12-05

### Added

- Phase 7 PySide6 GUI foundation under `ide/`.
- Main window with menu bar, Activity Bar, Sidebar, Editor Area, and Status Bar.
- Activity Bar entries for Explorer, Search, Source Control, Extensions, Build,
  and Settings, with matching Sidebar pages.
- Editor Area with a read-only Welcome tab that states the implemented scope and
  limitations.
- Status Bar showing the active activity, a short message, project state, and
  package version.
- Project information loaded through the shared `dsap.config.load_project` API.
- Invalid `dsap.toml` reporting in the Sidebar and Status Bar instead of a
  silent empty project.
- `Ctrl+B` Sidebar toggle and an About dialog with version, license, repository,
  and limitation text.
- Fixed neutral dark theme for the GUI foundation.
- `dsap gui` command for launching the GUI.
- `dsap gui --smoke-test` for headless startup checks without entering the Qt
  event loop.
- Clear missing-PySide6 error with an install hint and exit code 1.
- Offscreen GUI tests for widget composition, activity switching, project
  loading, invalid configuration, Sidebar toggling, About text, application
  reuse, smoke-test startup, and the missing-dependency path.
- Subprocess CLI smoke test for `dsap gui --smoke-test`.
- Optional `gui` extra with `PySide6>=6.5,<7`.
- PySide6 and shiboken6 entries and license texts in the third-party ledger.

### Changed

- `dsap gui` is no longer an unimplemented stub.
- The `ide` package is included in the wheel and checked by Ruff and mypy.
- CI installs the `gui` extra, checks `ide`, runs GUI tests with
  `QT_QPA_PLATFORM=offscreen`, and runs `dsap gui --smoke-test`.
- Version bumped to `0.7.0`.

### Not implemented

- Code editing, file tree, search/replace, multiple editor tabs, syntax
  highlighting, completion, and error markers.
- Integrated terminal and GUI build execution.
- Extension management, theme switching, and configurable layouts.
- Code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation.
- Windows installer and portable distribution.

The GUI tests verify startup and widget behaviour on Qt's offscreen platform.
They do not prove visual quality, accessibility, or behaviour on every Windows
display configuration. The GUI foundation is not a complete IDE.

## [0.6.0] - 2026-12-05

### Added

- Phase 6 hash-system completion for SHA-1 and SHA-256.
- Streaming multi-file generation with one result per input and per-file error
  reporting that continues with the remaining files.
- Structured `--json` generation output containing the file, byte size, hashes,
  duration, and status.
- Verification JSON output containing expected and actual digests, match state,
  size, duration, and status. Case-insensitive comparison and optional `0x`
  prefixes remain supported.
- `dsap hash --checksums PATH` for `checksums.txt` generation in the standard
  `DIGEST  FILE` format used by `sha1sum` and `sha256sum`.
- `--base-dir DIR` for release-relative manifest paths, with rejection of files
  outside the base directory.
- Atomic checksum-manifest replacement and refusal to write a partial manifest
  when any requested file cannot be hashed.
- Public manifest APIs: `ChecksumLine`, `ChecksumManifest`,
  `build_checksum_manifest`, `manifest_from_hashes`,
  `write_checksum_manifest`, and `write_checksums`.
- `manifest_from_hashes` reuse path so build reports and release tooling do not
  hash large artifacts twice.
- Unit tests for manifest formatting, relative paths, outside-base rejection,
  multiple algorithms, atomic replacement, and missing-algorithm results.
- CLI tests for multi-file JSON, checksum manifests, base-directory paths,
  checksum safety, JSON verification, mismatch status, directories, and invalid
  algorithms.

### Changed

- `dsap hash` JSON generation now uses the shared `FileHashes.to_dict()` shape.
- Verification JSON now includes size, duration, and status in addition to the
  digest fields.
- Documentation describes checksum generation, the manifest API, and the
  integrity-only security boundary.
- Version bumped to `0.6.0`.

### Not implemented

- Publishing release artifacts or `checksums.txt` through GitHub Releases.
- CI automation for release checksum generation.
- SHA-512.
- Code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation.
- GUI, terminal runtime, extension runtime, automated license scanning, and the
  Windows installer.

Hash equality confirms byte identity and file integrity only. It does not prove
publisher identity, distribution authenticity, Apple code-signature validity,
provisioning status, or device installability.

## [0.5.0] - 2026-12-05

### Added

- Phase 5 unsigned IPA packaging and structural validation.
- IPA planning from an assembled `.app` bundle, including `Info.plist`,
  `PkgInfo`, executable, and output-path validation before writing anything.
- Unsigned IPA creation at `<build.output>/<App>.ipa` with the standard
  `Payload/<App>.app` ZIP layout.
- Deterministic entry ordering, `0755` permissions for the bundle executable,
  `0644` permissions for other files, and Unix-created ZIP metadata.
- Atomic replacement of an existing IPA through a temporary file and
  `os.replace`, with temporary-file cleanup on failure.
- Refusal of unsafe relative paths, symbolic links, junctions, bundles outside
  the project, output paths outside the project, and non-directory output
  paths.
- Post-write structural validation of the produced archive. An invalid archive
  is deleted and never reported as a product.
- Structural IPA validator covering ZIP readability, entry safety, duplicate
  case-insensitive entries, encrypted entries, symbolic-link entries, a single
  `Payload/<App>.app` bundle, `Info.plist` keys and types, `PkgInfo`, the bundle
  executable, and SHA-256 generation.
- `dsap inspect FILE` with `--json` for standalone structural IPA validation.
  A valid result explicitly reports `signature_verified: false`.
- Pipeline `package` and `validate` stages and the `ipa-complete` outcome.
- `ipa_plan`, `ipa_result`, validation details, and the `summary.ipa` counter in
  human and JSON build reports.
- IPA output-path, entry-count, size, SHA-256, and structural-validation
  reporting in the human build report and quiet mode.
- Unit tests for packaging plans, ZIP contents and permissions, output safety,
  validation failures, temporary-file cleanup, malformed archives, unsafe
  paths, duplicate entries, multiple apps, symlinks, and metadata mismatches.
- Fake-toolchain integration coverage for link, bundle, package, and `inspect`
  workflows (272 tests).

### Changed

- Plain `dsap build` now packages and validates an unsigned IPA after the app
  bundle is assembled. Exit code 0 means `app-bundle-complete` or
  `ipa-complete`; exit code 3 remains `compile-complete` or `link-complete`.
- `dsap --version`, `dsap doctor`, and the `init` scaffold README report
  version `0.5.0`.
- Documentation now describes the packaging and inspection pipeline and keeps
  signing, provisioning, notarization, and device installation explicitly
  unimplemented.
- Version bumped to `0.5.0`.

### Not implemented

- Real-toolchain IPA packaging and validation on the v0.5 development machine,
  which has no compiler, Apple linker, iPhoneOS SDK, signing identity, or
  provisioning profile; automated tests use fake toolchains and artifacts.
- Code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation. A structurally valid unsigned IPA is not
  installable on a device.
- Rust executable linking.
- Incremental/parallel builds, C# compilation, GUI, terminal, extension runtime,
  automated license scanning, release checksums, and the Windows installer.
- `dsap licenses`, `dsap extensions`, and `dsap gui` still return exit code 3
  with an explicit message.

## [0.4.0] - 2026-12-02

### Added

- Phase 4 linker and app-builder support.
- Object-file collector that accepts only successful, existing, non-empty,
  project-contained `.o` files and rejects duplicates.
- Link input validation for object files, SDK presence, target triples, and
  declared frameworks/libraries.
- Framework and library dependency resolution against project search paths and
  the iPhoneOS SDK (`System/Library/Frameworks`, `usr/lib`).
- `[linker]` configuration with `frameworks`, `libraries`,
  `framework_search_paths`, and `library_search_paths`; names are normalised
  and unsafe paths/flags are rejected.
- Apple clang linker adapter (`clang++`/`clang`, `-isysroot`) for C, C++, and
  Objective-C objects.
- Swift linker adapter (`swiftc`, `-sdk`, `-emit-executable`) for Swift and
  mixed Swift object sets.
- Shell-free linker execution with captured stdout/stderr, return code,
  duration, output size, and command list.
- arm64 Mach-O executable verification: a zero linker exit code with missing,
  empty, or invalid output is a failure.
- Explicit `link.rust-unsupported` warning; Rust executable linking is not
  implemented.
- `Info.plist` generation with bundle identifier, executable, name, numeric
  version, minimum iOS version, iPhoneOS platform, arm64 capability, device
  families, and orientations.
- Numeric bundle-version sanitisation (`1.2.3-beta` becomes `1.2.3`).
- Structural `Info.plist` validation, including required keys, types,
  consistency with `dsap.toml`, and the iOS 17.0 minimum.
- Resource planning with deterministic ordering, `.gitkeep`/`.DS_Store`
  filtering, case-insensitive `Info.plist` rejection, Windows collision
  detection, and reparse-point skipping.
- Safe resource copying with destination-escape checks and size verification.
- App-bundle assembly at `build/app/<configuration>/<Executable>.app` with
  `Info.plist`, `PkgInfo`, the linked executable, and resources.
- Pipeline outcomes `link-complete` and `app-bundle-complete`; `blocked` for
  linker or bundle failures.
- Human and JSON build reports now include link plans, link dependencies, link
  results, bundle plans, bundle results, resource entries, and linked/bundled
  summary counters.
- `dsap doctor` reports linker-driver availability separately from compiler
  availability.
- Unit and integration tests for collection, dependency checks, adapter
  commands, Mach-O detection, plist validation, resource safety, bundle
  assembly, fake linker success/failure/invalid output, and end-to-end CLI
  linking and bundling (241 tests).

### Changed

- Plain `dsap build` now links and assembles an unsigned app bundle when an
  Apple-compatible driver and iPhoneOS SDK are available. Exit code 0 means
  `app-bundle-complete`; exit code 3 means `compile-complete` or
  `link-complete`.
- `compile-complete` no longer describes linking as unimplemented; it means
  linking was not attempted because the link plan was not ready.
- Compiler, dependency, doctor, and troubleshooting messages now distinguish
  compilation, linking, signing, and installation.
- Version bumped to `0.4.0`.

### Not implemented

- Real iOS linking and app-bundle validation on the v0.4 development machine,
  which has no compiler, Apple linker, or iPhoneOS SDK; automated tests use fake
  compiler/linker processes and fake SDK directories.
- IPA packaging, inspection, structural validation, signing, provisioning,
  notarization, and device installation.
- Rust executable linking.
- Automatic C++ runtime libraries, custom linker flags, entitlements, rpaths,
  bitcode, and bridging headers.
- Incremental/parallel builds, C# compilation, GUI, terminal, extension runtime,
  automated license scanning, release checksums, and the Windows installer.
- `dsap inspect`, `dsap licenses`, `dsap extensions`, and `dsap gui` still
  return exit code 3 with an explicit message.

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
