"""
Unit tests for multi-user Steam save detection, registry lookup, selection dialog, and resource paths.
"""
from datetime import datetime
import os
from pathlib import Path
import sys
import tempfile
import pytest

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QDialog

from src.config import (
    APP_ICON_PATH,
    find_all_steam_savegames,
    find_steam_savegame,
    get_active_steam_user,
    resource_path,
)
from src.ui.dialogs.steam_user_dialog import (
    SteamUserSelectionDialog,
    prompt_select_steam_save,
)
from src.ui.main_window import MainWindow


def test_resource_path_resolution(monkeypatch):
    """Verify resource_path resolves correctly both in dev mode and with PyInstaller sys._MEIPASS."""
    # 1. Dev mode (no _MEIPASS)
    if hasattr(sys, "_MEIPASS"):
        monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    p_dev = resource_path("assets/icons/app_icon.ico")
    assert p_dev.name == "app_icon.ico"
    assert "assets" in str(p_dev)

    # 2. Frozen mode (sys._MEIPASS present)
    fake_meipass = Path("C:/Temp/FakePyInstallerMEI")
    monkeypatch.setattr(sys, "_MEIPASS", str(fake_meipass), raising=False)
    p_frozen = resource_path("data/items_db.json")
    assert p_frozen == (fake_meipass / "data/items_db.json").resolve()


def test_app_icon_presence_and_validity(qapp):
    """Verify the integrated app icon exists and loads as a valid QIcon."""
    assert APP_ICON_PATH.exists(), f"App icon not found at {APP_ICON_PATH}"
    icon = QIcon(str(APP_ICON_PATH))
    assert not icon.isNull(), "QIcon could not load app_icon.ico"


def test_multi_user_steam_save_detection(monkeypatch, tmp_path):
    """Verify scanning multiple Steam userdata accounts and active user resolution."""
    # Create fake steam structure:
    # tmp_path/userdata/111111/322920/remote/tHPsave.sav
    # tmp_path/userdata/222222/322920/remote/tHPsave.sav
    user1_save = tmp_path / "111111" / "322920" / "remote" / "tHPsave.sav"
    user2_save = tmp_path / "222222" / "322920" / "remote" / "tHPsave.sav"
    user1_save.parent.mkdir(parents=True)
    user2_save.parent.mkdir(parents=True)
    user1_save.write_text("user1_save_content", encoding="utf-8")
    user2_save.write_text("user2_save_content", encoding="utf-8")

    # Set distinct modification times
    os.utime(user1_save, (1700000000, 1700000000))
    os.utime(user2_save, (1700005000, 1700005000))  # newer

    # Test find_all_steam_savegames
    saves = find_all_steam_savegames(custom_userdata_path=tmp_path)
    assert len(saves) == 2
    assert saves[0] == user2_save  # newest first
    assert saves[1] == user1_save

    # Test single-save detection
    single_dir = tmp_path / "single"
    single_save = single_dir / "333333" / "322920" / "remote" / "tHPsave.sav"
    single_save.parent.mkdir(parents=True)
    single_save.write_text("single", encoding="utf-8")
    assert find_steam_savegame(custom_userdata_path=single_dir) == single_save

    # Test multiple saves with active user matching 111111
    monkeypatch.setattr("src.config.get_active_steam_user", lambda: 111111)
    matched = find_steam_savegame(custom_userdata_path=tmp_path)
    assert matched == user1_save

    # Test multiple saves with active user matching 222222
    monkeypatch.setattr("src.config.get_active_steam_user", lambda: 222222)
    matched = find_steam_savegame(custom_userdata_path=tmp_path)
    assert matched == user2_save

    # Test multiple saves with active user offline / None (falls back to newest)
    monkeypatch.setattr("src.config.get_active_steam_user", lambda: None)
    matched = find_steam_savegame(custom_userdata_path=tmp_path)
    assert matched == user2_save


def test_steam_user_selection_dialog(qapp, tmp_path):
    """Verify SteamUserSelectionDialog UI and prompt helper."""
    save1 = tmp_path / "1001" / "322920" / "remote" / "tHPsave.sav"
    save2 = tmp_path / "1002" / "322920" / "remote" / "tHPsave.sav"
    save1.parent.mkdir(parents=True)
    save2.parent.mkdir(parents=True)
    save1.write_text("save1", encoding="utf-8")
    save2.write_text("save2", encoding="utf-8")

    dlg = SteamUserSelectionDialog([save1, save2])
    assert dlg.list_widget.count() == 2
    assert "1001" in dlg.list_widget.item(0).text() or "1002" in dlg.list_widget.item(0).text()

    # Default selected is row 0
    assert dlg.selected_savegame in [save1, save2]

    # Select row 1
    dlg.list_widget.setCurrentRow(1)
    assert dlg.selected_savegame == dlg.savegames[1]

    # Test accepting via button
    dlg.btn_load.click()
    assert dlg.result() == QDialog.DialogCode.Accepted


def test_main_window_resolve_initial_savegame(qapp, monkeypatch, tmp_path):
    """Verify MainWindow._resolve_initial_savegame behavior with 1 save, matched multi-save, and dialog fallback."""
    save1 = tmp_path / "8888" / "322920" / "remote" / "tHPsave.sav"
    save2 = tmp_path / "9999" / "322920" / "remote" / "tHPsave.sav"
    save1.parent.mkdir(parents=True)
    save2.parent.mkdir(parents=True)
    save1.write_text("save1", encoding="utf-8")
    save2.write_text("save2", encoding="utf-8")

    win = MainWindow()

    # Case 1: Exactly 1 savegame found -> directly returned without prompting
    monkeypatch.setattr("src.ui.main_window.find_all_steam_savegames", lambda: [save1])
    assert win._resolve_initial_savegame() == save1

    # Case 2: Multiple savegames, registry matches ActiveUser -> directly returned
    monkeypatch.setattr("src.ui.main_window.find_all_steam_savegames", lambda: [save1, save2])
    monkeypatch.setattr("src.ui.main_window.get_active_steam_user", lambda: 9999)
    assert win._resolve_initial_savegame() == save2

    # Case 3: Multiple savegames, registry returns None -> prompt dialog called
    prompt_called = []
    def mock_prompt(saves, parent=None):
        prompt_called.append(len(saves))
        return save2

    monkeypatch.setattr("src.ui.main_window.get_active_steam_user", lambda: None)
    monkeypatch.setattr("src.ui.main_window.prompt_select_steam_save", mock_prompt)
    chosen = win._resolve_initial_savegame()
    assert chosen == save2
    assert prompt_called == [2]

    win.close()


def test_unreadable_drive_oserror_is_skipped(monkeypatch):
    """Verify WinError 1005 (unrecognized filesystem on a drive like F:) does not crash startup."""
    from pathlib import Path
    from src.config import find_all_steam_savegames, get_steam_userdata_dirs

    orig_is_dir = Path.is_dir

    def flaky_is_dir(self):
        if str(self).upper().startswith("F:"):
            raise OSError(1005, "The volume does not contain a recognized file system", str(self))
        return orig_is_dir(self)

    monkeypatch.setattr(Path, "is_dir", flaky_is_dir)
    dirs = get_steam_userdata_dirs()
    assert isinstance(dirs, list)
    saves = find_all_steam_savegames()
    assert isinstance(saves, list)
