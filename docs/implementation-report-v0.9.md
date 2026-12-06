# v0.9 Implementation Report

## Summary

Phase 9 adds an integrated terminal to the PySide6 GUI. The terminal supports
PowerShell 7, Windows PowerShell, and Command Prompt in independent tabs, starts
new shells in the project root, keeps command history per tab, and exposes
shortcuts for running the tested `dsap` CLI.

The release remains a development tool for unsigned IPA workflows on Windows. It
does not implement code signing, provisioning, entitlements, notarization, App
Store validation, device installation, GUI build execution, extensions, or a
Windows installer.

- Version: `0.9.0`
- Phase: 9 (integrated terminal)
- Previous local commit: `101c32a` (Phase 8)
- Verification platform: Windows, Python 3.11, Qt offscreen tests
- Local commit only; nothing was pushed

## Implemented

### Shell discovery

`ide/terminal/shells.py` is Qt-free and contains the shell profiles:

- PowerShell 7 (`pwsh.exe`) is preferred when installed
- Windows PowerShell (`powershell.exe`) is listed separately
- Command Prompt (`cmd.exe`) is started with `/U /Q /K`

Shells are started with an explicit executable and argument list. The GUI never
passes user text through `shell=True` or builds a hidden command string.

The same module computes the terminal `PATH`:

- the running interpreter's `Scripts` directory is prepended when `dsap.exe` or
  `dsap` is present there
- an existing `dsap` found with `shutil.which` is also considered
- duplicate entries are removed

This lets the terminal run `dsap` when the GUI was launched directly from
`.venv\Scripts\dsap.exe` without activating the environment.

### Shell sessions

`ide/terminal/session.py` wraps one `QProcess` per terminal tab:

- merged standard output and standard error
- incremental decoding, so split multibyte characters are not corrupted
- explicit start, command send, stop, and shutdown operations
- state tracking (`idle`, `starting`, `running`, `stopped`, `error`)
- clear error output when the shell executable cannot start

Encoding choices:

- PowerShell is configured for UTF-8 output at startup
- `cmd.exe` uses `/U` and is decoded as UTF-16LE
- command input is written as UTF-8; non-ASCII input to `cmd.exe` depends on the
  system code page and is documented as not guaranteed

### Terminal tabs and UI

`ide/widgets/terminal_panel.py` provides:

- a shell selector and **New Terminal** action
- movable, closable tabs with unique titles (`PowerShell`, `PowerShell 2`, ...)
- a read-only transcript with a 5,000-block cap
- a command input with Up/Down in-memory history
- **Run**, **Clear**, **Restart**, and **Stop** controls
- status labels for stopped, starting, running, and failed states
- a **dsap** button that inserts `dsap ` into the input field

`ide/widgets/bottom_panel.py` adds the Bottom Panel:

- **Terminal**: the functional terminal
- **Output**: read-only placeholder
- **Build Log**: read-only placeholder

The Output and Build Log tabs state that GUI build execution is not implemented.
They do not simulate build output.

### Main-window integration

The main window now contains a vertical splitter between the Editor Area and the
Bottom Panel. The Bottom Panel is hidden by default. Integration includes:

- View menu: Toggle Terminal (`Ctrl+Backtick`), Toggle Bottom Panel (`Ctrl+J`)
- Terminal menu: New Terminal (`Ctrl+Shift+Backtick`), Run dsap Command...
  (`Ctrl+Shift+D`), Run `dsap --version`, Run `dsap doctor`, Clear, Stop, and
  Close All Terminals
- project root propagated to newly created terminals
- theme changes propagated to open terminal widgets
- terminal status messages forwarded to the Status Bar
- all shell processes stopped when the window closes

The terminal is not an Activity Bar entry. It is part of the Bottom Panel, while
the Problems view remains in the Build sidebar page.

## Design decisions

- **Line-oriented terminal, not a pseudo console.** `QProcess` pipes are
  reliable and testable. Full-screen programs that require a real console handle
  are explicitly unsupported instead of appearing to work.
- **Explicit shell profiles.** Shells are discovered once at startup and started
  with fixed arguments. User input is sent to the shell's standard input, not
  interpreted by a second hidden shell.
