"""Compiler adapters.

These adapters implement object compilation for C, C++, Objective-C, Swift, and
Rust. Linking lives in :mod:`dsap.linker`; packaging and signing are
intentionally outside both packages.
"""

from __future__ import annotations

from dsap.compilers.base import (
    CompileContext,
    CompileInvocation,
    CompilerAdapter,
    CompilerCapabilities,
    CompileResult,
)
from dsap.compilers.registry import get_adapter, get_adapters

__all__ = [
    "CompileContext",
    "CompileInvocation",
    "CompileResult",
    "CompilerAdapter",
    "CompilerCapabilities",
    "get_adapter",
    "get_adapters",
]
