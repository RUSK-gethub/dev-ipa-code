"""Unsigned IPA packaging.

The packager creates ``Payload/<App>.app`` ZIP archives from an assembled app
bundle and validates the produced structure.  It does not sign the IPA, create
a provisioning profile, notarize it, or install it on a device.
"""

from __future__ import annotations

from dsap.packager.builder import IpaPackager
from dsap.packager.models import (
    IpaPlan,
    IpaPlanStatus,
    IpaResult,
    IpaResultStatus,
)

__all__ = [
    "IpaPackager",
    "IpaPlan",
    "IpaPlanStatus",
    "IpaResult",
    "IpaResultStatus",
]
