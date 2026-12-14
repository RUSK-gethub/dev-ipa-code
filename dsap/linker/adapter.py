"""Linker adapter interface and Apple linker-driver implementations."""

from __future__ import annotations

import shutil
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar

from dsap.core.errors import DsapError
from dsap.linker.macho import is_arm64_executable
from dsap.linker.models import (
    LinkContext,
    LinkInvocation,
    LinkResult,
)
from dsap.utils.process import CommandError, run_command


class LinkerAdapter(ABC):
    """Base interface for a linker driver.

    A driver such as clang or swiftc may invoke Apple's ``ld`` internally.  The
    adapter only claims that it can start a link attempt; it never claims that
    the resulting executable is signed, installable, or runnable.
    """

    adapter_id: ClassVar[str]
    display_name: ClassVar[str]
    languages: ClassVar[tuple[str, ...]]
    executable_names: ClassVar[tuple[str, ...]]
    help_hint: ClassVar[str | None] = None

    @property
    def executable_path(self) -> Path | None:
        for name in self.executable_names:
            found = shutil.which(name)
            if found:
                return Path(found)
        return None

    def detect(self) -> bool:
        return self.executable_path is not None

    def target_compatibility_issue(self) -> str | None:
        executable = self.executable_path
        if executable is None:
            return None
        name = executable.name.lower()
        if name.endswith(".exe"):
            name = name[:-4]
        if name in {"gcc", "g++", "cl", "clang-cl"}:
            return (
                f"{executable.name} is not an Apple linker driver. "
                "Use an Apple-compatible clang or swiftc toolchain."
            )
        return None

    def validate_environment(self, context: LinkContext) -> list[str]:
        issues: list[str] = []
        if self.executable_path is None:
            issues.append(
                f"{self.display_name} not found (looked for: {', '.join(self.executable_names)})"
            )

        compatibility = self.target_compatibility_issue()
        if compatibility is not None:
            issues.append(compatibility)

        if not context.objects:
            issues.append("No object files were selected for linking.")
        for path in context.objects:
            if not path.is_file():
                issues.append(f"Object file not found: {path}")
            elif path.stat().st_size <= 0:
                issues.append(f"Object file is empty: {path}")

        sdk_path = context.sdk_path
        if context.stub_mode:
            if not context.stub_libraries:
                issues.append("SDK-free stub mode was selected without TBD stub libraries.")
            for path in context.stub_libraries:
                if not path.is_file():
                    issues.append(f"TBD stub library not found: {path}")
        elif sdk_path is None:
            issues.append(
                "No iPhoneOS SDK directory was provided. Linking requires Apple-compatible "
                "tooling and an SDK."
            )
        elif not sdk_path.is_dir():
            issues.append(f"SDK directory not found: {sdk_path}")

        if not context.target_triple.startswith("arm64-apple-ios"):
            issues.append(f"Unsupported linker target triple: {context.target_triple}")

        if context.output_path.is_dir():
            issues.append(f"Link output path is a directory: {context.output_path}")

        return issues

    @abstractmethod
    def plan_invocation(self, context: LinkContext) -> LinkInvocation:
        """Prepare a linker command without running it."""

    def link(self, context: LinkContext) -> LinkResult:
        """Run the prepared linker command and verify the output structure."""

        issues = self.validate_environment(context)
        if issues:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=context.output_path,
                error="; ".join(issues),
            )

        try:
            invocation = self.plan_invocation(context)
        except DsapError as exc:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=context.output_path,
                error=exc.message,
            )
        except (OSError, ValueError) as exc:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=context.output_path,
                error=f"Could not prepare linker invocation: {exc}",
            )

        started = time.perf_counter()
        try:
            invocation.output_path.parent.mkdir(parents=True, exist_ok=True)
            invocation.output_path.unlink(missing_ok=True)
        except OSError as exc:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=invocation.output_path,
                error=f"Could not prepare linker output: {exc}",
            )

        try:
            process = run_command(
                invocation.command,
                timeout=context.timeout_seconds,
                cwd=context.project_root,
            )
        except CommandError as exc:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=invocation.output_path,
                commands=(invocation.command,),
                duration_seconds=time.perf_counter() - started,
                error=exc.message,
            )

        if process.returncode != 0:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=invocation.output_path,
                commands=(invocation.command,),
                stdout=process.stdout,
                stderr=process.stderr,
                returncode=process.returncode,
                duration_seconds=time.perf_counter() - started,
                error=f"{self.display_name} exited with code {process.returncode}.",
            )

        verification_error = self._verify_output(invocation.output_path)
        if verification_error is not None:
            return LinkResult(
                adapter_id=self.adapter_id,
                status="failed",
                output_path=invocation.output_path,
                commands=(invocation.command,),
                stdout=process.stdout,
                stderr=process.stderr,
                returncode=process.returncode,
                duration_seconds=time.perf_counter() - started,
                output_size=self._size(invocation.output_path),
                error=verification_error,
            )

        return LinkResult(
            adapter_id=self.adapter_id,
            status="ok",
            output_path=invocation.output_path,
            commands=(invocation.command,),
            stdout=process.stdout,
            stderr=process.stderr,
            returncode=process.returncode,
            duration_seconds=time.perf_counter() - started,
            output_size=self._size(invocation.output_path),
        )

    @staticmethod
    def _size(path: Path) -> int:
        try:
            return path.stat().st_size
        except OSError:
            return 0

    @staticmethod
    def _verify_output(path: Path) -> str | None:
        try:
            if not path.is_file():
                return f"Linker reported success but did not create {path}."
            if path.stat().st_size <= 0:
                return f"Linker created an empty output file: {path}"
        except OSError as exc:
            return f"Could not inspect linker output {path}: {exc}"
        if not is_arm64_executable(path):
            return (
                "Linker reported success but did not create a valid arm64 Mach-O "
                f"executable: {path}"
            )
        return None

    def get_version(self) -> str | None:
        executable = self.executable_path
        if executable is None:
            return None
        try:
            result = run_command((str(executable), "--version"), timeout=10.0)
        except CommandError:
            return None
        line = result.first_line
        return line[:240] if line else None


