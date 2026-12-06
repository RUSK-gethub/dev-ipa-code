"""GUI themes.

Two complete stylesheets are provided: the default dark theme and a light
theme.  Widgets select colours through object names so theme switching does not
require rebuilding the window.  Editor-specific colours (syntax highlighting and
the line-number gutter) live with the editor widgets.
"""

from __future__ import annotations

THEME_NAME = "dark"
THEMES: tuple[str, ...] = ("dark", "light")

_ACTIVITY_STYLES = """
QToolButton[activity="true"] {
    background-color: transparent;
    border: none;
    border-left: 2px solid transparent;
    color: %(muted)s;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

QToolButton[activity="true"]:hover {
    background-color: %(hover)s;
    color: %(text_strong)s;
}

QToolButton[activity="true"]:checked {
    background-color: %(hover)s;
    border-left: 2px solid %(accent)s;
    color: %(text_strong)s;
}
"""

_COMMON_STYLES = """
QMenuBar {
    background-color: %(bar)s;
    border-bottom: 1px solid %(border)s;
}

QMenuBar::item {
    background: transparent;
    padding: 4px 8px;
}

QMenuBar::item:selected {
    background-color: %(hover)s;
}

QMenu {
    background-color: %(bar)s;
    border: 1px solid %(border)s;
}

QMenu::item:selected {
    background-color: %(hover)s;
}

QWidget#sidebar {
    background-color: %(bar)s;
    border-right: 1px solid %(border)s;
}

QLabel#sidebarTitle {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    color: %(text_strong)s;
}

QLabel#sidebarHeading_explorer,
QLabel#sidebarHeading_search,
QLabel#sidebarHeading_source_control,
QLabel#sidebarHeading_extensions,
QLabel#sidebarHeading_build,
QLabel#sidebarHeading_settings {
    font-size: 13px;
    font-weight: 600;
    color: %(text_strong)s;
}

QLabel#sidebarDescription_explorer,
QLabel#sidebarDescription_search,
QLabel#sidebarDescription_source_control,
QLabel#sidebarDescription_extensions,
QLabel#sidebarDescription_build,
QLabel#sidebarDescription_settings,
QLabel#explorerProject,
QLabel#settingsDetail,
QLabel#problemsStatus,
QLabel#problemsDetail,
QLabel#searchStatus,
QLabel#findStatus,
QLabel#terminalStatus,
QLabel#terminalPrompt,
QLabel#terminalEmpty {
    color: %(muted)s;
}

QLabel#terminalTitle {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    color: %(text_strong)s;
}

QLabel#terminalShellLabel {
    font-weight: 600;
    color: %(text_strong)s;
}

QTabWidget#bottomPanelTabs::pane,
QTabWidget#terminalTabs::pane {
    border: none;
    border-top: 1px solid %(border)s;
}

QPlainTextEdit#terminalOutput,
QPlainTextEdit#outputView,
QPlainTextEdit#buildLogView {
    background-color: %(editor_bg)s;
    color: %(text)s;
    border: 1px solid %(border)s;
    selection-background-color: %(selection)s;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
}

QTabWidget#editorArea::pane {
    border: none;
    border-top: 1px solid %(border)s;
}

QTabBar::tab {
    background-color: %(tab)s;
    color: %(muted)s;
    border: none;
    border-right: 1px solid %(border)s;
    padding: 7px 16px;
}

QTabBar::tab:selected {
    background-color: %(editor_bg)s;
    color: %(text_strong)s;
}

QPlainTextEdit#welcomeEditor,
QPlainTextEdit#codeEditor {
    background-color: %(editor_bg)s;
    color: %(text)s;
    border: none;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
    selection-background-color: %(selection)s;
}

QTreeWidget {
    background-color: %(editor_bg)s;
    alternate-background-color: %(bar)s;
    border: 1px solid %(border)s;
    color: %(text)s;
}

QTreeWidget::item:selected {
    background-color: %(selection)s;
    color: %(text_strong)s;
}

QLineEdit,
QComboBox,
QSpinBox {
    background-color: %(editor_bg)s;
    color: %(text)s;
    border: 1px solid %(border)s;
    padding: 4px 6px;
    selection-background-color: %(selection)s;
}

QPushButton {
    background-color: %(bar)s;
    color: %(text)s;
    border: 1px solid %(border)s;
    padding: 5px 10px;
}

QPushButton:hover {
    background-color: %(hover)s;
}

QPushButton:disabled {
    color: %(disabled)s;
}

QCheckBox {
    color: %(text)s;
    spacing: 6px;
}

QSplitter::handle {
    background-color: %(border)s;
}

QSplitter::handle:horizontal {
    width: 1px;
}

QStatusBar {
    background-color: %(bar)s;
    border-top: 1px solid %(border)s;
    color: %(text)s;
}

QStatusBar QLabel {
    padding: 2px 8px;
}

QStatusBar QLabel#versionStatus,
QStatusBar QLabel#cursorStatus {
    color: %(muted)s;
}

QToolTip {
    background-color: %(bar)s;
    color: %(text)s;
    border: 1px solid %(border)s;
}
"""

_DARK_COLOURS = {
    "text": "#d4d4d4",
    "text_strong": "#ffffff",
    "muted": "#a8a8a8",
    "disabled": "#6b6b6b",
    "bar": "#252526",
    "hover": "#2a2d2e",
    "border": "#3c3c3c",
    "tab": "#2d2d2d",
    "editor_bg": "#1e1e1e",
    "selection": "#264f78",
    "accent": "#c8c8c8",
}

_LIGHT_COLOURS = {
    "text": "#1f1f1f",
    "text_strong": "#000000",
    "muted": "#616161",
    "disabled": "#9a9a9a",
    "bar": "#f3f3f3",
    "hover": "#e4e6e8",
    "border": "#d4d4d4",
    "tab": "#ececec",
    "editor_bg": "#ffffff",
    "selection": "#add6ff",
    "accent": "#005fb8",
}

DARK_STYLESHEET = (
    """
QMainWindow,
QWidget {
    background-color: #1e1e1e;
    color: #d4d4d4;
}
"""
    + _ACTIVITY_STYLES % _DARK_COLOURS
    + _COMMON_STYLES % _DARK_COLOURS
)

LIGHT_STYLESHEET = (
    """
QMainWindow,
QWidget {
    background-color: #ffffff;
    color: #1f1f1f;
}
"""
    + _ACTIVITY_STYLES % _LIGHT_COLOURS
    + _COMMON_STYLES % _LIGHT_COLOURS
)

STYLESHEETS: dict[str, str] = {
    "dark": DARK_STYLESHEET,
    "light": LIGHT_STYLESHEET,
}


def stylesheet_for(theme: str) -> str:
    """Return the stylesheet for *theme*, falling back to the dark theme."""

    return STYLESHEETS.get(theme, DARK_STYLESHEET)


__all__ = [
    "DARK_STYLESHEET",
    "LIGHT_STYLESHEET",
    "STYLESHEETS",
    "THEME_NAME",
    "THEMES",
    "stylesheet_for",
]
