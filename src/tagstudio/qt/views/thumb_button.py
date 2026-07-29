# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6 import QtCore
from PySide6.QtCore import QEvent
from PySide6.QtGui import (
    QColor,
    QEnterEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QPushButton, QWidget


class ThumbButton(QPushButton):
    def __init__(self, parent: QWidget, thumb_size: tuple[int, int]) -> None:
        super().__init__(parent)
        self.thumb_size: tuple[int, int] = thumb_size
        self.hovered = False
        self.selected = False

        # Use macOS-style accent blue for selection/hover.
        self.select_color = QColor("#007AFF")
        self.select_color_faded = QColor(0, 122, 255, 40)  # 15% overlay
        self.hover_color = QColor(255, 255, 255, 60)  # subtle white glow

    @override
    def paintEvent(self, arg__1: QPaintEvent) -> None:
        super().paintEvent(arg__1)
        if self.hovered or self.selected:
            painter = QPainter()
            painter.begin(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            path = QPainterPath()
            width = 2.5
            radius = 8
            path.addRoundedRect(
                QtCore.QRectF(
                    width / 2,
                    width / 2,
                    self.thumb_size[0] - width,
                    self.thumb_size[1] - width,
                ),
                radius,
                radius,
            )

            if self.selected:
                # Fill with subtle accent overlay
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                painter.fillPath(path, self.select_color_faded)
                # Draw accent border
                pen = QPen(self.select_color, width)
                painter.setPen(pen)
                painter.drawPath(path)
            elif self.hovered:
                # Subtle white border on hover
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                pen = QPen(self.hover_color, width)
                painter.setPen(pen)
                painter.drawPath(path)

            painter.end()

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        self.hovered = True
        self.repaint()
        return super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        self.hovered = False
        self.repaint()
        return super().leaveEvent(event)

    def set_selected(self, value: bool) -> None:
        if value != self.selected:
            self.selected = value
            self.repaint()
