from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from dsap.core.errors import HashError
from dsap.hash import (
    ChecksumManifest,
    FileHashes,
    build_checksum_manifest,
    hash_file,
    manifest_from_hashes,
    write_checksum_manifest,
    write_checksums,
)


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def test_build_checksum_manifest_uses_sha256_and_two_spaces(tmp_path: Path) -> None:
    first = tmp_path / "first.bin"
    second = tmp_path / "second.bin"
    first.write_bytes(b"first")
    second.write_bytes(b"second")

    manifest = build_checksum_manifest([first, second])

    assert manifest.to_text() == (
        f"{_sha256(b'first')}  first.bin\n{_sha256(b'second')}  second.bin\n"
    )
    assert [line.name for line in manifest.lines] == ["first.bin", "second.bin"]


def test_manifest_names_are_relative_to_optional_base_dir(tmp_path: Path) -> None:
    release = tmp_path / "release"
    artifact = release / "assets" / "MyApp.ipa"
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"ipa bytes")

    manifest = build_checksum_manifest([artifact], base_dir=release)

    assert manifest.lines[0].name == "assets/MyApp.ipa"
    assert manifest.lines[0].path == artifact


def test_manifest_rejects_files_outside_base_dir(tmp_path: Path) -> None:
    release = tmp_path / "release"
    release.mkdir()
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"outside")

    with pytest.raises(HashError, match="outside the checksum base directory"):
        build_checksum_manifest([outside], base_dir=release)


def test_manifest_rejects_missing_base_dir(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")

    with pytest.raises(HashError, match="base directory not found"):
        build_checksum_manifest([source], base_dir=tmp_path / "missing")


def test_manifest_from_hashes_uses_existing_digests(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    result = hash_file(source, ("sha256",))

    manifest = manifest_from_hashes([result], ("sha256",))

    assert manifest.lines[0].digest == result.hashes["sha256"]
    assert manifest.lines[0].name == "source.bin"


def test_manifest_from_hashes_rejects_missing_algorithm(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    result = FileHashes(
        path=source,
        size=6,
        hashes={"sha256": _sha256(b"source")},
        duration_seconds=0.0,
    )

    with pytest.raises(ValueError, match="missing algorithm"):
        manifest_from_hashes([result], ("sha1",))


def test_manifest_requires_at_least_one_file_or_result(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="at least one file"):
        build_checksum_manifest([])
    with pytest.raises(ValueError, match="at least one hash result"):
        manifest_from_hashes([])


def test_manifest_supports_multiple_algorithms_in_order(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")

    manifest = build_checksum_manifest([source], ("sha256", "sha1"))

    assert [line.algorithm.name for line in manifest.lines] == ["sha256", "sha1"]
    assert manifest.lines[0].digest == _sha256(b"source")


def test_manifest_to_dict_is_structured(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    manifest = build_checksum_manifest([source])

    payload = manifest.to_dict()

    assert payload["format"] == "digest  file"
    assert payload["line_count"] == 1
    assert payload["lines"][0]["algorithm"] == "sha256"
    assert payload["lines"][0]["digest"] == _sha256(b"source")
    assert payload["lines"][0]["name"] == "source.bin"


def test_write_checksum_manifest_writes_exact_text_and_creates_parents(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    manifest = build_checksum_manifest([source])
    output = tmp_path / "release" / "checksums.txt"

    written = write_checksum_manifest(output, manifest)

    assert written == output
    assert output.read_bytes() == manifest.to_text().encode("utf-8")
    assert [path.name for path in output.parent.iterdir()] == ["checksums.txt"]


def test_write_checksum_manifest_replaces_existing_file(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    manifest = build_checksum_manifest([source])
    output = tmp_path / "checksums.txt"
    output.write_text("old contents\n", encoding="utf-8")

    write_checksum_manifest(output, manifest)

    assert output.read_text(encoding="utf-8") == manifest.to_text()
    assert not list(tmp_path.glob(".checksums.txt-*.tmp"))


def test_write_checksums_builds_and_writes_in_one_call(tmp_path: Path) -> None:
    first = tmp_path / "first.bin"
    first.write_bytes(b"first")
    output = tmp_path / "checksums.txt"

    manifest = write_checksums(output, [first])

    assert output.read_text(encoding="utf-8") == f"{_sha256(b'first')}  first.bin\n"
    assert isinstance(manifest, ChecksumManifest)
