from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.settings import GuiSettings  # noqa: E402
from ide.widgets.settings_page import SettingsPage  # noqa: E402


def test_settings_page_emits_theme_and_autosave_changes(qapp) -> None:
    page = SettingsPage(GuiSettings())
    emitted: list[GuiSettings] = []
    page.settings_changed.connect(lambda settings: emitted.append(settings))
    try:
        page.theme_combo.setCurrentIndex(page.theme_combo.findData("light"))
        assert emitted[-1].theme == "light"

        page.autosave_check.setChecked(True)
        assert emitted[-1].autosave_enabled is True
        assert page.interval_spin.isEnabled() is True

        page.interval_spin.setValue(12)
        assert emitted[-1].autosave_delay_ms == 12_000
    finally:
        page.deleteLater()


def test_settings_page_programmatic_update_does_not_emit(qapp) -> None:
    page = SettingsPage()
    emitted: list[GuiSettings] = []
    page.settings_changed.connect(lambda settings: emitted.append(settings))
    try:
        page.set_settings(GuiSettings(theme="light", autosave_enabled=True, autosave_delay_ms=5000))
        assert emitted == []
        assert page.settings == GuiSettings(
            theme="light", autosave_enabled=True, autosave_delay_ms=5000
        )
    finally:
        page.deleteLater()


def test_settings_page_offers_english_and_japanese(qapp) -> None:
    page = SettingsPage()
    try:
        assert [page.language_combo.itemData(i) for i in range(page.language_combo.count())] == [
            "en",
            "ja",
        ]
        assert page.language_combo.currentData() == "en"
        assert page.settings.language == "en"
    finally:
        page.deleteLater()


def test_settings_page_emits_language_changes_and_retranslates(qapp) -> None:
    page = SettingsPage()
    emitted: list[GuiSettings] = []
    page.settings_changed.connect(lambda settings: emitted.append(settings))
    try:
        page.language_combo.setCurrentIndex(page.language_combo.findData("ja"))

        assert emitted[-1].language == "ja"
        assert page.language == "ja"
        assert page.language_label.text() == "言語:"
        assert page.autosave_check.text() == "変更したファイルを自動保存"
        assert page.theme_combo.currentText() == "ダーク"
    finally:
        page.deleteLater()
