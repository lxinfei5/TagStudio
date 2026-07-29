# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

"""Global QSS theme generator — macOS frosted glass inspired design."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

from tagstudio.core.enums import Theme


def _is_dark() -> bool:
    """Return True if the current color scheme is dark."""
    return QGuiApplication.styleHints().colorScheme() is Qt.ColorScheme.Dark


def generate_global_qss() -> str:
    """Generate the complete global QSS stylesheet for the application."""
    dark = _is_dark()

    if dark:
        window_bg = Theme.WINDOW_BG.value
        sidebar_bg = Theme.SIDEBAR_BG.value
        content_bg = Theme.CONTENT_BG.value
        card_bg = Theme.CARD_BG.value
        hover_bg = Theme.COLOR_HOVER.value
        pressed_bg = Theme.COLOR_PRESSED.value
        selected_bg = Theme.SELECTED_BG.value
        border_subtle = Theme.BORDER_SUBTLE.value
        border_focus = Theme.BORDER_FOCUS.value
        text_primary = Theme.TEXT_PRIMARY.value
        text_secondary = Theme.TEXT_SECONDARY.value
        accent = Theme.ACCENT.value
        accent_hover = Theme.ACCENT_HOVER.value
        accent_pressed = Theme.ACCENT_PRESSED.value
        disabled_bg = Theme.COLOR_DISABLED_BG.value
        scrollbar_bg = "rgba(255, 255, 255, 38)"
        scrollbar_hover = "rgba(255, 255, 255, 64)"
        input_bg = "rgba(255, 255, 255, 15)"
        menu_bg = "rgba(38, 38, 42, 245)"
    else:
        window_bg = "#f5f5f7"
        sidebar_bg = "rgba(245, 245, 247, 220)"
        content_bg = "rgba(255, 255, 255, 240)"
        card_bg = "rgba(255, 255, 255, 200)"
        hover_bg = "rgba(0, 0, 0, 10)"
        pressed_bg = "rgba(0, 0, 0, 20)"
        selected_bg = "rgba(0, 122, 255, 31)"
        border_subtle = "rgba(0, 0, 0, 20)"
        border_focus = "#007AFF"
        text_primary = "rgba(0, 0, 0, 224)"
        text_secondary = "rgba(0, 0, 0, 128)"
        accent = "#007AFF"
        accent_hover = "#0A84FF"
        accent_pressed = "#0060DF"
        disabled_bg = "rgba(0, 0, 0, 8)"
        scrollbar_bg = "rgba(0, 0, 0, 38)"
        scrollbar_hover = "rgba(0, 0, 0, 77)"
        input_bg = "rgba(0, 0, 0, 10)"
        menu_bg = "rgba(255, 255, 255, 245)"

    return f"""
/* ===== Global Reset ===== */
* {{
    font-family: Monaco, "Microsoft YaHei", "PingFang SC", sans-serif;
    font-size: 13px;
}}

QMainWindow {{
    background-color: {window_bg};
}}

QWidget#central_widget {{
    background-color: {window_bg};
}}

/* ===== QPushButton ===== */
QPushButton {{
    background-color: {card_bg};
    color: {text_primary};
    border: 1px solid {border_subtle};
    border-radius: 8px;
    padding: 5px 14px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {hover_bg};
    border-color: rgba(255, 255, 255, 38);
}}
QPushButton:pressed {{
    background-color: {pressed_bg};
}}
QPushButton:focus {{
    outline: none;
    border: 2px solid {border_focus};
    padding: 4px 13px;
}}
QPushButton:disabled {{
    background-color: {disabled_bg};
    color: {text_secondary};
    border-color: transparent;
}}

