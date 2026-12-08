"""Background execution of the shared build service for the GUI.

The worker is deliberately thin: it calls :func:`dsap.build.run_build` and
forwards progress events, the finished report, or a user-facing error.  Build
planning and execution stay in the Qt-free core.
"""

from __future__ import annotations

from dsap.build import BuildEvent, BuildRequest, BuildRunner
from dsap.core.errors import DsapError
from PySide6.QtCore import QObject, QThread, Signal


class BuildWorker(QThread):
    """Run one build request in a background thread."""

    progress = Signal(object)
    succeeded = Signal(object)
    failed = Signal(str, str)

    def __init__(
        self,
        request: BuildRequest,
        runner: BuildRunner,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.request = request
        self._runner = runner

    def run(self) -> None:
        try:
            result = self._runner(self.request, on_event=self._emit_event)
        except DsapError as exc:
            self.failed.emit(exc.message, exc.hint or "")
        except Exception as exc:  # noqa: BLE001 - worker boundary must not crash Qt
            self.failed.emit(
                f"Unexpected build failure: {exc}",
                "This is an internal error. Review the Build Log and report it if it persists.",
            )
        else:
            self.succeeded.emit(result)

    def _emit_event(self, event: BuildEvent) -> None:
        self.progress.emit(event)


__all__ = ["BuildWorker"]
