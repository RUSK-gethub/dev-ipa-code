# Extension Development

## Status: not implemented

The extension system is planned for Phase 10. There is no runtime, loader,
manifest validator, permission engine, or extension manager in v0.5.

## Planned manifest

```json
{
  "id": "example.extension",
  "name": "Example Extension",
  "version": "1.0.0",
  "author": "Example Author",
  "description": "Example extension",
  "main": "main.py",
  "api_version": "1",
  "license": "MIT",
  "permissions": []
}
```

## Planned extension types

- language support and syntax highlighting
- completion
- themes
- UI extensions
- build tools
- debug integration
- file-format support
- terminal extensions
- templates

## Planned layout

```text
extensions/
    example-extension/
        extension.json
        main.py
        README.md
        LICENSE
        assets/
```

## Security baseline

- no unlimited permissions
- explicit permission declarations
- untrusted extensions are not executed automatically
- manifest and API version validation
- license and source review
- see [extension-security.md](extension-security.md)

No extension API should be documented as stable or usable until the loader,
permission checks, and tests exist.
