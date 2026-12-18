"""Status bar showing activity, project, build, and editor state."""

from __future__ import annotations

from dsap import __version__
from dsap.config import LoadedProject
from PySide6.QtWidgets import QLabel, QStatusBar, QWidget

from ide.app.activities import activity_for
from ide.i18n import (
    DEFAULT_LANGUAGE,
    language_name,
    normalise_language,
    stage_label,
    tr,
)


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
        self._build_mode: str | None = None
        self._build_state = "idle"
        self._build_stage: str | None = None
        self._errors = 0
        self._warnings = 0
        self._encoding_bom: bool | None = None
        self._newline: str | None = None

        self._activity = QLabel("", self)
        self._activity.setObjectName("activityStatus")

        self._message = QLabel("", self)
        self._message.setObjectName("statusMessage")

        self._build_state_label = QLabel("", self)
        self._build_state_label.setObjectName("buildStateStatus")

        self._diagnostics_label = QLabel("", self)
        self._diagnostics_label.setObjectName("diagnosticsStatus")

        self._encoding_label = QLabel("", self)
        self._encoding_label.setObjectName("encodingStatus")

        self._file = QLabel("", self)
        self._file.setObjectName("fileStatus")

        self._cursor = QLabel("", self)
        self._cursor.setObjectName("cursorStatus")

        self._project_label = QLabel("", self)
        self._project_label.setObjectName("projectStatus")

        self._build_mode_label = QLabel("", self)
        self._build_mode_label.setObjectName("buildModeStatus")
        self._build_mode_label.hide()

        self._language_badge = QLabel("", self)
        self._language_badge.setObjectName("languageStatus")

        self._version = QLabel(f"v{__version__}", self)
        self._version.setObjectName("versionStatus")

        self.addWidget(self._activity, 0)
        self.addWidget(self._message, 1)
        self.addWidget(self._build_state_label, 0)
        self.addWidget(self._diagnostics_label, 0)
        self.addWidget(self._encoding_label, 0)
        self.addWidget(self._file, 0)
        self.addWidget(self._cursor, 0)
        self.addWidget(self._project_label, 0)
        self.addWidget(self._build_mode_label, 0)
        self.addWidget(self._language_badge, 0)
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
    def build_mode_text(self) -> str:
        """Return the build toolchain label text."""

        return self._build_mode_label.text() if not self._build_mode_label.isHidden() else ""

    @property
    def build_state_text(self) -> str:
        """Return the build state label text."""

        return self._build_state_label.text()

    @property
    def diagnostics_text(self) -> str:
        """Return the error/warning count label text."""

        return self._diagnostics_label.text()

    @property
    def encoding_text(self) -> str:
        """Return the encoding/newline label text."""

        return self._encoding_label.text()

    @property
    def language_text(self) -> str:
        """Return the interface language badge text."""

        return self._language_badge.text()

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
        self._message.setToolTip(text)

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
        self._cursor.setToolTip(self._cursor.text())

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the project label without hiding configuration errors."""

        self._project = project
        self._project_error = error
        if project is None:
            self.set_build_mode(None)
        self._refresh_project()

    def set_build_mode(self, mode: str | None) -> None:
        """Show the toolchain mode of the last build ("sdk" or "stub")."""

        if mode is None:
            self._build_mode = None
            self._build_mode_label.clear()
            self._build_mode_label.setToolTip("")
            self._build_mode_label.hide()
            return
        self._build_mode = "stub" if mode == "stub" else "sdk"
        key = (
            "status.build_mode_stub"
            if self._build_mode == "stub"
            else "status.build_mode_sdk"
        )
        tooltip_key = (
            "status.build_mode_stub_tooltip"
            if self._build_mode == "stub"
            else "status.build_mode_sdk_tooltip"
        )
        self._build_mode_label.setText(tr(self._language, key))
        self._build_mode_label.setToolTip(tr(self._language, tooltip_key))
        self._build_mode_label.show()

    def set_build_state(self, state: str, *, stage: str | None = None) -> None:
        """Update the build state label ("idle", "running", "succeeded", "failed")."""

        normalised = state if state in {"idle", "running", "succeeded", "failed"} else "idle"
        self._build_state = normalised
        self._build_stage = stage if normalised == "running" else None
        self._refresh_build_state()

    def set_diagnostics_counts(self, errors: int, warnings: int) -> None:
        """Update the error and warning counts from the latest diagnostics."""

        self._errors = max(0, int(errors))
        self._warnings = max(0, int(warnings))
        self._refresh_diagnostics()

    def set_encoding(self, has_bom: bool | None, newline: str | None) -> None:
        """Update the encoding/newline label for the active editor file."""

        self._encoding_bom = has_bom
        self._newline = newline
        self._refresh_encoding()

    def retranslate(self, language: str) -> None:
        """Update static labels for *language* without changing the message."""

        self._language = normalise_language(language)
        self._refresh()
        if self._build_mode is not None:
            self.set_build_mode(self._build_mode)

    def _refresh(self) -> None:
        self._refresh_activity()
        self._refresh_file()
        self.set_cursor_position(self._line, self._column)
        self._refresh_project()
        self._refresh_build_state()
        self._refresh_diagnostics()
        self._refresh_encoding()
        self._refresh_language_badge()

    def _refresh_activity(self) -> None:
        activity = activity_for(self._activity_id, self._language)
        label = activity.label if activity is not None else self._activity_id
        self._activity.setText(label)
        self._activity.setToolTip(label)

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

    def _refresh_build_state(self) -> None:
        if self._build_state == "running" and self._build_stage:
            state_text = tr(
                self._language,
                "status.build_state_running_stage",
                stage=stage_label(self._language, self._build_stage),
            )
        else:
            state_text = tr(self._language, f"status.build_state_{self._build_state}")
        self._build_state_label.setText(
            tr(self._language, "status.build_state", state=state_text)
        )
        self._build_state_label.setToolTip(tr(self._language, "status.build_state_tooltip"))

    def _refresh_diagnostics(self) -> None:
        self._diagnostics_label.setText(
            tr(
                self._language,
                "status.diagnostics_counts",
                errors=self._errors,
                warnings=self._warnings,
            )
        )
        self._diagnostics_label.setToolTip(tr(self._language, "status.diagnostics_tooltip"))

    def _refresh_encoding(self) -> None:
        if self._encoding_bom is None:
            self._encoding_label.setText(tr(self._language, "status.encoding_none"))
            self._encoding_label.setToolTip(
                tr(self._language, "status.encoding_none_tooltip")
            )
            return
        encoding = tr(
            self._language,
            "status.encoding_utf8_bom" if self._encoding_bom else "status.encoding_utf8",
        )
        newline = tr(
            self._language,
            "status.newline_crlf" if self._newline == "\r\n" else "status.newline_lf",
        )
        self._encoding_label.setText(
            tr(
                self._language,
                "status.encoding_newline",
                encoding=encoding,
                newline=newline,
            )
        )
        self._encoding_label.setToolTip(tr(self._language, "status.encoding_tooltip"))

    def _refresh_language_badge(self) -> None:
        self._language_badge.setText(tr(self._language, "status.language_badge", language=self._language.upper()))
        self._language_badge.setToolTip(
            tr(
                self._language,
                "status.language_tooltip",
                language=language_name(self._language),
            )
        )


__all__ = ["StatusBar"]
