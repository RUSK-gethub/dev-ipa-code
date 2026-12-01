# Supported Languages

## v0.2 status

v0.2 detects languages and plans compiler dispatch. It does not compile or link
any language.

| Language | Priority | Adapter | Candidate executables | Compilation |
|---|---|---|---|---|
| C | high | `C compiler` | `clang`, `gcc`, `cl` | not implemented |
| C++ | high | `C++ compiler` | `clang++`, `g++`, `cl` | not implemented |
| Objective-C | high | `Objective-C compiler` | `clang`, `clang++` | not implemented |
| Swift | high | `Swift compiler` | `swiftc` | not implemented |
| Rust | medium | `Rust compiler` | `rustc` | not implemented |
| C# | future | - | - | recognized by the analyzer; no adapter |

`dsap build --analyze` groups sources by extension and checks each detected
language against `languages.enabled`. A language with no adapter is reported as
an error.

## What `dsap languages` means

`dsap languages` searches `PATH` for the candidate executables and reports the
version string when it can be read. A detected compiler is **not** proof that:

- the compiler can target iOS
- the required Apple SDK is present
- the linker and runtime libraries are compatible
- code signing or device installation will work

`dsap doctor` and `dsap build --analyze` add the same caveat. On a standard
Windows machine, the Apple iOS SDK, signing identities, and provisioning
profiles are absent.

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

v0.2 adapters implement `detect`, `validate_environment`, `get_version`, and
`get_capabilities`; `compile` raises `NotImplementedFeatureError`. New adapters
must be registered in `dsap/compilers/registry.py` and covered by tests.
