from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import pytest
from dsap.cli import main as cli_main
from dsap.update import (
    CHECKSUMS_ASSET_NAME,
    PORTABLE_ASSET_NAME,
    SETUP_ASSET_NAME,
    InvalidVersionError,
    ReleaseInfo,
    UpdateApplyError,
    UpdateCheck,
    UpdateError,
    UpdateVerificationError,
    apply_portable_update,
    compare_versions,
    download_file,
    expected_sha256,
    extract_portable,
    fetch_json,
    is_newer,
    parse_checksums,
    parse_release,
    parse_version,
    verify_sha256,
)
from dsap.update import apply as apply_module
from dsap.update.releases import check_for_update


class FakeHeaders(dict):
    def get(self, key, default=None):  # noqa: A003 - mimics HTTPMessage
        return super().get(key, default)


class FakeResponse:
    def __init__(self, data: bytes, *, content_length: bool = True) -> None:
        self._data = data
        self._offset = 0
        self.headers = FakeHeaders()
        if content_length:
            self.headers["Content-Length"] = str(len(data))

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            chunk = self._data[self._offset :]
            self._offset = len(self._data)
            return chunk
        chunk = self._data[self._offset : self._offset + size]
        self._offset += len(chunk)
        return chunk

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None


def fake_opener_for(mapping: dict[str, bytes]):
    requested: list[str] = []

    def opener(request, *, timeout=15.0):
        del timeout
        url = getattr(request, "full_url", request)
        requested.append(url)
        if url not in mapping:
            raise UpdateError(f"unexpected URL: {url}")
        return FakeResponse(mapping[url])

    return opener, requested


@pytest.mark.parametrize(
    ("candidate", "current", "expected"),
    [
        ("0.15.0", "0.14.0", True),
        ("v0.14.1", "0.14.0", True),
        ("1.0", "0.99.99", True),
        ("0.14.0", "0.14.0", False),
        ("0.13.9", "0.14.0", False),
        ("0.14.0", "0.14.0-beta.1", True),
        ("0.14.0-beta.2", "0.14.0-beta.1", True),
        ("0.14.0-beta.1", "0.14.0", False),
        ("0.14.0-alpha.1", "0.14.0-alpha.2", False),
    ],
)
def test_is_newer_compares_semver_values(candidate: str, current: str, expected: bool) -> None:
    assert is_newer(candidate, current) is expected


def test_compare_versions_orders_prerelease_identifiers() -> None:
    assert compare_versions("1.0.0-alpha", "1.0.0-alpha.1") == -1
    assert compare_versions("1.0.0-beta.2", "1.0.0-beta.11") == -1
    assert compare_versions("1.0.0-rc.1", "1.0.0") == -1
    assert compare_versions("v2.0.0", "2.0.0") == 0
    assert str(parse_version("v1.2.3-rc.1")) == "1.2.3-rc.1"


@pytest.mark.parametrize("value", ["", "abc", "1.2.3.4", None, 123, "1..2"])
def test_parse_version_rejects_invalid_values(value: object) -> None:
    with pytest.raises(InvalidVersionError):
        parse_version(value)


def _release_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "tag_name": "v0.15.0",
        "name": "v0.15.0",
        "html_url": "https://github.com/RUSK-gethub/dev-ipa-code/releases/tag/v0.15.0",
        "published_at": "2026-12-18T00:00:00Z",
        "body": "notes",
        "draft": False,
        "prerelease": False,
        "assets": [
            {
                "name": SETUP_ASSET_NAME,
                "browser_download_url": "https://example.invalid/setup.exe",
                "size": 100,
            },
            {
                "name": PORTABLE_ASSET_NAME,
                "browser_download_url": "https://example.invalid/portable.zip",
                "size": 50,
            },
            {
                "name": CHECKSUMS_ASSET_NAME,
                "browser_download_url": "https://example.invalid/checksums.txt",
                "size": 10,
            },
        ],
    }
    payload.update(overrides)
    return payload


def test_parse_release_extracts_version_and_assets() -> None:
    release = parse_release(_release_payload())
    assert release.tag == "v0.15.0"
    assert release.version == "0.15.0"
    assert release.asset(PORTABLE_ASSET_NAME) is not None
    assert release.asset("missing") is None


def test_parse_release_rejects_draft_and_missing_tag() -> None:
    with pytest.raises(UpdateError):
        parse_release(_release_payload(draft=True))
    with pytest.raises(UpdateError):
        parse_release(_release_payload(tag_name=""))
    with pytest.raises(UpdateError):
        parse_release(["not", "a", "mapping"])


def test_check_for_update_uses_injected_opener() -> None:
    body = json.dumps(_release_payload()).encode("utf-8")
    opener, requested = fake_opener_for({"https://api.example/latest": body})
    check = check_for_update("0.14.0", opener=opener, api_url="https://api.example/latest")
    assert check.update_available is True
    assert check.latest_version == "0.15.0"
    assert requested == ["https://api.example/latest"]

    same_opener, _ = fake_opener_for({"https://api.example/latest": body})
    same = check_for_update("0.15.0", opener=same_opener, api_url="https://api.example/latest")
    assert same.update_available is False


