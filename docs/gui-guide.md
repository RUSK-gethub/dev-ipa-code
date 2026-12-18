# GUI Guide

## Status: Xcode-inspired shell in the current development build; GUI build execution in v0.11.0, English/Japanese interface in v0.12.1, and Windows distribution in v0.13.0

`dsap gui` launches a PySide6 desktop editor for Dev ipa code projects. It is
still **not a complete IDE** and does not replace the tested CLI for inspection
or hash workflows.

Implemented in v0.13.0 and the current development build:

- Menu Bar, toolbar with a centered jump bar, top navigator icon strip, sidebar,
  tabbed editor area, right-hand inspector, resizable bottom debug area, and
  Status Bar
- theme-aware toolbar, navigator, status, and file-type icons
- project file tree with refresh and double-click to open
- editable multi-tab text editor with dirty-tab tracking
- line numbers, current-line highlighting, and syntax highlighting
- word-based completion (`Ctrl+Space`)
- in-editor find/replace (`Ctrl+F` / `Ctrl+H`)
- project-wide literal search and replace
- project diagnostics in the Build page
- **Analyze** and **Build** actions that run the shared core build pipeline in a
  background thread
- streaming stage, status, diagnostic, and result messages in the Build Log tab
- save, save all, close-tab prompts, and optional autosave
- dark and light themes with persisted settings
- English and Japanese interface text with a persisted language selector and
  immediate switching
- keyboard shortcuts and cursor position indicators
- integrated terminal tabs for PowerShell, Windows PowerShell, and Command
  Prompt, with project-root working directories and command history
- `dsap` CLI shortcuts that run commands in the active terminal
- Extensions page with installed-extension list, manifest details, declared
  permissions, Refresh, Install directory, Install ZIP, Enable, Disable, and
  Remove actions
- enabled extensions load at GUI startup; `ui` messages go to the Status Bar and
  extensions are deactivated when the window closes

Not implemented:

- separate build-artifact and IPA output views; the Build Log is the build output
  surface
- Source Control views
- operating-system extension sandboxing, extension process isolation, signature
  verification, registry/URL installation, and automatic updates
- arbitrary extension panels, commands, themes, language grammars, or debug
  adapters
- file/line compiler diagnostics that jump to an exact source position
- full-screen interactive console programs in the terminal
- code signing, provisioning, notarization, App Store validation, and device
  installation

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
project, the window opens normally and the Explorer, Search, Build, and Status
Bar report that no project was found. An invalid `dsap.toml` is shown as a
configuration error instead of being silently ignored.

## Window layout

The window follows an Xcode-inspired arrangement:

- the toolbar groups Open, Save, navigator/inspector/debug-area toggles, a
  centered jump bar, and Analyze/Build actions
- navigator icons sit in a strip directly above the sidebar; clicking one
  switches the sidebar page and reopens the sidebar when it is hidden
- the jump bar shows the project, the active file's relative directory, and its
  name; the project segment returns to the Explorer and the file segment lists
  open editor tabs
- the inspector on the right shows read-only metadata for the active file and
  project
- the bottom panel is the debug-area-style surface for the terminal, Output, and
  Build Log tabs

Toggle the sidebar with `Ctrl+B`, the inspector with `Ctrl+Alt+I`, and the bottom
panel with `Ctrl+J`. These toggles are also available from the View menu and the
toolbar. The inspector is hidden by default.

The inspector reports the file path, language, logical line count, UTF-8
encoding (with or without BOM), and saved/modified state, plus the project name
and root. It deliberately does not expose build settings, a debugger, signing
identities, simulators, or devices: those features are not implemented, and the
GUI does not simulate them.

## Explorer

The Explorer page shows the project name, bundle identifier, target, and root
path. The file tree is built by `ide.files.build_file_tree`:

- directories sort before files, case-insensitively
- VCS metadata, virtual environments, caches, `node_modules`, and `build`
  directories are hidden
- the configured `build.output` directory is hidden
- reparse points (symlinks and junctions) are skipped
- double-click a file to open it in the editor
- **Refresh** rescans the project after external changes

Only UTF-8 text files up to 2 MB can be opened. Binary files and larger files
are rejected with a user-facing error rather than being corrupted or silently
truncated.

