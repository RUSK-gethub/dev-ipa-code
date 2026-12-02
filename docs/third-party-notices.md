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

## Development-only components

pytest, pytest-cov, coverage, mypy, ruff, build, setuptools, and wheel are used
for development and packaging. They are not runtime dependencies of the `dsap`
wheel.

## GUI dependency status

PySide6 is not bundled in v0.3. Qt for Python licensing (LGPL-3.0, GPL-3.0, or
commercial) must be reviewed before a GUI distribution is produced.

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
