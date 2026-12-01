# Architecture

## Scope of v0.1

v0.1 is a Windows CLI foundation. It implements:

- project scaffolding (`init`)
- validated `dsap.toml` loading
- environment diagnostics (`doctor`, `report`)
- compiler/tool detection (`languages`)
- safe output cleanup (`clean`)
- streaming SHA-1 / SHA-256 generation and verification (`hash`)
- credits and public project references

It does **not** implement compilation, linking, app bundling, IPA packaging,
signing, IPA validation, the GUI, the terminal, the extension runtime, or the
installer.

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
  core services: config | hash | diagnostics | compilers | utils
          |
          v
    Python standard library + pydantic
```

The CLI owns argument parsing and presentation. Core services do not print to
the console and can be reused by a future GUI. This is the shared-Core-API rule
from the master specification.

## Package map

| Path | Responsibility | v0.1 status |
|---|---|---|
| `dsap/cli/main.py` | parser, dispatch, logging, error boundary | implemented |
| `dsap/cli/commands/` | command handlers | init/doctor/clean/hash/languages/report/credits implemented; others are honest stubs |
| `dsap/config/` | Pydantic models + TOML loader | implemented |
| `dsap/hash/` | streaming hashing and verification | implemented |
| `dsap/diagnostics/` | environment checks and reports | implemented |
| `dsap/compilers/` | adapter interface and tool discovery | detection only |
| `dsap/utils/process.py` | shell-free subprocess execution | implemented |
| `dsap/linker/` | link stage | placeholder |
| `dsap/packager/` | IPA creation | placeholder |
| `dsap/validator/` | IPA validation | placeholder |
| `dsap/sdk/` | Apple SDK discovery | placeholder |
| `dsap/licenses/` | license inventory | placeholder |
| `ide/` | PySide6 IDE | planned |
| `extensions/` | extension runtime | planned |

## Design decisions

### Conservative path handling

`build.output` and `resources.directory` must be relative paths inside the
project. `clean` resolves paths and refuses symlinks/junctions, the project root,
and non-directories. This protects user data from a malicious `dsap.toml`.

### Shell-free subprocesses

Compiler and Git probes use argument lists, `shell=False`, UTF-8 capture, and a
timeout. No user-controlled command string is passed to a shell.

### Single version source

`dsap/__init__.py` defines `__version__`; `pyproject.toml` reads it dynamically.
The CLI and future GUI/installer must read this value instead of duplicating it.

### Streaming hashes

The hash engine reads files in 1 MiB chunks by default and never loads a whole
IPA into memory. Tests exercise a tiny chunk size to prove the streaming path.

### Honest feature boundaries

Unimplemented commands return exit code 3 and a clear message. Compiler
detection does not imply iOS support. `doctor` reports the missing Apple
toolchain instead of claiming that Windows alone can sign and install iOS apps.

## Future architecture work

- Build pipeline stages and a shared build report model
- Linker and IPA packager interfaces
- IPA structural validator
- GUI on top of the same core services
- Permissioned extension API
- Installer and portable distribution
