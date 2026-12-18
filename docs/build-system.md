# Build System

## Status: unsigned IPA packaging, GUI build execution, and SDK-free stub builds

v0.13.0 implemented unsigned IPA packaging, GUI build execution, and the Windows
distribution. The v0.14.0 development build adds SDK-free builds using LLVM
`clang` + `ld64.lld` with generated TBD stubs when no usable iPhoneOS SDK is
present (see [SDK-free iOS builds on Windows](sdk-free-build.md)). Build output
is still unsigned and not installable on a device.

`dsap build` implements the Phase 2 analysis pipeline, the Phase 3
compile-only execution path, the Phase 4 linker and app-bundle stages, and the
Phase 5 packaging and structural validation stages. The GUI Build page calls the
same `dsap.build.run_build` service and streams progress into the Build Log:

1. read `dsap.toml`
2. validate the iOS target and build configuration
3. inventory source and header files
4. detect languages and select compiler adapters
5. resolve compiler, iPhoneOS SDK (or LLVM `clang` + `ld64.lld` stub
   toolchain), and project dependencies
6. plan compiler dispatch
7. compile selected sources to object files
8. collect and validate object files
9. plan a linker command and validate declared frameworks and libraries
10. run the linker when an Apple-compatible driver and iPhoneOS SDK exist, or
    link against generated TBD stubs with `ld64.lld` in SDK-free stub mode
11. verify that the linker produced an arm64 Mach-O executable
12. plan and assemble a basic `.app` directory with `Info.plist`, `PkgInfo`, and
    copied resources
13. validate the assembled bundle structure and resource sizes
14. package the `.app` directory as an unsigned `Payload/<App>.app` IPA under
    `build.output`
15. validate the produced IPA's ZIP layout and bundle metadata

It does **not** sign the IPA, create a provisioning profile, add entitlements,
notarize it, validate it for App Store submission, or install it on a device.
A successful run produces an unsigned, structurally valid IPA, not an
installable app. `dsap inspect` is structural only and does not verify
signatures, provisioning, entitlements, or device behavior.

In SDK-free stub mode, `dsap` writes minimal headers and four TBD files
(`UIKit.tbd`, `Foundation.tbd`, `libobjc.tbd`, `libSystem.tbd`) under
`build/toolchain/stubs/`. The resulting executable links against those
declarations, not Apple's implementations. Only the bundled symbol surface is
supported; a real iPhoneOS SDK is required for general iOS API coverage.

Phase 12 does not change the build pipeline. It adds GitHub link checks, release
checksum generation, and release documentation around the existing build output.

```powershell
dsap build --analyze
dsap build --analyze --json
dsap build
dsap build --json
dsap build --target ios18.1 --configuration debug
dsap inspect .\dist\MyApp.ipa
dsap inspect .\dist\MyApp.ipa --json
```

`--analyze` is also available as `--dry-run`. `--json` emits the structured
report instead of the human-readable summary.

## Pipeline

```text
SOURCE CODE
    |
PROJECT ANALYZER        implemented
    |
LANGUAGE DETECTOR       implemented
    |
DEPENDENCY RESOLVER     implemented (compiler + iPhoneOS SDK)
    |
COMPILER DISPATCHER     implemented (plan + execute)
    |
OBJECT COMPILATION      implemented for C, C++, Objective-C, Swift, Rust
    |
OBJECT COLLECTOR        implemented
    |
LINK INPUT VALIDATOR    implemented (objects, SDK, frameworks, libraries)
    |
LINK COMMAND PLANNER    implemented
    |
LINKER ADAPTER          implemented for Apple clang and Swift drivers
    |
LINK EXECUTION          requires an Apple-compatible driver and iPhoneOS SDK
    |
MACH-O VERIFICATION     implemented (arm64 executable header)
    |
APP BUNDLE BUILDER      implemented (Info.plist, PkgInfo, resources)
    |
RESOURCE PROCESSOR      implemented (plan, safe copy, size verification)
    |
IPA PACKAGER            implemented (Payload/<App>.app ZIP, unsigned)
    |
IPA VALIDATOR           implemented (structural checks only)
    |
SIGNING / PROVISIONING  not implemented
    |
BUILD REPORT            JSON and human reports implemented
```

## Platform boundary

Windows can perform analysis, dependency validation, link-command planning,
object-file validation, Info.plist generation and validation, resource
inventory, app-bundle layout assembly, IPA ZIP creation, and structural IPA
validation. Windows cannot perform a real iOS link because Apple's linker,
runtime libraries, and iPhoneOS SDK are required.

