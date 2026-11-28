"""
Tests for Core Inventory Logic, Database validation, Presets, and Clothing Sets.
"""
from pathlib import Path
import json
import os
import sys
import unittest

# Ensure headless Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core import InventoryManager, ItemDatabase
from src.core.item import InventoryItem
from src.config import (
    CLOTHING_SETS,
    ICONS_DIR,
    ITEMS_DIR,
    SLOT_DEFINITIONS_PATH,
    SLOT_PLACEHOLDERS_DIR,
    find_steam_savegame,
)


def test_databases():
    db = ItemDatabase()
    assert len(db.items) >= 80, "Expected at least 80 items"
    assert len(db.slots) == 18, "Expected 18 slots"

    clothing_slots = {
        24: "glasses",
        21: "hat",
        18: "shirt",
        22: "gloves",
        19: "pants",
        20: "boots"
    }
    for slot_id, cat in clothing_slots.items():
        slot_info = db.get_slot_info(slot_id)
        assert slot_info is not None, f"Slot {slot_id} missing"
        assert slot_info["category"] == cat, f"Slot {slot_id} category mismatch"

    # Verify weapon ID correction (9: 12-GA Crowdflinte, 384: Massaker-Schrotflinte)
    item_9 = db.get_item_info(9)
    assert item_9 is not None, "Item 9 missing"
    assert item_9["name_de"] == "12-GA Crowdflinte", f"Expected 12-GA Crowdflinte, got {item_9['name_de']}"
    assert "Crowd" in item_9["name"], f"Expected Crowd in name, got {item_9['name']}"
    assert 255 in item_9["scope_ids"] and 118 in item_9["scope_ids"]

    item_384 = db.get_item_info(384)
    assert item_384 is not None, "Item 384 missing"
    assert item_384["name_de"] == "Massaker-Schrotflinte", f"Expected Massaker-Schrotflinte, got {item_384['name_de']}"
    assert "Riot" in item_384["name"] or "Massacre" in item_384["name"], f"Expected Riot/Massacre in name, got {item_384['name']}"
    assert item_384["scope_ids"] == [], f"Item 384 should not have scopes, got {item_384['scope_ids']}"

    # Verify icon paths
    img_9 = db.get_item_image_path(9)
    img_384 = db.get_item_image_path(384)
    assert img_9 is not None and "item_9.png" in img_9.name
    assert img_384 is not None and "item_384.png" in img_384.name

    # Verify scope compatibility
    scope_255 = db.get_item_info(255)
    assert 9 in scope_255.get("compatible_weapons", [])
    scope_118 = db.get_item_info(118)
    assert 9 in scope_118.get("compatible_weapons", [])


def test_inventory_manager():
    im = InventoryManager()
    save_path = Path(r"C:\Program Files (x86)\Steam\userdata\1121263014\322920\remote\tHPsave.sav")
    if save_path.exists():
        im.load_file(save_path)

        machete = next((it for it in im.items if it.item_id == 1005), None)
        if machete is None:
            machete = im.add_item(1005, slot=1)
        assert machete is not None, "Machete not found in inventory"

        # Moving machete to glasses slot (24) should FAIL
        assert not im.move_item_to_slot(machete.guid, 24), "Machete should NOT be allowed in glasses slot"

        # Moving machete to weapon slot (2) should SUCCEED
        assert im.move_item_to_slot(machete.guid, 2), "Machete should be allowed in weapon slot 2"
        assert machete.slot == 2

        # Moving machete back to backpack (1) should SUCCEED
        assert im.move_item_to_slot(machete.guid, 1), "Machete should be allowed in backpack slot 1"
        assert machete.slot == 1

        # Test adding a new item
        new_item = im.add_item(1006, slot=1, health=-2)  # cal .50 sniper rifle
        assert new_item.item_id == 1006
        assert new_item in im.items

        # Test removing the item
        assert im.remove_item(new_item.guid)
        assert new_item not in im.items


