# IDE

The PySide6 GUI is implemented in v0.8.0 with the Phase 8 IDE features. It is a
focused editor for Dev ipa code projects, not a complete IDE.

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
        status_bar.py
    themes/
        __init__.py        # dark and light stylesheets
```

The implemented scope is code editing with syntax highlighting and line numbers,
multiple tabs, a project file tree, literal search/replace, word completion,
project diagnostics, save/autosave settings, keyboard shortcuts, and theme
switching. The integrated terminal, GUI build execution, extensions, signing,
provisioning, notarization, App Store validation, and device installation are
not implemented.

The GUI must reuse the shared core services in `dsap/` for configuration,
hashing, diagnostics, and eventually build execution. Do not duplicate build
logic in the GUI. Diagnostics currently reuse
`dsap.build.analyzer.analyze_project` and are project-level because
`BuildDiagnostic` has no file/line fields.

Run the headless startup check with:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\dsap.exe gui --smoke-test
```

GUI tests live in `tests/gui/`. See `docs/gui-guide.md` for the implemented
behaviour and explicit limitations.
