# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from unittest.mock import call

from tagstudio.core.library.alchemy.enums import BrowsingState, SortingModeEnum
from tagstudio.core.utils.types import unwrap
from tagstudio.qt.ts_qt import QtDriver


def test_browsing_state_update(qt_driver: QtDriver):
    # Given
    entries = qt_driver.lib.all_entries(with_joins=True)
    ids = [e.id for e in entries]
    qt_driver.frame_content = ids
    qt_driver.main_window.thumb_layout.set_entries(ids)

    # no filter, both items are returned
    qt_driver.update_browsing_state()
    assert len(qt_driver.frame_content) == 2

    # filter by tag
    state = BrowsingState.from_tag_name("foo")
    qt_driver.update_browsing_state(state)
    assert len(qt_driver.frame_content) == 1
    entry = unwrap(qt_driver.lib.get_entry_full(qt_driver.frame_content[0]))
    assert list(entry.tags)[0].name == "foo"

    # When state is not changed, previous one is still applied
    qt_driver.update_browsing_state()
    assert len(qt_driver.frame_content) == 1
    entry = unwrap(qt_driver.lib.get_entry_full(qt_driver.frame_content[0]))
    assert list(entry.tags)[0].name == "foo"

    # When state property is changed, previous one is overwritten
    state = BrowsingState.from_path("*bar.md")
    qt_driver.update_browsing_state(state)
    assert len(qt_driver.frame_content) == 1
    entry = unwrap(qt_driver.lib.get_entry_full(qt_driver.frame_content[0]))
    assert list(entry.tags)[0].name == "bar"


def test_close_library(qt_driver: QtDriver):
    # Given
    qt_driver.close_library()

    # Then
    assert qt_driver.lib.library_dir is None
    assert not qt_driver.frame_content
    assert not qt_driver.selected
    assert len(qt_driver.main_window.thumb_layout._entry_ids) == 0

    # close library again to see there's no error
    qt_driver.close_library()
    qt_driver.close_library(is_shutdown=True)


class TestDateSectionSorting:
    def test_date_modified_sorting_builds_sections(self, qt_driver: QtDriver):
        qt_driver.update_browsing_state()

        layout = qt_driver.main_window.thumb_layout
        assert qt_driver.browsing_history.current.sorting_mode is SortingModeEnum.DATE_MODIFIED
        assert layout._sections is not None
        assert [len(s.entry_ids) for s in layout._sections] == [2]

    def test_switching_sorting_mode_closes_sections_cleanly(self, qt_driver: QtDriver):
        qt_driver.update_browsing_state()
        layout = qt_driver.main_window.thumb_layout
        assert layout._sections is not None

        qt_driver.update_browsing_state(
            qt_driver.browsing_history.current.with_sorting_mode(SortingModeEnum.FILE_NAME)
        )

        assert qt_driver.browsing_history.current.sorting_mode is SortingModeEnum.FILE_NAME
        assert layout._sections is None
        assert all(header.isHidden() for header in layout._section_headers)


class TestFolderNavigation:
    def test_folder_selected_callback_filters_by_folder(self, qt_driver: QtDriver):
        qt_driver.folder_selected_callback("one")

        assert qt_driver.browsing_history.current.query == 'path:"one/*"'
        assert len(qt_driver.frame_content) == 1
        entry = unwrap(qt_driver.lib.get_entry_full(qt_driver.frame_content[0]))
        assert entry.path.as_posix() == "one/two/bar.md"

    def test_folder_selected_callback_updates_search_field(self, qt_driver: QtDriver):
        qt_driver.folder_selected_callback("one")

        # The callback sets the query, and update_browsing_state syncs it back.
        calls = qt_driver.main_window.search_field.setText.call_args_list
        assert all(c == call('path:"one/*"') for c in calls)

    def test_folder_selected_callback_replaces_previous_folder(self, qt_driver: QtDriver):
        qt_driver.folder_selected_callback("one")
        qt_driver.folder_selected_callback("nonexistent")

        assert qt_driver.browsing_history.current.query == 'path:"nonexistent/*"'
        assert len(qt_driver.frame_content) == 0

    def test_folder_selected_callback_root_restores_all(self, qt_driver: QtDriver):
        qt_driver.folder_selected_callback("one")
        qt_driver.folder_selected_callback("")

        assert qt_driver.browsing_history.current.query == ""
        assert len(qt_driver.frame_content) == 2

    def test_folder_selected_callback_combines_with_existing_query(self, qt_driver: QtDriver):
        qt_driver.update_browsing_state(BrowsingState.from_search_query('path:"one/*"'))
        qt_driver.folder_selected_callback("one")

        # Selecting the same folder again must not stack duplicate path terms.
        assert qt_driver.browsing_history.current.query == 'path:"one/*"'
