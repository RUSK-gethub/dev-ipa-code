"""C++ compiler adapter."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from dsap.compilers.clang import ClangCompilerAdapter


class CppCompilerAdapter(ClangCompilerAdapter):
    adapter_id: ClassVar[str] = "cpp"
    display_name: ClassVar[str] = "C++ compiler"
    languages: ClassVar[tuple[str, ...]] = ("cpp",)
    executable_names: ClassVar[tuple[str, ...]] = ("clang++", "g++", "cl")
    priority: ClassVar[str] = "high"
    language_flag: ClassVar[tuple[str, ...]] = ("-x", "c++")
    standard_flags: ClassVar[tuple[str, ...]] = ("-std=c++20",)

    def _language_flags(self, source: Path) -> tuple[str, ...]:
        return ("-x", "c++")

    def adapter_name(self) -> str:
        return self.adapter_id
