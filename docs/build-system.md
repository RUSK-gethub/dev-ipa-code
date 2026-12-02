# Build System

## Status: compile-only support (v0.3.0)

`dsap build` implements the Phase 2 analysis pipeline and the Phase 3
compile-only execution path:

1. read `dsap.toml`
2. validate the iOS target and build configuration
3. inventory source and header files
4. detect languages and select compiler adapters
5. resolve compiler, iPhoneOS SDK, and project dependencies
6. plan compiler dispatch
7. compile selected sources to object files
8. stop before linking

It does **not** link an executable, assemble an app bundle, copy resources,
create an IPA, sign it, or install it on a device. A successful run produces
object files, not a runnable iOS app. No IPA is produced.

```powershell
dsap build --analyze
dsap build --analyze --json
dsap build
dsap build --json
dsap build --target ios18.1 --configuration debug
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
LINKER                  not implemented (Phase 4)
    |
APP BUILDER             not implemented (Phase 4)
    |
RESOURCE PROCESSOR      not implemented (Phase 4)
    |
IPA PACKAGER            not implemented (Phase 5)
    |
IPA VALIDATOR           not implemented (Phase 5)
    |
BUILD REPORT            JSON and human reports implemented
```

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

`build/` is the toolchain working directory. The configured `build.output`
(for example `dist/`) is reserved for a future app bundle and IPA; it is not
created by the compile stage.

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
build mode. Missing compilers, missing SDKs, unsupported drivers, and compiler
failures are never treated as success.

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
- Linking and SDK framework integration belong to later phases.

### C-family limits

- Framework search paths, bridging headers, custom preprocessor definitions, and
  user-supplied flag files are not configured yet.
- The SDK and compiler must provide a complete Apple-compatible sysroot and
  standard library.
- GCC and MSVC drivers are detected but rejected for iOS object compilation;
  clang is required.

## Process safety and verification

Compiler commands are argument lists executed with `shell=False`, a working
directory, and a timeout. No shell command string is constructed from project
data. After the process exits, the adapter verifies that every expected object
file exists and is non-empty. An exit code of zero with missing output is a
failure, not a success.

Compiler stdout and stderr, commands, return code, duration, and output paths
are captured in the JSON report. Output is capped to avoid unbounded reports.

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
| Object compilation succeeded; linking not implemented | `compile-complete` | 3 |
| Invalid target, configuration, or project configuration | error | 2 |
| Compiler execution failed | `blocked` | 1 |

Exit code 3 after a compile-only build means the pipeline is intentionally
incomplete: object files exist, but no linked app or IPA exists. It is not a
successful full iOS build.

## Non-negotiable boundaries

- Do not claim an IPA is installable on a normal iPhone when signing and Apple
  requirements are not satisfied.
- Do not bypass code signing, sandboxing, or distribution controls.
- Validation must not report success for checks it cannot perform.
- Compiler detection alone is not build support.
- Successful object compilation is not a successful app build.
- GUI and CLI must call the same build service, not separate implementations.
