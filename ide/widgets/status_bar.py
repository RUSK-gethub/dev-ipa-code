"""Status bar showing activity, message, project, and version state."""

from __future__ import annotations

from dsap import __version__
from dsap.config import LoadedProject
from PySide6.QtWidgets import QLabel, QStatusBar, QWidget


class StatusBar(QStatusBar):
    """Bottom status bar for the Phase 8 GUI."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("statusBar")
        self.setSizeGripEnabled(True)

        self._activity = QLabel("Explorer", self)
        self._activity.setObjectName("activityStatus")

        self._message = QLabel("Ready", self)
        self._message.setObjectName("statusMessage")

        self._file = QLabel("No file", self)
        self._file.setObjectName("fileStatus")

        self._cursor = QLabel("Ln 1, Col 1", self)
        self._cursor.setObjectName("cursorStatus")

        self._project = QLabel("No project", self)
        self._project.setObjectName("projectStatus")

        self._version = QLabel(f"v{__version__}", self)
        self._version.setObjectName("versionStatus")

        self.addWidget(self._activity, 0)
        self.addWidget(self._message, 1)
        self.addWidget(self._file, 0)
        self.addWidget(self._cursor, 0)
        self.addWidget(self._project, 0)
        self.addPermanentWidget(self._version, 0)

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

        return self._project.text()

    @property
    def version_text(self) -> str:
        """Return the version label text."""

        return self._version.text()

    def set_activity(self, label: str) -> None:
        """Update the active activity label."""

        self._activity.setText(label)

    def set_message(self, text: str) -> None:
        """Update the status message."""

        self._message.setText(text)

    def set_file(self, path: str | None) -> None:
        """Update the open-file label and tooltip."""

        if path:
            self._file.setText(path.replace("\\", "/").rsplit("/", 1)[-1])
            self._file.setToolTip(path)
        else:
            self._file.setText("No file")
            self._file.setToolTip("No file is open in the editor")

    def set_cursor_position(self, line: int, column: int) -> None:
        """Update the one-based cursor position label."""

        self._cursor.setText(f"Ln {line}, Col {column}")

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the project label without hiding configuration errors."""

        if project is not None:
            self._project.setText(f"Project: {project.config.project.name}")
            self._project.setToolTip(str(project.root))
        elif error is not None:
            self._project.setText("Project: invalid configuration")
            self._project.setToolTip(error)
        else:
            self._project.setText("No project")
            self._project.setToolTip("No dsap.toml found from the current directory")


__all__ = ["StatusBar"]
