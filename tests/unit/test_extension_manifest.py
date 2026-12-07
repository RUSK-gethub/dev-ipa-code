from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
from dsap.extensions import (
    ExtensionManifest,
    ExtensionManifestError,
    Permission,
    load_manifest,
    validate_extension_directory,
)

_VALID_MANIFEST: dict[str, object] = {
    "id": "example.hello",
    "name": "Example Hello",
    "version": "1.0.0",
    "author": "Test Author",
    "description": "Test extension",
    "main": "main.py",
    "api_version": 1,
    "license": "MIT",
    "permissions": [],
}


def _write_payload(root: Path, payload: dict[str, object]) -> Path:
    path = root / "extension.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _manifest_with(**updates: object) -> dict[str, object]:
    payload = dict(_VALID_MANIFEST)
    payload.update(updates)
    return payload


def test_valid_manifest_is_loaded_with_typed_permissions(extension_factory) -> None:
    root = extension_factory({"permissions": ["files", "build"]})

    manifest = load_manifest(root / "extension.json")

    assert isinstance(manifest, ExtensionManifest)
    assert manifest.id == "example.hello"
    assert manifest.api_version == 1
    assert manifest.permissions == (Permission.FILES, Permission.BUILD)
    assert manifest.to_dict()["permissions"] == ["files", "build"]


def test_numeric_api_version_string_is_accepted(extension_factory) -> None:
    root = extension_factory({"api_version": "1"})

    manifest = load_manifest(root / "extension.json")

    assert manifest.api_version == 1


def test_validate_extension_directory_resolves_main_and_relative_import_helper(
    extension_factory,
) -> None:
    root = extension_factory(
        {"main": "src/entry.py"},
        main="src/entry.py",
        files={"src/helper.py": "VALUE = 1\n"},
    )

    validated = validate_extension_directory(root)

    assert validated.root == root.resolve()
    assert validated.manifest.main == "src/entry.py"
    assert validated.main_path == (root / "src" / "entry.py").resolve()
    assert (root / "src" / "helper.py").is_file()


@pytest.mark.parametrize("field", sorted(set(_VALID_MANIFEST) - {"permissions"}))
def test_missing_required_fields_are_rejected(extension_factory, field: str) -> None:
    payload = dict(_VALID_MANIFEST)
    del payload[field]
    root = extension_factory(write_main=False)
    path = _write_payload(root, payload)

    with pytest.raises(ExtensionManifestError) as exc_info:
        load_manifest(path)

    assert str(path) in exc_info.value.message


@pytest.mark.parametrize(
    "updates",
    [
        {"unknown": "value"},
        {"id": "ab"},
        {"id": "Example.Hello"},
        {"id": "-example"},
        {"id": "example..hello"},
        {"version": "1.0"},
        {"version": "1.0.0.0"},
        {"api_version": 2},
        {"api_version": "2"},
        {"api_version": True},
        {"api_version": "one"},
        {"license": "MIT License"},
        {"permissions": ["files", "files"]},
        {"permissions": ["shell"]},
        {"permissions": "files"},
        {"name": "bad\x00name"},
        {"name": "bad\nname"},
        {"name": " "},
        {"author": "bad\x01author"},
        {"author": "bad\tauthor"},
        {"description": "bad\x1fdescription"},
        {"main": "bad\nmain.py"},
        {"main": "/absolute.py"},
        {"main": "../escape.py"},
        {"main": "src\\main.py"},
        {"main": "C:/main.py"},
        {"main": "main.py:stream"},
        {"main": "main.txt"},
        {"main": "./main.py"},
        {"main": "src//main.py"},
    ],
)
def test_invalid_manifests_are_rejected(extension_factory, updates: dict[str, object]) -> None:
    root = extension_factory()
    path = _write_payload(root, _manifest_with(**updates))

    with pytest.raises(ExtensionManifestError) as exc_info:
        load_manifest(path)

    assert str(path) in exc_info.value.message


def test_invalid_json_reports_the_manifest_path(extension_factory) -> None:
    root = extension_factory(manifest_text="{not json")

    with pytest.raises(ExtensionManifestError) as exc_info:
        load_manifest(root / "extension.json")

    assert "not valid JSON" in exc_info.value.message
    assert str(root / "extension.json") in exc_info.value.message


def test_non_object_manifest_is_rejected(extension_factory) -> None:
    root = extension_factory(manifest_text='["not", "an", "object"]')

    with pytest.raises(ExtensionManifestError):
        load_manifest(root / "extension.json")


def test_oversized_manifest_is_rejected(extension_factory) -> None:
    root = extension_factory(manifest_text="{" + " " * (66 * 1024) + "}")

    with pytest.raises(ExtensionManifestError) as exc_info:
        load_manifest(root / "extension.json")

    assert "too large" in exc_info.value.message


def test_missing_manifest_is_reported(extension_factory) -> None:
    root = extension_factory(write_manifest=False)

    with pytest.raises(ExtensionManifestError) as exc_info:
        validate_extension_directory(root)

    assert "was not found" in exc_info.value.message


def test_missing_entry_point_is_reported(extension_factory) -> None:
    root = extension_factory(write_main=False)

    with pytest.raises(ExtensionManifestError) as exc_info:
        validate_extension_directory(root)

    assert "does not exist" in exc_info.value.message


def test_manifest_symlink_is_rejected(extension_factory, tmp_path: Path) -> None:
    root = extension_factory()
    real = tmp_path / "real-extension.json"
    real.write_text(json.dumps(_VALID_MANIFEST), encoding="utf-8")
    link = root / "extension.json"
    link.unlink()
    try:
        link.symlink_to(real)
    except OSError as exc:
        pytest.skip(f"Creating a file symlink is not permitted here: {exc}")

    with pytest.raises(ExtensionManifestError) as exc_info:
        load_manifest(link)

    assert "symlink or junction" in exc_info.value.message


def test_entry_point_symlink_is_rejected(extension_factory, tmp_path: Path) -> None:
    root = extension_factory(write_main=False)
    outside = tmp_path / "outside.py"
    outside.write_text("def activate(context):\n    pass\n", encoding="utf-8")
    try:
        (root / "main.py").symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"Creating a file symlink is not permitted here: {exc}")

    with pytest.raises(ExtensionManifestError) as exc_info:
        validate_extension_directory(root)

    assert "symlink or junction" in exc_info.value.message


@pytest.mark.skipif(
    os.name != "nt",
    reason="Junctions are a Windows-specific reparse point",
)
def test_extension_directory_junction_is_rejected(extension_factory, tmp_path: Path) -> None:
    root = extension_factory()
    link = tmp_path / "linked-extension"
    result = subprocess.run(
        f'cmd /c mklink /J "{link}" "{root}"',
        shell=True,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip(f"Creating a junction is not permitted here: {result.stderr}")

    with pytest.raises(ExtensionManifestError) as exc_info:
        validate_extension_directory(link)

    assert "symlink or junction" in exc_info.value.message
