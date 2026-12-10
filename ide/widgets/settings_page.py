"""Settings page for language, theme, and autosave preferences."""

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

from ide.i18n import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    normalise_language,
    tr,
)
from ide.settings import (
    DEFAULT_THEME,
    MAX_AUTOSAVE_DELAY_MS,
    MIN_AUTOSAVE_DELAY_MS,
    GuiSettings,
)


class SettingsPage(QWidget):
    """Edit the interface language, theme, and autosave interval.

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
        initial = (settings or GuiSettings()).normalised()
        self._language = normalise_language(initial.language)

        self.description = QLabel(self)
        self.description.setObjectName("sidebarDescription_settings")
        self.description.setWordWrap(True)

        self.theme_combo = QComboBox(self)
        self.theme_combo.setObjectName("themeCombo")
        self.theme_combo.addItem("", "dark")
        self.theme_combo.addItem("", "light")

        self.language_combo = QComboBox(self)
        self.language_combo.setObjectName("languageCombo")
        for language in LANGUAGES:
            self.language_combo.addItem(language.native_name, language.code)

        self.autosave_check = QCheckBox(self)
        self.autosave_check.setObjectName("autosaveCheck")

        self.interval_spin = QSpinBox(self)
        self.interval_spin.setObjectName("autosaveInterval")
        self.interval_spin.setRange(
            MIN_AUTOSAVE_DELAY_MS // 1000,
            MAX_AUTOSAVE_DELAY_MS // 1000,
        )
        self.interval_spin.setSingleStep(5)

        self.language_label = QLabel(self)
        self.theme_label = QLabel(self)
        self.interval_label = QLabel(self)

        form = QFormLayout()
        form.addRow(self.language_label, self.language_combo)
        form.addRow(self.theme_label, self.theme_combo)
        form.addRow(self.autosave_check)
        form.addRow(self.interval_label, self.interval_spin)

        self.detail = QLabel(self)
        self.detail.setObjectName("settingsDetail")
        self.detail.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(self.description)
        layout.addLayout(form)
        layout.addWidget(self.detail)
        layout.addStretch(1)

        self.language_combo.currentIndexChanged.connect(self._emit_settings)
        self.theme_combo.currentIndexChanged.connect(self._emit_settings)
        self.autosave_check.toggled.connect(self._on_autosave_toggled)
        self.interval_spin.valueChanged.connect(self._emit_settings)

        self.set_settings(initial)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    @property
    def settings(self) -> GuiSettings:
        """Return the current widget values."""

        theme = self.theme_combo.currentData()
        language = self.language_combo.currentData()
        return GuiSettings(
            theme=theme if isinstance(theme, str) else DEFAULT_THEME,
            language=(language if isinstance(language, str) else DEFAULT_LANGUAGE),
            autosave_enabled=self.autosave_check.isChecked(),
            autosave_delay_ms=self.interval_spin.value() * 1000,
        ).normalised()

    def set_settings(self, settings: GuiSettings) -> None:
        """Apply *settings* without emitting change signals."""

        normalised = settings.normalised()
        self._loading = True
        try:
            theme_index = self.theme_combo.findData(normalised.theme)
            self.theme_combo.setCurrentIndex(max(0, theme_index))
            language_index = self.language_combo.findData(normalised.language)
            self.language_combo.setCurrentIndex(max(0, language_index))
            self.autosave_check.setChecked(normalised.autosave_enabled)
            self.interval_spin.setValue(normalised.autosave_delay_ms // 1000)
            self.interval_spin.setEnabled(normalised.autosave_enabled)
        finally:
            self._loading = False
        self.retranslate(normalised.language)

    def retranslate(self, language: str) -> None:
        """Update all application-owned text for *language*."""

        self._language = normalise_language(language)
        self.description.setText(tr(self._language, "settings.description"))
        self.theme_label.setText(tr(self._language, "settings.theme_label"))
        self.language_label.setText(tr(self._language, "settings.language_label"))
        self.autosave_check.setText(tr(self._language, "settings.autosave"))
        self.interval_label.setText(tr(self._language, "settings.interval_label"))
        self.interval_spin.setSuffix(tr(self._language, "settings.interval_suffix"))
        self.detail.setText(tr(self._language, "settings.detail", version=__version__))

        for theme, key in (
            ("dark", "settings.theme_dark"),
            ("light", "settings.theme_light"),
        ):
            index = self.theme_combo.findData(theme)
            if index >= 0:
                self.theme_combo.setItemText(index, tr(self._language, key))

    def _on_autosave_toggled(self, enabled: bool) -> None:
        self.interval_spin.setEnabled(enabled)
        self._emit_settings()

    def _emit_settings(self) -> None:
        if self._loading:
            return
        settings = self.settings
        self.retranslate(settings.language)
        self.settings_changed.emit(settings)


__all__ = ["SettingsPage"]
