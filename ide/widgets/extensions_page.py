"""Extension management page for the Sidebar."""

from __future__ import annotations

from pathlib import Path

from dsap.core.errors import DsapError
from dsap.extensions import ExtensionManager, ExtensionRecord, Permission
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr


class ExtensionsPage(QWidget):
    """List installed extensions and expose install/enable/disable/remove."""

    status_message = Signal(str)

    def __init__(
        self,
        manager: ExtensionManager,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("extensionsPage")
        self.manager = manager
        self._language = normalise_language(language)

        self.description = QLabel(self)
        self.description.setObjectName("sidebarDescription_extensions")
        self.description.setWordWrap(True)

        self.list = QListWidget(self)
        self.list.setObjectName("extensionsList")
        self.list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

        self.details = QLabel(self)
        self.details.setObjectName("extensionsDetails")
        self.details.setWordWrap(True)
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.status = QLabel(self)
        self.status.setObjectName("extensionsStatus")
        self.status.setWordWrap(True)

        top_buttons = QHBoxLayout()
        top_buttons.setSpacing(6)
        self.refresh_button = QPushButton(self)
        self.install_button = QPushButton(self)
        self.install_zip_button = QPushButton(self)
        top_buttons.addWidget(self.refresh_button)
        top_buttons.addWidget(self.install_button)
        top_buttons.addWidget(self.install_zip_button)

        action_buttons = QHBoxLayout()
        action_buttons.setSpacing(6)
        self.enable_button = QPushButton(self)
        self.disable_button = QPushButton(self)
        self.remove_button = QPushButton(self)
        action_buttons.addWidget(self.enable_button)
        action_buttons.addWidget(self.disable_button)
        action_buttons.addWidget(self.remove_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.description)
        layout.addWidget(self.list, 1)
        layout.addWidget(self.details)
        layout.addWidget(self.status)
        layout.addLayout(top_buttons)
        layout.addLayout(action_buttons)

        self.refresh_button.clicked.connect(self.refresh)
        self.install_button.clicked.connect(self._install)
        self.install_zip_button.clicked.connect(self._install_zip)
        self.enable_button.clicked.connect(self._enable)
        self.disable_button.clicked.connect(self._disable)
        self.remove_button.clicked.connect(self._remove)
        self.list.itemSelectionChanged.connect(self._update_details)

        self.retranslate(self._language)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    def retranslate(self, language: str) -> None:
        """Update application-owned text and refresh the local list."""

        self._language = normalise_language(language)
        selected = self._selected_record()
        selected_id = selected.id if selected is not None else None
        self.description.setText(tr(self._language, "extensions.description"))
        self.refresh_button.setText(tr(self._language, "extensions.refresh"))
        self.install_button.setText(tr(self._language, "extensions.install"))
        self.install_zip_button.setText(tr(self._language, "extensions.install_zip"))
        self.enable_button.setText(tr(self._language, "extensions.enable"))
        self.disable_button.setText(tr(self._language, "extensions.disable"))
        self.remove_button.setText(tr(self._language, "extensions.remove"))
        self.refresh()
        if selected_id is not None:
            for index in range(self.list.count()):
                item = self.list.item(index)
                if item.data(Qt.ItemDataRole.UserRole) == selected_id:
                    self.list.setCurrentRow(index)
                    break

    def refresh(self) -> None:
        """Reload the extension list without importing extension code."""

        records = self.manager.list_extensions()
        self.list.clear()
        for record in records:
            version = record.manifest.version if record.manifest is not None else "-"
            prefix = "! " if record.status == "error" else ""
            item = QListWidgetItem(f"{prefix}{record.name} ({record.id}) {version}")
            item.setData(Qt.ItemDataRole.UserRole, record.id)
            item.setToolTip(record.error or str(record.directory))
            self.list.addItem(item)

        if self.manager.discovery_error:
            self.details.setText(tr(self._language, "extensions.directory_error"))
            self.status.setText(self.manager.discovery_error)
        elif records:
            self.list.setCurrentRow(0)
            self.status.setText(
                tr(
                    self._language,
                    "extensions.installed_count",
                    count=len(records),
                )
            )
        else:
            self.details.setText(tr(self._language, "extensions.none_installed"))
            self.status.setText(tr(self._language, "extensions.install_hint"))
        self._update_details()

    def _selected_record(self) -> ExtensionRecord | None:
        item = self.list.currentItem()
        if item is None:
            return None
        extension_id = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(extension_id, str):
            return None
        try:
            return self.manager.get(extension_id)
        except DsapError:
            return None

    def _update_details(self) -> None:
        record = self._selected_record()
        if record is None:
            self.details.setText(tr(self._language, "extensions.select"))
            self.enable_button.setEnabled(False)
            self.disable_button.setEnabled(False)
            self.remove_button.setEnabled(False)
            return

        manifest = record.manifest
        lines = [
            tr(self._language, "extensions.details_name", value=record.name),
            tr(self._language, "extensions.details_id", value=record.id),
            tr(
                self._language,
                "extensions.details_version",
                value=manifest.version if manifest is not None else "-",
            ),
            tr(
                self._language,
                "extensions.details_author",
                value=manifest.author if manifest is not None else "-",
            ),
            tr(
                self._language,
                "extensions.details_license",
                value=manifest.license if manifest is not None else "-",
            ),
            tr(
                self._language,
                "extensions.details_api",
                value=manifest.api_version if manifest is not None else "-",
            ),
            tr(
                self._language,
                "extensions.details_permissions",
                value=self._permissions_text(record),
            ),
            tr(
                self._language,
                "extensions.details_status",
                value=self._status_text(record),
            ),
            tr(
                self._language,
                "extensions.details_directory",
                value=record.directory,
            ),
        ]
        if manifest is not None:
            lines.append(
                tr(
                    self._language,
                    "extensions.details_description",
                    value=manifest.description,
                )
            )
        if record.error:
            lines.append(
                tr(
                    self._language,
                    "extensions.details_error",
                    value=record.error,
                )
            )
        self.details.setText("\n".join(lines))

        self.enable_button.setEnabled(manifest is not None and not record.loaded)
        self.disable_button.setEnabled(record.loaded or record.status == "enabled")
        self.remove_button.setEnabled(True)

    def _permissions_text(self, record: ExtensionRecord) -> str:
        if not record.permissions:
            return tr(self._language, "extensions.permission.none")
        names = [
            tr(self._language, f"extensions.permission.{permission.value}")
            for permission in Permission
            if permission in record.permissions
        ]
        return ", ".join(names)

    def _status_text(self, record: ExtensionRecord) -> str:
        key = f"extensions.status.{record.status}"
        translated = tr(self._language, key)
        status = record.status if translated == key else translated
        if record.loaded:
            status += tr(self._language, "extensions.details_loaded")
        return status

    def _install(self) -> None:
        start = self.manager.project_root or Path.cwd()
        directory = QFileDialog.getExistingDirectory(
            self,
            tr(self._language, "extensions.install_title"),
            str(start),
        )
        if directory:
            self._install_source(Path(directory))

    def _install_zip(self) -> None:
        start = self.manager.project_root or Path.cwd()
        archive, _selected_filter = QFileDialog.getOpenFileName(
            self,
            tr(self._language, "extensions.install_zip_title"),
            str(start),
            tr(self._language, "extensions.install_filter"),
        )
        if archive:
            self._install_source(Path(archive))

    def _install_source(self, source: Path) -> None:
        try:
            record = self.manager.install(source)
        except DsapError as exc:
            self._show_error(
                tr(self._language, "extensions.install_failed"),
                exc,
            )
            return
        self.status_message.emit(
            tr(
                self._language,
                "extensions.installed_message",
                id=record.id,
            )
        )
        self.refresh()

    def _enable(self) -> None:
        record = self._selected_record()
        if record is None:
            return
        try:
            updated = self.manager.enable(record.id)
        except DsapError as exc:
            self._show_error(
                tr(self._language, "extensions.enable_failed"),
                exc,
            )
            return
        if updated.error:
            self._update_details()
            self._show_error(
                tr(self._language, "extensions.enable_failed"),
                DsapError(updated.error),
            )
        else:
            self.refresh()
            self.status_message.emit(
                tr(
                    self._language,
                    "extensions.enabled_message",
                    id=updated.id,
                )
            )

    def _disable(self) -> None:
        record = self._selected_record()
        if record is None:
            return
        try:
            updated = self.manager.disable(record.id)
        except DsapError as exc:
            self._show_error(
                tr(self._language, "extensions.disable_failed"),
                exc,
            )
            return
        self.refresh()
        if updated.error:
            self._show_error(
                tr(self._language, "extensions.disable_warning"),
                DsapError(updated.error),
            )
        self.status_message.emit(
            tr(
                self._language,
                "extensions.disabled_message",
                id=updated.id,
            )
        )

    def _remove(self) -> None:
        record = self._selected_record()
        if record is None:
            return
        answer = QMessageBox.question(
            self,
            tr(self._language, "extensions.remove_title"),
            tr(
                self._language,
                "extensions.remove_text",
                id=record.id,
                directory=record.directory,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.manager.remove(record.id)
        except DsapError as exc:
            self._show_error(
                tr(self._language, "extensions.remove_failed"),
                exc,
            )
            return
        self.status_message.emit(
            tr(
                self._language,
                "extensions.removed_message",
                id=record.id,
            )
        )
        self.refresh()

    def _show_error(self, title: str, error: DsapError) -> None:
        detail = error.message
        if error.hint:
            detail = f"{detail}\n\n{error.hint}"
        self.status.setText(detail)
        QMessageBox.warning(self, title, detail)


__all__ = ["ExtensionsPage"]
