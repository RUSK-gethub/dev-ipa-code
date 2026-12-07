# Architecture

## Scope of v0.10

v0.10 is a Windows CLI with build analysis, compilation, link planning and
execution, app-bundle assembly, unsigned IPA packaging, and structural IPA
validation, plus a PySide6 GUI with Phase 8 IDE features, a Phase 9 integrated
terminal, and a Phase 10 extension manager. It implements:

- project scaffolding (`init`)
- validated `dsap.toml` loading
- environment diagnostics (`doctor`, `report`)
- compiler and linker detection (`languages`, `doctor`)
- safe output cleanup (`clean`)
- streaming SHA-1 / SHA-256 generation and verification (`hash`)
- credits and public project references
- project analysis, language detection, dependency resolution, compiler
  dispatch planning, and build reports (`build --analyze`)
- object generation for C, C++, Objective-C, Swift, and Rust (`build`)
- object collection, link input validation, and link command planning
- linker execution through Apple clang or Swift drivers, with arm64 Mach-O
  output verification
- framework and library dependency validation
- `Info.plist` generation and structural validation
- resource planning, safe copying, and app-bundle assembly
- unsigned IPA creation under `build.output` with `Payload/<App>.app` layout
- structural IPA validation of ZIP paths, bundle metadata, `Info.plist`,
  `PkgInfo`, and the bundle executable (`dsap inspect`)
- human and JSON reports covering compilation, linking, bundling, packaging,
  and structural validation
- a PySide6 GUI (`dsap gui`) with a main window, Activity Bar, Sidebar, Editor
  Area, Bottom Panel, and Status Bar; the editor provides syntax highlighting,
  line numbers, multiple tabs, file-tree navigation, literal search/replace,
  word completion, project diagnostics, autosave, keyboard shortcuts, and
  dark/light themes
- an integrated terminal with PowerShell 7, Windows PowerShell, and `cmd.exe`
  tabs, project-root working directories, command history, and `dsap` CLI
  shortcuts; terminal processes are managed with `QProcess`
- project diagnostics in the GUI reuse `dsap.build.analyzer.analyze_project`
  and remain project-level because `BuildDiagnostic` has no file/line fields;
  GUI build execution and streaming build logs are not implemented
- extension manifest validation, detection, installation, enable/disable/remove,
  in-process loading, failure isolation, API-level permission guards, CLI
  commands, and a GUI Extensions page; extensions are disabled after installation
  and run in the same Python process without an OS sandbox

It does **not** implement code signing, provisioning profiles, entitlements,
notarization, App Store validation, or device installation. A successful
`dsap build` can produce a structurally valid unsigned IPA, but that archive is
not installable on a normal device.

## Layers

```text
dsap.exe / python -m dsap                    dsap gui
          |                                     |
          v                                     v
   dsap/cli/main.py                    ide/app/application.py
          |                                     |
          v                                     v
   dsap/cli/commands/*                 ide/windows + ide/widgets + ide/terminal
          |                                     |
          +------------------+------------------+
                             |
                             v
  core services: build | bundle | packager | validator | config | hash | diagnostics | compilers | linker | sdk | utils
                             |
                             v
               Python standard library + pydantic + Qt (GUI only)
```

The CLI owns argument parsing and presentation. Core services do not print to
the console and are reused by the GUI. This is the shared-Core-API rule from the
master specification. The GUI currently calls `dsap.config` for project loading
and `dsap.build.analyzer` for diagnostics; future GUI build and hash actions must
call the same public services as the CLI. The integrated terminal does not wrap
core services: it launches the tested `dsap` CLI in a real shell.

## Package map

