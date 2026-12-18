"""Xcode-inspired GUI themes.

Two complete stylesheets are provided: the default dark theme and a light
theme.  Widgets select colours through object names so theme switching does not
require rebuilding the window.  Editor-specific colours (syntax highlighting and
the line-number gutter) live with the editor widgets.
"""

from __future__ import annotations

THEME_NAME = "dark"
THEMES: tuple[str, ...] = ("dark", "light")

_DARK_COLOURS = {
    "window": "#14161b",
    "text": "#e2e4e9",
    "text_strong": "#ffffff",
    "muted": "#9aa1ad",
    "disabled": "#5c626e",
    "bar": "#1a1d24",
    "toolbar": "#222630",
    "activity_bg": "#0f1115",
    "panel_bg": "#171a20",
    "hover": "#2c313c",
    "selected": "#2b3b52",
    "border": "#303540",
    "tab": "#1d2027",
    "editor_bg": "#1e222b",
    "field": "#262b35",
    "selection": "#26518a",
    "accent": "#3b9eff",
    "green": "#4ec97a",
    "orange": "#ffb454",
    "scroll": "#454b59",
}

_LIGHT_COLOURS = {
    "window": "#eef0f4",
    "text": "#1d1d1f",
    "text_strong": "#000000",
    "muted": "#5f6672",
    "disabled": "#9ba1ab",
    "bar": "#f5f6f8",
    "toolbar": "#f8f9fb",
    "activity_bg": "#e4e7ed",
    "panel_bg": "#f0f2f5",
    "hover": "#e4e7ec",
    "selected": "#d5e5fa",
    "border": "#cfd4dc",
    "tab": "#e9ecf0",
    "editor_bg": "#ffffff",
    "field": "#ffffff",
    "selection": "#b8daff",
    "accent": "#0066cc",
    "green": "#1f7a3a",
    "orange": "#a85b00",
    "scroll": "#bfc4cc",
}

_ACTIVITY_STYLES = """
QWidget#activityBar {
    background-color: %(activity_bg)s;
    border-right: 1px solid %(border)s;
}

QToolButton[activity="true"] {
    background-color: transparent;
    border: none;
    border-radius: 5px;
    color: %(muted)s;
    padding: 3px;
}

QToolButton[activity="true"]:hover {
    background-color: %(hover)s;
    color: %(text_strong)s;
}

QToolButton[activity="true"]:checked {
    background-color: %(selected)s;
    color: %(accent)s;
}
"""

