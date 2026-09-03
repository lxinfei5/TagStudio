# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

from tagstudio.core.library.folder_tree import FolderNode, build_folder_tree
from tagstudio.qt.translations import Translations

# Only import for type checking/autocompletion, will not be imported at runtime.
if TYPE_CHECKING:
    from tagstudio.qt.ts_qt import QtDriver


class FolderTreePanel(QWidget):
    """A tree of the folders found inside the library.

    Selecting a folder emits its relative path so the driver can combine a
    path filter with the current search query.
    """

    folder_selected = Signal(str)

    def __init__(self, driver: "QtDriver", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("folder_tree_panel")
        self.driver = driver
        self._selected_path: str | None = None

        title = QLabel(Translations["folders.title"], self)
        title.setObjectName("folder_tree_title")

        self.tree = QTreeWidget(self)
        self.tree.setObjectName("folder_tree")
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(True)
        self.tree.itemClicked.connect(self._on_item_clicked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 4, 8)
        layout.setSpacing(4)
        layout.addWidget(title)
        layout.addWidget(self.tree)

        self.rebuild()

    def rebuild(self) -> None:
        """Rebuild the tree from the library's entry paths."""
        self.tree.clear()
        if self.driver.lib.library_dir is None:
            # No library is open; keep the tree empty.
            return
        paths = self.driver.lib.get_paths()
        root = build_folder_tree(paths)

        all_files = QTreeWidgetItem([f"{Translations['folders.all_files']} ({len(paths)})"])
        all_files.setData(0, Qt.ItemDataRole.UserRole, "")
        self.tree.addTopLevelItem(all_files)

        for child in root.children.values():
            self.__add_node(child, None)

        self.__restore_selection()

    def _on_item_clicked(self, item: QTreeWidgetItem) -> None:
        path = item.data(0, Qt.ItemDataRole.UserRole)
        self._selected_path = path
        self.folder_selected.emit(path)

    def __add_node(self, node: FolderNode, parent_item: QTreeWidgetItem | None) -> None:
        item = QTreeWidgetItem([f"{node.name} ({node.file_count})"])
        item.setData(0, Qt.ItemDataRole.UserRole, node.path)
        if parent_item is None:
            self.tree.addTopLevelItem(item)
        else:
            parent_item.addChild(item)
        for child in node.children.values():
            self.__add_node(child, item)

    def __restore_selection(self) -> None:
        if not self._selected_path:
            return
        item = self.__find_item(self._selected_path)
        if item is not None:
            self.tree.setCurrentItem(item)

    def __find_item(self, path: str) -> QTreeWidgetItem | None:
        iterator = QTreeWidgetItemIterator(self.tree, QTreeWidgetItemIterator.IteratorFlag.All)
        while item := iterator.value():
            if item.data(0, Qt.ItemDataRole.UserRole) == path:
                return item
            iterator += 1
        return None
