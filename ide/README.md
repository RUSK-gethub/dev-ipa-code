# IDE

The PySide6 GUI IDE is planned for Phase 7-9. No GUI code exists in v0.3.

Planned modules:

```text
ide/
    app/
    windows/
    widgets/
    editor/
    explorer/
    terminal/
    panels/
    themes/
    settings/
```

The GUI must reuse the shared core services in `dsap/` for configuration,
hashing, diagnostics, and eventually build execution. Do not duplicate build
logic in the GUI.
