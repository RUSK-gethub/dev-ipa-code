"""Shared compiler invocation for the Clang-style C family adapters."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from dsap.compilers.base import (
    CompileContext,
    CompileInvocation,
    CompilerAdapter,
)
from dsap.compilers.toolchain import unique_directories
from dsap.core.errors import DsapError


class ClangCompilerAdapter(CompilerAdapter):
    """Compile C-family sources to objects with an Apple target triple."""

    language_flag: ClassVar[tuple[str, ...]] = ("-x", "c")
    standard_flags: ClassVar[tuple[str, ...]] = ()
    help_hint: ClassVar[str | None] = (
        "Install LLVM/Clang with Apple target support and supply an iPhoneOS SDK "
        "through SDKROOT. Linking remains a later phase."
    )

    def target_compatibility_issue(self) -> str | None:
        executable = self.executable_path
        if executable is None:
            return None
        name = executable.name.lower()
        if name.endswith(".exe"):
            name = name[:-4]
        if name == "clang-cl":
            return (
                "clang-cl uses the MSVC driver and cannot produce Apple iOS objects. "
                "Use the clang or clang++ driver instead."
            )
        if name in {"gcc", "g++"}:
            return (
                "GCC is not supported as an iOS cross compiler by this adapter. "
                "Install clang with Apple target support."
            )
        if name == "cl":
            return "MSVC cl.exe cannot target Apple iOS. Install clang with Apple target support."
        return None

    def _language_flags(self, source: Path) -> tuple[str, ...]:
        return self.language_flag

    def plan_invocation(self, context: CompileContext) -> CompileInvocation:
        executable = self.executable_path
        if executable is None:
            raise DsapError(
                f"{self.display_name} was not found on PATH.",
                hint=f"Looked for: {', '.join(self.executable_names)}",
            )
        sdk_path = context.sdk_path
        if sdk_path is None:
            raise DsapError("No iPhoneOS SDK directory is configured.")

        include_directories = unique_directories(context.include_directories)
        triple = context.resolved_target_triple()
        commands: list[tuple[str, ...]] = []
        outputs = context.object_paths(context.sources)

        for source, output in zip(context.sources, outputs, strict=True):
            command: list[str] = [
                str(executable),
                "-target",
                triple,
                "-isysroot",
                str(sdk_path),
                *self._language_flags(source),
            ]
            if self.standard_flags:
                command.extend(self.standard_flags)
            command.extend(("-c", str(source), "-o", str(output)))
            for directory in include_directories:
                command.extend(("-I", str(directory)))
            command.extend(context.optimise_flag())
            command.extend(context.options)
            commands.append(tuple(command))

        return CompileInvocation(commands=tuple(commands), output_files=outputs)
