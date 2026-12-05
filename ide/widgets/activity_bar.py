"""Vertical Activity Bar with one checkable button per activity."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QToolButton, QVBoxLayout, QWidget

from ide.app.activities import ACTIVITIES, ACTIVITY_BY_ID


class ActivityBar(QWidget):
    """Narrow vertical navigation bar.

    The widget only emits selection changes.  The main window decides which
    sidebar page and status text correspond to the selected activity.
    """

    activity_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("activityBar")
        self.setFixedWidth(56)

        self._buttons: dict[str, QToolButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 6)
        layout.setSpacing(2)

        for index, activity in enumerate(ACTIVITIES):
            button = QToolButton(self)
            button.setObjectName(f"activityButton_{activity.id}")
            button.setText(activity.short_label)
            button.setToolTip(activity.tooltip)
            button.setAccessibleName(activity.label)
            button.setCheckable(True)
            button.setFixedSize(48, 44)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setProperty("activity", True)
            self._group.addButton(button, index)
            self._buttons[activity.id] = button
            layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)

        layout.addStretch(1)
        self._group.idClicked.connect(self._on_id_clicked)
        self.set_activity(ACTIVITIES[0].id)

    @property
    def current_activity(self) -> str:
        """Return the id of the currently checked activity."""

        for activity_id, button in self._buttons.items():
            if button.isChecked():
                return activity_id
        return ACTIVITIES[0].id

    def set_activity(self, activity_id: str) -> None:
        """Check the button for *activity_id* without emitting a signal."""

        if activity_id not in ACTIVITY_BY_ID:
            raise ValueError(f"Unknown activity: {activity_id}")
        self._buttons[activity_id].setChecked(True)

    def button(self, activity_id: str) -> QToolButton:
        """Return the button for *activity_id* (used by tests and extensions)."""

        try:
            return self._buttons[activity_id]
        except KeyError as exc:
            raise ValueError(f"Unknown activity: {activity_id}") from exc

    def _on_id_clicked(self, index: int) -> None:
        activity = ACTIVITIES[index]
        self.activity_changed.emit(activity.id)


__all__ = ["ActivityBar"]
