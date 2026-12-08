from __future__ import annotations

import hashlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str) -> ModuleType:
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


checksums = _load_script("generate_release_checksums")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def test_generate_writes_sha256_manifest_with_relative_names(tmp_path: Path, capsys) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    wheel = dist / "demo-1.0-py3-none-any.whl"
    sdist = dist / "demo-1.0.tar.gz"
    wheel.write_bytes(b"wheel")
    sdist.write_bytes(b"sdist")
    output = dist / "checksums.txt"

    assert checksums.main([str(dist), "--output", str(output)]) == 0

    assert output.read_text(encoding="utf-8") == (
        f"{_sha256(b'wheel')}  demo-1.0-py3-none-any.whl\n{_sha256(b'sdist')}  demo-1.0.tar.gz\n"
    )
    assert "[OK] Wrote 2 checksum entries" in capsys.readouterr().out


def test_generate_defaults_to_dist_and_excludes_manifest(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    dist = tmp_path / "dist"
    dist.mkdir()
    artifact = dist / "artifact.whl"
    artifact.write_bytes(b"artifact")
    output = dist / "checksums.txt"

    assert checksums.main([]) == 0
    first = output.read_text(encoding="utf-8")
    assert "artifact.whl" in first
    assert "checksums.txt" not in first

    assert checksums.main([]) == 0
    assert output.read_text(encoding="utf-8") == first
    capsys.readouterr()


def test_generate_supports_sha1_and_verification(tmp_path: Path) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"artifact")
    output = tmp_path / "checksums.txt"

    assert checksums.main([str(artifact), "--output", str(output), "--algorithm", "sha1"]) == 0
    digest, name = output.read_text(encoding="utf-8").split()
    assert len(digest) == 40
    assert name == "artifact.bin"
    assert checksums.main(["--verify", "--output", str(output), "--algorithm", "sha1"]) == 0


def test_generate_rejects_missing_artifact(tmp_path: Path, capsys) -> None:
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(tmp_path / "missing.whl"), "--output", str(output)]) == 1
    assert "Release artifact not found" in capsys.readouterr().err


def test_generate_rejects_empty_directory(tmp_path: Path, capsys) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(empty), "--output", str(output)]) == 1
    assert "No release artifacts were found" in capsys.readouterr().err


def test_generate_rejects_artifact_outside_base_dir(tmp_path: Path, capsys) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"artifact")
    base = tmp_path / "dist"
    base.mkdir()
    output = base / "checksums.txt"

    assert checksums.main([str(artifact), "--output", str(output), "--base-dir", str(base)]) == 1
    assert "outside the checksum base directory" in capsys.readouterr().err


def test_verify_detects_changed_artifact(tmp_path: Path, capsys) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"before")
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(artifact), "--output", str(output)]) == 0

    artifact.write_bytes(b"after")
    assert checksums.main(["--verify", "--output", str(output)]) == 1
    assert "checksum entr" in capsys.readouterr().err


def test_verify_detects_missing_artifact(tmp_path: Path, capsys) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"artifact")
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(artifact), "--output", str(output)]) == 0

    artifact.unlink()
    assert checksums.main(["--verify", "--output", str(output)]) == 1
    assert "File not found" in capsys.readouterr().err


def test_verify_rejects_path_traversal(tmp_path: Path, capsys) -> None:
    base = tmp_path / "release"
    base.mkdir()
    manifest = base / "checksums.txt"
    manifest.write_text(f"{'0' * 64}  ../outside.bin\n", encoding="utf-8")

    assert checksums.main(["--verify", "--output", str(manifest)]) == 1
    assert "unsafe path" in capsys.readouterr().err


def test_verify_rejects_absolute_path(tmp_path: Path, capsys) -> None:
    base = tmp_path / "release"
    base.mkdir()
    manifest = base / "checksums.txt"
    outside = tmp_path / "outside.bin"
    manifest.write_text(f"{'0' * 64}  {outside}\n", encoding="utf-8")

    assert checksums.main(["--verify", "--output", str(manifest)]) == 1
    assert "unsafe path" in capsys.readouterr().err


def test_verify_rejects_malformed_manifest(tmp_path: Path, capsys) -> None:
    manifest = tmp_path / "checksums.txt"
    manifest.write_text("not-a-checksum-line\n", encoding="utf-8")

    assert checksums.main(["--verify", "--output", str(manifest)]) == 1
    assert "Malformed checksum manifest" in capsys.readouterr().err


def test_verify_rejects_non_utf8_manifest(tmp_path: Path, capsys) -> None:
    manifest = tmp_path / "checksums.txt"
    manifest.write_bytes(b"\xff\xfe\x00")

    assert checksums.main(["--verify", "--output", str(manifest)]) == 1
    assert "UTF-8" in capsys.readouterr().err


def test_generate_requires_base_dir_across_drives(tmp_path: Path, monkeypatch, capsys) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"artifact")
    output = tmp_path / "checksums.txt"
    monkeypatch.setattr(checksums, "common_base_dir", lambda artifacts: None)

    assert checksums.main([str(artifact), "--output", str(output)]) == 1
    assert "common directory" in capsys.readouterr().err


def test_verify_accepts_base_directory(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    artifact = dist / "artifact.bin"
    artifact.write_bytes(b"artifact")
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(dist), "--output", str(output)]) == 0

    assert checksums.main([str(dist), "--verify", "--output", str(output)]) == 0


def test_verify_rejects_multiple_paths(tmp_path: Path, capsys) -> None:
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(tmp_path), str(tmp_path), "--verify", "--output", str(output)]) == 1
    assert "at most one path" in capsys.readouterr().err


def test_verify_rejects_file_path(tmp_path: Path, capsys) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"artifact")
    output = tmp_path / "checksums.txt"
    assert checksums.main([str(artifact), "--verify", "--output", str(output)]) == 1
    assert "directory path" in capsys.readouterr().err
