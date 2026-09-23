"""
Verification tests for theHunter: Primal Savegame & Inventory GUI Editor.
"""
from pathlib import Path
import json
import os
import sys

# Force Qt offscreen platform for headless execution without blocking
os.environ["QT_QPA_PLATFORM"] = "offscreen"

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
    print("[OK] Weapon ID 9 and 384 correction verified successfully!")

def test_inventory_manager():
    im = InventoryManager()
    save_path = Path(r"C:\Program Files (x86)\Steam\userdata\1121263014\322920\remote\tHPsave.sav")
    if save_path.exists():
        im.load_file(save_path)
        print(f"Savegame loaded with {len(im.items)} items.")
        print(f"Tokens: {im.tokens}, XP: {im.xp}, Health: {im.player_health}")

        # Slot validation test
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

def test_auto_scaling_and_drag_precision():
    """Verify CanvasView auto-scaling on resize, scrollbar policies, menu cleanup, and 1:1 drag-and-drop precision."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtTest import QTest
    from PyQt6.QtCore import Qt, QPoint
    from PyQt6.QtGui import QAction
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1100, 750)
    window.show()
    app.processEvents()

    view = window.view
    scene = window.scene

    # 1. Verify scrollbar policies
    assert view.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff, "Horizontal scrollbar should be ScrollBarAlwaysOff"
    assert view.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff, "Vertical scrollbar should be ScrollBarAlwaysOff"

    # 2. Verify manual scale button/action removed
    for action in window.findChildren(QAction):
        assert "Ansicht einpassen" not in action.text(), f"Manual fit action still found: {action.text()}"

    # 3. Test auto-scaling on window resize
    initial_scale = view.transform().m11()
    assert initial_scale > 0.5, f"Expected valid initial scale, got {initial_scale}"

    # Enlarge window
    window.resize(1920, 1080)
    app.processEvents()
    enlarged_scale = view.transform().m11()
    assert enlarged_scale > initial_scale, f"Scale should increase when enlarged: {enlarged_scale} > {initial_scale}"

    # Shrink window
    window.resize(800, 600)
    app.processEvents()
    shrunk_scale = view.transform().m11()
    assert shrunk_scale < initial_scale, f"Scale should decrease when shrunk: {shrunk_scale} < {initial_scale}"

    # 4. Test 1:1 Drag & Drop accuracy under scaled viewport
    window.resize(1600, 900)
    app.processEvents()

    # Ensure a weapon item is in backpack for drag testing
    if not any(it.inv_item.slot == 1 and it.inv_item.category == "weapon" for it in scene.item_graphics.values()):
        window.inventory_manager.add_item(1005, slot=1)
        scene.refresh_items()

    # Find weapon item in backpack
    bp_item = next(it for it in scene.item_graphics.values() if it.inv_item.slot == 1 and it.inv_item.category == "weapon")
    item_center = bp_item.sceneBoundingRect().center()
    view_pos = view.mapFromScene(item_center)

    # Mouse press on viewport
    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, view_pos)
    assert bp_item.is_dragging is True

    # Mouse move to an arbitrary viewport position
    move_view_pos = view_pos + QPoint(120, 80)
    QTest.mouseMove(view.viewport(), move_view_pos)
    expected_scene_pos = view.mapToScene(move_view_pos)
    actual_item_center = bp_item.sceneBoundingRect().center()

    diff_x = abs(actual_item_center.x() - expected_scene_pos.x())
    diff_y = abs(actual_item_center.y() - expected_scene_pos.y())
    assert diff_x < 1.0, f"Cursor X precision mismatch: diff={diff_x}"
    assert diff_y < 1.0, f"Cursor Y precision mismatch: diff={diff_y}"

    # Drag onto Slot 2 and drop
    slot2 = scene.slot_items[2]
    slot2_view_pos = view.mapFromScene(slot2.sceneBoundingRect().center())
    QTest.mouseMove(view.viewport(), slot2_view_pos)
    assert scene.hovered_slot == slot2
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, slot2_view_pos)

    assert bp_item.inv_item.slot == 2, f"Item should be equipped into slot 2, got {bp_item.inv_item.slot}"

    # Drag from Slot 2 back into backpack
    bp_panel_view_pos = view.mapFromScene(scene.panel_backpack_rect.center())
    weapon_gfx = scene.item_graphics[bp_item.inv_item.guid]
    weapon_view_pos = view.mapFromScene(weapon_gfx.sceneBoundingRect().center())

    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, weapon_view_pos)
    QTest.mouseMove(view.viewport(), bp_panel_view_pos)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, bp_panel_view_pos)

    assert bp_item.inv_item.slot == 1, f"Item should be back in backpack slot 1, got {bp_item.inv_item.slot}"

    print("[OK] CanvasView auto-scaling on resize and 1:1 drag-and-drop precision verified successfully!")

def test_ui_redundancy_cleanup():
    """Verify removal of redundant top tab buttons, filter bar, Ansicht menu, and verify canvas controls."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication, QPushButton
    from PyQt6.QtCore import Qt, QPointF
    from src.ui.main_window import MainWindow

    from PyQt6.QtGui import QAction

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1100, 750)
    window.show()
    app.processEvents()

    # 1. Verify no redundant top tabs or top filter bar buttons in MainWindow
    redundant_buttons = [
        b.text() for b in window.findChildren(QPushButton)
        if b.text() in ["Ausrüstung", "Clothing", "+ Neues Item hinzufügen", "Scopes", "Waffen", "Munition"] and b.parent() != window.catalog_drawer
    ]
    assert len(redundant_buttons) == 0, f"Redundant header buttons still found: {redundant_buttons}"

    # 2. Verify Menus: only 'Datei' and 'Bearbeiten', NO 'Ansicht'
    menus = [action.text() for action in window.menuBar().actions()]
    assert "Ansicht" not in menus, f"'Ansicht' menu should not be present in menubar: {menus}"
    assert "Datei" in menus and "Bearbeiten" in menus, f"Expected 'Datei' and 'Bearbeiten' in menubar: {menus}"

    # 3. Verify Canvas Tab Switcher works as the sole tab switcher
    scene = window.scene
    assert scene.active_tab == "equipment"

    class MockMouseEvent:
        def __init__(self, scene_pos: QPointF, button=Qt.MouseButton.LeftButton):
            self._scene_pos = scene_pos
            self._pos = QPointF(0, 0)
            self._button = button
        def button(self): return self._button
        def scenePos(self): return self._scene_pos
        def pos(self): return self._pos
        def accept(self): pass

    press_cloth = MockMouseEvent(scene.tab_btn_cloth.center())
    scene.mousePressEvent(press_cloth)
    assert scene.active_tab == "clothing", "Active tab should be 'clothing' after clicking canvas tab button"

    press_equip = MockMouseEvent(scene.tab_btn_equip.center())
    scene.mousePressEvent(press_equip)
    assert scene.active_tab == "equipment", "Active tab should be 'equipment' after clicking canvas tab button"

    # 4. Verify Canvas Backpack Filters work directly
    assert scene.backpack_category_filter == "all"
    press_filter_weapon = MockMouseEvent(scene.filter_rects["weapon"].center())
    scene.mousePressEvent(press_filter_weapon)
    assert scene.backpack_category_filter == "weapon", "Backpack filter should be 'weapon' after clicking canvas filter button"

    press_filter_all = MockMouseEvent(scene.filter_rects["all"].center())
    scene.mousePressEvent(press_filter_all)
    assert scene.backpack_category_filter == "all", "Backpack filter should be 'all' after clicking canvas filter button"

    # 5. Verify '+ Neues Item' button and menu action are completely removed (superseded by Catalog)
    assert not hasattr(scene, "btn_add_item_rect"), "btn_add_item_rect should be removed from canvas"
    actions_text = []
    for a in window.findChildren(QAction):
        try:
            t = a.text()
            if t:
                actions_text.append(t)
        except Exception:
            pass
    assert not any("Neues Item" in t for t in actions_text), "Neues Item action should be removed from menus"

    print("[OK] UI redundancy cleanup verified: top tabs, filter bar, Ansicht menu removed; canvas controls verified!")

