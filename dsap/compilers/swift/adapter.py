"""Swift compiler adapter.

Swift is compiled as one module invocation. A single source can use ``-o``;
multiple sources use Swift's ``-output-file-map`` so object paths remain stable
and are verified after the process exits.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar

from dsap.compilers.base import (
    CompileContext,
    CompileInvocation,
    CompilerAdapter,
)
from dsap.compilers.toolchain import sanitize_identifier, unique_directories
from dsap.core.errors import DsapError


class SwiftCompilerAdapter(CompilerAdapter):
    adapter_id: ClassVar[str] = "swift"
    display_name: ClassVar[str] = "Swift compiler"
    languages: ClassVar[tuple[str, ...]] = ("swift",)
    executable_names: ClassVar[tuple[str, ...]] = ("swiftc",)
    priority: ClassVar[str] = "high"
    help_hint: ClassVar[str | None] = (
        "Install a Swift toolchain that can target Apple platforms and configure "
        "SDKROOT to a compatible iPhoneOS SDK. Windows Swift toolchains do not "
        "include Apple's SDK or linker."
    )

    def adapter_name(self) -> str:
        return self.adapter_id

    def plan_invocation(self, context: CompileContext) -> CompileInvocation:
        executable = self.executable_path
        if executable is None:
            raise DsapError(
                "swiftc was not found on PATH.",
                hint="Install a Swift toolchain and make sure swiftc is on PATH.",
            )
        sdk_path = context.sdk_path
        if sdk_path is None:
            raise DsapError("No iPhoneOS SDK directory is configured.")

        identifiers = [source for source in context.sources if source.suffix.lower() == ".swift"]
        if not identifiers:
            raise DsapError("No Swift source files were selected for compilation.")

        outputs = context.object_paths(tuple(identifiers))
        module_name = sanitize_identifier(context.project_name)
        command: list[str] = [
            str(executable),
            "-target",
            context.resolved_target_triple(),
            "-sdk",
            str(sdk_path),
            "-module-name",
            module_name,
        ]
        if context.configuration == "debug":
            command.extend(("-Onone", "-g"))
        else:
            command.append("-O")

        for directory in unique_directories(context.include_directories):
            command.extend(("-I", str(directory)))
        command.extend(context.options)
        command.append("-c")

        files_to_write: list[tuple[Path, str]] = []
        if len(identifiers) == 1:
            command.extend((str(identifiers[0]), "-o", str(outputs[0])))
        else:
            output_map = context.output_directory / "swift-output-file-map.json"
            payload = {
                str(source): {"object": str(output)}
                for source, output in zip(identifiers, outputs, strict=True)
            }
            files_to_write.append(
                (output_map, json.dumps(payload, indent=2, sort_keys=True) + "\n")
            )
            command.extend(("-output-file-map", str(output_map)))
            command.extend(str(source) for source in identifiers)

        return CompileInvocation(
            commands=(tuple(command),),
            output_files=outputs,
            files_to_write=tuple(files_to_write),
        )
