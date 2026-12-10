# Third-Party Notices

The authoritative inventory is [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).
Full license texts live in [`../THIRD_PARTY_LICENSES/`](../THIRD_PARTY_LICENSES/).

## Current runtime components

| Component | Version | License |
|---|---|---|
| pydantic | 2.14.4 | MIT |
| pydantic-core | 2.50.5 | MIT |
| annotated-types | 0.8.0 | MIT |
| typing-extensions | 4.16.0 | PSF-2.0 |
| typing-inspection | 0.4.5 | MIT |

## Frozen Windows distribution

The Phase 13 installer and portable archive bundle:

| Component | Version | License |
|---|---|---|
| Python runtime | 3.11.0 | PSF-2.0 |
| PyInstaller bootloader | 6.22.3 | GPL-2.0-or-later WITH Bootloader-exception |
| Microsoft Visual C++ Runtime | 14.x | Microsoft redistributable terms |

Python and PyInstaller license texts are stored under
`THIRD_PARTY_LICENSES/python/` and `THIRD_PARTY_LICENSES/pyinstaller/`. The
PyInstaller bootloader exception permits distributing bundled applications but
does not relicense this project. Verify the Microsoft runtime terms and the
final DLL set before publishing.

## Development-only components

pytest, pytest-cov, coverage, mypy, ruff, build, setuptools, and wheel are used
for development and packaging. They are not runtime dependencies of the `dsap`
wheel.

## GUI dependency status

PySide6 6.12.1 (with PySide6-Essentials, PySide6-Addons, PySide6-WebEngine,
PySide6-Pdf, and shiboken6) is an optional dependency installed by the `gui`
extra. It is not bundled in the `dev-ipa-code` wheel. The Phase 13 frozen
installer and portable archive do bundle the Qt libraries used by the GUI. Qt
for Python is offered under LGPL-3.0-only, GPL-2.0-only, or GPL-3.0-only; this
project uses the GPL-3.0-only option. Review dynamic linking, notices, relinking
obligations, and the exact Qt library set before distributing a GUI binary.

The Phase 8-9 GUI imports QtCore, QtGui, and QtWidgets. The terminal uses
QtCore's `QProcess`; it does not use ConPTY or any additional native terminal
library. The GUI does not use the WebEngine or Pdf modules even though the
PySide6 meta-package installs them.

## Updating this record

When a dependency is added, updated, or removed:

1. Record name, version, SPDX license, source, usage, distribution mode, and
   compatibility assessment.
2. Preserve copyright and NOTICE text.
3. Update `THIRD_PARTY_NOTICES.md` and `THIRD_PARTY_LICENSES/`.
4. Re-run `python scripts/check_license_ledger.py`.
5. Re-check the final wheel and installer contents before release.

## Legal note

This record is an engineering inventory, not a legal opinion. Verify obligations
for the exact distribution form before publishing binaries.
