"""Rust compiler adapter.

A Rust crate has one root file (``main.rs`` or ``lib.rs``); other ``.rs`` files
are modules pulled in by that root. When no conventional root exists, each
selected ``.rs`` file is treated as an independent crate root.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import ClassVar

from dsap.compilers.base import (
    CompileContext,
    CompileInvocation,
    CompilerAdapter,
)
from dsap.compilers.toolchain import (
    RUST_IOS_TARGET,
    object_relative_path,
    sanitize_identifier,
)
from dsap.core.errors import DsapError

_CRATE_ROOT_NAMES = frozenset({"main.rs", "lib.rs"})


class RustCompilerAdapter(CompilerAdapter):
    adapter_id: ClassVar[str] = "rust"
    display_name: ClassVar[str] = "Rust compiler"
    languages: ClassVar[tuple[str, ...]] = ("rust",)
    executable_names: ClassVar[tuple[str, ...]] = ("rustc",)
    priority: ClassVar[str] = "medium"
    help_hint: ClassVar[str | None] = (
        "Install the iOS standard library for Rust with "
        "'rustup target add aarch64-apple-ios', then retry. Rust executable "
        "linking is not implemented yet; only object compilation is supported."
    )

    def adapter_name(self) -> str:
        return self.adapter_id

    def _crate_roots(self, sources: tuple[Path, ...]) -> tuple[Path, ...]:
        roots = tuple(source for source in sources if source.name.lower() in _CRATE_ROOT_NAMES)
        return roots or tuple(sources)

    def _crate_names(self, roots: tuple[Path, ...], context: CompileContext) -> tuple[str, ...]:
        names: list[str] = []
        counts: Counter[str] = Counter()
        for root in roots:
            relative = object_relative_path(root, context.project_root).with_suffix("")
            stem = "_".join(relative.parts)
            name = sanitize_identifier(stem, fallback="app")
            counts[name] += 1
            if counts[name] > 1:
                name = f"{name}_{counts[name]}"
            names.append(name)
        return tuple(names)

    def plan_invocation(self, context: CompileContext) -> CompileInvocation:
        executable = self.executable_path
        if executable is None:
            raise DsapError(
                "rustc was not found on PATH.",
                hint="Install a Rust toolchain and make sure rustc is on PATH.",
            )

        rust_sources = tuple(source for source in context.sources if source.suffix.lower() == ".rs")
        if not rust_sources:
            raise DsapError("No Rust source files were selected for compilation.")

        roots = self._crate_roots(rust_sources)
        crate_names = self._crate_names(roots, context)
        commands: list[tuple[str, ...]] = []
        outputs = context.object_paths(roots)

        for root, crate_name, output in zip(roots, crate_names, outputs, strict=True):
            crate_type = "lib" if root.name.lower() == "lib.rs" else "bin"
            command: list[str] = [
                str(executable),
                "--edition",
                "2021",
                "--crate-name",
                crate_name,
                "--crate-type",
                crate_type,
                "--target",
                RUST_IOS_TARGET,
                "--emit=obj",
                "-C",
                "codegen-units=1",
                "-o",
                str(output),
            ]
            if context.configuration == "debug":
                command.extend(("-C", "opt-level=0", "-C", "debuginfo=2"))
            else:
                command.extend(("-C", "opt-level=3"))
            command.extend(context.options)
            command.append(str(root))
            commands.append(tuple(command))

        return CompileInvocation(commands=tuple(commands), output_files=outputs)
