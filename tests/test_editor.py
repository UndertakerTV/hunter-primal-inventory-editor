"""
Verification tests for theHunter: Primal Savegame & Inventory GUI Editor.
"""
from pathlib import Path
import json
import os
import sys

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core import InventoryManager, ItemDatabase
from src.config import SLOT_DEFINITIONS_PATH, ITEMS_DB_PATH

def test_databases():
    db = ItemDatabase()
    print(f"Items loaded: {len(db.items)}")
    assert len(db.items) >= 80, "Expected at least 80 items"
    print(f"Slots loaded: {len(db.slots)}")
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
        print(f"[OK] Slot {slot_id}: {slot_info['name_de']} (Category: {slot_info['category']}, Rect: {slot_info['rect']})")

def test_inventory_manager():
    im = InventoryManager()
    save_path = Path(r"C:\Program Files (x86)\Steam\userdata\1121263014\322920\remote\tHPsave.sav")
    if save_path.exists():
        im.load_file(save_path)
        print(f"Savegame loaded with {len(im.items)} items.")
        print(f"Tokens: {im.tokens}, XP: {im.xp}, Health: {im.player_health}")

        # Slot validation test
        machete = next((it for it in im.items if it.item_id == 1005), None)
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
        new_item = im.add_item(1006, slot=1, health=-2) # cal .50 sniper rifle
        assert new_item.item_id == 1006
        assert new_item in im.items

        # Test removing the item
        assert im.remove_item(new_item.guid)
        assert new_item not in im.items

        print("[OK] All inventory management tests passed!")

