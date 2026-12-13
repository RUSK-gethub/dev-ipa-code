from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from ide.icons import (  # noqa: E402
    app_icon,
    file_icon,
    folder_icon,
    themed_icon,
)

_GLYPHS = (
    "activity-explorer",
    "activity-search",
    "activity-source-control",
    "activity-extensions",
    "activity-build",
    "activity-settings",
    "toolbar-open",
    "toolbar-save",
    "toolbar-sidebar",
    "toolbar-inspector",
    "toolbar-bottom-panel",
    "toolbar-terminal",
    "toolbar-analyze",
    "refresh",
    "close",
    "folder",
    "file-generic",
    "plus",
    "output",
    "status-check",
)


def test_every_glyph_renders_in_both_themes(qapp) -> None:
    for theme in ("dark", "light"):
        for name in _GLYPHS:
            assert not themed_icon(name, theme).isNull(), (name, theme)


def test_themed_icon_roles_are_distinct(qapp) -> None:
    accent = themed_icon("activity-build", "dark", role="accent")
    muted = themed_icon("activity-build", "dark", role="muted")

    assert not accent.isNull()
    assert not muted.isNull()
    assert accent.cacheKey() != muted.cacheKey()


def test_file_and_folder_icons_are_available(qapp) -> None:
    assert not file_icon("main.swift", theme="dark").isNull()
    assert not file_icon("main.swift", theme="light").isNull()
    assert not file_icon("unknown.bin", theme="dark").isNull()
    assert not folder_icon(theme="dark").isNull()


def test_file_icons_follow_the_suffix(qapp) -> None:
    swift = file_icon("main.swift", theme="dark")
    python = file_icon("main.py", theme="dark")

    assert not swift.isNull()
    assert not python.isNull()
    assert swift.cacheKey() != python.cacheKey()


def test_application_icon_is_packaged_with_multiple_sizes(qapp) -> None:
    icon = app_icon()

    assert not icon.isNull()
    sizes = {size.width() for size in icon.availableSizes()}
    assert {16, 32, 256}.issubset(sizes)
