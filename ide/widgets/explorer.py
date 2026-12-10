"""Explorer page: project summary and a deterministic file tree."""

from __future__ import annotations

from pathlib import Path

from dsap.config import LoadedProject
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStyle,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ide.files import FileAccessError, FileNode, build_file_tree
from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr


class ExplorerPage(QWidget):
    """Project summary plus a file tree that opens files on double-click."""

    file_open_requested = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        language: str = DEFAULT_LANGUAGE,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("explorerPage")
        self._language = normalise_language(language)
        self._project: LoadedProject | None = None
        self._project_error: str | None = None
        self._read_error: str | None = None
        self._excluded_paths: tuple[Path, ...] = ()
        self._items_by_path: dict[Path, QTreeWidgetItem] = {}

        self.project_label = QLabel(self)
        self.project_label.setObjectName("explorerProject")
        self.project_label.setWordWrap(True)
        self.project_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.description = QLabel(self)
        self.description.setObjectName("sidebarDescription_explorer")
        self.description.setWordWrap(True)

        self.tree = QTreeWidget(self)
        self.tree.setObjectName("fileTree")
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setIndentation(14)
        self.tree.setAnimated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.setExpandsOnDoubleClick(True)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)

        self.refresh_button = QPushButton(self)
        self.refresh_button.setObjectName("refreshFileTree")
        self.refresh_button.clicked.connect(self.refresh)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.addWidget(self.refresh_button)
        controls.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.project_label)
        layout.addWidget(self.description)
        layout.addLayout(controls)
        layout.addWidget(self.tree, 1)

        self.retranslate(self._language)
        self.set_project(None, None)

    @property
    def language(self) -> str:
        """Return the current interface language code."""

        return self._language

    def set_project(self, project: LoadedProject | None, error: str | None = None) -> None:
        """Update the summary and rebuild the tree for *project*."""

        self._project = project
        self._project_error = error
        self._read_error = None
        if project is None:
            self.tree.clear()
            self._items_by_path.clear()
            self.refresh_button.setEnabled(False)
            self.tree.setEnabled(False)
            self._refresh_project_label()
            return

        config = project.config
        self._excluded_paths = (
            project.root / config.build.output,
            project.root / "build",
        )
        self.refresh_button.setEnabled(True)
        self.tree.setEnabled(True)
        self._refresh_project_label()
        self.refresh()

    def retranslate(self, language: str) -> None:
        """Update application-owned text for *language*."""

        self._language = normalise_language(language)
        self.description.setText(tr(self._language, "explorer.description"))
        self.refresh_button.setText(tr(self._language, "explorer.refresh"))
        self._refresh_project_label()

    def refresh(self) -> None:
        """Rescan the project tree, preserving expanded directories."""

        if self._project is None:
            return
        expanded = {path for path, item in self._items_by_path.items() if item.isExpanded()}
        self.tree.clear()
        self._items_by_path.clear()
        self._read_error = None

        try:
            root = build_file_tree(
                self._project.root,
                excluded_paths=self._excluded_paths,
            )
        except FileAccessError as exc:
            self._read_error = exc.message
            self._refresh_project_label()
            return

        self._refresh_project_label()
        root_item = self._add_node(None, root)
        root_item.setExpanded(True)
        for path, item in self._items_by_path.items():
            if path in expanded:
                item.setExpanded(True)

    def _refresh_project_label(self) -> None:
        if self._read_error is not None:
            self.project_label.setText(
                tr(
                    self._language,
                    "explorer.read_error",
                    message=self._read_error,
                )
            )
            return
        if self._project is None:
            if self._project_error is not None:
                self.project_label.setText(
                    tr(
                        self._language,
                        "explorer.project_error",
                        error=self._project_error,
                    )
                )
            else:
                self.project_label.setText(tr(self._language, "explorer.no_project"))
            return

        config = self._project.config
        self.project_label.setText(
            tr(
                self._language,
                "explorer.project_summary",
                name=config.project.name,
                bundle=config.project.bundle_id,
                target=config.target.minimum_version,
                root=self._project.root,
            )
        )

    def _add_node(
        self,
        parent: QTreeWidgetItem | None,
        node: FileNode,
    ) -> QTreeWidgetItem:
        item = QTreeWidgetItem([node.name])
        item.setData(0, Qt.ItemDataRole.UserRole, node)
        item.setToolTip(0, str(node.path))
        if node.is_directory:
            item.setIcon(0, self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon))
            for child in node.children:
                self._add_node(item, child)
        else:
            item.setIcon(0, self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon))

        if parent is None:
            self.tree.addTopLevelItem(item)
        else:
            parent.addChild(item)
        self._items_by_path[node.path] = item
        return item

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        del column
        node = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(node, FileNode) and not node.is_directory:
            self.file_open_requested.emit(str(node.path))

    def reveal_path(self, path: Path) -> bool:
        """Select and scroll to *path* when it is present in the tree."""

        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        item = self._items_by_path.get(resolved)
        if item is None:
            return False
        parent = item.parent()
        while parent is not None:
            parent.setExpanded(True)
            parent = parent.parent()
        self.tree.setCurrentItem(item)
        self.tree.scrollToItem(item)
        return True

    def find_item(self, path: Path) -> QTreeWidgetItem | None:
        """Return the tree item for *path* (used by tests and reveal)."""

        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        return self._items_by_path.get(resolved)


__all__ = ["ExplorerPage"]