_COMMON_STYLES = """
QMainWindow,
QDialog {
    background-color: %(window)s;
}

QWidget {
    color: %(text)s;
    font-family: "Segoe UI", "Yu Gothic UI", "Meiryo", sans-serif;
}

QLabel#buildProgressLabel,
QLabel#bottomProblemsSummary {
    color: %(muted)s;
}

QProgressBar#buildProgress {
    background-color: %(field)s;
    border: 1px solid %(border)s;
    border-radius: 4px;
}

QProgressBar#buildProgress::chunk {
    background-color: %(accent)s;
    border-radius: 3px;
}

QLabel#problemsErrorBadge {
    background-color: #c94a4a;
    border-radius: 7px;
    color: #ffffff;
    font-size: 10px;
    font-weight: 700;
    min-height: 14px;
    min-width: 14px;
    padding: 0 4px;
}

QLabel#problemsWarningBadge {
    background-color: #d9a21b;
    border-radius: 7px;
    color: #1b1b1b;
    font-size: 10px;
    font-weight: 700;
    min-height: 14px;
    min-width: 14px;
    padding: 0 4px;
}

QMenuBar {
    background-color: %(toolbar)s;
    border-bottom: 1px solid %(border)s;
    padding: 1px 4px;
}

QMenuBar::item {
    background: transparent;
    border-radius: 4px;
    padding: 4px 8px;
}

QMenuBar::item:selected {
    background-color: %(hover)s;
}

QMenu {
    background-color: %(toolbar)s;
    border: 1px solid %(border)s;
    border-radius: 6px;
    padding: 4px;
}

QMenu::item {
    border-radius: 4px;
    padding: 5px 24px 5px 20px;
}

QMenu::item:selected {
    background-color: %(accent)s;
    color: #ffffff;
}

QMenu::separator {
    background-color: %(border)s;
    height: 1px;
    margin: 4px 8px;
}

QToolBar#mainToolBar {
    background-color: %(toolbar)s;
    border: none;
    border-bottom: 1px solid %(border)s;
    padding: 5px 10px;
    spacing: 4px;
}

QToolBar#mainToolBar::separator {
    background-color: %(border)s;
    width: 1px;
    margin: 6px 4px;
}

QToolBar#mainToolBar QToolButton {
    background-color: transparent;
    border: none;
    border-radius: 5px;
    padding: 5px;
}

QToolBar#mainToolBar QToolButton:hover {
    background-color: %(hover)s;
}

QToolBar#mainToolBar QToolButton:checked {
    background-color: %(selected)s;
}

QWidget#navigator {
    background-color: %(bar)s;
    border-right: 1px solid %(border)s;
}

QWidget#sidebar {
    background-color: transparent;
    border: none;
}

QWidget#bottomPanel {
    background-color: %(panel_bg)s;
    border-top: 1px solid %(border)s;
}

QWidget#buildLogControls QToolButton {
    background-color: %(field)s;
    border: 1px solid %(border)s;
    border-radius: 4px;
    color: %(text)s;
    padding: 2px 8px;
}

QWidget#buildLogControls QToolButton:hover {
    background-color: %(hover)s;
}

QLabel#sidebarTitle {
    color: %(text_strong)s;
    font-size: 12px;
    font-weight: 600;
    padding: 9px 12px 3px 12px;
}

QLabel#sidebarHeading_explorer,
QLabel#sidebarHeading_search,
QLabel#sidebarHeading_source_control,
QLabel#sidebarHeading_extensions,
QLabel#sidebarHeading_build,
QLabel#sidebarHeading_settings {
    color: %(text_strong)s;
    font-size: 13px;
    font-weight: 600;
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

QWidget#jumpBar {
    background-color: %(field)s;
    border: 1px solid %(border)s;
    border-radius: 7px;
}

QWidget#jumpBar QToolButton {
    background-color: transparent;
    border: none;
    border-radius: 4px;
    color: %(text)s;
    padding: 2px 5px;
}

QWidget#jumpBar QToolButton:hover {
    background-color: %(hover)s;
}

QLabel#jumpBarMuted,
QLabel#jumpBarSeparator {
    color: %(muted)s;
}

QLabel#toolbarStatus {
    color: %(muted)s;
    font-size: 11px;
    padding: 0 6px;
}

QLabel#inspectorTitle {
    color: %(text_strong)s;
    font-size: 12px;
    font-weight: 600;
}

QLabel#inspectorSection {
    color: %(muted)s;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.6px;
}

QLabel#inspectorKey {
    color: %(muted)s;
}

QLabel#inspectorValue {
    color: %(text)s;
}

QWidget#inspectorPane {
    background-color: %(bar)s;
    border-left: 1px solid %(border)s;
}

QFrame#inspectorSeparator {
    background-color: %(border)s;
    border: none;
    max-height: 1px;
}

QTabWidget#bottomPanelTabs::pane,
QTabWidget#terminalTabs::pane {
    border: none;
    border-top: 1px solid %(border)s;
}

QTabWidget#bottomPanelTabs QTabBar::tab,
QTabWidget#terminalTabs QTabBar::tab {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid transparent;
    color: %(muted)s;
    margin: 0 2px;
    padding: 5px 9px;
}

QTabWidget#bottomPanelTabs QTabBar::tab:selected,
QTabWidget#terminalTabs QTabBar::tab:selected {
    border-bottom: 1px solid %(accent)s;
    color: %(text_strong)s;
}

QTabWidget#bottomPanelTabs QTabBar::tab:hover,
QTabWidget#terminalTabs QTabBar::tab:hover {
    background-color: %(hover)s;
    border-radius: 4px;
}

QPlainTextEdit#terminalOutput,
QPlainTextEdit#outputView,
QPlainTextEdit#buildLogView {
    background-color: %(editor_bg)s;
    border: 1px solid %(border)s;
    border-radius: 5px;
    color: %(text)s;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
    selection-background-color: %(selection)s;
}

QTabWidget#editorArea::pane {
    background-color: %(editor_bg)s;
    border: none;
    border-top: 1px solid %(border)s;
}

QTabWidget#editorArea QTabBar {
    background-color: %(bar)s;
}

QTabWidget#editorArea QTabBar::tab {
    background-color: transparent;
    border: none;
    border-radius: 5px;
    color: %(muted)s;
    margin: 4px 2px 0 0;
    padding: 5px 11px;
}

QTabWidget#editorArea QTabBar::tab:selected {
    background-color: %(editor_bg)s;
    color: %(text_strong)s;
}

QTabWidget#editorArea QTabBar::tab:hover:!selected {
    background-color: %(hover)s;
}

QToolButton#editorTabCloseButton {
    background: transparent;
    border: none;
    border-radius: 3px;
    margin: 0 1px 0 0;
    padding: 0;
}

QToolButton#editorTabCloseButton:hover {
    background-color: %(hover)s;
}

QPlainTextEdit#welcomeEditor,
QPlainTextEdit#codeEditor {
    background-color: %(editor_bg)s;
    border: none;
    color: %(text)s;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
    selection-background-color: %(selection)s;
}

QTreeWidget {
    background-color: transparent;
    border: none;
    color: %(text)s;
}

QTreeWidget::item {
    border-radius: 4px;
    padding: 3px 2px;
}

QTreeWidget::item:hover {
    background-color: %(hover)s;
}

QTreeWidget::item:selected {
    background-color: %(selected)s;
    color: %(text_strong)s;
}

QLineEdit,
QComboBox,
QSpinBox {
    background-color: %(field)s;
    border: 1px solid %(border)s;
    border-radius: 5px;
    color: %(text)s;
    padding: 4px 6px;
    selection-background-color: %(selection)s;
}

QLineEdit:focus,
QComboBox:focus,
QSpinBox:focus {
    border: 1px solid %(accent)s;
}

QComboBox::drop-down {
    border: none;
    width: 18px;
}

QComboBox QAbstractItemView {
    background-color: %(field)s;
    border: 1px solid %(border)s;
    selection-background-color: %(selection)s;
    selection-color: %(text_strong)s;
}

QPushButton {
    background-color: %(field)s;
    border: 1px solid %(border)s;
    border-radius: 5px;
    color: %(text)s;
    padding: 5px 10px;
}

QPushButton:hover {
    background-color: %(hover)s;
}

QPushButton:pressed {
    background-color: %(selected)s;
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

QSplitter::handle:hover {
    background-color: %(accent)s;
}

QSplitter::handle:horizontal {
    width: 4px;
}

QSplitter::handle:vertical {
    height: 4px;
}

QScrollBar:vertical {
    background: transparent;
    margin: 2px;
    width: 10px;
}

QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}

QScrollBar::handle:vertical,
QScrollBar::handle:horizontal {
    background-color: %(scroll)s;
    border-radius: 4px;
    min-height: 20px;
    min-width: 20px;
}

QScrollBar::add-line,
QScrollBar::sub-line,
QScrollBar::add-page,
QScrollBar::sub-page {
    background: none;
    border: none;
    height: 0;
    width: 0;
}

QStatusBar {
    background-color: %(toolbar)s;
    border-top: 1px solid %(border)s;
    color: %(text)s;
}

QStatusBar::item {
    border: none;
}

QStatusBar QLabel {
    padding: 2px 8px;
}

QStatusBar QLabel#versionStatus,
QStatusBar QLabel#cursorStatus,
QStatusBar QLabel#encodingStatus,
QStatusBar QLabel#languageStatus,
QStatusBar QLabel#diagnosticsStatus {
    color: %(muted)s;
}

QStatusBar QLabel#buildModeStatus {
    background-color: %(selected)s;
    border-radius: 4px;
    color: %(text_strong)s;
    font-weight: 600;
    padding: 0 6px;
}

QStatusBar QLabel#languageStatus {
    font-weight: 600;
}

QToolTip {
    background-color: %(toolbar)s;
    border: 1px solid %(border)s;
    border-radius: 4px;
    color: %(text)s;
    padding: 4px 6px;
}
"""

DARK_STYLESHEET = _ACTIVITY_STYLES % _DARK_COLOURS + _COMMON_STYLES % _DARK_COLOURS
LIGHT_STYLESHEET = _ACTIVITY_STYLES % _LIGHT_COLOURS + _COMMON_STYLES % _LIGHT_COLOURS

STYLESHEETS: dict[str, str] = {
    "dark": DARK_STYLESHEET,
    "light": LIGHT_STYLESHEET,
}


def stylesheet_for(theme: str) -> str:
    """Return the stylesheet for *theme*, falling back to the dark theme."""

    return STYLESHEETS.get(theme, DARK_STYLESHEET)


def theme_colours(theme: str) -> dict[str, str]:
    """Return the colour map used by *theme* and its icons."""

    return _LIGHT_COLOURS if theme == "light" else _DARK_COLOURS


__all__ = [
    "DARK_STYLESHEET",
    "LIGHT_STYLESHEET",
    "STYLESHEETS",
    "THEME_NAME",
    "THEMES",
    "stylesheet_for",
    "theme_colours",
]
