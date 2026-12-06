"""
QGraphicsScene managing the native tactical dark canvas, containers, slots, and drag-and-drop.
"""
from typing import Dict, List, Optional, Tuple
from PyQt6.QtCore import QPointF, QRectF, QSettings, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QCheckBox, QGraphicsScene, QMessageBox

from ..config import CANVAS_HEIGHT, CANVAS_WIDTH, IMAGES_DIR, SLOT_PLACEHOLDERS_DIR
from ..core.inventory_manager import InventoryManager
from ..core.item import InventoryItem
from .backpack_layout import calculate_backpack_placements, calculate_scrollbar_thumb
from .canvas_renderer import draw_backpack_panel, draw_equipment_panel, draw_ground_panel
from .draggable_item import DraggableItem
from .slot_graphics_item import SlotGraphicsItem

_DOLL_PIXMAP: Optional[QPixmap] = None
_DOLL_PIXMAPS: Dict[str, QPixmap] = {}
_GROUND_PIXMAP: Optional[QPixmap] = None


def _get_doll_pixmap(gender_or_id: Optional[object] = None) -> Optional[QPixmap]:
    global _DOLL_PIXMAP, _DOLL_PIXMAPS
    target_gender = "female"
    if isinstance(gender_or_id, int):
        target_gender = "male" if gender_or_id in (1000000, 1000001) else "female"
    elif isinstance(gender_or_id, str) and gender_or_id.lower() in ("male", "m"):
        target_gender = "male"

    if target_gender not in _DOLL_PIXMAPS or _DOLL_PIXMAPS[target_gender].isNull():
        filename = "doll_male.png" if target_gender == "male" else "doll_female.png"
        for folder in (IMAGES_DIR, SLOT_PLACEHOLDERS_DIR):
            p = folder / filename
            if p.exists():
                pix = QPixmap(str(p))
                if not pix.isNull():
                    _DOLL_PIXMAPS[target_gender] = pix
                    break

    res = _DOLL_PIXMAPS.get(target_gender)
    if target_gender == "female":
        _DOLL_PIXMAP = res
    return res


def _get_ground_pixmap() -> Optional[QPixmap]:
    global _GROUND_PIXMAP
    if _GROUND_PIXMAP is None:
        p = SLOT_PLACEHOLDERS_DIR / "placeholder_ground.png"
        if p.exists():
            _GROUND_PIXMAP = QPixmap(str(p))
    return _GROUND_PIXMAP


