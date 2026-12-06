# v0.8 Implementation Report

Date: 2026-12-06 (verified)

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 8 adds IDE features to the PySide6 GUI. It is an editor for Dev ipa code
projects, not a complete IDE:

- editable multi-tab editor with dirty-tab tracking and close prompts
- line numbers, current-line highlighting, and regex-based syntax highlighting
  for Swift, C, C++, Objective-C, Rust, Python, TOML, JSON, Markdown, YAML,
  shell, and PowerShell
- word-based completion from language keywords, common types, and identifiers
  in the open document
- project file tree with directory-first ordering, ignored build/VCS
  directories, refresh, and reveal
- literal project-wide search and replace with case and whole-word options,
  result previews, truncation reporting, and atomic writes
- in-editor find/replace dialog
- project diagnostics in the Build page, reusing
  `dsap.build.analyzer.analyze_project`
- dark and light themes, persisted settings, and optional autosave
- keyboard shortcuts, cursor position, and open-file indicators in the Status
  Bar

It does not add an integrated terminal, GUI build execution, build logs,
extension management, Source Control views, semantic completion or an LSP
client, file/line compiler diagnostics with editor markers, code signing,
provisioning, notarization, App Store validation, or device installation.

## Environment

| Item | Result |
|---|---|
| OS | Windows 11 (build 26300) |
| Python | CPython 3.11.0 (64-bit) |
| Git | 2.56.1.windows.1 |
| PySide6 | 6.12.1 installed in the project venv for GUI tests |
| Qt platform for tests | `offscreen` |
| Compilers on PATH | no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` |
| Linkers on PATH | no Apple-compatible `clang`/`clang++` or `swiftc` |
| Apple iOS SDK | not present; no `xcrun`, `xcodebuild`, or `codesign` |
| Signing identity / provisioning profile | not present |

The GUI tests ran on Qt's offscreen platform. They verify startup, widget
construction, signal wiring, editing behaviour, file handling, and project
loading. They do **not** prove visual quality, accessibility, or rendering on
every Windows display configuration; no interactive visual review is claimed.

PySide6 is an optional external dependency installed through the `gui` extra. It
is not vendored into the source tree and is not included in the
`dev-ipa-code` wheel.

## Implemented in v0.8.0

### Qt-free GUI services

- `ide/files.py` loads and saves UTF-8 text atomically, preserves the original
  BOM and newline convention, rejects binary, invalid UTF-8, directory, and
  oversized inputs, and builds a filtered project tree.
- `ide/languages.py` maps file suffixes to language identifiers and supplies
  keyword and common-type tables for completion and highlighting.
- `ide/search.py` performs literal project-wide search and replacement without
  treating user input as a regular expression. It skips binary and oversized
  files, reports truncation, and writes changed files atomically.
- `ide/settings.py` validates, normalises, and persists theme and autosave
  settings, falling back to defaults for missing or corrupt files.
- `ide/diagnostics.py` wraps `dsap.build.analyzer.analyze_project` so the Build
  page shares the core analyzer instead of duplicating build logic.
- `ide/editors/completion.py` extracts the current word prefix and builds a
  sorted, case-insensitive word list from keywords, common types, and document
  identifiers.

### Editor and tabs

- The editor is a `QPlainTextEdit` subclass with a painted line-number gutter
  and current-line highlighting.
- `QSyntaxHighlighter` applies theme-aware palettes for the supported
  languages. Highlighting is regex-based, not a parser or language server.
- Each opened file gets a tab. Tabs show a `*` suffix while modified, and
  closing a modified tab prompts to save, discard, or cancel.
- Saves are atomic and preserve BOM and newline conventions. Reload refuses to
  overwrite a modified tab and reports the conflict.
- Word completion is triggered with `Ctrl+Space` and inserts the selected word
  in place of the current prefix.
- The find/replace dialog supports match case, whole word, find next/previous,
  replace, and replace all in the active tab.
- Tab and Shift+Tab indent, Enter auto-indents, and `Ctrl+G` goes to a line.

### Explorer, Search, Problems, and Settings

- The Explorer shows project metadata and a file tree. Directories sort before
  files, build/VCS/cache directories are hidden, reparse points are skipped,
  and double-click opens a file.
- The Search page groups literal matches by file with line, column, and preview.
  Double-click opens the file at that position. Replace All confirms, writes
  atomically, and reloads unmodified open tabs without overwriting dirty ones.
- The Build page lists project diagnostics from the shared analyzer with
  severity, code, message, hint, and stage. It is explicitly project-level:
  `BuildDiagnostic` has no file/line fields, so the GUI does not jump to a
  source line and does not claim compiler or linker validation.
- The Settings page switches between dark and light themes and configures
  optional autosave. Settings are stored in `gui-settings.json` under the
  per-user configuration directory, with `DSAP_GUI_SETTINGS` as an override.

### Main window integration

- File menu actions for open, save, save all, close tab, and exit.
- Edit menu actions for undo, redo, cut, copy, paste, find, replace, go to line,
  and completion.
- View menu actions for theme selection and the Sidebar toggle.
- `Ctrl+O`, `Ctrl+S`, `Ctrl+Shift+S`, `Ctrl+W`, `Ctrl+F`, `Ctrl+H`, `Ctrl+G`,
  `Ctrl+Space`, `Ctrl+B`, `Ctrl+Tab`, `Ctrl+Shift+Tab`, and `Ctrl+Q`.
- The Status Bar shows the active activity, a short message, project state,
  current file, and cursor line/column.
- Autosave writes only modified tabs and reports failures without stopping the
  application.
- Theme changes are applied to open editors and persisted immediately.
- Closing the window offers to save modified tabs and persists settings.

### Packaging and CI

- `pyproject.toml` includes `ide*` in the package set and declares the optional
  `gui = ["PySide6>=6.5,<7"]` extra.
- Ruff and mypy include the `ide` package.
- CI installs `.[dev,gui]`, runs mypy through the configured file list, runs GUI
  tests with `QT_QPA_PLATFORM=offscreen`, and runs `dsap gui --smoke-test`.
- The third-party ledger records PySide6, its installed Qt modules, and
  shiboken6. GPLv3 texts are stored under `THIRD_PARTY_LICENSES/PySide6/` and
  `THIRD_PARTY_LICENSES/shiboken6/`.

## Tests

New and updated tests cover:

- file-tree ordering, ignored directories, and missing roots
- safe text loading and saving with BOM and CRLF preservation, binary and
  invalid UTF-8 rejection, directory rejection, and size limits
- literal search with case, whole-word, regex metacharacters, truncation,
  binary/oversized skipping, and replacement with BOM preservation
- completion word extraction, minimum length, and current-prefix handling
- settings defaults, normalisation, round-trip persistence, corrupt-file
  fallback, and write errors
- diagnostics for clean projects and missing-source errors
- editor language detection, line numbers, completion, modification and cursor
  tracking, goto-line, find/replace, whole-word replace, auto-indent, save with
  BOM/CRLF preservation, and theme switching
- editor-area open/reuse/save/reload/close, dirty tabs, and theme propagation
- Explorer tree building, file opening, reveal, and missing-project state
- Search panel search, result activation, replace-all, and empty-query handling
- Problems panel clean and error states and detail text
- Settings page emission, programmatic updates, and autosave interval
- main-window composition, activity switching, project loading, invalid
  configuration, Sidebar toggling, open/edit/save/close, search navigation,
  find/replace, autosave, theme persistence, settings loading at startup, About
  text, application reuse, smoke test, and missing-PySide6 handling
- version-dependent CLI tests now read `dsap.__version__` instead of hardcoding
  a release number
- existing CLI/build/hash tests still pass after the version bump

## Not implemented

- integrated PowerShell/cmd terminal and terminal tabs
- GUI build execution and build logs
- extension management and Source Control views
- semantic completion, LSP, debugging, and refactoring tools
- file/line compiler diagnostics and editor error markers
- theme editor and configurable layouts beyond dark/light
- visual and accessibility certification on every Windows display setup
- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- Windows installer and portable distribution

## Verification commands and results

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
# 179 files already formatted

.\.venv\Scripts\python.exe -m ruff check .
# All checks passed!

.\.venv\Scripts\python.exe -m mypy
# Success: no issues found in 103 source files

$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest -q
# 362 passed

.\.venv\Scripts\python.exe -m build
# Successfully built dev_ipa_code-0.8.0.tar.gz and
# dev_ipa_code-0.8.0-py3-none-any.whl

.\.venv\Scripts\python.exe scripts\check_license_ledger.py
# [OK] LICENSE, third-party notices, license texts, and metadata are present

$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\dsap.exe --version
# Dev ipa code 0.8.0

.\.venv\Scripts\dsap.exe gui --smoke-test
# exit code 0
```

The built artifacts are `dist/dev_ipa_code-0.8.0.tar.gz` and
`dist/dev_ipa_code-0.8.0-py3-none-any.whl`. They are local build outputs, not
published releases. No GitHub Release or public artifact was created.

## Remaining boundaries

- The GUI implements the Phase 8 IDE features but is not a complete IDE and
  must not be described as one.
- Offscreen tests are not evidence of visual quality or accessibility.
- PySide6 is optional; a CLI-only installation cannot launch the GUI.
- Completion is word-based and document-local, not semantic completion.
- Syntax highlighting is regex-based and does not validate source code.
- Diagnostics are project-level because the shared `BuildDiagnostic` model has
  no file/line fields; the GUI does not compile, link, package, or claim that
  the project builds.
- No real Apple compiler, linker, SDK, signing identity, or provisioning profile
  exists on this machine.
- Code signing, provisioning, notarization, App Store validation, and device
  installation remain unimplemented.
- A structurally valid unsigned IPA is not installable on a normal iPhone with
  Windows alone.
