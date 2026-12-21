# Architecture

## Scope of v0.14.0

v0.14.0 is a Windows CLI with build analysis, compilation, link planning and
execution, app-bundle assembly, unsigned IPA packaging, and structural IPA
validation, plus a PySide6 GUI with Phase 8 IDE features, a Phase 9 integrated
terminal, a Phase 10 extension manager, Phase 11 GUI build execution, and the
Phase 12 UI follow-up with English/Japanese interface text. Phase 12 adds GitHub
link checks, release checksum automation, CI hardening, and release
documentation. Phase 13 adds a frozen one-folder Windows build, a console-free
GUI launcher, a per-user Inno Setup installer, a portable archive, and local
release verification. v0.14.0 adds SDK-free LLVM stub builds, automatic update
checking/downloading through `dsap update`, and the Windows distribution update.
It implements:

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
- a PySide6 GUI (`dsap gui`) with a main window, toolbar and jump bar, top
  navigator icons, sidebar, editor area, right-hand inspector, bottom debug area,
  and status bar; the editor provides syntax highlighting, line numbers, multiple
  tabs, file-tree navigation, literal search/replace, word completion, project
  diagnostics, autosave, keyboard shortcuts, and dark/light themes with
  theme-aware icons
- an integrated terminal with PowerShell 7, Windows PowerShell, and `cmd.exe`
  tabs, project-root working directories, command history, and `dsap` CLI
  shortcuts; terminal processes are managed with `QProcess`
- project diagnostics in the GUI reuse `dsap.build.analyzer.analyze_project`
  and remain project-level because `BuildDiagnostic` has no file/line fields
- GUI analysis and build execution call the shared `dsap.build.run_build` service
  in a background `QThread`; `BuildPipeline` emits Qt-free progress events that
  the GUI streams to the Build Log
- extension manifest validation, detection, installation, enable/disable/remove,
  in-process loading, failure isolation, API-level permission guards, CLI
  commands, and a GUI Extensions page; extensions are disabled after installation
  and run in the same Python process without an OS sandbox
- a Phase 13 PyInstaller one-folder Windows build of the existing CLI and GUI,
  a console-free launcher, a per-user Inno Setup installer with optional
  current-user `PATH` changes, a portable ZIP, and combined SHA-256 release
  checksums
- local build and verification scripts that exercise checksums, portable layout,
  frozen CLI/GUI startup, clean install, upgrade, `PATH`, user-data retention,
  Start Menu and registry registration, and uninstall
- SDK-free stub builds with LLVM `clang` + `ld64.lld` and generated TBD v4
  declarations when no usable iPhoneOS SDK is present
- `dsap update`, which checks the latest GitHub Release, requires user
  confirmation, verifies SHA-256 from `checksums.txt`, and applies portable
  updates with backup/rollback or launches the verified installer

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
master specification. The GUI calls `dsap.config.load_project` for project
loading and `dsap.build.run_build` for analysis and builds; the CLI build
command calls the same `run_build` service. The integrated terminal does not wrap
core services: it launches the tested `dsap` CLI in a real shell.

### Build execution service

`dsap/build/session.py` defines `BuildRequest` and `run_build`. The request
carries the project root, analyze/build mode, optional target and configuration
overrides, and optional test-only adapter/SDK overrides. `run_build` loads the
project, constructs `BuildPipeline`, and returns the same `BuildRun` report the
CLI renders. `BuildPipeline` accepts an `event_sink`; it emits `start`, `status`,
`stage`, `diagnostic`, and `finish` `BuildEvent` objects without importing Qt.

The GUI's `ide/build_worker.py` runs `run_build` on a `QThread`, forwards events,
and reports `DsapError` messages as user-facing failures. `ProblemsPanel` owns
the worker, renders diagnostics, and emits build-log text for `MainWindow` to
append to the Bottom Panel. There is one active worker at a time, and the main
window refuses to close while it runs.

## Package map