| Path | Responsibility | v0.10 status |
|---|---|---|
| `dsap/cli/main.py` | parser, dispatch, logging, error boundary | implemented |
| `dsap/cli/commands/` | command handlers | init/doctor/clean/build/inspect/hash/languages/report/credits/gui/extensions implemented; licenses is an honest stub |
| `ide/` | PySide6 editor, file tree, search, diagnostics, settings, themes, extensions page, application bootstrap | Phase 8 IDE features, Phase 9 terminal tabs, and Phase 10 extension manager implemented; GUI build execution planned |
| `ide/terminal/` | Qt-free shell discovery and `QProcess` terminal sessions | PowerShell and `cmd.exe` implemented; line-oriented, no ConPTY |
| `ide/widgets/` | Activity Bar, Sidebar, Editor Area, Bottom Panel, terminal tabs, dialogs | implemented for the documented scope |
| `dsap/build/` | analyzer, language detector, dependency resolver, dispatcher, pipeline, models | analysis, compilation, linking, bundling, and packaging orchestration implemented |
| `dsap/bundle/` | Info.plist generation/validation, resource planning, app-bundle assembly | implemented |
| `dsap/packager/` | unsigned IPA planning and ZIP creation | implemented |
| `dsap/validator/` | structural IPA validation | implemented; no signature or provisioning checks |
| `dsap/config/` | Pydantic models + TOML loader | implemented, including `[linker]` |
| `dsap/hash/` | streaming hashing and verification | implemented |
| `dsap/diagnostics/` | environment checks and reports | implemented, including linker checks |
| `dsap/compilers/` | adapters, target triples, process execution | implemented for five languages |
| `dsap/linker/` | object collection, dependency validation, adapters, planning, execution | implemented for Apple clang and Swift drivers |
| `dsap/sdk/` | Apple toolchain and iPhoneOS SDK discovery | presence + SDK path/version |
| `dsap/utils/process.py` | shell-free subprocess execution | implemented |
| `dsap/licenses/` | license inventory | placeholder |
| `dsap/extensions/` | extension manifest, state, loader, manager, archive extraction, permission-guarded context API | implemented for API version 1; in-process, no OS sandbox |
| `extensions/` | sample and documentation extensions | `example-hello` sample |

## Build flow

```text
analyze -> detect -> resolve -> dispatch -> compile -> link -> bundle
                                                         |       |
                                              verified Mach-O   Info.plist,
                                                         |       PkgInfo,
                                                         |       resources
                                                         v
                                                   unsigned .app
                                                         |
                                                         v
                                              package -> validate
                                                         |
                                                         v
                                      unsigned, structurally valid .ipa
                                                         |
                                          signing/provisioning/device
                                               install not implemented
```

The pipeline stores immutable dataclasses for the analysis, dependency checks,
dispatch plans, compilation results, link plans, link results, bundle plans,
bundle results, IPA plans, IPA results, stages, diagnostics, and the final
report. Both the human CLI and `--json` output are projections of the same
`BuildRun`.

A build is blocked before execution when required dependencies are missing.
After compilation, every expected object file is checked for existence and
non-zero size. A compiler exit code alone is never treated as success. After
linking, the output must be a non-empty arm64 Mach-O executable. A linker exit
code alone is never treated as success.

## Design decisions

### Conservative path handling

`build.output` and `resources.directory` must be relative paths inside the
project. `clean` resolves paths and refuses symlinks/junctions, the project root,
and non-directories. This protects user data from a malicious `dsap.toml`.

Object files go to `build/objects/...`, linked executables to
`build/link/...`, and app bundles to `build/app/...`. The configured output
directory receives the packaged unsigned IPA, for example
`dist/<App>.ipa`.

### Shell-free subprocesses

Compiler and Git probes use argument lists, `shell=False`, UTF-8 capture, a
working directory, and a timeout. No user-controlled command string is passed to
a shell. Compiler output is captured and bounded before it enters a report.

### Single version source

`dsap/__init__.py` defines `__version__`; `pyproject.toml` reads it dynamically.
The CLI, GUI, and future installer read this value instead of duplicating it.

### Streaming hashes

The hash engine reads files in 1 MiB chunks by default and never loads a whole
IPA into memory. Tests exercise a tiny chunk size to prove the streaming path.

### GUI and editor

