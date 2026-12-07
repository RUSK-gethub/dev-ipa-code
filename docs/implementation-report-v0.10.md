# v0.10 Implementation Report

## Summary

Phase 10 adds an extension system to Dev ipa code. Extensions are validated,
installed, enabled, disabled, and removed through one Qt-free core in
`dsap/extensions/`. The CLI `dsap extensions` commands and the GUI Extensions
page both call that core; neither duplicates manifest, lifecycle, or archive
logic.

The release remains a development tool for unsigned IPA workflows on Windows. It
does not implement operating-system extension sandboxing, extension process
isolation, signature verification, a registry or URL installer, automatic
updates, or extension dependency isolation. It also still does not implement
code signing, provisioning, entitlements, notarization, App Store validation,
device installation, GUI build execution, or a Windows installer.

- Version: `0.10.0`
- Phase: 10 (extension system)
- Previous local commit: `c0657e7` (Phase 9)
- Verification platform: Windows, Python 3.11, Qt offscreen tests
- Local commit only; nothing was pushed

## Implemented

### Manifest model and validation

`dsap/extensions/manifest.py` defines the Pydantic `ExtensionManifest` model:

- `id`: 3-64 lowercase letters, digits, `.`, `_`, or `-`, with separators that
  may not lead, trail, or repeat
- `name`, `author`, and `description`: non-empty, length-limited, control
  characters rejected
- `version`: semantic version, including pre-release and build metadata
- `main`: relative POSIX path to a `.py` file
- `api_version`: `1` (numeric or string `"1"`); other versions rejected
- `license`: SPDX-style token characters
- `permissions`: zero or more of `files`, `process`, `network`, `ui`, and
  `build`, with duplicates and unknown values rejected

Additional checks reject unknown top-level fields, non-UTF-8 input, manifests
larger than 64 KiB, absolute paths, backslashes, drive letters, `..`, alternate
data streams, Windows-reserved names, Windows-unsafe trailing characters, and
symlink/junction manifests or entry points. The resolved entry point must stay
inside the extension directory.

### Detection, state, and lifecycle

`ExtensionManager` detects immediate child directories under the extensions
root, validates `extension.json`, and reports per-extension records containing
ID, name, version, status, loaded state, permissions, directory, and errors.

- installation leaves extensions disabled
- `enable` imports the entry point and calls `activate(context)`
- `disable` calls `deactivate()` and removes the extension modules from
  `sys.modules`
- `remove` unloads and deletes only that extension's directory
- `load_enabled` loads persisted enabled extensions at GUI startup and continues
  when one extension fails
- import, activation, and deactivation errors are recorded without stopping
  other extensions or the host
- duplicate IDs and invalid manifests are reported as per-directory errors
- `state.json` stores enabled IDs, is written atomically, and falls back to
  disabled on missing or malformed content

The entry point is loaded as a submodule of a synthetic package so relative
imports such as `from .helper import VALUE` work. Disabled extension code is
never imported by `list` or `refresh`.

### Runtime permission guards

`ExtensionContext` exposes the only sanctioned host API, and each namespace
checks its permission at call time:

- `files`: project-scoped `read_text`, `write_text`, and `list_dir`, plus
  extension-scoped `read_extension_text` and `list_extension_dir`. Paths reject
  absolute paths, traversal, alternate data streams, Windows-reserved names,
  and symlink/junction escapes. Writes are atomic.
- `process`: argument-list execution with `shell=False`, project-scoped `cwd`,
  a timeout, and captured output truncated to a size limit. A bare command
  string is rejected.
- `network`: absolute HTTP/HTTPS URLs only, with timeout and response-size
  limits.
- `ui`: Status Bar messages only, trimmed and limited to 500 characters. The API
  does not allow arbitrary widgets, panels, or commands.
- `build`: analysis and pipeline execution through the shared `dsap.build`
  services. No build logic is duplicated.

Without the matching manifest permission, each call raises
`ExtensionPermissionError`.

### Installation and archive safety

`install` accepts a local directory or local `.zip` archive. Directory installs
copy into a staging directory and replace atomically; `--force` unloads and
disables the old copy before replacing it. Installing a directory that is
already inside the extensions root is rejected.

ZIP extraction locates `extension.json` at the archive root or inside exactly one
top-level directory and rejects:

- absolute paths, `..` traversal, and backslash paths
- alternate data streams and Windows-reserved names
- duplicate entries and symbolic-link entries
- encrypted entries
- excess entry counts, oversized archives, and oversized extracted content