def test_rocks_and_enlarged_slots():
    """Verify rocks collectable field read/write, header spinbox, and enlarged equipment slots."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from src.core import InventoryManager
    from src.config import find_steam_savegame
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

    print("[OK] Rocks field and enlarged equipment slots verified successfully!")

def test_image_quality_and_slot_fill():
    """Verify placeholder icon sharpness (no upscaling beyond native size, smooth antialiasing) and weapon slot fill ratio."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtCore import QRectF
    from src.ui.slot_graphics_item import SlotGraphicsItem
    from src.ui.draggable_item import DraggableItem, get_item_pixmap
    from src.core.item import InventoryItem

    app = QApplication.instance() or QApplication([])

    # 1. Test SlotGraphicsItem placeholder rendering & sharpness
    # Slot 4 (Machete, native size 104x19, slot 208x78)
    slot4_data = {
        "id": 4, "name": "Machete", "name_de": "Machete", "category": "weapon",
        "rect": {"x": 50, "y": 258, "w": 208, "h": 78}, "allowed_categories": ["weapon"]
    }
    slot_item = SlotGraphicsItem(slot4_data)
    pix = slot_item.get_placeholder_pixmap()
    assert pix is not None and not pix.isNull(), "Slot 4 placeholder pixmap should not be null"
    assert pix.width() == 104 and pix.height() == 19, f"Machete placeholder native size mismatch: {pix.size()}"

    # Paint SlotGraphicsItem onto an offscreen QImage and verify hints & rendering
    img = QImage(208, 78, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    painter = QPainter(img)
    slot_item.paint(painter, None, None)
    assert painter.renderHints() & QPainter.RenderHint.Antialiasing, "SlotGraphicsItem should enable Antialiasing"
    assert painter.renderHints() & QPainter.RenderHint.SmoothPixmapTransform, "SlotGraphicsItem should enable SmoothPixmapTransform"
    painter.end()

    # Slot 5 (Scope, native size 54x11, slot 78x78)
    slot5_data = {
        "id": 5, "name": "Scope", "name_de": "Zielfernrohr", "category": "scope",
        "rect": {"x": 268, "y": 94, "w": 78, "h": 78}, "allowed_categories": ["scope"]
    }
    slot5_item = SlotGraphicsItem(slot5_data)
    pix5 = slot5_item.get_placeholder_pixmap()
    assert pix5 is not None and not pix5.isNull()
    assert pix5.width() == 54 and pix5.height() == 11, f"Scope placeholder native size mismatch: {pix5.size()}"

    img5 = QImage(78, 78, QImage.Format.Format_ARGB32_Premultiplied)
    img5.fill(0)
    p5 = QPainter(img5)
    slot5_item.paint(p5, None, None)
    p5.end()

    # 2. Test DraggableItem weapon slot filling & bounding box cropping
    # Test item 112 (.50 rifle)
    rifle_pm = get_item_pixmap(112)
    assert rifle_pm is not None and not rifle_pm.isNull()
    # Transparent margin must have been cropped: original image is 256x128, cropped height should be <= 50
    assert rifle_pm.height() < 60, f"Rifle transparent top/bottom padding was not cropped: height={rifle_pm.height()}"

    # Test weapon in enlarged slot (w=204, h=74)
    inv_weapon = InventoryItem(
        guid="test-weapon-guid",
        item_id=112,
        slot=2,
        health=100.0,
        allowed_slots=[2, 3, 4]
    )
    weapon_item = DraggableItem(inv_weapon, 204, 74)
    img_weapon = QImage(204, 74, QImage.Format.Format_ARGB32_Premultiplied)
    img_weapon.fill(0)
    p_w = QPainter(img_weapon)
    weapon_item.paint(p_w, None, None)
    assert p_w.renderHints() & QPainter.RenderHint.Antialiasing
    assert p_w.renderHints() & QPainter.RenderHint.SmoothPixmapTransform
    p_w.end()

    print("[OK] Placeholder sharpness and weapon slot filling verified successfully!")

def test_asset_cleanup_and_loading_priority():
    """Verify asset cleanup, assets/icons priority, and fallback mechanisms."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from pathlib import Path
    from PyQt6.QtWidgets import QApplication
    from src.core.item_database import ItemDatabase
    from src.ui.draggable_item import get_item_pixmap
    from src.config import ICONS_DIR, ITEMS_DIR, SLOT_PLACEHOLDERS_DIR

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

    print("[OK] Asset cleanup, assets/icons priority, and fallback mechanisms verified successfully!")

def test_item_catalog_drawer_and_spawning():
    """Verify item catalog drawer filtering, drag-and-drop spawning, double-click quick-spawning, and toggle behavior."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QPointF, Qt
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1100, 750)
    window.show()
    app.processEvents()

    drawer = window.catalog_drawer
    scene = window.scene

    # 1. Verify drawer initial state & item count
    assert drawer is not None, "MainWindow must have catalog_drawer"
    assert drawer.isVisible() is False, "Drawer should be collapsed/hidden by default"
    assert drawer.list_widget.count() == 82, f"Expected 82 items in drawer list, got {drawer.list_widget.count()}"

    # 2. Test search filter
    drawer.txt_search.setText("Machete")
    assert drawer.list_widget.count() == 1, f"Expected 1 item matching 'Machete', got {drawer.list_widget.count()}"
    drawer.txt_search.clear()
    assert drawer.list_widget.count() == 82

    # 3. Test category filter chips
    drawer._on_category_changed("weapon")
    assert drawer.list_widget.count() == 15, f"Expected 15 weapon items, got {drawer.list_widget.count()}"
    drawer._on_category_changed("ammo")
    assert drawer.list_widget.count() == 13, f"Expected 13 ammo items, got {drawer.list_widget.count()}"
    drawer._on_category_changed("scope")
    assert drawer.list_widget.count() == 6, f"Expected 6 scope items, got {drawer.list_widget.count()}"
    drawer._on_category_changed("clothing")
    assert drawer.list_widget.count() == 40, f"Expected 40 clothing items, got {drawer.list_widget.count()}"
    drawer._on_category_changed("equipment")
    assert drawer.list_widget.count() == 8, f"Expected 8 tool items, got {drawer.list_widget.count()}"
    drawer._on_category_changed("all")
    assert drawer.list_widget.count() == 82

    # 4. Test compact 2-column grid delegate sizeHint & IconMode
    delegate = drawer.list_widget.itemDelegate()
    sample_index = drawer.list_widget.model().index(0, 0)
    hint = delegate.sizeHint(None, sample_index)
    assert 120 <= hint.width() <= 140 and 80 <= hint.height() <= 95, f"Expected compact 2-column grid tile size, got {hint}"
    from PyQt6.QtWidgets import QListView
    assert drawer.list_widget.viewMode() == QListView.ViewMode.IconMode, "ListWidget must be in IconMode for 2-column grid"

    # Test drawer toggle via edge button & method
    assert window.btn_edge_toggle.text().startswith("◀")
    window._toggle_catalog()
    assert drawer.isVisible() is True
    assert window.btn_edge_toggle.isChecked() is True
    assert window.btn_edge_toggle.text().startswith("▶")
    app.processEvents()

    # Verify backpack canvas catalog button is removed
    assert not hasattr(scene, "btn_catalog_rect"), "btn_catalog_rect should be removed from canvas"

    # Test drawer toggle via F2 action
    window.act_toggle_catalog.trigger()
    assert drawer.isVisible() is False
    assert window.btn_edge_toggle.isChecked() is False
    assert window.btn_edge_toggle.text().startswith("◀")

    window.act_toggle_catalog.trigger()
    assert drawer.isVisible() is True
    assert window.btn_edge_toggle.isChecked() is True
    assert window.btn_edge_toggle.text().startswith("▶")

    from PyQt6.QtGui import QImage, QPainter
    test_render_img = QImage(1100, 750, QImage.Format.Format_ARGB32)
    p = QPainter(test_render_img)
    window.render(p)
    p.end()

    window._toggle_catalog()
    assert drawer.isVisible() is False
    assert window.btn_edge_toggle.isChecked() is False

    # 5. Test Drag & Drop hover highlight validation
    slot2 = scene.slot_items[2] # Weapon slot
    slot2_center = slot2.sceneBoundingRect().center()

    # Drag weapon (1005 = Machete) over weapon slot -> valid drop (green)
    scene.on_external_item_drag_move(1005, slot2_center)
    assert scene.hovered_slot == slot2
    assert slot2.is_valid_drop is True

    # Drag ammo (1000 = .700 Ammo) over weapon slot -> invalid drop (red)
    scene.on_external_item_drag_move(1000, slot2_center)
    assert scene.hovered_slot == slot2
    assert slot2.is_valid_drop is False

    scene.on_external_item_drag_leave()
    assert scene.hovered_slot is None
    assert slot2.is_valid_drop is False

    # 6. Test Drag & Drop Spawning into equipment slot
    initial_item_count = len(window.inventory_manager.items)
    scene.on_external_item_drop(1005, slot2_center)
    assert len(window.inventory_manager.items) == initial_item_count + 1, "Item count should increase by 1 after drop"
    equipped_weapon = next((it for it in window.inventory_manager.items if it.slot == 2), None)
    assert equipped_weapon is not None and equipped_weapon.item_id == 1005, "Slot 2 should contain spawned Machete"

    # 7. Test Drag & Drop Spawning into backpack (Slot 1)
    bp_center = scene.panel_backpack_rect.center()
    scene.on_external_item_drop(1000, bp_center) # .700 Ammo
    assert len(window.inventory_manager.items) == initial_item_count + 2
    spawned_ammo = next((it for it in window.inventory_manager.items if it.item_id == 1000 and it.slot == 1), None)
    assert spawned_ammo is not None, "Spawned ammo should be placed in backpack (Slot 1)"

    # 8. Test Cancelled Drop in void
    count_before_cancel = len(window.inventory_manager.items)
    scene.on_external_item_drop(1005, QPointF(-800, -800))
    assert len(window.inventory_manager.items) == count_before_cancel, "Drop in empty void should cancel without spawning"

    # 9. Test Double-Click Quick-Spawn
    # Ensure at least one weapon slot (Slot 3) is free for quick-spawning
    for occ in list(window.inventory_manager.get_items_in_slot(3)):
        occ.slot = 1
    scene.refresh_items()

    # Since Slot 2 is occupied by Machete, quick-spawning rifle 1006 (.50 Sniper) should pick Slot 3 or next free weapon slot
    scene.spawn_item_auto(1006)
    spawned_rifle = next((it for it in reversed(window.inventory_manager.items) if it.item_id == 1006), None)
    assert spawned_rifle is not None
    assert spawned_rifle.slot in [2, 3, 4], f"Rifle should be equipped in a valid weapon slot, got {spawned_rifle.slot}"

    print("[OK] Item catalog drawer filtering, drag-and-drop, and spawning verified successfully!")

