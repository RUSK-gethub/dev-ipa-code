"""GUI themes.

The Phase 7 foundation ships one neutral dark theme.  Theme switching is a
later-phase feature; keeping the stylesheet here avoids duplicating colours in
individual widgets.
"""

from __future__ import annotations

DARK_STYLESHEET = """
QMainWindow,
QWidget {
    background-color: #1e1e1e;
    color: #d4d4d4;
}

QMenuBar {
    background-color: #252526;
    border-bottom: 1px solid #3c3c3c;
}

QMenuBar::item {
    background: transparent;
    padding: 4px 8px;
}

QMenuBar::item:selected {
    background-color: #2a2d2e;
}

QMenu {
    background-color: #252526;
    border: 1px solid #3c3c3c;
}

QMenu::item:selected {
    background-color: #2a2d2e;
}

QToolButton[activity="true"] {
    background-color: transparent;
    border: none;
    border-left: 2px solid transparent;
    color: #9d9d9d;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

QToolButton[activity="true"]:hover {
    background-color: #2a2d2e;
    color: #e6e6e6;
}

QToolButton[activity="true"]:checked {
    background-color: #2a2d2e;
    border-left: 2px solid #c8c8c8;
    color: #ffffff;
}

QWidget#sidebar {
    background-color: #252526;
    border-right: 1px solid #3c3c3c;
}

QLabel#sidebarTitle {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    color: #cccccc;
}

QLabel#sidebarHeading_explorer,
QLabel#sidebarHeading_search,
QLabel#sidebarHeading_source_control,
QLabel#sidebarHeading_extensions,
QLabel#sidebarHeading_build,
QLabel#sidebarHeading_settings {
    font-size: 13px;
    font-weight: 600;
    color: #e6e6e6;
}

QLabel#sidebarDescription_explorer,
QLabel#sidebarDescription_search,
QLabel#sidebarDescription_source_control,
QLabel#sidebarDescription_extensions,
QLabel#sidebarDescription_build,
QLabel#sidebarDescription_settings,
QLabel#explorerProject,
QLabel#settingsDetail {
    color: #a8a8a8;
}

QTabWidget#editorArea::pane {
    border: none;
    border-top: 1px solid #3c3c3c;
}

QTabBar::tab {
    background-color: #2d2d2d;
    color: #a8a8a8;
    border: none;
    border-right: 1px solid #3c3c3c;
    padding: 7px 16px;
}

QTabBar::tab:selected {
    background-color: #1e1e1e;
    color: #ffffff;
}

QPlainTextEdit#welcomeEditor {
    background-color: #1e1e1e;
    color: #d4d4d4;
    border: none;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
    selection-background-color: #264f78;
}

QSplitter::handle {
    background-color: #3c3c3c;
}

QSplitter::handle:horizontal {
    width: 1px;
}

QStatusBar {
    background-color: #252526;
    border-top: 1px solid #3c3c3c;
    color: #cccccc;
}

QStatusBar QLabel {
    padding: 2px 8px;
}

QStatusBar QLabel#versionStatus {
    color: #9d9d9d;
}
"""

THEME_NAME = "dark"

__all__ = ["DARK_STYLESHEET", "THEME_NAME"]
