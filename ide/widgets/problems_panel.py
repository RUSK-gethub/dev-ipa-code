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
from ide.diagnostics import ProjectDiagnostics, collect_diagnostics
from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr

_SEVERITY_ICONS = {
    "error": QStyle.StandardPixmap.SP_MessageBoxCritical,
    "warning": QStyle.StandardPixmap.SP_MessageBoxWarning,
    "info": QStyle.StandardPixmap.SP_MessageBoxInformation,
}


def _mode_text(language: str, mode: str) -> str:
    key = "mode.analysis" if mode == "analysis" else "mode.build"
    return tr(language, key)


def _run_status(run: BuildRun, language: str) -> str:
    """Return a short, factual status line for a finished run."""

    if run.outcome == "analysis-complete":
        return tr(
            language,
            "problems.analysis_complete",
            sources=len(run.analysis.sources),
            blockers=len(run.blockers),
        )
    if run.outcome == "blocked":
        return tr(
            language,
            "problems.build_blocked",
            errors=len(run.errors),
            warnings=len(run.warnings),
        )
    if run.outcome == "not-implemented":
        return tr(language, "problems.not_implemented")
    if run.outcome == "compile-complete":
        return tr(
            language,
            "problems.compile_complete",
            objects=run.object_count,
        )
    if run.outcome == "link-complete":
        return tr(language, "problems.link_complete")
    if run.outcome == "app-bundle-complete":
        return tr(language, "problems.app_bundle_complete")
    if run.outcome == "ipa-complete":
        path = run.ipa_result.ipa_path if run.ipa_result is not None else None
        return tr(language, "problems.ipa_complete", path=path)
    if run.outcome == "build-complete":
        return tr(language, "problems.build_complete")
    return tr(language, "problems.outcome", outcome=run.outcome)


def _run_message(run: BuildRun, language: str) -> str:
    """Return the Status Bar message for a finished run."""

    if run.errors:
        return tr(language, "problems.message_errors", count=len(run.errors))
    if run.outcome == "ipa-complete":
        return tr(language, "problems.message_ipa")
    if run.outcome == "analysis-complete":
        return tr(language, "problems.message_analysis_complete")
    if run.outcome == "compile-complete":
        return tr(
            language,
            "problems.message_compiled",
            objects=run.object_count,
        )
    return tr(language, "problems.message_outcome", outcome=run.outcome)


def _diagnostics_summary(run: BuildRun) -> tuple[str, dict[str, object]]:
    return (
        "problems.diagnostics_summary",
        {
            "errors": len(run.errors),
            "warnings": len(run.warnings),
            "mode": _mode_key(run.mode),
            "objects": run.object_count,
        },
    )


def _mode_key(mode: str) -> str:
    return "mode.analysis" if mode == "analyze" else "mode.build"


