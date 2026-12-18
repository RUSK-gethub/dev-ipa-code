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
    QProgressBar,
    QPushButton,
    QStyle,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ide.build_worker import BuildWorker
from ide.diagnostics import ProjectDiagnostics, collect_diagnostics
from ide.i18n import DEFAULT_LANGUAGE, normalise_language, stage_label, tr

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


_STAGE_LOG_LABELS = {
    "ok": "OK",
    "warning": "WARN",
    "error": "ERROR",
    "skipped": "SKIPPED",
    "not-implemented": "NOT IMPLEMENTED",
}
_CHECKED_STAGES = frozenset(
    {"environment", "sdk", "analyze", "compile", "link", "bundle", "package", "validate"}
)


def _stage_status_label(status: str) -> str:
    return _STAGE_LOG_LABELS.get(status, status.upper())


def _format_log_entry(entry: object, language: str) -> str:
    """Render a structured stage entry as a colored, headed log block."""

    status = str(getattr(entry, "status", ""))
    name = str(getattr(entry, "name", ""))
    message = str(getattr(entry, "message", "") or "")
    duration = float(getattr(entry, "duration_seconds", 0.0) or 0.0)
    lines = [f"[{_stage_status_label(status)}] {stage_label(language, name)} ({duration:.3f}s)"]
    lines.append(f"  {tr(language, 'build.log.duration', seconds=duration)}")
    started_at = str(getattr(entry, "started_at", "") or "")
    finished_at = str(getattr(entry, "finished_at", "") or "")
    if started_at:
        lines.append(f"  {tr(language, 'build.log.started', time=started_at)}")
    if finished_at:
        lines.append(f"  {tr(language, 'build.log.finished', time=finished_at)}")
    if message:
        lines.append(f"  {message}")
    commands = tuple(getattr(entry, "commands", ()) or ())
    if commands:
        lines.append(f"  {tr(language, 'build.log.commands')}")
        for command in commands:
            lines.append("    $ " + " ".join(str(part) for part in command))
    else:
        lines.append(
            f"  {tr(language, 'build.log.commands')} "
            f"{tr(language, 'build.log.none')}"
        )
    returncode = getattr(entry, "returncode", None)
    if returncode is not None:
        lines.append(f"  {tr(language, 'build.log.exit_code', code=returncode)}")
    else:
        lines.append(
            f"  {tr(language, 'build.log.exit_code', code=tr(language, 'build.log.none'))}"
        )
    error = getattr(entry, "error", None)
    if error:
        lines.append(f"  {tr(language, 'build.log.error', message=error)}")
    stdout = str(getattr(entry, "stdout", "") or "")
    if stdout.strip():
        lines.append(f"  {tr(language, 'build.log.stdout')}")
        lines.extend("    " + line for line in stdout.strip().splitlines())
    stderr = str(getattr(entry, "stderr", "") or "")
    if stderr.strip():
        lines.append(f"  {tr(language, 'build.log.stderr')}")
        lines.extend("    " + line for line in stderr.strip().splitlines())
    return "\n".join(lines) + "\n\n"


def _failed_stage_and_cause(run: BuildRun, language: str) -> tuple[str | None, str]:
    """Return the failed stage name and a human-readable cause."""

    build_log = run.build_log
    entry = build_log.failed_entry() if build_log is not None else None
    stage_name: str | None = None
    if entry is not None:
        stage_name = entry.name
    else:
        stage_name = next(
            (stage.name for stage in run.stages if stage.status == "error"),
            None,
        )
        if stage_name is None and run.errors:
            stage_name = run.errors[0].stage or None
    cause: str | None = None
    for diagnostic in run.errors:
        if stage_name is not None and diagnostic.stage == stage_name:
            cause = diagnostic.message
            break
    if cause is None and run.errors:
        cause = run.errors[0].message
    if cause is None and entry is not None:
        cause = entry.error or entry.message
    return stage_name, cause or tr(language, "problems.summary_no_cause")


