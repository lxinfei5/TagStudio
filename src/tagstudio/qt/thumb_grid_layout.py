# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import math
import time
from bisect import bisect_right
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any, override

from PySide6.QtCore import QPoint, QRect, QSize, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLayout, QLayoutItem, QScrollArea

from tagstudio.core.constants import TAG_ARCHIVED, TAG_FAVORITE
from tagstudio.core.library.alchemy.enums import ItemType
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.library.date_sections import (
    DateSection,
    SectionGeometry,
    compute_section_geometry,
)
from tagstudio.core.utils.types import unwrap
from tagstudio.qt.mixed.date_section_header import DateSectionHeader
from tagstudio.qt.mixed.item_thumb import BadgeType, ItemThumb
from tagstudio.qt.qt_file_renderer import QtFileRenderer

if TYPE_CHECKING:
    from tagstudio.qt.ts_qt import QtDriver


class ThumbGridLayout(QLayout):
    # Id of first visible entry
    visible_changed = Signal(int)

    def __init__(self, driver: "QtDriver", scroll_area: QScrollArea) -> None:
        super().__init__(None)
        self.driver: QtDriver = driver
        self.scroll_area: QScrollArea = scroll_area

        self._item_thumbs: list[ItemThumb] = []
        self._items: list[QLayoutItem] = []

        self._entry_ids: list[int] = []
        self._entries: dict[int, Entry] = {}
        # Tag.id -> {Entry.id}
        self._tag_entries: dict[int, set[int]] = {}
        self._entry_paths: dict[Path, int] = {}
        # Entry.id -> _items[index]
        self._entry_items: dict[int, int] = {}

        self._render_results: dict[Path, Any] = {}
        self._renderer: QtFileRenderer = QtFileRenderer(self.driver.lib, self.driver.settings)
        self._renderer.updated.connect(self._on_rendered)
        self._render_cutoff: float = 0.0

        # Dated sections (Google Photos style) or None for a flat grid.
        self._sections: list[DateSection] | None = None
        self._section_headers: list[DateSectionHeader] = []
        self._section_geometry_cache: tuple[tuple, list[SectionGeometry]] | None = None
        self._section_starts: list[int] = []

        # _entry_ids[StartIndex:EndIndex], per_row
        self._last_page_update: tuple[int, int, int] | None = None

        self._scroll_to: int | None = None

    def scroll_to(self, entry_id: int):
        self._scroll_to = entry_id

    def set_entries(self, entry_ids: list[int], sections: list[DateSection] | None = None):
        """Set the entries to display, optionally grouped into dated sections.

        Rendering stays virtualized regardless of grouping: only the rows
        around the viewport are fetched and rendered, so a single section may
        hold tens of thousands of entries without performance impact.
        """
        self.scroll_area.verticalScrollBar().setValue(0)

        self._entry_ids = entry_ids
        self._entries.clear()
        self._tag_entries.clear()
        self._entry_paths.clear()

        self._entry_items.clear()
        self._render_results.clear()
        self.driver.thumb_job_queue.queue.clear()
        self._render_cutoff = time.time()
        self._set_sections(sections)

        base_size: tuple[int, int] = (
            self.driver.main_window.thumb_size,
            self.driver.main_window.thumb_size,
        )
        self.driver.thumb_job_queue.put(
            (
                self._renderer.render,
                (
                    self.driver.cache_manager,
                    self._render_cutoff,
                    Path(),
                    base_size,
                    self.driver.main_window.devicePixelRatio(),
                    True,
                    True,
                ),
            )
        )

        self._last_page_update = None

    def _set_sections(self, sections: list[DateSection] | None) -> None:
        """Activate dated sections, or cleanly deactivate them when None."""
        if sections:
            assert sum(len(s.entry_ids) for s in sections) == len(self._entry_ids)
        self._sections = sections if sections else None
        self._section_geometry_cache = None
        self._hide_section_headers()

    def update_selected(self):
        for item_thumb in self._item_thumbs:
            value = item_thumb.item_id in self.driver._selected
            item_thumb.thumb_button.set_selected(value)

    def add_tags(self, entry_ids: Iterable[int], tag_ids: Iterable[int]):
        for tag_id in tag_ids:
            self._tag_entries.setdefault(tag_id, set()).update(entry_ids)

    def remove_tags(self, entry_ids: Iterable[int], tag_ids: Iterable[int]):
        for tag_id in tag_ids:
            self._tag_entries.setdefault(tag_id, set()).difference_update(entry_ids)

    def _fetch_entries(self, ids: Iterable[int]):
        ids = [id for id in ids if id not in self._entries]
        entries = self.driver.lib.get_entries(ids)
        for entry in entries:
            self._entry_paths[unwrap(self.driver.lib.library_dir) / entry.path] = entry.id
            self._entries[entry.id] = entry

        tag_ids = [TAG_ARCHIVED, TAG_FAVORITE]
        tag_entries = self.driver.lib.get_tag_entries(tag_ids, ids)
        for tag_id, entries in tag_entries.items():
            self._tag_entries.setdefault(tag_id, set()).update(entries)

    def _on_rendered(self, timestamp: float, image: QPixmap, size: QSize, file_path: Path):
        if timestamp < self._render_cutoff:
            return
        self._render_results[file_path] = (timestamp, image, size, file_path)

        # If this is the loading image update all item_thumbs with pending thumbnails
        if file_path == Path():
            for path, entry_id in self._entry_paths.items():
                if self._render_results.get(path, None) is None:
                    self._update_thumb(entry_id, image, size, file_path)
            return

        if file_path not in self._entry_paths:
            return
        entry_id = self._entry_paths[file_path]
        self._update_thumb(entry_id, image, size, file_path)

    def _update_thumb(self, entry_id: int, image: QPixmap, size: QSize, file_path: Path):
        index = self._entry_items.get(entry_id)
        if index is None:
            return
        item_thumb = self._item_thumbs[index]
        item_thumb.update_thumb(image, file_path)
        item_thumb.update_size(size)
        item_thumb.set_filename_text(file_path)
        item_thumb.set_extension(file_path)

    def _item_thumb(self, index: int) -> ItemThumb:
        if w := getattr(self.driver, "main_window", None):
            base_size = (w.thumb_size, w.thumb_size)
        else:
            base_size = (128, 128)
        while index >= len(self._item_thumbs):
            show_filename = self.driver.settings.show_filenames_in_grid
            item = ItemThumb(
                ItemType.ENTRY,
                self.driver.lib,
                self.driver,
                base_size,
                show_filename_label=show_filename,
            )
            self._item_thumbs.append(item)
            self.addWidget(item)
        return self._item_thumbs[index]

    def _size(self, width: int) -> tuple[int, int, int]:
        if len(self._entry_ids) == 0:
            return 0, 0, 0
        spacing = self.spacing()

        _item_thumb = self._item_thumb(0)
        item = self._items[0]
        item_size = item.sizeHint()
        item_width = item_size.width()
        item_height = item_size.height()

        width_offset = item_width + spacing
        height_offset = item_height + spacing

        if width_offset == 0:
            return 0, 0, height_offset
        per_row = int(width / width_offset)

        return per_row, width_offset, height_offset

    @override
    def heightForWidth(self, arg__1: int) -> int:
        width = arg__1
        per_row, _, height_offset = self._size(width)
        if per_row == 0:
            return height_offset
        geometry = self._section_geometry(per_row, height_offset)
        if geometry:
            return geometry[-1].y + geometry[-1].height
        return math.ceil(len(self._entry_ids) / per_row) * height_offset

    def _section_geometry(self, per_row: int, height_offset: int) -> list[SectionGeometry]:
        """Return the cached section geometry for the current grid metrics."""
        if self._sections is None:
            return []
        key = (per_row, height_offset, self.spacing())
        if self._section_geometry_cache is None or self._section_geometry_cache[0] != key:
            geometry = compute_section_geometry(
                self._sections,
                per_row,
                height_offset,
                DateSectionHeader.HEADER_HEIGHT,
                self.spacing(),
            )
            self._section_geometry_cache = (key, geometry)
            self._section_starts = [g.start for g in geometry]
        return self._section_geometry_cache[1]

    def _section_of(self, index: int, geometry: list[SectionGeometry]) -> SectionGeometry | None:
        """Return the section containing a flat entry index, or None."""
        if not geometry:
            return None
        return geometry[bisect_right(self._section_starts, index) - 1]

    def _entry_y(
        self, index: int, geometry: list[SectionGeometry], per_row: int, height_offset: int
    ) -> int:
        """Return the vertical position of a flat entry index."""
        section = self._section_of(index, geometry)
        if section is None:
            return (index // per_row) * height_offset
        return section.grid_y + ((index - section.start) // per_row) * height_offset

    def _entry_column(self, index: int, geometry: list[SectionGeometry], per_row: int) -> int:
        """Return the grid column of a flat entry index."""
        section = self._section_of(index, geometry)
        local = index - section.start if section else index
        return local % per_row

    def _visible_flat_range(
        self,
        geometry: list[SectionGeometry],
        per_row: int,
        height_offset: int,
        view_height: int,
        offset: int,
    ) -> tuple[int, int]:
        """Return the flat entry index range visible in the viewport."""
        top, bottom = offset, offset + view_height
        start: int | None = None
        end: int | None = None
        for section in geometry:
            if section.y + section.height < top or section.y > bottom:
                continue
            first_row = max(0, (top - section.grid_y) // height_offset)
            last_row = (bottom - section.grid_y + height_offset - 1) // height_offset - 1
            last_row = min(last_row, -(-section.count // per_row) - 1)
            if last_row < first_row:
                # Only the header is visible.
                continue
            range_start = section.start + first_row * per_row
            range_end = section.start + min(section.count, (last_row + 1) * per_row)
            start = range_start if start is None else min(start, range_start)
            end = range_end if end is None else max(end, range_end)
        if start is None or end is None:
            return 0, 0
        return start, end

    def _section_header(self, index: int) -> DateSectionHeader:
        """Return a pooled section header widget by visible position."""
        while index >= len(self._section_headers):
            self._section_headers.append(DateSectionHeader(unwrap(self.parentWidget())))
        return self._section_headers[index]

    def _hide_section_headers(self) -> None:
        for header in self._section_headers:
            header.setHidden(True)

    def _place_section_headers(
        self,
        geometry: list[SectionGeometry],
        offset: int,
        view_height: int,
        width: int,
    ) -> None:
        """Position the headers of sections intersecting the viewport."""
        preroll = DateSectionHeader.HEADER_HEIGHT * 3
        top, bottom = offset - preroll, offset + view_height + preroll
        visible_count = 0
        for index, section in enumerate(geometry):
            if section.y + section.height < top or section.y > bottom:
                continue
            header = self._section_header(visible_count)
            header.set_section(self._sections[index].day, section.count)  # pyright: ignore[reportOptionalSubscript]
            header.setHidden(False)
            header.setGeometry(QRect(0, section.y, width, DateSectionHeader.HEADER_HEIGHT))
            visible_count += 1
        for header in self._section_headers[visible_count:]:
            header.setHidden(True)

    @override
    def setGeometry(self, arg__1: QRect) -> None:
        super().setGeometry(arg__1)
        rect = arg__1
        if len(self._entry_ids) == 0:
            for item in self._item_thumbs:
                item.setGeometry(32_000, 32_000, 0, 0)
            self._hide_section_headers()
            return

        per_row, width_offset, height_offset = self._size(rect.right())
        geometry = self._section_geometry(per_row, height_offset)
        view_height = self.parentWidget().parentWidget().height()
        visible_rows = max(1, math.ceil(view_height / height_offset))
        offset = self.scroll_area.verticalScrollBar().value()
        if self._scroll_to is not None:
            try:
                index = self._entry_ids.index(self._scroll_to)
                value = self._entry_y(index, geometry, per_row, height_offset)
                self.scroll_area.verticalScrollBar().setMaximum(value)
                self.scroll_area.verticalScrollBar().setSliderPosition(value)
                offset = value
            except ValueError:
                pass
            self._scroll_to = None

        if geometry:
            start, end = self._visible_flat_range(
                geometry, per_row, height_offset, view_height, offset
            )
            self._place_section_headers(geometry, offset, view_height, rect.width())
        else:
            # Account for a partially visible first row when scrolled mid-row.
            visible_rows = math.ceil((view_height + (offset % height_offset)) / height_offset)
            offset = int(offset / height_offset)
            start = offset * per_row
            end = start + (visible_rows * per_row)

        first_visible = self._entry_ids[start] if 0 <= start < len(self._entry_ids) else None
        self.visible_changed.emit(first_visible)

        # Load closest off screen rows
        start = max(0, start - per_row * 3)
        end = min(len(self._entry_ids), end + per_row * 3)
        if (start, end, per_row) == self._last_page_update:
            return
        self._last_page_update = (start, end, per_row)

        # Clear render queue if len > 2 pages
        if len(self.driver.thumb_job_queue.queue) > (per_row * visible_rows * 2):
            self.driver.thumb_job_queue.queue.clear()
            pending = []
            for k, v in self._render_results.items():
                if v is None and k != Path():
                    pending.append(k)
            for k in pending:
                self._render_results.pop(k)

        # Reorder items so previously rendered rows will reuse same item_thumbs
        # When scrolling down top row gets moved to end of list
        _ = self._item_thumb(end - start - 1)
        for item_index, i in enumerate(range(start, end)):
            if i >= len(self._entry_ids):
                continue
            entry_id = self._entry_ids[i]
            if entry_id not in self._entry_items:
                continue
            prev_item_index = self._entry_items[entry_id]
            if item_index == prev_item_index:
                break
            diff = prev_item_index - item_index
            self._items = self._items[diff:] + self._items[:diff]
            self._item_thumbs = self._item_thumbs[diff:] + self._item_thumbs[:diff]
            break
        self._entry_items.clear()

        # Move unused item_thumbs off screen
        count = end - start
        for item in self._item_thumbs[count:]:
            item.setGeometry(32_000, 32_000, 0, 0)

        ratio = self.driver.main_window.devicePixelRatio()
        base_size: tuple[int, int] = (
            self.driver.main_window.thumb_size,
            self.driver.main_window.thumb_size,
        )
        timestamp = time.time()
        for item_index, i in enumerate(range(start, end)):
            entry_id = self._entry_ids[i]
            if entry_id not in self._entries:
                ids = self._entry_ids[start:end]
                self._fetch_entries(ids)

            entry = self._entries[entry_id]
            self._entry_items[entry_id] = item_index
            item_thumb = self._item_thumb(item_index)
            item = self._items[item_index]
            col = self._entry_column(i, geometry, per_row)
            item_x = width_offset * col
            item_y = self._entry_y(i, geometry, per_row, height_offset)
            item_thumb.setGeometry(QRect(QPoint(item_x, item_y), item.sizeHint()))
            file_path = unwrap(self.driver.lib.library_dir) / entry.path
            item_thumb.set_item(entry)

            if result := self._render_results.get(file_path):
                _t, im, s, p = result
                if item_thumb.rendered_path == p:
                    continue
                self._update_thumb(entry_id, im, s, p)
            else:
                if Path() in self._render_results:
                    _t, im, s, p = self._render_results[Path()]
                    self._update_thumb(entry_id, im, s, p)

                if file_path not in self._render_results:
                    self._render_results[file_path] = None
                    self.driver.thumb_job_queue.put(
                        (
                            self._renderer.render,
                            (
                                self.driver.cache_manager,
                                timestamp,
                                file_path,
                                base_size,
                                ratio,
                                False,
                                True,
                            ),
                        )
                    )

        # set_selected causes stutters making thumbs after selected not show for a frame
        # setting it after positioning thumbs fixes this
        for i in range(start, end):
            if i >= len(self._entry_ids):
                continue
            entry_id = self._entry_ids[i]
            item_index = self._entry_items[entry_id]
            item_thumb = self._item_thumbs[item_index]
            item_thumb.thumb_button.set_selected(entry_id in self.driver._selected)

            item_thumb.assign_badge(BadgeType.ARCHIVED, entry_id in self._tag_entries[TAG_ARCHIVED])
            item_thumb.assign_badge(BadgeType.FAVORITE, entry_id in self._tag_entries[TAG_FAVORITE])

    @override
    def addItem(self, arg__1: QLayoutItem) -> None:
        self._items.append(arg__1)

    @override
    def count(self) -> int:
        return len(self._entries)

    @override
    def hasHeightForWidth(self) -> bool:
        return True

    @override
    def itemAt(self, index: int) -> QLayoutItem:
        if index >= len(self._items):
            return None  # pyright: ignore[reportReturnType]
        return self._items[index]

    @override
    def sizeHint(self) -> QSize:
        self._item_thumb(0)
        return self._items[0].minimumSize()
