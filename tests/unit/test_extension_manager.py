from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pytest
from dsap.extensions import (
    ExtensionError,
    ExtensionInstallError,
    ExtensionManager,
    ExtensionNotFoundError,
)

_ACTIVATE_MAIN = """\
from pathlib import Path


def activate(context):
    Path(__file__).with_name("activated.txt").write_text(
        str(context.project_root), encoding="utf-8"
    )


def deactivate():
    Path(__file__).with_name("deactivated.txt").write_text("yes", encoding="utf-8")
"""


def _manager(tmp_path: Path, **kwargs: object) -> ExtensionManager:
    return ExtensionManager(tmp_path / "extensions", **kwargs)


def _zip_directory(source: Path, archive: Path) -> Path:
    with zipfile.ZipFile(archive, "w") as package:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                package.write(path, path.relative_to(source).as_posix())
    return archive


def test_list_does_not_import_disabled_extension_code(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source="raise RuntimeError('must not be imported')\n")
    manager = _manager(tmp_path)
    manager.install(source)

    records = manager.list_extensions()

    assert len(records) == 1
    assert records[0].id == "example.hello"
    assert records[0].status == "disabled"
    assert records[0].loaded is False
    assert records[0].error is None


def test_enable_and_disable_manage_lifecycle_and_state(
    tmp_path: Path,
    extension_factory,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    source = extension_factory({"permissions": ["ui"]}, main_source=_ACTIVATE_MAIN)
    manager = _manager(tmp_path, project_root=project)
    installed = manager.install(source).directory

    enabled = manager.enable("example.hello")

    assert enabled.status == "enabled"
    assert enabled.loaded is True
    assert (installed / "activated.txt").read_text(encoding="utf-8") == str(project)
    state = json.loads((manager.root / "state.json").read_text(encoding="utf-8"))
    assert state["enabled"] == ["example.hello"]

    disabled = manager.disable("example.hello")

    assert disabled.status == "disabled"
    assert disabled.loaded is False
    assert (installed / "deactivated.txt").read_text(encoding="utf-8") == "yes"
    state = json.loads((manager.root / "state.json").read_text(encoding="utf-8"))
    assert state["enabled"] == []


def test_enabled_state_is_restored_on_a_new_manager(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    manager = _manager(tmp_path)
    manager.install(source)
    manager.enable("example.hello")
    installed = manager.get("example.hello").directory
    manager.unload_all()
    (installed / "activated.txt").unlink()

    restarted = _manager(tmp_path)
    record = restarted.get("example.hello")
    assert record.status == "enabled"
    assert record.loaded is False
    assert not (installed / "activated.txt").exists()

    records = restarted.load_enabled()

    assert records[0].status == "enabled"
    assert records[0].loaded is True
    assert (installed / "activated.txt").is_file()
    restarted.disable("example.hello")


def test_activate_failure_is_reported_without_affecting_other_extensions(
    tmp_path: Path,
    extension_factory,
) -> None:
    bad = extension_factory(
        {
            "id": "example.bad",
            "name": "Bad",
            "main": "main.py",
        },
        main_source="def activate(context):\n    raise RuntimeError('boom')\n",
    )
    good = extension_factory(
        {
            "id": "example.good",
            "name": "Good",
        },
        main_source=_ACTIVATE_MAIN,
    )
    manager = _manager(tmp_path)
    manager.install(bad)
    manager.install(good)

    good_record = manager.enable("example.good")
    bad_record = manager.enable("example.bad")

    assert good_record.status == "enabled"
    assert good_record.loaded is True
    assert bad_record.status == "error"
    assert bad_record.loaded is False
    assert "RuntimeError: boom" in (bad_record.error or "")
    assert manager.get("example.good").loaded is True
    manager.unload_all()


def test_import_failure_is_reported_and_not_persisted(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source="raise RuntimeError('import boom')\n")
    manager = _manager(tmp_path)
    manager.install(source)

    record = manager.enable("example.hello")

    assert record.status == "error"
    assert "import boom" in (record.error or "")
    assert manager.enabled_ids == frozenset()


def test_extension_error_does_not_stop_load_enabled(
    tmp_path: Path,
    extension_factory,
) -> None:
    bad = extension_factory(
        {"id": "example.bad"},
        main_source="def activate(context):\n    raise RuntimeError('boom')\n",
    )
    good = extension_factory(
        {"id": "example.good"},
        main_source=_ACTIVATE_MAIN,
    )
    manager = _manager(tmp_path)
    manager.install(bad)
    manager.install(good)
    manager.enable("example.bad")
    manager.enable("example.good")
    manager.unload_all()

    # Simulate a previously enabled bad extension whose code broke later.
    state_path = manager.root / "state.json"
    state_path.write_text(
        json.dumps({"version": 1, "enabled": ["example.bad", "example.good"]}),
        encoding="utf-8",
    )
    restarted = _manager(tmp_path)

    records = restarted.load_enabled()

    statuses = {record.id: record.status for record in records}
    assert statuses["example.bad"] == "error"
    assert statuses["example.good"] == "enabled"
    restarted.unload_all()


def test_install_zip_archive(tmp_path: Path, extension_factory) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    archive = _zip_directory(source, tmp_path / "example.zip")
    manager = _manager(tmp_path)

    record = manager.install(archive)

    assert record.id == "example.hello"
    assert record.status == "disabled"
    installed = manager.get("example.hello").directory
    assert (installed / "extension.json").is_file()
    assert (installed / "main.py").is_file()


def test_install_zip_with_single_top_level_directory(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    archive = tmp_path / "wrapped.zip"
    with zipfile.ZipFile(archive, "w") as package:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                package.write(
                    path,
                    f"wrapped/{path.relative_to(source).as_posix()}",
                )
    manager = _manager(tmp_path)

    record = manager.install(archive)

    assert record.id == "example.hello"
    assert (manager.get("example.hello").directory / "main.py").is_file()


def test_install_zip_rejects_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "malicious.zip"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("../escape.py", "print('escape')")
    manager = _manager(tmp_path)

    with pytest.raises(ExtensionInstallError) as exc_info:
        manager.install(archive)

    assert "unsafe path" in exc_info.value.message
    assert not (manager.root.parent / "escape.py").exists()


def test_install_reports_filesystem_replacement_failures(
    tmp_path: Path,
    extension_factory,
    monkeypatch,
) -> None:
    source = extension_factory()
    manager = _manager(tmp_path)

    def fail_replace(*_args: object, **_kwargs: object) -> None:
        raise OSError("replacement failed")

    monkeypatch.setattr("dsap.extensions.manager.os.replace", fail_replace)

    with pytest.raises(ExtensionInstallError) as exc_info:
        manager.install(source)

    assert "replacement failed" in exc_info.value.message
    assert not (manager.root / "example.hello").exists()


def test_install_rejects_a_file_that_is_not_zip(
    tmp_path: Path,
) -> None:
    source = tmp_path / "extension.txt"
    source.write_text("not an extension", encoding="utf-8")
    manager = _manager(tmp_path)

    with pytest.raises(ExtensionInstallError) as exc_info:
        manager.install(source)

    assert "directory or .zip" in exc_info.value.message


def test_install_rejects_a_directory_inside_the_extensions_root(
    tmp_path: Path,
    extension_factory,
) -> None:
    root = tmp_path / "extensions"
    root.mkdir()
    source = extension_factory(name="inside")
    destination_source = root / "inside"
    shutil.copytree(source, destination_source)
    manager = ExtensionManager(root)

    with pytest.raises(ExtensionInstallError) as exc_info:
        manager.install(destination_source)

    assert "inside the extensions directory" in exc_info.value.message


def test_force_install_replaces_and_disables_the_old_copy(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(
        {"version": "1.0.0"},
        main_source=_ACTIVATE_MAIN,
    )
    manager = _manager(tmp_path)
    manager.install(source)
    manager.enable("example.hello")

    source_manifest = json.loads((source / "extension.json").read_text(encoding="utf-8"))
    source_manifest["version"] = "2.0.0"
    (source / "extension.json").write_text(json.dumps(source_manifest), encoding="utf-8")

    record = manager.install(source, force=True)

    assert record.manifest is not None
    assert record.manifest.version == "2.0.0"
    assert record.status == "disabled"
    assert record.loaded is False
    assert manager.enabled_ids == frozenset()
    new_directory = manager.get("example.hello").directory
    assert not (new_directory / "activated.txt").exists()
    assert not (new_directory / "deactivated.txt").exists()


def test_duplicate_ids_are_reported_as_errors(
    tmp_path: Path,
    extension_factory,
) -> None:
    manager = _manager(tmp_path)
    manager.root.mkdir(parents=True)
    first = extension_factory()
    second = extension_factory()
    shutil.copytree(first, manager.root / "first")
    shutil.copytree(second, manager.root / "second")
    manager.refresh()

    records = manager.list_extensions()

    assert len(records) == 2
    assert all(record.status == "error" for record in records)
    assert all("Duplicate extension id" in (record.error or "") for record in records)
    with pytest.raises(ExtensionError):
        manager.get("example.hello")


def test_invalid_manifest_does_not_break_other_extensions(
    tmp_path: Path,
    extension_factory,
) -> None:
    manager = _manager(tmp_path)
    good = extension_factory({"id": "example.good"})
    manager.install(good)
    broken = manager.root / "broken"
    broken.mkdir(parents=True)
    (broken / "extension.json").write_text("{not json", encoding="utf-8")

    records = manager.list_extensions()

    assert [record.id for record in records] == ["broken", "example.good"]
    assert records[0].status == "error"
    assert "not valid JSON" in (records[0].error or "")
    assert records[1].status == "disabled"


def test_remove_unloads_and_deletes_the_extension(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    manager = _manager(tmp_path)
    manager.install(source)
    manager.enable("example.hello")
    directory = manager.get("example.hello").directory

    manager.remove("example.hello")

    assert not directory.exists()
    assert manager.list_extensions() == ()
    assert manager.enabled_ids == frozenset()
    with pytest.raises(ExtensionNotFoundError):
        manager.get("example.hello")


def test_unload_all_preserves_enabled_state(tmp_path: Path, extension_factory) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    manager = _manager(tmp_path)
    manager.install(source)
    manager.enable("example.hello")

    manager.unload_all()

    record = manager.get("example.hello")
    assert record.status == "enabled"
    assert record.loaded is False
    assert manager.enabled_ids == frozenset({"example.hello"})


def test_refresh_unloads_an_extension_removed_outside_the_manager(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    manager = _manager(tmp_path)
    manager.install(source)
    manager.enable("example.hello")
    shutil.rmtree(manager.get("example.hello").directory)

    records = manager.refresh()

    assert records == ()


def test_ui_listener_receives_extension_messages(tmp_path: Path, extension_factory) -> None:
    source = extension_factory(
        {"permissions": ["ui"]},
        main_source=(
            "def activate(context):\n    context.ui.show_message('hello from the extension')\n"
        ),
    )
    manager = _manager(tmp_path)
    manager.install(source)
    messages: list[tuple[str, str]] = []
    unsubscribe = manager.add_ui_listener(
        lambda extension_id, message: messages.append((extension_id, message))
    )

    manager.enable("example.hello")

    assert messages == [("example.hello", "hello from the extension")]

    unsubscribe()
    manager.disable("example.hello")
    manager.enable("example.hello")
    assert len(messages) == 1
    manager.unload_all()


def test_extension_context_receives_the_current_project_root(
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(
        main_source=(
            "from pathlib import Path\n"
            "def activate(context):\n"
            "    Path(__file__).with_name('project.txt').write_text(\n"
            "        str(context.project_root), encoding='utf-8'\n"
            "    )\n"
        )
    )
    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()
    manager = _manager(tmp_path, project_root=project_a)
    manager.install(source)
    installed = manager.get("example.hello").directory
    manager.enable("example.hello")
    assert (installed / "project.txt").read_text(encoding="utf-8") == str(project_a)

    manager.disable("example.hello")
    manager.set_project_root(project_b)
    manager.enable("example.hello")

    assert (installed / "project.txt").read_text(encoding="utf-8") == str(project_b)
    manager.unload_all()


def test_corrupt_state_file_falls_back_to_disabled(tmp_path: Path, extension_factory) -> None:
    source = extension_factory()
    manager = _manager(tmp_path)
    manager.install(source)
    (manager.root / "state.json").write_text("{not json", encoding="utf-8")

    restarted = _manager(tmp_path)

    assert restarted.enabled_ids == frozenset()
    assert restarted.get("example.hello").status == "disabled"
