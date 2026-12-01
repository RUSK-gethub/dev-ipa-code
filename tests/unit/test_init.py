from __future__ import annotations

from pathlib import Path

from dsap.cli.main import main
from dsap.config import load_config


def test_init_creates_a_valid_project(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["init", "MyApp"]) == 0

    root = tmp_path / "MyApp"
    assert (root / "dsap.toml").is_file()
    assert (root / "Sources" / ".gitkeep").is_file()
    assert (root / "Resources" / ".gitkeep").is_file()
    assert (root / "README.md").is_file()
    assert (root / ".gitignore").is_file()

    config = load_config(root / "dsap.toml")
    assert config.project.name == "MyApp"
    assert config.project.bundle_id == "com.example.myapp"
    assert config.project.version == "0.1.0"


def test_init_accepts_custom_bundle_id(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["init", "MyApp", "--bundle-id", "com.acme.myapp"]) == 0

    config = load_config(tmp_path / "MyApp" / "dsap.toml")
    assert config.project.bundle_id == "com.acme.myapp"


def test_init_does_not_overwrite_existing_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "MyApp"
    target.mkdir()
    sentinel = target / "keep.txt"
    sentinel.write_text("do not overwrite", encoding="utf-8")

    assert main(["init", "MyApp"]) == 2

    assert sentinel.read_text(encoding="utf-8") == "do not overwrite"
    assert not (target / "dsap.toml").exists()


def test_init_allows_existing_empty_directory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "MyApp").mkdir()

    assert main(["init", "MyApp"]) == 0
    assert (tmp_path / "MyApp" / "dsap.toml").is_file()


def test_init_rejects_path_traversal_and_separators(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["init", ".."]) == 2
    assert main(["init", "../outside"]) == 2
    assert main(["init", "nested/MyApp"]) == 2
    assert not (tmp_path.parent / "outside").exists()


def test_init_rejects_invalid_bundle_id(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["init", "MyApp", "--bundle-id", "invalid"]) == 2
    assert not (tmp_path / "MyApp").exists()


def test_init_rejects_existing_file_target(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "MyApp").write_text("file", encoding="utf-8")

    assert main(["init", "MyApp"]) == 2
    assert (tmp_path / "MyApp").read_text(encoding="utf-8") == "file"
