# Getting Started

## Requirements

- Windows 10 or Windows 11
- Python 3.11 or newer
- Git (recommended, not required for `init`)
- Optional: C/C++/Objective-C/Swift/Rust compilers and an iPhoneOS SDK for
  object compilation

v0.3 can analyze projects without an Apple SDK. A compile-only build requires a
compatible compiler and iPhoneOS SDK; linking, packaging, and signing still
require Apple-compatible tooling.

## Install from source

```powershell
git clone https://github.com/RUSK-gethub/dev-ipa-code.git
cd dev-ipa-code
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\dsap.exe --version
```

No installer or portable release is published yet.

## Create a project

```powershell
dsap init MyApp
cd MyApp
dsap doctor
```

`dsap init` creates:

```text
MyApp/
    dsap.toml
    Sources/
    Resources/
    README.md
    .gitignore
```

It never overwrites an existing non-empty directory.

## Inspect the environment

```powershell
dsap doctor
dsap doctor --json
dsap languages
dsap report
```

`doctor` reports Windows, Python, Git, PowerShell, Apple toolchain availability,
the project configuration, write access, disk space, and detected compilers. A
found compiler is not proof of iOS compatibility.

## Analyze a project

```powershell
dsap build --analyze
dsap build --analyze --json
```

Analysis inventories supported Swift, C, C++, Objective-C, Rust, and C# sources,
validates the target, checks language enablement, resolves compiler and Apple
toolchain presence, and produces a dispatch plan. It does not run a compiler,
link, package, sign, or install anything.

Plain `dsap build` checks dependencies and, when a compiler and iPhoneOS SDK are
available, compiles sources to object files under `build/objects/`. It then
stops before linking. Linking, packaging, and signing are not implemented, so a
compile-only build returns exit code 3 and no IPA is produced.

## Hash a file

```powershell
dsap hash .\dist\MyApp.ipa
dsap hash .\dist\MyApp.ipa --algorithm sha1
dsap hash .\dist\MyApp.ipa --all
```

Verify a digest case-insensitively:

```powershell
dsap hash verify .\dist\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
```

A match proves integrity only, not the authenticity of the download source.

## Clean generated output

```powershell
dsap clean --dry-run
dsap clean
```

`clean` removes the configured `build.output` directory and `build/`. It refuses
paths outside the project and non-directory targets.

## Current limitations

- `dsap build --analyze` is implemented; plain `dsap build` can compile sources
  to object files only when a compatible compiler and iPhoneOS SDK are present.
  It stops before linking and returns exit code 3 on success.
- `dsap inspect`, `dsap licenses`, `dsap extensions`, and `dsap gui` are not
  implemented and return exit code 3.
- There is no linking, app-bundle assembly, IPA packaging, signing, validation,
  GUI, terminal, or installer.
- A generated IPA is not installable on a normal iPhone with Windows alone.
  Apple tooling and signing requirements still apply.