class _AppleLinkerAdapter(LinkerAdapter):
    sdk_flag: ClassVar[str]
    emit_flags: ClassVar[tuple[str, ...]] = ()

    def plan_invocation(self, context: LinkContext) -> LinkInvocation:
        executable = self.executable_path
        if executable is None:
            raise DsapError(
                f"{self.display_name} was not found on PATH.",
                hint=f"Looked for: {', '.join(self.executable_names)}",
            )
        sdk_path = context.sdk_path
        if sdk_path is None:
            raise DsapError(
                "No iPhoneOS SDK directory is configured.",
                hint="Set SDKROOT or install an Apple-compatible SDK.",
            )

        command: list[str] = [
            str(executable),
            "-target",
            context.target_triple,
            self.sdk_flag,
            str(sdk_path),
            *self.emit_flags,
            "-o",
            str(context.output_path),
        ]
        if context.configuration == "debug":
            command.append("-g")
        command.extend(str(path) for path in context.objects)
        for framework in context.frameworks:
            command.extend(("-framework", framework))
        for path in context.framework_search_paths:
            command.extend(("-F", str(path)))
        for path in context.library_search_paths:
            command.extend(("-L", str(path)))
        for library in context.libraries:
            command.append(f"-l{library}")

        return LinkInvocation(command=tuple(command), output_path=context.output_path)


class AppleClangLinkerAdapter(_AppleLinkerAdapter):
    """Link C, C++, and Objective-C objects through clang/clang++."""

    adapter_id: ClassVar[str] = "apple-clang"
    display_name: ClassVar[str] = "Apple clang linker driver"
    languages: ClassVar[tuple[str, ...]] = ("c", "cpp", "objc")
    executable_names: ClassVar[tuple[str, ...]] = ("clang++", "clang")
    sdk_flag: ClassVar[str] = "-isysroot"
    help_hint: ClassVar[str | None] = (
        "Install an Apple-compatible clang toolchain and an iPhoneOS SDK. "
        "A Windows clang installation alone does not provide Apple's linker."
    )


class SwiftLinkerAdapter(_AppleLinkerAdapter):
    """Link Swift modules and mixed objects through swiftc."""

    adapter_id: ClassVar[str] = "swift"
    display_name: ClassVar[str] = "Swift linker driver"
    languages: ClassVar[tuple[str, ...]] = ("swift",)
    executable_names: ClassVar[tuple[str, ...]] = ("swiftc",)
    sdk_flag: ClassVar[str] = "-sdk"
    emit_flags: ClassVar[tuple[str, ...]] = ("-emit-executable",)
    help_hint: ClassVar[str | None] = (
        "Install a Swift toolchain that includes Apple platform support and a "
        "compatible iPhoneOS SDK."
    )
