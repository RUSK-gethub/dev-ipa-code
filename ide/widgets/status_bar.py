"""Status bar showing activity, message, project, and version state."""

from __future__ import annotations

from dsap import __version__
from dsap.config import LoadedProject
from PySide6.QtWidgets import QLabel, QStatusBar, QWidget

from ide.app.activities import activity_for
from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr


class StatusBar(QStatusBar):
    """Bottom status bar for the GUI."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("statusBar")
        self.setSizeGripEnabled(True)
        self._language = normalise_language(language)
        self._activity_id = "explorer"
        self._file_path: str | None = None
        self._line = 1
        self._column = 1
        self._project: LoadedProject | None = None
        self._project_error: str | None = None

        self._activity = QLabel("", self)
        self._activity.setObjectName("activityStatus")

        self._message = QLabel("", self)
        self._message.setObjectName("statusMessage")

        self._file = QLabel("", self)
        self._file.setObjectName("fileStatus")

        self._cursor = QLabel("", self)
        self._cursor.setObjectName("cursorStatus")

        self._project_label = QLabel("", self)
        self._project_label.setObjectName("projectStatus")

        self._version = QLabel(f"v{__version__}", self)
        self._version.setObjectName("versionStatus")

        self.addWidget(self._activity, 0)
        self.addWidget(self._message, 1)
        self.addWidget(self._file, 0)
        self.addWidget(self._cursor, 0)
        self.addWidget(self._project_label, 0)
        self.addPermanentWidget(self._version, 0)

        self.set_message(tr(self._language, "status.ready"))
        self._refresh()

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def activity_text(self) -> str:
        """Return the activity label text."""

        return self._activity.text()

    @property
    def message_text(self) -> str:
        """Return the status message text."""

        return self._message.text()

    @property
    def file_text(self) -> str:
        """Return the open-file label text."""

        return self._file.text()

    @property
    def cursor_text(self) -> str:
        """Return the cursor position label text."""

        return self._cursor.text()

    @property
    def project_text(self) -> str:
        """Return the project label text."""

        return self._project_label.text()

    @property
    def version_text(self) -> str:
        """Return the version label text."""

        return self._version.text()

    def set_activity(self, activity_id: str) -> None:
        """Update the active activity by id."""

        self._activity_id = activity_id
        self._refresh_activity()

    def set_message(self, text: str) -> None:
        """Update the status message."""

        self._message.setText(text)

    def set_file(self, path: str | None) -> None:
        """Remember the open-file path and refresh the label."""

        self._file_path = path
        self._refresh_file()

    def set_cursor_position(self, line: int, column: int) -> None:
        """Update the one-based cursor position label."""

        self._line = line
        self._column = column
        self._cursor.setText(
            tr(
                self._language,
                "status.cursor",
                line=self._line,
                column=self._column,
            )
        )

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the project label without hiding configuration errors."""

        self._project = project
        self._project_error = error
        self._refresh_project()

    def retranslate(self, language: str) -> None:
        """Update static labels for *language* without changing the message."""

        self._language = normalise_language(language)
        self._refresh()

    def _refresh(self) -> None:
        self._refresh_activity()
        self._refresh_file()
        self.set_cursor_position(self._line, self._column)
        self._refresh_project()

    def _refresh_activity(self) -> None:
        activity = activity_for(self._activity_id, self._language)
        self._activity.setText(activity.label if activity is not None else self._activity_id)

    def _refresh_file(self) -> None:
        if self._file_path:
            self._file.setText(self._file_path.replace("\\", "/").rsplit("/", 1)[-1])
            self._file.setToolTip(self._file_path)
        else:
            self._file.setText(tr(self._language, "status.no_file"))
            self._file.setToolTip(tr(self._language, "status.no_file_tooltip"))

    def _refresh_project(self) -> None:
        if self._project is not None:
            self._project_label.setText(
                tr(
                    self._language,
                    "status.project",
                    name=self._project.config.project.name,
                )
            )
            self._project_label.setToolTip(str(self._project.root))
        elif self._project_error is not None:
            self._project_label.setText(tr(self._language, "status.project_invalid"))
            self._project_label.setToolTip(self._project_error)
        else:
            self._project_label.setText(tr(self._language, "status.no_project"))
            self._project_label.setToolTip(tr(self._language, "status.no_project_tooltip"))


__all__ = ["StatusBar"]