def test_fetch_json_rejects_non_http_urls() -> None:
    with pytest.raises(UpdateError):
        fetch_json("file:///etc/passwd")


def test_parse_checksums_handles_comments_and_binary_markers() -> None:
    digest = "a" * 64
    text = f"# comment\n{digest} *Dev-ipa-code-Portable.zip\n\n"
    manifest = parse_checksums(text)
    assert manifest == {"Dev-ipa-code-Portable.zip": digest}
    assert expected_sha256(manifest, "Dev-ipa-code-Portable.zip") == digest


def test_parse_checksums_rejects_malformed_lines() -> None:
    with pytest.raises(UpdateVerificationError):
        parse_checksums("only-one-column")
    with pytest.raises(UpdateVerificationError):
        parse_checksums("not-a-digest  file.txt")
    with pytest.raises(UpdateVerificationError):
        expected_sha256({}, "missing.txt")


def test_verify_sha256_accepts_matching_digest_and_rejects_mismatch(tmp_path: Path) -> None:
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"payload")
    digest = hashlib.sha256(b"payload").hexdigest()
    assert verify_sha256(artifact, digest.upper()) == digest
    with pytest.raises(UpdateVerificationError) as exc_info:
        verify_sha256(artifact, "0" * 64)
    assert exc_info.value.exit_code == 4


def test_download_file_writes_atomically_with_fake_opener(tmp_path: Path) -> None:
    opener, _requested = fake_opener_for({"https://example.invalid/a.bin": b"hello world"})
    target = tmp_path / "nested" / "a.bin"
    progress: list[tuple[int, int | None]] = []
    result = download_file(
        "https://example.invalid/a.bin",
        target,
        opener=opener,
        progress=lambda done, total: progress.append((done, total)),
    )
    assert result == target
    assert target.read_bytes() == b"hello world"
    assert not target.with_name(target.name + ".part").exists()
    assert progress == [(11, 11)]


def test_download_failure_removes_partial_file(tmp_path: Path) -> None:
    def failing_opener(request, *, timeout=15.0):
        del request, timeout
        raise OSError("connection reset")

    target = tmp_path / "a.bin"
    target.with_name(target.name + ".part").write_bytes(b"stale")
    with pytest.raises(UpdateError):
        download_file("https://example.invalid/a.bin", target, opener=failing_opener)
    assert not target.with_name(target.name + ".part").exists()
    assert not target.exists()


def _make_portable_zip(path: Path, files: dict[str, bytes], root: str = "Dev-ipa-code") -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            archive.writestr(f"{root}/{name}", data)
    return path


def test_extract_portable_rejects_path_traversal_and_symlinks(tmp_path: Path) -> None:
    traversal = tmp_path / "traversal.zip"
    with zipfile.ZipFile(traversal, "w") as archive:
        archive.writestr("../evil.txt", b"x")
    with pytest.raises(UpdateApplyError):
        extract_portable(traversal, tmp_path / "out1")

    symlink = tmp_path / "symlink.zip"
    with zipfile.ZipFile(symlink, "w") as archive:
        info = zipfile.ZipInfo("Dev-ipa-code/link")
        info.external_attr = 0o120777 << 16
        archive.writestr(info, b"target")
        archive.writestr("Dev-ipa-code/dsap.exe", b"exe")
    with pytest.raises(UpdateApplyError):
        extract_portable(symlink, tmp_path / "out2")


def test_extract_portable_requires_the_dsap_executable(tmp_path: Path) -> None:
    archive = _make_portable_zip(tmp_path / "missing.zip", {"README.md": b"hi"})
    with pytest.raises(UpdateApplyError):
        extract_portable(archive, tmp_path / "out")


def test_apply_portable_update_replaces_files_and_keeps_backup(tmp_path: Path) -> None:
    install = tmp_path / "app"
    install.mkdir()
    (install / "dsap.exe").write_bytes(b"old-exe")
    (install / "keep.txt").write_bytes(b"user data")
    archive = _make_portable_zip(
        tmp_path / "portable.zip",
        {"dsap.exe": b"new-exe", "new.dll": b"dll", "README.md": b"readme"},
    )

    result = apply_portable_update(archive, install)

    assert (install / "dsap.exe").read_bytes() == b"new-exe"
    assert (install / "new.dll").read_bytes() == b"dll"
    assert (install / "keep.txt").read_bytes() == b"user data"
    assert result.backup_dir is not None
    assert (result.backup_dir / "dsap.exe").read_bytes() == b"old-exe"
    assert len(result.updated_files) == 1