## Editor and tabs

Each opened file gets its own tab. Tabs show a `*` suffix while the document has
unsaved changes. Closing a modified tab asks whether to save, discard, or
cancel. The editor provides:

- line numbers and current-line highlighting
- syntax highlighting for Swift, C, C++, Objective-C, Rust, Python, TOML, JSON,
  Markdown, YAML, shell, and PowerShell
- tab and Shift+Tab indentation, auto-indent on Enter, and 4-space tabs
- undo/redo, cut/copy/paste, and standard text navigation from Qt
- save with `Ctrl+S` and save all with `Ctrl+Shift+S`
- go to line with `Ctrl+G`
- word completion with `Ctrl+Space`

Saving writes UTF-8 atomically and preserves the file's original BOM and
newline convention. The editor normalises newlines internally to `\n`.

Completion is intentionally simple: it offers language keywords, common types,
and identifiers already present in the open document. It is not semantic
completion, not a language server, and does not analyse types or imports.

## Find and replace in the editor

`Ctrl+F` opens the Find and Replace dialog in find mode. `Ctrl+H` opens it in
replace mode. The dialog supports match case, whole word, find next/previous,
replace, and replace all within the active editor tab. Replace-all changes are
grouped into the document's normal undo history.

## Project search and replace

The Search page performs literal project-wide search. Regular expressions are
**not** supported, so user input cannot accidentally become a pattern. Options:

- match case
- whole word
- up to 200 matches per search, with explicit truncation reporting

Results are grouped by file and show line, column, and a one-line preview.
Double-click a result to open the file at that position. **Replace All** asks
for confirmation, writes changed files atomically, and reloads open unmodified
tabs. Open tabs with unsaved changes are not overwritten; a status message
reports the conflict.

The search excludes the same build/VCS/cache directories as the Explorer and
skips binary or oversized files.

## Build page and build execution

The Build activity shows project diagnostics and runs the same Qt-free build core
as `dsap build`. It offers:

- **Refresh Diagnostics** - re-run the shared Project Analyzer and refresh the
  diagnostics tree.
- **Analyze** - run the full analysis pipeline (`dsap build --analyze`
  equivalent) without compiling.
- **Build** - compile, link, assemble the app bundle, and package an unsigned IPA
  when the configured toolchain is available.
- **Build Log** - show the Bottom Panel with the Build Log tab selected.

Analysis and builds run in a background thread, so the editor stays responsive.
The Build Log streams start, status, stage, diagnostic, and finish messages while
the run is in progress. Stage names match the CLI report: `analyze`, `detect`,
`resolve`, `dispatch`, `compile`, `link`, `bundle`, `package`, and `validate`.

Only one analysis or build run can be active at a time. The Analyze and Build
buttons are disabled while it runs, and closing the window is refused until the
run finishes. If project loading or the pipeline raises a user-facing error, the
message and hint are written to the Build Log and the Status Bar reports the
failure. A blocked build lists its diagnostics in the Build page.

These are still project-level diagnostics. The shared `BuildDiagnostic` model has
no file/line fields, so the GUI cannot jump to an exact source line.

Builds use the same compiler, linker, and SDK/stub selection as the CLI. With a
declared compiler and an Apple-compatible linker driver plus iPhoneOS SDK, the
SDK is used. When no usable SDK is present but LLVM `clang` + `ld64.lld` are
available, the shared pipeline uses generated TBD stubs and minimal headers to
produce an unsigned IPA. A successful run produces an unsigned, structurally
validated IPA; the GUI never signs, provisions, notarizes, installs, or validates
an app with Apple services. `dsap inspect` is structural only and does not verify
signatures, provisioning, entitlements, or device behavior. The tested CLI
remains available for inspection and hashing:

```powershell
dsap build --analyze
dsap build
dsap inspect FILE.ipa
dsap hash FILE.ipa
```

## Integrated terminal

The Bottom Panel hosts a line-oriented terminal with independent shell tabs.
`Ctrl+Backtick` toggles the panel with the Terminal tab selected, and `Ctrl+J`
toggles the panel without changing tabs. `Terminal > New Terminal` opens another
tab in the selected shell.

