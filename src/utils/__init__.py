"""
Window and UI Theme Utilities.
Provides helpers for Windows DWM dark titlebars, application dark palette, and dialog stylesheets.
"""
from .window_utils import (
    DIALOG_STYLESHEET,
    DarkTitleBarEventFilter,
    enable_dark_title_bar,
    get_dark_palette,
    setup_dark_theme,
)

__all__ = [
    "DIALOG_STYLESHEET",
    "DarkTitleBarEventFilter",
    "enable_dark_title_bar",
    "get_dark_palette",
    "setup_dark_theme",
]
