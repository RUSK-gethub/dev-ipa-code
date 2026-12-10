# v0.12.1 Implementation Report

## Summary

v0.12.1 is a user-directed follow-up to Phase 12. It makes the GUI easier to
understand by adding a persisted English/Japanese language setting, translating
application-owned GUI text, and improving the Settings, welcome, About, and Build
descriptions. It does not start Phase 13 or add installer, signing,
provisioning, notarization, or device-installation support.

- Version: `0.12.1`
- Scope: Phase 12 UI follow-up (GUI clarity and English/Japanese interface)
- Previous local commit: `2cc90e3` (Phase 12)
- Verification date: 2026-12-10
- Verification platform: Windows, Python 3.11, Qt offscreen tests
- Local commit only; nothing was pushed and no release was published

## Interface language

`ide/i18n.py` is a Qt-free catalogue with 286 English and 286 Japanese keys.
Both catalogues have identical keys and identical format placeholders. The
module provides:

- `DEFAULT_LANGUAGE = "en"` and language options with native and English names
- `normalise_language`, which maps unknown, malformed, or missing values to
  English
- `tr(language, key, **values)`, which falls back to English for a missing key
  and leaves a key unchanged when no translation exists
- safe formatting: a malformed translation returns the unformatted template
  instead of raising

English remains the default because the existing GUI tests assert exact English
text. A missing or invalid saved language normalises to English.

`GuiSettings` now stores `language` next to theme and autosave settings.
`SettingsStore` round-trips it, `from_dict` ignores invalid types, and settings
files from earlier versions load with the English default. The Settings page has
a language selector, and a successful change is applied immediately without a
restart.

## Translated scope

The language setting covers application-owned GUI text:

- menus, actions, shortcuts, and About
- Activity Bar labels, tooltips, and accessible names
- Explorer, Search, Problems, Extensions, Settings, and Build page text
- Status Bar messages, including cursor, project, file, save, and terminal state
- Find/Replace dialog and file prompts
- editor welcome tab and its description
- terminal and Bottom Panel labels
- severity labels rendered by the Problems panel

Each widget receives the active language and implements an explicit
`retranslate(language)` method. `MainWindow` rebuilds menus and actions, forwards
the language to child widgets, stores status-message keys for retranslation, and
persists the change through the existing settings store. This avoids duplicating
settings, build, project-loading, search, or hash logic in the GUI.

Technical output is deliberately not translated: build pipeline messages,
compiler and linker diagnostics, extension-provided text, terminal commands and
output, and `dsap` CLI output keep their original language. The documentation
states this limit rather than implying full localization.

## Tests

New and updated automated coverage:

- `tests/gui/test_i18n.py`: catalogue parity, placeholder parity, language
  normalization, native language names, English fallback, missing-key behavior,
  formatting failures, English regression, Japanese rendering, activity
  translation, About translation, and catalogue copy isolation
- `tests/gui/test_ide_settings.py`: language defaults, normalization, persistence,
  invalid values, and store round-trip
- `tests/gui/test_settings_page.py`: language options, change signals, and
  Japanese relabeling
- `tests/gui/test_main_window.py`: saved language at startup, live switching in
  both directions, persistence, menus, status bar, dialogs, Activity Bar,
  Bottom Panel, and welcome tab

Existing English assertions were kept as exact regressions. The full suite
includes the Phase 8-12 CLI, build, hash, extension, terminal, and GUI tests.

No real Apple toolchain, code signing, provisioning, notarization, device
installation, or GitHub release execution was exercised. Japanese text was
rendered in offscreen tests but was not reviewed by a native speaker and was not
checked at every Windows font size or display scale.

## Verification

Commands run on Windows with Python 3.11:

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist --verify
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\python.exe scripts\check_github_links.py
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe gui --smoke-test
```

Results:

- targeted i18n, settings, settings-page, and main-window tests: 52 passed
- GUI suite with Qt offscreen: 124 passed
- `pytest` with Qt offscreen: 580 passed, 3 skipped, 1 warning in 122.86s
  - the 3 skips are file-symlink tests blocked by Windows account privileges
  - the warning is the existing duplicate-name warning in an extension archive
    test
- `ruff format --check .`: passed, 222 files already formatted
- `ruff check .`: passed, no lint findings
- `mypy`: passed, no issues in 123 source files
- package build: passed; produced `dev_ipa_code-0.12.1.tar.gz` and
  `dev_ipa_code-0.12.1-py3-none-any.whl`
- checksum generation and verification: passed, 2 SHA-256 entries in
  `dist/checksums.txt`:
  - wheel: `58fede4ddd3587fc4b8f84cb3f72b0dea562f4beb040f114fa258a8df7a9f720`
  - sdist: `cf8aeb3c0156d27727502278a475c7ce7d772468d4aa5f3f064fa5d3c59ddba9`
- license ledger: passed
- GitHub link check: passed
- `dsap --version`: `Dev ipa code 0.12.1`
- `dsap gui --smoke-test`: exit code 0

## AI involvement

This follow-up was designed and implemented with an AI coding agent (DeepSeek
V4.1 Flash Free in the OpenCode harness). The agent inspected the existing GUI,
introduced the Qt-free catalogue, updated widgets and settings, added tests,
updated documentation, and ran the verification commands. The human operator set
the requirements and must review the commit, the Japanese wording, and any future
public release. AI-assisted tests and documentation are not independent
localization review or security audits.

## Not implemented

- interface languages other than English and Japanese
- translation of build pipeline, compiler, linker, extension-provided, or
  terminal output
- native-speaker review and font/display-scale validation for Japanese text
- a Windows installer or portable archive (Phase 13)
- code signing, provisioning, notarization, App Store validation, or device
  installation
- licensing inventory commands; `dsap licenses` remains unimplemented
- pushing a tag or publishing a GitHub Release; local commits remain unpushed
