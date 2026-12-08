"""Build page: shared build execution and project diagnostics."""

from __future__ import annotations

from dsap.build import (
    BuildDiagnostic,
    BuildEvent,
    BuildRequest,
    BuildRun,
    BuildRunner,
    run_build,
)
from dsap.config import LoadedProject
from dsap.core.errors import DsapError
from PySide6.QtCore import Qt, Signal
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

from ide.build_worker import BuildWorker
from ide.diagnostics import collect_diagnostics

_SEVERITY_LABELS = {"error": "Error", "warning": "Warning", "info": "Info"}
_SEVERITY_ICONS = {
    "error": QStyle.StandardPixmap.SP_MessageBoxCritical,
    "warning": QStyle.StandardPixmap.SP_MessageBoxWarning,
    "info": QStyle.StandardPixmap.SP_MessageBoxInformation,
}


def _run_status(run: BuildRun) -> str:
    """Return a short, factual status line for a finished run."""

    if run.outcome == "analysis-complete":
        return (
            f"Analysis complete: {len(run.analysis.sources)} source file(s), "
            f"{len(run.blockers)} toolchain blocker(s)."
        )
    if run.outcome == "blocked":
        return f"Build blocked: {len(run.errors)} error(s), {len(run.warnings)} warning(s)."
    if run.outcome == "not-implemented":
        return "Build stopped at an unimplemented stage."
    if run.outcome == "compile-complete":
        return (
            f"Compilation complete: {run.object_count} object file(s). Linking was not attempted."
        )
    if run.outcome == "link-complete":
        return "Executable linked. App-bundle assembly did not complete."
    if run.outcome == "app-bundle-complete":
        return "App bundle assembled. No IPA was produced."
    if run.outcome == "ipa-complete":
        path = run.ipa_result.ipa_path if run.ipa_result is not None else None
        return f"Unsigned IPA packaged: {path}. Code signing was not performed."
    if run.outcome == "build-complete":
        return "Build completed."
    return f"Build finished with outcome {run.outcome}."


def _run_message(run: BuildRun) -> str:
    """Return the Status Bar message for a finished run."""

    if run.errors:
        return f"Build finished with {len(run.errors)} error(s)"
    if run.outcome == "ipa-complete":
        return "Unsigned IPA packaged; signing was not performed"
    if run.outcome == "analysis-complete":
        return "Build analysis complete"
    if run.outcome == "compile-complete":
        return f"Compiled {run.object_count} object file(s); linking was not attempted"
    return f"Build finished: {run.outcome}"


def _diagnostics_summary(run: BuildRun) -> str:
    return (
        f"{len(run.errors)} error(s), {len(run.warnings)} warning(s) from the last "
        f"{run.mode}; {run.object_count} object(s)."
    )