def test_apply_portable_update_rolls_back_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install = tmp_path / "app"
    install.mkdir()
    (install / "dsap.exe").write_bytes(b"old-exe")
    (install / "keep.txt").write_bytes(b"user data")
    archive = _make_portable_zip(
        tmp_path / "portable.zip",
        {"dsap.exe": b"new-exe", "extra.dll": b"new-file"},
    )
    calls = {"count": 0}
    real_install = apply_module._install_file

    def flaky_install(source: Path, target: Path) -> None:
        calls["count"] += 1
        if calls["count"] == 2:
            raise OSError("disk full")
        real_install(source, target)

    monkeypatch.setattr(apply_module, "_install_file", flaky_install)

    with pytest.raises(UpdateError) as exc_info:
        apply_portable_update(archive, install)

    assert "rolled back" in exc_info.value.message
    assert (install / "dsap.exe").read_bytes() == b"old-exe"
    assert (install / "keep.txt").read_bytes() == b"user data"
    assert not (install / "extra.dll").exists()


def test_apply_portable_update_new_install_removes_partial_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install = tmp_path / "fresh"
    archive = _make_portable_zip(
        tmp_path / "portable.zip",
        {"dsap.exe": b"exe", "extra.dll": b"dll"},
    )
    calls = {"count": 0}
    real_install = apply_module._install_file

    def flaky_install(source: Path, target: Path) -> None:
        calls["count"] += 1
        if calls["count"] == 2:
            raise OSError("disk full")
        real_install(source, target)

    monkeypatch.setattr(apply_module, "_install_file", flaky_install)
    with pytest.raises(UpdateError):
        apply_portable_update(archive, install)
    assert not install.exists()


class _FakeCheck:
    def __init__(self, available: bool) -> None:
        release = parse_release(_release_payload())
        self._check = UpdateCheck(
            current_version="0.14.0",
            latest_version=release.version,
            update_available=available,
            release=release,
        )

    def __getattr__(self, name: str) -> object:
        return getattr(self._check, name)


def test_cli_update_check_json_reports_available_update(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from dsap.cli.commands import update_cmd

    monkeypatch.setattr(update_cmd, "check_for_update", lambda version: _FakeCheck(True))
    assert cli_main.main(["update", "--check", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["update_available"] is True
    assert payload["action"] == "check"
    assert payload["latest_version"] == "0.15.0"


def test_cli_update_reports_up_to_date(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from dsap.cli.commands import update_cmd

    monkeypatch.setattr(update_cmd, "check_for_update", lambda version: _FakeCheck(False))
    assert cli_main.main(["update"]) == 0
    assert "Already up to date" in capsys.readouterr().out


def test_cli_update_json_without_yes_does_not_download(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from dsap.cli.commands import update_cmd

    monkeypatch.setattr(update_cmd, "check_for_update", lambda version: _FakeCheck(True))

    def forbid(*args, **kwargs):
        raise AssertionError("must not download without --yes")

    monkeypatch.setattr(update_cmd, "download_file", forbid)
    assert cli_main.main(["update", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["action"] == "update-available"
    assert payload["downloaded"] is None


def test_cli_update_verifies_sha256_and_rejects_mismatch(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dsap.cli.commands import update_cmd

    archive = _make_portable_zip(tmp_path / "src.zip", {"dsap.exe": b"exe"})
    good_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    manifest_text = f"{'0' * 64}  {PORTABLE_ASSET_NAME}\n"

    monkeypatch.setattr(update_cmd, "check_for_update", lambda version: _FakeCheck(True))
    monkeypatch.setattr(update_cmd, "fetch_text", lambda url: manifest_text)

    def fake_download(url: str, destination: Path) -> Path:
        del url
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(archive.read_bytes())
        return destination

    monkeypatch.setattr(update_cmd, "download_file", fake_download)
    install = tmp_path / "install"
    install.mkdir()
    (install / "dsap.exe").write_bytes(b"old")

    code = cli_main.main(
        [
            "update",
            "--yes",
            "--asset",
            "portable",
            "--download-dir",
            str(tmp_path / "dl"),
            "--install-dir",
            str(install),
        ]
    )
    assert code == 4
    assert "SHA-256 mismatch" in capsys.readouterr().err
    assert (install / "dsap.exe").read_bytes() == b"old"

    # With the correct digest the verified archive is applied with a backup.
    manifest_text = f"{good_digest}  {PORTABLE_ASSET_NAME}\n"
    monkeypatch.setattr(update_cmd, "fetch_text", lambda url: manifest_text)
    code = cli_main.main(
        [
            "update",
            "--yes",
            "--asset",
            "portable",
            "--download-dir",
            str(tmp_path / "dl"),
            "--install-dir",
            str(install),
        ]
    )
    assert code == 0
    assert (install / "dsap.exe").read_bytes() == b"exe"
    assert (install.parent / "install.update-backup" / "dsap.exe").read_bytes() == b"old"


def test_cli_update_requires_yes_in_non_interactive_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dsap.cli.commands import update_cmd

    monkeypatch.setattr(update_cmd, "check_for_update", lambda version: _FakeCheck(True))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    code = cli_main.main(["update"])
    assert code == 1


def test_release_info_asset_lookup_is_exact() -> None:
    release: ReleaseInfo = parse_release(_release_payload())
    assert release.asset(CHECKSUMS_ASSET_NAME) is not None
    assert release.asset("checksums") is None
