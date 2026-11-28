"""
Unit and integration tests for application-wide Dark Theme, QPalette,
QSS Dialog stylesheets, and Windows DWM immersive dark titlebar enforcement.
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

from PyQt6.QtCore import QEvent, QTimer
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QWidget,
)

from src.core.inventory_manager import InventoryManager
from src.ui.dialogs.preset_dialogs import (
    prompt_clear_inventory,
    prompt_delete_preset,
    prompt_load_preset,
    prompt_save_preset,
)
from src.ui.dialogs.steam_user_dialog import SteamUserSelectionDialog
from src.ui.main_window import MainWindow
from src.utils.window_utils import (
    DIALOG_STYLESHEET,
    DarkTitleBarEventFilter,
    enable_dark_title_bar,
    get_dark_palette,
    setup_dark_theme,
)


from src.theme import (
    ACCENT,
    ACCENT_INK,
    BG_ELEVATED,
    BG_GROUND,
    BG_INPUT,
    BG_SURFACE,
    INK_PRIMARY,
)


def test_dark_palette_roles(qapp):
    """Verify that get_dark_palette returns all color roles matching central Console theme tokens."""
    palette = get_dark_palette()

    expected_colors = {
        QPalette.ColorRole.Window: BG_GROUND,
        QPalette.ColorRole.WindowText: INK_PRIMARY,
        QPalette.ColorRole.Base: BG_INPUT,
        QPalette.ColorRole.AlternateBase: BG_SURFACE,
        QPalette.ColorRole.ToolTipBase: BG_SURFACE,
        QPalette.ColorRole.ToolTipText: INK_PRIMARY,
        QPalette.ColorRole.Text: INK_PRIMARY,
        QPalette.ColorRole.Button: BG_ELEVATED,
        QPalette.ColorRole.ButtonText: INK_PRIMARY,
        QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: ACCENT_INK,
    }

    for role, hex_val in expected_colors.items():
        actual_color = palette.color(role).name().upper()
        assert actual_color == hex_val.upper(), (
            f"ColorRole {role.name} mismatch: expected {hex_val}, got {actual_color}"
        )


def test_enable_dark_title_bar_execution(qapp):
    """Test enable_dark_title_bar handles windows gracefully on Windows and other platforms."""
    widget = QWidget()
    widget.show()
    # Should execute without throwing any exception
    res = enable_dark_title_bar(widget)
    if sys.platform == "win32":
        # On Windows, winId is valid and call succeeds or returns bool
        assert isinstance(res, bool)
    widget.close()


def test_dark_title_bar_event_filter(qapp):
    """Test DarkTitleBarEventFilter intercepts Show events on top-level windows."""
    filter_obj = DarkTitleBarEventFilter()
    widget = QWidget()

    with patch("src.utils.window_utils.enable_dark_title_bar") as mock_dark_bar:
        show_event = QEvent(QEvent.Type.Show)
        filter_obj.eventFilter(widget, show_event)
        mock_dark_bar.assert_called_once_with(widget)


def test_main_window_show_event_enables_dark_title_bar(qapp):
    """Test MainWindow invokes enable_dark_title_bar on showEvent."""
    with patch("src.ui.main_window.enable_dark_title_bar") as mock_dark_bar:
        win = MainWindow()
        win.show()
        assert mock_dark_bar.called
        win.close()


def test_steam_user_dialog_show_event_enables_dark_title_bar(qapp, tmp_path):
    """Test SteamUserSelectionDialog invokes enable_dark_title_bar on showEvent."""
    dummy_save = tmp_path / "tHPsave.sav"
    dummy_save.write_text("{}", encoding="utf-8")

    with patch("src.ui.dialogs.steam_user_dialog.enable_dark_title_bar") as mock_dark_bar:
        dlg = SteamUserSelectionDialog([dummy_save])
        dlg.show()
        assert mock_dark_bar.called
        dlg.close()


def test_qmessagebox_rendered_theme(qapp):
    """Test QMessageBox rendered background, label, and button colors."""
    setup_dark_theme(qapp)

    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.Information)
    box.setWindowTitle("Gespeichert")
    box.setText("Spielstand erfolgreich gespeichert!")
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    box.show()

    # Grab pixel image
    pix = box.grab()
    img = pix.toImage()
    # Check top-left background color
    bg_color = img.pixelColor(10, 10).name().upper()
    assert bg_color == BG_GROUND.upper(), f"Expected QMessageBox background {BG_GROUND}, got {bg_color}"

    # Check button styling (sample padding area away from text label)
    btn = box.findChild(QPushButton)
    assert btn is not None
    btn_img = btn.grab().toImage()
    btn_bg = btn_img.pixelColor(6, 6).name().upper()
    assert btn_bg == BG_ELEVATED.upper(), f"Expected QMessageBox button background {BG_ELEVATED}, got {btn_bg}"

    # Check button text color
    btn_text_color = btn.palette().color(QPalette.ColorRole.ButtonText).name().upper()
    assert btn_text_color == INK_PRIMARY.upper(), f"Expected button text color {INK_PRIMARY}, got {btn_text_color}"

    # Check label text color
    labels = box.findChildren(QLabel)
    for lbl in labels:
        if lbl.text():
            lbl_color = lbl.palette().color(QPalette.ColorRole.WindowText).name().upper()
            assert lbl_color == INK_PRIMARY.upper(), f"Expected label color {INK_PRIMARY}, got {lbl_color}"

    box.close()


def test_qinputdialog_rendered_theme(qapp):
    """Test QInputDialog rendered background, label, and input line edit."""
    setup_dark_theme(qapp)

    dlg = QInputDialog()
    dlg.setWindowTitle("Preset speichern")
    dlg.setLabelText("Preset Name:")
    dlg.show()

    pix = dlg.grab()
    img = pix.toImage()
    bg_color = img.pixelColor(10, 10).name().upper()
    assert bg_color == BG_GROUND.upper(), f"Expected QInputDialog background {BG_GROUND}, got {bg_color}"

    line_edit = dlg.findChild(QLineEdit)
    assert line_edit is not None
    le_img = line_edit.grab().toImage()
    le_bg = le_img.pixelColor(6, 6).name().upper()
    assert le_bg == BG_INPUT.upper(), f"Expected QLineEdit background {BG_INPUT}, got {le_bg}"

    # Check label text color
    labels = dlg.findChildren(QLabel)
    for lbl in labels:
        if lbl.text():
            lbl_color = lbl.palette().color(QPalette.ColorRole.WindowText).name().upper()
            assert lbl_color == INK_PRIMARY.upper(), f"Expected label color {INK_PRIMARY}, got {lbl_color}"

    dlg.close()


def test_preset_dialogs_dark_theme(qapp, monkeypatch):
    """Test preset dialog helpers invoke modal dialogs under the dark theme without error."""
    setup_dark_theme(qapp)
    mgr = InventoryManager()

    parent = QWidget()
    parent.show()

    # Test prompt_save_preset cancel/ok paths
    monkeypatch.setattr(QInputDialog, "getText", lambda *args, **kwargs: ("TestPreset", False))
    assert prompt_save_preset(parent, mgr) is False

    # Test prompt_delete_preset empty
    monkeypatch.setattr(mgr, "get_presets", lambda: {})
    with patch.object(QMessageBox, "information") as mock_info:
        prompt_delete_preset(parent, mgr)
        assert mock_info.called

    parent.close()
