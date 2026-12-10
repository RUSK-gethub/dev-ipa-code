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
- `python/LICENSE` (Python 3.11 runtime bundled in the frozen distribution)
- `pyinstaller/LICENSE` (GPL-2.0-or-later with the PyInstaller bootloader exception)

Development-only tools are not bundled with the published Python package.
PySide6 is an optional `gui` extra and is not included in the `dev-ipa-code`
wheel. The Phase 13 installer and portable archive bundle Python, PyInstaller's
bootloader, PySide6, pydantic, and their license texts. Re-check this inventory
before a release if the dependency set changes.
