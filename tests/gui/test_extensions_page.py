from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
from dsap.extensions import ExtensionManager
from ide.settings import SettingsStore

pytest.importorskip("PySide6")

from ide.widgets.extensions_page import ExtensionsPage  # noqa: E402
from ide.windows.main_window import MainWindow  # noqa: E402
from PySide6.QtWidgets import QMessageBox  # noqa: E402

_ACTIVATE_MAIN = """\
from pathlib import Path


def activate(context):
    Path(__file__).with_name("activated.txt").write_text("yes", encoding="utf-8")
    if "ui" in context.permissions:
        context.ui.show_message("activated")


def deactivate():
    Path(__file__).with_name("deactivated.txt").write_text("yes", encoding="utf-8")
"""


def _manager(tmp_path: Path) -> ExtensionManager:
    return ExtensionManager(tmp_path / "extensions")


def test_page_lists_installed_extensions_with_permissions(
    qapp,
    tmp_path: Path,
    extension_factory,
) -> None:
    manager = _manager(tmp_path)
    source = extension_factory(
        {"permissions": ["ui"]},
        main_source=_ACTIVATE_MAIN,
    )
    manager.install(source)
    page = ExtensionsPage(manager)

    assert page.list.count() == 1
    assert "Example Hello" in page.list.item(0).text()
    assert "example.hello" in page.list.item(0).text()
    assert "GUI status messages" in page.details.text()
    assert "disabled" in page.details.text()
    assert page.enable_button.isEnabled() is True
    assert page.disable_button.isEnabled() is False
    page.deleteLater()
    qapp.processEvents()


def test_page_enables_and_disables_an_extension(
    qapp,
    tmp_path: Path,
    extension_factory,
) -> None:
    manager = _manager(tmp_path)
    source = extension_factory(
        {"permissions": ["ui"]},
        main_source=_ACTIVATE_MAIN,
    )
    manager.install(source)
    page = ExtensionsPage(manager)
    messages: list[str] = []
    page.status_message.connect(messages.append)
    page.list.setCurrentRow(0)

    page.enable_button.click()
    qapp.processEvents()

    record = manager.get("example.hello")
    assert record.loaded is True
    assert record.status == "enabled"
    assert messages[-1] == "Enabled example.hello"
    assert page.disable_button.isEnabled() is True

    page.disable_button.click()
    qapp.processEvents()

    record = manager.get("example.hello")
    assert record.loaded is False
    assert record.status == "disabled"
    assert messages[-1] == "Disabled example.hello"
    page.deleteLater()
    qapp.processEvents()


def test_page_reports_activation_errors_without_crashing(
    qapp,
    tmp_path: Path,
    extension_factory,
    monkeypatch,
) -> None:
    manager = _manager(tmp_path)
    source = extension_factory(
        main_source="def activate(context):\n    raise RuntimeError('boom')\n"
    )
    manager.install(source)
    page = ExtensionsPage(manager)
    warnings: list[tuple[str, str]] = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda _parent, title, text: warnings.append((title, text)),
    )
    page.list.setCurrentRow(0)

    page.enable_button.click()
    qapp.processEvents()

    assert warnings
    assert warnings[0][0] == "Enable failed"
    assert "RuntimeError: boom" in warnings[0][1]
    assert "RuntimeError: boom" in page.status.text()
    assert manager.get("example.hello").status == "error"
    page.deleteLater()
    qapp.processEvents()


def test_page_installs_a_zip_archive(
    qapp,
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    archive = tmp_path / "example.zip"
    with zipfile.ZipFile(archive, "w") as package:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                package.write(path, path.relative_to(source).as_posix())
    manager = _manager(tmp_path)
    page = ExtensionsPage(manager)
    messages: list[str] = []
    page.status_message.connect(messages.append)

    page._install_source(archive)
    qapp.processEvents()

    assert page.list.count() == 1
    assert manager.get("example.hello").status == "disabled"
    assert messages[-1] == "Installed example.hello (disabled)"
    page.deleteLater()
    qapp.processEvents()


def test_page_removes_an_extension_after_confirmation(
    qapp,
    tmp_path: Path,
    extension_factory,
    monkeypatch,
) -> None:
    manager = _manager(tmp_path)
    source = extension_factory(main_source=_ACTIVATE_MAIN)
    manager.install(source)
    page = ExtensionsPage(manager)
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *_args, **_kwargs: QMessageBox.StandardButton.Yes,
    )
    messages: list[str] = []
    page.status_message.connect(messages.append)
    page.list.setCurrentRow(0)

    page.remove_button.click()
    qapp.processEvents()

    assert manager.list_extensions() == ()
    assert page.list.count() == 0
    assert messages[-1] == "Removed example.hello"
    page.deleteLater()
    qapp.processEvents()


def test_main_window_loads_enabled_extensions_and_unloads_on_close(
    qapp,
    tmp_path: Path,
    extension_factory,
) -> None:
    source = extension_factory(
        {"permissions": ["ui"]},
        main_source=_ACTIVATE_MAIN,
    )
    setup = _manager(tmp_path)
    setup.install(source)
    installed = setup.get("example.hello").directory
    (setup.root / "state.json").write_text(
        json.dumps({"version": 1, "enabled": ["example.hello"]}),
        encoding="utf-8",
    )
    manager = _manager(tmp_path)
    window = MainWindow(
        settings_store=SettingsStore(tmp_path / "gui-settings.json"),
        extension_manager=manager,
    )
    try:
        assert (installed / "activated.txt").is_file()
        assert manager.get("example.hello").loaded is True
        assert window.status_bar.message_text == "example.hello: activated"
        window.activity_bar.button("extensions").click()
        qapp.processEvents()
        assert window.sidebar.current_activity == "extensions"
        assert window.sidebar.extensions_page.list.count() == 1
    finally:
        window.close()
    qapp.processEvents()

    assert (installed / "deactivated.txt").is_file()
    record = manager.get("example.hello")
    assert record.loaded is False
    assert record.status == "enabled"
    assert manager.enabled_ids == frozenset({"example.hello"})