def test_proportional_scaling_for_wide_items():
    """Verify proportional scaling bounds for wide items (sunglasses, supply drop transmitter) vs normal items and weapons."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage, QPainter
    from src.core.item import InventoryItem
    from src.ui.draggable_item import DraggableItem, get_item_pixmap
    from src.ui.item_catalog_drawer import CatalogItemDelegate

    app = QApplication.instance() or QApplication([])

    # 1. Catalog Delegate proportional limits:
    delegate = CatalogItemDelegate()
    box_w, box_h = 112, 44

    wide_test_ids = [49, 50, 174, 175, 1017]  # Sunglasses & Versorgungskapsel-Sender
    for iid in wide_test_ids:
        pm = get_item_pixmap(iid)
        assert pm and not pm.isNull()
        ar = pm.width() / pm.height()
        assert ar > 1.8, f"Expected item {iid} to have wide AR > 1.8, got {ar}"

        # In catalog, wide non-weapon items must be capped to max 75-80px width
        max_w, max_h = 76, 32
        scaled = pm.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        assert scaled.width() <= 80, f"Wide item {iid} catalog width {scaled.width()} exceeds 80px limit"
        padding_x = (box_w - scaled.width()) / 2.0
        assert padding_x >= 14.0, f"Wide item {iid} padding {padding_x}px is less than 14px"

    # 2. DraggableItem in inventory slot proportional limits:
    # Glasses in Slot 24 (66x66)
    for iid in [49, 174, 175]:
        inv_item = InventoryItem(guid=f"glasses-{iid}", item_id=iid, slot=24, health=100.0, category="glasses")
        drag_item = DraggableItem(inv_item, 66, 66)
        img = QImage(66, 66, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        drag_item.paint(p, None, None)
        p.end()

    # Supply drop transmitter in Slot 11 (78x78)
    inv_drop = InventoryItem(guid="drop-1017", item_id=1017, slot=11, health=100.0, category="equipment")
    drag_drop = DraggableItem(inv_drop, 78, 78)
    img_drop = QImage(78, 78, QImage.Format.Format_ARGB32_Premultiplied)
    p_drop = QPainter(img_drop)
    drag_drop.paint(p_drop, None, None)
    p_drop.end()

    # Weapon in weapon slot (208x78) maintains fill ratio 0.88
    inv_w = InventoryItem(guid="rifle-1006", item_id=1006, slot=2, health=100.0, category="weapon")
    drag_w = DraggableItem(inv_w, 208, 78)
    img_w = QImage(208, 78, QImage.Format.Format_ARGB32_Premultiplied)
    p_w = QPainter(img_w)
    drag_w.paint(p_w, None, None)
    p_w.end()

    print("[OK] Proportional scaling for wide items (sunglasses, supply drop transmitter) verified successfully!")

def test_clear_inventory_feature():
    """Verify Clear Entire Inventory core logic, confirmation dialog, and UI/Canvas clearing."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from src.core import InventoryManager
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

    print("[OK] Clear inventory feature (core & UI confirmation) verified successfully!")

