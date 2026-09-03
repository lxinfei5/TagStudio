# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import math
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

from tagstudio.core.library.alchemy.enums import SortingModeEnum


@dataclass(frozen=True)
class DateSection:
    """A run of consecutive entries sharing the same calendar modification date.

    Attributes:
        day: The calendar date of the section, or None for entries with no
            known modification date.
        entry_ids: The entry IDs of the section, in display order.
    """

    day: date | None
    entry_ids: list[int]


def sections_enabled(sorting_mode: SortingModeEnum) -> bool:
    """Whether the grid should group entries into dated sections for a sorting mode.

    Grouping and sorting are bound: by-day sections are only meaningful when
    the grid is ordered by modification date, and must be cleanly disabled
    otherwise.
    """
    return sorting_mode == SortingModeEnum.DATE_MODIFIED


@dataclass(frozen=True)
class SectionGeometry:
    """Vertical layout geometry of one date section inside the thumbnail grid.

    Attributes:
        start: Flat entry index of the first entry in the section.
        count: Number of entries in the section.
        y: Top of the section (the section header).
        grid_y: Top of the first thumbnail row, below the header.
        height: Full section height including the header.
    """

    start: int
    count: int
    y: int
    grid_y: int
    height: int


def build_date_sections(
    entry_ids: Iterable[int],
    dates: dict[int, datetime | None],
) -> list[DateSection]:
    """Group consecutive entry IDs sharing the same calendar modification date.

    The input is expected to already be sorted by date (e.g. by a SQL query),
    so grouping is a single linear pass that preserves the input order. Entries
    whose date is missing from `dates` or is None are grouped under an unknown
    day (None).

    Args:
        entry_ids: Entry IDs in display order.
        dates: Mapping of entry ID to its modification date.

    Returns:
        A list of sections, one per run of consecutive identical days.
    """
    sections: list[DateSection] = []
    current_day: date | None = None
    current_ids: list[int] | None = None

    for entry_id in entry_ids:
        day: date | None = None
        modified = dates.get(entry_id)
        if modified is not None:
            day = modified.date()

        if current_ids is None or day != current_day:
            if current_ids is not None:
                sections.append(DateSection(day=current_day, entry_ids=current_ids))
            current_day = day
            current_ids = []
        current_ids.append(entry_id)

    if current_ids is not None:
        sections.append(DateSection(day=current_day, entry_ids=current_ids))

    return sections


def compute_section_geometry(
    sections: list[DateSection],
    per_row: int,
    row_height: int,
    header_height: int,
    spacing: int,
) -> list[SectionGeometry]:
    """Compute vertical layout geometry for dated sections.

    Each section renders a full-width header followed by its entry rows.
    Sections are stacked top to bottom, separated by `spacing`.

    Args:
        sections: The sections to lay out, in display order.
        per_row: Number of thumbnails per grid row.
        row_height: Height of a single thumbnail row.
        header_height: Height of a section header.
        spacing: Vertical spacing between sections and rows.

    Returns:
        Geometry per section, in the same order as `sections`.
    """
    if per_row <= 0:
        return []

    geometry: list[SectionGeometry] = []
    y = 0
    start = 0
    for section in sections:
        count = len(section.entry_ids)
        height = header_height + math.ceil(count / per_row) * row_height
        geometry.append(
            SectionGeometry(
                start=start,
                count=count,
                y=y,
                grid_y=y + header_height,
                height=height,
            )
        )
        y += height + spacing
        start += count

    return geometry
