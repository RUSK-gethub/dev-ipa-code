"""Problems page: project diagnostics from the shared analyzer."""

from __future__ import annotations

from dsap.build.models import BuildDiagnostic
from dsap.config import LoadedProject
from dsap.core.errors import DsapError
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStyle,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ide.diagnostics import ProjectDiagnostics, collect_diagnostics

_SEVERITY_LABELS = {"error": "Error", "warning": "Warning", "info": "Info"}
_SEVERITY_ICONS = {
    "error": QStyle.StandardPixmap.SP_MessageBoxCritical,
    "warning": QStyle.StandardPixmap.SP_MessageBoxWarning,
    "info": QStyle.StandardPixmap.SP_MessageBoxInformation,
}


class ProblemsPanel(QWidget):
    """Show project-level analysis errors and warnings.

    Diagnostics come from :func:`dsap.build.analyzer.analyze_project`; the GUI
    does not duplicate build logic and does not claim compiler validation.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("problemsPage")
        self._project: LoadedProject | None = None
        self._diagnostics: tuple[BuildDiagnostic, ...] = ()

        self.description = QLabel(
            "Project analysis reports configuration and source-discovery "
            "problems. Diagnostics are project-level: compiling, linking, and "
            "GUI build execution are not performed here. Use the integrated "
            "terminal or the tested CLI for build commands.",
            self,
        )
        self.description.setObjectName("sidebarDescription_build")
        self.description.setWordWrap(True)

        self.status_label = QLabel("Open a project to run project analysis.", self)
        self.status_label.setObjectName("problemsStatus")
        self.status_label.setWordWrap(True)

        self.tree = QTreeWidget(self)
        self.tree.setObjectName("problemsTree")
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Severity", "Code", "Message"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setColumnWidth(0, 80)
        self.tree.setColumnWidth(1, 190)
        self.tree.currentItemChanged.connect(self._on_current_item_changed)

        self.detail_label = QLabel("", self)
        self.detail_label.setObjectName("problemsDetail")
        self.detail_label.setWordWrap(True)
        self.detail_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.refresh_button = QPushButton("Run Analysis", self)
        self.refresh_button.setObjectName("refreshProblems")
        self.refresh_button.clicked.connect(self.refresh)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.addWidget(self.refresh_button)
        controls.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.description)
        layout.addLayout(controls)
        layout.addWidget(self.status_label)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.detail_label)

        self._set_enabled(False)

    @property
    def diagnostics(self) -> tuple[BuildDiagnostic, ...]:
        return self._diagnostics

    def set_project(self, project: LoadedProject | None) -> None:
        """Set the project and refresh its diagnostics."""

        self._project = project
        if project is None:
            self._diagnostics = ()
            self.tree.clear()
            self.detail_label.clear()
            self.status_label.setText("Open a project to run project analysis.")
            self._set_enabled(False)
            return
        self._set_enabled(True)
        self.refresh()

    def _set_enabled(self, enabled: bool) -> None:
        self.refresh_button.setEnabled(enabled)
        self.tree.setEnabled(enabled)

    def refresh(self) -> ProjectDiagnostics | None:
        """Run the shared analyzer and repopulate the view."""

        if self._project is None:
            return None
        try:
            result = collect_diagnostics(self._project)
        except DsapError as exc:
            self._diagnostics = ()
            self.tree.clear()
            self.detail_label.setText(exc.message)
            self.status_label.setText(f"Project analysis failed: {exc.message}")
            return None

        self._diagnostics = result.diagnostics
        self._populate(result)
        return result

    def _populate(self, result: ProjectDiagnostics) -> None:
        self.tree.clear()
        self.detail_label.clear()
        for diagnostic in result.diagnostics:
            item = QTreeWidgetItem(
                [
                    _SEVERITY_LABELS.get(diagnostic.severity, diagnostic.severity),
                    diagnostic.code,
                    diagnostic.message,
                ]
            )
            icon = _SEVERITY_ICONS.get(diagnostic.severity)
            if icon is not None:
                item.setIcon(0, self.style().standardIcon(icon))
            details = diagnostic.message
            if diagnostic.hint:
                details = f"{details}\n\nHint: {diagnostic.hint}"
            details = f"{details}\n\nStage: {diagnostic.stage}"
            item.setToolTip(0, details)
            item.setToolTip(2, details)
            item.setData(0, Qt.ItemDataRole.UserRole, diagnostic)
            self.tree.addTopLevelItem(item)

        if result.diagnostics:
            self.status_label.setText(result.summary)
        else:
            self.status_label.setText(f"No problems found. {result.summary}")
        self.tree.resizeColumnToContents(2)
        if self.tree.columnWidth(2) > 420:
            self.tree.setColumnWidth(2, 420)

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        previous: QTreeWidgetItem | None,
    ) -> None:
        del previous
        if current is None:
            self.detail_label.clear()
            return
        diagnostic = current.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(diagnostic, BuildDiagnostic):
            self.detail_label.clear()
            return
        text = diagnostic.message
        if diagnostic.hint:
            text = f"{text}\n\nHint: {diagnostic.hint}"
        self.detail_label.setText(f"{text}\n\nStage: {diagnostic.stage}")


__all__ = ["ProblemsPanel"]
