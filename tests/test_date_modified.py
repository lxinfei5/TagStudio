# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import os
from datetime import datetime as dt
from pathlib import Path

import pytest

from tagstudio.core.library.alchemy.enums import BrowsingState, SortingModeEnum
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.library.refresh import RefreshTracker
from tagstudio.core.utils.types import unwrap


def add_dated_entries(library: Library) -> None:
    """Add entries with known date_modified values."""
    library.add_entries(
        [
            Entry(
                path=Path("day1/a.png"),
                fields=[],
                date_modified=dt(2024, 1, 1, 10, 0),
            ),
            Entry(
                path=Path("day1/b.png"),
                fields=[],
                date_modified=dt(2024, 1, 1, 18, 30),
            ),
            Entry(
                path=Path("day2/c.png"),
                fields=[],
                date_modified=dt(2024, 1, 2, 12, 0),
            ),
            Entry(
                path=Path("day3/d.png"),
                fields=[],
                date_modified=dt(2024, 1, 3, 12, 0),
            ),
        ]
    )


def touch_file(library_dir: Path, relative: Path, mtime: float) -> Path:
    """Create a real file with a specific modification time."""
    file_path = library_dir / relative
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(b"test")
    os.utime(file_path, (mtime, mtime))
    return file_path


@pytest.fixture
def prepared_library(library: Library, library_dir: Path) -> Library:
    """A library whose fixture entries also exist on disk with a known mtime."""
    touch_file(library_dir, Path("foo.txt"), 1_700_000_000)
    touch_file(library_dir, Path("one/two/bar.md"), 1_700_000_000)
    return library


class TestSortingMode:
    def test_default_sorting_is_date_modified(self):
        # The grid defaults to by-day sections built on date_modified.
        assert BrowsingState().sorting_mode is SortingModeEnum.DATE_MODIFIED

    def test_sorting_mode_enum_value_is_translation_key(self):
        assert SortingModeEnum.DATE_MODIFIED.value == "file.date_modified"

    def test_sort_by_date_modified_descending(self, library: Library):
        add_dated_entries(library)
        results = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=False),
            page_size=100,
        )
        paths = [e.path.as_posix() for e in library.get_entries(results.ids)]
        # The two undated fixture entries sort last (NULLs are smallest).
        assert paths[:4] == ["day3/d.png", "day2/c.png", "day1/b.png", "day1/a.png"]
        assert len(paths) == 6

    def test_sort_by_date_modified_ascending(self, library: Library):
        add_dated_entries(library)
        results = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=True),
            page_size=100,
        )
        paths = [e.path.as_posix() for e in library.get_entries(results.ids)]
        # The two undated fixture entries sort first (NULLs are smallest).
        assert paths[2:] == ["day1/a.png", "day1/b.png", "day2/c.png", "day3/d.png"]

    def test_undated_entries_sort_last_when_descending(self, library: Library):
        # Entries with no date_modified (legacy libraries before backfill)
        # cluster at the end, tie-broken by id descending.
        library.add_entries([Entry(path=Path("undated/x.png"), fields=[], date_modified=None)])
        add_dated_entries(library)
        results = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=False),
            page_size=100,
        )
        null_ids_desc = [
            library.get_entry_full_by_path(Path("undated/x.png")).id,
            library.get_entry_full_by_path(Path("one/two/bar.md")).id,
            library.get_entry_full_by_path(Path("foo.txt")).id,
        ]
        assert results.ids[-3:] == null_ids_desc


class TestSortingDeterminism:
    def test_identical_mtimes_are_tiebroken_by_id(self, library: Library):
        # Batch-copied files all share one mtime; the order within that day
        # must be deterministic so sections do not jitter between queries.
        # Insertion order (m, a, z) opposes filename order so the assertions
        # below distinguish an id tiebreak from a filename sort.
        same = dt(2024, 1, 1, 12, 0)
        for name in ("m", "a", "z"):
            library.add_entries(
                [Entry(path=Path(f"ties/{name}.png"), fields=[], date_modified=same)]
            )
        ids = {
            name: unwrap(library.get_entry_full_by_path(Path(f"ties/{name}.png"))).id
            for name in ("m", "a", "z")
        }
        assert ids["m"] < ids["a"] < ids["z"]

        descending = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=False),
            page_size=100,
        )
        assert descending.ids[:3] == [ids["z"], ids["a"], ids["m"]]

        ascending = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=True),
            page_size=100,
        )
        # NULL dates come first; the tied entries follow in id order.
        assert ascending.ids[-3:] == [ids["m"], ids["a"], ids["z"]]

    def test_identical_mtime_order_is_stable_across_queries(self, library: Library):
        same = dt(2024, 1, 1, 12, 0)
        library.add_entries(
            [Entry(path=Path(f"ties/f{i}.png"), fields=[], date_modified=same) for i in range(10)]
        )
        first = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=False),
            page_size=100,
        )
        second = library.search_library(
            BrowsingState(sorting_mode=SortingModeEnum.DATE_MODIFIED, ascending=False),
            page_size=100,
        )
        assert first.ids == second.ids


