# Licensing

## Project license

Dev ipa code is licensed under **GNU General Public License v3.0, only**
(`GPL-3.0-only`). The complete official text is in `LICENSE`. Do not rewrite or
abridge it.

## Source code notice

The project-level copyright line currently uses only confirmed information:

```text
Copyright (C) 2026 RUSK
```

`RUSK` is the confirmed GitHub account display name. Do not substitute an
unverified legal name or email address.

## Distribution obligations

GPL-3.0-only requires source availability and license notices when binaries are
distributed. Publishing source on GitHub does not automatically satisfy every
distribution mode, especially installer bundles and third-party components.
Review the final artifacts before release.

## Third-party components

Runtime dependencies and development-only tools are recorded in
`THIRD_PARTY_NOTICES.md`. License texts are stored in `THIRD_PARTY_LICENSES/`.

Current runtime dependencies:

- pydantic (MIT)
- pydantic-core (MIT)
- annotated-types (MIT)
- typing-extensions (PSF-2.0)
- typing-inspection (MIT)

PySide6 is the optional GUI dependency in v0.13.0 and is installed only through the
`gui` extra. It is not included in the `dev-ipa-code` wheel. The Phase 13 frozen
installer and portable archive intentionally bundle PySide6 and the Qt libraries
needed by the GUI. Qt for Python is offered under LGPL-3.0-only, GPL-2.0-only, or
GPL-3.0-only; this project uses the GPL-3.0-only option. The GPLv3 text is
reproduced under `THIRD_PARTY_LICENSES/PySide6/` and
`THIRD_PARTY_LICENSES/shiboken6/`. Before distributing a GUI binary, review
dynamic linking requirements, notices, relinking obligations, and the exact Qt
library set in the artifact.

The frozen Windows distribution also bundles the Python 3.11 runtime and the
PyInstaller bootloader. Their notices and license texts are recorded in
`THIRD_PARTY_NOTICES.md`, `THIRD_PARTY_LICENSES/python/`, and
`THIRD_PARTY_LICENSES/pyinstaller/`. The PyInstaller bootloader exception permits
bundling applications under other licenses; it does not relicense this project.

## Compatibility categories

`dsap licenses` remains unimplemented in v0.13.0. Licensing inventory was deferred
from the Phase 11 GUI-build iteration; the manual license ledger and the CI
ledger check are implemented.

The planned `dsap licenses` system will classify components as:

- `COMPATIBLE`
- `CONDITIONAL`
- `REVIEW_REQUIRED`
- `INCOMPATIBLE`
- `UNKNOWN`

It will distinguish GPL-2.0-only, GPL-2.0-or-later, GPL-3.0-only,
GPL-3.0-or-later, LGPL variants, AGPL, MIT, BSD, Apache-2.0, MPL, and custom
licenses. It will also distinguish copied code from an external executable.

This classification is a preliminary engineering check, not legal advice.

## Unknown licenses

Do not merge code with an unknown license. Record the source and ask for a
review before using it.

## Hash and authenticity

Checksums support integrity checks. They do not establish the authenticity of
the publisher or download source.
