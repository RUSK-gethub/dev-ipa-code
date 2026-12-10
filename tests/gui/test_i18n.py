from __future__ import annotations

import re

from ide.app.activities import ACTIVITIES, activities_for
from ide.app.application import about_text
from ide.i18n import (
    DEFAULT_LANGUAGE,
    LANGUAGE_CODES,
    LANGUAGES,
    catalogue,
    catalogue_keys,
    language_name,
    language_option,
    normalise_language,
    tr,
)

_PLACEHOLDER = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def test_default_language_is_english() -> None:
    assert DEFAULT_LANGUAGE == "en"
    assert LANGUAGE_CODES == ("en", "ja")
    assert normalise_language("en") == "en"
    assert normalise_language("ja") == "ja"


def test_unknown_languages_fall_back_to_english() -> None:
    for value in ("fr", "", "JA", None, 1, object()):
        assert normalise_language(value) == "en"
        assert tr(value, "status.ready") == "Ready"  # type: ignore[arg-type]


def test_language_options_have_native_and_english_names() -> None:
    assert [option.code for option in LANGUAGES] == ["en", "ja"]
    assert language_name("en") == "English"
    assert language_name("ja") == "日本語"
    assert language_option("unknown").code == "en"


def test_catalogues_have_identical_keys() -> None:
    english = catalogue_keys("en")
    japanese = catalogue_keys("ja")

    assert english
    assert english == japanese


def test_catalogues_have_identical_format_placeholders() -> None:
    english = catalogue("en")
    japanese = catalogue("ja")

    for key in english:
        assert set(_PLACEHOLDER.findall(english[key])) == set(
            _PLACEHOLDER.findall(japanese[key])
        ), key


def test_missing_key_is_returned_unchanged() -> None:
    assert tr("en", "missing.key") == "missing.key"
    assert tr("ja", "missing.key") == "missing.key"


def test_missing_japanese_key_falls_back_to_english() -> None:
    assert tr("ja", "status.settings_saved") == "設定を保存しました"


def test_format_values_are_substituted() -> None:
    assert tr("en", "status.cursor", line=3, column=7) == "Ln 3, Col 7"
    assert tr("ja", "status.cursor", line=3, column=7) == "3 行、7 列"
    assert (
        tr(
            "en",
            "welcome.project",
            name="App",
            bundle="com.example.app",
            target="17.0",
            root="C:/App",
        ).splitlines()[1]
        == "Project: App"
    )


def test_broken_placeholders_do_not_raise() -> None:
    assert tr("en", "status.cursor", line=1) == "Ln {line}, Col {column}"


def test_english_text_remains_the_existing_wording() -> None:
    assert tr("en", "status.ready") == "Ready"
    assert tr("en", "status.ready_no_project") == "Ready (no project)"
    assert tr("en", "status.no_file") == "No file"
    assert tr("en", "status.cursor", line=1, column=1) == "Ln 1, Col 1"
    assert tr("en", "status.project", name="App") == "Project: App"
    assert tr("en", "status.settings_saved") == "Settings saved"
    assert tr("en", "status.no_terminal_open") == "No terminal is open"
    assert tr("en", "editor.welcome_tab") == "Welcome"
    assert tr("en", "activity.explorer.label") == "Explorer"
    assert tr("en", "activity.build.label") == "Build"


def test_japanese_text_is_used_for_known_keys() -> None:
    assert tr("ja", "status.ready") == "準備完了"
    assert tr("ja", "status.ready_no_project") == "準備完了（プロジェクトなし）"
    assert tr("ja", "status.no_file") == "ファイルなし"
    assert tr("ja", "status.settings_saved") == "設定を保存しました"
    assert tr("ja", "activity.explorer.label") == "エクスプローラー"
    assert tr("ja", "editor.welcome_tab") == "ようこそ"


def test_activities_are_translated_per_language() -> None:
    english = activities_for("en")
    japanese = activities_for("ja")

    assert [activity.id for activity in english] == [activity.id for activity in japanese]
    assert english[0].label == "Explorer"
    assert japanese[0].label == "エクスプローラー"
    assert activities_for("unknown") == english
    assert english == ACTIVITIES


def test_activity_translation_covers_every_id() -> None:
    english = catalogue("en")
    for activity in ACTIVITIES:
        prefix = f"activity.{activity.id}"
        for suffix in (".label", ".tooltip", ".description"):
            assert prefix + suffix in english


def test_about_text_is_translated() -> None:
    english = about_text("en")
    japanese = about_text("ja")

    assert "About" not in english
    assert "Phase 13" in english
    assert "日本語" in japanese
    assert "Phase 13" in japanese
    assert english != japanese
    assert about_text("unknown") == english


def test_catalogue_returns_a_copy() -> None:
    english = catalogue("en")
    english["status.ready"] = "Changed"

    assert tr("en", "status.ready") == "Ready"
