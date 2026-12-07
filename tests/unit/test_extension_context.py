from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from dsap.extensions import (
    ExtensionContext,
    ExtensionContextError,
    ExtensionPermissionError,
    Permission,
)


def _context(
    tmp_path: Path,
    permissions: tuple[Permission, ...] = (),
    *,
    project_root: Path | None = None,
    messages: list[str] | None = None,
) -> ExtensionContext:
    root = tmp_path / "extension"
    root.mkdir(exist_ok=True)
    return ExtensionContext(
        "example.test",
        root,
        frozenset(permissions),
        project_root_provider=lambda: project_root,
        ui_emitter=messages.append if messages is not None else None,
    )


def test_file_access_requires_permission(tmp_path: Path) -> None:
    context = _context(tmp_path, project_root=tmp_path)

    with pytest.raises(ExtensionPermissionError):
        context.files.read_text("missing.txt")


def test_project_file_access_is_scoped_and_round_trips(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "Sources").mkdir()
    (project / "Sources" / "main.swift").write_text("let value = 1\n", encoding="utf-8")
    context = _context(tmp_path, (Permission.FILES,), project_root=project)

    assert context.files.read_text("Sources/main.swift") == "let value = 1\n"
    assert "Sources" in context.files.list_dir()

    written = context.files.write_text("Notes/readme.txt", "hello\n")

    assert written == (project / "Notes" / "readme.txt").resolve()
    assert written.read_text(encoding="utf-8") == "hello\n"


@pytest.mark.parametrize("relative", ["../escape.txt", "/absolute.txt", "Sources/../../escape.txt"])
def test_project_file_access_rejects_traversal(tmp_path: Path, relative: str) -> None:
    project = tmp_path / "project"
    project.mkdir()
    context = _context(tmp_path, (Permission.FILES,), project_root=project)

    with pytest.raises(ExtensionContextError):
        context.files.read_text(relative)


@pytest.mark.parametrize(
    "relative",
    ["notes.txt:secret", "con.txt", "trailing.", "trailing ", "bad\nname.txt"],
)
def test_project_file_access_rejects_windows_unsafe_names(
    tmp_path: Path,
    relative: str,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    context = _context(tmp_path, (Permission.FILES,), project_root=project)

    with pytest.raises(ExtensionContextError):
        context.files.read_text(relative)


def test_project_file_access_rejects_symlink_escape(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    link = project / "link.txt"
    try:
        link.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"Creating a file symlink is not permitted here: {exc}")
    context = _context(tmp_path, (Permission.FILES,), project_root=project)

    with pytest.raises(ExtensionContextError) as exc_info:
        context.files.read_text("link.txt")

    assert "symlink or junction" in exc_info.value.message


def test_project_apis_require_a_loaded_project(tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.FILES,))

    with pytest.raises(ExtensionContextError) as exc_info:
        context.files.list_dir()

    assert "no project is open" in exc_info.value.message


def test_extension_own_files_are_readable(tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.FILES,))
    (context.extension_root / "assets").mkdir()
    (context.extension_root / "assets" / "data.txt").write_text("data", encoding="utf-8")

    assert context.files.read_extension_text("assets/data.txt") == "data"
    assert "assets" in context.files.list_extension_dir()


def test_process_execution_requires_permission(tmp_path: Path) -> None:
    context = _context(tmp_path, project_root=tmp_path)

    with pytest.raises(ExtensionPermissionError):
        context.process.run([sys.executable, "-c", "print('ok')"])


def test_process_execution_uses_an_argument_list(tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.PROCESS,), project_root=tmp_path)

    result = context.process.run(
        [sys.executable, "-c", "print('ok')"],
        max_output_bytes=4,
    )

    assert result.returncode == 0
    assert result.stdout == "ok\n"
    assert result.stderr == ""


def test_process_execution_refuses_string_commands(tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.PROCESS,), project_root=tmp_path)

    with pytest.raises(ExtensionContextError) as exc_info:
        context.process.run(sys.executable + " -c print(1)")  # type: ignore[arg-type]

    assert "list of strings" in exc_info.value.message


def test_process_working_directory_stays_inside_the_project(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    context = _context(tmp_path, (Permission.PROCESS,), project_root=project)

    with pytest.raises(ExtensionContextError):
        context.process.run([sys.executable, "-c", "print(1)"], cwd="../")


def test_process_timeout_is_reported(monkeypatch, tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.PROCESS,), project_root=tmp_path)

    def fake_run(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd="slow", timeout=1.0)

    monkeypatch.setattr("dsap.extensions.context.subprocess.run", fake_run)

    with pytest.raises(ExtensionContextError) as exc_info:
        context.process.run([sys.executable, "-c", "print(1)"], timeout=1.0)

    assert "timed out" in exc_info.value.message


class _FakeHeaders:
    def get_content_charset(self) -> str:
        return "utf-8"

    def items(self) -> list[tuple[str, str]]:
        return [("Content-Type", "text/plain")]


class _FakeResponse:
    status = 200
    headers = _FakeHeaders()

    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self, amount: int = -1) -> bytes:
        return self._body if amount < 0 else self._body[:amount]

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_network_access_requires_permission(tmp_path: Path) -> None:
    context = _context(tmp_path)

    with pytest.raises(ExtensionPermissionError):
        context.network.get_text("https://example.com")


def test_network_access_rejects_non_http_schemes(tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.NETWORK,))

    with pytest.raises(ExtensionContextError):
        context.network.get_text("file:///C:/secret.txt")


def test_network_access_fetches_text(monkeypatch, tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.NETWORK,))
    monkeypatch.setattr(
        "dsap.extensions.context.urllib.request.urlopen",
        lambda *_args, **_kwargs: _FakeResponse(b"hello"),
    )

    response = context.network.get_text("https://example.com/data")

    assert response.status == 200
    assert response.text == "hello"
    assert response.headers == (("Content-Type", "text/plain"),)


def test_network_size_limit_is_enforced(monkeypatch, tmp_path: Path) -> None:
    context = _context(tmp_path, (Permission.NETWORK,))
    monkeypatch.setattr(
        "dsap.extensions.context.urllib.request.urlopen",
        lambda *_args, **_kwargs: _FakeResponse(b"0123456789"),
    )

    with pytest.raises(ExtensionContextError) as exc_info:
        context.network.get_text("https://example.com/data", max_bytes=4)

    assert "byte limit" in exc_info.value.message


def test_ui_messages_require_permission(tmp_path: Path) -> None:
    context = _context(tmp_path)

    with pytest.raises(ExtensionPermissionError):
        context.ui.show_message("hello")


def test_ui_messages_are_emitted_and_truncated(tmp_path: Path) -> None:
    messages: list[str] = []
    context = _context(tmp_path, (Permission.UI,), messages=messages)

    context.ui.show_message("hello")
    context.ui.show_message("x" * 600)

    assert messages[0] == "hello"
    assert messages[1] == "x" * 500


def test_build_access_requires_permission(tmp_path: Path, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    context = _context(tmp_path, project_root=project.root)

    with pytest.raises(ExtensionPermissionError):
        context.build.analyze()


def test_build_access_uses_the_shared_analyzer(tmp_path: Path, project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)"})
    context = _context(tmp_path, (Permission.BUILD,), project_root=project.root)

    analysis = context.build.analyze()

    assert analysis.project.root == project.root
    assert len(analysis.sources) == 1
    assert analysis.sources[0].language == "swift"
