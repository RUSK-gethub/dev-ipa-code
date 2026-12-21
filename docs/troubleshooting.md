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

## `dsap update` fails

- `dsap update --check` only reads the latest GitHub Release metadata. Network
  errors, HTTP errors, or malformed release JSON exit with code 1; check the
  connection and whether a public release exists.
- Interactive runs ask for confirmation before downloading. In non-interactive
  environments (CI, redirected stdin), pass `--yes`; without it the command
  refuses to assume consent. `--json` without `--yes` only reports that an update
  is available and never downloads.
- SHA-256 mismatch exits with code 4. The existing installation is not modified;
  re-download from the official release and verify `checksums.txt` manually.
- `--install-dir` requires `--asset portable` (or `--asset auto` with the
  portable archive available) and extracts a safe portable archive with
  `dsap.exe`. A failed file replacement restores the original installation from
  `<install-dir>.update-backup` (or the specified backup directory).
- `--run-installer` requires the installer asset and launches the verified
  `Dev-ipa-code-Setup.exe` with silent Inno Setup arguments. The installer itself
  remains unsigned, so SmartScreen warnings are still expected.
- The published v0.13.0 artifacts do not include `dsap update`; the v0.14.0
  development build does. Use the current source checkout or a later release.
  `dsap update` does not check on startup or download in the background.
- See [Automatic update](update.md) for flags, flow, and limits.

## Compiler not found

`dsap languages` and `dsap build --analyze` search `PATH` for candidate
executables. Compiler installation is not part of the tool. For actual
compilation, install a compatible compiler and configure an iPhoneOS SDK through
`SDKROOT` or Apple's tools. Linking additionally requires an Apple-compatible
linker driver; signing and device installation still require Apple tooling.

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

## Linker not found or link plan blocked

The link plan reports `link.linker-missing` when no `clang++`/`clang` or
`swiftc` driver is on `PATH`, and `link.sdk-missing` when no iPhoneOS SDK is
available. Object compilation can still succeed; the build then stops at
`compile-complete` with exit code 3 and does not claim an executable exists.

Rust object linking is not implemented. A Rust-only project reports
`link.rust-unsupported` and stops after compilation.

If a declared framework or library is missing, the link plan reports
`link.framework-missing` or `link.library-missing`. Add it to the SDK or a
configured search path, or remove it from `[linker]` in `dsap.toml`.

## Linker exits with zero but the output is rejected

`dsap` verifies that the linker output exists, is non-empty, and has a valid
arm64 Mach-O executable header. A wrapper, script, or non-Apple linker that
exits successfully without producing a real executable is reported as a
failure. Install an Apple-compatible linker driver and SDK.

## IPA packaging fails

Packaging runs only after the app bundle is assembled. The report explains the
blocking condition:

- `ipa.bundle-missing`: the expected `.app` directory was not created.
- `ipa.info-plist-missing` / `ipa.pkginfo-missing`: the assembled bundle is
  incomplete.
- `ipa.executable-missing` / `ipa.executable-empty`: the linked executable is
  absent or zero bytes.
- `bundle.plist-*`: `Info.plist` metadata does not match `dsap.toml`.
- `ipa.output-not-directory`: `build.output` exists but is a file.
- `ipa.bundle-outside-project` / `ipa.output-outside-project`: a path escaped
  the project.
- `ipa.bundle-link` / `ipa.output-link`: a symbolic link or junction was
  refused.
- `ipa.package-failed`: the ZIP could not be written; check free space and file
  permissions.

A failed packaging step removes the temporary archive. An archive that fails
post-write validation is deleted rather than reported as a product.

## `dsap inspect` rejects an IPA

`dsap inspect` performs structural checks only. Common diagnostics:

- `ipa.not-zip` / `ipa.empty`: the file is not a readable, non-empty ZIP.
- `ipa.unsafe-path` / `ipa.unexpected-path`: an entry is absolute, contains
  `..`, or is outside `Payload/<App>.app`.
- `ipa.duplicate-entry`: two entries collide case-insensitively.
- `ipa.multiple-apps`: more than one `.app` bundle is present.
- `ipa.symlink-entry`: the archive contains a symbolic link.
- `ipa.info-plist-missing` / `ipa.info-plist-invalid`: the plist is missing or
  malformed.
- `ipa.pkginfo-invalid`: `PkgInfo` is not `APPL????`.
- `ipa.executable-missing` / `ipa.executable-empty`: the bundle executable is
  absent or empty.

A valid result means the archive layout is structurally sound. It does **not**
mean the IPA is signed, provisioned, notarized, or installable; Apple tooling
and a signing identity are still required.

## `dsap build` succeeds but returns exit code 3

`compile-complete` means object files were produced under `build/objects/` but
no executable was linked. `link-complete` means an executable was linked but no
app bundle was assembled. Neither means an IPA exists. Exit code 3 marks an
implemented pipeline boundary, not a successful full iOS build.

Use `dsap build --analyze` to inspect source discovery, language detection,
dependency blockers, and the dispatch plan without attempting compilation.

## App bundle assembly fails

Check the bundle diagnostics in the human or JSON report:

- `bundle.resource-reserved-name`: a resource is named `Info.plist`; rename it
  because the plist is generated.
- `bundle.resource-collision`: two resources differ only by case on a
  case-insensitive Windows filesystem.
- `bundle.resource-size-mismatch`: a resource changed during the build; retry.
- `bundle.executable-missing`: the linker output disappeared before assembly.
- `bundle.plist-*`: generated metadata failed structural validation.

An assembled `.app` is still unsigned and is not installable on a device.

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

`dsap gui` requires the optional PySide6 dependency. If it exits with code 1 and
mentions PySide6, install the GUI extra:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[gui]"
```

For a headless startup check without an interactive desktop:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
dsap gui --smoke-test
```

The GUI implements the Phase 8 IDE features, the Phase 9 integrated terminal,
and the Phase 10 Extensions page but is not a complete IDE. If the Build page
does not compile, link, or package the project, that is expected: GUI build
execution is not implemented. Diagnostics are project-level and do not jump to
an exact source line. Project information is loaded only when `dsap.toml` is
found from the current directory or a parent directory. An invalid `dsap.toml`
is reported in the Sidebar and Status Bar rather than being hidden. See
[GUI guide](gui-guide.md).

If an extension fails to load, open the Extensions page or run
`dsap extensions list` to see the recorded error. Import, activation, and
deactivation failures are isolated per extension. A permission error from
`context.files`, `context.process`, `context.network`, `context.ui`, or
`context.build` means the manifest did not declare that permission. Extensions
run in the same Python process and the permission API is not an OS sandbox; see
[Extension Security](extension-security.md).

If the terminal reports that no supported shell was found, check that
PowerShell or Command Prompt is installed and on `PATH`, then restart the GUI.
If a command such as `vim` or an interactive installer does not work, that is
expected: the terminal is line-oriented and does not provide a real console
handle. See [Integrated Terminal Guide](terminal-guide.md).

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
