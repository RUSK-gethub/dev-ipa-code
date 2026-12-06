"""Regex-based syntax highlighting for the built-in editor.

This is a presentation aid, not a parser.  It recognises comments, strings,
numbers, keywords, common types, and a few language-specific constructs.  It
does not validate source code and it does not produce diagnostics.  Two colour
palettes keep highlighting readable in the dark and light GUI themes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from ide.languages import KEYWORDS, TYPES


@dataclass(frozen=True, slots=True)
class _Rule:
    pattern: re.Pattern[str]
    text_format: QTextCharFormat


@dataclass(frozen=True, slots=True)
class _Formats:
    keyword: QTextCharFormat
    type_name: QTextCharFormat
    string: QTextCharFormat
    comment: QTextCharFormat
    number: QTextCharFormat
    preprocessor: QTextCharFormat
    function: QTextCharFormat
    attribute: QTextCharFormat
    heading: QTextCharFormat
    link: QTextCharFormat
    operator: QTextCharFormat


def _format(color: str, *, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    text_format = QTextCharFormat()
    text_format.setForeground(QColor(color))
    if bold:
        text_format.setFontWeight(QFont.Weight.Bold)
    if italic:
        text_format.setFontItalic(True)
    return text_format


_DARK_FORMATS = _Formats(
    keyword=_format("#c586c0", bold=True),
    type_name=_format("#4ec9b0"),
    string=_format("#ce9178"),
    comment=_format("#6a9955", italic=True),
    number=_format("#b5cea8"),
    preprocessor=_format("#9cdcfe"),
    function=_format("#dcdcaa"),
    attribute=_format("#d7ba7d"),
    heading=_format("#569cd6", bold=True),
    link=_format("#4fc1ff"),
    operator=_format("#d4d4d4"),
)

_LIGHT_FORMATS = _Formats(
    keyword=_format("#af00db", bold=True),
    type_name=_format("#267f99"),
    string=_format("#a31515"),
    comment=_format("#008000", italic=True),
    number=_format("#098658"),
    preprocessor=_format("#0000ff"),
    function=_format("#795e26"),
    attribute=_format("#b26b00"),
    heading=_format("#0000ff", bold=True),
    link=_format("#0563c1"),
    operator=_format("#1f1f1f"),
)

_FORMATS_BY_THEME = {"dark": _DARK_FORMATS, "light": _LIGHT_FORMATS}

_NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b")
_DOUBLE_QUOTED = re.compile(r'"(?:\\.|[^"\\])*"')
_SINGLE_QUOTED = re.compile(r"'(?:\\.|[^'\\])*'")
_IDENTIFIER_CALL = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?=\s*\()")


def _keyword_rule(language: str, formats: _Formats) -> _Rule | None:
    words = KEYWORDS.get(language, ())
    if not words:
        return None
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(word) for word in words) + r")\b")
    return _Rule(pattern, formats.keyword)


def _type_rule(language: str, formats: _Formats) -> _Rule | None:
    words = TYPES.get(language, ())
    if not words:
        return None
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(word) for word in words) + r")\b")
    return _Rule(pattern, formats.type_name)


def _common_rules(formats: _Formats) -> list[_Rule]:
    return [
        _Rule(_NUMBER_PATTERN, formats.number),
        _Rule(_DOUBLE_QUOTED, formats.string),
        _Rule(_SINGLE_QUOTED, formats.string),
    ]


def _c_family_rules(language: str, formats: _Formats) -> list[_Rule]:
    rules: list[_Rule] = []
    keyword = _keyword_rule(language, formats)
    type_rule = _type_rule(language, formats)
    if keyword is not None:
        rules.append(keyword)
    if type_rule is not None:
        rules.append(type_rule)
    rules.extend(
        [
            _Rule(re.compile(r"^\s*#\s*\w+"), formats.preprocessor),
            _Rule(_IDENTIFIER_CALL, formats.function),
            *_common_rules(formats),
            _Rule(re.compile(r"//.*$"), formats.comment),
        ]
    )
    return rules


def _swift_rules(formats: _Formats) -> list[_Rule]:
    rules = [
        _keyword_rule("swift", formats),
        _type_rule("swift", formats),
        _Rule(re.compile(r"@\w+"), formats.attribute),
        _Rule(re.compile(r"#\w+"), formats.preprocessor),
        _Rule(_IDENTIFIER_CALL, formats.function),
        *_common_rules(formats),
        _Rule(re.compile(r"//.*$"), formats.comment),
    ]
    return [rule for rule in rules if rule is not None]


def _objc_rules(formats: _Formats) -> list[_Rule]:
    rules = [
        _keyword_rule("objc", formats),
        _type_rule("objc", formats),
        _Rule(re.compile(r"@\w+"), formats.attribute),
        _Rule(re.compile(r"^\s*#\s*\w+"), formats.preprocessor),
        _Rule(_IDENTIFIER_CALL, formats.function),
        *_common_rules(formats),
        _Rule(re.compile(r"//.*$"), formats.comment),
    ]
    return [rule for rule in rules if rule is not None]


def _rust_rules(formats: _Formats) -> list[_Rule]:
    rules = [
        _keyword_rule("rust", formats),
        _type_rule("rust", formats),
        _Rule(re.compile(r"#!?\[[^\]]*\]"), formats.attribute),
        _Rule(re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*!"), formats.function),
        _Rule(_IDENTIFIER_CALL, formats.function),
        *_common_rules(formats),
        _Rule(re.compile(r"//.*$"), formats.comment),
    ]
    return [rule for rule in rules if rule is not None]


def _python_rules(formats: _Formats) -> list[_Rule]:
    rules = [
        _keyword_rule("python", formats),
        _type_rule("python", formats),
        _Rule(re.compile(r"@\w+"), formats.attribute),
        _Rule(re.compile(r"(?<=def )\w+"), formats.function),
        _Rule(re.compile(r"(?<=class )\w+"), formats.type_name),
        *_common_rules(formats),
        _Rule(re.compile(r"#.*$"), formats.comment),
    ]
    return [rule for rule in rules if rule is not None]


def _toml_rules(formats: _Formats) -> list[_Rule]:
    return [
        _Rule(re.compile(r"^\s*\[\[?[^\]]+\]\]?"), formats.heading),
        _Rule(re.compile(r"^\s*[A-Za-z0-9_.-]+\s*(?==)"), formats.attribute),
        _Rule(re.compile(r"\b(?:true|false)\b"), formats.keyword),
        *_common_rules(formats),
        _Rule(re.compile(r"#.*$"), formats.comment),
    ]


def _json_rules(formats: _Formats) -> list[_Rule]:
    return [
        _Rule(re.compile(r'"(?:\\.|[^"\\])*"(?=\s*:)'), formats.attribute),
        _Rule(re.compile(r"\b(?:true|false|null)\b"), formats.keyword),
        *_common_rules(formats),
    ]


def _markdown_rules(formats: _Formats) -> list[_Rule]:
    return [
        _Rule(re.compile(r"^#{1,6}\s.*$"), formats.heading),
        _Rule(re.compile(r"^\s*```.*$"), formats.preprocessor),
        _Rule(re.compile(r"^\s*>.*$"), formats.comment),
        _Rule(re.compile(r"^\s*[-*+]\s"), formats.operator),
        _Rule(re.compile(r"\*\*[^*\n]+\*\*"), formats.keyword),
        _Rule(re.compile(r"(?<!\*)\*[^*\n]+\*(?!\*)"), formats.type_name),
        _Rule(re.compile(r"`[^`\n]+`"), formats.string),
        _Rule(re.compile(r"\[[^\]\n]+\]\([^)\n]+\)"), formats.link),
    ]


def _yaml_rules(formats: _Formats) -> list[_Rule]:
    return [
        _Rule(re.compile(r"^\s*[A-Za-z0-9_.-]+\s*:"), formats.attribute),
        _Rule(re.compile(r"\b(?:true|false|null|yes|no|on|off)\b"), formats.keyword),
        *_common_rules(formats),
        _Rule(re.compile(r"#.*$"), formats.comment),
    ]


def _shell_rules(language: str, formats: _Formats) -> list[_Rule]:
    rules = [
        _keyword_rule(language, formats),
        _Rule(re.compile(r"\$(?:env:)?\w+"), formats.attribute),
        *_common_rules(formats),
        _Rule(re.compile(r"#.*$"), formats.comment),
    ]
    return [rule for rule in rules if rule is not None]


def _rules_for(language: str, formats: _Formats) -> list[_Rule]:
    if language in {"c", "cpp"}:
        return _c_family_rules(language, formats)
    if language == "objc":
        return _objc_rules(formats)
    if language == "swift":
        return _swift_rules(formats)
    if language == "rust":
        return _rust_rules(formats)
    if language == "python":
        return _python_rules(formats)
    if language == "toml":
        return _toml_rules(formats)
    if language == "json":
        return _json_rules(formats)
    if language == "markdown":
        return _markdown_rules(formats)
    if language == "yaml":
        return _yaml_rules(formats)
    if language in {"shell", "powershell"}:
        return _shell_rules(language, formats)
    return []


class SyntaxHighlighter(QSyntaxHighlighter):
    """Highlight one document using the rules for *language*."""

    def __init__(self, document: QTextDocument, language: str, *, theme: str = "dark") -> None:
        super().__init__(document)
        self.language = language
        self._theme = theme if theme in _FORMATS_BY_THEME else "dark"
        self._formats = _FORMATS_BY_THEME[self._theme]
        self._rules = _rules_for(language, self._formats)
        self._block_comments = language in {"c", "cpp", "objc", "swift", "rust"}

    @property
    def theme(self) -> str:
        return self._theme

    def set_theme(self, theme: str) -> None:
        """Switch colour palettes and repaint the document."""

        selected = theme if theme in _FORMATS_BY_THEME else "dark"
        if selected == self._theme:
            return
        self._theme = selected
        self._formats = _FORMATS_BY_THEME[selected]
        self._rules = _rules_for(self.language, self._formats)
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:  # noqa: N802 - Qt API name
        for rule in self._rules:
            for match in rule.pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), rule.text_format)

        if self._block_comments:
            self._highlight_block_comment(text)
        elif self.language == "python":
            self._highlight_python_strings(text)

    def _highlight_block_comment(self, text: str) -> None:
        self.setCurrentBlockState(0)
        start = 0
        if self.previousBlockState() == 1:
            end = text.find("*/")
            if end < 0:
                self.setFormat(0, len(text), self._formats.comment)
                self.setCurrentBlockState(1)
                return
            self.setFormat(0, end + 2, self._formats.comment)
            start = end + 2

        while start < len(text):
            begin = text.find("/*", start)
            if begin < 0:
                return
            end = text.find("*/", begin + 2)
            if end < 0:
                self.setFormat(begin, len(text) - begin, self._formats.comment)
                self.setCurrentBlockState(1)
                return
            self.setFormat(begin, end + 2 - begin, self._formats.comment)
            start = end + 2

    def _highlight_python_strings(self, text: str) -> None:
        state = self.previousBlockState()
        index = 0
        if state in {2, 3}:
            delimiter = '"""' if state == 2 else "'''"
            end = text.find(delimiter)
            if end < 0:
                self.setFormat(0, len(text), self._formats.string)
                self.setCurrentBlockState(state)
                return
            self.setFormat(0, end + 3, self._formats.string)
            index = end + 3
            self.setCurrentBlockState(0)

        while index < len(text):
            candidates = [
                (position, marker)
                for marker, position in (
                    ('"""', text.find('"""', index)),
                    ("'''", text.find("'''", index)),
                )
                if position >= 0
            ]
            if not candidates:
                return
            begin, delimiter = min(candidates)
            end = text.find(delimiter, begin + 3)
            if end < 0:
                self.setFormat(begin, len(text) - begin, self._formats.string)
                self.setCurrentBlockState(2 if delimiter == '"""' else 3)
                return
            self.setFormat(begin, end + 3 - begin, self._formats.string)
            index = end + 3


__all__ = ["SyntaxHighlighter"]