/* ===== QLineEdit ===== */
QLineEdit {{
    background-color: {input_bg};
    color: {text_primary};
    border: 1px solid {border_subtle};
    border-radius: 8px;
    padding: 5px 10px;
    selection-background-color: {selected_bg};
}}
QLineEdit:hover {{
    border-color: rgba(255, 255, 255, 38);
}}
QLineEdit:focus {{
    border: 2px solid {border_focus};
    padding: 4px 9px;
    background-color: {input_bg};
}}
QLineEdit:disabled {{
    background-color: {disabled_bg};
    color: {text_secondary};
}}

/* ===== QComboBox ===== */
QComboBox {{
    background-color: {input_bg};
    color: {text_primary};
    border: 1px solid {border_subtle};
    border-radius: 8px;
    padding: 5px 10px;
    min-height: 20px;
}}
QComboBox:hover {{
    border-color: rgba(255, 255, 255, 38);
}}
QComboBox:focus {{
    border: 2px solid {border_focus};
    padding: 4px 9px;
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background-color: {menu_bg};
    color: {text_primary};
    border: 1px solid {border_subtle};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {selected_bg};
    selection-color: {text_primary};
    outline: none;
}}

/* ===== QScrollArea ===== */
QScrollArea {{
    border: none;
    background: transparent;
}}

/* ===== Scrollbars ===== */
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 4px 2px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {scrollbar_bg};
    border-radius: 3px;
    min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{
    background: {scrollbar_hover};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 2px 4px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {scrollbar_bg};
    border-radius: 3px;
    min-width: 32px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {scrollbar_hover};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent;
}}

/* ===== QSplitter ===== */
QSplitter::handle {{
    background: {border_subtle};
}}
QSplitter::handle:horizontal {{
    width: 1px;
}}
QSplitter::handle:vertical {{
    height: 1px;
}}
QSplitter::handle:hover {{
    background: {accent};
}}

/* ===== QCheckBox ===== */
QCheckBox {{
    color: {text_primary};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {border_subtle};
    border-radius: 5px;
    background: {input_bg};
}}
QCheckBox::indicator:hover {{
    border-color: {accent};
}}
QCheckBox::indicator:checked {{
    background: {accent};
    border-color: {accent};
}}

/* ===== QMenuBar ===== */
QMenuBar {{
    background-color: {window_bg};
    color: {text_primary};
    border-bottom: 1px solid {border_subtle};
    padding: 2px 0px;
}}
QMenuBar::item {{
    padding: 4px 10px;
    border-radius: 6px;
    background: transparent;
}}
QMenuBar::item:selected {{
    background: {hover_bg};
}}
QMenuBar::item:pressed {{
    background: {pressed_bg};
}}

/* ===== QMenu ===== */
QMenu {{
    background-color: {menu_bg};
    color: {text_primary};
    border: 1px solid {border_subtle};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: 5px;
    background: transparent;
}}
QMenu::item:selected {{
    background: {selected_bg};
}}
QMenu::separator {{
    height: 1px;
    background: {border_subtle};
    margin: 4px 8px;
}}

/* ===== QStatusBar ===== */
QStatusBar {{
    background-color: {window_bg};
    color: {text_secondary};
    border-top: 1px solid {border_subtle};
    font-size: 12px;
}}

/* ===== QToolTip ===== */
QToolTip {{
    background-color: {menu_bg};
    color: {text_primary};
    border: 1px solid {border_subtle};
    border-radius: 6px;
    padding: 4px 8px;
}}

/* ===== QGroupBox / Containers ===== */
QWidget#fieldContainer {{
    border-radius: 8px;
    background: transparent;
}}
QWidget#fieldContainer:hover {{
    background-color: {hover_bg};
}}

/* ===== QLabel ===== */
QLabel {{
    color: {text_primary};
    background: transparent;
}}

/* ===== QTabWidget / QTabBar ===== */
QTabBar::tab {{
    background: transparent;
    color: {text_secondary};
    padding: 6px 14px;
    border-radius: 6px;
}}
QTabBar::tab:selected {{
    background: {card_bg};
    color: {text_primary};
}}
QTabBar::tab:hover:!selected {{
    background: {hover_bg};
}}
"""
