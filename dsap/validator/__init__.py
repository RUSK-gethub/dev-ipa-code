"""IPA structural validation.

This package validates ZIP layout, bundle metadata, and required files.  It
does not verify code signatures, provisioning profiles, entitlements, or Apple
distribution requirements.
"""

from __future__ import annotations

from dsap.validator.ipa import validate_ipa
from dsap.validator.models import IpaValidationResult, IpaValidationStatus

__all__ = [
    "IpaValidationResult",
    "IpaValidationStatus",
    "validate_ipa",
]
