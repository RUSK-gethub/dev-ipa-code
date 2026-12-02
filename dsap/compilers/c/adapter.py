"""C compiler adapter."""

from __future__ import annotations

from typing import ClassVar

from dsap.compilers.clang import ClangCompilerAdapter


class CCompilerAdapter(ClangCompilerAdapter):
    adapter_id: ClassVar[str] = "c"
    display_name: ClassVar[str] = "C compiler"
    languages: ClassVar[tuple[str, ...]] = ("c",)
    executable_names: ClassVar[tuple[str, ...]] = ("clang", "gcc", "cl")
    priority: ClassVar[str] = "high"

    def adapter_name(self) -> str:
        return self.adapter_id
