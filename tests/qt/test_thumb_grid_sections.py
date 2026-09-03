# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from datetime import datetime as dt
from pathlib import Path

import pytest
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QScrollArea, QWidget

from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.library.date_sections import build_date_sections
from tagstudio.qt.mixed.date_section_header import DateSectionHeader
from tagstudio.qt.thumb_grid_layout import ThumbGridLayout
from tagstudio.qt.ts_qt import QtDriver


@pytest.fixture
def layout(qtbot, qt_driver: QtDriver) -> ThumbGridLayout:
    # A third entry so the grid has entries on three distinct days.
    qt_driver.lib.add_entries([Entry(path=Path("three/c.png"), fields=[])])

    scroll_area = QScrollArea()
    grid_widget = QWidget()
    grid = ThumbGridLayout(qt_driver, scroll_area)
    grid.setSpacing(8)
    grid_widget.setLayout(grid)
    scroll_area.setWidget(grid_widget)
    qtbot.addWidget(scroll_area)
    scroll_area.resize(800, 600)
    return grid


def section_ids(qt_driver: QtDriver) -> list[int]:
    return [e.id for e in qt_driver.lib.all_entries()]


def dated_sections(ids: list[int]) -> list:
    dates = {
        ids[0]: dt(2024, 1, 1, 8, 0),
        ids[1]: dt(2024, 1, 2, 8, 0),
        ids[2]: None,
    }
    return build_date_sections(ids, dates)


class TestSectionGeometryInLayout:
    def test_sections_add_header_height(self, layout: ThumbGridLayout, qt_driver: QtDriver):
        ids = section_ids(qt_driver)
        layout.set_entries(ids)
        flat_height = layout.heightForWidth(800)
        assert flat_height > 0
        _, _, height_offset = layout._size(800)

        layout.set_entries(ids, dated_sections(ids))
        # Each section starts its own row below its header.
        expected = 3 * (DateSectionHeader.HEADER_HEIGHT + height_offset) + 2 * layout.spacing()
        assert layout.heightForWidth(800) == expected
        assert layout.heightForWidth(800) > flat_height

    def test_set_geometry_places_headers(self, layout: ThumbGridLayout, qt_driver: QtDriver):
        ids = section_ids(qt_driver)
        layout.set_entries(ids, dated_sections(ids))
        layout.setGeometry(QRect(0, 0, 768, 560))

        assert len(layout._section_headers) == 3
        first, second, third = layout._section_headers
        assert not first.isHidden()
        assert first.geometry().y() == 0
        assert first.geometry().width() == 768
        assert second.geometry().y() > first.geometry().y()
        assert third.geometry().y() > second.geometry().y()

    def test_entries_render_below_their_header(self, layout: ThumbGridLayout, qt_driver: QtDriver):
        ids = section_ids(qt_driver)
        layout.set_entries(ids, dated_sections(ids))
        layout.setGeometry(QRect(0, 0, 768, 560))

        thumb = layout._item_thumbs[0]
        assert thumb.geometry().y() >= DateSectionHeader.HEADER_HEIGHT

    def test_switching_to_flat_mode_hides_headers(
        self, layout: ThumbGridLayout, qt_driver: QtDriver
    ):
        ids = section_ids(qt_driver)
        layout.set_entries(ids, dated_sections(ids))
        layout.setGeometry(QRect(0, 0, 768, 560))
        assert not layout._section_headers[0].isHidden()

        layout.set_entries(ids)
        layout.setGeometry(QRect(0, 0, 768, 560))

        assert layout._sections is None
        assert all(header.isHidden() for header in layout._section_headers)

    def test_flat_mode_positions_at_rows(self, layout: ThumbGridLayout, qt_driver: QtDriver):
        ids = section_ids(qt_driver)
        layout.set_entries(ids)
        layout.setGeometry(QRect(0, 0, 768, 560))

        thumb = layout._item_thumbs[0]
        assert thumb.geometry().y() < DateSectionHeader.HEADER_HEIGHT