| Path | Responsibility | v0.14.0 status |
|---|---|---|
| `dsap/cli/main.py` | parser, dispatch, logging, error boundary | implemented |
| `dsap/cli/commands/` | command handlers | init/doctor/clean/build/inspect/hash/languages/report/credits/gui/extensions/update implemented; licenses is an honest stub |
| `ide/` | PySide6 editor, file tree, search, diagnostics, English/Japanese catalogue, settings, themes, icons, extensions page, build worker, application bootstrap | editor, terminal, extension manager, build execution, localization, and Xcode-inspired shell implemented |
| `ide/terminal/` | Qt-free shell discovery and `QProcess` terminal sessions | PowerShell and `cmd.exe` implemented; line-oriented, no ConPTY |
| `ide/widgets/` | navigator icon strip, sidebar, editor area, inspector, jump bar, bottom debug area, terminal tabs, dialogs | implemented for the documented scope |
| `dsap/build/` | analyzer, language detector, dependency resolver, dispatcher, pipeline, session, models | analysis, compilation, linking, bundling, and packaging orchestration implemented; shared CLI/GUI runner and progress events implemented |
| `dsap/bundle/` | Info.plist generation/validation, resource planning, app-bundle assembly | implemented |
| `dsap/packager/` | unsigned IPA planning and ZIP creation | implemented |
| `dsap/validator/` | structural IPA validation | implemented; no signature or provisioning checks |
| `dsap/config/` | Pydantic models + TOML loader | implemented, including `[linker]` |
| `dsap/hash/` | streaming hashing and verification | implemented |
| `dsap/diagnostics/` | environment checks and reports | implemented, including linker checks |
| `dsap/compilers/` | adapters, target triples, process execution | implemented for five languages |
| `installer/` | PyInstaller entry point, GUI launcher, Inno Setup script, portable/release readmes | Windows distribution implemented; unsigned |
| `scripts/` | link checker, release checksum helper, Windows build and verification | implemented; no signing or upload |
| `dsap/linker/` | object collection, dependency validation, adapters, planning, execution | implemented for Apple clang and Swift drivers |
| `dsap/sdk/` | Apple toolchain and iPhoneOS SDK discovery, LLVM stub toolchain generation | presence + SDK path/version; SDK-free stub mode implemented |
| `dsap/update/` | GitHub Release check, checksum verification, download, portable apply/rollback | implemented; installer launch and portable update |
| `dsap/utils/process.py` | shell-free subprocess execution | implemented |
| `dsap/licenses/` | license inventory | placeholder |
| `dsap/extensions/` | extension manifest, state, loader, manager, archive extraction, permission-guarded context API | implemented for API version 1; in-process, no OS sandbox |
| `extensions/` | sample and documentation extensions | `example-hello` sample |
| `scripts/` | CI and release helpers | license ledger, GitHub link check, and release checksum generation/verification |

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
report. Both the human CLI, `--json` output, and the GUI build log are projections
of the same `BuildRun` and progress events.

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
The CLI and GUI read this value directly, and the Windows build script passes it
to the PyInstaller version resource, portable readme, and Inno Setup defines.
No component keeps a separate application version.

### Streaming hashes

The hash engine reads files in 1 MiB chunks by default and never loads a whole
IPA into memory. Tests exercise a tiny chunk size to prove the streaming path.

### GitHub links and release checksums

Canonical GitHub URLs live in `dsap/__init__.py` and are repeated only where
package metadata requires them. `scripts/check_github_links.py` compares the
metadata, `pyproject.toml`, key documentation files, and scanned docs for
non-canonical project URLs. It is an offline consistency check, not a live
availability probe.

`scripts/generate_release_checksums.py` reuses the streaming `dsap.hash` core and
the atomic manifest writer. CI generates and verifies a SHA-256
`dist/checksums.txt` for the sdist and wheel. A tag-triggered workflow builds the
same assets and creates a draft GitHub Release; a human must verify and publish
it. Checksums prove integrity only, not publisher identity or code-signature
validity.

### GUI and editor

`ide/` is a top-level package included in the wheel. Importing `ide` does not
import PySide6; the optional dependency is loaded only by
`ide.app.application.launch`. Qt-free helpers (`ide.files`, `ide.languages`,
`ide.search`, `ide.i18n`, `ide.settings`, `ide.diagnostics`, and
`ide.editors.completion`) keep filesystem, search, translation, settings, and
completion logic testable without a display server.

The GUI uses `dsap.config.load_project` for project information and
`dsap.build.run_build` for analysis and builds; the diagnostics refresh reuses
the shared analyzer. It does not duplicate build logic. Search, file handling,
and interface translation are GUI concerns and live under `ide/`. Application
text is looked up in a Qt-free catalogue; build, compiler, linker, extension, and
terminal output is passed through unchanged. `dsap gui --smoke-test` constructs
and closes the window without entering the Qt event loop, which lets CI verify
startup on a headless runner.

The editor is built on `QPlainTextEdit` with a painted line-number gutter and a
`QSyntaxHighlighter`. Completion is word-based and document-local, not an LSP
client. Saves are atomic and preserve the original BOM and newline convention.
The file tree, search results, diagnostics, settings, theme switching, terminal
tabs, and background build execution are real widgets and services with tests.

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
- build-artifact views, build cancellation, and incremental/parallel GUI builds
- file/line compiler diagnostics that can be displayed at exact editor positions
- terminal profiles, persistent history, and ConPTY integration
- extension process isolation, signature verification, and a trusted registry
- code signing and provisioning integration with Apple tooling, and a signed
  update channel (unsigned `dsap update` verification is implemented in v0.14.0)
