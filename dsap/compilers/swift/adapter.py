"""Swift compiler discovery adapter."""

from __future__ import annotations

from typing import ClassVar

from dsap.compilers.base import CompilerAdapter


class SwiftCompilerAdapter(CompilerAdapter):
    adapter_id: ClassVar[str] = "swift"
    display_name: ClassVar[str] = "Swift compiler"
    languages: ClassVar[tuple[str, ...]] = ("swift",)
    executable_names: ClassVar[tuple[str, ...]] = ("swiftc",)
    priority: ClassVar[str] = "high"

    def adapter_name(self) -> str:
        return self.adapter_id