The linker stage therefore has three honest outcomes:

- **planned but not executed** — no Apple-compatible linker driver or SDK is
  available; object compilation may still have succeeded (`compile-complete`,
  exit code 3)
- **executed and verified** — the driver exited with zero and the output has a
  valid arm64 Mach-O executable header (`ipa-complete` when the bundle is
  assembled and packaged, exit code 0)
- **executed and failed** — a non-zero exit, missing output, or invalid output
  is a failure (`blocked`, exit code 1)

A linker exit code of zero is never accepted on its own. The output must exist,
be non-empty, and begin with a little-endian arm64 Mach-O executable header.

## Link inputs and validation

The object collector accepts only objects produced by successful compilation
results. Each object must:

- exist and be non-empty
- use the `.o` suffix
- resolve inside the project root
- not be listed twice

Declared frameworks and libraries are validated before a command is planned:

- frameworks are searched in `linker.framework_search_paths` and in
  `<SDK>/System/Library/Frameworks/<name>.framework`
- libraries are searched for `lib<name>.tbd`, `lib<name>.dylib`, and
  `lib<name>.a` in `linker.library_search_paths` and `<SDK>/usr/lib`
- configured search paths must exist inside the project

With an SDK present, a declared framework or library that cannot be found is an
error and blocks the link. Without an SDK, the same checks are warnings because
they cannot be verified; the link plan is still blocked and no linker process
starts.

## Linker adapters

| Adapter | Driver | Languages | SDK flag | Emit flag |
|---|---|---|---|---|
| `AppleClangLinkerAdapter` | `clang++`, `clang` | C, C++, Objective-C | `-isysroot` | none |
| `SwiftLinkerAdapter` | `swiftc` | Swift and mixed Swift objects | `-sdk` | `-emit-executable` |

A mixed Swift/C/C++/Objective-C object set selects the Swift driver. Rust
object linking is not implemented; the link plan reports
`link.rust-unsupported` as a warning and stops before linking.

Commands are argument lists executed with `shell=False`, a working directory,
and a timeout. No shell string is built from project data. The generated
command contains the target triple, SDK path, output path, object files,
`-framework` entries, `-F`/`-L` search paths, and `-l` library entries.

Known limits:

- C++ runtime libraries are not added automatically; declare `c++` in
  `linker.libraries` when the objects require it.
- Swift runtime library selection is delegated to `swiftc`.
- Custom linker flags, `-ObjC`, `-all_load`, rpaths, bitcode, and entitlements
  are not configurable yet.
- The adapter does not sign the executable.

## App bundle assembly

The bundle path is deterministic:

```text
build/app/<configuration>/<Executable>.app/
    Info.plist
    PkgInfo
    <Executable>
    <copied resources>
```

`<Executable>` is derived from the project name and sanitised to a safe file
name. The bundle is written only after linking succeeds and the bundle plan has
no errors. An existing bundle directory is replaced; a non-directory or reparse
point at that path is refused.

`PkgInfo` contains `APPL????`. `Info.plist` is generated from `dsap.toml` and
the selected target. It includes the bundle identifier, executable name, name,
version, package type, minimum iOS version, iPhoneOS platform, arm64 device
capability, device families, and supported orientations.

Version keys use the numeric prefix of `project.version`; for example
`1.2.3-beta` becomes `1.2.3`. Validation checks required keys, types,
consistency with `dsap.toml`, and a minimum iOS version of 17.0. This is a
structural check, not Apple's validation.

### Resource handling

- The configured `resources.directory` is inventoried recursively.
- `.gitkeep` and `.DS_Store` are ignored.
- A resource named `Info.plist` in any case is rejected because the file is
  generated.
- Reparse points (symlinks and junctions) are skipped with a warning.
- Relative destinations are preserved; a destination that escapes the bundle is
  rejected.
- Every copied file is verified against the planned size. A source change during
  the build is reported as an error.
- Windows case-insensitive path collisions are detected during planning.

A missing resource directory is a warning, not an error. Bundle planning runs
before compilation so metadata and resource problems are visible in analysis
mode; a bundle planning error blocks the build before compilation starts.

## IPA packaging and structural validation

When the app bundle is assembled successfully, the packager writes an unsigned
IPA below the configured `build.output`:

```text
dist/<App>.ipa
    Payload/<App>.app/Info.plist
    Payload/<App>.app/PkgInfo
    Payload/<App>.app/<Executable>
    Payload/<App>.app/<resources>
```

