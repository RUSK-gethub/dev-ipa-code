"""Vertical IDE-style activity bar along the left edge."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QToolButton, QVBoxLayout, QWidget

from ide.app.activities import activities_for
from ide.i18n import DEFAULT_LANGUAGE, normalise_language
from ide.icons import themed_icon


class ActivityBar(QWidget):
    """Narrow icon column with one checkable button per navigator activity.

    The widget only emits selection changes.  The main window decides which
    sidebar page and status text correspond to the selected activity.  The
    button text is kept for accessibility and existing extensions even though
    the visible presentation is icon-only.
    """

    activity_changed = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
        theme: str = "dark",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("activityBar")
        self.setFixedWidth(46)
        self._language = normalise_language(language)
        self._theme = theme if theme in {"dark", "light"} else "dark"

        self._buttons: dict[str, QToolButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 6, 5, 6)
        layout.setSpacing(4)

        for index, activity in enumerate(activities_for(self._language)):
            button = QToolButton(self)
            button.setObjectName(f"activityButton_{activity.id}")
            button.setText(activity.short_label)
            button.setToolTip(activity.tooltip)
            button.setAccessibleName(activity.label)
            button.setCheckable(True)
            button.setFixedSize(36, 36)
            button.setIconSize(QSize(20, 20))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setProperty("activity", True)
            button.setIcon(
                themed_icon(
                    activity.icon,
                    self._theme,
                    size=20,
                    role="accent" if index == 0 else "text",
                )
            )
            self._group.addButton(button, index)
            self._buttons[activity.id] = button
            button.toggled.connect(lambda _checked: self._refresh_icons())
            layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)

        layout.addStretch(1)
        self._group.idClicked.connect(self._on_id_clicked)
        self.set_activity(activities_for(self._language)[0].id)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def theme(self) -> str:
        """Return the current presentation theme name."""

        return self._theme

    @property
    def current_activity(self) -> str:
        """Return the id of the currently checked activity."""

        for activity_id, button in self._buttons.items():
            if button.isChecked():
                return activity_id
        return activities_for(self._language)[0].id

    def set_activity(self, activity_id: str) -> None:
        """Check the button for *activity_id* without emitting a signal."""

        if activity_id not in self._buttons:
            raise ValueError(f"Unknown activity: {activity_id}")
        self._buttons[activity_id].setChecked(True)
        self._refresh_icons()

    def set_theme(self, theme: str) -> None:
        """Re-tint the icons for *theme*."""

        self._theme = theme if theme in {"dark", "light"} else "dark"
        self._refresh_icons()

    def retranslate(self, language: str) -> None:
        """Update tooltips and accessible names for *language*."""

        self._language = normalise_language(language)
        for activity in activities_for(self._language):
            button = self._buttons.get(activity.id)
            if button is None:
                continue
            button.setText(activity.short_label)
            button.setToolTip(activity.tooltip)
            button.setAccessibleName(activity.label)

    def button(self, activity_id: str) -> QToolButton:
        """Return the button for *activity_id* (used by tests and extensions)."""

        try:
            return self._buttons[activity_id]
        except KeyError as exc:
            raise ValueError(f"Unknown activity: {activity_id}") from exc

    def _refresh_icons(self) -> None:
        for activity in activities_for(self._language):
            button = self._buttons.get(activity.id)
            if button is None:
                continue
            button.setIcon(
                themed_icon(
                    activity.icon,
                    self._theme,
                    size=20,
                    role="accent" if button.isChecked() else "text",
                )
            )

    def _on_id_clicked(self, index: int) -> None:
        activity = activities_for(self._language)[index]
        self.activity_changed.emit(activity.id)


__all__ = ["ActivityBar"]
