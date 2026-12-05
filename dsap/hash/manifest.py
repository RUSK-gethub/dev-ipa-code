"""Checksum manifest generation for release and build artifacts.

The manifest uses the widely supported ``DIGEST  FILE`` line format produced by
``sha1sum`` and ``sha256sum``.  A checksum confirms that file bytes match the
recorded digest; it does not prove where the file came from, who published it,
or whether an Apple code signature is valid.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dsap.core.errors import HashError
from dsap.hash.algorithms import DEFAULT_ALGORITHM, HashAlgorithm
from dsap.hash.core import FileHashes, ProgressCallback, hash_file, normalise_algorithms


@dataclass(frozen=True)
class ChecksumLine:
    """One digest entry in a checksum manifest."""

    path: Path
    algorithm: HashAlgorithm
    digest: str
    name: str

    def to_text(self) -> str:
        return f"{self.digest}  {self.name}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm.name,
            "digest": self.digest,
            "name": self.name,
            "path": str(self.path),
        }


@dataclass(frozen=True)
class ChecksumManifest:
    """An ordered collection of checksum lines."""

    lines: tuple[ChecksumLine, ...]

    def to_text(self) -> str:
        return "".join(f"{line.to_text()}\n" for line in self.lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": "digest  file",
            "line_count": len(self.lines),
            "lines": [line.to_dict() for line in self.lines],
        }


def _manifest_name(path: Path, base_dir: Path | None) -> str:
    if base_dir is None:
        return path.name
    try:
        relative = path.resolve().relative_to(base_dir.resolve())
    except ValueError as exc:
        raise HashError(
            f"File is outside the checksum base directory: {path}",
            hint=f"Base directory: {base_dir}",
        ) from exc
    name = relative.as_posix()
    if not name or name == ".":
        raise HashError(f"Could not derive a manifest name for {path}")
    return name


def _validate_base_dir(base_dir: Path | None) -> None:
    if base_dir is not None and not base_dir.is_dir():
        raise HashError(f"Checksum base directory not found: {base_dir}")


def manifest_from_hashes(
    results: Sequence[FileHashes],
    algorithms: Sequence[str] = (DEFAULT_ALGORITHM,),
    *,
    base_dir: Path | None = None,
) -> ChecksumManifest:
    """Build a manifest from already-computed file hashes.

    This avoids hashing large release artifacts twice when a caller (such as
    the CLI or a build report) already streamed them for display.
    """

    if not results:
        raise ValueError("at least one hash result is required")
    _validate_base_dir(base_dir)

    selected = normalise_algorithms(algorithms)
    lines: list[ChecksumLine] = []
    for result in results:
        missing = [algorithm.name for algorithm in selected if algorithm.name not in result.hashes]
        if missing:
            raise ValueError(
                f"Hash result for {result.path} is missing algorithm(s): {', '.join(missing)}"
            )
        name = _manifest_name(result.path, base_dir)
        for algorithm in selected:
            lines.append(
                ChecksumLine(
                    path=result.path,
                    algorithm=algorithm,
                    digest=result.hashes[algorithm.name],
                    name=name,
                )
            )

    return ChecksumManifest(tuple(lines))


def build_checksum_manifest(
    paths: Sequence[Path],
    algorithms: Sequence[str] = (DEFAULT_ALGORITHM,),
    *,
    base_dir: Path | None = None,
    chunk_size: int = 1024 * 1024,
    progress: ProgressCallback | None = None,
) -> ChecksumManifest:
    """Hash files and build a ``checksums.txt``-style manifest.

    Files are processed in the supplied order.  With ``base_dir``, names are
    relative to that directory so the manifest can travel with a release
    directory; without it, only the file name is recorded.  A file outside
    ``base_dir`` is rejected rather than silently written as ``..``.
    """

    if not paths:
        raise ValueError("at least one file is required")
    _validate_base_dir(base_dir)

    selected = normalise_algorithms(algorithms)
    algorithm_names = tuple(algorithm.name for algorithm in selected)
    results = [
        hash_file(
            Path(path),
            algorithm_names,
            chunk_size=chunk_size,
            progress=progress,
        )
        for path in paths
    ]
    return manifest_from_hashes(results, algorithm_names, base_dir=base_dir)


def write_checksum_manifest(
    output: Path,
    manifest: ChecksumManifest,
    *,
    newline: str = "\n",
) -> Path:
    """Write a manifest atomically and return the output path."""

    destination = Path(output)
    temporary: Path | None = None
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline=newline,
            dir=destination.parent,
            prefix=f".{destination.name}-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(manifest.to_text())
        os.replace(temporary, destination)
        temporary = None
        return destination
    except OSError as exc:
        raise HashError(
            f"Could not write checksum manifest {destination}: {exc}",
            hint="Check the output directory and file permissions.",
        ) from exc
    finally:
        if temporary is not None:
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)


def write_checksums(
    output: Path,
    paths: Sequence[Path],
    algorithms: Sequence[str] = (DEFAULT_ALGORITHM,),
    *,
    base_dir: Path | None = None,
    chunk_size: int = 1024 * 1024,
    progress: ProgressCallback | None = None,
    newline: str = "\n",
) -> ChecksumManifest:
    """Build and write a manifest in one call, returning the manifest."""

    manifest = build_checksum_manifest(
        paths,
        algorithms,
        base_dir=base_dir,
        chunk_size=chunk_size,
        progress=progress,
    )
    write_checksum_manifest(output, manifest, newline=newline)
    return manifest
