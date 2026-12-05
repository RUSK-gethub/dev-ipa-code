# GUI Guide

## Status: Phase 7 foundation implemented in v0.7.0

`dsap gui` launches a PySide6 GUI foundation. It is **not a complete IDE**.
The implemented scope is the main window shell:

- Menu Bar
- Activity Bar (Explorer, Search, Source Control, Extensions, Build, Settings)
- Sidebar with one page per activity
- Editor Area with a read-only Welcome tab
- Status Bar

Code editing, a project file tree, search/replace, multiple editor tabs,
syntax highlighting, the integrated terminal, GUI build execution, extension
management, signing, provisioning, notarization, App Store validation, and
device installation are **not implemented**. Use the tested CLI commands for
build, inspection, and hash workflows.

## Install the GUI extra

PySide6 is optional and is not installed by a plain runtime install:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui]"
```

For a runtime-only environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[gui]"
```

If PySide6 is unavailable, `dsap gui` exits with code 1 and prints an install
hint. It does not fall back to a fake window or claim that the GUI started.

## Launch

```powershell
dsap gui
```

Start the command inside a project directory to load its `dsap.toml`. Outside a
project, the window opens normally and the Explorer page and Status Bar report
that no project was found. An invalid `dsap.toml` is shown as a configuration
error instead of being silently ignored.

## Headless startup check

The foundation can be constructed and closed without an interactive desktop:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
dsap gui --smoke-test
```

`--smoke-test` creates the Qt application, builds the main window, processes
pending events, closes the window, and returns exit code 0. It does not enter
the event loop. This checks startup and widget construction; it is not a visual
inspection or a claim that every desktop environment renders identically.

## Implemented behaviour

- Selecting an Activity Bar entry changes the Sidebar page and the Status Bar
  activity label.
- The Explorer page shows the loaded project name, bundle identifier, target,
  and root path from the shared `dsap.config` API. No file tree is built yet.
- The Welcome tab lists the implemented and unimplemented scope.
- The Status Bar shows the active activity, a short message, the project state,
  and the package version.
- `Ctrl+B` toggles the Sidebar.
- Help -> About shows the version, license, repository URL, and the current
  limitations.
- The dark theme is a fixed neutral palette. Theme switching is not implemented.

## Shared core API

The GUI does not reimplement build, configuration, hash, or diagnostics logic.
Project loading goes through `dsap.config.load_project`; future GUI build and
hash actions must use the same public core services as the CLI.

## Layout

```text
Dev ipa code
|
+-- Menu Bar
+-- Activity Bar
+-- Sidebar
+-- Editor Area
+-- Status Bar
```

The bottom panel (Terminal, Problems, Output, Build Log) is not part of the
Phase 7 foundation. It is planned with the integrated terminal and later IDE
work.

## Tests

GUI tests live in `tests/gui/` and run with Qt's offscreen platform:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest tests\gui
```

They cover widget composition, activity switching, project loading, invalid
configuration reporting, sidebar toggling, About text, application reuse,
smoke-test startup, and the missing-PySide6 error path. They do not prove that
the GUI is visually complete or that it works on every Windows display setup.

## Design constraints

- black, grey, and white palette with restrained accent colours
- high legibility for long sessions
- keyboard-first workflows where implemented
- the GUI and CLI share the same core services
- no duplicate build implementation

## Not implemented

- code editing, file tree, search, and multiple editor tabs
- syntax highlighting, line numbers, completion, and error markers
- integrated PowerShell/cmd terminal and terminal tabs
- GUI build execution and build logs
- extension management
- theme switching and configurable layouts
- code signing, provisioning, notarization, App Store validation, and device
  installation

A feature counts as implemented only after it works, has tests where practical,
and is documented. Widget placeholders are not evidence of a working feature.
