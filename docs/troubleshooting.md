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

`dsap languages` and `dsap build --analyze` search `PATH` for candidate
executables. Compiler installation is not part of the tool. For an actual
compile-only build, install a compatible compiler and configure an iPhoneOS SDK
through `SDKROOT` or Apple's tools. Even then, linking and signing require
Apple-compatible tooling.

## `dsap build` is blocked by missing dependencies

A build does not start unless every detected language has a compiler and a
usable iPhoneOS SDK is available. Run:

```powershell
dsap build --analyze
```

The dependency table shows `MISSING` entries such as `compiler.swift` or
`apple.ios-sdk`. Compiler execution is not attempted while any blocker exists.

## Compiler is detected but rejected for iOS

GCC and MSVC drivers are recognized but cannot target Apple iOS in this build
system. Install clang with Apple target support. `build.compiler-target-unsupported`
explains the specific driver.

## SDK is missing or too old

- Set `SDKROOT` to a complete iPhoneOS SDK directory, or install Xcode
  command-line tools.
- If the SDK version is below the project target, `dsap` blocks the build with
  `build.sdk-too-old`. Use a matching SDK or lower `target.minimum_version` only
  if the project genuinely supports an older iOS version.
- If the SDK version cannot be read, the report warns that compatibility is
  unverified; the compiler still has to prove it by compiling.

## Compiler fails or no object files appear

The JSON report includes the exact command, stdout, stderr, return code, and
duration. Common causes are an incomplete SDK sysroot, a missing Rust
`aarch64-apple-ios` standard library, missing third-party headers, or unsupported
source code. A zero exit code with missing object files is still treated as a
failure.

## `dsap build` succeeds but returns exit code 3

`compile-complete` means object files were produced under `build/objects/`. It
does not mean an app or IPA exists. Linking, app-bundle assembly, resource
processing, packaging, and signing are not implemented. Exit code 3 marks the
intentional pipeline boundary.

Use `dsap build --analyze` to inspect source discovery, language detection,
dependency blockers, and the dispatch plan without attempting compilation.

## `dsap build` reports no sources

The analyzer scans the project for supported source extensions and skips
`build/`, the configured output directory, the resource directory, hidden
directories, caches, and virtual environments. Add sources under `Sources/` or
fix the project layout, then rerun `dsap build --analyze`.

## `dsap build` reports a language is not enabled

Add the language to `languages.enabled` in `dsap.toml`. When
`compiler.strict = true`, a detected language that is not listed blocks the
analysis; when `false`, it is reported as a warning.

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
