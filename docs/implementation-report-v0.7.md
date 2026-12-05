# v0.7 Implementation Report

Date: 2026-12-05 (verified)

This report separates what was implemented and tested from what remains
unimplemented. AI assisted with the design, implementation, tests, and
documentation; the checks below are the actual executed checks on this machine.

## Scope

Phase 7 adds the PySide6 GUI foundation. It is a window shell, not a complete
IDE:

- main window with a menu bar
- Activity Bar with Explorer, Search, Source Control, Extensions, Build, and
  Settings entries
- Sidebar with one page per activity
- Editor Area with a read-only Welcome tab
- Status Bar with activity, message, project, and version state
- fixed neutral dark theme
- project information loaded through the shared `dsap.config.load_project` API
- `dsap gui` launcher and `--smoke-test` headless startup check
- explicit missing-PySide6 error with an install hint

It does not add code editing, a project file tree, search/replace, multiple
editor tabs, syntax highlighting, completion, error markers, an integrated
terminal, GUI build execution, extension management, theme switching, code
signing, provisioning, notarization, App Store validation, or device
installation.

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
construction, signal wiring, and project loading. They do **not** prove visual
quality, accessibility, or rendering on every Windows display configuration;
no interactive visual review is claimed.

PySide6 is an optional external dependency installed through the `gui` extra. It
is not vendored into the source tree and is not included in the
`dev-ipa-code` wheel.

## Implemented in v0.7.0

### GUI foundation

- `ide/` is a top-level package included in the wheel.
- Importing `ide` does not import PySide6. The optional dependency is loaded
  only by `ide.app.application.launch`.
- `MainWindow` builds the Activity Bar, Sidebar, Editor Area, and Status Bar
  with stable object names for tests.
- Selecting an Activity Bar entry changes the Sidebar page and Status Bar
  activity label.
- The Explorer page displays the project name, bundle identifier, target, and
  root path from `dsap.config.load_project`.
- A missing project is a normal state. An invalid `dsap.toml` is reported in
  the Sidebar and Status Bar instead of being silently ignored.
- The Welcome tab lists the implemented scope and the explicit limitations.
- `Ctrl+B` toggles the Sidebar. Help -> About shows the version, license,
  repository URL, and limitation text.
- The dark theme is a fixed neutral stylesheet; theme switching is not
  implemented.

### CLI integration

- `dsap gui` launches the GUI.
- `dsap gui --smoke-test` creates the Qt application, builds the main window,
  processes pending events, closes the window, and returns 0 without entering
  the event loop.
- If PySide6 cannot be imported, `dsap gui` raises a user-facing error with exit
  code 1 and an install hint. It does not start a partial window or report a
  false success.
- `licenses` and `extensions` remain honest stubs with exit code 3.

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

- Activity definitions are unique, complete, and have non-empty labels and
  descriptions.
- Main-window composition and object names without a project.
- Activity selection changes the Sidebar page and Status Bar label.
- Project loading through `dsap.config.load_project`, including bundle and
  target details.
- Invalid project configuration is surfaced in the UI.
- Sidebar toggling.
- About text reports the implemented scope and limitations.
- `create_application` reuses an existing `QApplication`.
- `launch(smoke_test=True)` constructs and closes the window.
- A simulated missing PySide6 import becomes a `GuiUnavailableError` with an
  install hint and exit code 1.
- CLI routing to the launcher, `--smoke-test` propagation, missing-dependency
  reporting, and help text.
- A subprocess `dsap gui --smoke-test` run with `QT_QPA_PLATFORM=offscreen`.
- Existing CLI/build/hash tests still pass after the version bump.

## Not implemented

- code editing, file tree, search/replace, multiple editor tabs, syntax
  highlighting, completion, and error markers
- integrated PowerShell/cmd terminal and terminal tabs
- GUI build execution and build logs
- extension management, theme switching, and configurable layouts
- visual and accessibility certification on every Windows display setup
- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- Windows installer and portable distribution

## Verification commands and results

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
# 153 files already formatted

.\.venv\Scripts\python.exe -m ruff check .
# All checks passed!

.\.venv\Scripts\python.exe -m mypy
# Success: no issues found in 89 source files

$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest -q
# 309 passed

.\.venv\Scripts\python.exe -m build
# Successfully built dev_ipa_code-0.7.0.tar.gz and
# dev_ipa_code-0.7.0-py3-none-any.whl

.\.venv\Scripts\python.exe scripts\check_license_ledger.py
# [OK] LICENSE, third-party notices, license texts, and metadata are present

$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\dsap.exe --version
# Dev ipa code 0.7.0

.\.venv\Scripts\dsap.exe gui --smoke-test
# exit code 0
```

The built artifacts are `dist/dev_ipa_code-0.7.0.tar.gz` and
`dist/dev_ipa_code-0.7.0-py3-none-any.whl`. They are local build outputs, not
published releases. No GitHub Release or public artifact was created.

## Remaining boundaries

- The GUI foundation is not a complete IDE and must not be described as one.
- Offscreen tests are not evidence of visual quality or accessibility.
- PySide6 is optional; a CLI-only installation cannot launch the GUI.
- No real Apple compiler, linker, SDK, signing identity, or provisioning profile
  exists on this machine.
- Code signing, provisioning, notarization, App Store validation, and device
  installation remain unimplemented.
- A structurally valid unsigned IPA is not installable on a normal iPhone with
  Windows alone.
