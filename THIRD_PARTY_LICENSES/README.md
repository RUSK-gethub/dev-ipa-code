# Third-Party License Texts

This directory contains the license texts for runtime dependencies recorded in
`../THIRD_PARTY_NOTICES.md`.

- `pydantic/LICENSE`
- `pydantic-core/LICENSE`
- `annotated-types/LICENSE`
- `typing-extensions/LICENSE`
- `typing-inspection/LICENSE`
- `PySide6/LICENSE` (GPL-3.0-only option; see `PySide6/NOTICE.md`)
- `shiboken6/LICENSE` (GPL-3.0-only option; see `shiboken6/NOTICE.md`)

Development-only tools are not bundled with the published package. PySide6 is
an optional `gui` extra and is not included in the `dev-ipa-code` wheel. Re-check
this inventory before a release if the dependency set changes.
