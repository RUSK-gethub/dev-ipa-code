# Compiler Setup

## What v0.3 can do

`dsap build` can invoke C, C++, Objective-C, Swift, and Rust compilers to
produce iOS-target object files when both the compiler and an iPhoneOS SDK are
available. It does not link, package, sign, or install anything.

Compilation requires:

1. a supported compiler executable on `PATH`
2. an iPhoneOS SDK directory
3. a target that the compiler and SDK actually accept

`dsap` checks the first two before starting. The compiler verifies the third by
compiling; a successful exit code is not enough on its own, because `dsap` also
checks that every expected object file exists.

## Current test machine

The machine used for the local v0.3 implementation has:

- Windows 11
- Python 3.11
- no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` on `PATH`
- no iPhoneOS SDK, `xcrun`, `xcodebuild`, signing identity, or provisioning
  profile

Therefore no real iOS compilation was performed on this machine. The compiler
pipeline is covered by automated tests that use a fake compiler process for
process execution, plus command-construction tests for each adapter. This is
not a substitute for validating against a real Apple toolchain.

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

## Swift notes

`swiftc` is invoked with `-target arm64-apple-ios<version>` and `-sdk <SDK>`.
For multiple Swift files, `dsap` writes a Swift output-file map so each source
maps to a deterministic object path. A bridging header is not configured
automatically.

## What is written

```text
build/objects/release/swift/Sources/main.o
build/objects/release/c/Sources/bridge.o
```

The final configured output directory (`dist/` by default) is not populated yet
because linking and app-bundle assembly are Phase 4 work.

## Failure behavior

- Missing compiler: build blocked before execution.
- Missing SDK: build blocked before execution.
- SDK older than the project target: build blocked.
- Compiler error: build fails, stderr is captured in the report.
- Exit code 0 but missing object files: build fails.
- Successful objects: `compile-complete`, exit code 3, because linking and
  packaging are not implemented.

Use `dsap build --json` for commands, captured output, return codes, and object
paths. Use `--verbose` with the human report to print commands and output paths.

## Still required for a real iOS app

- a compatible Apple toolchain and SDK
- linker and runtime library compatibility
- app bundle assembly and resource placement
- code signing identities and provisioning profiles
- IPA packaging and structural validation
- device installation and Apple's distribution requirements
