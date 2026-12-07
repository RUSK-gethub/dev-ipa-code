"""Extension management page for the Sidebar."""

from __future__ import annotations

from pathlib import Path

from dsap.core.errors import DsapError
from dsap.extensions import ExtensionManager, ExtensionRecord, describe_permissions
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


class ExtensionsPage(QWidget):
    """List installed extensions and expose install/enable/disable/remove."""

    status_message = Signal(str)

    def __init__(
        self,
        manager: ExtensionManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("extensionsPage")
        self.manager = manager

        self.description = QLabel(
            "Extensions are disabled by default. Enabling one loads Python code "
            "in-process with API-level permission checks; it is not an OS sandbox.",
            self,
        )
        self.description.setObjectName("sidebarDescription_extensions")
        self.description.setWordWrap(True)

        self.list = QListWidget(self)
        self.list.setObjectName("extensionsList")
        self.list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

        self.details = QLabel("Select an extension to see its details.", self)
        self.details.setObjectName("extensionsDetails")
        self.details.setWordWrap(True)
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.status = QLabel("No extensions are installed.", self)
        self.status.setObjectName("extensionsStatus")
        self.status.setWordWrap(True)

        top_buttons = QHBoxLayout()
        top_buttons.setSpacing(6)
        self.refresh_button = QPushButton("Refresh", self)
        self.install_button = QPushButton("Install...", self)
        self.install_zip_button = QPushButton("Install ZIP...", self)
        top_buttons.addWidget(self.refresh_button)
        top_buttons.addWidget(self.install_button)
        top_buttons.addWidget(self.install_zip_button)

        action_buttons = QHBoxLayout()
        action_buttons.setSpacing(6)
        self.enable_button = QPushButton("Enable", self)
        self.disable_button = QPushButton("Disable", self)
        self.remove_button = QPushButton("Remove", self)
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

        self.refresh()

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
            self.details.setText("The extensions directory could not be read.")
            self.status.setText(self.manager.discovery_error)
        elif records:
            self.list.setCurrentRow(0)
            self.status.setText(f"{len(records)} extension(s) installed.")
        else:
            self.details.setText("No extensions are installed.")
            self.status.setText("Install a local directory containing extension.json.")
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
            self.details.setText("Select an extension to see its details.")
            self.enable_button.setEnabled(False)
            self.disable_button.setEnabled(False)
            self.remove_button.setEnabled(False)
            return

        manifest = record.manifest
        lines = [
            f"Name: {record.name}",
            f"ID: {record.id}",
            f"Version: {manifest.version if manifest is not None else '-'}",
            f"Author: {manifest.author if manifest is not None else '-'}",
            f"License: {manifest.license if manifest is not None else '-'}",
            f"API version: {manifest.api_version if manifest is not None else '-'}",
            f"Permissions: {describe_permissions(record.permissions)}",
            f"Status: {record.status}{' (loaded)' if record.loaded else ''}",
            f"Directory: {record.directory}",
        ]
        if manifest is not None:
            lines.append(f"Description: {manifest.description}")
        if record.error:
            lines.append(f"Error: {record.error}")
        self.details.setText("\n".join(lines))

        self.enable_button.setEnabled(manifest is not None and not record.loaded)
        self.disable_button.setEnabled(record.loaded or record.status == "enabled")
        self.remove_button.setEnabled(True)

    def _install(self) -> None:
        start = self.manager.project_root or Path.cwd()
        directory = QFileDialog.getExistingDirectory(
            self,
            "Install Extension Directory",
            str(start),
        )
        if directory:
            self._install_source(Path(directory))

    def _install_zip(self) -> None:
        start = self.manager.project_root or Path.cwd()
        archive, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Install Extension ZIP",
            str(start),
            "Extension archives (*.zip);;All files (*)",
        )
        if archive:
            self._install_source(Path(archive))

    def _install_source(self, source: Path) -> None:
        try:
            record = self.manager.install(source)
        except DsapError as exc:
            self._show_error("Install failed", exc)
            return
        self.status_message.emit(f"Installed {record.id} (disabled)")
        self.refresh()

    def _enable(self) -> None:
        record = self._selected_record()
        if record is None:
            return
        try:
            updated = self.manager.enable(record.id)
        except DsapError as exc:
            self._show_error("Enable failed", exc)
            return
        if updated.error:
            self._update_details()
            self._show_error("Enable failed", DsapError(updated.error))
        else:
            self.refresh()
            self.status_message.emit(f"Enabled {updated.id}")

    def _disable(self) -> None:
        record = self._selected_record()
        if record is None:
            return
        try:
            updated = self.manager.disable(record.id)
        except DsapError as exc:
            self._show_error("Disable failed", exc)
            return
        self.refresh()
        if updated.error:
            self._show_error("Disable warning", DsapError(updated.error))
        self.status_message.emit(f"Disabled {updated.id}")

    def _remove(self) -> None:
        record = self._selected_record()
        if record is None:
            return
        answer = QMessageBox.question(
            self,
            "Remove Extension",
            f"Delete the installed extension {record.id}?\n\n{record.directory}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.manager.remove(record.id)
        except DsapError as exc:
            self._show_error("Remove failed", exc)
            return
        self.status_message.emit(f"Removed {record.id}")
        self.refresh()

    def _show_error(self, title: str, error: DsapError) -> None:
        detail = error.message
        if error.hint:
            detail = f"{detail}\n\n{error.hint}"
        self.status.setText(detail)
        QMessageBox.warning(self, title, detail)


__all__ = ["ExtensionsPage"]
