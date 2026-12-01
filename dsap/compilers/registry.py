"""Compiler adapter registry.

Adapters are intentionally registered explicitly in v0.1.  A future extension
system can add adapters through a reviewed entry point.
"""

from __future__ import annotations

from dsap.compilers.base import CompilerAdapter
from dsap.compilers.c import CCompilerAdapter
from dsap.compilers.cpp import CppCompilerAdapter
from dsap.compilers.objc import ObjectiveCCompilerAdapter
from dsap.compilers.rust import RustCompilerAdapter
from dsap.compilers.swift import SwiftCompilerAdapter

_ADAPTER_TYPES: tuple[type[CompilerAdapter], ...] = (
    CCompilerAdapter,
    CppCompilerAdapter,
    ObjectiveCCompilerAdapter,
    SwiftCompilerAdapter,
    RustCompilerAdapter,
)


def get_adapters() -> tuple[CompilerAdapter, ...]:
    return tuple(adapter_type() for adapter_type in _ADAPTER_TYPES)


def get_adapter(adapter_id: str) -> CompilerAdapter | None:
    for adapter in get_adapters():
        if adapter.adapter_id == adapter_id:
            return adapter
    return None
