from __future__ import annotations

import os

import pytest

# Qt must see the offscreen platform before the first PySide6 import.  Tests
# remain runnable on a developer desktop while CI needs no display server.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qapp():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance()
    if application is None:
        application = QApplication(["pytest-dsap-gui"])
    assert isinstance(application, QApplication)
    yield application
