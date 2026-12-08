"""Settings page for theme and autosave preferences."""

from __future__ import annotations

from dsap import __version__
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ide.settings import (
    DEFAULT_THEME,
    MAX_AUTOSAVE_DELAY_MS,
    MIN_AUTOSAVE_DELAY_MS,
    GuiSettings,
)


class SettingsPage(QWidget):
    """Edit the GUI theme and autosave interval.

    Changes are emitted immediately; the main window applies and persists them.
    """

    settings_changed = Signal(object)

    def __init__(
        self,
        settings: GuiSettings | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("settingsPage")
        self._loading = False

        self.description = QLabel(
            "Changes are saved automatically. Autosave writes modified editor "
            "tabs after the selected interval; manual save with Ctrl+S is always "
            "available.",
            self,
        )
        self.description.setObjectName("sidebarDescription_settings")
        self.description.setWordWrap(True)

        self.theme_combo = QComboBox(self)
        self.theme_combo.setObjectName("themeCombo")
        self.theme_combo.addItem("Dark", "dark")
        self.theme_combo.addItem("Light", "light")

        self.autosave_check = QCheckBox("Autosave modified files", self)
        self.autosave_check.setObjectName("autosaveCheck")

        self.interval_spin = QSpinBox(self)
        self.interval_spin.setObjectName("autosaveInterval")
        self.interval_spin.setRange(
            MIN_AUTOSAVE_DELAY_MS // 1000,
            MAX_AUTOSAVE_DELAY_MS // 1000,
        )
        self.interval_spin.setSuffix(" s")
        self.interval_spin.setSingleStep(5)

        form = QFormLayout()
        form.addRow(QLabel("Theme:", self), self.theme_combo)
        form.addRow(self.autosave_check)
        form.addRow(QLabel("Autosave interval:", self), self.interval_spin)

        self.detail = QLabel(
            f"Dev ipa code {__version__}\n"
            "Built-in editor: UTF-8 text up to 2 MB.\n"
            "Run analysis and builds from the Build page; progress is streamed to "
            "the Build Log tab.",
            self,
        )
        self.detail.setObjectName("settingsDetail")
        self.detail.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(self.description)
        layout.addLayout(form)
        layout.addWidget(self.detail)
        layout.addStretch(1)

        self.theme_combo.currentIndexChanged.connect(self._emit_settings)
        self.autosave_check.toggled.connect(self._on_autosave_toggled)
        self.interval_spin.valueChanged.connect(self._emit_settings)

        self.set_settings(settings or GuiSettings(theme=DEFAULT_THEME))

    @property
    def settings(self) -> GuiSettings:
        """Return the current widget values."""

        theme = self.theme_combo.currentData()
        return GuiSettings(
            theme=theme if isinstance(theme, str) else DEFAULT_THEME,
            autosave_enabled=self.autosave_check.isChecked(),
            autosave_delay_ms=self.interval_spin.value() * 1000,
        ).normalised()

    def set_settings(self, settings: GuiSettings) -> None:
        """Apply *settings* without emitting change signals."""

        normalised = settings.normalised()
        self._loading = True
        try:
            index = self.theme_combo.findData(normalised.theme)
            self.theme_combo.setCurrentIndex(max(0, index))
            self.autosave_check.setChecked(normalised.autosave_enabled)
            self.interval_spin.setValue(normalised.autosave_delay_ms // 1000)
            self.interval_spin.setEnabled(normalised.autosave_enabled)
        finally:
            self._loading = False

    def _on_autosave_toggled(self, enabled: bool) -> None:
        self.interval_spin.setEnabled(enabled)
        self._emit_settings()

    def _emit_settings(self) -> None:
        if self._loading:
            return
        self.settings_changed.emit(self.settings)


__all__ = ["SettingsPage"]
