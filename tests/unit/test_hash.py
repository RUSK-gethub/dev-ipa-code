from __future__ import annotations

from pathlib import Path

import pytest
from dsap.core.errors import HashError, InvalidHashValueError, UsageError
from dsap.hash import (
    get_algorithm,
    hash_file,
    hash_files,
    normalise_expected_hash,
    verify_file,
)

EMPTY_SHA1 = "da39a3ee5e6b4b0d3255bfef95601890afd80709"
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA1 = "a9993e364706816aba3e25717850c26c9cd0d89d"
ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_empty_file_known_vectors(tmp_path: Path) -> None:
    path = tmp_path / "empty.bin"
    path.write_bytes(b"")

    result = hash_file(path, ("sha1", "sha256"))

    assert result.size == 0
    assert result.hashes["sha1"] == EMPTY_SHA1
    assert result.hashes["sha256"] == EMPTY_SHA256


def test_abc_known_vectors_with_tiny_chunks(tmp_path: Path) -> None:
    path = tmp_path / "abc.bin"
    path.write_bytes(b"abc")

    result = hash_file(path, ("sha1", "sha256"), chunk_size=1)

    assert result.hashes["sha1"] == ABC_SHA1
    assert result.hashes["sha256"] == ABC_SHA256


def test_large_file_streams_all_bytes(tmp_path: Path) -> None:
    path = tmp_path / "large.bin"
    payload = b"0123456789abcdef" * (1024 * 128)
    path.write_bytes(payload)
    seen: list[tuple[int, int]] = []

    def progress(_path: Path, done: int, total: int) -> None:
        seen.append((done, total))

    result = hash_file(path, ("sha256",), chunk_size=1024, progress=progress)

    import hashlib

    assert result.size == len(payload)
    assert result.hashes["sha256"] == hashlib.sha256(payload).hexdigest()
    assert len(seen) == len(payload) // 1024
    assert all(total == len(payload) for _, total in seen)
    assert seen[-1] == (len(payload), len(payload))


def test_hash_files_returns_one_result_per_file(tmp_path: Path) -> None:
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")

    results = hash_files([first, second], ("sha256",))

    assert [result.path for result in results] == [first, second]
    assert all(len(result.hashes["sha256"]) == 64 for result in results)


def test_verify_is_case_insensitive_and_accepts_0x(tmp_path: Path) -> None:
    path = tmp_path / "abc.bin"
    path.write_bytes(b"abc")

    result = verify_file(path, "sha256", "0x" + ABC_SHA256.upper())

    assert result.matches is True
    assert result.expected == ABC_SHA256
    assert result.actual == ABC_SHA256


def test_verify_mismatch(tmp_path: Path) -> None:
    path = tmp_path / "abc.bin"
    path.write_bytes(b"abc")

    result = verify_file(path, "sha1", EMPTY_SHA1)

    assert result.matches is False


@pytest.mark.parametrize(
    "value",
    [
        "",
        "abc",
        "g" * 64,
        "0" * 63,
        "0" * 65,
    ],
)
def test_invalid_expected_hash_is_rejected(value: str) -> None:
    algorithm = get_algorithm("sha256")
    with pytest.raises(InvalidHashValueError):
        normalise_expected_hash(value, algorithm)


def test_unknown_algorithm_is_rejected() -> None:
    with pytest.raises(UsageError):
        get_algorithm("md5")


def test_missing_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(HashError):
        hash_file(tmp_path / "missing.bin")


def test_directory_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(HashError):
        hash_file(tmp_path)


def test_empty_algorithm_list_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "file.bin"
    path.write_bytes(b"x")
    with pytest.raises(ValueError):
        hash_file(path, ())


def test_invalid_chunk_size_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "file.bin"
    path.write_bytes(b"x")
    with pytest.raises(ValueError):
        hash_file(path, ("sha256",), chunk_size=0)
