"""C++ compiler discovery adapter."""

from __future__ import annotations

from typing import ClassVar

from dsap.compilers.base import CompilerAdapter


class CppCompilerAdapter(CompilerAdapter):
    adapter_id: ClassVar[str] = "cpp"
    display_name: ClassVar[str] = "C++ compiler"
    languages: ClassVar[tuple[str, ...]] = ("cpp",)
    executable_names: ClassVar[tuple[str, ...]] = ("clang++", "g++", "cl")
    priority: ClassVar[str] = "high"

    def adapter_name(self) -> str:
        return self.adapter_id
