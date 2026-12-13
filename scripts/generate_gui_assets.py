"""Generate the GUI SVG icon set and Windows application icon.

This is a one-off development helper; the generated assets are committed and
the runtime only reads them.
"""

from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "ide" / "resources" / "icons"
RESOURCES = ROOT / "ide" / "resources"

SVG_HEADER = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="1.6" stroke-linecap="round" '
    'stroke-linejoin="round">'
)

ICONS_SOURCE: dict[str, str] = {
    "activity-explorer": """
  <path d="M3.5 6.5h6l2 2h9v10a1.5 1.5 0 0 1-1.5 1.5h-14A1.5 1.5 0 0 1 3.5 18.5v-12z"/>
  <path d="M3.5 9.5h17"/>
""",
    "activity-search": """
  <circle cx="10.5" cy="10.5" r="6"/>
  <path d="m15.2 15.2 5 5"/>
""",
    "activity-source-control": """
  <circle cx="6" cy="5" r="2.2"/>
  <circle cx="6" cy="19" r="2.2"/>
  <circle cx="18" cy="9" r="2.2"/>
  <path d="M6 7.2v9.6M8.2 5h4.3A3.3 3.3 0 0 1 15.8 8.3V9M18 11.2v2.3a3 3 0 0 1-3 3H8.2"/>
""",
    "activity-extensions": """
  <rect x="4" y="4" width="6" height="6" rx="1.4"/>
  <rect x="14" y="4" width="6" height="6" rx="1.4"/>
  <rect x="4" y="14" width="6" height="6" rx="1.4"/>
  <path d="M17 14v6M14 17h6"/>
""",
    "activity-build": """
  <path d="M14.7 5.1a1 1 0 0 0-1.4 0l-1.7 1.7 3.6 3.6 1.7-1.7a1 1 0 0 0 0-1.4l-2.2-2.2z"/>
  <path d="m12.2 7.6-6.9 6.9a2.7 2.7 0 1 0 3.8 3.8l6.9-6.9"/>
""",
    "activity-settings": """
  <circle cx="12" cy="12" r="3.1"/>
  <path d="M19.2 14.7a1.7 1.7 0 0 0 .3 1.9l.1.1-2.1 2.1-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-3v-.2a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1-2.1-2.1.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.6-1H4.9v-3h.3a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1 2.1-2.1.1.1a1.7 1.7 0 0 0 1.9.3 1.7 1.7 0 0 0 1-1.6V4.9h3v.3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1 2.1 2.1-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.3v3h-.3a1.7 1.7 0 0 0-1.6 1z"/>
""",
    "toolbar-sidebar": """
  <rect x="3.5" y="4.5" width="17" height="15" rx="2"/>
  <path d="M9.2 4.5v15"/>
""",
    "toolbar-inspector": """
  <rect x="3.5" y="4.5" width="17" height="15" rx="2"/>
  <path d="M14.8 4.5v15"/>
""",
    "toolbar-bottom-panel": """
  <rect x="3.5" y="4.5" width="17" height="15" rx="2"/>
  <path d="M3.5 14.3h17"/>
""",
    "toolbar-terminal": """
  <rect x="3.5" y="4.5" width="17" height="15" rx="2"/>
  <path d="m7 10 2.4 2L7 14M12.4 14h4.2"/>
""",
    "toolbar-open": """
  <path d="M3.5 6.5h6l2 2h9v10a1.5 1.5 0 0 1-1.5 1.5h-14A1.5 1.5 0 0 1 3.5 18.5v-12z"/>
  <path d="M12 11v5M9.5 13.5 12 11l2.5 2.5"/>
""",
    "toolbar-save": """
  <path d="M12 3.8v10.4M8.5 10.7 12 14.2l3.5-3.5"/>
  <path d="M4.8 15.5v2.7a1.5 1.5 0 0 0 1.5 1.5h11.4a1.5 1.5 0 0 0 1.5-1.5v-2.7"/>
""",
    "toolbar-analyze": """
  <circle cx="10.2" cy="10.2" r="5.7"/>
  <path d="m14.7 14.7 5.1 5.1M7.7 10.3l1.7 1.7 3.2-3.7"/>
""",
    "refresh": """
  <path d="M19.2 8.6A8 8 0 1 0 20 12"/>
  <path d="M19.7 4.7v4.3h-4.3"/>
""",
    "chevron-right": """
  <path d="m9.5 6.5 5.5 5.5-5.5 5.5"/>
""",
    "close": """
  <path d="m6.5 6.5 11 11M17.5 6.5l-11 11"/>
""",
    "folder": """
  <path d="M3.5 6.5h6l2 2h9v10a1.5 1.5 0 0 1-1.5 1.5h-14A1.5 1.5 0 0 1 3.5 18.5v-12z"/>
  <path d="M3.5 9.5h17"/>
""",
    "file-generic": """
  <path d="M6 3.5h7l5 5v12H6z"/>
  <path d="M13 3.5v5h5M9 13h6M9 16.5h4.5"/>
""",
    "plus": """
  <path d="M12 4.5v15M4.5 12h15"/>
""",
    "output": """
  <path d="M5.5 4.5h13v15h-13z"/>
  <path d="M8.5 8h7M8.5 11.5h7M8.5 15h4.5"/>
""",
    "status-check": """
  <circle cx="12" cy="12" r="8.2"/>
  <path d="m8.2 12.2 2.5 2.5 5.1-5.5"/>
""",
}