def test_rocks_and_enlarged_slots():
    """Verify rocks collectable field read/write, header spinbox, and enlarged equipment slots."""
    from PyQt6.QtWidgets import QApplication
    from src.ui.main_window import MainWindow

    # 1. Test InventoryManager rocks property
    im = InventoryManager()
    save_path = find_steam_savegame()
    if save_path and save_path.exists():
        im.load_file(save_path)
        initial_rocks = im.rocks
        assert isinstance(initial_rocks, int)
        im.rocks = 1050
        assert im.rocks == 1050
        assert im.raw_data["collectable"]["rock"] == 1050

    # 2. Test MainWindow spn_rocks UI integration
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()

    assert hasattr(win, "spn_rocks"), "MainWindow missing spn_rocks spinbox"
    if save_path and save_path.exists():
        assert win.spn_rocks.value() == initial_rocks, f"Expected spn_rocks to display {initial_rocks}, got {win.spn_rocks.value()}"

    win.spn_rocks.setValue(777)
    assert win.inventory_manager.rocks == 777, "Modifying spn_rocks should update inventory_manager.rocks"

    # 3. Test enlarged equipment slots (Slots 2-12)
    slot2 = win.scene.slot_items[2]
    assert slot2.rect().width() == 208 and slot2.rect().height() == 78, f"Slot 2 rect mismatch: {slot2.rect()}"
    assert slot2.rect().y() == 94, f"Slot 2 y mismatch: {slot2.rect().y()}"

    slot8 = win.scene.slot_items[8]
    assert slot8.rect().width() == 78 and slot8.rect().height() == 78, f"Slot 8 rect mismatch: {slot8.rect()}"
    assert slot8.rect().y() == 94

    slot5 = win.scene.slot_items[5]
    assert slot5.rect().width() == 78 and slot5.rect().height() == 78, f"Slot 5 rect mismatch: {slot5.rect()}"
    assert slot5.rect().y() == 94

    slot11 = win.scene.slot_items[11]
    assert slot11.rect().width() == 78 and slot11.rect().height() == 78, f"Slot 11 rect mismatch: {slot11.rect()}"
    assert slot11.rect().y() == 94

    # 4. Check weapon item graphic on slot 2 scaled to slot size
    item_slot2 = next((it for it in win.scene.item_graphics.values() if it.inv_item.slot == 2), None)
    if item_slot2:
        assert item_slot2.width == 204 and item_slot2.height == 74, f"Slot 2 weapon graphic size mismatch: {item_slot2.width}x{item_slot2.height}"


def test_asset_cleanup_and_loading_priority():
    """Verify asset cleanup, assets/icons priority, and fallback mechanisms."""
    from PyQt6.QtWidgets import QApplication
    from src.ui.draggable_item import get_item_pixmap

    app = QApplication.instance() or QApplication([])
    db = ItemDatabase()

    # 1. Primary priority: assets/icons/item_<id>.png
    path_1005 = db.get_item_image_path(1005)
    assert path_1005 == ICONS_DIR / "item_1005.png", f"Expected icons priority, got {path_1005}"
    pm_1005 = get_item_pixmap(1005)
    assert pm_1005 is not None and not pm_1005.isNull()

    # 2. Fallback to assets/items/ for items without icons in assets/icons/
    path_10 = db.get_item_image_path(10)
    assert path_10 == ITEMS_DIR / "10.jpg", f"Expected items/10.jpg fallback, got {path_10}"
    pm_10 = get_item_pixmap(10)
    assert pm_10 is not None and not pm_10.isNull()

    # 3. Fallback to generic category placeholder when item has no dedicated image file
    db.items[9999] = {"id": 9999, "category": "equipment"}
    path_custom = db.get_item_image_path(9999)
    assert path_custom == SLOT_PLACEHOLDERS_DIR / "placeholder_tool.png", f"Expected category placeholder fallback, got {path_custom}"
    pm_custom = get_item_pixmap(9999)
    assert pm_custom is not None and not pm_custom.isNull()
    del db.items[9999]

    # 4. Integrity of all 82 items in items_db.json (Einfaches Fernglas / item 1 must NOT exist)
    assert 1 not in db.items, "Item 1 ('Einfaches Fernglas') must be completely removed from items_db"
    assert len(db.items) == 82, f"Expected exactly 82 items, got {len(db.items)}"
    for item_id in db.items:
        img_path = db.get_item_image_path(item_id)
        assert img_path is not None, f"Item {item_id} has no image path or fallback!"
        assert img_path.exists(), f"Image path for item {item_id} does not exist: {img_path}"

    # 5. Verify cleanup: no duplicate PNGs in assets/items/, only 10 fallback JPGs
    items_files = list(ITEMS_DIR.iterdir())
    assert len(items_files) == 10, f"Expected exactly 10 fallback files in items/, got {len(items_files)}"
    assert all(f.suffix == ".jpg" for f in items_files), "Only fallback .jpg files should remain in items/"

    # Verify slot_placeholders cleanup: doll_male and placeholder_backpack removed
    assert not (SLOT_PLACEHOLDERS_DIR / "doll_male.png").exists()
    assert not (SLOT_PLACEHOLDERS_DIR / "placeholder_backpack.png").exists()
    assert (SLOT_PLACEHOLDERS_DIR / "doll_female.png").exists()


