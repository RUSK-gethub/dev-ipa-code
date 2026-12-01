# Compiler Setup

## Current reality

`dsap` can detect compilers and plan compiler dispatch, but it cannot execute a
compiler in v0.2. The build pipeline stops at the compilation stage.

On the machine used for the v0.2 implementation:

- Windows 11 (build 26300)
- Python 3.11.0 (64-bit)
- Git 2.56.1
- .NET SDK 10.0.404
- Visual Studio 18 Community directory present, but no MSVC C++ tools found
- no `clang`, `clang++`, `gcc`, `g++`, `swiftc`, `rustc`, or `cl` on `PATH`
- no Apple iOS SDK, `xcrun`, `xcodebuild`, signing identity, or provisioning
  profile

These facts are environment-specific. Run `dsap doctor` on your machine for the
current state.

## Windows-native compilers do not replace Apple's toolchain

Installing LLVM/Clang, Swift for Windows, Rust, or Visual Studio does not provide
the official iOS SDK, Apple linker behavior, code signing, or device install
services. Windows alone cannot fully reproduce Apple's build and distribution
environment.

Do not bypass signing, sandboxing, notarization, or device installation controls.
Dev ipa code will not implement such bypasses.

## Tool detection

`dsap languages` checks these names:

```text
C:          clang, gcc, cl
C++:        clang++, g++, cl
Objective-C: clang, clang++
Swift:      swiftc
Rust:       rustc
```

If a tool is not on `PATH`, install it using its official installer and ensure
its `bin` directory is available to the current shell. Visual Studio's developer
environment can be prepared with its own developer prompt; `dsap` does not
modify `PATH` automatically.

## Future compiler requirements

A future build implementation will need to record and validate:

- executable path and version
- supported target triples and architectures
- SDK sysroot and deployment target
- linker and runtime library compatibility
- compile options, stdout/stderr, and exit code
- unsupported combinations

Until that exists, `dsap build` analyzes and plans, then returns exit code 3 at
the compilation stage. `dsap build --analyze` completes without attempting to
run a compiler.
