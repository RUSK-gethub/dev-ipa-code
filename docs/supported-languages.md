# Supported Languages

## v0.14.0 status

v0.14.0 keeps the unsigned IPA pipeline, Phase 8 IDE features, the Phase 9
integrated terminal, the Phase 10 extension manager, and Phase 11 GUI analysis
and build execution on the shared core API. Phase 12, the v0.12.1 UI follow-up,
and the v0.13.0/v0.14.0 Windows distribution add release automation,
localization, packaging, SDK-free stub builds, and update checking around the
same build path. If a compatible compiler and iPhoneOS SDK are configured,
`dsap build` produces object files. If an Apple-compatible linker driver is also
available, it links an executable, assembles an unsigned `.app` directory, and
packages a structurally validated unsigned IPA. With LLVM `clang` + `ld64.lld`
and no usable SDK, the bundled sample can be built against generated TBD stubs.
It does not sign, provision, notarize, or install an app.

| Language | Priority | Adapter | Candidate executables | Object compilation | Linking |
|---|---|---|---|---|---|
| C | high | `C compiler` | `clang`, `gcc`, `cl` | implemented (clang-compatible drivers only) | Apple clang driver |
| C++ | high | `C++ compiler` | `clang++`, `g++`, `cl` | implemented (clang-compatible drivers only) | Apple clang driver; declare `c++` if needed |
| Objective-C | high | `Objective-C compiler` | `clang`, `clang++` | implemented | Apple clang driver |
| Swift | high | `Swift compiler` | `swiftc` | implemented | `swiftc` driver |
| Rust | medium | `Rust compiler` | `rustc` | implemented, requires iOS target std | not implemented |
| C# | future | - | - | recognized by the analyzer; no adapter | not implemented |

`dsap build --analyze` groups sources by extension and checks each detected
language against `languages.enabled`. A language with no adapter is reported as
an error. C# remains a design item; see
[C# adapter design](csharp-adapter-design.md).

## Compilation strategy

### C, C++, Objective-C

Each source file is compiled separately with clang:

```text
clang -target arm64-apple-ios17.0 -isysroot <SDK> -x c -c Source.c -o Source.o
```

C++ uses `-x c++ -std=c++20`. Objective-C uses `-x objective-c`, and `.mm`
files use `-x objective-c++`. Include directories, debug/release optimization
flags, and the SDK sysroot are added automatically.

GCC and MSVC do not accept Apple target triples in this form, so they are
rejected with a diagnostic rather than retried as if they could produce iOS
objects.

### Swift

Swift is compiled as one module per build:

- one file: `swiftc ... -c main.swift -o main.o`
- multiple files: `swiftc ... -c -output-file-map <map>` with one object per
  source

The module name is derived from the project name, sanitised to a valid Swift
identifier. A bridging header, custom Swift flags, and module dependencies are
not configured yet.

### Rust

`rustc` is invoked directly, not through Cargo. `main.rs` and `lib.rs` are
treated as crate roots; if neither exists, each `.rs` file is treated as a root.
Rust modules referenced from a root are not compiled separately.

```text
rustc --edition 2021 --target aarch64-apple-ios --emit=obj -C codegen-units=1 ...
```

The `aarch64-apple-ios` standard library must be installed. Rust executable
linking is not implemented; the build stops after object compilation
with an explicit warning.

## What `dsap languages` means

`dsap languages` searches `PATH` for candidate executables and reports their
version when readable. A detected compiler or linker is **not** proof that:

- the compiler accepts Apple target triples
- an iPhoneOS SDK is present or compatible
- the linker and runtime libraries are available
- code signing or device installation will work

`dsap build` performs a stricter preflight and only starts a compiler or linker
when the selected executable and SDK are present. Actual compilation and linking
are the compatibility tests; `dsap` never converts executable detection into a
success claim. A linker exit code of zero is verified against the arm64 Mach-O
executable header.

## Adding a language adapter

Adapters implement the interface in `dsap/compilers/base.py`:

```python
class CompilerAdapter:
    def detect(self): ...
    def validate_environment(self): ...
    def compile(self, context): ...
    def get_version(self): ...
    def get_capabilities(self): ...
```

The current adapters implement all methods. `compile` prepares an invocation,
runs it without a shell, verifies every expected object, and captures logs. New
adapters must be registered in `dsap/compilers/registry.py`, produce object
files rather than a final app, and be covered by tests.
