from __future__ import annotations

from pathlib import Path

from ide.editors.completion import current_word_prefix, words_for
from ide.languages import language_for_path, language_label


def test_language_detection_by_suffix() -> None:
    assert language_for_path(Path("main.swift")) == "swift"
    assert language_for_path(Path("main.CPP")) == "cpp"
    assert language_for_path(Path("README.md")) == "markdown"
    assert language_for_path(Path("unknown.xyz")) == "text"
    assert language_label("objc") == "Objective-C"


def test_words_for_includes_keywords_types_and_document_identifiers() -> None:
    words = words_for("let myValue = SomeType(myValue)", "swift")

    assert "let" in words
    assert "String" in words
    assert "myValue" in words
    assert "SomeType" in words
    assert words == sorted(words, key=lambda word: (word.casefold(), word))


def test_words_for_respects_minimum_identifier_length() -> None:
    words = words_for("a ab abc", "text", minimum_length=3)

    assert "abc" in words
    assert "ab" not in words


def test_current_word_prefix() -> None:
    text = "let value = pri"

    assert current_word_prefix(text, len(text)) == "pri"
    assert current_word_prefix(text, 9) == "value"
    assert current_word_prefix("   ", 3) == ""
    assert current_word_prefix("abc", 99) == "abc"
