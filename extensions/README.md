# Extensions

The Phase 10 extension system is implemented in v0.10.0. The runtime lives in
`dsap/extensions/` and is shared by the `dsap extensions` CLI commands and the
GUI Extensions page. This directory holds sample extensions and documentation.

```text
extensions/
    README.md
    example-hello/
        extension.json
        main.py
        README.md
```

## Install and run the example

```powershell
dsap extensions install extensions\example-hello
dsap extensions enable example.hello
dsap extensions list
```

Installed extensions live in `%APPDATA%\dev-ipa-code\extensions` by default.
`DSAP_EXTENSIONS_DIR` or `--root DIR` selects another directory. Extensions are
disabled after installation and must be enabled explicitly.

## What an extension needs

- `extension.json` with `id`, `name`, `version`, `author`, `description`, `main`,
  `api_version` (`1`), `license`, and `permissions`
- a relative Python entry point that defines `activate(context)`
- an optional `deactivate()` for cleanup

The supported permissions are `files`, `process`, `network`, `ui`, and `build`.
Every `ExtensionContext` call checks the declared permission. This is API-level
enforcement, not an operating-system sandbox: enabled extensions run in the same
Python process as the host.

See [Extension Development](../docs/extension-development.md) for the manifest
format, context API, lifecycle, and commands. Read
[Extension Security](../docs/extension-security.md) before enabling code you
have not reviewed.
