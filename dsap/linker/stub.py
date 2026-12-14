"""Linker adapter backed by LLVM's ``ld64.lld`` and generated TBD stubs."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import ClassVar

from dsap.core.errors import DsapError
from dsap.linker.adapter import LinkerAdapter
from dsap.linker.models import LinkContext, LinkInvocation
from dsap.sdk.llvm import detect_llvm_toolchain

_C_FAMILY = frozenset({"c", "cpp", "objc"})


class StubLinkerAdapter(LinkerAdapter):
    """Link C-family objects against dev-ipa-code's generated TBD stubs.

    This adapter is only selected when no iPhoneOS SDK is available and the
    build toolchain selected SDK-free stub mode.  It produces an unsigned
    arm64 Mach-O executable; signing and device installation are not performed.
    """

    adapter_id: ClassVar[str] = "lld-stub"
    display_name: ClassVar[str] = "LLVM ld64.lld (TBD stubs)"
    languages: ClassVar[tuple[str, ...]] = ("c", "cpp", "objc")
    executable_names: ClassVar[tuple[str, ...]] = ("ld64.lld", "ld64")
    help_hint: ClassVar[str | None] = (
        "Install LLVM for Windows (winget install LLVM.LLVM). The linker must be "
        "ld64.lld so that the generated TBD stubs can be used."
    )

    @property
    def executable_path(self) -> Path | None:
        for name in self.executable_names:
            found = shutil.which(name)
            if found:
                return Path(found)
        return detect_llvm_toolchain().ld64_lld

    def target_compatibility_issue(self) -> str | None:
        return None

    def plan_invocation(self, context: LinkContext) -> LinkInvocation:
        executable = self.executable_path
        if executable is None:
            raise DsapError(
                "ld64.lld was not found.",
                hint="Install LLVM for Windows and ensure its bin directory is on PATH.",
            )
        if not context.objects:
            raise DsapError("No object files were selected for linking.")
        if not context.stub_libraries:
            raise DsapError(
                "No TBD stub libraries were generated for stub-mode linking.",
                hint="Re-run the build so build/toolchain/stubs is regenerated.",
            )

        version = context.target
        command: list[str] = [
            str(executable),
            "-arch",
            "arm64",
            "-platform_version",
            "ios",
            version,
            version,
            "-e",
            context.stub_entry_symbol,
            "-o",
            str(context.output_path),
        ]
        if context.configuration == "debug":
            command.append("-g")
        command.extend(str(path) for path in context.objects)
        command.extend(str(path) for path in context.stub_libraries)
        for path in context.library_search_paths:
            command.extend(("-L", str(path)))
        for library in context.libraries:
            command.append(f"-l{library}")

        return LinkInvocation(command=tuple(command), output_path=context.output_path)


__all__ = ["StubLinkerAdapter"]