`ide/` is a top-level package included in the wheel. Importing `ide` does not
import PySide6; the optional dependency is loaded only by
`ide.app.application.launch`. Qt-free helpers (`ide.files`, `ide.languages`,
`ide.search`, `ide.settings`, `ide.diagnostics`, and
`ide.editors.completion`) keep filesystem, search, settings, and completion
logic testable without a display server.

The GUI uses `dsap.config.load_project` for project information and
`dsap.build.analyzer.analyze_project` for diagnostics; it does not duplicate
build logic. Search and file handling are GUI concerns and live under `ide/`.
`dsap gui --smoke-test` constructs and closes the window without entering the Qt
event loop, which lets CI verify startup on a headless runner.

The editor is built on `QPlainTextEdit` with a painted line-number gutter and a
`QSyntaxHighlighter`. Completion is word-based and document-local, not an LSP
client. Saves are atomic and preserve the original BOM and newline convention.
The file tree, search results, diagnostics, settings, theme switching, and
terminal tabs are real widgets with tests. GUI build execution remains a
later-phase feature.

The terminal keeps shell metadata in the Qt-free `ide.terminal.shells` module
and runs one `QProcess` per tab. Shells are started with an explicit executable
and argument list, never through `shell=True`. PowerShell is configured for
UTF-8 output; `cmd.exe` uses `/U` UTF-16LE output. Sessions decode output
incrementally and stop their process when the tab or window closes. The
terminal is line-oriented: it writes commands to standard input and displays
merged output, so full-screen console programs are unsupported.

### Extensions

The extension system lives in the Qt-free `dsap/extensions/` package so the CLI
and GUI share one implementation. `ExtensionManifest` validates
`extension.json`; `ExtensionManager` owns detection, install, persisted enabled
state, loading, activation, deactivation, unload, and removal. `ExtensionContext`
is the only sanctioned host API and checks the declared permission before every
call. Files are project- or extension-scoped and reject traversal, absolute
paths, reparse points, alternate data streams, and Windows-reserved names.
Processes are shell-free with a timeout and bounded output. Network access is
limited to HTTP/HTTPS with a byte limit. UI access is limited to Status Bar
messages. Build access calls the shared `dsap.build` analyzer and pipeline.

ZIP installation extracts into a staging directory and validates entry names,
duplicates, symlinks, encryption, entry count, and sizes before replacing an
installed copy. Extensions are disabled after installation and are imported only
by `enable` or the GUI's startup `load_enabled`. Import, activation, and
deactivation failures are recorded per extension and do not stop other
extensions. Enabled code still runs in-process with the user's privileges; the
permission API is not an OS sandbox.

### Honest feature boundaries

Unimplemented commands such as `dsap licenses` return exit code 3 and a clear
message. Compiler
detection does not imply iOS support. `doctor` and `build --analyze` report the
missing Apple SDK instead of claiming that Windows alone can sign and install
iOS apps. `build` can return `compile-complete` or `link-complete` with exit
code 3; those outcomes mean objects or an executable were produced, not that an
IPA exists. `ipa-complete` means an unsigned IPA was packaged and structurally
validated; it does not mean the IPA is signed or installable.

### Analysis is separate from execution

`dsap/build/` produces immutable data models for diagnostics, sources,
languages, dependencies, dispatch plans, compilation results, and reports. The
pipeline can complete an analysis with warnings and blockers without pretending
that compilation succeeded. Plain `dsap build` reuses the same analysis and
continues through linking, bundle assembly, IPA packaging, and structural
validation when the required tools and inputs are available.

## Future architecture work

- signing and provisioning integration with Apple tooling
- resource processing extensions
- incremental and parallel builds
- C# adapter after a legally and technically validated AOT path exists
- GUI build execution, streaming build logs, and artifact views
- file/line compiler diagnostics that can be displayed at exact editor positions
- terminal profiles, persistent history, and ConPTY integration
- extension process isolation, signature verification, and a trusted registry
- installer and portable distribution