def _next_checks(language: str, stage: str | None) -> tuple[str, ...]:
    checks: list[str] = []
    if stage in _CHECKED_STAGES:
        specific = tr(language, f"problems.summary_check_{stage}")
        checks.append(specific)
        if stage in {"compile", "link"}:
            checks.append(tr(language, "problems.summary_check_environment"))
    else:
        checks.append(tr(language, "problems.summary_check_generic"))
    return tuple(checks)


def _format_summary(run: BuildRun, language: str) -> str:
    """Render the final completion or failure summary block for the log."""

    failed = bool(run.errors) or run.outcome == "blocked" or any(
        stage.status == "error" for stage in run.stages
    )
    log_path = None
    if run.build_log is not None and run.build_log.paths:
        log_path = str(run.build_log.paths[0])
    if failed:
        stage, cause = _failed_stage_and_cause(run, language)
        stage_text = (
            stage_label(language, stage)
            if stage
            else tr(language, "problems.summary_unknown_stage")
        )
        lines = [f"[ERROR] ===== {tr(language, 'problems.summary_failed')} ====="]
        lines.append(
            "  " + tr(language, "problems.summary_failed_stage", stage=stage_text)
        )
        lines.append("  " + tr(language, "problems.summary_cause", cause=cause))
        lines.append("  " + tr(language, "problems.summary_next_checks"))
        for check in _next_checks(language, stage):
            lines.append(tr(language, "problems.summary_next_check_item", item=check))
        if log_path is not None:
            lines.append("  " + tr(language, "problems.summary_log_path", path=log_path))
        return "\n".join(lines) + "\n"
    lines = [f"[OK] ===== {tr(language, 'problems.summary_ok')} ====="]
    lines.append("  " + _run_status(run, language))
    if run.warnings:
        lines.append(
            "  "
            + tr(
                language,
                "status.diagnostics_counts",
                errors=0,
                warnings=len(run.warnings),
            )
        )
    if log_path is not None:
        lines.append("  " + tr(language, "problems.summary_log_path", path=log_path))
    return "\n".join(lines) + "\n"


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
    build_failed = Signal(str)
    diagnostics_changed = Signal(object)
    toolchain_changed = Signal(str)
    build_progress = Signal(bool, str)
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
        self._current_stage: str | None = None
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

        self.progress_container = QWidget(self)
        self.progress_container.setObjectName("buildProgressContainer")
        progress_layout = QHBoxLayout(self.progress_container)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(6)
        self.progress_bar = QProgressBar(self.progress_container)
        self.progress_bar.setObjectName("buildProgress")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(12)
        self.progress_bar.setFixedWidth(120)
        self.progress_label = QLabel("", self.progress_container)
        self.progress_label.setObjectName("buildProgressLabel")
        self.progress_label.setWordWrap(True)
        progress_layout.addWidget(self.progress_bar, 0)
        progress_layout.addWidget(self.progress_label, 1)
        self.progress_container.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.description)
        layout.addLayout(controls)
        layout.addWidget(self.progress_container)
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
        self.refresh_button.setToolTip(tr(self._language, "problems.refresh_tooltip"))
        self.analyze_button.setText(tr(self._language, "problems.analyze"))
        self.analyze_button.setToolTip(tr(self._language, "problems.analyze_tooltip"))
        self.build_button.setText(tr(self._language, "problems.build"))
        self.build_button.setToolTip(tr(self._language, "problems.build_tooltip"))
        self.show_log_button.setText(tr(self._language, "problems.show_log"))
        self.show_log_button.setToolTip(tr(self._language, "problems.show_log_tooltip"))
        self._update_progress_text()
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
            self.diagnostics_changed.emit(self._diagnostics)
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
        self._current_stage = None
        self._mode = "analysis" if analyze_only else "build"

        mode = _mode_text(self._language, self._mode)
        self._set_build_status_key("problems.running", mode=mode)
        self.progress_container.show()
        self._update_progress_text()
        self.build_progress.emit(True, "")
        self.build_started.emit(self._mode)
        self.status_message.emit(tr(self._language, "problems.started", mode=mode))
        self._update_controls()
        worker.start()
        return True

    def _update_progress_text(self) -> None:
        if self._worker is None or self._mode is None:
            self.progress_label.clear()
            return
        mode = _mode_text(self._language, self._mode)
        if self._current_stage:
            text = tr(
                self._language,
                "problems.progress_stage",
                mode=mode,
                stage=stage_label(self._language, self._current_stage),
            )
        else:
            text = tr(self._language, "problems.progress_preparing")
        self.progress_label.setText(text)

    def _hide_progress(self) -> None:
        self.progress_container.hide()
        self.progress_label.clear()

    def _on_event(self, event: object) -> None:
        if not isinstance(event, BuildEvent):
            return
        text = self._format_event(event)
        if text:
            self.build_log.emit(text)
        if event.kind == "stage" and event.stage is not None:
            self._current_stage = event.stage.name
            self._update_progress_text()
            self.build_progress.emit(True, event.stage.name)
            self.build_status.setText(
                tr(
                    self._language,
                    "problems.stage",
                    name=stage_label(self._language, event.stage.name),
                    status=event.stage.status,
                )
            )
            if event.stage.name == "sdk":
                if event.stage.status == "warning":
                    self.toolchain_changed.emit("stub")
                elif event.stage.status == "ok":
                    self.toolchain_changed.emit("sdk")

    def _on_succeeded(self, result: object) -> None:
        if not isinstance(result, BuildRun):
            return
        self._last_run = result
        self._analysis_error = None
        self._hide_progress()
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
        self.build_log.emit(_format_summary(result, self._language))
        self.build_progress.emit(False, "")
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
        self._hide_progress()
        self.status_label.setText(tr(self._language, "problems.build_failed", message=message))
        self.build_status.setText(tr(self._language, "problems.build_failed_status"))
        self.status_message.emit(tr(self._language, "problems.build_failed_status"))
        summary_lines = [
            f"[ERROR] ===== {tr(self._language, 'problems.summary_failed')} =====",
            "  "
            + tr(
                self._language,
                "problems.summary_failed_stage",
                stage=tr(self._language, "problems.summary_unknown_stage"),
            ),
            "  " + tr(self._language, "problems.summary_cause", cause=message),
            "  " + tr(self._language, "problems.summary_next_checks"),
            tr(
                self._language,
                "problems.summary_next_check_item",
                item=tr(self._language, "problems.summary_check_generic"),
            ),
        ]
        self.build_log.emit("\n".join(summary_lines) + "\n")
        self.build_progress.emit(False, "")
        self.diagnostics_changed.emit(self._diagnostics)
        self.build_failed.emit(message)

    def _on_worker_finished(self) -> None:
        self._worker = None
        self._current_stage = None
        self._hide_progress()
        self._update_controls()

    def _format_event(self, event: BuildEvent) -> str:
        if event.kind == "stage" and event.stage is not None:
            if event.log_entry is not None:
                return _format_log_entry(event.log_entry, self._language)
            stage = event.stage
            return (
                f"[{_stage_status_label(stage.status)}] "
                f"{stage_label(self._language, stage.name)}: {stage.message}\n"
            )
        if event.kind == "diagnostic" and event.diagnostic is not None:
            diagnostic = event.diagnostic
            labels = {"warning": "WARN", "error": "ERROR", "info": "INFO"}
            text = (
                f"[{labels.get(diagnostic.severity, diagnostic.severity.upper())}] "
                f"{diagnostic.code}: {diagnostic.message}\n"
            )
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
            self.diagnostics_changed.emit(self._diagnostics)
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
        self.diagnostics_changed.emit(self._diagnostics)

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
