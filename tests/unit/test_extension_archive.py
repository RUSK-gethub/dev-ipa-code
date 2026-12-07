from __future__ import annotations

import stat
import zipfile
from pathlib import Path

import pytest
from dsap.extensions import ExtensionInstallError, extract_extension_archive
from dsap.extensions import archive as archive_module
from dsap.extensions.manifest import MANIFEST_FILENAME

_MANIFEST = b'{"id": "example.hello"}'
_MAIN = b"def activate(context):\n    pass\n"


def _write_archive(
    path: Path,
    entries: list[tuple[str, bytes]],
    *,
    external_attrs: dict[str, int] | None = None,
) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries:
            info = zipfile.ZipInfo(name)
            info.external_attr = (external_attrs or {}).get(name, 0)
            archive.writestr(info, data)
    return path


def _flat_archive(path: Path) -> Path:
    return _write_archive(
        path,
        [(MANIFEST_FILENAME, _MANIFEST), ("main.py", _MAIN)],
    )


def test_archive_with_manifest_at_root_extracts(tmp_path: Path) -> None:
    archive = _flat_archive(tmp_path / "extension.zip")
    destination = tmp_path / "extracted"

    root = extract_extension_archive(archive, destination)

    assert root == destination
    assert (root / MANIFEST_FILENAME).read_bytes() == _MANIFEST
    assert (root / "main.py").read_bytes() == _MAIN


def test_archive_with_single_top_level_directory_extracts(tmp_path: Path) -> None:
    archive = _write_archive(
        tmp_path / "nested.zip",
        [
            ("example-hello/extension.json", _MANIFEST),
            ("example-hello/main.py", _MAIN),
            ("example-hello/assets/readme.txt", b"hello"),
            ("__MACOSX/._junk", b"junk"),
        ],
    )
    destination = tmp_path / "extracted"

    root = extract_extension_archive(archive, destination)

    assert root == destination / "example-hello"
    assert (root / "assets" / "readme.txt").read_bytes() == b"hello"
    assert not (destination / "__MACOSX").exists()


def test_archive_without_manifest_is_rejected(tmp_path: Path) -> None:
    archive = _write_archive(tmp_path / "bad.zip", [("readme.txt", b"hello")])

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "extension.json" in exc_info.value.message


def test_archive_with_two_top_level_directories_is_rejected(tmp_path: Path) -> None:
    archive = _write_archive(
        tmp_path / "ambiguous.zip",
        [
            ("one/extension.json", _MANIFEST),
            ("two/readme.txt", b"hello"),
        ],
    )

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "single top-level directory" in exc_info.value.message


@pytest.mark.parametrize(
    "name",
    [
        "../escape.py",
        "nested/../../escape.py",
        "/absolute.py",
        "C:/absolute.py",
        "main.py:stream",
        "dir\\file.py",
        "con.txt",
        "trailing.",
        "trailing ",
        "bad\x00name.py",
        "bad\nname.py",
        "a//b.py",
        "./main.py",
    ],
)
def test_unsafe_archive_paths_are_rejected(tmp_path: Path, name: str) -> None:
    archive = _write_archive(tmp_path / "unsafe.zip", [(name, b"payload")])

    with pytest.raises(ExtensionInstallError):
        extract_extension_archive(archive, tmp_path / "extracted")


def test_duplicate_archive_entries_are_rejected(tmp_path: Path) -> None:
    archive = _write_archive(
        tmp_path / "duplicate.zip",
        [("main.py", b"one"), ("main.py", b"two")],
    )

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "duplicate entry" in exc_info.value.message


def test_case_insensitive_duplicate_archive_entries_are_rejected(tmp_path: Path) -> None:
    archive = _write_archive(
        tmp_path / "case-duplicate.zip",
        [("main.py", b"one"), ("Main.py", b"two")],
    )

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "duplicate entry" in exc_info.value.message


def test_symlink_archive_entry_is_rejected(tmp_path: Path) -> None:
    link_name = "link.py"
    archive = _write_archive(
        tmp_path / "symlink.zip",
        [(link_name, b"target.py")],
        external_attrs={link_name: (stat.S_IFLNK | 0o777) << 16},
    )

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "symlink entry" in exc_info.value.message


def test_encrypted_archive_entry_is_rejected(tmp_path: Path) -> None:
    archive = _write_archive(
        tmp_path / "encrypted.zip",
        [("main.py", b"payload")],
    )
    # ZipFile resets flag_bits while writing, so mark the entry as encrypted in
    # both the local header and the central directory after creation.
    data = bytearray(archive.read_bytes())
    local = data.index(b"PK\x03\x04")
    data[local + 6 : local + 8] = b"\x01\x00"
    central = data.index(b"PK\x01\x02")
    data[central + 8 : central + 10] = b"\x01\x00"
    archive.write_bytes(data)

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "encrypted entry" in exc_info.value.message


def test_invalid_zip_is_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "broken.zip"
    archive.write_text("not a zip", encoding="utf-8")

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "Could not extract" in exc_info.value.message


def test_empty_archive_is_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "empty.zip"
    with zipfile.ZipFile(archive, "w"):
        pass

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "empty" in exc_info.value.message


def test_archive_file_size_budget_is_enforced(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(archive_module, "MAX_ARCHIVE_BYTES", 10)
    archive = _flat_archive(tmp_path / "large.zip")

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "archive is too large" in exc_info.value.message


def test_extracted_size_budget_is_enforced(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(archive_module, "MAX_EXTRACTED_BYTES", 5)
    archive = _write_archive(
        tmp_path / "bomb.zip",
        [("main.py", b"0123456789")],
    )

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "size limit" in exc_info.value.message


def test_entry_count_budget_is_enforced(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(archive_module, "MAX_ARCHIVE_ENTRIES", 1)
    archive = _write_archive(
        tmp_path / "many.zip",
        [("main.py", b"one"), ("helper.py", b"two")],
    )

    with pytest.raises(ExtensionInstallError) as exc_info:
        extract_extension_archive(archive, tmp_path / "extracted")

    assert "too many entries" in exc_info.value.message
