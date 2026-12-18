# CLI Reference

Executable: `dsap.exe` (also `python -m dsap`)

## Global options

| Option | Description |
|---|---|
| `-h`, `--help` | show help |
| `-V`, `--version` | version, product name, repository, and license |
| `-v`, `--verbose` | debug logging to stderr |
| `-q`, `--quiet` | reduce output for commands that support it |
| `--no-color` | disable ANSI colors |

Options can appear before or after the command.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | runtime failure |
| 2 | usage or configuration error |
| 3 | command is not implemented yet, or a build stopped at the compile/link boundary |
| 4 | hash or update SHA-256 verification mismatch |
| 130 | interrupted with Ctrl+C |

## Commands

### `dsap init NAME`

Creates `NAME/dsap.toml`, `Sources/`, `Resources/`, `README.md`, and
`.gitignore`. Refuses non-empty targets, path separators, and traversal.

Options:

- `--bundle-id ID` overrides the generated bundle identifier.

### `dsap doctor`

Reports the environment and project configuration.

- `--json` emits the structured report.
- Exit code 1 only when a check fails (for example, an invalid `dsap.toml`).

### `dsap report`

Prints project and environment details. Supports `--json`.

### `dsap languages`

Shows the language adapters and whether their candidate executables were found.
Detection is not a claim of iOS compilation support. Supports `--json`.

### `dsap build`

Runs the build pipeline: project analysis, language detection, dependency
resolution, compiler dispatch planning, object compilation, link planning and
execution, app-bundle assembly, unsigned IPA packaging, and structural IPA
validation.

```powershell
dsap build --analyze
dsap build --analyze --json
dsap build
dsap build --json
dsap build --target ios18.1 --configuration debug
```

Options:

- `--analyze` (alias `--dry-run`) stops after analysis and planning. No
  compiler is executed.
- `--target` accepts `ios17`, `ios17.2`, or `ios18.1.2`; the version must be at
  least the project minimum and iOS 17.0.
- `--configuration debug|release` overrides `build.configuration`.
- `--json` emits the structured build report, including compiler and linker
  commands, captured output, return codes, object paths, link dependencies,
  bundle metadata, resource entries, IPA plan, IPA result, and structural
  validation details.

Plain `dsap build` requires a supported compiler and an iPhoneOS SDK. It
compiles every selected source to `build/objects/<configuration>/<language>/`.
When an Apple-compatible linker driver and SDK are available, it links the
objects to `build/link/<configuration>/<Executable>`, verifies the arm64 Mach-O
header, assembles `build/app/<configuration>/<Executable>.app` with
`Info.plist`, `PkgInfo`, and resources, and packages
`<build.output>/<Executable>.ipa` with the `Payload/<App>.app` layout. The
produced IPA is validated structurally but is **not** signed, provisioned,
notarized, or installable on a device.

Exit behavior:

- 0: analysis completed, the app bundle was assembled, or an unsigned IPA was
  packaged and structurally validated (`ipa-complete`)
- 1: analysis or build blocked by errors, missing dependencies, compiler
  failure, linker failure, bundle assembly failure, packaging failure, or IPA
  validation failure
- 2: invalid target, configuration, or project file
- 3: object compilation completed without linking, or linking completed
  without an app bundle

### `dsap inspect FILE`

Validates the structure of an existing IPA without extracting it. Supports
`--json`.

Checks include the ZIP layout, a single `Payload/<App>.app` bundle, safe entry
paths, duplicate case-insensitive entries, symbolic-link entries, `Info.plist`
keys and types, `PkgInfo`, the bundle executable, and a SHA-256 digest.

- Exit code 0: structural validation passed.
- Exit code 1: missing file, unreadable archive, or structural error.
- `signature_verified` is always `false`; code signatures, provisioning
  profiles, entitlements, notarization, and device installation are not checked.

```powershell
dsap inspect .\dist\MyApp.ipa
dsap inspect .\dist\MyApp.ipa --json
```

### `dsap clean`

Removes the configured `build.output` directory and `build/`.

- `--dry-run` lists paths without deleting.
- Refuses paths outside the project, symlinks/junctions, and non-directories.

### `dsap hash FILE...`

Streams SHA-1 / SHA-256 hashes for one or more files. Default algorithm:
SHA-256. Files are read in bounded chunks, so large artifacts are never loaded
into memory as a whole.

Options:

- `--algorithm sha1|sha256`
- `--all` (both algorithms)
- `--checksums PATH` writes a `DIGEST  FILE` manifest for the hashed files
- `--base-dir DIR` stores `--checksums` paths relative to `DIR`
- `--json`
- `--quiet` (`DIGEST  FILE` output)
- `--no-progress`

```powershell
dsap hash .\dist\MyApp.ipa
dsap hash .\dist\MyApp.ipa --algorithm sha1
dsap hash .\dist\MyApp.ipa --all
dsap hash .\dist\MyApp.ipa --all --json
dsap hash .\dist\MyApp.ipa .\dist\MyApp.dSYM.zip --algorithm sha256
dsap hash .\dist\MyApp.ipa --checksums .\dist\checksums.txt
dsap hash .\dist\MyApp.ipa --checksums .\dist\checksums.txt --base-dir .\dist
```

`--checksums` uses one digest per line, so it cannot be combined with `--all`.
The manifest is written atomically and is skipped if any requested file cannot
be hashed. SHA-256 is used by default; SHA-1 requires `--algorithm sha1`.

For release directories, `scripts/generate_release_checksums.py` wraps the same
streaming hash core to discover `dist/`, write `dist/checksums.txt`, and verify
an existing manifest with `--verify`. It is a repository script, not a `dsap`
subcommand. See [GitHub integration](github-integration.md).

