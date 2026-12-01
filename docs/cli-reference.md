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
| 3 | command exists but is not implemented yet |
| 4 | hash verification mismatch |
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

### `dsap clean`

Removes the configured `build.output` directory and `build/`.

- `--dry-run` lists paths without deleting.
- Refuses paths outside the project, symlinks/junctions, and non-directories.

### `dsap hash FILE...`

Streams SHA-1 / SHA-256 hashes. Default algorithm: SHA-256.

Options:

- `--algorithm sha1|sha256`
- `--all` (both algorithms)
- `--json`
- `--quiet` (`DIGEST  FILE` output)
- `--no-progress`

```powershell
dsap hash .\dist\MyApp.ipa
dsap hash .\dist\MyApp.ipa --algorithm sha1
dsap hash .\dist\MyApp.ipa --all
dsap hash .\dist\MyApp.ipa --all --json
```

### `dsap hash verify FILE...`

```powershell
dsap hash verify .\dist\MyApp.ipa --algorithm sha1 --value EXPECTED_HASH
dsap hash verify .\dist\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
```

- Comparison is case-insensitive.
- An optional `0x` prefix is accepted.
- Exit code 0 on a match, 4 on a mismatch, 2 on a malformed value.
- `--all` is not valid with `verify`.

### `dsap credits`

Prints the project name, product description, version, GitHub account display
name (`RUSK`), repository URL, README URL, GPL-3.0-only license, and copyright
line.

## Not implemented in v0.1

These commands parse arguments but return exit code 3 with a clear message:

- `dsap build [--target ...] [--configuration ...]`
- `dsap inspect FILE`
- `dsap licenses scan|report|check`
- `dsap extensions list|install|enable|disable|remove`
- `dsap gui`

They must not be described as functional until the corresponding phase is
implemented and tested.