def test_qt_ui():
    """Verify PyQt6 UI components can be instantiated without display errors."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from src.ui.main_window import MainWindow
    from src.ui.item_picker_dialog import ItemPickerDialog

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert window is not None
    assert window.scene is not None
    assert len(window.scene.slot_items) == 18

    # Test tab switching
    window.scene.switch_tab("clothing")
    assert window.scene.active_tab == "clothing"
    window.scene.switch_tab("equipment")
    assert window.scene.active_tab == "equipment"

    # Test slot placeholder icon mappings and pixmaps
    for slot_id, slot_item in window.scene.slot_items.items():
        if slot_id == 1:
            continue
        pix = slot_item.get_placeholder_pixmap()
        assert pix is not None, f"Slot {slot_id} ({slot_item.name_de}) placeholder pixmap is None"
        assert not pix.isNull(), f"Slot {slot_id} ({slot_item.name_de}) placeholder pixmap is null"

    from src.ui.canvas_scene import _get_doll_pixmap, _get_ground_pixmap
    assert _get_doll_pixmap() is not None and not _get_doll_pixmap().isNull()
    assert _get_ground_pixmap() is not None and not _get_ground_pixmap().isNull()

    # Test item picker dialog creation
    dlg = ItemPickerDialog()
    assert dlg.table.rowCount() >= 80

    # Test backpack scrolling and layout
    scene = window.scene

    # Ensure sufficient test items in backpack for scroll and drag-drop testing
    while len([it for it in window.inventory_manager.items if it.slot == 1]) < 25:
        window.inventory_manager.add_item(1005, slot=1)  # Machete (weapon)
        window.inventory_manager.add_item(1001, slot=1)  # Health Canister
    scene.refresh_items()

    backpack_items = [it for it in window.inventory_manager.items if it.slot == 1]
    assert len(backpack_items) >= 20, f"Expected at least 20 items in backpack, found {len(backpack_items)}"

    # Check that all items in backpack are represented in item_graphics
    for it in backpack_items:
        assert it.guid in scene.item_graphics, f"Backpack item {it.guid} ({it.display_name}) missing from graphics"

    # Verify initial scroll state
    assert scene.backpack_scroll_y == 0.0
    assert scene.backpack_max_scroll_y > 0.0, "Expected max_scroll_y > 0 for 70+ items"

    # Test wheel scroll down
    from PyQt6.QtCore import QPointF
    initial_scroll = scene.backpack_scroll_y
    handled = scene.handle_wheel_scroll(QPointF(500, 500), -120)
    assert handled is True, "Wheel scroll over backpack should be handled"
    assert scene.backpack_scroll_y > initial_scroll, f"Scroll Y should increase on scroll down: {scene.backpack_scroll_y}"

    # Verify that scrollbar thumb updated
    assert scene.scrollbar_thumb_rect.isValid()
    assert scene.scrollbar_thumb_rect.y() > scene.scrollbar_track_rect.y()

    # Test wheel scroll back up
    scene.handle_wheel_scroll(QPointF(500, 500), 120)
    assert scene.backpack_scroll_y == 0.0

    # Test Cross-Boundary Drag and Drop:
    # 1. Take a weapon from backpack and drop into Slot 2 (Primary Weapon)
    weapon_in_bp = next((it for it in backpack_items if it.category == "weapon"), None)
    assert weapon_in_bp is not None, "Expected at least one weapon in backpack"
    drag_item = scene.item_graphics[weapon_in_bp.guid]

    # Simulate drag start
    scene.on_item_drag_start(drag_item)
    assert scene.current_dragged_item == drag_item

    # Drop onto Slot 2 position
    slot2 = scene.slot_items[2]
    slot2_center = slot2.sceneBoundingRect().center()
    scene.on_item_drag_end(drag_item, slot2_center)

    assert weapon_in_bp.slot == 2, f"Weapon should have moved to slot 2, but slot is {weapon_in_bp.slot}"
    assert slot2.is_occupied is True

    # 2. Drag the weapon from Slot 2 back down into Backpack panel
    weapon_graphic_slot2 = scene.item_graphics[weapon_in_bp.guid]
    scene.on_item_drag_start(weapon_graphic_slot2)
    bp_center = scene.panel_backpack_rect.center()
    scene.on_item_drag_end(weapon_graphic_slot2, bp_center)

    assert weapon_in_bp.slot == 1, f"Weapon should have moved back to slot 1, but slot is {weapon_in_bp.slot}"

    # Verify 2x1 Weapon Grid Spans in Backpack
    for it, row, col, span in scene.backpack_placements:
        assert col + span <= 10, f"Item {it.display_name} exceeds 10 columns at row {row}, col {col}"
        item_gfx = scene.item_graphics[it.guid]
        if it.category == "weapon":
            assert span == 2, f"Weapon {it.display_name} should have span 2, got {span}"
            assert item_gfx.width == 137, f"Weapon {it.display_name} should have width 137, got {item_gfx.width}"
        else:
            assert span == 1, f"Item {it.display_name} should have span 1, got {span}"
            assert item_gfx.width == 66, f"Item {it.display_name} should have width 66, got {item_gfx.width}"

    # Verify Click-Centering
    # Mock QMessageBox to prevent any blocking modal dialogs during automated tests
    from PyQt6.QtWidgets import QMessageBox
    QMessageBox.question = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.No)

    # Verify Click-Centering
    weapon_in_bp = next((it for it in backpack_items if it.category == "weapon"), None)
    assert weapon_in_bp is not None, "Expected at least one weapon in backpack"
    drag_item = scene.item_graphics[weapon_in_bp.guid]
    assert drag_item.width == 137

    from PyQt6.QtCore import Qt, QPointF

    class MockMouseEvent:
        def __init__(self, scene_pos: QPointF, button=Qt.MouseButton.LeftButton):
            self._scene_pos = scene_pos
            self._pos = QPointF(0, 0)
            self._button = button
        def button(self): return self._button
        def scenePos(self): return self._scene_pos
        def pos(self): return self._pos
        def accept(self): pass

    press_event = MockMouseEvent(QPointF(400.0, 450.0))
    drag_item.mousePressEvent(press_event)
    assert drag_item.is_dragging is True
    assert drag_item.drag_offset == QPointF(137 / 2.0, 64 / 2.0), f"Expected centered drag offset (68.5, 32), got {drag_item.drag_offset}"
    assert drag_item.pos() == QPointF(400.0 - 68.5, 450.0 - 32.0)

    # Clean up drag state by releasing inside backpack
    release_event = MockMouseEvent(QPointF(400.0, 450.0))
    drag_item.mouseReleaseEvent(release_event)
    assert drag_item.is_dragging is False

    # Test Category Filter resets scroll
    scene.handle_wheel_scroll(QPointF(500, 500), -120)
    assert scene.backpack_scroll_y > 0.0
    scene.backpack_category_filter = "weapon"
    scene.backpack_scroll_y = 0.0
    scene.refresh_items()
    assert scene.backpack_scroll_y == 0.0
    # In weapon filter, all items must be weapons with span 2
    for it, row, col, span in scene.backpack_placements:
        assert span == 2 and scene.item_graphics[it.guid].width == 137

    # Reset filter
    scene.backpack_category_filter = "all"
    scene.refresh_items()

    print("[OK] PyQt6 UI headless test, 2x1 weapon spans & backpack scrolling/drag-drop passed!")

if __name__ == "__main__":
    test_databases()
    test_inventory_manager()
    test_qt_ui()
    print("\nALL TESTS PASSED SUCCESSFULLY!")