def _severity_label(severity: str, language: str) -> str:
    key = f"problems.severity.{severity}"
    return tr(language, key)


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
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("problemsPage")
        self._language = normalise_language(language)
        self._project: LoadedProject | None = None
        self._diagnostics: tuple[BuildDiagnostic, ...] = ()
        self._build_runner = build_runner or run_build
        self._worker: BuildWorker | None = None
        self._last_run: BuildRun | None = None
        self._mode: str | None = None
        self._summary_key: str | None = None
        self._summary_values: dict[str, object] = {}
        self._analysis_error: str | None = None

        self.description = QLabel(self)
        self.description.setObjectName("sidebarDescription_build")
        self.description.setWordWrap(True)

        self.build_status = QLabel(self)
        self.build_status.setObjectName("buildStatus")
        self.build_status.setWordWrap(True)

        self.status_label = QLabel(self)
        self.status_label.setObjectName("problemsStatus")
        self.status_label.setWordWrap(True)

        self.tree = QTreeWidget(self)
        self.tree.setObjectName("problemsTree")
        self.tree.setColumnCount(3)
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

        self.refresh_button = QPushButton(self)
        self.refresh_button.setObjectName("refreshProblems")
        self.refresh_button.clicked.connect(self.refresh)

        self.analyze_button = QPushButton(self)
        self.analyze_button.setObjectName("analyzeProject")
        self.analyze_button.clicked.connect(self.start_analysis)

        self.build_button = QPushButton(self)
        self.build_button.setObjectName("buildProject")
        self.build_button.clicked.connect(self.start_build)

        self.show_log_button = QPushButton(self)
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

        self.retranslate(self._language)
        self._set_status_key("problems.open_project_analysis")
        self._set_build_status_key("problems.open_project_status")
        self._update_controls()

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def diagnostics(self) -> tuple[BuildDiagnostic, ...]:
        return self._diagnostics

    @property
    def is_running(self) -> bool:
        """Return True while a build or analysis worker is active."""

        return self._worker is not None

    def retranslate(self, language: str) -> None:
        """Update application-owned text for *language*."""

        self._language = normalise_language(language)
        self.description.setText(tr(self._language, "problems.description"))
        self.refresh_button.setText(tr(self._language, "problems.refresh"))
        self.analyze_button.setText(tr(self._language, "problems.analyze"))
        self.build_button.setText(tr(self._language, "problems.build"))
        self.show_log_button.setText(tr(self._language, "problems.show_log"))
        self.tree.setHeaderLabels(
            [
                tr(self._language, "problems.header_severity"),
                tr(self._language, "problems.header_code"),
                tr(self._language, "problems.header_message"),
            ]
        )
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            if item is None:
                continue
            diagnostic = item.data(0, Qt.ItemDataRole.UserRole)
            if isinstance(diagnostic, BuildDiagnostic):
                item.setText(0, _severity_label(diagnostic.severity, self._language))

        if self._worker is not None and self._mode is not None:
            self.build_status.setText(
                tr(
                    self._language,
                    "problems.running",
                    mode=_mode_text(self._language, self._mode),
                )
            )
        elif self._last_run is not None:
            self.build_status.setText(_run_status(self._last_run, self._language))
        elif self._analysis_error is not None:
            self.build_status.setText(tr(self._language, "problems.build_failed_status"))
        elif self._project is None:
            self._set_build_status_key("problems.open_project_status")
        else:
            self._set_build_status_key("problems.ready")
        if self._analysis_error is not None:
            self.status_label.setText(
                tr(
                    self._language,
                    "problems.build_failed",
                    message=self._analysis_error,
                )
            )
        else:
            self._render_status()
        self._refresh_detail()

    def set_project(self, project: LoadedProject | None) -> None:
        """Set the project and refresh its diagnostics."""

        self._project = project
        self._last_run = None
        self._analysis_error = None
        if project is None:
            self._diagnostics = ()
            self.tree.clear()
            self.detail_label.clear()
            self._set_status_key("problems.open_project_analysis")
            self._set_build_status_key("problems.open_project_status")
            self._update_controls()
            return
        self._set_build_status_key("problems.ready")
        self._update_controls()
        self.refresh()

    def _update_controls(self) -> None:
        available = self._project is not None
        running = self.is_running
        self.refresh_button.setEnabled(available and not running)
        self.analyze_button.setEnabled(available and not running)
        self.build_button.setEnabled(available and not running)
        self.tree.setEnabled(available)

    def _set_build_status_key(self, key: str, **values: object) -> None:
        self.build_status.setText(tr(self._language, key, **values))

    def _set_status_key(self, key: str, **values: object) -> None:
        self._summary_key = key
        self._summary_values = values
        self._render_status()

    def _render_status(self) -> None:
        if self._summary_key is None:
            return
        summary = tr(self._language, self._summary_key, **self._summary_values)
        if self._diagnostics:
            self.status_label.setText(summary)
        else:
            self.status_label.setText(tr(self._language, "problems.no_problems", summary=summary))

    def start_analysis(self) -> bool:
        """Run the shared pipeline in analysis mode."""

        return self.start_run(analyze_only=True)

    def start_build(self) -> bool:
        """Run the full shared build pipeline."""

        return self.start_run(analyze_only=False)

    def start_run(self, *, analyze_only: bool) -> bool:
        """Start one analysis or build run in a background thread."""

        if self._project is None:
            self._set_build_status_key("problems.no_project_before_build")
            self.status_message.emit(tr(self._language, "problems.no_project_loaded"))
            return False
        if self._worker is not None:
            self.status_message.emit(tr(self._language, "problems.already_running"))
            return False

        request = BuildRequest(project_root=self._project.root, analyze_only=analyze_only)
        worker = BuildWorker(request, self._build_runner, self)
        worker.progress.connect(self._on_event)
        worker.succeeded.connect(self._on_succeeded)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._on_worker_finished)
        worker.finished.connect(worker.deleteLater)
        self._worker = worker
        self._last_run = None
        self._mode = "analysis" if analyze_only else "build"

        mode = _mode_text(self._language, self._mode)
        self._set_build_status_key("problems.running", mode=mode)
        self.build_started.emit(self._mode)
        self.status_message.emit(tr(self._language, "problems.started", mode=mode))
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
            self.build_status.setText(
                tr(
                    self._language,
                    "problems.stage",
                    name=event.stage.name,
                    status=event.stage.status,
                )
            )

    def _on_succeeded(self, result: object) -> None:
        if not isinstance(result, BuildRun):
            return
        self._last_run = result
        self._analysis_error = None
        summary_key, summary_values = _diagnostics_summary(result)
        summary_values["mode"] = tr(
            self._language,
            str(summary_values["mode"]),
        )
        self._populate(
            result.diagnostics,
            summary_key=summary_key,
            summary_values=summary_values,
        )
        self.build_status.setText(_run_status(result, self._language))
        self.status_message.emit(_run_message(result, self._language))
        self.build_finished.emit(result)

    def _on_failed(self, message: str, hint: str) -> None:
        text = tr(self._language, "problems.error_log", message=message)
        if hint:
            text += tr(self._language, "problems.hint_log", hint=hint)
        self.build_log.emit(text)
        self._diagnostics = ()
        self._last_run = None
        self._analysis_error = message
        self._summary_key = None
        self._summary_values = {}
        self.tree.clear()
        self.detail_label.clear()
        self.status_label.setText(tr(self._language, "problems.build_failed", message=message))
        self.build_status.setText(tr(self._language, "problems.build_failed_status"))
        self.status_message.emit(tr(self._language, "problems.build_failed_status"))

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
            self._last_run = None
            self._summary_key = None
            self._summary_values = {}
            self.tree.clear()
            self._analysis_error = exc.message
            self.detail_label.setText(exc.message)
            self.status_label.setText(
                tr(
                    self._language,
                    "problems.analysis_failed",
                    message=exc.message,
                )
            )
            return

        self._analysis_error = None
        self._last_run = None
        self._populate(
            result.diagnostics,
            summary_key="problems.diagnostics_project_summary",
            summary_values=_project_summary_values(result),
        )

    def set_diagnostics(
        self,
        diagnostics: tuple[BuildDiagnostic, ...],
        *,
        summary: str,
    ) -> None:
        """Replace the tree with diagnostics from a finished shared build run."""

        del summary
        self._populate(diagnostics)

    def _populate(
        self,
        diagnostics: tuple[BuildDiagnostic, ...],
        *,
        summary_key: str | None = None,
        summary_values: dict[str, object] | None = None,
    ) -> None:
        self._diagnostics = tuple(diagnostics)
        self.tree.clear()
        self.detail_label.clear()
        for diagnostic in diagnostics:
            item = QTreeWidgetItem(
                [
                    _severity_label(diagnostic.severity, self._language),
                    diagnostic.code,
                    diagnostic.message,
                ]
            )
            icon = _SEVERITY_ICONS.get(diagnostic.severity)
            if icon is not None:
                item.setIcon(0, self.style().standardIcon(icon))
            item.setToolTip(0, self._detail_text(diagnostic))
            item.setToolTip(2, self._detail_text(diagnostic))
            item.setData(0, Qt.ItemDataRole.UserRole, diagnostic)
            self.tree.addTopLevelItem(item)

        if summary_key is not None:
            self._set_status_key(
                summary_key,
                **(summary_values or {}),
            )
        self.tree.resizeColumnToContents(2)
        if self.tree.columnWidth(2) > 420:
            self.tree.setColumnWidth(2, 420)

    def _detail_text(self, diagnostic: BuildDiagnostic) -> str:
        details = diagnostic.message
        if diagnostic.hint:
            details = f"{details}\n\n" + tr(self._language, "problems.hint", hint=diagnostic.hint)
        details = f"{details}\n\n" + tr(
            self._language, "problems.stage_detail", stage=diagnostic.stage
        )
        return details

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        previous: QTreeWidgetItem | None,
    ) -> None:
        del previous
        self._refresh_detail(current)

    def _refresh_detail(self, current: QTreeWidgetItem | None = None) -> None:
        if current is None:
            current = self.tree.currentItem()
        if current is None:
            self.detail_label.clear()
            return
        diagnostic = current.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(diagnostic, BuildDiagnostic):
            self.detail_label.clear()
            return
        self.detail_label.setText(self._detail_text(diagnostic))


def _project_summary_values(result: ProjectDiagnostics) -> dict[str, object]:
    return {
        "errors": len(result.errors),
        "warnings": len(result.warnings),
        "sources": result.source_count,
        "headers": result.header_count,
    }


__all__ = ["ProblemsPanel"]
