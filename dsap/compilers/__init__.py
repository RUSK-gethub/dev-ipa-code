"""Compiler adapters.

Phase 3 implements compile-only invocation for C, C++, Objective-C, Swift, and
Rust. Linking, packaging, and signing are intentionally outside these adapters.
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
