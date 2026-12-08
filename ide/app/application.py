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
    application.setApplicationDisplayName(__project_name__)
    application.setApplicationVersion(__version__)
    application.setOrganizationName("RUSK")
    application.setStyle("Fusion")
    application.setStyleSheet(stylesheet_for("dark"))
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


def about_text() -> str:
    """Return the About dialog text shared with the main window."""

    return (
        f"{__project_name__} {__version__}\n\n"
        "Phase 12 adds GitHub link checks, release checksum automation, and "
        "repository documentation. The GUI still runs analysis or the full "
        "shared build pipeline from the Build page or the Build menu, and "
        "streams stage, diagnostic, and result messages in the Build Log tab. "
        "The GUI calls the same Qt-free core API as 'dsap build'; it does not "
        "duplicate build logic.  Builds use the configured compiler, "
        "Apple-compatible linker, and iPhoneOS SDK, and produce an unsigned IPA "
        "without code signing.  "
        "Earlier phases added the extension manager with API-level permission "
        "checks, code editing with syntax highlighting and line numbers, project "
        "search and replace, editor tabs, word completion, project diagnostics, "
        "autosave, keyboard shortcuts, theme switching, and the integrated "
        "terminal.\n\n"
        "Not implemented: operating-system extension sandboxing, file/line "
        "compiler diagnostics that jump to source positions, code signing, "
        "provisioning, notarization, App Store validation, device installation, "
        "and full-screen console programs in the line-oriented terminal.\n\n"
        f"License: {__license_name__} ({__license_id__})\n"
        f"Repository: {__repository_url__}"
    )


__all__ = [
    "GuiUnavailableError",
    "about_text",
    "create_application",
    "launch",
]