- **Incremental decoding.** Both UTF-8 and UTF-16LE output can be split across
  `QProcess` chunks, so decoding is stateful.
- **No duplicated CLI logic.** The terminal launches the tested `dsap` entry
  point; it does not reimplement build or hash commands.
- **Honest placeholders.** Output and Build Log are read-only and say that GUI
  build execution is not implemented.
- **No persistent history.** Command history is intentionally in-memory for this
  release, avoiding an unreviewed on-disk command log.

## Tests

New tests cover:

- shell discovery order, fallbacks, and no-shell systems
- `PATH` injection and deduplication
- project-root working-directory selection
- real `QProcess` round trips with a small Python fake shell
- command sending before start and missing-executable errors
- terminal widget history, prefill, clear, and stopped-state handling
- terminal tab creation, unique titles, command execution, closing, and themes
- Bottom Panel tabs, placeholders, output appending, and project-root updates
- main-window terminal toggles, `dsap` actions, status messages, theme
  propagation, project-root propagation, and process shutdown on close

The full suite passes with 390 tests; 93 are GUI tests. Qt tests run with
`QT_QPA_PLATFORM=offscreen`. The terminal session tests use a real local Python
process, not a mocked `QProcess`.

## Verification

The following commands were run locally:

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\dsap.exe gui --smoke-test
```

Results:

- Ruff formatting: 189 files already formatted
- Ruff lint: all checks passed
- mypy: no issues in 108 source files
- pytest: 390 passed
- package build: `dev_ipa_code-0.9.0.tar.gz` and
  `dev_ipa_code-0.9.0-py3-none-any.whl`
- license ledger: `[OK]`
- GUI smoke test: exit code 0
- `dsap --version`: `0.9.0`
- manual terminal checks: PowerShell and `cmd.exe` sessions started, returned
  command output, and `dsap --version` ran inside the PowerShell terminal

## Deliberately not implemented

- GUI build execution, streaming build logs, and artifact views
- full-screen console programs, ConPTY, terminal profiles, split panes,
  persistent history, and shell integration that tracks directory changes
- non-ASCII command input guarantees for `cmd.exe`
- extension management and Source Control views
- file/line compiler diagnostics and editor error markers
- code signing, provisioning, entitlements, notarization, App Store validation,
  and device installation
- Windows installer and portable distribution

The machine used for this work has PowerShell, Windows PowerShell, and
`cmd.exe`, but no Apple compiler, iPhoneOS SDK, signing identity, or provisioning
profile. Real iOS compilation, signing, and device installation remain
unverified and out of scope.

## Changed files

Core terminal code:

- `ide/terminal/__init__.py`
- `ide/terminal/shells.py`
- `ide/terminal/session.py`
- `ide/widgets/terminal_panel.py`
- `ide/widgets/bottom_panel.py`

Integration and presentation:

- `ide/windows/main_window.py`
- `ide/app/application.py`
- `ide/themes/__init__.py`
- `dsap/__init__.py`

Tests:

- `tests/gui/test_terminal_shells.py`
- `tests/gui/test_terminal_session.py`
- `tests/gui/test_terminal_panel.py`
- `tests/gui/test_bottom_panel.py`
- `tests/gui/test_main_window.py`

Documentation:

- `CHANGELOG.md`
- `docs/README.md`
- `docs/architecture.md`
- `docs/roadmap.md`
- `docs/gui-guide.md`
- `docs/terminal-guide.md`
- `docs/getting-started.md`
- `docs/installation.md`
- `docs/troubleshooting.md`
- `docs/cli-reference.md`
- `docs/compiler-setup.md`
- `docs/build-system.md`
- `docs/supported-languages.md`
- `docs/licensing.md`
- `docs/third-party-notices.md`
- `docs/extension-development.md`
- `docs/extension-security.md`
- `ide/README.md`
- `tests/gui/README.md`

## Conclusion

Phase 9 delivers a tested, documented terminal for the GUI without overstating
what it can do. The terminal is a real shell session with explicit encoding and
process lifecycle handling. Build execution, signing, provisioning, extensions,
and device installation remain future work.
