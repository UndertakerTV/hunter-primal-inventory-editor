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

# Window attribute IDs for Windows 10/11 immersive dark mode
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19

DIALOG_STYLESHEET = """
QMessageBox, QDialog {
    background-color: #12151A;
    color: #E0E6ED;
}

QMessageBox QLabel, QDialog QLabel {
    color: #E0E6ED;
}

QMessageBox QPushButton, QDialog QPushButton {
    background-color: #2B313C;
    color: #FFFFFF;
    border: 1px solid #35495E;
    border-radius: 4px;
    padding: 6px 16px;
    min-width: 70px;
}

QMessageBox QPushButton:hover, QDialog QPushButton:hover {
    background-color: #35495E;
}

QMessageBox QPushButton:pressed, QDialog QPushButton:pressed {
    background-color: #1E232B;
}

QMessageBox QPushButton:focus, QDialog QPushButton:focus {
    border: 1px solid #2ECC71;
}

/* Specific styling for QInputDialog & controls within QDialogs */
QDialog QLineEdit, QInputDialog QLineEdit {
    background-color: #1A1F26;
    color: #E0E6ED;
    border: 1px solid #35495E;
    border-radius: 4px;
    padding: 5px 8px;
    selection-background-color: #2ECC71;
    selection-color: #FFFFFF;
}

QDialog QLineEdit:focus, QInputDialog QLineEdit:focus {
    border: 1px solid #2ECC71;
}

QDialog QComboBox, QInputDialog QComboBox {
    background-color: #1A1F26;
    color: #E0E6ED;
    border: 1px solid #35495E;
    border-radius: 4px;
    padding: 5px 8px;
}

QDialog QComboBox:focus, QInputDialog QComboBox:focus {
    border: 1px solid #2ECC71;
}

QDialog QComboBox QAbstractItemView, QInputDialog QComboBox QAbstractItemView {
    background-color: #1A1F26;
    color: #E0E6ED;
    selection-background-color: #2B313C;
    selection-color: #FFFFFF;
    border: 1px solid #35495E;
}

QDialog QSpinBox, QInputDialog QSpinBox,
QDialog QDoubleSpinBox, QInputDialog QDoubleSpinBox {
    background-color: #1A1F26;
    color: #E0E6ED;
    border: 1px solid #35495E;
    border-radius: 4px;
    padding: 4px 6px;
}

QDialog QSpinBox:focus, QInputDialog QSpinBox:focus,
QDialog QDoubleSpinBox:focus, QInputDialog QDoubleSpinBox:focus {
    border: 1px solid #2ECC71;
}
"""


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
    palette.setColor(QPalette.ColorRole.Window, QColor("#12151A"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#E0E6ED"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#1A1F26"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#222831"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#1A1F26"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#E0E6ED"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#E0E6ED"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#2B313C"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2ECC71"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))

    # Auxiliary roles for consistent dark contrast
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#FF6B6B"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#5DADE2"))
    palette.setColor(QPalette.ColorRole.LinkVisited, QColor("#A569BD"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#5A6270"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#5A6270"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#5A6270"))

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
