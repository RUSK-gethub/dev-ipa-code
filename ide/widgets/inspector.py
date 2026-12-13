"""Right-hand Xcode-style inspector panel."""

from __future__ import annotations

from pathlib import Path

from dsap.config import LoadedProject
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr
from ide.icons import themed_icon
from ide.languages import LANGUAGE_LABELS


class InspectorPane(QWidget):
    """Read-only file and project inspector.

    The panel is deliberately honest: it shows metadata the GUI actually knows
    instead of pretending to expose build settings or debug state that is not
    implemented yet.
    """

    hide_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
        theme: str = "dark",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("inspectorPane")
        self.setMinimumWidth(260)
        self.setMaximumWidth(460)
        self._language = normalise_language(language)
        self._theme = theme if theme in {"dark", "light"} else "dark"
        self._project: LoadedProject | None = None
        self._project_error: str | None = None
        self._file_path: Path | None = None
        self._file_language = "text"
        self._file_lines = 0
        self._file_modified = False
        self._file_has_bom = False

        self.title_label = QLabel(self)
        self.title_label.setObjectName("inspectorTitle")

        self.close_button = QToolButton(self)
        self.close_button.setObjectName("inspectorCloseButton")
        self.close_button.setAutoRaise(True)
        self.close_button.setIconSize(QSize(14, 14))
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.clicked.connect(lambda: self.hide_requested.emit())

        header = QHBoxLayout()
        header.setContentsMargins(12, 8, 8, 6)
        header.setSpacing(4)
        header.addWidget(self.title_label)
        header.addStretch(1)
        header.addWidget(self.close_button)

        self.file_section_label = QLabel(self)
        self.file_section_label.setObjectName("inspectorSection")

        self.path_key = QLabel(self)
        self.path_key.setObjectName("inspectorKey")
        self.path_value = QLabel("", self)
        self.path_value.setObjectName("inspectorValue")
        self.path_value.setWordWrap(True)
        self.path_value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.language_key = QLabel(self)
        self.language_key.setObjectName("inspectorKey")
        self.language_value = QLabel("", self)
        self.language_value.setObjectName("inspectorValue")

        self.lines_key = QLabel(self)
        self.lines_key.setObjectName("inspectorKey")
        self.lines_value = QLabel("", self)
        self.lines_value.setObjectName("inspectorValue")

        self.encoding_key = QLabel(self)
        self.encoding_key.setObjectName("inspectorKey")
        self.encoding_value = QLabel("", self)
        self.encoding_value.setObjectName("inspectorValue")

        self.state_key = QLabel(self)
        self.state_key.setObjectName("inspectorKey")
        self.state_value = QLabel("", self)
        self.state_value.setObjectName("inspectorValue")

        self.file_form = QWidget(self)
        form = QFormLayout(self.file_form)
        form.setContentsMargins(12, 0, 12, 8)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow(self.path_key, self.path_value)
        form.addRow(self.language_key, self.language_value)
        form.addRow(self.lines_key, self.lines_value)
        form.addRow(self.encoding_key, self.encoding_value)
        form.addRow(self.state_key, self.state_value)

        self.empty_label = QLabel(self)
        self.empty_label.setObjectName("inspectorValue")
        self.empty_label.setWordWrap(True)
        self.empty_label.setContentsMargins(12, 0, 12, 10)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        self.project_section_label = QLabel(self)
        self.project_section_label.setObjectName("inspectorSection")

        self.project_name_key = QLabel(self)
        self.project_name_key.setObjectName("inspectorKey")
        self.project_name_value = QLabel("", self)
        self.project_name_value.setObjectName("inspectorValue")
        self.project_name_value.setWordWrap(True)

        self.project_root_key = QLabel(self)
        self.project_root_key.setObjectName("inspectorKey")
        self.project_root_value = QLabel("", self)
        self.project_root_value.setObjectName("inspectorValue")
        self.project_root_value.setWordWrap(True)
        self.project_root_value.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        self.project_form = QWidget(self)
        project_form = QFormLayout(self.project_form)
        project_form.setContentsMargins(12, 0, 12, 12)
        project_form.setHorizontalSpacing(10)
        project_form.setVerticalSpacing(6)
        project_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        project_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        project_form.addRow(self.project_name_key, self.project_name_value)
        project_form.addRow(self.project_root_key, self.project_root_value)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(header)
        layout.addWidget(self._separator())
        layout.addWidget(self.file_section_label)
        layout.addWidget(self.file_form)
        layout.addWidget(self.empty_label)
        layout.addWidget(self._separator())
        layout.addWidget(self.project_section_label)
        layout.addWidget(self.project_form)
        layout.addStretch(1)

        self.set_project(None, None)
        self.set_file(None)
        self.retranslate(self._language)

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame()
        line.setObjectName("inspectorSeparator")
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Plain)
        return line

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def theme(self) -> str:
        """Return the current presentation theme name."""

        return self._theme

    @property
    def title_text(self) -> str:
        return self.title_label.text()

    @property
    def path_text(self) -> str:
        return self.path_value.text()

    @property
    def language_text(self) -> str:
        return self.language_value.text()

    @property
    def lines_text(self) -> str:
        return self.lines_value.text()

    @property
    def encoding_text(self) -> str:
        return self.encoding_value.text()

    @property
    def project_text(self) -> str:
        return self.project_name_value.text()

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the project section."""

        self._project = project
        self._project_error = error
        self._refresh_project()

    def set_file(
        self,
        path: Path | None,
        *,
        language: str = "text",
        line_count: int = 0,
        modified: bool = False,
        has_bom: bool = False,
    ) -> None:
        """Update the file section from the active editor."""

        self._file_path = path
        self._file_language = language
        self._file_lines = line_count
        self._file_modified = modified
        self._file_has_bom = has_bom
        self._refresh_file()

    def set_theme(self, theme: str) -> None:
        """Re-tint the close button for *theme*."""

        self._theme = theme if theme in {"dark", "light"} else "dark"
        self.close_button.setIcon(themed_icon("close", self._theme, size=14))

    def retranslate(self, language: str) -> None:
        """Update every label for *language*."""

        self._language = normalise_language(language)
        self.title_label.setText(tr(self._language, "inspector.title"))
        self.file_section_label.setText(tr(self._language, "inspector.file_section"))
        self.project_section_label.setText(tr(self._language, "inspector.project_section"))
        self.path_key.setText(tr(self._language, "inspector.path"))
        self.language_key.setText(tr(self._language, "inspector.language"))
        self.lines_key.setText(tr(self._language, "inspector.lines"))
        self.encoding_key.setText(tr(self._language, "inspector.encoding"))
        self.state_key.setText(tr(self._language, "inspector.state"))
        self.project_name_key.setText(tr(self._language, "inspector.project_name"))
        self.project_root_key.setText(tr(self._language, "inspector.project_root"))
        self.empty_label.setText(
            tr(self._language, "inspector.no_selection")
            + "\n\n"
            + tr(self._language, "inspector.no_selection_detail")
        )
        self.close_button.setToolTip(tr(self._language, "inspector.close_tooltip"))
        self._refresh_file()
        self._refresh_project()

    def _refresh_file(self) -> None:
        if self._file_path is None:
            self.path_value.setText("")
            self.language_value.setText("")
            self.lines_value.setText("")
            self.encoding_value.setText("")
            self.state_value.setText("")
            self.file_form.hide()
            self.empty_label.show()
            return
        self.empty_label.hide()
        self.file_form.show()
        display_path = self._file_path.as_posix()
        self.path_value.setText(display_path)
        self.path_value.setToolTip(str(self._file_path))
        self.language_value.setText(LANGUAGE_LABELS.get(self._file_language, self._file_language))
        self.lines_value.setText(str(self._file_lines))
        self.encoding_value.setText(
            tr(
                self._language,
                "inspector.utf8_bom" if self._file_has_bom else "inspector.utf8",
            )
        )
        self.state_value.setText(
            tr(
                self._language,
                "inspector.modified" if self._file_modified else "inspector.saved",
            )
        )

    def _refresh_project(self) -> None:
        if self._project is not None:
            self.project_name_value.setText(self._project.config.project.name)
            self.project_root_value.setText(self._project.root.as_posix())
            self.project_root_value.setToolTip(str(self._project.root))
            return
        self.project_name_value.setText(
            tr(
                self._language,
                "inspector.invalid_project"
                if self._project_error is not None
                else "inspector.no_project",
            )
        )
        self.project_root_value.setText("\u2014")
        self.project_root_value.setToolTip(
            self._project_error
            if self._project_error is not None
            else tr(self._language, "inspector.no_project")
        )


__all__ = ["InspectorPane"]