The archive contains file entries only. Entries are sorted by their relative
path, and the bundle executable is marked with mode `0755`; other files use
`0644`. An existing IPA at the output path is replaced atomically through a
temporary file and `os.replace`. Reparse points, unsafe paths, an output path
outside the project, and an output path that is a directory or link are
refused.

The packager validates the finished archive before reporting success. The
structural validator checks:

- the file is a readable ZIP archive
- every entry is a safe relative path under `Payload/<App>.app`
- there is exactly one `.app` bundle and no duplicate case-insensitive entry
- entries are not encrypted and are not symbolic links
- `Info.plist` is a valid property list with required keys and types consistent
  with `dsap.toml`
- `PkgInfo` contains `APPL????`
- the executable named by `Info.plist` exists and is non-empty
- a SHA-256 digest can be computed

If validation fails, the invalid archive is deleted and the build is reported
as `blocked`; no IPA is claimed as produced. `dsap inspect FILE` runs the same
structural validator on an existing IPA and does not require a project.

This is not Apple validation. Code signatures, provisioning profiles,
entitlements, notarization, App Store requirements, and device installation
are not checked, and `signature_verified` is always `false`.

## Commands and outputs

A full build recompiles every selected source. Incremental compilation and
parallel job scheduling are not implemented yet.

Object files are written below:

```text
build/objects/<configuration>/<language>/<relative-source-path>.o
```

For example, `Sources/main.swift` with the release configuration becomes:

```text
build/objects/release/swift/Sources/main.o
```

If two sources in the same language would produce the same object name, the
source extension is retained instead. For example, `View.m` and `View.mm`
become `View.m.o` and `View.mm.o`.

The linked executable is written to:

```text
build/link/<configuration>/<Executable>
```

The configured `build.output` (for example `dist/`) receives the packaged IPA:

```text
dist/<Executable>.ipa
```

The IPA is created only after the app bundle is assembled and passes bundle
validation. It is unsigned and is not installable on a device without signing
and provisioning performed by appropriate Apple tooling.

## Preflight behavior

Compilation starts only when the analysis has no errors and no dependency
blockers. Required dependencies are:

- a supported compiler executable for every detected language
- a usable iPhoneOS SDK directory

The SDK is located in this order:

1. `SDKROOT` environment variable
2. `xcrun --sdk iphoneos --show-sdk-path`
3. the newest `iPhoneOS*.sdk` below `DEVELOPER_DIR`

If the SDK declares a version below the project's deployment target, the build
is blocked with `build.sdk-too-old`. If the SDK version cannot be read, the
report warns that version compatibility is unverified; actual compilation still
has to succeed.

Missing tools are reported as blockers in analysis mode and block execution in
build mode. Missing compilers, missing SDKs, unsupported drivers, compiler
failures, and linker failures are never treated as success.

## Language behavior

| Language | Strategy |
|---|---|
| C | one clang invocation per source with `-target`, `-isysroot`, `-x c`, `-c`, and `-o` |
| C++ | like C, using `-x c++` and `-std=c++20` |
| Objective-C | like C, using `-x objective-c` or `-x objective-c++` for `.mm` |
| Swift | one module invocation; a single source uses `-o`, multiple sources use `-output-file-map` |
| Rust | one invocation per crate root; `main.rs`/`lib.rs` are roots, otherwise each file is a root |

All adapters compile for `arm64`:

- clang and Swift: `arm64-apple-ios<version>`
- Rust: `aarch64-apple-ios`

Debug builds use `-O0 -g` (Swift: `-Onone -g`); release builds use `-O2`
(Swift: `-O`; Rust: `-C opt-level=3`).

### Swift limits

- A bridging header is not configured automatically.
- Multiple files are compiled as one module; Swift's `-output-file-map` is used
  to keep object paths deterministic.
- The module name is derived from the project name and sanitised to a valid
  identifier.

### Rust limits

- Cargo is not invoked; `rustc` is called directly.
- The `aarch64-apple-ios` standard library must be installed, for example with
  `rustup target add aarch64-apple-ios`.
- Non-root `.rs` files are treated as modules belonging to the crate roots.
- Rust executable linking is not implemented.

### C-family limits

- Framework search paths, bridging headers, custom preprocessor definitions, and
  user-supplied flag files are not configured yet.
- The SDK and compiler must provide a complete Apple-compatible sysroot and
  standard library.
- GCC and MSVC drivers are detected but rejected for iOS object compilation and
  linking; clang is required.

## Process safety and verification