Shell support:

- PowerShell 7 (`pwsh.exe`) when installed
- Windows PowerShell (`powershell.exe`)
- Command Prompt (`cmd.exe` with `/U` output encoding)

Each terminal starts in the project root, or in the process working directory
when no project is loaded. Tabs can be moved and closed. The toolbar provides
Clear, Restart, Stop, and Run actions. Up/Down navigate in-memory command
history. Closing the window stops every shell process.

The terminal adds the interpreter's `Scripts` directory to `PATH`, so `dsap`
works without activating the virtual environment. The **dsap** button inserts
`dsap ` into the input field. `Terminal > Run dsap Command...` (`Ctrl+Shift+D`)
prompts for arguments, and dedicated actions run `dsap --version` and
`dsap doctor`.

The terminal is not a Windows pseudo console. Commands are written to the
shell's standard input and merged output is displayed in a read-only transcript.
Full-screen programs such as `vim`, `top`, and interactive installers are not
supported. PowerShell uses UTF-8 output; `cmd.exe` uses UTF-16LE output, but
non-ASCII command input to `cmd.exe` is not guaranteed. See
[Integrated Terminal Guide](terminal-guide.md) for details and troubleshooting.

## Settings, autosave, themes, and language

The Settings page provides:

- **Language**: English or Japanese. When no settings file exists, the Windows
  UI language selects Japanese on Japanese Windows and English otherwise. The
  choice is saved and applied immediately to menus, pages, dialogs, status
  labels, and the welcome tab
- **Theme**: dark (default) or light
- **Autosave**: optionally save modified files on a configurable interval
- manual save remains available at all times

Application-owned GUI text is stored in `ide/i18n.py`. The catalogue is Qt-free,
so language coverage and formatting can be tested without PySide6 or a display.
English is the fallback for a missing key, an unknown language, or a malformed
translation. Build pipeline, compiler, linker, extension-provided, and terminal
output keeps its original language because it is produced outside the GUI text
catalogue.

Settings are stored in a per-user JSON file:

- Windows: `%APPDATA%\dev-ipa-code\gui-settings.json`
- other platforms: `$XDG_CONFIG_HOME/dev-ipa-code/gui-settings.json` or
  `~/.config/dev-ipa-code/gui-settings.json`

Set `DSAP_GUI_SETTINGS` to override the path. A missing settings file uses the
system UI language (Japanese on Japanese Windows, English otherwise). An
unreadable or malformed file falls back to English defaults without preventing
startup. Autosave writes only modified tabs; a failed save is reported and does
not stop the application.

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+O` | Open a file |
| `Ctrl+S` | Save the active tab |
| `Ctrl+Shift+S` | Save all modified tabs |
| `Ctrl+W` | Close the active tab |
| `Ctrl+F` | Find in the active editor |
| `Ctrl+H` | Replace in the active editor |
| `Ctrl+G` | Go to line |
| `Ctrl+Space` | Word completion |
| `Ctrl+Shift+A` | Analyze the project |
| `Ctrl+Shift+B` | Build the project |
| `Ctrl+B` | Toggle the Sidebar |
| `Ctrl+Alt+I` | Toggle the Inspector |
| `Ctrl+Backtick` | Toggle the Bottom Panel with the Terminal tab |
| `Ctrl+J` | Toggle the Bottom Panel |
| `Ctrl+Shift+Backtick` | New terminal tab |
| `Ctrl+Shift+D` | Run a `dsap` command in the terminal |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Next / previous tab |
| `Ctrl+Q` | Exit |

## Headless startup check

The window can be constructed and closed without an interactive desktop:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
dsap gui --smoke-test
```

`--smoke-test` creates the Qt application, builds the main window, processes
pending events, closes the window, and returns exit code 0. It does not enter
the event loop. This checks startup and widget construction; it is not a visual
inspection or a claim that every desktop environment renders identically.

## Shared core API

The GUI does not reimplement build, configuration, hash, diagnostics, or
extension-management logic. Project loading uses `dsap.config.load_project`; the
Build page calls `dsap.build.run_build` with `BuildRequest`, which constructs the
same `BuildPipeline` used by the CLI. The GUI worker only forwards progress
events and results. The Extensions page uses
`dsap.extensions.ExtensionManager`; search and file helpers live in `ide/` only
because they are GUI concerns.

