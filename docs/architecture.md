# Architecture

## Scope of v0.3

v0.3 is a Windows CLI with build analysis and compile-only execution. It
implements:

- project scaffolding (`init`)
- validated `dsap.toml` loading
- environment diagnostics (`doctor`, `report`)
- compiler/tool detection (`languages`)
- safe output cleanup (`clean`)
- streaming SHA-1 / SHA-256 generation and verification (`hash`)
- credits and public project references
- project analysis, language detection, dependency resolution, compiler
  dispatch planning, and build reports (`build --analyze`)
- compile-only object generation for C, C++, Objective-C, Swift, and Rust
  (`build`)

It does **not** implement linking, app bundling, resource processing, IPA
packaging, signing, IPA validation, the GUI, the terminal, the extension
runtime, or the installer. A successful `dsap build` produces object files, not
an app or IPA.

## Layers

```text
dsap.exe / python -m dsap
          |
          v
   dsap/cli/main.py
          |
          v
  dsap/cli/commands/*
          |
          v
  core services: build | config | hash | diagnostics | compilers | sdk | utils
          |
          v
    Python standard library + pydantic
```

The CLI owns argument parsing and presentation. Core services do not print to
the console and can be reused by a future GUI. This is the shared-Core-API rule
from the master specification.

## Package map

| Path | Responsibility | v0.3 status |
|---|---|---|
| `dsap/cli/main.py` | parser, dispatch, logging, error boundary | implemented |
| `dsap/cli/commands/` | command handlers | init/doctor/clean/build/hash/languages/report/credits implemented; others are honest stubs |
| `dsap/build/` | analyzer, language detector, dependency resolver, dispatcher, pipeline, models | analysis and compile-only execution implemented |
| `dsap/config/` | Pydantic models + TOML loader | implemented |
| `dsap/hash/` | streaming hashing and verification | implemented |
| `dsap/diagnostics/` | environment checks and reports | implemented |
| `dsap/compilers/` | adapters, target triples, process execution | compile-only implemented for five languages |
| `dsap/sdk/` | Apple toolchain and iPhoneOS SDK discovery | presence + SDK path/version |
| `dsap/utils/process.py` | shell-free subprocess execution | implemented |
| `dsap/linker/` | link stage | placeholder |
| `dsap/packager/` | IPA creation | placeholder |
| `dsap/validator/` | IPA validation | placeholder |
| `dsap/licenses/` | license inventory | placeholder |
| `ide/` | PySide6 IDE | planned |
| `extensions/` | extension runtime | planned |

## Build flow

```text
analyze -> detect -> resolve -> dispatch -> compile -> [link]
                                                        |
                                                   not implemented
```

The pipeline stores immutable dataclasses for the analysis, dependency checks,
dispatch plans, compilation results, stages, diagnostics, and the final report.
Both the human CLI and `--json` output are projections of the same `BuildRun`.

A build is blocked before execution when required dependencies are missing.
After compilation, every expected object file is checked for existence and
non-zero size. A compiler exit code alone is never treated as success.

## Design decisions

### Conservative path handling

`build.output` and `resources.directory` must be relative paths inside the
project. `clean` resolves paths and refuses symlinks/junctions, the project root,
and non-directories. This protects user data from a malicious `dsap.toml`.

Object files go to `build/objects/...`; the configured output directory is
reserved for a future app bundle and IPA.

### Shell-free subprocesses

Compiler and Git probes use argument lists, `shell=False`, UTF-8 capture, a
working directory, and a timeout. No user-controlled command string is passed to
a shell. Compiler output is captured and bounded before it enters a report.

### Single version source

`dsap/__init__.py` defines `__version__`; `pyproject.toml` reads it dynamically.
The CLI and future GUI/installer must read this value instead of duplicating it.

### Streaming hashes

The hash engine reads files in 1 MiB chunks by default and never loads a whole
IPA into memory. Tests exercise a tiny chunk size to prove the streaming path.

### Honest feature boundaries

Unimplemented commands return exit code 3 and a clear message. Compiler
detection does not imply iOS support. `doctor` and `build --analyze` report the
missing Apple SDK instead of claiming that Windows alone can sign and install
iOS apps. `build` can return `compile-complete` with exit code 3; that means
objects were produced, not that an IPA exists.

### Analysis is separate from execution

`dsap/build/` produces immutable data models for diagnostics, sources,
languages, dependencies, dispatch plans, compilation results, and reports. The
pipeline can complete an analysis with warnings and blockers without pretending
that compilation succeeded. Plain `dsap build` reuses the same analysis and
stops at the linker boundary after object compilation.

## Future architecture work

- linker and app-bundle interfaces
- IPA packager and structural validator
- resource processing
- incremental and parallel builds
- C# adapter after a legally and technically validated AOT path exists
- GUI on top of the same core services
- permissioned extension API
- installer and portable distribution
