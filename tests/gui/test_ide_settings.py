from __future__ import annotations

import json
from pathlib import Path

import pytest
from ide.settings import (
    DEFAULT_AUTOSAVE_DELAY_MS,
    DEFAULT_THEME,
    MAX_AUTOSAVE_DELAY_MS,
    MIN_AUTOSAVE_DELAY_MS,
    GuiSettings,
    SettingsError,
    SettingsStore,
)


def test_defaults_and_normalisation() -> None:
    defaults = GuiSettings()
    assert defaults.theme == DEFAULT_THEME
    assert defaults.language == "en"
    assert defaults.autosave_enabled is False
    assert defaults.autosave_delay_ms == DEFAULT_AUTOSAVE_DELAY_MS

    normalised = GuiSettings(
        theme="unknown",
        language="fr",
        autosave_enabled=True,
        autosave_delay_ms=1,
    ).normalised()
    assert normalised.theme == "dark"
    assert normalised.language == "en"
    assert normalised.autosave_delay_ms == MIN_AUTOSAVE_DELAY_MS

    upper = GuiSettings(autosave_delay_ms=MAX_AUTOSAVE_DELAY_MS * 10).normalised()
    assert upper.autosave_delay_ms == MAX_AUTOSAVE_DELAY_MS


def test_from_dict_ignores_invalid_fields() -> None:
    settings = GuiSettings.from_dict(
        {
            "theme": "light",
            "language": "ja",
            "autosave_enabled": "yes",
            "autosave_delay_ms": "soon",
        }
    )

    assert settings.theme == "light"
    assert settings.language == "ja"
    assert settings.autosave_enabled is False
    assert settings.autosave_delay_ms == DEFAULT_AUTOSAVE_DELAY_MS
    assert (
        GuiSettings.from_dict({"autosave_delay_ms": True}).autosave_delay_ms
        == DEFAULT_AUTOSAVE_DELAY_MS
    )
    assert GuiSettings.from_dict({"language": "de"}).language == "en"
    assert GuiSettings.from_dict({"language": 3}).language == "en"
    assert GuiSettings.from_dict("not a mapping") == GuiSettings()


def test_store_round_trip(tmp_path: Path) -> None:
    store = SettingsStore(tmp_path / "config" / "gui-settings.json")
    settings = GuiSettings(
        theme="light",
        language="ja",
        autosave_enabled=True,
        autosave_delay_ms=5000,
    )

    store.save(settings)

    assert store.load() == settings
    payload = json.loads(store.path.read_text(encoding="utf-8"))
    assert payload["theme"] == "light"
    assert payload["language"] == "ja"
    assert payload["autosave_enabled"] is True


def test_store_uses_system_language_for_first_run(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("ide.settings.detect_system_language", lambda: "ja")
    store = SettingsStore(tmp_path / "gui-settings.json")

    assert store.load() == GuiSettings(language="ja")


def test_store_preserves_a_saved_language(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("ide.settings.detect_system_language", lambda: "ja")
    store = SettingsStore(tmp_path / "gui-settings.json")
    store.save(GuiSettings(language="en"))

    assert store.load().language == "en"


def test_store_falls_back_to_english_on_corrupt_file(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("ide.settings.detect_system_language", lambda: "ja")
    store = SettingsStore(tmp_path / "gui-settings.json")

    store.path.write_text("{not json", encoding="utf-8")
    assert store.load() == GuiSettings()

    store.path.write_bytes(b"\xff\xfe")
    assert store.load() == GuiSettings()


def test_store_reports_write_errors(tmp_path: Path) -> None:
    blocked = tmp_path / "blocked"
    blocked.write_text("a file, not a directory", encoding="utf-8")
    store = SettingsStore(blocked / "gui-settings.json")

    with pytest.raises(SettingsError):
        store.save(GuiSettings())
