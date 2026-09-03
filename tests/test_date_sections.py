# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from datetime import datetime as dt

import pytest

from tagstudio.core.library.alchemy.enums import SortingModeEnum
from tagstudio.core.library.date_sections import (
    DateSection,
    build_date_sections,
    compute_section_geometry,
    sections_enabled,
)


class TestSectionsEnabled:
    """The binding between grouping and sorting is a core product rule."""

    @pytest.mark.parametrize("mode", list(SortingModeEnum))
    def test_only_date_modified_enables_sections(self, mode: SortingModeEnum):
        assert sections_enabled(mode) is (mode == SortingModeEnum.DATE_MODIFIED)


def section_days(sections: list[DateSection]) -> list[object]:
    return [s.day for s in sections]


class TestBuildDateSections:
    def test_empty(self):
        assert build_date_sections([], {}) == []

    def test_single_entry(self):
        sections = build_date_sections([1], {1: dt(2024, 1, 15, 8, 0)})
        assert len(sections) == 1
        assert sections[0].day == dt(2024, 1, 15).date()
        assert sections[0].entry_ids == [1]

    def test_same_day_different_times_grouped(self):
        ids = [1, 2, 3]
        dates = {
            1: dt(2024, 1, 15, 0, 0),
            2: dt(2024, 1, 15, 12, 30),
            3: dt(2024, 1, 15, 23, 59, 59),
        }
        sections = build_date_sections(ids, dates)
        assert len(sections) == 1
        assert sections[0].entry_ids == ids

    def test_midnight_boundary_splits_sections(self):
        ids = [1, 2]
        dates = {1: dt(2024, 1, 15, 23, 59), 2: dt(2024, 1, 16, 0, 1)}
        sections = build_date_sections(ids, dates)
        assert len(sections) == 2
        assert sections[0].day == dt(2024, 1, 15).date()
        assert sections[1].day == dt(2024, 1, 16).date()

    def test_input_order_is_preserved(self):
        # Entries are expected pre-sorted by the SQL query; grouping must not reorder.
        ids = [7, 3, 9]
        dates = {7: dt(2024, 5, 1), 3: dt(2024, 5, 1), 9: dt(2024, 5, 1)}
        sections = build_date_sections(ids, dates)
        assert len(sections) == 1
        assert sections[0].entry_ids == [7, 3, 9]

    def test_non_consecutive_same_day_makes_two_sections(self):
        ids = [1, 2, 3]
        dates = {1: dt(2024, 5, 1), 2: dt(2024, 5, 2), 3: dt(2024, 5, 1)}
        sections = build_date_sections(ids, dates)
        assert section_days(sections) == [
            dt(2024, 5, 1).date(),
            dt(2024, 5, 2).date(),
            dt(2024, 5, 1).date(),
        ]

    def test_none_dates_grouped_together(self):
        sections = build_date_sections([1, 2, 3], {1: None, 2: None, 3: None})
        assert len(sections) == 1
        assert sections[0].day is None
        assert sections[0].entry_ids == [1, 2, 3]

    def test_none_dates_only_group_when_consecutive(self):
        ids = [1, 2, 3]
        dates = {1: None, 2: dt(2024, 5, 2), 3: None}
        sections = build_date_sections(ids, dates)
        assert len(sections) == 3
        assert section_days(sections) == [None, dt(2024, 5, 2).date(), None]

    def test_missing_date_key_is_treated_as_unknown(self):
        sections = build_date_sections([1, 2], {2: dt(2024, 5, 2)})
        assert len(sections) == 2
        assert sections[0].day is None
        assert sections[0].entry_ids == [1]

    def test_no_empty_sections_are_emitted(self):
        sections = build_date_sections([1], {1: dt(2024, 5, 1)})
        for section in sections:
            assert len(section.entry_ids) > 0

    def test_single_day_huge_section(self):
        # Batch-copied files all share one mtime day; grouping must stay O(n).
        ids = list(range(10_000))
        dates = dict.fromkeys(ids, dt(2024, 5, 1))
        sections = build_date_sections(ids, dates)
        assert len(sections) == 1
        assert len(sections[0].entry_ids) == 10_000


class TestComputeSectionGeometry:
    # Geometry parameters: per_row=4, row_height=100, header_height=30, spacing=8
    def test_empty_sections(self):
        assert compute_section_geometry([], 4, 100, 30, 8) == []

    def test_zero_per_row_returns_empty(self):
        section = DateSection(day=dt(2024, 5, 1).date(), entry_ids=[1])
        assert compute_section_geometry([section], 0, 100, 30, 8) == []

    def test_single_section_layout(self):
        section = DateSection(day=dt(2024, 5, 1).date(), entry_ids=[1, 2, 3, 4, 5])
        geo = compute_section_geometry([section], 4, 100, 30, 8)
        assert len(geo) == 1
        assert geo[0].start == 0
        assert geo[0].count == 5
        assert geo[0].y == 0
        # The grid starts below the header.
        assert geo[0].grid_y == 30
        # 5 entries at 4 per row take 2 rows: header + 2 rows.
        assert geo[0].height == 30 + 2 * 100

    def test_partial_last_row(self):
        section = DateSection(day=dt(2024, 5, 1).date(), entry_ids=[1, 2, 3, 4, 5, 6, 7])
        geo = compute_section_geometry([section], 4, 100, 30, 8)
        assert geo[0].height == 30 + 2 * 100

    def test_full_rows_only(self):
        section = DateSection(day=dt(2024, 5, 1).date(), entry_ids=[1, 2, 3, 4])
        geo = compute_section_geometry([section], 4, 100, 30, 8)
        assert geo[0].height == 30 + 1 * 100

    def test_sections_are_stacked_in_order(self):
        sections = [
            DateSection(day=dt(2024, 5, 1).date(), entry_ids=[1, 2, 3, 4]),
            DateSection(day=dt(2024, 5, 2).date(), entry_ids=[5, 6]),
        ]
        geo = compute_section_geometry(sections, 4, 100, 30, 8)
        assert geo[0].y == 0
        assert geo[0].height == 30 + 100
        # Second section starts right after the first one plus spacing.
        assert geo[1].y == geo[0].y + geo[0].height + 8
        assert geo[1].grid_y == geo[1].y + 30
        assert geo[1].start == 4
        assert geo[1].count == 2

    def test_geometry_is_monotonic(self):
        sections = [
            DateSection(day=dt(2024, 5, day).date(), entry_ids=list(range(i, i + 3)))
            for i, day in zip(range(0, 30, 3), range(1, 11), strict=True)
        ]
        geo = compute_section_geometry(sections, 4, 100, 30, 8)
        previous_bottom = 0
        for g in geo:
            assert g.y >= previous_bottom
            assert g.grid_y == g.y + 30
            assert g.height >= 30
            previous_bottom = g.y + g.height
