# Troubleshooting

## `No dsap.toml found`

Run project-scoped commands from inside a project, or create one:

```powershell
dsap init MyApp
cd MyApp
dsap doctor
```

## `Invalid project configuration`

The loader reports the exact field. Common causes:

- `bundle_id` such as `com.example` is valid; `com/example` is not.
- `build.output` or `resources.directory` contains `..`, a drive letter, or an
  absolute path.
- An unknown key was added to a section.
- `languages.enabled` contains a duplicate or unsupported value.

See [project-format.md](project-format.md).

## `Refusing to clean ...`

`dsap clean` only removes directories inside the project and refuses symlinks,
junctions, files, and the project root. Check `build.output` and remove the
unusual path manually after verifying it.

## Hash mismatch

- Confirm you selected the same algorithm (SHA-1 is 40 characters, SHA-256 is 64).
- Comparison is case-insensitive, so case is not the problem.
- Re-download the file; a mismatch can indicate corruption.
- A matching hash does not prove authenticity.

## Compiler not found

`dsap languages` only searches `PATH`. Compiler installation is not part of v0.1.
Even after installing a compiler, iOS compilation and signing remain
unavailable without Apple tooling.

## `dsap build` says not implemented

That is expected. Build, packaging, signing, and IPA validation are planned for
later phases. The command returns exit code 3 rather than pretending to succeed.

## GUI does not launch

The GUI is planned for Phase 7-9 and is not implemented. `dsap gui` returns exit
code 3.

## Windows cannot run `dsap` directly

Activate the virtual environment or use the full path:

```powershell
.\.venv\Scripts\dsap.exe --help
```

If PowerShell blocks a script, use the `.exe` entry point rather than changing
execution policy globally.

## JSON output has warnings

Warnings are environment information, not command failure. Check the summary
and exit code. `doctor` exits 1 only when a check has `fail` status.