APP_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="background" x1="28" y1="18" x2="228" y2="240" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#3d9bff"/>
      <stop offset="0.55" stop-color="#0a6cf0"/>
      <stop offset="1" stop-color="#0044ad"/>
    </linearGradient>
    <linearGradient id="glow" x1="128" y1="8" x2="128" y2="190" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.28"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <filter id="shadow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#002c73" flood-opacity="0.35"/>
    </filter>
  </defs>
  <rect x="8" y="8" width="240" height="240" rx="54" fill="url(#background)"/>
  <rect x="8" y="8" width="240" height="240" rx="54" fill="url(#glow)"/>
  <g filter="url(#shadow)">
    <path d="M128 48 204 88v80l-76 40-76-40V88z" fill="#ffffff" fill-opacity="0.10" stroke="#ffffff" stroke-width="9" stroke-linejoin="round"/>
    <path d="M52 88l76 40 76-40M128 128v80" fill="none" stroke="#ffffff" stroke-width="9" stroke-linejoin="round"/>
    <path d="M77 100l51 27 51-27" fill="none" stroke="#ffffff" stroke-width="9" stroke-opacity="0.55" stroke-linejoin="round"/>
  </g>
  <circle cx="193" cy="62" r="25" fill="#ff9f0a"/>
  <path d="M193 49v20M184 61l9 9 9-9" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def render_svg(svg: str, size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not renderer.isValid():
        raise RuntimeError("Generated SVG is invalid")
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter)
    painter.end()
    return image


def write_ico(images: list[tuple[int, bytes]], destination: Path) -> None:
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries = bytearray()
    payload = bytearray()
    for size, data in images:
        dimension = 0 if size >= 256 else size
        entries += struct.pack(
            "<BBBBHHII",
            dimension,
            dimension,
            0,
            0,
            1,
            32,
            len(data),
            offset,
        )
        payload += data
        offset += len(data)
    destination.write_bytes(header + bytes(entries) + bytes(payload))


def main() -> None:
    ICONS.mkdir(parents=True, exist_ok=True)
    for name, body in ICONS_SOURCE.items():
        document = f"{SVG_HEADER}\n{body}</svg>\n"
        (ICONS / f"{name}.svg").write_text(document, encoding="utf-8")

    (RESOURCES / "app-icon.svg").write_text(APP_ICON_SVG, encoding="utf-8")
    app = render_svg(APP_ICON_SVG, 256)
    app.save(str(RESOURCES / "app.png"), "PNG")
    ico_images: list[tuple[int, bytes]] = []
    for size in (16, 24, 32, 48, 64, 128, 256):
        image = render_svg(APP_ICON_SVG, size)
        buffer = QByteArray()
        from PySide6.QtCore import QBuffer, QIODevice

        qbuffer = QBuffer(buffer)
        qbuffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(qbuffer, "PNG")
        qbuffer.close()
        ico_images.append((size, bytes(buffer.data())))
    write_ico(ico_images, RESOURCES / "app.ico")


if __name__ == "__main__":
    main()
