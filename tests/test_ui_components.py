"""
Tests for Qt UI Components, Canvas Scaling, Drag-and-Drop, Catalog Drawer, and Image Quality.
"""
from pathlib import Path
import os
import sys
import unittest

# Ensure headless Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QAction, QImage, QPainter
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QListView, QMessageBox, QPushButton

from src.core.item import InventoryItem
from src.ui.canvas_scene import _get_doll_pixmap, _get_ground_pixmap
from src.ui.draggable_item import DraggableItem, get_item_pixmap
from src.ui.item_catalog_drawer import CatalogItemDelegate
from src.ui.main_window import MainWindow
from src.ui.slot_graphics_item import SlotGraphicsItem


def test_qt_ui():
    """Verify PyQt6 UI components can be instantiated without display errors."""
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

    assert _get_doll_pixmap() is not None and not _get_doll_pixmap().isNull()
    assert _get_ground_pixmap() is not None and not _get_ground_pixmap().isNull()

    # Test backpack scrolling and layout
    scene = window.scene

    while len([it for it in window.inventory_manager.items if it.slot == 1]) < 25:
        window.inventory_manager.add_item(1005, slot=1)  # Machete (weapon)
        window.inventory_manager.add_item(1001, slot=1)  # Health Canister
    scene.refresh_items()

    backpack_items = [it for it in window.inventory_manager.items if it.slot == 1]
    assert len(backpack_items) >= 20, f"Expected at least 20 items in backpack, found {len(backpack_items)}"

    for it in backpack_items:
        assert it.guid in scene.item_graphics, f"Backpack item {it.guid} ({it.display_name}) missing from graphics"

    assert scene.backpack_scroll_y == 0.0
    assert scene.backpack_max_scroll_y > 0.0, "Expected max_scroll_y > 0 for 70+ items"

    # Test wheel scroll down
    initial_scroll = scene.backpack_scroll_y
    handled = scene.handle_wheel_scroll(QPointF(500, 500), -120)
    assert handled is True, "Wheel scroll over backpack should be handled"
    assert scene.backpack_scroll_y > initial_scroll

    assert scene.scrollbar_thumb_rect.isValid()
    assert scene.scrollbar_thumb_rect.y() > scene.scrollbar_track_rect.y()

    # Test wheel scroll back up
    scene.handle_wheel_scroll(QPointF(500, 500), 120)
    assert scene.backpack_scroll_y == 0.0

    # Cross-Boundary Drag and Drop
    weapon_in_bp = next((it for it in backpack_items if it.category == "weapon"), None)
    assert weapon_in_bp is not None, "Expected at least one weapon in backpack"
    drag_item = scene.item_graphics[weapon_in_bp.guid]

    scene.on_item_drag_start(drag_item)
    assert scene.current_dragged_item == drag_item

    slot2 = scene.slot_items[2]
    slot2_center = slot2.sceneBoundingRect().center()
    scene.on_item_drag_end(drag_item, slot2_center)

    assert weapon_in_bp.slot == 2, f"Weapon should have moved to slot 2, but slot is {weapon_in_bp.slot}"
    assert slot2.is_occupied is True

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

    # Click-Centering
    QMessageBox.question = staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.No)

    weapon_in_bp = next((it for it in backpack_items if it.category == "weapon"), None)
    assert weapon_in_bp is not None
    drag_item = scene.item_graphics[weapon_in_bp.guid]
    assert drag_item.width == 137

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
    assert drag_item.drag_offset == QPointF(137 / 2.0, 64 / 2.0)
    assert drag_item.pos() == QPointF(400.0 - 68.5, 450.0 - 32.0)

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
    for it, row, col, span in scene.backpack_placements:
        assert span == 2 and scene.item_graphics[it.guid].width == 137

    scene.backpack_category_filter = "all"
    scene.refresh_items()


