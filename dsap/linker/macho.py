"""Minimal Mach-O header checks for linked iOS executables.

This is a structural sanity check, not a substitute for Apple's linker or a
device test.  It catches the common failure mode where a tool exits with zero
but does not produce an arm64 executable.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

_MACHO64_LITTLE_ENDIAN = 0xFEEDFACF
_CPU_TYPE_ARM64 = 0x0100000C
_MH_EXECUTE = 0x2
_HEADER_SIZE = 32


@dataclass(frozen=True)
class MachOInfo:
    magic: int
    cpu_type: int
    file_type: int


def read_macho_info(path: Path) -> MachOInfo | None:
    """Read the first Mach-O header fields, or return ``None`` if unreadable."""

    try:
        with path.open("rb") as handle:
            header = handle.read(_HEADER_SIZE)
    except OSError:
        return None
    if len(header) < _HEADER_SIZE:
        return None

    magic, cpu_type, _subtype, file_type, _ncmds, _sizeofcmds, _flags, _reserved = struct.unpack(
        "<IIIIIIII", header
    )
    return MachOInfo(magic=magic, cpu_type=cpu_type, file_type=file_type)


def is_arm64_executable(path: Path) -> bool:
    """Return True when *path* starts with an arm64 Mach-O executable header."""

    info = read_macho_info(path)
    return (
        info is not None
        and info.magic == _MACHO64_LITTLE_ENDIAN
        and info.cpu_type == _CPU_TYPE_ARM64
        and info.file_type == _MH_EXECUTE
    )