Compiler and linker commands are argument lists executed with `shell=False`, a
working directory, and a timeout. No shell command string is constructed from
project data. After compilation, the adapter verifies that every expected object
file exists and is non-empty. After linking, the adapter verifies that the
output exists, is non-empty, and has a valid arm64 Mach-O executable header. An
exit code of zero with missing or invalid output is a failure, not a success.

Compiler and linker stdout/stderr, commands, return codes, durations, and output
paths are captured in the JSON report. Output is capped to avoid unbounded
reports.

## Analysis behavior

- Source extensions: `.swift`, `.c`, `.cc`, `.cpp`, `.cxx`, `.c++`, `.m`,
  `.mm`, `.rs`, `.cs`.
- Header extensions: `.h`, `.hh`, `.hpp`, `.hxx`, `.h++`, `.pch`.
- Excluded from scanning: VCS metadata, virtual environments, caches,
  `node_modules`, hidden directories, `build/`, the configured `build.output`,
  and the resource directory.
- Reparse points (symlinks and junctions) are not followed. Source links are
  skipped with a diagnostic.
- Finding no supported sources is an error and blocks the build.
- A source language missing from `languages.enabled` is an error when
  `compiler.strict = true`, otherwise a warning.
- A language with no registered adapter is an error; C# is recognized but has no
  adapter yet. See [C# adapter design](csharp-adapter-design.md).

## Outcomes and exit codes

| Situation | Outcome | Exit code |
|---|---|---|
| Analysis completed (warnings allowed) | `analysis-complete` | 0 |
| Analysis blocked by errors, or build dependencies missing | `blocked` | 1 |
| Object compilation succeeded; linking was not attempted | `compile-complete` | 3 |
| Executable linked; app bundle not assembled | `link-complete` | 3 |
| App bundle assembled; IPA not packaged | `app-bundle-complete` | 0 |
| Unsigned IPA packaged and structurally validated | `ipa-complete` | 0 |
| Compiler or linker execution failed | `blocked` | 1 |
| Bundle assembly, packaging, or IPA validation failed | `blocked` | 1 |
| Invalid target, configuration, or project configuration | error | 2 |

Exit code 3 means the pipeline stopped at an implemented boundary: objects
exist but no executable was produced, or an executable exists but no app bundle
was assembled. It is not a successful full iOS build. The default `dsap build`
pipeline proceeds through bundle assembly and IPA packaging after a successful
link, so a bundle or packaging failure is reported as `blocked` (exit code 1),
not as `link-complete`.

`ipa-complete` means an unsigned IPA was created and passed structural
validation. It does not mean the IPA is signed, provisioned, notarized, or
installable. `build-complete` remains reserved for a future phase that produces
a packaged, signed artifact; it is never returned.

## GUI build execution

The GUI and CLI share `BuildRequest` and `run_build` in `dsap/build/session.py`.
The CLI calls the service directly and renders the returned `BuildRun`. The GUI
runs it in a `QThread`:

- `BuildPipeline` accepts an event sink and emits Qt-free `BuildEvent` objects
  with kinds `start`, `status`, `stage`, `diagnostic`, and `finish`.
- `CompilerDispatcher.execute` reports each language plan before compiling it.
- `ProblemsPanel` starts analysis or a full build, disables its controls while
  the worker runs, updates the diagnostics tree from the finished report, and
  streams formatted events to `MainWindow`.
- The Build Log tab shows start, status, stage, diagnostic, and finish messages.
  Failures from project loading or the pipeline are written with their hint.
- Only one analysis or build runs at a time, and the window refuses to close
  while it is active.
- Target and configuration overrides are available through `BuildRequest`; the
  GUI currently uses the project's configured target and configuration.

The GUI does not sign, provision, notarize, install, or bypass Apple controls.
It reports unsigned IPA creation only when the shared pipeline produced and
structurally validated one.

## Non-negotiable boundaries

- Do not claim an IPA is installable on a normal iPhone when signing and Apple
  requirements are not satisfied.
- Do not bypass code signing, sandboxing, or distribution controls.
- Validation must not report success for checks it cannot perform.
- Compiler detection alone is not build support.
- Successful object compilation is not a successful app build.
- A zero linker exit code is not proof of a valid executable.
- An assembled `.app` is not a signed or installable IPA.
- A structurally valid unsigned IPA is not a signed or installable IPA.
- Structural validation must not report signature or provisioning success.
  `dsap inspect` is structural only.
- GUI and CLI must call the same build service, not separate implementations.