def test_clear_inventory_feature():
    """Verify Clear Entire Inventory core logic, confirmation dialog, and UI/Canvas clearing."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])

    # 1. Core logic
    im = InventoryManager()
    im.add_item(1005, slot=2)
    im.add_item(1001, slot=1)
    im.add_item(188, slot=18)
    assert len(im.items) == 3
    im.clear_inventory()
    assert len(im.items) == 0
    assert im.raw_data["inventory"] == []
    assert im.is_modified is True

    # 2. UI integration
    win = MainWindow()
    assert hasattr(win, "btn_clear_inventory"), "MainWindow must have btn_clear_inventory"

    # Add items to win.inventory_manager
    win.inventory_manager.add_item(1005, slot=2)
    win.inventory_manager.add_item(1001, slot=1)
    win.scene.refresh_items()
    assert len(win.inventory_manager.items) >= 2
    assert len(win.scene.item_graphics) >= 2

    # Simulate Cancel (No)
    QMessageBox.question = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.No)
    win._clear_entire_inventory()
    assert len(win.inventory_manager.items) >= 2, "Items should NOT be cleared if user clicks No"

    # Simulate Confirm (Yes)
    QMessageBox.question = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.Yes)
    win._clear_entire_inventory()
    assert len(win.inventory_manager.items) == 0, "All items should be removed upon confirmation"
    assert len(win.scene.item_graphics) == 0, "Canvas graphics should be completely cleared"
    assert not any(slot.is_occupied for slot in win.scene.slot_items.values()), "All slots should be unoccupied"


def test_preset_system_feature():
    """Verify Presets saving, loading, listing, deleting, and UI preset menu."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])

    # 1. Core logic & initial presets state
    im = InventoryManager()
    presets = im.get_presets()
    assert isinstance(presets, dict), "Presets should return a dictionary"

    # 2. Save & Load Custom Preset
    im.clear_inventory()
    im.add_item(1006, slot=2)  # .50 Sniper
    im.add_item(1009, slot=5)  # 8x-12x Scope
    im.add_item(1001, slot=11)  # Health Canister
    assert im.save_preset("Unit Test Loadout", "A test preset")
    assert "Unit Test Loadout" in im.get_presets()

    # Clear and verify empty
    im.clear_inventory()
    assert len(im.items) == 0

    # Load custom preset
    assert im.load_preset("Unit Test Loadout")
    assert len(im.items) == 3
    loaded_slot2 = next((it for it in im.items if it.slot == 2), None)
    assert loaded_slot2 is not None and loaded_slot2.item_id == 1006

    # 3. UI integration
    win = MainWindow()
    assert hasattr(win, "btn_presets"), "MainWindow must have btn_presets"
    assert hasattr(win, "menu_presets"), "MainWindow must have menu_presets"

    # Load preset via UI method
    QMessageBox.question = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.Yes)
    win._load_preset("Unit Test Loadout")
    assert len(win.inventory_manager.items) == 3, "Expected loaded preset items in inventory"
    assert win.scene.slot_items[2].is_occupied is True, "Slot 2 should be occupied after loading preset"

    # Delete custom preset
    assert im.delete_preset("Unit Test Loadout")
    assert "Unit Test Loadout" not in im.get_presets()