### CLI

`dsap extensions` is implemented in `dsap/cli/commands/extensions_cmd.py`:

- `list` with human or `--json` output; it does not import extension code
- `install SOURCE` for local directories and ZIPs, with `--force`
- `enable ID`, `disable ID`, and `remove ID`
- `--root DIR` on every subcommand

Failures return exit code 1 with the extension error message on stderr. The
default root is `%APPDATA%\dev-ipa-code\extensions`; `DSAP_EXTENSIONS_DIR`
overrides it.

### GUI

`ide/widgets/extensions_page.py` provides:

- a list of installed extensions with name, ID, version, status, and loaded state
- a details pane with author, description, license, API version, entry point,
  directory, declared permissions, and errors
- Refresh, Install directory, Install ZIP, Enable, Disable, and Remove actions
- confirmation before removal and dialogs for enable/disable/install failures
- Status Bar messages for successful operations

`MainWindow` creates or reuses one `ExtensionManager`, propagates the current
project root, loads enabled extensions at startup, forwards extension `ui`
messages to the Status Bar, refreshes the page after operations, and unloads all
extensions when the window closes.

### Sample extension

`extensions/example-hello/` contains a minimal manifest, `main.py`, and README.
It declares the `ui` permission and sends one Status Bar message.

### Tests

- `tests/unit/test_extension_manifest.py`: valid manifests, field limits, API
  versions, permissions, unknown fields, path escapes, reserved names, and
  symlink rejection
- `tests/unit/test_extension_archive.py`: valid ZIP layouts, traversal,
  backslashes, duplicate names, symlink entries, encrypted entries, entry-count
  and size limits
- `tests/unit/test_extension_context.py`: permission denials, project and
  extension file scoping, traversal and symlink escapes, process argument lists,
  timeouts, network schemes and limits, UI truncation, and shared build analysis
- `tests/unit/test_extension_manager.py`: detection without import, lifecycle,
  persisted state, failure isolation, duplicate IDs, install/force/remove, ZIP
  install, UI listener, project-root propagation, and corrupt state recovery
- `tests/unit/test_extensions_cli.py`: list JSON/human output, install, ZIP
  install, enable/disable/remove, force replacement, and error exits
- `tests/integration/test_cli_workflows.py`: subprocess lifecycle workflow
- `tests/gui/test_extensions_page.py`: list/details, enable/disable, activation
  errors, ZIP install, removal, and main-window startup/close behaviour

## Verification

Commands run on Windows with Python 3.11:

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\dsap.exe gui --smoke-test
```

Results:

- `ruff format --check .`: 210 files already formatted
- `ruff check .`: all checks passed
- `mypy`: no issues in 120 source files
- `pytest` with Qt offscreen: 524 passed, 3 skipped (file-symlink creation
  requires a Windows privilege the test account does not have)
- package build: `dev_ipa_code-0.10.0.tar.gz` and
  `dev_ipa_code-0.10.0-py3-none-any.whl`
- license ledger: `LICENSE`, third-party notices, license texts, and metadata
  present
- `dsap gui --smoke-test`: exit code 0
- `dsap --version`: `0.10.0`
- manual CLI workflow with `--root`: install, list JSON, enable, disable, and
  remove all returned exit code 0
- wheel inspection: `dsap/extensions/` is included in the wheel; the sample
  extension is shipped in the source distribution

The local test suite uses fake compiler and linker processes for build stages
that need Apple tooling.

## AI involvement

This phase was designed and implemented with an AI coding agent (DeepSeek V4.1
Flash Free in the OpenCode harness). The agent inspected the existing code,
proposed and implemented the Core API, CLI, GUI, tests, and documentation, and
ran the verification commands. The human operator set the phase requirements,
reviewed the design decisions, and must review the commit before any public
release. AI-assisted tests and documentation are not independent security
audits.

## Not implemented

- operating-system sandboxing, separate-process extension execution, restricted
  imports, signature verification, trusted registry or URL installation,
  automatic updates, and extension dependency isolation
- arbitrary extension UI panels, commands, themes, language grammars, and debug
  adapters
- GUI build execution, streaming build logs, Source Control views, and file/line
  compiler diagnostics
- code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation
- Windows installer and portable distribution

An enabled extension can bypass `ExtensionContext` and use the Python standard
library or operating-system APIs directly. Install and enable only reviewed,
trusted extensions. See `docs/extension-security.md`.
