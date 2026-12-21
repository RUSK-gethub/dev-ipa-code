# Compiler Setup

## What v0.14.0 can do

`dsap build` can invoke C, C++, Objective-C, Swift, and Rust compilers to
produce iOS-target object files when both the compiler and an iPhoneOS SDK are
available. When an Apple-compatible linker driver is also available, it can
link an executable, assemble an unsigned `.app` directory, and package a
structurally validated unsigned IPA. With LLVM `clang` + `ld64.lld` and no
usable iPhoneOS SDK, it can instead use generated TBD stubs for the bundled
sample. It does not sign, provision, notarize, or install the IPA.

Phase 12, the v0.12.1 UI follow-up, and the v0.13.0/v0.14.0 Windows distribution
add release automation, localization, packaging, SDK-free stub builds, and
update checking around the same build path.

Compilation requires:

1. a supported compiler executable on `PATH`
2. an iPhoneOS SDK directory
3. a target that the compiler and SDK actually accept

Linking additionally requires:

1. an Apple-compatible linker driver: `clang++`/`clang` for C-family objects
   or `swiftc` for Swift objects
2. the same iPhoneOS SDK
3. any declared frameworks and libraries to be present in the SDK or configured
   project search paths

`dsap` checks these before starting. The compiler and linker verify the target
by running; a successful exit code is not enough on its own, because `dsap` also
checks object files and the arm64 Mach-O executable header.

## Current test machine

The machine used for the local v0.9 implementation has:

- Windows 11
- Python 3.11
- no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` on `PATH`
- no iPhoneOS SDK, `xcrun`, `xcodebuild`, Apple linker, signing identity, or
  provisioning profile

Therefore no real iOS compilation, linking, or signed IPA validation was
performed on this machine. The compiler, linker, bundle, and packaging pipelines
are covered by automated tests that use fake processes and artifacts, plus
command-construction tests for each adapter. This is not a substitute for
validating against a real Apple toolchain.

Run `dsap doctor` and `dsap languages` on your own machine for current state.

## Windows-native compilers do not replace Apple's toolchain

Installing LLVM/Clang, Swift for Windows, Rust, or Visual Studio does not by
itself provide the official iOS SDK, Apple's linker, code signing, or device
install services. Windows alone cannot fully reproduce Apple's build and
distribution environment. Do not bypass signing, sandboxing, notarization, or
device installation controls.

## Selecting an SDK

Set `SDKROOT` to an iPhoneOS SDK directory before running `dsap build`:

```powershell
$env:SDKROOT = "C:\Toolchains\iPhoneOS17.0.sdk"
dsap build --analyze
dsap build
```

Without `SDKROOT`, `dsap` asks `xcrun` if it is present, then looks below
`DEVELOPER_DIR` for the newest `iPhoneOS*.sdk`. The SDK version is read from
`SDKSettings.json` or the directory name; if it is older than the project
target, the build is blocked.

The SDK must be complete enough for the selected compiler. A directory with
only headers is not necessarily a usable sysroot.

## Compiler selection

| Language | Candidate executables | Notes |
|---|---|---|
| C | `clang`, `gcc`, `cl` | only clang-compatible drivers are accepted for iOS |
| C++ | `clang++`, `g++`, `cl` | uses `-x c++ -std=c++20` |
| Objective-C | `clang`, `clang++` | `.mm` uses Objective-C++ mode |
| Swift | `swiftc` | one module invocation per build |
| Rust | `rustc` | requires `aarch64-apple-ios` standard library |

If several candidates exist, a detected executable is chosen first, then the
adapter priority. GCC and MSVC are detected so the report can explain the
problem, but they are rejected as iOS compilers with a clear diagnostic.

### Rust target

```powershell
rustup target add aarch64-apple-ios
```

`dsap` invokes `rustc` directly; Cargo projects are not integrated yet. The
normal crate roots are `main.rs` and `lib.rs`.

## Linker selection

| Object languages | Driver | Command shape |
|---|---|---|
| C, C++, Objective-C | `clang++` or `clang` | `-target`, `-isysroot`, `-o`, objects, `-framework`, `-F`, `-L`, `-l` |
| Swift (including mixed objects) | `swiftc` | `-target`, `-sdk`, `-emit-executable`, `-o`, objects, dependencies |

The linker is run with an argument list, not a shell. A zero exit code is
accepted only when the output is a non-empty arm64 Mach-O executable. Rust
executable linking is not implemented.

Declare frameworks and libraries in `dsap.toml`:

```toml
[linker]
frameworks = ["UIKit", "Foundation"]
libraries = ["z"]
framework_search_paths = ["Frameworks"]
library_search_paths = ["Libs"]
```

## Swift notes

`swiftc` is invoked with `-target arm64-apple-ios<version>` and `-sdk <SDK>`.
For multiple Swift files, `dsap` writes a Swift output-file map so each source
maps to a deterministic object path. A bridging header is not configured
automatically.

## What is written

```text
build/objects/release/swift/Sources/main.o
build/objects/release/c/Sources/bridge.o
build/link/release/MyApp
build/app/release/MyApp.app/
    Info.plist
    PkgInfo
    MyApp
dist/MyApp.ipa
    Payload/MyApp.app/...
```

The final configured output directory (`dist/` by default) receives the
unsigned IPA after bundle assembly and structural validation.

## Failure behavior

- Missing compiler: build blocked before execution.
- Missing SDK: build blocked before execution.
- SDK older than the project target: build blocked.
- Compiler error: build fails, stderr is captured in the report.
- Exit code 0 but missing object files: build fails.
- Missing linker driver or SDK at link time: `compile-complete`, exit code 3.
- Linker error, missing output, or invalid Mach-O output: build fails, exit
  code 1.
- Successful link but no bundle: `link-complete`, exit code 3.
- Bundle assembly or validation failure: build fails, exit code 1.
- Successful bundle but no IPA: `app-bundle-complete`, exit code 0.
- IPA packaging or structural validation failure: build fails, exit code 1; an
  invalid archive is deleted.
- Successful unsigned IPA packaging and validation: `ipa-complete`, exit code 0.

Use `dsap build --json` for commands, captured output, return codes, object
paths, link dependencies, bundle metadata, IPA details, and validation
diagnostics. Use `dsap inspect FILE` for an existing IPA. Use `--verbose` with
the human build report to print commands and output paths.

## Still required for a real iOS app

- a compatible Apple toolchain and SDK
- code signing identities and provisioning profiles
- entitlements, notarization, and Apple distribution requirements
- device installation
- validation against a real Apple linker, runtime libraries, and signing
  workflow