class TestGetEntryDates:
    def test_returns_id_to_date_mapping(self, library: Library):
        add_dated_entries(library)
        entry = library.get_entry_full_by_path(Path("day1/a.png"))
        assert entry is not None
        dates = library.get_entry_dates([entry.id])
        assert dates[entry.id] == dt(2024, 1, 1, 10, 0)

    def test_missing_ids_map_to_none(self, library: Library):
        assert library.get_entry_dates([999_999])[999_999] is None

    def test_empty_input(self, library: Library):
        assert library.get_entry_dates([]) == {}


class TestBackfillDateModified:
    def test_backfill_fills_from_file_mtime(self, prepared_library: Library, library_dir: Path):
        expected = dt(2023, 6, 15, 14, 30)
        touch_file(library_dir, Path("dated/a.png"), expected.timestamp())
        entry = Entry(path=Path("dated/a.png"), fields=[])
        prepared_library.add_entries([entry])

        assert prepared_library.count_missing_date_modified() == 3

        processed = list(prepared_library.backfill_date_modified())
        assert processed == [3]

        dates = prepared_library.get_entry_dates([entry.id])
        assert dates[entry.id].replace(microsecond=0) == expected

    def test_backfill_leaves_missing_files_untouched(self, library: Library):
        entry = Entry(path=Path("vanished/a.png"), fields=[])
        library.add_entries([entry])

        list(library.backfill_date_modified())

        assert library.get_entry_dates([entry.id])[entry.id] is None

    def test_backfill_stops_when_library_closes(self, library: Library):
        # The generator runs on a background thread; a library closed
        # mid-run must end it without raising. Closing disposes the
        # engine (whose rows are already fetched by then), so simulate
        # the observable closed state: without the guard the generator
        # would yield a final progress count instead of ending silently.
        library.add_entries([Entry(path=Path(f"stoppable/f{i}.png"), fields=[]) for i in range(3)])
        backfill = library.backfill_date_modified()

        library.library_dir = None  # pyright: ignore[reportAttributeAccessIssue]

        assert list(backfill) == []

    def test_backfill_is_noop_without_missing_dates(self, prepared_library: Library):
        # A first pass fills the fixture entries from their files on disk.
        list(prepared_library.backfill_date_modified())
        assert prepared_library.count_missing_date_modified() == 0
        assert list(prepared_library.backfill_date_modified()) == []

    def test_backfill_yields_progress(self, prepared_library: Library, library_dir: Path):
        for i in range(12):
            touch_file(library_dir, Path(f"bulk/f{i:03}.png"), 1_700_000_000 + i)
            prepared_library.add_entries([Entry(path=Path(f"bulk/f{i:03}.png"), fields=[])])

        processed = list(prepared_library.backfill_date_modified())
        assert processed[-1] == 14
        assert prepared_library.count_missing_date_modified() == 0


class TestRefreshPopulatesDateModified:
    def test_save_new_files_sets_mtime(self, library: Library, library_dir: Path):
        mtime = dt(2024, 8, 20, 9, 15)
        touch_file(library_dir, Path("scanned/new.png"), mtime.timestamp())

        tracker = RefreshTracker(library)
        tracker.files_not_in_library = [Path("scanned/new.png")]
        list(tracker.save_new_files())

        entry = library.get_entry_full_by_path(Path("scanned/new.png"))
        assert entry is not None
        assert entry.date_modified.replace(microsecond=0) == mtime

    def test_save_new_files_handles_vanished_file(self, library: Library, library_dir: Path):
        tracker = RefreshTracker(library)
        tracker.files_not_in_library = [Path("gone/now.png")]
        list(tracker.save_new_files())

        entry = library.get_entry_full_by_path(Path("gone/now.png"))
        assert entry is not None
        assert entry.date_modified is None
