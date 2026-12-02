"""Objective-C compiler adapter."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from dsap.compilers.clang import ClangCompilerAdapter


class ObjectiveCCompilerAdapter(ClangCompilerAdapter):
    adapter_id: ClassVar[str] = "objc"
    display_name: ClassVar[str] = "Objective-C compiler"
    languages: ClassVar[tuple[str, ...]] = ("objc",)
    executable_names: ClassVar[tuple[str, ...]] = ("clang", "clang++")
    priority: ClassVar[str] = "high"

    def _language_flags(self, source: Path) -> tuple[str, ...]:
        if source.suffix.lower() == ".mm":
            return ("-x", "objective-c++")
        return ("-x", "objective-c")

    def adapter_name(self) -> str:
        return self.adapter_id
