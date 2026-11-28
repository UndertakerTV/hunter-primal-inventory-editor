"""
Window and UI Theme Utilities.
Provides helpers for Windows DWM dark title bars, application dark palette, and dialog stylesheets.
"""
import ctypes
from pathlib import Path
import sys
from typing import Optional

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication, QWidget

from ..theme import (
    ACCENT,
    ACCENT_INK,
    BG_ELEVATED,
    BG_GROUND,
    BG_INPUT,
    BG_SURFACE,
    DANGER,
    INK_MUTED,
    INK_PRIMARY,
    LIVE,
    build_dialog_stylesheet,
)

# Window attribute IDs for Windows 10/11 immersive dark mode
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19

DIALOG_STYLESHEET = build_dialog_stylesheet()


def enable_dark_title_bar(window: QWidget) -> bool:
    """
    Forces Windows DWM to draw the window title bar and border in immersive dark mode.
    Attribute 20 for Windows 10 20H1+ and Windows 11; fallback to attribute 19 for older builds.
    """
    if sys.platform == "win32":
        try:
            hwnd = int(window.winId())
            val = ctypes.c_int(1)
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(val), ctypes.sizeof(val)
            )
            if res != 0:
                res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE_OLD, ctypes.byref(val), ctypes.sizeof(val)
                )
            return res == 0
        except Exception:
            pass
    return False


def get_dark_palette() -> QPalette:
    """
    Construct and return the application-wide dark QPalette.
    Ensures that default controls, background, and text render in dark mode
    even if Windows is configured in Light Mode.
    """
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG_GROUND))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(INK_PRIMARY))
    palette.setColor(QPalette.ColorRole.Base, QColor(BG_INPUT))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(BG_SURFACE))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(BG_SURFACE))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(INK_PRIMARY))
    palette.setColor(QPalette.ColorRole.Text, QColor(INK_PRIMARY))
    palette.setColor(QPalette.ColorRole.Button, QColor(BG_ELEVATED))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(INK_PRIMARY))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(ACCENT_INK))

    # Auxiliary roles for consistent dark contrast
    palette.setColor(QPalette.ColorRole.BrightText, QColor(DANGER))
    palette.setColor(QPalette.ColorRole.Link, QColor(LIVE))
    palette.setColor(QPalette.ColorRole.LinkVisited, QColor(ACCENT))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(INK_MUTED))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(INK_MUTED))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(INK_MUTED))

    return palette


class DarkTitleBarEventFilter(QObject):
    """
    Application-level event filter that catches QEvent.Type.Show events
    for top-level windows and dialogs (including static QMessageBox and QInputDialog),
    ensuring their Windows DWM title bar is rendered in dark mode.
    """

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Show:
            if isinstance(watched, QWidget) and watched.isWindow():
                enable_dark_title_bar(watched)
        return super().eventFilter(watched, event)


def setup_dark_theme(app: Optional[QApplication] = None) -> DarkTitleBarEventFilter:
    """
    Enforce dark theme (Fusion style, dark palette, dialog QSS, and DWM titlebar filter)
    across the entire QApplication.
    """
    if app is None:
        app = QApplication.instance()
    if app is None:
        raise RuntimeError("QApplication must be initialized before setting up dark theme.")

    app.setStyle("Fusion")
    app.setPalette(get_dark_palette())
    app.setStyleSheet(DIALOG_STYLESHEET)

    dark_filter = DarkTitleBarEventFilter(app)
    app.installEventFilter(dark_filter)
    app._dark_titlebar_filter = dark_filter
    return dark_filter
