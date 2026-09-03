# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidgetItemIterator

from tagstudio.qt.mixed.folder_tree_panel import FolderTreePanel
from tagstudio.qt.translations import Translations
from tagstudio.qt.ts_qt import QtDriver


@pytest.fixture
def panel(qtbot, qt_driver: QtDriver) -> FolderTreePanel:
    widget = FolderTreePanel(qt_driver)
    qtbot.addWidget(widget)
    return widget


def find_item(panel: FolderTreePanel, path: str):
    iterator = QTreeWidgetItemIterator(panel.tree, QTreeWidgetItemIterator.IteratorFlag.All)
    while item := iterator.value():
        if item.data(0, Qt.ItemDataRole.UserRole) == path:
            return item
        iterator += 1
    return None


class TestFolderTreePanel:
    def test_tree_structure_from_library(self, panel: FolderTreePanel):
        # The fixture library contains "foo.txt" and "one/two/bar.md".
        assert panel.tree.topLevelItemCount() == 2
        all_files = panel.tree.topLevelItem(0)
        assert Translations["folders.all_files"] in all_files.text(0)
        assert "2" in all_files.text(0)

        one = panel.tree.topLevelItem(1)
        assert one.text(0).startswith("one")
        assert one.childCount() == 1
        assert one.child(0).text(0).startswith("two (1)")

    def test_items_carry_relative_paths(self, panel: FolderTreePanel):
        assert find_item(panel, "") is not None
        assert find_item(panel, "one") is not None
        assert find_item(panel, "one/two") is not None
        assert find_item(panel, "one/two/three") is None

    def test_click_folder_emits_path(self, panel: FolderTreePanel, qtbot):
        item = find_item(panel, "one/two")
        with qtbot.waitSignal(panel.folder_selected) as blocker:
            panel.tree.itemClicked.emit(item, 0)
        assert blocker.args == ["one/two"]

    def test_click_all_files_emits_empty_path(self, panel: FolderTreePanel, qtbot):
        item = find_item(panel, "")
        with qtbot.waitSignal(panel.folder_selected) as blocker:
            panel.tree.itemClicked.emit(item, 0)
        assert blocker.args == [""]

    def test_selection_is_restored_after_rebuild(self, panel: FolderTreePanel):
        item = find_item(panel, "one/two")
        panel.tree.itemClicked.emit(item, 0)

        panel.rebuild()

        current = panel.tree.currentItem()
        assert current is not None
        assert current.data(0, Qt.ItemDataRole.UserRole) == "one/two"

    def test_empty_library_shows_all_files_only(self, qtbot):
        driver = SimpleNamespace(
            lib=SimpleNamespace(library_dir=Path("/tmp"), get_paths=lambda limit=-1: [])
        )
        empty_panel = FolderTreePanel(driver)  # pyright: ignore[reportArgumentType]
        qtbot.addWidget(empty_panel)
        assert empty_panel.tree.topLevelItemCount() == 1
        assert Translations["folders.all_files"] in empty_panel.tree.topLevelItem(0).text(0)

    def test_rebuild_without_open_library_is_safe(self, qtbot):
        # The panel is constructed before any library opens (MainWindow startup).
        driver = SimpleNamespace(lib=SimpleNamespace(library_dir=None))
        panel = FolderTreePanel(driver)  # pyright: ignore[reportArgumentType]
        qtbot.addWidget(panel)
        assert panel.tree.topLevelItemCount() == 0

        panel.rebuild()
        assert panel.tree.topLevelItemCount() == 0
