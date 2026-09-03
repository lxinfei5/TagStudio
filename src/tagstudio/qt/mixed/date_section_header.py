# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from datetime import date, timedelta

from PySide6.QtCore import QDate, QLocale
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from tagstudio.qt.translations import Translations


class DateSectionHeader(QWidget):
    """A full-width header for one day of entries, Google Photos style."""

    HEADER_HEIGHT: int = 36

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("date_section_header")
        self._locale = QLocale.system()

        self.date_label = QLabel(self)
        date_font = QFont()
        date_font.setBold(True)
        date_font.setPointSize(11)
        self.date_label.setFont(date_font)

        self.count_label = QLabel(self)
        count_font = QFont()
        count_font.setPointSize(9)
        self.count_label.setFont(count_font)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 4)
        layout.setSpacing(8)
        layout.addWidget(self.date_label)
        layout.addStretch(1)
        layout.addWidget(self.count_label)

        self.setFixedHeight(DateSectionHeader.HEADER_HEIGHT)

    def set_section(self, day: date | None, count: int) -> None:
        """Update the header for a section of entries.

        Args:
            day: The calendar day of the section, or None if unknown.
            count: The number of entries in the section.
        """
        self.date_label.setText(self.__format_day(day))
        key = "sections.item_count.singular" if count == 1 else "sections.item_count"
        self.count_label.setText(Translations.format(key, count=count))

    def __format_day(self, day: date | None) -> str:
        if day is None:
            return Translations["sections.unknown_date"]
        today = date.today()
        if day == today:
            return Translations["sections.today"]
        if day == today - timedelta(days=1):
            return Translations["sections.yesterday"]
        return self._locale.toString(
            QDate(day.year, day.month, day.day), QLocale.FormatType.LongFormat
        )
