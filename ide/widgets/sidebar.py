"""Sidebar with one page per Activity Bar entry."""

from __future__ import annotations

from dsap.build import BuildRunner
from dsap.config import LoadedProject
from dsap.extensions import ExtensionManager
from PySide6.QtWidgets import QLabel, QStackedWidget, QVBoxLayout, QWidget

from ide.app.activities import ACTIVITIES, activity_for
from ide.i18n import DEFAULT_LANGUAGE, normalise_language
from ide.settings import GuiSettings
from ide.widgets.explorer import ExplorerPage
from ide.widgets.extensions_page import ExtensionsPage
from ide.widgets.problems_panel import ProblemsPanel
from ide.widgets.search_panel import SearchPanel
from ide.widgets.settings_page import SettingsPage


class Sidebar(QWidget):
    """Contextual sidebar with functional Explorer, Search, Extensions, Build, and Settings pages.

    Source Control remains an honest placeholder for a later phase.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        settings: GuiSettings | None = None,
        extension_manager: ExtensionManager | None = None,
        build_runner: BuildRunner | None = None,
        language: str = DEFAULT_LANGUAGE,
        theme: str = "dark",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setMinimumWidth(220)
        self.setMaximumWidth(520)
        self._language = normalise_language(language)
        self._theme = theme if theme in {"dark", "light"} else "dark"

        self._title = QLabel("", self)
        self._title.setObjectName("sidebarTitle")
        self._title.setContentsMargins(12, 10, 12, 6)

        self._stack = QStackedWidget(self)
        self._stack.setObjectName("sidebarStack")

        self.explorer = ExplorerPage(
            self._stack,
            language=self._language,
            theme=self._theme,
        )
        self.search_panel = SearchPanel(self._stack, language=self._language)
        self.problems = ProblemsPanel(
            self._stack,
            build_runner=build_runner,
            language=self._language,
        )
        self.settings_page = SettingsPage(settings, self._stack)
        self.extensions_page = ExtensionsPage(
            extension_manager or ExtensionManager(),
            self._stack,
            language=self._language,
        )

        self._pages: dict[str, QWidget] = {
            "explorer": self.explorer,
            "search": self.search_panel,
            "extensions": self.extensions_page,
            "build": self.problems,
            "settings": self.settings_page,
        }
        self._placeholder_labels: dict[str, tuple[QLabel, QLabel]] = {}
        for activity in ACTIVITIES:
            if activity.id in self._pages:
                continue
            self._pages[activity.id] = self._create_placeholder(
                activity.id,
                activity.label,
                activity.description,
            )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._title)
        layout.addWidget(self._stack, 1)

        for activity in ACTIVITIES:
            self._stack.addWidget(self._pages[activity.id])

        self.set_activity(ACTIVITIES[0].id)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def title_text(self) -> str:
        """Return the visible sidebar heading."""

        return self._title.text()

    @property
    def theme(self) -> str:
        """Return the current presentation theme name."""

        return self._theme

    def set_theme(self, theme: str) -> None:
        """Propagate a theme change to pages that paint their own icons."""

        self._theme = theme if theme in {"dark", "light"} else "dark"
        self.explorer.set_theme(self._theme)

    def _create_placeholder(self, activity_id: str, label: str, description: str) -> QWidget:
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
        page_layout.addStretch(1)
        self._placeholder_labels[activity_id] = (heading, body)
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

        activity = activity_for(activity_id, self._language)
        if activity is None:
            raise ValueError(f"Unknown activity: {activity_id}")
        self._title.setText(activity.label)
        self._stack.setCurrentWidget(self._pages[activity_id])

    def retranslate(self, language: str) -> None:
        """Update every page for *language*."""

        self._language = normalise_language(language)
        self.explorer.retranslate(self._language)
        self.search_panel.retranslate(self._language)
        self.problems.retranslate(self._language)
        self.settings_page.retranslate(self._language)
        self.extensions_page.retranslate(self._language)
        for activity_id, (heading, body) in self._placeholder_labels.items():
            activity = activity_for(activity_id, self._language)
            if activity is None:
                continue
            heading.setText(activity.label)
            body.setText(activity.description)
        self.set_activity(self.current_activity)

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update every project-aware page.

        A missing project is normal when the GUI is started outside a project;
        it is not treated as an error.  A malformed ``dsap.toml`` is reported as
        configuration error text instead of being hidden.
        """

        self.explorer.set_project(project, error)
        self.search_panel.set_project(project)
        self.problems.set_project(project)


__all__ = ["Sidebar"]
