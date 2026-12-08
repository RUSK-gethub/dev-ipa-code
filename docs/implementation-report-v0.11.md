# v0.11 Implementation Report

## Summary

Phase 11 adds GUI analysis and build execution to Dev ipa code. The GUI and the
CLI now call one Qt-free build service, `dsap.build.run_build`, and the GUI
streams progress from the shared pipeline into a functional Build Log tab. The
GUI does not duplicate project loading, pipeline construction, compiler
dispatch, linking, bundle assembly, packaging, or validation logic.

The release remains a development tool for unsigned IPA workflows on Windows. It
does not implement code signing, provisioning, entitlements, notarization, App
Store validation, device installation, build cancellation, an artifact view,
file/line compiler diagnostics, or a Windows installer. The master
specification's licensing scope is deferred; `dsap licenses` remains
unimplemented.

- Version: `0.11.0`
- Phase: 11 (GUI build execution; licensing scope deferred)
- Previous local commit: `3704d28` (Phase 10)
- Verification platform: Windows, Python 3.11, Qt offscreen tests
- Local commit only; nothing was pushed

## Design

### Shared build service

`dsap/build/session.py` defines the boundary used by both front ends:

- `BuildRequest` carries the optional project root, analyze/build mode, optional
  target and configuration overrides, and optional adapter, linker, and SDK
  overrides for deterministic tests.
- `BuildRunner` is the callable contract accepted by the GUI worker and tests.
- `run_build(request, on_event=...)` loads the project with
  `dsap.config.load_project`, constructs `BuildPipeline`, forwards the optional
  event sink, and returns the same `BuildRun` report the CLI renders.

`dsap/cli/commands/build_cmd.py` now calls `run_build` instead of constructing
`BuildPipeline` itself. CLI output, report content, and exit codes are unchanged.

### Progress events

`BuildPipeline` accepts a Qt-free `BuildEventSink` and emits `BuildEvent`
objects with these kinds:

- `start` - project name and root before analysis
- `status` - analysis, detection, dependency resolution, dispatch, compilation,
  linking, bundle assembly, and packaging progress
- `stage` - each recorded `StageResult`
- `diagnostic` - each final `BuildDiagnostic`, including its hint
- `finish` - outcome and error/warning counts

`CompilerDispatcher.execute` also accepts an `on_plan` callback so the pipeline
can report each language plan before compilation starts. The event model and the
pipeline import no Qt modules.

### GUI workflow

`ide/build_worker.py` is a thin `QThread` wrapper around `run_build`. It forwards
progress events, emits the successful `BuildRun`, and converts `DsapError`
failures into a message and hint. Unexpected exceptions are reported at the
worker boundary instead of escaping into Qt.

`ide/widgets/problems_panel.py` provides the Build page:

- **Refresh Diagnostics** re-runs the shared project analyzer.
- **Analyze** runs `BuildRequest(analyze_only=True)` in the background.
- **Build** runs the full shared pipeline in the background.
- **Build Log** opens the Bottom Panel with the Build Log tab selected.

The panel disables its controls while a worker runs, rejects a second concurrent
run, updates the diagnostics tree from the finished `BuildRun`, and formats
events for the Build Log. It sets the build status label from stage events and
reports completion or failure through the Status Bar.

`MainWindow` connects the Build page to the Bottom Panel:

- the Build menu contains Analyze (`Ctrl+Shift+A`), Build (`Ctrl+Shift+B`), and
  Show Build Log
- starting a run opens the Build Log tab and clears the previous log
- start, status, stage, diagnostic, hint, and finish messages are appended while
  the run proceeds
- a packaged unsigned IPA path, a blocked result, or another outcome is reported
  in the Status Bar
- the window refuses to close while an analysis or build is still running

The Output tab remains a read-only placeholder. There is no separate build
artifact or IPA output view.

### Failure handling

A project-loading or pipeline `DsapError` is written to the Build Log with its
hint, the diagnostics view is cleared, and the Status Bar reports the failure. A
pipeline result with errors is still a normal `BuildRun`: its diagnostics are
listed in the Build page and the outcome is rendered without claiming success.
Compiler, linker, bundle, and packaging failures keep their existing pipeline
outcomes.

Only one analysis or build can be active at a time. Analyze, Build, and Refresh
are disabled while it runs, and closing the window is refused until the worker
finishes.

## Tests

New and updated automated coverage:

- `tests/unit/test_build_session.py`: project loading, event forwarding, target
  and configuration overrides, and missing-project failure through `run_build`
- `tests/unit/test_build_pipeline.py`: start/status/stage/diagnostic/finish
  events and the skipped-compile event in analysis mode
- `tests/unit/test_cli.py`: existing build analysis, blocked build, JSON, and
  invalid-target regressions through the refactored CLI path
- `tests/gui/test_problems_panel.py`: background analysis and event streaming,
  blocked-build diagnostics, worker failure with a hint, disabled controls, and
  concurrent-run rejection
- `tests/gui/test_main_window.py`: Build menu streaming into the Build Log and
  refusal to close while a build is running
- Existing GUI and CLI tests were updated for the Phase 11 text and behavior.

The GUI tests use a fake build runner and Qt's offscreen platform. The unit and
integration build tests use fake compiler and linker processes. No real Apple
toolchain, iOS compilation, signing, provisioning, or device installation was
exercised.

## Verification

Commands run on Windows with Python 3.11:

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy dsap ide
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\dsap.exe gui --smoke-test
```

Results:

- `ruff format --check .`: 214 files already formatted
- `ruff check .`: all checks passed
- `mypy dsap ide`: no issues in 122 source files
- `pytest` with Qt offscreen: 535 passed, 3 skipped (538 collected; the skips
  require a Windows file-symlink privilege the test account does not have)
- package build: `dev_ipa_code-0.11.0.tar.gz` and
  `dev_ipa_code-0.11.0-py3-none-any.whl`; the wheel contains
  `dsap/build/session.py` and `ide/build_worker.py`
- license ledger: `LICENSE`, third-party notices, license texts, and metadata
  present
- `dsap --version`: `0.11.0`
- `dsap gui --smoke-test`: exit code 0
- targeted CLI regression: 43 build, pipeline, and CLI tests passed
- targeted new GUI build tests: 6 passed

## AI involvement

This phase was designed and implemented with an AI coding agent (DeepSeek V4.1
Flash Free in the OpenCode harness). The agent inspected the existing code,
proposed and implemented the shared build service, progress events, GUI worker,
Build page, Build Log integration, tests, and documentation, and ran the
verification commands. The human operator set the phase requirements, reviewed
the design decisions, and must review the commit before any public release.
AI-assisted tests and documentation are not independent security audits.

## Not implemented

- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- real iOS compilation, linking, signing, or installation verification on this
  machine; the automated build tests use fake toolchains
- cancellation of an active compiler or linker process from the GUI
- a separate build-artifact or IPA output view
- file/line compiler diagnostics and editor error markers
- incremental or parallel GUI builds
- Source Control views
- licensing inventory commands and release checks (deferred master-specification
  scope)
- a Windows installer or portable distribution

A successful GUI build is an unsigned, structurally validated IPA produced by
the shared pipeline. It is not installable on a normal device without Apple
signing and provisioning.
