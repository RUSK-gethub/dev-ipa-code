from __future__ import annotations

import os

import pytest

# Qt must see the offscreen platform before the first PySide6 import.  Tests
# remain runnable on a developer desktop while CI needs no display server.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def isolated_extensions_dir(tmp_path, monkeypatch):
    """Keep every GUI test away from the developer's real extension directory."""

    monkeypatch.setenv("DSAP_EXTENSIONS_DIR", str(tmp_path / "extensions"))


@pytest.fixture(autouse=True)
def deterministic_system_language(monkeypatch):
    """Keep first-run GUI language deterministic on Japanese Windows."""

    monkeypatch.setattr("ide.settings.detect_system_language", lambda: "en")


@pytest.fixture(scope="session")
def qapp():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance()
    if application is None:
        application = QApplication(["pytest-dsap-gui"])
    assert isinstance(application, QApplication)
    yield application
