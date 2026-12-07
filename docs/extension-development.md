# Extension Development

## Status: implemented in v0.10.0

The Phase 10 extension system is available through the shared Qt-free core in
`dsap/extensions/`, the `dsap extensions` CLI commands, and the GUI Extensions
page. Extensions are disabled after installation and must be enabled explicitly.

Extensions run **in the same Python process** as the CLI or GUI. The permission
system checks every API call made through the `ExtensionContext`, but it is not
an operating-system sandbox. See [extension-security.md](extension-security.md)
before enabling an extension you have not reviewed.

## Manifest

Every extension directory must contain `extension.json`:

```json
{
  "id": "example.hello",
  "name": "Example Hello",
  "version": "1.0.0",
  "author": "Example Author",
  "description": "Sends one status-bar message.",
  "main": "main.py",
  "api_version": 1,
  "license": "MIT",
  "permissions": ["ui"]
}
```

| Field | Rules |
|---|---|
| `id` | 3-64 lowercase letters, digits, `.`, `_`, or `-`; separators may not lead, trail, or repeat |
| `name` | 1-100 characters; control characters rejected |
| `version` | Semantic version such as `1.0.0`, `1.0.0-rc.1`, or `1.0.0+build.7` |
| `author` | 1-100 characters; control characters rejected |
| `description` | 1-500 characters; control characters rejected |
| `main` | Relative POSIX path to a `.py` file; no absolute paths, `..`, backslashes, drive letters, alternate data streams, Windows-reserved names, or symlinks |
| `api_version` | `1` (or the numeric string `"1"`); other API versions are rejected |
| `license` | 1-64 SPDX-style token characters (`A-Z`, `a-z`, `0-9`, `.`, `+`, `-`) |
| `permissions` | Zero or more of `files`, `process`, `network`, `ui`, `build`; duplicates and unknown values are rejected |

Additional validation:

- unknown top-level fields are rejected
- the manifest must be UTF-8 JSON and at most 64 KiB
- the extension directory, manifest, and entry point must not be symlinks or
  junctions
- the resolved entry point must stay inside the extension directory

## Layout and lifecycle

```text
extensions/
    example-hello/
        extension.json
        main.py
        README.md
```

`main.py` must define `activate(context)`. An optional `deactivate()` is called
when the extension is disabled, replaced, removed, or when the GUI closes.

```python
def activate(context):
    context.ui.show_message("Hello from the example extension.")


def deactivate():
    pass
```

- Extensions are installed in the disabled state.
- `enable` imports and activates the extension. Import or activation failures
  are recorded and do not stop other extensions.
- `disable` calls `deactivate()` and removes the extension modules from
  `sys.modules`.
- `remove` unloads the extension and deletes only its directory inside the
  extensions root.
- Relative imports such as `from .helper import VALUE` work because the entry
  point is loaded as a submodule of a synthetic package whose search path is the
  entry point's directory.

Enabled state is stored in `state.json` in the extensions root. The default root
is `%APPDATA%\dev-ipa-code\extensions`; `DSAP_EXTENSIONS_DIR` overrides it.

## Context API

All APIs require the matching declaration in `permissions`. A call without the
permission raises `ExtensionPermissionError`.

### Files (`files`)

Project-scoped:

- `context.files.read_text(relative_path, encoding="utf-8")`
- `context.files.write_text(relative_path, text, encoding="utf-8")`
- `context.files.list_dir(relative_path=".")`

Extension-scoped:

- `context.files.read_extension_text(relative_path, encoding="utf-8")`
- `context.files.list_extension_dir(relative_path=".")`

Project-scoped calls require an open project. Paths must stay inside the project
or extension directory, and symlink/junction escapes are rejected. Writes are
atomic.

### Process (`process`)

```python
result = context.process.run(
    ["git", "status", "--short"],
    cwd=".",
    timeout=30.0,
    max_output_bytes=65_536,
)
```

- argument list only; a single string is rejected
- `shell=False`
- project-scoped working directory
- timeout and an output size cap (output is truncated after capture)
- returns `ProcessResult(returncode, stdout, stderr)`

### Network (`network`)

```python
response = context.network.get_text(
    "https://example.com/data",
    timeout=10.0,
    max_bytes=1_000_000,
)
```

- absolute HTTP or HTTPS URLs only
- timeout and response-size limit
- returns `NetworkResponse(url, status, text, headers)`

### UI (`ui`)

```python
context.ui.show_message("Analysis complete")
```

Messages are forwarded to the GUI Status Bar. The API intentionally does not
allow arbitrary widget replacement, panel registration, or command registration.
Messages are trimmed and limited to 500 characters.

### Build (`build`)

```python
analysis = context.build.analyze()
run = context.build.run(analyze_only=True)
```

Both use the shared `dsap.build` core. The extension system does not duplicate
build logic. Build execution has the same limits as the CLI: compilation and
linking require an Apple-compatible toolchain, and signing, provisioning, and
device installation are not implemented.

## Commands

```powershell
dsap extensions install .\extensions\example-hello
dsap extensions install .\example-hello.zip
dsap extensions install .\example-hello.zip --force
dsap extensions list
dsap extensions list --json
dsap extensions enable example.hello
dsap extensions disable example.hello
dsap extensions remove example.hello
```

`dsap extensions install` accepts a local directory or `.zip` archive. It does
not download from URLs or a registry. ZIP extraction rejects absolute paths,
parent traversal, backslash paths, alternate data streams, Windows-reserved
names, duplicate entries, symlink entries, encrypted entries, oversized
archives, and oversized extracted content.

All subcommands accept `--root DIR` to use an alternate extensions directory.
`list` only validates manifests and never imports extension code.

## Examples

A minimal sample lives in `extensions/example-hello/`. Install and enable it:

```powershell
dsap extensions install extensions\example-hello
dsap extensions enable example.hello
```

## Versioning

The manifest `version` is the extension's own semantic version. `api_version`
selects the host API contract. v0.10 supports API version `1`; a future manifest
must not claim API version 1 support for incompatible API changes.

## Limitations

- no operating-system sandbox or separate process
- no extension marketplace, registry, URL installation, auto-update, or
  signature verification
- no dependency bundling or isolation
- no arbitrary UI panels, commands, themes, language grammars, or debug adapters
- extension authors are responsible for the licenses of their own code and
  dependencies
