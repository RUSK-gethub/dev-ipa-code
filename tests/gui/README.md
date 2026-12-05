# GUI Tests

These tests cover the Phase 7 PySide6 GUI foundation. They run with Qt's
offscreen platform so no interactive desktop is required:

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
- About text states the implemented scope and limitations.
- `create_application` reuses an existing `QApplication`.
- `launch(smoke_test=True)` constructs and closes the window.
- A missing PySide6 installation becomes a user-facing error with an install
  hint.

The tests do not prove visual quality, accessibility, or behaviour on every
Windows display configuration. PySide6 is an optional dependency; tests that
need Qt are skipped when it is not installed. CI installs the `gui` extra and
sets `QT_QPA_PLATFORM=offscreen`.
