# IDE

The PySide6 GUI is implemented in v0.12.1 with the Phase 8 IDE features, the
Phase 9 integrated terminal, the Phase 10 Extensions page, Phase 11 GUI build
execution, and the Phase 12 UI follow-up: English/Japanese interface text, a
persisted language selector, and immediate language switching. It is a focused
editor for Dev ipa code projects, not a complete IDE.

Implemented modules:

```text
ide/
    __init__.py
    files.py              # safe text loading/saving and project tree
    languages.py          # language metadata and keyword tables
    search.py             # literal project search and replace
    i18n.py               # Qt-free English/Japanese text catalogue
    settings.py           # theme/language/autosave settings persistence
    diagnostics.py        # shared-analyzer diagnostics for the Problems view
    build_worker.py       # QThread wrapper around the shared build service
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
        main_window.py     # MainWindow, menus, shortcuts, project loading, builds
    widgets/
        activity_bar.py
        sidebar.py
        explorer.py        # project file tree
        search_panel.py    # project-wide search/replace
        problems_panel.py  # diagnostics, Analyze/Build, build-log events
        settings_page.py   # language, theme, and autosave settings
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
switching, an English/Japanese interface with a persisted language selector, an
integrated terminal with PowerShell and Command Prompt tabs, an Extensions page
that installs, enables, disables, and removes local extensions, and
analysis/build execution on the shared core API with streaming Build Log output.
Code signing, provisioning, notarization, App Store validation, device
installation, a separate build-artifact view, and translation of technical build,
compiler, linker, extension, or terminal output are not implemented.

The GUI must reuse the shared core services in `dsap/` for configuration,
hashing, diagnostics, extension management, and build execution. Do not
duplicate build or extension-management logic in the GUI. `ProblemsPanel` calls
`dsap.build.run_build` through `BuildWorker`; diagnostics remain project-level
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
