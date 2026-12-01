from __future__ import annotations

from pathlib import Path

from dsap.cli.main import main

CONFIG = """\
[project]
name = "CleanMe"
bundle_id = "com.example.cleanme"

[build]
output = "dist"
"""


def make_project(root: Path, config: str = CONFIG) -> None:
    (root / "dsap.toml").write_text(config, encoding="utf-8")
    (root / "dist" / "artifact.bin").parent.mkdir()
    (root / "dist" / "artifact.bin").write_bytes(b"artifact")
    (root / "build" / "object.o").parent.mkdir()
    (root / "build" / "object.o").write_bytes(b"object")


def test_clean_removes_dist_and_build(tmp_path: Path, monkeypatch) -> None:
    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["clean"]) == 0

    assert not (tmp_path / "dist").exists()
    assert not (tmp_path / "build").exists()


def test_clean_dry_run_preserves_output(tmp_path: Path, monkeypatch) -> None:
    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["clean", "--dry-run"]) == 0

    assert (tmp_path / "dist" / "artifact.bin").is_file()
    assert (tmp_path / "build" / "object.o").is_file()


def test_clean_requires_a_project(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["clean"]) == 2


def test_clean_rejects_output_traversal(tmp_path: Path, monkeypatch) -> None:
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep", encoding="utf-8")
    (project / "dsap.toml").write_text(
        """\
[project]
name = "Unsafe"
bundle_id = "com.example.unsafe"

[build]
output = "../outside"
""",
        encoding="utf-8",
    )
    monkeypatch.chdir(project)

    assert main(["clean"]) == 2
    assert (outside / "keep.txt").is_file()


def test_clean_refuses_to_remove_a_file(tmp_path: Path, monkeypatch) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "dsap.toml").write_text(CONFIG, encoding="utf-8")
    (project / "dist").write_text("not a directory", encoding="utf-8")
    monkeypatch.chdir(project)

    assert main(["clean"]) == 1
    assert (project / "dist").read_text(encoding="utf-8") == "not a directory"
