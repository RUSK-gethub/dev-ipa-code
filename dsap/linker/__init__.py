"""Linker planning, validation, and optional Apple-toolchain execution.

The linker package separates three concerns:

* collecting and validating object files on any platform;
* producing an inspectable link command plan;
* executing that plan only when a compatible Apple linker driver and SDK exist.

It does not create an IPA, sign a bundle, or install anything on a device.
"""

from __future__ import annotations

from dsap.linker.adapter import (
    AppleClangLinkerAdapter,
    LinkerAdapter,
    SwiftLinkerAdapter,
)
from dsap.linker.collector import ObjectFileCollector
from dsap.linker.dependencies import resolve_link_dependencies
from dsap.linker.manager import LinkerManager
from dsap.linker.models import (
    LinkContext,
    LinkDependency,
    LinkDependencyKind,
    LinkInvocation,
    LinkPlan,
    LinkPlanStatus,
    LinkResult,
    LinkResultStatus,
    ObjectCollection,
    ObjectFile,
)
from dsap.linker.registry import (
    get_linker_adapter,
    get_linker_adapters,
    select_linker_adapter,
)

__all__ = [
    "AppleClangLinkerAdapter",
    "LinkContext",
    "LinkDependency",
    "LinkDependencyKind",
    "LinkInvocation",
    "LinkPlan",
    "LinkPlanStatus",
    "LinkResult",
    "LinkResultStatus",
    "LinkerAdapter",
    "LinkerManager",
    "ObjectCollection",
    "ObjectFile",
    "ObjectFileCollector",
    "SwiftLinkerAdapter",
    "get_linker_adapter",
    "get_linker_adapters",
    "resolve_link_dependencies",
    "select_linker_adapter",
]
