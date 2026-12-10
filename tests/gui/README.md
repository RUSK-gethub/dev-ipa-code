# GUI Tests

These tests cover the Phase 8 PySide6 GUI features, the Phase 9 integrated
terminal, the Phase 10 Extensions page, Phase 11 GUI build execution, and the
Phase 12 UI follow-up with English/Japanese interface text and live language
switching. They run with Qt's offscreen platform so no interactive desktop is
required:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest tests\gui
```

Coverage:

- Activity definitions are unique and complete.
- The main window contains the Activity Bar, Sidebar, Editor Area, and Status
  Bar with the expected object names and initial state.
- Activity selection switches the Sidebar page and Status Bar label.
- Project loading uses `dsap.config.load_project` and reports project details.
- Invalid project configuration is shown as an error, not hidden.
- The Sidebar can be toggled.
- File-tree discovery sorts directories first and ignores build/VCS noise.
- Text files load and save atomically with BOM and newline preservation; binary,
  invalid UTF-8, directory, and oversized inputs are rejected.
- Literal project search handles case, whole-word, truncation, and regex
  metacharacters safely; replacement preserves file conventions.
- Completion offers keywords, types, and document identifiers.
- Translation catalogues have identical keys and placeholders, unknown languages
  and missing keys fall back to English, English wording stays stable, Japanese
  text renders, and activities and About text are translated.
- Settings normalise and persist theme, language, and autosave values and recover
  from corrupt files.
- Language selection persists, retranslates menus, pages, dialogs, the status
  bar, and the welcome tab immediately, and switches back to English.
- Diagnostics reuse the shared analyzer and distinguish clean analysis from
  missing-source errors.
- The code editor tracks modification and cursor state, navigates lines, finds
  and replaces, auto-indents, saves, and switches syntax themes.
- The editor area opens, reuses, saves, reloads, and closes tabs.
- Explorer, Search, Problems, and Settings pages behave correctly.
- Shell discovery prefers PowerShell 7, includes Windows PowerShell and
  `cmd.exe`, handles no-shell systems, and injects the `dsap` scripts directory
  into `PATH`.
- Terminal sessions start a real process, send commands, merge output, decode
  incrementally, stop, and report missing executables.
- Terminal tabs start in the project root, create unique titles, run commands,
  prefill `dsap`, close and stop their shells, and propagate theme changes.
- The Bottom Panel exposes Terminal, Output, and Build Log tabs; the Build Log
  streams build events while Output remains an explicit placeholder.
- Main-window integration covers open/edit/save, search result navigation,
  find/replace, autosave, theme persistence, terminal toggles, `dsap` actions,
  build-log streaming, close-during-build refusal, and About text.
- The Build page runs shared analysis and build requests in a worker thread,
  disables controls while running, rejects concurrent runs, refreshes
  diagnostics from the finished report, and reports worker failures with hints.
- The Extensions page lists installed extensions and permissions, enables and
  disables them, reports activation errors, installs ZIP archives, and removes
  extensions after confirmation.
- The main window loads enabled extensions at startup, routes their `ui` messages
  to the Status Bar, and deactivates them when it closes.
- `create_application` reuses an existing `QApplication`.
- `launch(smoke_test=True)` constructs and closes the window.
- A missing PySide6 installation becomes a user-facing error with an install
  hint.

The tests do not prove visual quality, accessibility, or behaviour on every
Windows display configuration. PySide6 is an optional dependency; tests that
need Qt are skipped when it is not installed. CI installs the `gui` extra and
sets `QT_QPA_PLATFORM=offscreen`.
