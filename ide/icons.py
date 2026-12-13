"""Theme-aware GUI icons.

The monochrome toolbar and navigator glyphs are packaged as SVG templates with
``{color}`` placeholders so one asset can follow the dark and light themes.
File icons are painted from the file suffix, which keeps the icon set compact
without depending on the operating system's shell image list.
"""

from __future__ import annotations

from functools import lru_cache
from importlib.resources import as_file, files
from pathlib import Path

from PySide6.QtCore import QByteArray, QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ide import resources as _resources
from ide.themes import theme_colours

DEFAULT_ICON_SIZE = 18

_SUFFIX_COLOURS: dict[str, str] = {
    ".swift": "#f05138",
    ".c": "#5c6bc0",
    ".h": "#7986cb",
    ".cc": "#00599c",
    ".cpp": "#00599c",
    ".cxx": "#00599c",
    ".c++": "#00599c",
    ".hh": "#4f83cc",
    ".hpp": "#4f83cc",
    ".hxx": "#4f83cc",
    ".h++": "#4f83cc",
    ".m": "#438eff",
    ".mm": "#438eff",
    ".rs": "#dea584",
    ".py": "#3776ab",
    ".pyi": "#3776ab",
    ".toml": "#9c4221",
    ".json": "#c9a227",
    ".md": "#519aba",
    ".markdown": "#519aba",
    ".yaml": "#cb4b4b",
    ".yml": "#cb4b4b",
    ".sh": "#4eaa25",
    ".bash": "#4eaa25",
    ".zsh": "#4eaa25",
    ".ps1": "#5391fe",
    ".psm1": "#5391fe",
    ".plist": "#8e8e93",
    ".entitlements": "#8e8e93",
    ".storyboard": "#ff9f0a",
    ".xib": "#ff9f0a",
    ".xcconfig": "#8e8e93",
    ".txt": "#8e8e93",
}


@lru_cache(maxsize=128)
def _icon_svg(name: str) -> str:
    resource = files(_resources).joinpath("icons", f"{name}.svg")
    return resource.read_text(encoding="utf-8")


def _render_svg(svg: str, *, size: int, colour: str, accent: str) -> QIcon:
    document = svg.replace("{color}", colour).replace("{accent}", accent)
    renderer = QSvgRenderer(QByteArray(document.encode("utf-8")))
    if not renderer.isValid():
        return QIcon()

    icon = QIcon()
    for scale in (1, 2):
        pixels = size * scale
        pixmap = QPixmap(pixels, pixels)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        renderer.render(painter)
        painter.end()
        pixmap.setDevicePixelRatio(scale)
        icon.addPixmap(pixmap)
    return icon


@lru_cache(maxsize=256)
def themed_icon(
    name: str,
    theme: str = "dark",
    *,
    size: int = DEFAULT_ICON_SIZE,
    role: str = "text",
) -> QIcon:
    """Return *name* tinted for *theme*.

    ``role`` selects one of the theme colours: ``text``, ``muted``, ``accent``,
    ``green``, or ``orange``.
    """

    colours = theme_colours(theme)
    colour = colours.get(role, colours["text"])
    return _render_svg(
        _icon_svg(name),
        size=size,
        colour=colour,
        accent=colours["accent"],
    )


def _document_path() -> QPainterPath:
    path = QPainterPath()
    path.moveTo(2.4, 1.6)
    path.lineTo(10.1, 1.6)
    path.lineTo(13.8, 5.3)
    path.lineTo(13.8, 14.4)
    path.lineTo(2.4, 14.4)
    path.closeSubpath()
    return path


def _paint_file_icon(suffix: str, theme: str, size: int) -> QIcon:
    colours = theme_colours(theme)
    accent = _SUFFIX_COLOURS.get(suffix, colours["muted"])
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(size / 16.0, size / 16.0)

    document = _document_path()
    painter.setPen(QPen(QColor(colours["muted"]), 0.8))
    painter.setBrush(QColor(colours["editor_bg"]))
    painter.drawPath(document)

    fold = QPainterPath()
    fold.moveTo(10.1, 1.7)
    fold.lineTo(13.7, 5.3)
    fold.lineTo(10.1, 5.3)
    fold.closeSubpath()
    painter.setPen(QPen(Qt.PenStyle.NoPen))
    painter.setBrush(QColor(accent))
    painter.drawPath(fold)

    painter.setPen(QPen(QColor(accent), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(4.6, 8.0), QPointF(4.6, 12.6))
    painter.end()
    return QIcon(pixmap)


@lru_cache(maxsize=256)
def _file_icon_cached(suffix: str, theme: str, size: int) -> QIcon:
    return _paint_file_icon(suffix, theme, size)


def file_icon(
    path: str | Path,
    *,
    theme: str = "dark",
    size: int = 16,
) -> QIcon:
    """Return a colour-coded document icon for *path*."""

    return _file_icon_cached(Path(path).suffix.lower(), theme, size)


def folder_icon(*, theme: str = "dark", size: int = 16) -> QIcon:
    """Return the folder glyph used by the Explorer."""

    return themed_icon("folder", theme, size=size)


def app_icon() -> QIcon:
    """Return the Windows application icon, falling back to the PNG asset."""

    for name in ("app.ico", "app.png"):
        resource = files(_resources).joinpath(name)
        try:
            with as_file(resource) as path:
                icon = QIcon(str(path))
        except (FileNotFoundError, OSError):
            continue
        if not icon.isNull():
            return icon
    return QIcon()


__all__ = [
    "DEFAULT_ICON_SIZE",
    "app_icon",
    "file_icon",
    "folder_icon",
    "themed_icon",
]
