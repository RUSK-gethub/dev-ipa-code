"""Sidebar with one page per Activity Bar entry."""

from __future__ import annotations

from dsap import __version__
from dsap.config import LoadedProject
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QStackedWidget, QVBoxLayout, QWidget

from ide.app.activities import ACTIVITIES, ACTIVITY_BY_ID


class Sidebar(QWidget):
    """Contextual sidebar.

    Phase 7 provides the page container and honest status text.  File trees,
    search results, source-control views, extension management, and GUI build
    output are later-phase features.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setMinimumWidth(180)
        self.setMaximumWidth(480)

        self._pages: dict[str, QWidget] = {}
        self._title = QLabel("Explorer", self)
        self._title.setObjectName("sidebarTitle")
        self._title.setContentsMargins(12, 10, 12, 6)

        self._stack = QStackedWidget(self)
        self._stack.setObjectName("sidebarStack")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._title)
        layout.addWidget(self._stack, 1)

        for activity in ACTIVITIES:
            self._pages[activity.id] = self._create_page(
                activity.id, activity.label, activity.description
            )
            self._stack.addWidget(self._pages[activity.id])

        self.set_activity(ACTIVITIES[0].id)

    def _create_page(self, activity_id: str, label: str, description: str) -> QWidget:
        page = QWidget(self._stack)
        page.setObjectName(f"sidebarPage_{activity_id}")
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(12, 8, 12, 12)
        page_layout.setSpacing(8)

        heading = QLabel(label, page)
        heading.setObjectName(f"sidebarHeading_{activity_id}")
        page_layout.addWidget(heading)

        body = QLabel(description, page)
        body.setObjectName(f"sidebarDescription_{activity_id}")
        body.setWordWrap(True)
        page_layout.addWidget(body)

        if activity_id == "explorer":
            project_label = QLabel(page)
            project_label.setObjectName("explorerProject")
            project_label.setWordWrap(True)
            project_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            page_layout.addWidget(project_label)
        elif activity_id == "settings":
            detail = QLabel(
                f"Dev ipa code {__version__}\nTheme: dark (fixed in Phase 7)",
                page,
            )
            detail.setObjectName("settingsDetail")
            detail.setWordWrap(True)
            page_layout.addWidget(detail)

        page_layout.addStretch(1)
        return page

    @property
    def current_activity(self) -> str:
        """Return the id of the visible page."""

        current = self._stack.currentWidget()
        for activity_id, page in self._pages.items():
            if page is current:
                return activity_id
        return ACTIVITIES[0].id

    def set_activity(self, activity_id: str) -> None:
        """Show the page for *activity_id*."""

        if activity_id not in ACTIVITY_BY_ID:
            raise ValueError(f"Unknown activity: {activity_id}")
        activity = ACTIVITY_BY_ID[activity_id]
        self._title.setText(activity.label)
        self._stack.setCurrentWidget(self._pages[activity_id])

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the Explorer page with project information.

        A missing project is normal when the GUI is started outside a project;
        it is not treated as an error.  A malformed ``dsap.toml`` is reported
        as configuration error text instead of being hidden.
        """

        label = self._pages["explorer"].findChild(QLabel, "explorerProject")
        if label is None:  # pragma: no cover - widget construction guarantees it
            return

        if project is not None:
            config = project.config
            text = (
                f"Project: {config.project.name}\n"
                f"Bundle: {config.project.bundle_id}\n"
                f"Target: iOS {config.target.minimum_version}\n"
                f"Root: {project.root}"
            )
        elif error is not None:
            text = f"Project configuration error:\n{error}"
        else:
            text = (
                "No dsap.toml found.\n"
                "Run 'dsap init NAME' or start the GUI from a project directory."
            )
        label.setText(text)


__all__ = ["Sidebar"]
