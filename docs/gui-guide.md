# GUI Guide

## Status: not implemented

The GUI IDE is planned for Phase 7-9. `dsap gui` returns exit code 3 in v0.1.
There is no PySide6 application code, editor, explorer, terminal, or settings UI
in this repository yet.

## Planned layout

```text
Dev ipa code
|
+-- Menu bar
+-- Activity bar (Explorer, Search, Source Control, Extensions, Build, Settings)
+-- Sidebar
+-- Editor area (tabs, line numbers, syntax highlighting, search/replace)
+-- Bottom panel (Terminal, Problems, Output, Build Log)
+-- Status bar
```

## Planned design constraints

- dark, neutral palette (black/grey/white), restrained accent colors
- high legibility for long sessions
- movable panels and keyboard-first workflows
- GUI uses the same core build, config, hash, and diagnostics services as the CLI
- no duplicate build implementation

## Honest acceptance criteria

A GUI feature counts as implemented only after it works, has tests where
practical, and is documented. Mock screenshots or placeholder windows are not
functional GUI support.