`--json` emits an array with `file`, `size_bytes`, `hashes`,
`duration_seconds`, and `status` for each file.

### `dsap hash verify FILE...`

```powershell
dsap hash verify .\dist\MyApp.ipa --algorithm sha1 --value EXPECTED_HASH
dsap hash verify .\dist\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
dsap hash verify .\dist\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH --json
```

- Comparison is case-insensitive.
- An optional `0x` prefix is accepted.
- Exit code 0 on a match, 4 on a mismatch, 2 on a malformed value, 1 on a file
  error.
- `--all`, `--checksums`, and `--base-dir` are not valid with `verify`.
- `--json` emits `file`, `algorithm`, `expected`, `actual`, `match`,
  `size_bytes`, `duration_seconds`, and `status`.

A hash match proves byte identity only. It does not prove publisher identity,
distribution authenticity, Apple code-signature validity, provisioning status,
or device installability.

### `dsap credits`

Prints the project name, product description, version, GitHub account display
name (`RUSK`), repository URL, README URL, GPL-3.0-only license, and copyright
line.

### `dsap gui`

Launches the PySide6 GUI. PySide6 is an optional dependency; install it with
`pip install -e ".[gui]"`. The GUI provides a main window, toolbar with a jump
bar, navigator icon strip, sidebar, multi-tab code editor, right-hand inspector,
project file tree, literal search/replace, word completion, project diagnostics,
settings, dark/light themes, a bottom debug area, an integrated terminal with
PowerShell and Command Prompt tabs, an Extensions page that shares the
`dsap.extensions` core, and analysis/build execution that shares
`dsap.build.run_build` with the CLI and streams progress to the Build Log. Source
Control views are not implemented.

Options:

- `--smoke-test` constructs the window, processes pending events, closes it, and
  exits without entering the Qt event loop. Intended for headless CI checks.

```powershell
dsap gui
$env:QT_QPA_PLATFORM = "offscreen"
dsap gui --smoke-test
```

If PySide6 is missing, the command exits with code 1 and an install hint. See
[GUI guide](gui-guide.md) and [Integrated Terminal Guide](terminal-guide.md)
for the implemented scope and limitations.

### `dsap extensions`

Manages installed extensions through the shared `dsap.extensions` core. The
default extensions directory is `%APPDATA%\dev-ipa-code\extensions`;
`--root DIR` selects another directory and `DSAP_EXTENSIONS_DIR` overrides the
default.

```powershell
dsap extensions list
dsap extensions list --json
dsap extensions install .\extensions\example-hello
dsap extensions install .\example-hello.zip
dsap extensions install .\example-hello.zip --force
dsap extensions enable example.hello
dsap extensions disable example.hello
dsap extensions remove example.hello
```

- `list` validates every installed manifest and reports ID, name, version,
  status (`disabled`, `enabled`, or `error`), whether code is loaded in this
  process, declared permissions, and validation or load errors. It never imports
  extension code.
- `install SOURCE` accepts a local directory or local `.zip` archive, validates
  the manifest, copies or extracts it, and leaves the extension **disabled**.
  Existing IDs require `--force`, which unloads and replaces the old copy.
- `enable ID` imports and activates the extension. Import or activation errors
  are reported and exit with code 1.
- `disable ID` calls `deactivate()` and unloads the extension.
- `remove ID` unloads and deletes only that extension's directory.

ZIP installation rejects absolute paths, `..` traversal, backslashes, alternate
data streams, Windows-reserved names, duplicate entries, symlink entries,
encrypted entries, oversized archives, and oversized extracted content.

Extensions run in the same Python process. Permission checks cover the
`ExtensionContext` API only; they are not an operating-system sandbox. See
[Extension Development](extension-development.md) and
[Extension Security](extension-security.md).

### `dsap update`

Checks the latest GitHub Release (`RUSK-gethub/dev-ipa-code`) for a newer
version, requires user confirmation before downloading, fetches `checksums.txt`
and the selected release asset, verifies SHA-256, and applies the update.
Implemented in the v0.14.0 development build (not in the published v0.13.0
artifacts).

```powershell
dsap update --check
dsap update --check --json
dsap update
dsap update --yes
dsap update --asset portable --install-dir C:\Tools\Dev-ipa-code
dsap update --asset installer --run-installer
```

Options:

- `--check` only reports whether a newer release exists.
- `--yes` skips the confirmation prompt; non-interactive use requires it instead
  of assuming consent.
- `--json` emits a JSON report. Without `--yes` it only reports the available
  update and does not download.
- `--asset auto|installer|portable` selects the release asset (default `auto`).
- `--download-dir DIR` sets where the verified download is saved.
- `--install-dir DIR` applies `Dev-ipa-code-Portable.zip` into `DIR` with a
  backup and rollback on failure.
- `--run-installer` launches the verified `Dev-ipa-code-Setup.exe`.

Exit code 4 means SHA-256 verification failed; the existing installation is not
changed. Exit code 1 covers network, metadata, confirmation, and apply errors.
For the full flow and limits, see [Automatic update](update.md).

## Not implemented in the current development build (v0.14.0)

The following commands parse arguments but return exit code 3 with a clear
message:

- `dsap licenses scan|report|check`

Code signing, provisioning profiles, entitlements, notarization, App Store
validation, and device installation are not implemented. Rust executable
linking is not implemented. A `compile-complete` or `link-complete` build
returns exit code 3 because the pipeline stops at an implemented boundary.
Extension process isolation, extension signature verification, registry/URL
installation, and extension automatic updates are not implemented. Automatic
updates for the installed Windows build are implemented as `dsap update` in
v0.14.0 development builds, but the artifacts are unsigned and v0.13.0 does not
contain the command.

They must not be described as functional until the corresponding phase is
implemented and tested.
