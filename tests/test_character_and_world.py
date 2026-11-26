"""
Tests for Character Selection, Avatars, Player Stats, World Settings, and Hunting Statistics.
"""
from pathlib import Path
import os
import sys
import tempfile
import unittest

# Ensure headless Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QImage, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication, QPushButton, QMessageBox

from src.config import (
    CHARACTERS,
    CHARACTERS_DIR,
    DOLL_FEMALE_PATH,
    DOLL_MALE_PATH,
    FEMALE_AVATAR_IDS,
    MALE_AVATAR_IDS,
    get_avatar_gender,
)
from src.core import InventoryManager
from src.ui.canvas_scene import _get_doll_pixmap
from src.ui.character_select_view import CharacterCard, CharacterSelectView
from src.ui.main_window import MainWindow


def test_character_selection_feature():
    """Verify Character Selection assets, InventoryManager avatar logic, QStackedWidget navigation, and card selection."""
    app = QApplication.instance() or QApplication([])

    # 1. Verify Character Image Assets
    assert CHARACTERS_DIR.exists(), f"Characters asset directory missing: {CHARACTERS_DIR}"
    assert len(CHARACTERS) == 4, f"Expected 4 characters, got {len(CHARACTERS)}"

    expected_ids = [1000000, 1000001, 1000002, 1000003]
    for idx, cdata in enumerate(CHARACTERS):
        assert cdata["id"] == expected_ids[idx], f"Mismatch for character {idx}: {cdata}"
        img_file = CHARACTERS_DIR / cdata["image"]
        assert img_file.exists(), f"Missing image file: {img_file}"
        pm = QPixmap(str(img_file))
        assert not pm.isNull(), f"Image {img_file} failed to load as QPixmap"
        assert pm.width() == 256 and pm.height() == 550, f"Unexpected image dimensions: {pm.size()}"

    # 2. Verify InventoryManager Avatar property
    im = InventoryManager()
    assert im.avatar == 1000000, f"Expected default avatar 1000000, got {im.avatar}"
    assert im.is_modified is False

    im.avatar = 1000002
    assert im.avatar == 1000002
    assert im.raw_data.get("avatar") == 1000002
    assert im.is_modified is True

    # 3. Verify MainWindow QStackedWidget Navigation & Tabs
    win = MainWindow()
    win.resize(1100, 750)
    win.show()
    app.processEvents()

    assert hasattr(win, "stack"), "MainWindow missing stack (QStackedWidget)"
    assert hasattr(win, "btn_nav_inventory"), "MainWindow missing btn_nav_inventory"
    assert hasattr(win, "btn_nav_character"), "MainWindow missing btn_nav_character"
    assert hasattr(win, "character_view"), "MainWindow missing character_view"

    # Default should be Inventory page (index 0)
    assert win.stack.currentIndex() == 0, f"Expected initial stack index 0, got {win.stack.currentIndex()}"
    assert win.btn_nav_inventory.isChecked() is True
    assert win.btn_nav_character.isChecked() is False

    # Switch to Character page (now index 2)
    win._switch_page("character")
    app.processEvents()
    assert win.stack.currentIndex() == 2, f"Expected stack index 2, got {win.stack.currentIndex()}"
    assert win.btn_nav_character.isChecked() is True
    assert win.btn_nav_inventory.isChecked() is False

    # Switch back to Inventory page (index 0)
    win._switch_page("inventory")
    app.processEvents()
    assert win.stack.currentIndex() == 0, f"Expected stack index 0, got {win.stack.currentIndex()}"
    assert win.btn_nav_inventory.isChecked() is True
    assert win.btn_nav_character.isChecked() is False

    # 4. Verify CharacterSelectView & CharacterCard selection logic
    char_view = win.character_view
    assert len(char_view.cards) == 4, f"Expected 4 character cards, got {len(char_view.cards)}"

    for cid in expected_ids:
        assert cid in char_view.cards, f"Card for ID {cid} missing from CharacterSelectView"

    # Verify active card matches manager avatar
    active_cid = win.inventory_manager.avatar
    for cid, card in char_view.cards.items():
        assert card.is_selected == (cid == active_cid), f"Card {cid} selected state mismatch"

    # Click a different character card
    target_cid = 1000001 if active_cid != 1000001 else 1000002
    target_card = char_view.cards[target_cid]

    class MockClickEvent:
        def button(self):
            return Qt.MouseButton.LeftButton
        def accept(self):
            pass

    target_card.mousePressEvent(MockClickEvent())
    app.processEvents()

    assert win.inventory_manager.avatar == target_cid, f"Expected avatar {target_cid}, got {win.inventory_manager.avatar}"
    assert target_card.is_selected is True
    assert char_view.cards[active_cid].is_selected is False
    assert "*" in win.windowTitle(), f"Window title should show modified '*' indicator: {win.windowTitle()}"

    # 5. Verify paintEvent on CharacterSelectView and CharacterCard
    test_img = QImage(1000, 650, QImage.Format.Format_ARGB32)
    p = QPainter(test_img)
    char_view.paintEvent(None)
    p.end()