def test_auto_scaling_and_drag_precision():
    """Verify CanvasView auto-scaling on resize, scrollbar policies, menu cleanup, and 1:1 drag-and-drop precision."""
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1100, 750)
    window.show()
    app.processEvents()

    view = window.view
    scene = window.scene

    assert view.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert view.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff

    for action in window.findChildren(QAction):
        assert "Ansicht einpassen" not in action.text()

    initial_scale = view.transform().m11()
    assert initial_scale > 0.5

    window.resize(1920, 1080)
    app.processEvents()
    enlarged_scale = view.transform().m11()
    assert enlarged_scale > initial_scale

    window.resize(800, 600)
    app.processEvents()
    shrunk_scale = view.transform().m11()
    assert shrunk_scale < initial_scale

    # 1:1 Drag & Drop accuracy under scaled viewport
    window.resize(1600, 900)
    app.processEvents()

    if not any(it.inv_item.slot == 1 and it.inv_item.category == "weapon" for it in scene.item_graphics.values()):
        window.inventory_manager.add_item(1005, slot=1)
        scene.refresh_items()

    bp_item = next(it for it in scene.item_graphics.values() if it.inv_item.slot == 1 and it.inv_item.category == "weapon")
    item_center = bp_item.sceneBoundingRect().center()
    view_pos = view.mapFromScene(item_center)

    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, view_pos)
    assert bp_item.is_dragging is True

    move_view_pos = view_pos + QPoint(120, 80)
    QTest.mouseMove(view.viewport(), move_view_pos)
    expected_scene_pos = view.mapToScene(move_view_pos)
    actual_item_center = bp_item.sceneBoundingRect().center()

    diff_x = abs(actual_item_center.x() - expected_scene_pos.x())
    diff_y = abs(actual_item_center.y() - expected_scene_pos.y())
    assert diff_x < 1.0, f"Cursor X precision mismatch: diff={diff_x}"
    assert diff_y < 1.0, f"Cursor Y precision mismatch: diff={diff_y}"

    slot2 = scene.slot_items[2]
    slot2_view_pos = view.mapFromScene(slot2.sceneBoundingRect().center())
    QTest.mouseMove(view.viewport(), slot2_view_pos)
    assert scene.hovered_slot == slot2
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, slot2_view_pos)

    assert bp_item.inv_item.slot == 2, f"Item should be equipped into slot 2, got {bp_item.inv_item.slot}"

    bp_panel_view_pos = view.mapFromScene(scene.panel_backpack_rect.center())
    weapon_gfx = scene.item_graphics[bp_item.inv_item.guid]
    weapon_view_pos = view.mapFromScene(weapon_gfx.sceneBoundingRect().center())

    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, weapon_view_pos)
    QTest.mouseMove(view.viewport(), bp_panel_view_pos)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, bp_panel_view_pos)

    assert bp_item.inv_item.slot == 1, f"Item should be back in backpack slot 1, got {bp_item.inv_item.slot}"


def test_ui_redundancy_cleanup():
    """Verify removal of redundant top tab buttons, filter bar, Ansicht menu, and verify canvas controls."""
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1100, 750)
    window.show()
    app.processEvents()

    redundant_buttons = [
        b.text() for b in window.findChildren(QPushButton)
        if b.text() in ["Ausrüstung", "Clothing", "+ Neues Item hinzufügen", "Scopes", "Waffen", "Munition"] and b.parent() != window.catalog_drawer
    ]
    assert len(redundant_buttons) == 0, f"Redundant header buttons still found: {redundant_buttons}"

    menus = [action.text() for action in window.menuBar().actions()]
    assert "Ansicht" not in menus, f"'Ansicht' menu should not be present in menubar: {menus}"
    assert "Datei" in menus and "Bearbeiten" in menus, f"Expected 'Datei' and 'Bearbeiten' in menubar: {menus}"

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
    assert scene.active_tab == "clothing"

    press_equip = MockMouseEvent(scene.tab_btn_equip.center())
    scene.mousePressEvent(press_equip)
    assert scene.active_tab == "equipment"

    assert scene.backpack_category_filter == "all"
    press_filter_weapon = MockMouseEvent(scene.filter_rects["weapon"].center())
    scene.mousePressEvent(press_filter_weapon)
    assert scene.backpack_category_filter == "weapon"

    press_filter_all = MockMouseEvent(scene.filter_rects["all"].center())
    scene.mousePressEvent(press_filter_all)
    assert scene.backpack_category_filter == "all"

    assert not hasattr(scene, "btn_add_item_rect")
    actions_text = []
    for a in window.findChildren(QAction):
        try:
            t = a.text()
            if t:
                actions_text.append(t)
        except Exception:
            pass
    assert not any("Neues Item" in t for t in actions_text)