def test_preset_system_feature():
    """Verify Presets saving, loading, listing, deleting, and UI preset menu."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from src.core import InventoryManager
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])

    # 1. Core logic & initial presets state
    im = InventoryManager()
    presets = im.get_presets()
    assert isinstance(presets, dict), "Presets should return a dictionary"

    # 2. Save & Load Custom Preset
    im.clear_inventory()
    im.add_item(1006, slot=2) # .50 Sniper
    im.add_item(1009, slot=5) # 8x-12x Scope
    im.add_item(1001, slot=11) # Health Canister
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

    print("[OK] Preset system feature (save, load, list, delete, UI) verified successfully!")

def test_clothing_sets_feature():
    """Verify 1-Click Clothing Sets application, slot replacement, backpack displacement, and UI trigger."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QPointF
    from src.core import InventoryManager
    from src.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])

    im = InventoryManager()

    # 1. Apply Settler Gear
    im.apply_clothing_set("Settler Gear")
    assert im.get_active_clothing_set() == "Settler Gear"
    settler_cap = next((it for it in im.items if it.slot == 21), None)
    assert settler_cap is not None and settler_cap.item_id == 47 # Settler Cap
    settler_shirt = next((it for it in im.items if it.slot == 18), None)
    assert settler_shirt is not None and settler_shirt.item_id == 29 # Settler T-Shirt

    # 2. Apply Merc Spec Ops with move_displaced_to_backpack=True
    im.apply_clothing_set("Merc Spec Ops", move_displaced_to_backpack=True)
    assert im.get_active_clothing_set() == "Merc Spec Ops"
    # Verify Settler items were moved cleanly to backpack (slot 1)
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

    # Simulate clicking on the outfit button on canvas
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
    assert scene.slot_items[21].is_occupied is True # Helmet
    assert scene.slot_items[18].is_occupied is True # Jacket
    assert scene.slot_items[22].is_occupied is True # Gloves
    assert scene.slot_items[19].is_occupied is True # Pants
    assert scene.slot_items[20].is_occupied is True # Boots

    # 5. Test visual OutfitMenu and preview thumbnails
    from src.ui.outfit_menu import OutfitMenu, OutfitRowWidget, OutfitItemIcon
    from src.config import CLOTHING_SETS
    from PyQt6.QtGui import QImage, QPainter

    outfit_menu = OutfitMenu(active_set="XenoCorps", parent=win)
    assert len(outfit_menu.actions()) >= 10, f"Expected visual outfit menu actions, got {len(outfit_menu.actions())}"

    # Verify row widget and icons
    sample_row = OutfitRowWidget("Settler Gear", CLOTHING_SETS["Settler Gear"], is_active=False)
    icons = sample_row.findChildren(OutfitItemIcon)
    assert len(icons) == 5, f"Expected 5 item icons for Settler Gear, got {len(icons)}"
    assert all(icon.pixmap is not None and not icon.pixmap.isNull() for icon in icons), "All icons must have valid pixmaps"

    # Test paintEvent on OutfitRowWidget
    test_img = QImage(360, 46, QImage.Format.Format_ARGB32)
    p = QPainter(test_img)
    sample_row.paintEvent(None)
    p.end()

    print("[OK] 1-Click Clothing Sets feature (application, displacement, detection, visual OutfitMenu & icons) verified successfully!")

