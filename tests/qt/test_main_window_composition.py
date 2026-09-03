# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from tagstudio.core.library.alchemy.enums import SortingModeEnum
from tagstudio.qt.mixed.folder_tree_panel import FolderTreePanel
from tagstudio.qt.ts_qt import QtDriver
from tagstudio.qt.views.main_window import MainWindow


def test_main_window_composition(qtbot, qt_driver: QtDriver):
    """The real MainWindow wires the folder tree next to the entry grid."""
    window = MainWindow(qt_driver)
    qtbot.addWidget(window)

    splitter = window.content_splitter
    assert splitter.count() == 3
    assert splitter.widget(0) is window.folder_tree_panel
    assert isinstance(window.folder_tree_panel, FolderTreePanel)
    # The entry grid stays in the middle, preview panel last.
    assert splitter.widget(1) is window.entry_list_container
    assert splitter.widget(2) is window.preview_panel


def test_main_window_sorting_combobox_offers_date_modified(qtbot, qt_driver: QtDriver):
    window = MainWindow(qt_driver)
    qtbot.addWidget(window)

    modes = [
        window.sorting_mode_combobox.itemData(i)
        for i in range(window.sorting_mode_combobox.count())
    ]
    assert SortingModeEnum.DATE_MODIFIED in modes