class CanvasScene(QGraphicsScene):
    """Interactive scene for equipment and clothing slots, backpack, and drag-and-drop."""

    tab_changed = pyqtSignal(str)
    item_moved = pyqtSignal(str, int)
    item_deleted = pyqtSignal(str)
    status_message = pyqtSignal(str)
    request_outfit_menu = pyqtSignal(QPointF)

    def __init__(self, inventory_manager: InventoryManager, parent=None):
        super().__init__(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT, parent)
        self.inventory_manager = inventory_manager
        self.active_tab: str = "equipment"

        # Panels
        self.panel_ground_rect = QRectF(20, 20, 260, 640)
        self.drop_ground_rect = QRectF(35, 75, 230, 565)
        self.panel_equip_rect = QRectF(300, 20, 760, 330)
        self.panel_backpack_rect = QRectF(300, 365, 760, 295)

        # Tab buttons
        self.tab_btn_equip = QRectF(845, 27, 100, 25)
        self.tab_btn_cloth = QRectF(950, 27, 96, 25)
        self.btn_outfit_rect = QRectF(324, 66, 122, 24)

        # Slots & draggable items
        self.slot_items: Dict[int, SlotGraphicsItem] = {}
        self.item_graphics: Dict[str, DraggableItem] = {}

        # Backpack scrolling & filter
        self.backpack_scroll_y: float = 0.0
        self.backpack_max_scroll_y: float = 0.0
        self.backpack_category_filter: str = "all"
        self.backpack_items_list: List[InventoryItem] = []
        self.backpack_placements: List[Tuple[InventoryItem, int, int, int]] = []

        self.filter_rects = {
            "all": QRectF(395, 375, 40, 20),
            "weapon": QRectF(440, 375, 54, 20),
            "ammo": QRectF(499, 375, 60, 20),
            "scope": QRectF(564, 375, 54, 20),
            "clothing": QRectF(623, 375, 60, 20),
            "equipment": QRectF(688, 375, 50, 20)
        }

        self.backpack_viewport_rect = QRectF(314, 408, 718, 242)
        self.scrollbar_track_rect = QRectF(1036, 410, 8, 238)
        self.scrollbar_thumb_rect = QRectF(1036, 410, 8, 40)
        self.is_dragging_scrollbar: bool = False
        self.scrollbar_drag_offset_y: float = 0.0

        # Drag state
        self.current_dragged_item: Optional[DraggableItem] = None
        self.hovered_slot: Optional[SlotGraphicsItem] = None
        self.hovered_ground: bool = False

        self._build_slots()
        self.switch_tab("equipment")

    def _build_slots(self):
        for slot_def in self.inventory_manager.db.get_all_slots():
            slot_id = int(slot_def["id"])
            item = SlotGraphicsItem(slot_def)
            self.addItem(item)
            self.slot_items[slot_id] = item

    def switch_tab(self, tab: str):
        if tab not in ("equipment", "clothing"):
            return
        self.active_tab = tab

        for slot_id, slot_item in self.slot_items.items():
            slot_tab = slot_item.slot_def.get("tab")
            slot_item.setVisible(slot_tab == tab or slot_tab == "both")

        for it in self.inventory_manager.items:
            drag_item = self.item_graphics.get(it.guid)
            if drag_item and it.slot != 1:
                slot_item = self.slot_items.get(it.slot)
                if slot_item:
                    slot_tab = slot_item.slot_def.get("tab")
                    drag_item.setVisible(slot_tab == tab or slot_tab == "both")

        self.tab_changed.emit(tab)
        self.update()

    def drawBackground(self, painter: QPainter, rect: QRectF):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.fillRect(rect, QColor("#101317"))

        draw_ground_panel(
            painter,
            self.panel_ground_rect,
            self.drop_ground_rect,
            self.hovered_ground,
            _get_ground_pixmap()
        )

        gender = getattr(self.inventory_manager, "avatar_gender", "female")
        doll_pix = _get_doll_pixmap(gender)

        draw_equipment_panel(
            painter,
            self.panel_equip_rect,
            self.active_tab,
            self.tab_btn_equip,
            self.tab_btn_cloth,
            self.btn_outfit_rect,
            doll_pix,
            self.inventory_manager.get_active_clothing_set(),
            gender=gender
        )

        total_items = len([it for it in self.inventory_manager.items if it.slot == 1])
        total_filtered = len(self._filter_backpack_items([it for it in self.inventory_manager.items if it.slot == 1]))

        draw_backpack_panel(
            painter,
            self.panel_backpack_rect,
            self.backpack_category_filter,
            self.filter_rects,
            self.backpack_viewport_rect,
            self.scrollbar_track_rect,
            self.scrollbar_thumb_rect,
            self.backpack_max_scroll_y,
            self.is_dragging_scrollbar,
            self.backpack_scroll_y,
            self.backpack_placements,
            total_items,
            total_filtered
        )

    def _update_scrollbar_thumb(self):
        max_row = max((row for _, row, _, _ in self.backpack_placements), default=-1) + 1
        display_rows = max(3, max_row)
        self.scrollbar_thumb_rect = calculate_scrollbar_thumb(
            self.scrollbar_track_rect,
            display_rows,
            self.backpack_viewport_rect.height(),
            self.backpack_scroll_y,
            self.backpack_max_scroll_y
        )

    def _filter_backpack_items(self, backpack_items: List[InventoryItem]) -> List[InventoryItem]:
        """Filter backpack items according to the active category chip."""
        clothing_cats = {"shirt", "pants", "boots", "hat", "gloves", "glasses"}
        tool_cats = {"equipment", "consumable", "caller"}
        if self.backpack_category_filter == "clothing":
            return [it for it in backpack_items if it.category in clothing_cats]
        if self.backpack_category_filter == "equipment":
            return [it for it in backpack_items if it.category in tool_cats]
        if self.backpack_category_filter != "all":
            return [it for it in backpack_items if it.category == self.backpack_category_filter]
        return backpack_items

    def _layout_backpack(self, backpack_items: List[InventoryItem]):
        filtered = self._filter_backpack_items(backpack_items)

        self.backpack_items_list = filtered

        tile_w, tile_h = 66, 64
        gap_x, gap_y = 5, 6
        start_x, start_y = 320, 414
        cols = 10

        placements = calculate_backpack_placements(filtered, cols=cols)
        self.backpack_placements = placements

        max_row = max((row for _, row, _, _ in placements), default=-1) + 1
        display_rows = max(3, max_row)
        content_h = display_rows * (tile_h + gap_y)
        viewport_h = self.backpack_viewport_rect.height()

        self.backpack_max_scroll_y = max(0.0, float(content_h - viewport_h + 10))
        self.backpack_scroll_y = max(0.0, min(self.backpack_scroll_y, self.backpack_max_scroll_y))
        self._update_scrollbar_thumb()

        vp_top = self.backpack_viewport_rect.top()
        vp_bottom = self.backpack_viewport_rect.bottom()

        for it, row, col, span in placements:
            item_w = (2 * tile_w + gap_x) if span == 2 else tile_w
            item_h = tile_h
            x = start_x + col * (tile_w + gap_x)
            y = start_y + row * (tile_h + gap_y) - self.backpack_scroll_y

            drag_item = DraggableItem(it, item_w, item_h)
            drag_item.setPos(x, y)
            drag_item.setVisible(not (y + item_h < vp_top or y > vp_bottom))

            self.addItem(drag_item)
            self.item_graphics[it.guid] = drag_item

    def _update_backpack_positions(self):
        self._update_scrollbar_thumb()
        tile_w, tile_h = 66, 64
        gap_x, gap_y = 5, 6
        start_x, start_y = 320, 414

        vp_top = self.backpack_viewport_rect.top()
        vp_bottom = self.backpack_viewport_rect.bottom()

        for it, row, col, span in self.backpack_placements:
            drag_item = self.item_graphics.get(it.guid)
            if not drag_item or drag_item.is_dragging:
                continue

            item_w = (2 * tile_w + gap_x) if span == 2 else tile_w
            item_h = tile_h
            x = start_x + col * (tile_w + gap_x)
            y = start_y + row * (tile_h + gap_y) - self.backpack_scroll_y

            drag_item.setPos(x, y)
            drag_item.setVisible(not (y + item_h < vp_top or y > vp_bottom))

        self.update()

    def handle_wheel_scroll(self, scene_pos: QPointF, delta_y: int) -> bool:
        if not self.panel_backpack_rect.contains(scene_pos):
            return False
        if self.backpack_max_scroll_y <= 0:
            return True

        scroll_step = 35.0 if abs(delta_y) <= 120 else 70.0
        new_scroll = self.backpack_scroll_y - scroll_step if delta_y > 0 else self.backpack_scroll_y + scroll_step
        self.backpack_scroll_y = max(0.0, min(new_scroll, self.backpack_max_scroll_y))
        self._update_backpack_positions()
        return True

    @property
    def backpack_page(self) -> int:
        return 0

    @backpack_page.setter
    def backpack_page(self, val: int):
        pass

    def refresh_items(self):
        for it in self.item_graphics.values():
            self.removeItem(it)
        self.item_graphics.clear()

        for slot in self.slot_items.values():
            slot.set_occupied(False)

        equipment_items = []
        backpack_items = []

        for it in self.inventory_manager.items:
            if it.slot == 1:
                backpack_items.append(it)
            else:
                equipment_items.append(it)

        for it in equipment_items:
            slot_item = self.slot_items.get(it.slot)
            if not slot_item:
                backpack_items.append(it)
                continue

            slot_item.set_occupied(True)
            rect = slot_item.rect()
            w = rect.width() - 4
            h = rect.height() - 4
            drag_item = DraggableItem(it, w, h)
            drag_item.setPos(rect.x() + 2, rect.y() + 2)

            slot_tab = slot_item.slot_def.get("tab")
            drag_item.setVisible(slot_tab == self.active_tab or slot_tab == "both")

            self.addItem(drag_item)
            self.item_graphics[it.guid] = drag_item

        self._layout_backpack(backpack_items)
        self.update()

    def update_doll(self):
        """Trigger repaint to update the doll silhouette when avatar changes."""
        self.update()

    def mousePressEvent(self, event):
        pos = event.scenePos()

        if self.tab_btn_equip.contains(pos):
            self.switch_tab("equipment")
            return
        if self.tab_btn_cloth.contains(pos):
            self.switch_tab("clothing")
            return

        if self.active_tab == "clothing" and self.btn_outfit_rect.contains(pos):
            self.request_outfit_menu.emit(pos)
            return

        for key, r in self.filter_rects.items():
            if r.contains(pos):
                if self.backpack_category_filter != key:
                    self.backpack_category_filter = key
                    self.backpack_scroll_y = 0.0
                    self.refresh_items()
                return

        if self.scrollbar_track_rect.contains(pos):
            if self.scrollbar_thumb_rect.contains(pos):
                self.is_dragging_scrollbar = True
                self.scrollbar_drag_offset_y = pos.y() - self.scrollbar_thumb_rect.y()
            else:
                track_h = self.scrollbar_track_rect.height()
                thumb_h = self.scrollbar_thumb_rect.height()
                avail_track = max(1.0, track_h - thumb_h)
                click_offset = pos.y() - self.scrollbar_track_rect.y() - (thumb_h / 2.0)
                click_ratio = max(0.0, min(1.0, click_offset / avail_track))
                self.backpack_scroll_y = click_ratio * self.backpack_max_scroll_y
                self._update_backpack_positions()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_dragging_scrollbar and self.backpack_max_scroll_y > 0:
            track_h = self.scrollbar_track_rect.height()
            thumb_h = self.scrollbar_thumb_rect.height()
            avail_track = max(1.0, track_h - thumb_h)
            new_thumb_y = event.scenePos().y() - self.scrollbar_drag_offset_y
            offset = new_thumb_y - self.scrollbar_track_rect.y()
            ratio = max(0.0, min(1.0, offset / avail_track))
            self.backpack_scroll_y = ratio * self.backpack_max_scroll_y
            self._update_backpack_positions()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.is_dragging_scrollbar:
            self.is_dragging_scrollbar = False
            self.update()
            return

        super().mouseReleaseEvent(event)

    def on_item_drag_start(self, item: DraggableItem):
        self.current_dragged_item = item
        self.status_message.emit(f"Ziehe Item: {item.inv_item.display_name} (Erlaubte Slots: {item.inv_item.allowed_slots})")

    def on_item_dragging(self, item: DraggableItem, mouse_pos: Optional[QPointF] = None):
        if mouse_pos is None:
            mouse_pos = item.scenePos() + item.drag_offset

        center = item.scenePos() + QPointF(item.width / 2.0, item.height / 2.0)

        # Test intersection with equipment slots
        target_slot: Optional[SlotGraphicsItem] = None
        for slot_item in self.slot_items.values():
            if not slot_item.isVisible() or slot_item.slot_id == 1:
                continue
            s_rect = slot_item.sceneBoundingRect()
            if s_rect.contains(mouse_pos) or s_rect.contains(center):
                target_slot = slot_item
                break

        # If not over a specific slot, test if over backpack panel
        if not target_slot and (self.panel_backpack_rect.contains(mouse_pos) or self.panel_backpack_rect.contains(center)):
            target_slot = self.slot_items.get(1)

        # Update slot highlight
        if self.hovered_slot and self.hovered_slot != target_slot:
            self.hovered_slot.set_drop_highlight(False, active=False)

        if target_slot:
            is_valid = item.inv_item.is_slot_allowed(target_slot.slot_id)
            target_slot.set_drop_highlight(is_valid, active=True)
            self.hovered_slot = target_slot
        else:
            self.hovered_slot = None

        # Check Ground area
        is_ground = (
            self.drop_ground_rect.contains(mouse_pos) or
            self.panel_ground_rect.contains(mouse_pos) or
            self.drop_ground_rect.contains(center)
        )
        if is_ground != self.hovered_ground:
            self.hovered_ground = is_ground
            self.update()

    def on_item_drag_end(self, item: DraggableItem, mouse_pos: Optional[QPointF] = None):
        # Clear highlights
        if self.hovered_slot:
            self.hovered_slot.set_drop_highlight(False, active=False)
            target_slot = self.hovered_slot
            self.hovered_slot = None
        else:
            target_slot = None

        if mouse_pos is None:
            mouse_pos = item.scenePos() + item.drag_offset

        center = item.scenePos() + QPointF(item.width / 2.0, item.height / 2.0)

        # Determine target slot based on mouse_pos (primary) and center (secondary)
        if not target_slot:
            if self.panel_backpack_rect.contains(mouse_pos):
                target_slot = self.slot_items.get(1)
            else:
                for s_id, slot_item in self.slot_items.items():
                    if not slot_item.isVisible() or s_id == 1:
                        continue
                    if slot_item.sceneBoundingRect().contains(mouse_pos):
                        target_slot = slot_item
                        break

                if not target_slot and not self.panel_backpack_rect.contains(center):
                    for s_id, slot_item in self.slot_items.items():
                        if not slot_item.isVisible() or s_id == 1:
                            continue
                        if slot_item.sceneBoundingRect().contains(center):
                            target_slot = slot_item
                            break

        # 1. Ground Area Check (Delete)
        if self.hovered_ground or self.drop_ground_rect.contains(mouse_pos) or self.panel_ground_rect.contains(mouse_pos):
            self.hovered_ground = False
            self.update()
            self.prompt_delete_item(item.inv_item.guid)
            return

        # 2. Specific Equipment Slot Check (Slots 2..24)
        if target_slot and target_slot.slot_id != 1:
            if item.inv_item.is_slot_allowed(target_slot.slot_id):
                success = self.inventory_manager.move_item_to_slot(item.inv_item.guid, target_slot.slot_id)
                if success:
                    self.status_message.emit(
                        f"✓ '{item.inv_item.display_name}' in Slot {target_slot.slot_id} ({target_slot.name_de}) ausgerüstet."
                    )
                    self.item_moved.emit(item.inv_item.guid, target_slot.slot_id)
                    self.refresh_items()
                    return
            else:
                self.status_message.emit(f"Slot {target_slot.slot_id} ({target_slot.name_de}) erlaubt kein '{item.inv_item.display_name}'.")
                item.setPos(item.drag_start_pos)
                self.refresh_items()
                return

        # 3. Backpack Panel Check (Slot 1)
        if (target_slot and target_slot.slot_id == 1) or self.panel_backpack_rect.contains(mouse_pos) or self.panel_backpack_rect.contains(center):
            if item.inv_item.slot != 1:
                self.move_item_to_slot(item.inv_item.guid, 1)
                self.status_message.emit(f"✓ '{item.inv_item.display_name}' in Rucksack (Slot 1) abgelegt.")
            self.refresh_items()
            return

        # 4. Dropped outside: snap back
        self.status_message.emit(f"Drop abgebrochen für '{item.inv_item.display_name}'.")
        item.setPos(item.drag_start_pos)
        self.refresh_items()

    def move_item_to_slot(self, guid: str, slot_id: int):
        success = self.inventory_manager.move_item_to_slot(guid, slot_id)
        if success:
            self.item_moved.emit(guid, slot_id)
            self.refresh_items()

    def _should_skip_delete_confirmation(self) -> bool:
        settings = QSettings("PrimalTools", "theHunter: Primal Inventory Editor")
        return bool(settings.value("ui/skip_delete_confirmation", False, type=bool))

    def _set_skip_delete_confirmation(self, skip: bool) -> None:
        settings = QSettings("PrimalTools", "theHunter: Primal Inventory Editor")
        settings.setValue("ui/skip_delete_confirmation", bool(skip))

    def _perform_delete_item(self, guid: str, item: InventoryItem) -> None:
        self.inventory_manager.remove_item(guid)
        self.item_deleted.emit(guid)
        self.status_message.emit(f"Item '{item.display_name}' entfernt.")
        self.refresh_items()

    def prompt_delete_item(self, guid: str):
        item = self.inventory_manager.get_item_by_guid(guid)
        if not item:
            return

        if self._should_skip_delete_confirmation():
            self._perform_delete_item(guid, item)
            return

        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setWindowTitle("Item auf Boden ablegen?")
        msg.setText(
            f"Möchtest du '{item.display_name}' wirklich auf den Boden legen (aus dem Inventar löschen)?"
        )
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg.setDefaultButton(QMessageBox.StandardButton.No)
        cb = QCheckBox("Dieses Fenster nicht mehr anzeigen")
        msg.setCheckBox(cb)
        res = msg.exec()

        if res == QMessageBox.StandardButton.Yes:
            if cb.isChecked():
                self._set_skip_delete_confirmation(True)
            self._perform_delete_item(guid, item)
        else:
            self.refresh_items()

    def on_external_item_drag_move(self, item_id: int, scene_pos: QPointF):
        """Handle external drag over canvas: highlight slots green if allowed, red if disallowed."""
        target_slot: Optional[SlotGraphicsItem] = None

        # 1. Check visible equipment slots
        for s_id, slot_item in self.slot_items.items():
            if not slot_item.isVisible() or s_id == 1:
                continue
            if slot_item.sceneBoundingRect().contains(scene_pos):
                target_slot = slot_item
                break

        # 2. Check backpack panel
        if not target_slot and self.panel_backpack_rect.contains(scene_pos):
            target_slot = self.slot_items.get(1)

        # Update highlights
        if self.hovered_slot and self.hovered_slot != target_slot:
            self.hovered_slot.set_drop_highlight(False, active=False)

        if target_slot:
            if target_slot.slot_id == 1:
                target_slot.set_drop_highlight(True, active=True)
                self.hovered_slot = target_slot
            else:
                info = self.inventory_manager.db.get_item_info(item_id)
                allowed = info.get("allowed_slots", []) if info else []
                is_valid = target_slot.slot_id in allowed
                target_slot.set_drop_highlight(is_valid, active=True)
                self.hovered_slot = target_slot
        else:
            self.hovered_slot = None

    def on_external_item_drag_leave(self):
        """Reset slot drop highlights when drag leaves the viewport."""
        if self.hovered_slot:
            self.hovered_slot.set_drop_highlight(False, active=False)
            self.hovered_slot = None

    def on_external_item_drop(self, item_id: int, scene_pos: QPointF):
        """Spawn a new instance of item_id at the drop target (slot or backpack)."""
        if self.hovered_slot:
            self.hovered_slot.set_drop_highlight(False, active=False)
            target_slot = self.hovered_slot
            self.hovered_slot = None
        else:
            target_slot = None

        if not target_slot:
            for s_id, slot_item in self.slot_items.items():
                if not slot_item.isVisible() or s_id == 1:
                    continue
                if slot_item.sceneBoundingRect().contains(scene_pos):
                    target_slot = slot_item
                    break
            if not target_slot and self.panel_backpack_rect.contains(scene_pos):
                target_slot = self.slot_items.get(1)

        if target_slot:
            if target_slot.slot_id != 1:
                info = self.inventory_manager.db.get_item_info(item_id)
                allowed = info.get("allowed_slots", []) if info else []
                if target_slot.slot_id in allowed:
                    # Displace any existing occupants of target_slot to backpack (Slot 1)
                    existing = self.inventory_manager.get_items_in_slot(target_slot.slot_id)
                    for occ in existing:
                        occ.slot = 1
                    new_item = self.inventory_manager.add_item(item_id, slot=target_slot.slot_id)
                    self.refresh_items()
                    self.status_message.emit(
                        f"✓ '{new_item.display_name}' in Slot {target_slot.slot_id} ({target_slot.name_de}) gespawnt."
                    )
                    return
                else:
                    self.status_message.emit(
                        f"Slot {target_slot.slot_id} ({target_slot.name_de}) erlaubt dieses Item nicht."
                    )
                    return
            else:
                new_item = self.inventory_manager.add_item(item_id, slot=1)
                self.refresh_items()
                self.status_message.emit(f"✓ '{new_item.display_name}' in Rucksack gespawnt.")
                return

        # Dropped in void / empty area: cancelled without change
        self.status_message.emit("Spawnen abgebrochen (kein gültiger Slot unter dem Zeiger).")

    def spawn_item_auto(self, item_id: int):
        """Quick-spawn from catalog double-click: equips in first free allowed equipment slot or backpack."""
        info = self.inventory_manager.db.get_item_info(item_id)
        allowed_slots = info.get("allowed_slots", [1]) if info else [1]
        target_slot_id = 1

        equipment_slots = [s for s in allowed_slots if s > 1 and s in self.slot_items]
        for s_id in equipment_slots:
            slot_item = self.slot_items.get(s_id)
            if slot_item and slot_item.isVisible():
                occupants = self.inventory_manager.get_items_in_slot(s_id)
                if not occupants:
                    target_slot_id = s_id
                    break

        new_item = self.inventory_manager.add_item(item_id, slot=target_slot_id)
        self.refresh_items()
        slot_name = "Rucksack" if target_slot_id == 1 else f"Slot {target_slot_id} ({self.slot_items[target_slot_id].name_de})"
        self.status_message.emit(f"✓ '{new_item.display_name}' in {slot_name} gespawnt.")

    # Aliases
    start_item_drag = on_item_drag_start
    update_item_drag = on_item_dragging
    end_item_drag = on_item_drag_end
