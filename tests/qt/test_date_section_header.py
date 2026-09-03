# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from datetime import date, timedelta

import pytest

from tagstudio.qt.mixed.date_section_header import DateSectionHeader
from tagstudio.qt.translations import Translations


@pytest.fixture
def header(qtbot) -> DateSectionHeader:
    widget = DateSectionHeader()
    qtbot.addWidget(widget)
    return widget


class TestDateSectionHeader:
    def test_today(self, header: DateSectionHeader):
        header.set_section(date.today(), 3)
        assert header.date_label.text() == Translations["sections.today"]
        assert "3" in header.count_label.text()

    def test_yesterday(self, header: DateSectionHeader):
        header.set_section(date.today() - timedelta(days=1), 12)
        assert header.date_label.text() == Translations["sections.yesterday"]
        assert "12" in header.count_label.text()

    def test_regular_date_is_formatted(self, header: DateSectionHeader):
        header.set_section(date(2024, 1, 15), 0)
        text = header.date_label.text()
        assert text != Translations["sections.today"]
        assert text != Translations["sections.unknown_date"]
        assert "2024" in text

    def test_unknown_date(self, header: DateSectionHeader):
        header.set_section(None, 1)
        assert header.date_label.text() == Translations["sections.unknown_date"]

    def test_count_label_singular(self, header: DateSectionHeader):
        header.set_section(date(2024, 1, 15), 1)
        assert header.count_label.text() == Translations["sections.item_count.singular"]

    def test_count_label_plural(self, header: DateSectionHeader):
        header.set_section(date(2024, 1, 15), 2)
        assert header.count_label.text() == Translations.format("sections.item_count", count=2)

    def test_height_is_stable_for_layout_math(self, header: DateSectionHeader):
        header.set_section(date(2024, 1, 15), 5)
        # The layout math relies on the header's fixed height.
        assert header.minimumHeight() == DateSectionHeader.HEADER_HEIGHT
        assert header.maximumHeight() == DateSectionHeader.HEADER_HEIGHT
