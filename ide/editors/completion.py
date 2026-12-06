"""Word-based completion for the built-in editor.

Completion is deliberately simple: language keywords plus identifiers already
present in the document.  It is not semantic completion and does not replace a
language server.  The helper is Qt-free so it can be tested directly.
"""

from __future__ import annotations

import re

from ide.languages import KEYWORDS, TYPES

WORD_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def words_for(text: str, language: str, *, minimum_length: int = 3) -> list[str]:
    """Return sorted completion candidates for *text* and *language*.

    Language keywords are always included, even when shorter than
    *minimum_length*.  Document identifiers shorter than *minimum_length* are
    omitted to keep the popup focused.
    """

    words: set[str] = set(KEYWORDS.get(language, ()))
    words.update(TYPES.get(language, ()))
    for match in WORD_PATTERN.finditer(text):
        word = match.group(0)
        if len(word) >= minimum_length:
            words.add(word)
    return sorted(words, key=lambda word: (word.casefold(), word))


def current_word_prefix(text: str, position: int) -> str:
    """Return the identifier prefix immediately before *position*."""

    clamped = max(0, min(position, len(text)))
    match = re.search(r"[A-Za-z_][A-Za-z0-9_]*$", text[:clamped])
    return match.group(0) if match is not None else ""


__all__ = ["WORD_PATTERN", "current_word_prefix", "words_for"]
