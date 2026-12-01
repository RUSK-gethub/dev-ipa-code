"""Rust compiler discovery adapter."""

from __future__ import annotations

from typing import ClassVar

from dsap.compilers.base import CompilerAdapter


class RustCompilerAdapter(CompilerAdapter):
    adapter_id: ClassVar[str] = "rust"
    display_name: ClassVar[str] = "Rust compiler"
    languages: ClassVar[tuple[str, ...]] = ("rust",)
    executable_names: ClassVar[tuple[str, ...]] = ("rustc",)
    priority: ClassVar[str] = "medium"

    def adapter_name(self) -> str:
        return self.adapter_id
