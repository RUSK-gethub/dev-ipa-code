"""Compiler discovery adapters.

The public names here mirror the interface described in the master
specification; actual compilation is not implemented in v0.2.
"""

from __future__ import annotations

from dsap.compilers.base import (
    CompileContext,
    CompilerAdapter,
    CompilerCapabilities,
    CompileResult,
)
from dsap.compilers.registry import get_adapter, get_adapters

__all__ = [
    "CompileContext",
    "CompileResult",
    "CompilerAdapter",
    "CompilerCapabilities",
    "get_adapter",
    "get_adapters",
]