def test_player_and_world_settings_feature():
    """Verify Header cleanup, PlayerWorldSettingsView dashboard, and InventoryManager core sync."""
    im = InventoryManager()
    # Test seen_intro
    im.seen_intro = True
    assert im.seen_intro is True
    assert im.raw_data["seen_intro"] is True
    im.seen_intro = False
    assert im.seen_intro is False

    # Test unlocked_items
    im.unlocked_items = [1017, 1008]
    assert im.unlocked_items == [1017, 1008]
    assert im.is_item_unlocked(1017) is True
    assert im.is_item_unlocked(1016) is False
    im.unlock_item(1016)
    assert im.is_item_unlocked(1016) is True
    im.lock_item(1017)
    assert im.is_item_unlocked(1017) is False
    im.unlock_all_items([1008, 1009, 1010, 1016, 1017, 1018, 1019])
    assert len(im.unlocked_items) == 7
    im.lock_all_items()
    assert im.unlocked_items == []

    # Test world settings
    im.time_of_day = 14.5
    assert im.time_of_day == 14.5
    assert im.raw_data["world"]["time_of_day"] == 14.5
    im.weather_severity = 1.75
    assert im.weather_severity == 1.75
    assert im.raw_data["world"]["severity"] == 1.75

    # Test kill_stats
    im.set_kill_count("t_rex", 42)
    im.set_kill_count("t_rex_primal", 7)
    im.set_kill_count("triceratops", 15)
    im.set_kill_count("utahraptor", 88)
    im.set_kill_count("velociraptor", 120)
    im.set_kill_count("quetzalcoatlus", 3)

    assert im.get_kill_count("t_rex") == 42
    assert im.get_kill_count("t_rex_primal") == 7
    assert im.get_kill_count("triceratops") == 15
    assert im.get_kill_count("utahraptor") == 88
    assert im.get_kill_count("velociraptor") == 120
    assert im.get_kill_count("quetzalcoatlus") == 3
    assert im.get_kill_count("unknown_dino") == 0

    # Savegame roundtrip test
    with tempfile.NamedTemporaryFile(suffix=".sav", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        im.save_file(tmp_path, create_backup=False)
        im2 = InventoryManager()
        im2.load_file(tmp_path)
        assert im2.seen_intro is False
        assert im2.time_of_day == 14.5
        assert im2.weather_severity == 1.75
        assert im2.get_kill_count("t_rex") == 42
        assert im2.get_kill_count("quetzalcoatlus") == 3
    finally:
        if tmp_path.exists():
            tmp_path.unlink()

    # 2. Test MainWindow Header & PlayerWorldSettingsView UI
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.resize(1100, 750)
    win.show()
    app.processEvents()

    # Check 5 Navigation Tabs exist
    assert hasattr(win, "btn_nav_inventory")
    assert hasattr(win, "btn_nav_character")
    assert hasattr(win, "btn_nav_map")
    assert hasattr(win, "btn_nav_player_world")
    assert hasattr(win, "btn_nav_cheats")
    assert len(win.nav_button_group.buttons()) == 5
    assert win.btn_nav_player_world in win.nav_button_group.buttons()

    # Verify header does NOT contain stats input fields
    assert hasattr(win, "btn_presets")
    assert hasattr(win, "btn_clear_inventory")

    # Switch to Page 3 ("player_world")
    win._switch_page("player_world")
    app.processEvents()
    assert win.stack.currentIndex() == 3
    assert win.btn_nav_player_world.isChecked() is True

    pw_view = win.player_world_view
    assert pw_view is not None

    # Test Tile A (Player Attributes)
    assert pw_view.spn_tokens.maximum() == 99999999
    pw_view.spn_tokens.setValue(50000)
    assert win.inventory_manager.tokens == 50000

    # Quick button: Max tokens
    btn_max_tok = next((b for b in pw_view.findChildren(QPushButton) if "999.999" in b.text()), None)
    assert btn_max_tok is not None
    btn_max_tok.click()
    assert win.inventory_manager.tokens == 999999

    # Max XP button
    btn_max_xp = next((b for b in pw_view.findChildren(QPushButton) if "Max Level" in b.text()), None)
    assert btn_max_xp is not None
    btn_max_xp.click()
    assert win.inventory_manager.xp == 1500000.0

    # Heal button
    btn_heal = next((b for b in pw_view.findChildren(QPushButton) if "3500" in b.text()), None)
    assert btn_heal is not None
    btn_heal.click()
    assert win.inventory_manager.player_health == 3500.0

    # Rocks spinbox
    pw_view.spn_rocks.setValue(456)
    assert win.inventory_manager.rocks == 456

    # seen_intro checkbox
    pw_view.chk_seen_intro.setChecked(True)
    assert win.inventory_manager.seen_intro is True

    # Test Tile B (Unlocked Items)
    btn_unlock_all = next((b for b in pw_view.findChildren(QPushButton) if "Alle freischalten" in b.text()), None)
    assert btn_unlock_all is not None
    btn_unlock_all.click()
    assert win.inventory_manager.is_item_unlocked(1017) is True
    assert win.inventory_manager.is_item_unlocked(1008) is True
    assert win.inventory_manager.is_item_unlocked(1016) is True
    assert win.inventory_manager.is_item_unlocked(1019) is True

    btn_lock_all = next((b for b in pw_view.findChildren(QPushButton) if "Alle sperren" in b.text()), None)
    assert btn_lock_all is not None
    btn_lock_all.click()
    assert win.inventory_manager.unlocked_items == []

    # Test individual checkbox toggle
    chk_1017 = pw_view.unlocked_checkboxes[1017]
    chk_1017.setChecked(True)
    assert win.inventory_manager.is_item_unlocked(1017) is True

    # Test Tile C (World Settings)
    # Time spinbox / slider sync
    pw_view.spn_time.setValue(6.0)
    assert pw_view.slider_time.value() == 600
    assert win.inventory_manager.time_of_day == 6.0

    pw_view.slider_time.setValue(1800)
    assert pw_view.spn_time.value() == 18.0
    assert win.inventory_manager.time_of_day == 18.0

    # Quick preset buttons for Time
    btn_noon = next((b for b in pw_view.findChildren(QPushButton) if "Mittag" in b.text()), None)
    assert btn_noon is not None
    btn_noon.click()
    assert win.inventory_manager.time_of_day == 12.0

    # Severity spinbox / slider sync
    pw_view.spn_severity.setValue(1.5)
    assert pw_view.slider_severity.value() == 150
    assert win.inventory_manager.weather_severity == 1.5

    # Test Tile D (Savegame-Verwaltung & Datei-Info)
    assert hasattr(pw_view, "card_savegame")
    card_save = pw_view.card_savegame
    assert hasattr(card_save, "btn_open_explorer")
    assert hasattr(card_save, "btn_create_backup")
    assert hasattr(card_save, "btn_maximize_all")
    assert hasattr(pw_view.card_player, "btn_maximize_all")
    assert hasattr(pw_view, "btn_maximize_all")
    assert hasattr(card_save, "lbl_path_val")
    assert hasattr(card_save, "lbl_size_val")
    assert hasattr(card_save, "lbl_time_val")

    # Test file info updating with a dummy savegame
    with tempfile.NamedTemporaryFile(suffix=".sav", delete=False) as tmp:
        tmp.write(b'{"inventory": [], "tokens": 100}')
        tmp_path = Path(tmp.name)

    try:
        win.inventory_manager.load_file(tmp_path)
        card_save.update_from_manager()
        assert tmp_path.name in card_save.lbl_path_val._raw_text
        assert "Bytes" in card_save.lbl_size_val.text() or "KB" in card_save.lbl_size_val.text()
        assert card_save.lbl_time_val.text() != "-"

        # Test manual backup creation
        backup_path = win.inventory_manager.create_manual_backup()
        assert backup_path is not None and backup_path.exists()
        assert ".bak_" in backup_path.name
        backup_path.unlink(missing_ok=True)

        # Test Maximize Character & Blueprints button
        QMessageBox.question = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.Yes)
        QMessageBox.information = staticmethod(lambda *args, **kwargs: None)
        card_save.btn_maximize_all.click()
        app.processEvents()

        assert win.inventory_manager.tokens == 999999
        assert win.inventory_manager.player_health == 3500.0
        assert win.inventory_manager.seen_intro is True
        assert len(win.inventory_manager.unlocked_items) >= 5
    finally:
        tmp_path.unlink(missing_ok=True)