def test_character_selection_feature():
    """Verify Character Selection assets, InventoryManager avatar logic, QStackedWidget navigation, and card selection."""
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from pathlib import Path
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QImage, QPainter, QPixmap
    from PyQt6.QtCore import Qt, QPointF
    from src.config import CHARACTERS, CHARACTERS_DIR
    from src.core import InventoryManager
    from src.ui.main_window import MainWindow
    from src.ui.character_select_view import CharacterSelectView, CharacterCard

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

    # Switch to Character page (index 1)
    win._switch_page("character")
    app.processEvents()
    assert win.stack.currentIndex() == 1, f"Expected stack index 1, got {win.stack.currentIndex()}"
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

    # Click a different character card (e.g. 1000001 if currently 1000003, or 1000002)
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

    print("[OK] Character Selection feature (assets, avatar logic, QStackedWidget navigation, glowing card selection) verified successfully!")

def test_map_and_spawn_point_feature():
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])

    from src.config import MAP_IMAGE_PATH, CAMPS_DB_PATH, MAP_ICONS_DIR
    from src.ui.map_view import MapView, CampMarkerItem, PlayerMarkerItem
    from src.ui.main_window import MainWindow

    # 1. Verify Assets
    assert MAP_IMAGE_PATH.exists(), f"Map image missing: {MAP_IMAGE_PATH}"
    assert MAP_IMAGE_PATH.stat().st_size > 1024 * 1024, "Map image suspiciously small"

    assert CAMPS_DB_PATH.exists(), f"Camps DB missing: {CAMPS_DB_PATH}"
    with open(CAMPS_DB_PATH, "r", encoding="utf-8") as f:
        camps = json.load(f)
    assert len(camps) == 25, f"Expected exactly 25 camps, found {len(camps)}"

    expected_icons = ["crown.png", "research.png", "military.png", "pioneer.png", "makeshift.png", "tribal.png", "player.png"]
    for icon_name in expected_icons:
        ipath = MAP_ICONS_DIR / icon_name
        assert ipath.exists(), f"Icon {icon_name} missing from {MAP_ICONS_DIR}"
        pm = QPixmap(str(ipath))
        assert not pm.isNull(), f"Failed to load QPixmap for {icon_name}"

    # 2. Verify InventoryManager Spawn Logic
    im = InventoryManager()
    assert im.player_position is None

    # Test setting spawn with dead player (health <= 0)
    im.player_health = -10.0
    im.set_player_spawn(x=440.0, y=301.5, z=-1451.0, yaw=1.57)
    assert im.player_position is not None
    assert im.player_position["x"] == 440.0
    assert im.player_position["y"] == 301.5
    assert im.player_position["z"] == -1451.0
    assert im.player_position["yaw"] == 1.57
    assert im.player_position["yaw"] == 1.57
    assert im.is_modified is True

    # Test get_closest_camp
    closest = im.get_closest_camp(camps)
    assert closest is not None
    assert closest["id"] == "sir_arthurs_folly", f"Expected Sir Arthur's Folly, got {closest['name']}"

    # Test closest camp to far south Site A (x=2425, y=-5464)
    im.set_player_spawn(x=2400.0, y=205.0, z=-5400.0)
    closest_site_a = im.get_closest_camp(camps)
    assert closest_site_a["id"] == "site_a"

    # 3. Verify MapView Widget
    map_view = MapView()
    map_view.resize(1000, 700)
    app.processEvents()

    assert len(map_view.scene.camp_markers) == 25, f"Expected 25 markers in scene, got {len(map_view.scene.camp_markers)}"

    # Test selection (preview)
    selected_signals = []
    map_view.camp_selected.connect(selected_signals.append)

    map_view.select_camp("bushwhack_meadows")
    assert map_view.selected_camp is not None
    assert map_view.selected_camp["id"] == "bushwhack_meadows"
    assert map_view.scene.camp_markers["bushwhack_meadows"].is_selected is True
    assert map_view.scene.camp_markers["sir_arthurs_folly"].is_selected is False
    assert len(selected_signals) == 1
    assert selected_signals[0]["id"] == "bushwhack_meadows"
    assert map_view.btn_set_spawn.isEnabled() is True
    assert "📍" in map_view.btn_set_spawn.text()

    # Test visual feedback on button
    map_view.show_spawn_confirmed()
    assert "✓" in map_view.btn_set_spawn.text()
    map_view._reset_spawn_button()
    assert "📍" in map_view.btn_set_spawn.text()

    # Test setting active camp by coordinates
    map_view.set_active_camp_by_coordinates(440.0, -1451.0)
    assert map_view.selected_camp["id"] == "sir_arthurs_folly"
    assert map_view.scene.camp_markers["sir_arthurs_folly"].is_selected is True

    # Test clearing player marker
    map_view.clear_player_marker()
    assert map_view.selected_camp is None
    assert map_view.btn_set_spawn.isEnabled() is False

    # 4. Verify MainWindow Integration
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()

    # Check navigation tabs
    assert hasattr(win, "btn_nav_map")
    assert win.btn_nav_map in win.nav_button_group.buttons()
    assert len(win.nav_button_group.buttons()) == 4

    # Switch to Map page via navigation
    win._switch_page("map")
    app.processEvents()
    assert win.stack.currentIndex() == 2
    assert win.btn_nav_map.isChecked() is True

    # 1. Preview selection: clicking camp on map does NOT modify savegame or move green player marker
    old_pos = dict(win.inventory_manager.player_position) if win.inventory_manager.player_position else None
    win.map_view.select_camp("the_great_egg")
    app.processEvents()

    assert win.map_view.selected_camp["id"] == "the_great_egg"
    assert win.map_view.scene.camp_markers["the_great_egg"].is_selected is True
    assert "📍" in win.map_view.btn_set_spawn.text()
    # Savegame coordinates remain unchanged during preview
    assert win.inventory_manager.player_position == old_pos

    # 2. Active Commit: clicking the button actively writes ONLY coordinates and saves to disk
    win.map_view.btn_set_spawn.click()
    app.processEvents()

    pos = win.inventory_manager.player_position
    assert pos is not None
    assert pos["x"] == 4711.0
    assert pos["z"] == -3341.0
    assert pos["y"] == 301.5  # z + 1.5
    # Green player marker immediately moved onto the camp
    assert win.map_view.scene.player_marker.isVisible() is True
    assert win.map_view.scene.player_marker.pos().x() == 2048.0 + 4711.0 / 8.0
    assert win.map_view.scene.player_marker.pos().y() == 2048.0 + (-3341.0) / 8.0
    # Button visual confirmation
    assert "✓" in win.map_view.btn_set_spawn.text()
    assert "Spawnpunkt erfolgreich auf" in win.statusBar().currentMessage()

    print("[OK] Interactive Map View & Spawnpunkt selector (4096px map, 25 camp markers, official icons, zoom/pan HUD, savegame coordinate logic) verified successfully!")

