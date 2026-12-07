# IDE

The PySide6 GUI is implemented in v0.10.0 with the Phase 8 IDE features, the
Phase 9 integrated terminal, and the Phase 10 Extensions page. It is a focused
editor for Dev ipa code projects, not a complete IDE.

Implemented modules:

```text
ide/
    __init__.py
    files.py              # safe text loading/saving and project tree
    languages.py          # language metadata and keyword tables
    search.py             # literal project search and replace
    settings.py           # theme/autosave settings persistence
    diagnostics.py        # shared-analyzer diagnostics for the Problems view
    app/
        activities.py      # Activity Bar definitions
        application.py     # Qt application bootstrap and smoke test
    editors/
        code_editor.py     # QPlainTextEdit editor, line numbers, completion
        completion.py      # Qt-free word completion
        syntax.py          # regex syntax highlighting (dark/light palettes)
        find_replace.py    # in-editor find/replace dialog
    terminal/
        shells.py          # Qt-free shell discovery and PATH setup
        session.py         # QProcess-backed shell session
    windows/
        main_window.py     # MainWindow, menus, shortcuts, project loading
    widgets/
        activity_bar.py
        sidebar.py
        explorer.py        # project file tree
        search_panel.py    # project-wide search/replace
        problems_panel.py  # project diagnostics
        settings_page.py   # theme and autosave settings
        editor_area.py     # multi-tab editor
        terminal_panel.py  # tabbed PowerShell/cmd terminal
        bottom_panel.py    # Terminal, Output, and Build Log tabs
        extensions_page.py # extension manager: list, details, install, lifecycle
        status_bar.py
    themes/
        __init__.py        # dark and light stylesheets
```

The implemented scope is code editing with syntax highlighting and line numbers,
multiple tabs, a project file tree, literal search/replace, word completion,
project diagnostics, save/autosave settings, keyboard shortcuts, theme
switching, an integrated terminal with PowerShell and Command Prompt tabs, and
an Extensions page that installs, enables, disables, and removes local
extensions. GUI build execution, signing, provisioning, notarization, App Store
validation, and device installation are not implemented.

The GUI must reuse the shared core services in `dsap/` for configuration,
hashing, diagnostics, extension management, and eventually build execution. Do
not duplicate build or extension-management logic in the GUI. Diagnostics
currently reuse `dsap.build.analyzer.analyze_project` and are project-level
because `BuildDiagnostic` has no file/line fields. The Extensions page uses
`dsap.extensions.ExtensionManager`; the terminal launches the tested `dsap` CLI
in a real shell rather than reimplementing CLI commands.

Run the headless startup check with:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\dsap.exe gui --smoke-test
```

GUI tests live in `tests/gui/`. See `docs/gui-guide.md` for the implemented
behaviour and explicit limitations.