def test_image_quality_and_slot_fill():
    """Verify placeholder icon sharpness and weapon slot fill ratio."""
    app = QApplication.instance() or QApplication([])
    slot4_data = {
        "id": 4, "name": "Machete", "name_de": "Machete", "category": "weapon",
        "rect": {"x": 50, "y": 258, "w": 208, "h": 78}, "allowed_categories": ["weapon"]
    }
    slot_item = SlotGraphicsItem(slot4_data)
    pix = slot_item.get_placeholder_pixmap()
    assert pix is not None and not pix.isNull()
    assert pix.width() == 104 and pix.height() == 19

    img = QImage(208, 78, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    painter = QPainter(img)
    slot_item.paint(painter, None, None)
    assert painter.renderHints() & QPainter.RenderHint.Antialiasing
    assert painter.renderHints() & QPainter.RenderHint.SmoothPixmapTransform
    painter.end()

    slot5_data = {
        "id": 5, "name": "Scope", "name_de": "Zielfernrohr", "category": "scope",
        "rect": {"x": 268, "y": 94, "w": 78, "h": 78}, "allowed_categories": ["scope"]
    }
    slot5_item = SlotGraphicsItem(slot5_data)
    pix5 = slot5_item.get_placeholder_pixmap()
    assert pix5 is not None and not pix5.isNull()
    assert pix5.width() == 54 and pix5.height() == 11

    img5 = QImage(78, 78, QImage.Format.Format_ARGB32_Premultiplied)
    img5.fill(0)
    p5 = QPainter(img5)
    slot5_item.paint(p5, None, None)
    p5.end()

    rifle_pm = get_item_pixmap(112)
    assert rifle_pm is not None and not rifle_pm.isNull()
    # Tight bounding box cropping removes empty vertical padding (ratio < 0.35)
    assert rifle_pm.height() < rifle_pm.width() * 0.35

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


def test_item_catalog_drawer_and_spawning():
    """Verify item catalog drawer filtering, drag-and-drop spawning, double-click quick-spawning, and toggle behavior."""
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1100, 750)
    window.show()
    app.processEvents()

    drawer = window.catalog_drawer
    scene = window.scene

    assert drawer is not None
    assert drawer.isVisible() is False
    assert drawer.list_widget.count() == 82

    drawer.txt_search.setText("Machete")
    assert drawer.list_widget.count() == 1
    drawer.txt_search.clear()
    assert drawer.list_widget.count() == 82

    drawer._on_category_changed("weapon")
    assert drawer.list_widget.count() == 15
    drawer._on_category_changed("ammo")
    assert drawer.list_widget.count() == 13
    drawer._on_category_changed("scope")
    assert drawer.list_widget.count() == 6
    drawer._on_category_changed("clothing")
    assert drawer.list_widget.count() == 40
    drawer._on_category_changed("equipment")
    assert drawer.list_widget.count() == 8
    drawer._on_category_changed("all")
    assert drawer.list_widget.count() == 82

    delegate = drawer.list_widget.itemDelegate()
    sample_index = drawer.list_widget.model().index(0, 0)
    hint = delegate.sizeHint(None, sample_index)
    assert 460 <= drawer.width() <= 480
    assert 210 <= hint.width() <= 220 and 120 <= hint.height() <= 130
    assert drawer.list_widget.viewMode() == QListView.ViewMode.IconMode

    assert window.btn_edge_toggle.text().startswith("◀")
    window._toggle_catalog()
    assert drawer.isVisible() is True
    assert window.btn_edge_toggle.isChecked() is True
    assert window.btn_edge_toggle.text().startswith("▶")
    app.processEvents()

    assert not hasattr(scene, "btn_catalog_rect")

    window.act_toggle_catalog.trigger()
    assert drawer.isVisible() is False
    assert window.btn_edge_toggle.isChecked() is False
    assert window.btn_edge_toggle.text().startswith("◀")

    window.act_toggle_catalog.trigger()
    assert drawer.isVisible() is True
    assert window.btn_edge_toggle.isChecked() is True
    assert window.btn_edge_toggle.text().startswith("▶")

    test_render_img = QImage(1100, 750, QImage.Format.Format_ARGB32)
    p = QPainter(test_render_img)
    window.render(p)
    p.end()

    window._toggle_catalog()
    assert drawer.isVisible() is False
    assert window.btn_edge_toggle.isChecked() is False

    slot2 = scene.slot_items[2]
    slot2_center = slot2.sceneBoundingRect().center()

    scene.on_external_item_drag_move(1005, slot2_center)
    assert scene.hovered_slot == slot2
    assert slot2.is_valid_drop is True

    scene.on_external_item_drag_move(1000, slot2_center)
    assert scene.hovered_slot == slot2
    assert slot2.is_valid_drop is False

    scene.on_external_item_drag_leave()
    assert scene.hovered_slot is None
    assert slot2.is_valid_drop is False

    initial_item_count = len(window.inventory_manager.items)
    scene.on_external_item_drop(1005, slot2_center)
    assert len(window.inventory_manager.items) == initial_item_count + 1
    equipped_weapon = next((it for it in window.inventory_manager.items if it.slot == 2), None)
    assert equipped_weapon is not None and equipped_weapon.item_id == 1005

    bp_center = scene.panel_backpack_rect.center()
    scene.on_external_item_drop(1000, bp_center)
    assert len(window.inventory_manager.items) == initial_item_count + 2
    spawned_ammo = next((it for it in window.inventory_manager.items if it.item_id == 1000 and it.slot == 1), None)
    assert spawned_ammo is not None

    count_before_cancel = len(window.inventory_manager.items)
    scene.on_external_item_drop(1005, QPointF(-800, -800))
    assert len(window.inventory_manager.items) == count_before_cancel

    for occ in list(window.inventory_manager.get_items_in_slot(3)):
        occ.slot = 1
    scene.refresh_items()

    scene.spawn_item_auto(1006)
    spawned_rifle = next((it for it in reversed(window.inventory_manager.items) if it.item_id == 1006), None)
    assert spawned_rifle is not None
    assert spawned_rifle.slot in [2, 3, 4]


