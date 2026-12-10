# Third-Party Notices

Dev ipa code is licensed under **GPL-3.0-only**. This file records third-party
components used by the project. Full license texts are stored under
`THIRD_PARTY_LICENSES/`.

This inventory is a preliminary compliance record, not legal advice. Verify the
final bundled dependency set again before publishing a release artifact.

## Runtime dependencies

These packages are required by the `dsap` CLI and are installed by pip. They are
not vendored into the source tree.

| Name | Version | License (SPDX) | Source | Usage | Distribution |
|---|---|---|---|---|---|
| pydantic | 2.14.4 | MIT | https://github.com/pydantic/pydantic | configuration models and validation | external dependency |
| pydantic-core | 2.50.5 | MIT | https://github.com/pydantic/pydantic-core | pydantic runtime | external dependency |
| annotated-types | 0.8.0 | MIT | https://github.com/annotated-types/annotated-types | pydantic typing support | external dependency |
| typing-extensions | 4.16.0 | PSF-2.0 | https://github.com/python/typing_extensions | typing backports | external dependency |
| typing-inspection | 0.4.5 | MIT | https://github.com/pydantic/typing-inspection | pydantic introspection | external dependency |

Compatibility assessment: MIT and PSF-2.0 are permissive licenses compatible
with distributing this project under GPL-3.0-only, provided copyright and
license notices are preserved. `THIRD_PARTY_LICENSES/` contains the license texts
shipped with the installed distributions.

## Frozen Windows distribution (Phase 13)

The Windows installer and portable archive bundle a Python runtime and the
PyInstaller bootloader. These components are not included in the Python wheel.

| Name | Version | License (SPDX) | Source | Usage | Distribution |
|---|---|---|---|---|---|
| Python | 3.11.0 | PSF-2.0 | https://www.python.org | interpreter and standard library | bundled in frozen executables |
| PyInstaller | 6.22.3 | GPL-2.0-or-later WITH Bootloader-exception | https://github.com/pyinstaller/pyinstaller | freezes the CLI and its dependencies | bootloader embedded in frozen executables |
| Microsoft Visual C++ Runtime | 14.x | Microsoft Visual Studio redistributable terms | https://visualstudio.microsoft.com/license-terms/ | C/C++ runtime DLLs used by Python and Qt | runtime DLLs bundled next to the frozen executables |

The PyInstaller bootloader exception permits distributing bundled applications,
including proprietary ones; it does not change this project's GPL-3.0-only
license. The Python and PyInstaller license texts are reproduced under
`THIRD_PARTY_LICENSES/python/` and `THIRD_PARTY_LICENSES/pyinstaller/`. Verify
the Microsoft runtime redistribution terms and the final DLL set before
publishing a release artifact. This inventory is not legal advice.

## Development-only tooling

The following tools are used to build and test the project and are not declared
as runtime dependencies. They are not included in the `dsap` wheel.

| Name | Version | License (SPDX) | Usage |
|---|---|---|---|
| pytest | 9.2.0 | MIT | unit and integration tests |
| pytest-cov | 7.1.0 | MIT | coverage reporting |
| coverage | 7.18.0 | Apache-2.0 | coverage engine |
| mypy | 2.4.1 | MIT | static type checking |
| ruff | 0.17.6 | MIT | linting and formatting |
| build | 1.6.1 | MIT | wheel and sdist builds |
| setuptools | 80.10.2 | MIT | build backend |
| wheel | 0.48.0 | MIT | wheel tooling |

## Optional GUI dependency (v0.7)

PySide6 is the optional GUI dependency. It is **not vendored and not included
in the `dev-ipa-code` wheel**; it is installed only when the `gui` extra is
requested. The Phase 7 foundation imports QtCore, QtGui, and QtWidgets. The
installed `PySide6` meta-package also pulls in Addons, WebEngine, and Pdf, but
the GUI foundation does not use those modules. The Phase 13 frozen installer and
portable archive intentionally bundle the Qt libraries required by the GUI.

| Name | Version | License (SPDX) | Source | Usage | Distribution |
|---|---|---|---|---|---|
| PySide6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org | Qt for Python meta-package | optional `gui` extra; external dependency |
| PySide6-Essentials | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org | QtCore, QtGui, QtWidgets | optional `gui` extra; external dependency |
| PySide6-Addons | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org | additional Qt modules (not used by the foundation) | optional `gui` extra; external dependency |
| PySide6-WebEngine | 6.12.1.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org | WebEngine module (not used by the foundation) | optional `gui` extra; external dependency |
| PySide6-Pdf | 6.12.1.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org | PDF module (not used by the foundation) | optional `gui` extra; external dependency |
| shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org | binding runtime | optional `gui` extra; external dependency |

Compatibility assessment: this project uses the **GPL-3.0-only** option offered
by Qt for Python, which is compatible with the project's GPL-3.0-only license.
The GPLv3 text is reproduced under `THIRD_PARTY_LICENSES/PySide6/` and
`THIRD_PARTY_LICENSES/shiboken6/`. Before distributing a GUI binary, review the
chosen Qt licensing path, dynamic linking requirements, notices, relinking
obligations, and the exact Qt library set in that artifact. This inventory is
not legal advice.

## Assets

No third-party fonts, icons, or images are included in v0.7. The Activity Bar
uses text labels rather than an icon pack.

## Reporting a notice issue

If a required copyright or license notice is missing, open an issue at
https://github.com/RUSK-gethub/dev-ipa-code/issues with the component name and
the source of the file.