## Layout

```text
Dev ipa code
|
+-- Menu Bar
+-- Toolbar (Open, Save, panel toggles, jump bar, Analyze, Build)
+-- Navigator
+|   +-- Navigator icons (Explorer, Search, Source Control, Extensions,
+|   |   Build, Settings)
+|   +-- Sidebar
+|       +-- Explorer (file tree)
+|       +-- Search (project search/replace)
+|       +-- Source Control (placeholder)
+|       +-- Extensions (install, enable, disable, remove)
+|       +-- Build (diagnostics, Analyze, Build, Build Log)
+|       +-- Settings (language, theme, and autosave)
+-- Editor Area (welcome tab, one tab per file)
+|   +-- Bottom debug area
+|       +-- Terminal (PowerShell and Command Prompt tabs)
+|       +-- Output (placeholder)
+|       +-- Build Log (streaming build output)
+-- Inspector (read-only file and project metadata)
+-- Status Bar
```

The Build Log tab is functional since v0.11. The Output tab remains a read-only
placeholder and does not host a separate artifact viewer. v0.12.1 added
English/Japanese interface text, and v0.13.0 added GitHub link checks, CI release
checksums, release documentation, and the Windows installer and portable archive.
The installer starts this same GUI through a console-free launcher; it does not
change the editor or build controls.

## Extensions page

The Extensions activity lists every installed extension with its name, ID,
version, status, loaded state, and declared permissions. Selecting an extension
shows its author, description, license, API version, entry point, directory, and
any validation or activation error.

- **Refresh** re-reads manifests without importing extension code.
- **Install directory** and **Install ZIP** accept local sources only.
- **Enable** imports and activates the selected extension. Activation errors are
  shown in a dialog and in the details pane; other extensions keep running.
- **Disable** calls `deactivate()` and unloads the extension.
- **Remove** asks for confirmation, then unloads and deletes the extension.

Newly installed extensions are disabled and must be enabled explicitly. The GUI
loads previously enabled extensions when the main window opens, forwards their
`ui` messages to the Status Bar, and unloads them when the window closes.
Extensions run in-process with the same permission limits documented in
[Extension Security](extension-security.md); there is no OS sandbox.

## Tests

GUI tests live in `tests/gui/` and run with Qt's offscreen platform:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest tests\gui
```

They cover file discovery, safe text loading and saving, search/replace,
completion, settings persistence, diagnostics, editor behaviour, tabs,
Explorer, Search, Problems, Settings, translation catalogue coverage and
fallback, English regression, Japanese rendering, live language switching,
terminal shell discovery, terminal sessions, terminal tabs, the Bottom Panel,
main-window integration, theme switching, autosave, the Extensions page,
extension startup loading and close-time unload, background analysis and build
execution with a fake toolchain, build-log streaming, failure reporting,
concurrent-run rejection, and the missing-PySide6 error path. They do not prove
that the GUI is visually complete, that Japanese text fits every widget at every
font size, that it works on every Windows display setup, or that a real iOS build
succeeds.

## Design constraints

- black, grey, and white palette with restrained accent colours
- high legibility for long sessions
- keyboard-first workflows where implemented
- the GUI and CLI share the same core services
- no duplicate build implementation
- unimplemented features are labelled instead of simulated

## Not implemented

- separate build-artifact and IPA output views
- Source Control views
- operating-system extension sandboxing, extension process isolation, signature
  verification, registry/URL installation, and automatic updates
- arbitrary extension panels, commands, themes, language grammars, or debug
  adapters
- semantic completion, LSP, debugging, and refactoring tools
- file/line compiler diagnostics and error markers in the editor
- theme editor and configurable layouts beyond dark/light
- interface languages other than English and Japanese
- translation of build pipeline, compiler, linker, extension-provided, or
  terminal output
- terminal profiles, split panes, persistent history, and full-screen console
  programs
- code signing, provisioning, notarization, App Store validation, and device
  installation

A feature counts as implemented only after it works, has tests where practical,
and is documented. Widget placeholders are not evidence of a working feature.
