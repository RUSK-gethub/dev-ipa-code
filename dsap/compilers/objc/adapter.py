"""Objective-C compiler discovery adapter."""

from __future__ import annotations

from typing import ClassVar

from dsap.compilers.base import CompilerAdapter


class ObjectiveCCompilerAdapter(CompilerAdapter):
    adapter_id: ClassVar[str] = "objc"
    display_name: ClassVar[str] = "Objective-C compiler"
    languages: ClassVar[tuple[str, ...]] = ("objc",)
    executable_names: ClassVar[tuple[str, ...]] = ("clang", "clang++")
    priority: ClassVar[str] = "high"

    def adapter_name(self) -> str:
        return self.adapter_id