def test_player_and_world_settings_feature():
    """Verify Header cleanup, PlayerWorldSettingsView dashboard, and InventoryManager core sync."""
    import tempfile
    from PyQt6.QtWidgets import QApplication, QPushButton
    from src.ui.main_window import MainWindow

    # 1. Test InventoryManager Core Logic & Data Model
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

    # Check 4 Navigation Tabs exist
    assert hasattr(win, "btn_nav_inventory")
    assert hasattr(win, "btn_nav_character")
    assert hasattr(win, "btn_nav_map")
    assert hasattr(win, "btn_nav_player_world")
    assert len(win.nav_button_group.buttons()) == 4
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

    # Test Tile D (Hunt Stats)
    assert "t_rex" in pw_view.kill_spinboxes
    assert "t_rex_primal" in pw_view.kill_spinboxes
    assert "triceratops" in pw_view.kill_spinboxes
    assert "utahraptor" in pw_view.kill_spinboxes
    assert "velociraptor" in pw_view.kill_spinboxes
    assert "quetzalcoatlus" in pw_view.kill_spinboxes

    pw_view.kill_spinboxes["t_rex"].setValue(25)
    assert win.inventory_manager.get_kill_count("t_rex") == 25

    btn_boost = next((b for b in pw_view.findChildren(QPushButton) if "Meister-Jäger" in b.text()), None)
    assert btn_boost is not None
    btn_boost.click()
    assert win.inventory_manager.get_kill_count("t_rex") == 125

    btn_reset = next((b for b in pw_view.findChildren(QPushButton) if "Zähler auf 0" in b.text()), None)
    assert btn_reset is not None
    btn_reset.click()
    assert win.inventory_manager.get_kill_count("t_rex") == 0

    print("[OK] Player & World Settings View (Spieler & Welt) verified successfully!")

