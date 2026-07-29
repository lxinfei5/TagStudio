# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import enum


class AppCacheItems(enum.StrEnum):
    """List of setting item names."""

    LAST_LIBRARY = "last_library"
    LIBS_LIST = "libs_list"
    DISMISSED_UPDATE = "dismissed_update"


class ShowFilepathOption(enum.IntEnum):
    """Values representing the options for the "show_filenames" setting."""

    SHOW_FULL_PATHS = 0
    SHOW_RELATIVE_PATHS = 1
    SHOW_FILENAMES_ONLY = 2
    DEFAULT = SHOW_RELATIVE_PATHS


class TagClickActionOption(enum.IntEnum):
    """Values representing the options for the "tag_click_action" setting."""

    OPEN_EDIT = 0
    SET_SEARCH = 1
    ADD_TO_SEARCH = 2
    DEFAULT = OPEN_EDIT


class Theme(enum.StrEnum):
    """UI theme colors — macOS frosted glass inspired layered palette."""

    # Legacy compatibility values (updated to new palette)
    COLOR_BG_DARK = "rgba(22, 22, 26, 240)"
    COLOR_BG_LIGHT = "rgba(0, 0, 0, 10)"
    COLOR_DARK_LABEL = "rgba(0, 0, 0, 191)"
    COLOR_BG = "rgba(255, 255, 255, 13)"

    COLOR_HOVER = "rgba(255, 255, 255, 15)"
    COLOR_PRESSED = "rgba(255, 255, 255, 26)"
    COLOR_DISABLED_BG = "rgba(255, 255, 255, 8)"
    COLOR_FORBIDDEN = "#65F39CAA"
    COLOR_FORBIDDEN_BG = "#65440D12"

    # New layered surface colors (dark mode)
    WINDOW_BG = "#1a1a1e"
    SIDEBAR_BG = "rgba(40, 40, 46, 200)"
    CONTENT_BG = "rgba(28, 28, 32, 240)"
    CARD_BG = "rgba(50, 50, 56, 180)"
    SELECTED_BG = "rgba(0, 122, 255, 51)"

    # Borders
    BORDER_SUBTLE = "rgba(255, 255, 255, 20)"
    BORDER_FOCUS = "#007AFF"

    # Text
    TEXT_PRIMARY = "rgba(255, 255, 255, 235)"
    TEXT_SECONDARY = "rgba(255, 255, 255, 140)"

    # Accent
    ACCENT = "#007AFF"
    ACCENT_HOVER = "#0A84FF"
    ACCENT_PRESSED = "#0060DF"


class OpenStatus(enum.IntEnum):
    NOT_FOUND = 0
    SUCCESS = 1
    CORRUPTED = 2


class MacroID(enum.StrEnum):
    AUTOFILL = "autofill"
    SIDECAR = "sidecar"
    BUILD_URL = "build_url"
    MATCH = "match"
    CLEAN_URL = "clean_url"
