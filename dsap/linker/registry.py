"""Linker adapter registry and language-based selection."""

from __future__ import annotations

from collections.abc import Sequence

from dsap.linker.adapter import (
    AppleClangLinkerAdapter,
    LinkerAdapter,
    SwiftLinkerAdapter,
)

_LINKER_TYPES: tuple[type[LinkerAdapter], ...] = (
    SwiftLinkerAdapter,
    AppleClangLinkerAdapter,
)

_C_FAMILY = frozenset({"c", "cpp", "objc"})


def get_linker_adapters() -> tuple[LinkerAdapter, ...]:
    return tuple(adapter_type() for adapter_type in _LINKER_TYPES)


def get_linker_adapter(adapter_id: str) -> LinkerAdapter | None:
    for adapter in get_linker_adapters():
        if adapter.adapter_id == adapter_id:
            return adapter
    return None


def select_linker_adapter(
    languages: Sequence[str],
    adapters: Sequence[LinkerAdapter] | None = None,
) -> LinkerAdapter | None:
    """Select a linker driver for the supplied object languages.

    Rust object linking is not implemented.  Returning ``None`` keeps the build
    from claiming that a Rust binary was produced.
    """

    selected = set(languages)
    if not selected or "rust" in selected:
        return None
    available = tuple(adapters) if adapters is not None else get_linker_adapters()
    if "swift" in selected:
        for adapter in available:
            if adapter.adapter_id == "swift":
                return adapter
        return None
    if selected & _C_FAMILY:
        for adapter in available:
            if adapter.adapter_id == "apple-clang":
                return adapter
        for adapter in available:
            if selected & set(adapter.languages):
                return adapter
    return None