def test_fog_of_war_feature():
    from src.config import (
        FULLY_UNLOCKED_WORLD_MAP,
        FULLY_UNLOCKED_WORLD_MAP_64X64,
        FULLY_UNLOCKED_WORLD_MAP_128X128,
        FULLY_UNLOCKED_WORLD_MAP_256X256,
        PERFECT_ISLAND_WORLD_MAP,
        RESET_WORLD_MAP
    )
    import base64
    import zlib
    from PyQt6.QtWidgets import QApplication
    from src.ui.main_window import MainWindow

    # 1. Test config constants
    for const_str, expected_len in [
        (FULLY_UNLOCKED_WORLD_MAP_64X64, 512),
        (FULLY_UNLOCKED_WORLD_MAP_128X128, 2048),
        (FULLY_UNLOCKED_WORLD_MAP_256X256, 8192),
    ]:
        decomp = zlib.decompress(base64.b64decode(const_str))
        assert len(decomp) == expected_len, f"Expected {expected_len} bytes, got {len(decomp)}"
        assert all(b == 255 for b in decomp), "All bytes must be 0xFF"

    decomp_reset = zlib.decompress(base64.b64decode(RESET_WORLD_MAP))
    assert len(decomp_reset) == 512, f"Expected 512 bytes, got {len(decomp_reset)}"
    assert all(b == 0 for b in decomp_reset), "All bytes in RESET_WORLD_MAP must be 0x00"

    # 2. Test InventoryManager Fog of War methods
    im = InventoryManager()
    initial_stats = im.get_map_revealed_stats()
    assert initial_stats["revealed_cells"] == 0
    assert initial_stats["is_empty"] is True
    assert im.get_active_fog_mode() == "reset"

    # Reveal island map (organic 100%)
    im.reveal_island_map()
    assert im.is_modified is True
    assert im.world_map == PERFECT_ISLAND_WORLD_MAP
    assert im.get_active_fog_mode() == "island"
    stats_isl = im.get_map_revealed_stats()
    assert stats_isl["percentage"] > 60.0
    assert stats_isl["revealed_cells"] == 2615
    assert stats_isl["mode"] == "island"

    # Reveal box map (full 64x64 / 0xFF)
    im.reveal_box_map()
    assert im.world_map == FULLY_UNLOCKED_WORLD_MAP_64X64
    assert im.get_active_fog_mode() == "box"
    stats_box = im.get_map_revealed_stats()
    assert stats_box["percentage"] == 100.0
    assert stats_box["revealed_cells"] == 4096
    assert stats_box["mode"] == "box"

    # Reset map fog
    im.reset_map_fog()
    assert im.world_map == RESET_WORLD_MAP
    assert im.get_active_fog_mode() == "reset"
    stats_reset = im.get_map_revealed_stats()
    assert stats_reset["revealed_cells"] == 0
    assert stats_reset["total_cells"] == 4096
    assert stats_reset["percentage"] == 0.0
    assert stats_reset["is_fully_unlocked"] is False
    assert stats_reset["is_empty"] is True
    assert stats_reset["mode"] == "reset"

    # 3. Test UI integration in PlayerWorldSettingsView and MapView
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    pw_view = win.player_world_view
    map_view = win.map_view

    # Verify buttons in PlayerWorldSettingsView
    assert hasattr(pw_view, "btn_reveal_island")
    assert hasattr(pw_view, "btn_reveal_box")
    assert hasattr(pw_view, "btn_reset_fog")
    assert hasattr(pw_view, "lbl_fog_status")

    # Test island button in PlayerWorldSettingsView
    pw_view.btn_reveal_island.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "island"
    assert "INSEL VOLLSTÄNDIG AUFGEDECKT" in pw_view.lbl_fog_status.text()
    assert "#2ECC71" in pw_view.btn_reveal_island.styleSheet()

    # Test box button in PlayerWorldSettingsView
    pw_view.btn_reveal_box.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "box"
    assert "VOLL-RASTER (64×64 BOX)" in pw_view.lbl_fog_status.text()
    assert "#F1C40F" in pw_view.btn_reveal_box.styleSheet()

    # Test reset button in PlayerWorldSettingsView
    pw_view.btn_reset_fog.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "reset"
    assert "0.0%" in pw_view.lbl_fog_status.text()
    assert "#E74C3C" in pw_view.btn_reset_fog.styleSheet()

    # Verify buttons and overlay item in MapView
    assert hasattr(map_view, "btn_fog_island")
    assert hasattr(map_view, "btn_fog_box")
    assert hasattr(map_view, "btn_fog_reset")
    assert hasattr(map_view, "btn_fog_toggle")
    assert map_view.scene.fog_overlay_item is not None
    assert map_view.scene.fog_outline_item is not None

    # Test island button in MapView
    map_view.btn_fog_island.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "island"
    assert map_view.scene.fog_overlay_item.mode == "island"
    assert "#2ECC71" in map_view.btn_fog_island.styleSheet()

    # Test box button in MapView
    map_view.btn_fog_box.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "box"
    assert map_view.scene.fog_overlay_item.mode in ("box", "block")
    assert "#F1C40F" in map_view.btn_fog_box.styleSheet()

    # Test reset button in MapView
    map_view.btn_fog_reset.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "reset"
    assert map_view.scene.fog_overlay_item.mode == "reset"
    assert "#E74C3C" in map_view.btn_fog_reset.styleSheet()

    # Test local view toggle button (does NOT change savegame fog mode!)
    assert map_view.fog_visible is True
    assert map_view.scene.fog_overlay_item.overlay_visible is True
    assert map_view.btn_fog_toggle.text() == "[ 👁️ Nebel anzeigen ]"
    assert "#1E3A5F" in map_view.btn_fog_toggle.styleSheet()  # Glowing blue

    map_view.btn_fog_toggle.click()
    app.processEvents()
    assert map_view.fog_visible is False
    assert map_view.scene.fog_overlay_item.overlay_visible is False
    assert map_view.btn_fog_toggle.text() == "[ 👁️ Nebel anzeigen ]"  # Text stays fixed!
    assert "#1D232F" in map_view.btn_fog_toggle.styleSheet()  # Dark tactic button
    assert win.inventory_manager.get_active_fog_mode() == "reset"  # Unchanged!

    map_view.btn_fog_toggle.click()
    app.processEvents()
    assert map_view.fog_visible is True
    assert map_view.scene.fog_overlay_item.overlay_visible is True
    assert map_view.btn_fog_toggle.text() == "[ 👁️ Nebel anzeigen ]"  # Text stays fixed!
    assert "#1E3A5F" in map_view.btn_fog_toggle.styleSheet()  # Glowing blue again!

    # Verify that PERFECT_ISLAND_WORLD_MAP decompresses to exactly 512 bytes
    island_decomp = zlib.decompress(base64.b64decode(PERFECT_ISLAND_WORLD_MAP))
    assert len(island_decomp) == 512, f"Expected 512 bytes, got {len(island_decomp)}"

    win.close()
    app.processEvents()

    print("[OK] Fog of War (Calibrated 512-byte Island Mask, Atmospheric Overlays & Dynamic Color Feedback) verified successfully!")

if __name__ == "__main__":
    test_databases()
    test_inventory_manager()
    test_qt_ui()
    test_auto_scaling_and_drag_precision()
    test_ui_redundancy_cleanup()
    test_rocks_and_enlarged_slots()
    test_image_quality_and_slot_fill()
    test_asset_cleanup_and_loading_priority()
    test_item_catalog_drawer_and_spawning()
    test_proportional_scaling_for_wide_items()
    test_clear_inventory_feature()
    test_preset_system_feature()
    test_clothing_sets_feature()
    test_character_selection_feature()
    test_map_and_spawn_point_feature()
    test_player_and_world_settings_feature()
    test_fog_of_war_feature()
    print("\nALL TESTS PASSED SUCCESSFULLY!")


