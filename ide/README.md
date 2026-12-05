# IDE

The PySide6 GUI foundation is implemented in v0.7.0. It is a window shell, not a
complete IDE.

Implemented modules:

```text
ide/
    __init__.py
    app/
        activities.py      # Activity Bar definitions
        application.py     # Qt application bootstrap and smoke test
    windows/
        main_window.py     # MainWindow, menus, layout, project loading
    widgets/
        activity_bar.py
        sidebar.py
        editor_area.py
        status_bar.py
    themes/
        __init__.py        # fixed dark stylesheet
```

The implemented scope is the main window, Activity Bar, Sidebar, Editor Area
with a read-only Welcome tab, and Status Bar. Code editing, file tree, search,
multiple tabs, terminal, extensions, and GUI build execution are not
implemented.

The GUI must reuse the shared core services in `dsap/` for configuration,
hashing, diagnostics, and eventually build execution. Do not duplicate build
logic in the GUI.

Run the headless startup check with:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\dsap.exe gui --smoke-test
```

GUI tests live in `tests/gui/`. See `docs/gui-guide.md` for the implemented
behaviour and explicit limitations.