class ProblemsPanel(QWidget):
    """Run the shared build core and show its diagnostics.

    Analysis and build execution use :class:`dsap.build.BuildRequest` and
    :func:`dsap.build.run_build`; the panel only renders events and results.  It
    never compiles, links, packages, or signs on its own.
    """

    status_message = Signal(str)
    build_started = Signal(str)
    build_log = Signal(str)
    build_finished = Signal(object)
    show_log_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        build_runner: BuildRunner | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("problemsPage")
        self._project: LoadedProject | None = None
        self._diagnostics: tuple[BuildDiagnostic, ...] = ()
        self._build_runner = build_runner or run_build
        self._worker: BuildWorker | None = None

        self.description = QLabel(
            "Analyze the project or run the shared build pipeline. Analyze "
            "validates configuration, sources, languages, and dependencies "
            "without compiling. Build compiles, links, assembles, and packages "
            "an unsigned IPA when the required Apple-compatible toolchain is "
            "available. Signing is never performed.",
            self,
        )
        self.description.setObjectName("sidebarDescription_build")
        self.description.setWordWrap(True)

        self.build_status = QLabel("Open a project to analyze or build.", self)
        self.build_status.setObjectName("buildStatus")
        self.build_status.setWordWrap(True)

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

        self.refresh_button = QPushButton("Refresh Diagnostics", self)
        self.refresh_button.setObjectName("refreshProblems")
        self.refresh_button.clicked.connect(self.refresh)

        self.analyze_button = QPushButton("Analyze", self)
        self.analyze_button.setObjectName("analyzeProject")
        self.analyze_button.clicked.connect(self.start_analysis)

        self.build_button = QPushButton("Build", self)
        self.build_button.setObjectName("buildProject")
        self.build_button.clicked.connect(self.start_build)

        self.show_log_button = QPushButton("Build Log", self)
        self.show_log_button.setObjectName("showBuildLog")
        self.show_log_button.clicked.connect(self.show_log_requested)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.addWidget(self.refresh_button)
        controls.addWidget(self.analyze_button)
        controls.addWidget(self.build_button)
        controls.addWidget(self.show_log_button)
        controls.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.description)
        layout.addLayout(controls)
        layout.addWidget(self.build_status)
        layout.addWidget(self.status_label)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.detail_label)

        self._update_controls()

    @property
    def diagnostics(self) -> tuple[BuildDiagnostic, ...]:
        return self._diagnostics

    @property
    def is_running(self) -> bool:
        """Return True while a build or analysis worker is active."""

        return self._worker is not None

    def set_project(self, project: LoadedProject | None) -> None:
        """Set the project and refresh its diagnostics."""

        self._project = project
        if project is None:
            self._diagnostics = ()
            self.tree.clear()
            self.detail_label.clear()
            self.status_label.setText("Open a project to run project analysis.")
            self._set_build_status("Open a project to analyze or build.")
            self._update_controls()
            return
        self._set_build_status("Ready to analyze or build.")
        self._update_controls()
        self.refresh()

    def _update_controls(self) -> None:
        available = self._project is not None
        running = self.is_running
        self.refresh_button.setEnabled(available and not running)
        self.analyze_button.setEnabled(available and not running)
        self.build_button.setEnabled(available and not running)
        self.tree.setEnabled(available)

    def _set_build_status(self, text: str) -> None:
        self.build_status.setText(text)

    def start_analysis(self) -> bool:
        """Run the shared pipeline in analysis mode."""

        return self.start_run(analyze_only=True)

    def start_build(self) -> bool:
        """Run the full shared build pipeline."""

        return self.start_run(analyze_only=False)

    def start_run(self, *, analyze_only: bool) -> bool:
        """Start one analysis or build run in a background thread."""

        if self._project is None:
            self._set_build_status("Open a project before starting a build.")
            self.status_message.emit("No project is loaded")
            return False
        if self._worker is not None:
            self.status_message.emit("A build is already running")
            return False

        request = BuildRequest(project_root=self._project.root, analyze_only=analyze_only)
        worker = BuildWorker(request, self._build_runner, self)
        worker.progress.connect(self._on_event)
        worker.succeeded.connect(self._on_succeeded)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._on_worker_finished)
        worker.finished.connect(worker.deleteLater)
        self._worker = worker

        label = "build analysis" if analyze_only else "build"
        self._set_build_status(f"Running {label}...")
        self.build_started.emit("analysis" if analyze_only else "build")
        self.status_message.emit(f"Started {label}")
        self._update_controls()
        worker.start()
        return True

    def _on_event(self, event: object) -> None:
        if not isinstance(event, BuildEvent):
            return
        text = self._format_event(event)
        if text:
            self.build_log.emit(text)
        if event.kind == "stage" and event.stage is not None:
            self._set_build_status(f"Stage {event.stage.name}: {event.stage.status}")

    def _on_succeeded(self, result: object) -> None:
        if not isinstance(result, BuildRun):
            return
        self.set_diagnostics(result.diagnostics, summary=_diagnostics_summary(result))
        self._set_build_status(_run_status(result))
        self.status_message.emit(_run_message(result))
        self.build_finished.emit(result)

    def _on_failed(self, message: str, hint: str) -> None:
        text = f"ERROR: {message}\n"
        if hint:
            text += f"Hint: {hint}\n"
        self.build_log.emit(text)
        self._diagnostics = ()
        self.tree.clear()
        self.detail_label.clear()
        self.status_label.setText(f"Build failed: {message}")
        self._set_build_status(f"Build failed: {message}")
        self.status_message.emit("Build failed")

    def _on_worker_finished(self) -> None:
        self._worker = None
        self._update_controls()

    @staticmethod
    def _format_event(event: BuildEvent) -> str:
        if event.kind == "stage" and event.stage is not None:
            stage = event.stage
            return f"[{stage.status.upper()}] {stage.name}: {stage.message}\n"
        if event.kind == "diagnostic" and event.diagnostic is not None:
            diagnostic = event.diagnostic
            text = f"[{diagnostic.severity.upper()}] {diagnostic.code}: {diagnostic.message}\n"
            if diagnostic.hint:
                text += f"  Hint: {diagnostic.hint}\n"
            return text
        return f"{event.message}\n"

    def refresh(self) -> None:
        """Run the shared analyzer and repopulate the diagnostics view."""

        if self._project is None:
            return
        try:
            result = collect_diagnostics(self._project)
        except DsapError as exc:
            self._diagnostics = ()
            self.tree.clear()
            self.detail_label.setText(exc.message)
            self.status_label.setText(f"Project analysis failed: {exc.message}")
            return

        self._populate(result.diagnostics, result.summary)

    def set_diagnostics(
        self,
        diagnostics: tuple[BuildDiagnostic, ...],
        *,
        summary: str,
    ) -> None:
        """Replace the tree with diagnostics from a finished shared build run."""

        self._populate(diagnostics, summary)

    def _populate(self, diagnostics: tuple[BuildDiagnostic, ...], summary: str) -> None:
        self._diagnostics = tuple(diagnostics)
        self.tree.clear()
        self.detail_label.clear()
        for diagnostic in diagnostics:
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

        if diagnostics:
            self.status_label.setText(summary)
        else:
            self.status_label.setText(f"No problems found. {summary}")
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