def test_clothing_sets_feature():
    """Verify 1-Click Clothing Sets application, slot replacement, backpack displacement, and UI trigger."""
    from PyQt6.QtCore import QPointF
    from PyQt6.QtWidgets import QApplication
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    im = InventoryManager()

    # 1. Apply Settler Gear
    im.apply_clothing_set("Settler Gear")
    assert im.get_active_clothing_set() == "Settler Gear"
    settler_cap = next((it for it in im.items if it.slot == 21), None)
    assert settler_cap is not None and settler_cap.item_id == 47  # Settler Cap
    settler_shirt = next((it for it in im.items if it.slot == 18), None)
    assert settler_shirt is not None and settler_shirt.item_id == 29  # Settler T-Shirt

    # 2. Apply Merc Spec Ops with move_displaced_to_backpack=True
    im.apply_clothing_set("Merc Spec Ops", move_displaced_to_backpack=True)
    assert im.get_active_clothing_set() == "Merc Spec Ops"
    settler_in_bp = [it for it in im.items if it.slot == 1 and it.item_id in [47, 29, 22, 36, 60]]
    assert len(settler_in_bp) == 5, f"Expected 5 Settler items displaced to backpack, found {len(settler_in_bp)}"

    # 3. Apply Pioneer Gear (3 parts: 188, 37, 63)
    im.apply_clothing_set("Pioneer Gear", move_displaced_to_backpack=True)
    assert im.get_active_clothing_set() == "Pioneer Gear"
    pioneer_shirt = next((it for it in im.items if it.slot == 18), None)
    assert pioneer_shirt is not None and pioneer_shirt.item_id == 188

    # 4. Test UI Canvas Scene integration
    from PyQt6.QtWidgets import QMenu
    QMenu.exec = lambda self, *args, **kwargs: None

    win = MainWindow()
    scene = win.scene
    scene.switch_tab("clothing")

    assert hasattr(scene, "btn_outfit_rect"), "CanvasScene missing btn_outfit_rect"
    signal_received = []
    scene.request_outfit_menu.connect(lambda pos: signal_received.append(pos))

    class MockMouseEvent:
        def __init__(self, scene_pos: QPointF):
            self._pos = scene_pos
        def scenePos(self):
            return self._pos
        def button(self):
            from PyQt6.QtCore import Qt
            return Qt.MouseButton.LeftButton

    btn_center = scene.btn_outfit_rect.center()
    scene.mousePressEvent(MockMouseEvent(btn_center))
    assert len(signal_received) == 1, "Clicking btn_outfit_rect should emit request_outfit_menu"

    # Test applying XenoCorps set via UI method
    win._apply_clothing_set("XenoCorps")
    assert win.inventory_manager.get_active_clothing_set() == "XenoCorps"
    assert scene.slot_items[21].is_occupied is True  # Helmet
    assert scene.slot_items[18].is_occupied is True  # Jacket
    assert scene.slot_items[22].is_occupied is True  # Gloves
    assert scene.slot_items[19].is_occupied is True  # Pants
    assert scene.slot_items[20].is_occupied is True  # Boots

    # 5. Test visual OutfitMenu and preview thumbnails
    from src.ui.outfit_menu import OutfitMenu, OutfitRowWidget, OutfitItemIcon
    from PyQt6.QtGui import QImage, QPainter

    outfit_menu = OutfitMenu(active_set="XenoCorps", parent=win)
    assert len(outfit_menu.actions()) >= 5, f"Expected visual outfit menu actions, got {len(outfit_menu.actions())}"
    assert len(outfit_menu.findChildren(OutfitRowWidget)) == len(CLOTHING_SETS)

    sample_row = OutfitRowWidget("Settler Gear", CLOTHING_SETS["Settler Gear"], is_active=False)
    icons = sample_row.findChildren(OutfitItemIcon)
    assert len(icons) == 5, f"Expected 5 item icons for Settler Gear, got {len(icons)}"
    assert all(icon.pixmap is not None and not icon.pixmap.isNull() for icon in icons), "All icons must have valid pixmaps"

    test_img = QImage(360, 46, QImage.Format.Format_ARGB32)
    p = QPainter(test_img)
    sample_row.paintEvent(None)
    p.end()


class TestInventoryCore(unittest.TestCase):
    def test_databases(self):
        test_databases()

    def test_inventory_manager(self):
        test_inventory_manager()

    def test_rocks_and_enlarged_slots(self):
        test_rocks_and_enlarged_slots()

    def test_asset_cleanup_and_loading_priority(self):
        test_asset_cleanup_and_loading_priority()

    def test_clear_inventory_feature(self):
        test_clear_inventory_feature()

    def test_preset_system_feature(self):
        test_preset_system_feature()

    def test_clothing_sets_feature(self):
        test_clothing_sets_feature()


if __name__ == "__main__":
    unittest.main()