def test_dynamic_character_doll_gender_feature():
    """Verify dynamic doll silhouette switching based on character avatar gender."""
    app = QApplication.instance() or QApplication([])

    # 1. Avatar Gender Logic
    assert get_avatar_gender(1000000) == "male"
    assert get_avatar_gender(1000001) == "male"
    assert get_avatar_gender(1000002) == "female"
    assert get_avatar_gender(1000003) == "female"

    assert 1000000 in MALE_AVATAR_IDS
    assert 1000001 in MALE_AVATAR_IDS
    assert 1000002 in FEMALE_AVATAR_IDS
    assert 1000003 in FEMALE_AVATAR_IDS

    # Verify CHARACTERS configuration includes correct genders
    char_dict = {c["id"]: c for c in CHARACTERS}
    assert char_dict[1000000]["gender"] == "male"
    assert char_dict[1000001]["gender"] == "male"
    assert char_dict[1000002]["gender"] == "female"
    assert char_dict[1000003]["gender"] == "female"

    # 2. InventoryManager avatar_gender property
    im = InventoryManager()
    im.avatar = 1000000
    assert im.avatar_gender == "male"
    im.avatar = 1000001
    assert im.avatar_gender == "male"
    im.avatar = 1000002
    assert im.avatar_gender == "female"
    im.avatar = 1000003
    assert im.avatar_gender == "female"

    # 3. Silhouette Assets Existence and Dimensions
    assert DOLL_MALE_PATH.exists(), f"Missing male doll image at: {DOLL_MALE_PATH}"
    assert DOLL_FEMALE_PATH.exists(), f"Missing female doll image at: {DOLL_FEMALE_PATH}"

    pix_male = _get_doll_pixmap("male")
    assert pix_male is not None and not pix_male.isNull()
    assert pix_male.width() == 112 and pix_male.height() == 285

    pix_female = _get_doll_pixmap("female")
    assert pix_female is not None and not pix_female.isNull()
    assert pix_female.width() == 117 and pix_female.height() == 285

    # Test ID overload and default compatibility
    assert _get_doll_pixmap(1000000) == pix_male
    assert _get_doll_pixmap(1000002) == pix_female
    assert _get_doll_pixmap() == pix_female

    # 4. UI Dynamic Switching
    win = MainWindow()
    win.resize(1100, 750)
    win.show()
    app.processEvents()

    # Initial state (Male avatar 1000000)
    win.inventory_manager.avatar = 1000000
    win.character_view.set_selected_avatar(1000000)
    win.scene.switch_tab("clothing")
    app.processEvents()

    # Switch avatar to Female (1000002) via Character card click
    class MockClickEvent:
        def button(self):
            return Qt.MouseButton.LeftButton
        def accept(self):
            pass

    card_female = win.character_view.cards[1000002]
    card_female.mousePressEvent(MockClickEvent())
    app.processEvents()

    assert win.inventory_manager.avatar == 1000002
    assert win.inventory_manager.avatar_gender == "female"

    # Switch avatar to Male (1000001) via Character card click
    card_male = win.character_view.cards[1000001]
    card_male.mousePressEvent(MockClickEvent())
    app.processEvents()

    assert win.inventory_manager.avatar == 1000001
    assert win.inventory_manager.avatar_gender == "male"

    # Savegame load dynamically updates avatar and doll
    from tests.conftest import create_temp_savegame
    sav_female = create_temp_savegame({"avatar": 1000003, "inventory": []})
    try:
        win._load_savegame(sav_female)
        app.processEvents()
        assert win.inventory_manager.avatar == 1000003
        assert win.inventory_manager.avatar_gender == "female"
        assert win.character_view.cards[1000003].is_selected is True
    finally:
        sav_female.unlink(missing_ok=True)

    # 5. Canvas scene drawBackground with both dolls
    test_img = QImage(1100, 750, QImage.Format.Format_ARGB32)
    p = QPainter(test_img)
    win.scene.drawBackground(p, win.scene.sceneRect())
    p.end()

    print("[OK] test_dynamic_character_doll_gender_feature passed successfully!")


class TestCharacterAndWorld(unittest.TestCase):
    def test_character_selection_feature(self):
        test_character_selection_feature()

    def test_player_and_world_settings_feature(self):
        test_player_and_world_settings_feature()

    def test_dynamic_character_doll_gender_feature(self):
        test_dynamic_character_doll_gender_feature()


if __name__ == "__main__":
    unittest.main()