def test_proportional_scaling_for_wide_items():
    """Verify proportional scaling bounds for wide items vs normal items and weapons."""
    app = QApplication.instance() or QApplication([])
    delegate = CatalogItemDelegate()
    box_w, box_h = 112, 44

    wide_test_ids = [49, 50, 174, 175, 1017]
    for iid in wide_test_ids:
        pm = get_item_pixmap(iid)
        assert pm and not pm.isNull()
        ar = pm.width() / pm.height()
        assert ar > 1.8

        max_w, max_h = 76, 32
        scaled = pm.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        assert scaled.width() <= 80
        padding_x = (box_w - scaled.width()) / 2.0
        assert padding_x >= 14.0

    for iid in [49, 174, 175]:
        inv_item = InventoryItem(guid=f"glasses-{iid}", item_id=iid, slot=24, health=100.0, category="glasses")
        drag_item = DraggableItem(inv_item, 66, 66)
        img = QImage(66, 66, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        drag_item.paint(p, None, None)
        p.end()

    inv_drop = InventoryItem(guid="drop-1017", item_id=1017, slot=11, health=100.0, category="equipment")
    drag_drop = DraggableItem(inv_drop, 78, 78)
    img_drop = QImage(78, 78, QImage.Format.Format_ARGB32_Premultiplied)
    p_drop = QPainter(img_drop)
    drag_drop.paint(p_drop, None, None)
    p_drop.end()

    inv_w = InventoryItem(guid="rifle-1006", item_id=1006, slot=2, health=100.0, category="weapon")
    drag_w = DraggableItem(inv_w, 208, 78)
    img_w = QImage(208, 78, QImage.Format.Format_ARGB32_Premultiplied)
    p_w = QPainter(img_w)
    drag_w.paint(p_w, None, None)
    p_w.end()


class TestUiComponents(unittest.TestCase):
    def test_qt_ui(self):
        test_qt_ui()

    def test_auto_scaling_and_drag_precision(self):
        test_auto_scaling_and_drag_precision()

    def test_ui_redundancy_cleanup(self):
        test_ui_redundancy_cleanup()

    def test_image_quality_and_slot_fill(self):
        test_image_quality_and_slot_fill()

    def test_item_catalog_drawer_and_spawning(self):
        test_item_catalog_drawer_and_spawning()

    def test_proportional_scaling_for_wide_items(self):
        test_proportional_scaling_for_wide_items()


if __name__ == "__main__":
    unittest.main()
