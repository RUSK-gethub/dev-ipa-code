# Installation

## v0.12.1: source installation

No Windows installer, portable release, or public GitHub Release is published
yet.

```powershell
git clone https://github.com/RUSK-gethub/dev-ipa-code.git
cd dev-ipa-code
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui]"
.\.venv\Scripts\dsap.exe --help
```

For a runtime-only install, omit `[dev]`:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

The GUI is optional. Install the `gui` extra to use `dsap gui`:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[gui]"
```

PySide6 is a large download. The CLI, build pipeline, and hash commands do not
need it. Without PySide6, `dsap gui` exits with code 1 and prints an install
hint; it does not start a partial window.

## Using `dsap` from the project environment

```powershell
.\.venv\Scripts\dsap.exe --version
.\.venv\Scripts\dsap.exe doctor
```

To make the command available in a shell session:

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
dsap --version
```

## Uninstall

```powershell
.\.venv\Scripts\python.exe -m pip uninstall dev-ipa-code
```

Delete the `.venv` directory to remove the isolated environment.

## Planned distribution

Phase 13 plans:

- `Dev-ipa-code-Setup.exe`
- `Dev-ipa-code-Portable.zip`
- `checksums.txt`
- installer validation for clean install, upgrade, uninstall, PATH, CLI, and GUI

None of these installer artifacts exist yet. Do not link to placeholder
releases.

For the Python package itself, v0.12 adds CI checksum generation and a
tag-triggered draft release workflow. The draft contains the sdist, wheel, and
`checksums.txt`; a human must review and publish it. See
[GitHub integration](github-integration.md) and
[Hash verification](hash-verification.md).
