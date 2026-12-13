"""GUI application bootstrap.

PySide6 is imported lazily so ``import ide`` and the CLI keep working when the
optional ``gui`` extra is not installed.  A missing dependency becomes a normal
user-facing ``DsapError`` with an install hint instead of a traceback.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, cast

from dsap import (
    __license_id__,
    __license_name__,
    __project_name__,
    __repository_url__,
    __version__,
)
from dsap.core.errors import DsapError

from ide.i18n import DEFAULT_LANGUAGE, tr
from ide.themes import stylesheet_for

if TYPE_CHECKING:
    from PySide6.QtWidgets import QApplication

    from ide.windows.main_window import MainWindow


class GuiUnavailableError(DsapError):
    """The optional PySide6 dependency is unavailable."""

    exit_code = 1


def _import_qt() -> tuple[type[QApplication], type[MainWindow]]:
    try:
        from PySide6.QtWidgets import QApplication

        from ide.windows.main_window import MainWindow
    except ImportError as exc:
        raise GuiUnavailableError(
            "The GUI requires PySide6, which could not be imported.",
            hint='Install the GUI extra: pip install "dev-ipa-code[gui]".',
        ) from exc
    return QApplication, MainWindow


def create_application(argv: Sequence[str] | None = None) -> QApplication:
    """Create (or reuse) the Qt application with project metadata and theme."""

    application_class, _ = _import_qt()
    existing = application_class.instance()
    if existing is not None:
        return cast("QApplication", existing)

    application = application_class(list(argv) if argv is not None else ["dsap-gui"])
    application.setApplicationName(__project_name__)
    # Qt appends a non-empty display name to native window titles on Windows.
    # The main window already starts with the product name and version, so an
    # empty display name avoids "Dev ipa code 0.13.0 - Dev ipa code".
    application.setApplicationDisplayName("")
    application.setApplicationVersion(__version__)
    application.setOrganizationName("RUSK")
    application.setStyle("Fusion")
    application.setStyleSheet(stylesheet_for("dark"))
    from ide.icons import app_icon

    application.setWindowIcon(app_icon())
    return application


def launch(*, smoke_test: bool = False, project_root: Path | None = None) -> int:
    """Start the GUI.

    With ``smoke_test=True`` the main window is constructed, shown, processed,
    and closed without entering the Qt event loop.  This is used by headless
    tests and CI to verify startup without requiring an interactive desktop.
    """

    application = create_application()
    _, window_class = _import_qt()
    window = window_class(project_root=project_root)
    window.show()
    if smoke_test:
        application.processEvents()
        window.close()
        application.processEvents()
        return 0
    return int(application.exec())


def about_text(language: str = DEFAULT_LANGUAGE) -> str:
    """Return the About dialog text shared with the main window."""

    return tr(
        language,
        "about.text",
        project=__project_name__,
        version=__version__,
        license_name=__license_name__,
        license_id=__license_id__,
        repository=__repository_url__,
    )


__all__ = [
    "GuiUnavailableError",
    "about_text",
    "create_application",
    "launch",
]
