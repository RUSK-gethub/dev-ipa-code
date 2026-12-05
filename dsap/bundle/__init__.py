"""App bundle metadata, resource planning, and assembly.

The bundle package writes a basic ``.app`` directory only after a linked
executable exists.  It does not create an IPA, sign the bundle, or install it.
"""

from __future__ import annotations

from dsap.bundle.builder import AppBundleBuilder
from dsap.bundle.info_plist import (
    build_info_plist,
    bundle_version,
    load_info_plist,
    serialise_info_plist,
    validate_info_plist,
)
from dsap.bundle.models import (
    BundlePlan,
    BundlePlanStatus,
    BundleResult,
    BundleResultStatus,
)
from dsap.bundle.resources import (
    ResourceEntry,
    ResourcePlan,
    copy_resources,
    plan_resources,
)

__all__ = [
    "AppBundleBuilder",
    "BundlePlan",
    "BundlePlanStatus",
    "BundleResult",
    "BundleResultStatus",
    "ResourceEntry",
    "ResourcePlan",
    "build_info_plist",
    "bundle_version",
    "copy_resources",
    "load_info_plist",
    "plan_resources",
    "serialise_info_plist",
    "validate_info_plist",
]
