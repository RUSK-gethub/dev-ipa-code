"""LLVM tool discovery for the SDK-free iOS build path.

The SDK-free path needs two executables that LLVM for Windows provides:

* ``clang`` to compile Objective-C (or C/C++) for ``arm64-apple-ios``.
* ``ld64.lld`` to link the resulting Mach-O executable against generated TBD
  stub libraries.

Discovery looks at ``PATH`` first and then at the conventional LLVM install
directories, including the location used by ``winget install LLVM.LLVM``.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LlvmToolchain:
    """Paths to the LLVM tools used by the SDK-free build path."""

    clang: Path | None
    clangxx: Path | None
    ld64_lld: Path | None
    source: str

    @property
    def compile_available(self) -> bool:
        return self.clang is not None or self.clangxx is not None

    @property
    def usable(self) -> bool:
        """Return True when both compilation and linking are possible."""

        return self.compile_available and self.ld64_lld is not None

    @property
    def detail(self) -> str:
        if self.usable:
            return (
                f"clang at {self.clang or self.clangxx}; "
                f"ld64.lld at {self.ld64_lld} (discovered via {self.source})"
            )
        missing: list[str] = []
        if not self.compile_available:
            missing.append("clang")
        if self.ld64_lld is None:
            missing.append("ld64.lld")
        return "LLVM tools not found: " + ", ".join(missing)

    def to_dict(self) -> dict[str, object]:
        return {
            "usable": self.usable,
            "clang": str(self.clang) if self.clang is not None else None,
            "clangxx": str(self.clangxx) if self.clangxx is not None else None,
            "ld64_lld": str(self.ld64_lld) if self.ld64_lld is not None else None,
            "source": self.source,
            "detail": self.detail,
        }


def _candidate_directories() -> list[tuple[str, Path]]:
    directories: list[tuple[str, Path]] = []
    for variable in ("DSAP_LLVM_BIN", "LLVM_BIN", "LLVM_HOME", "LLVM_PATH"):
        value = os.environ.get(variable)
        if not value:
            continue
        path = Path(value)
        directories.append((variable, path / "bin" if variable == "LLVM_HOME" else path))

    program_files = os.environ.get("PROGRAMFILES")
    if program_files:
        directories.append(("ProgramFiles", Path(program_files) / "LLVM" / "bin"))
    directories.append(("default", Path("C:/Program Files/LLVM/bin")))

    seen: set[str] = set()
    unique: list[tuple[str, Path]] = []
    for source, path in directories:
        try:
            key = str(path.resolve()).casefold()
        except OSError:
            key = str(path).casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append((source, path))
    return unique


def _find_tool(names: tuple[str, ...]) -> tuple[Path | None, str | None]:
    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found), "PATH"
    for source, directory in _candidate_directories():
        try:
            if not directory.is_dir():
                continue
        except OSError:
            continue
        for name in names:
            for candidate in (directory / name, directory / f"{name}.exe"):
                try:
                    if candidate.is_file():
                        return candidate, source
                except OSError:
                    continue
    return None, None


def detect_llvm_toolchain() -> LlvmToolchain:
    """Locate clang, clang++, and ld64.lld on PATH or in a known LLVM install."""

    clang, clang_source = _find_tool(("clang",))
    clangxx, clangxx_source = _find_tool(("clang++",))
    ld64_lld, lld_source = _find_tool(("ld64.lld", "ld64"))
    source = clang_source or clangxx_source or lld_source or "not found"
    return LlvmToolchain(
        clang=clang,
        clangxx=clangxx,
        ld64_lld=ld64_lld,
        source=source,
    )


__all__ = ["LlvmToolchain", "detect_llvm_toolchain"]
