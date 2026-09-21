"""
QGraphicsScene managing the native tactical dark canvas, containers, slots, and drag-and-drop.
"""
from typing import Dict, List, Optional, Tuple
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QMessageBox
)
from ..config import CANVAS_HEIGHT, CANVAS_WIDTH, SLOT_PLACEHOLDERS_DIR
from ..core.inventory_manager import InventoryManager
from ..core.item import InventoryItem
from .draggable_item import DraggableItem
from .slot_graphics_item import SlotGraphicsItem

_DOLL_PIXMAP: Optional[QPixmap] = None
_GROUND_PIXMAP: Optional[QPixmap] = None

def _get_doll_pixmap() -> Optional[QPixmap]:
    global _DOLL_PIXMAP
    if _DOLL_PIXMAP is None:
        p = SLOT_PLACEHOLDERS_DIR / "doll_female.png"
        if p.exists():
            _DOLL_PIXMAP = QPixmap(str(p))
    return _DOLL_PIXMAP

def _get_ground_pixmap() -> Optional[QPixmap]:
    global _GROUND_PIXMAP
    if _GROUND_PIXMAP is None:
        p = SLOT_PLACEHOLDERS_DIR / "placeholder_ground.png"
        if p.exists():
            _GROUND_PIXMAP = QPixmap(str(p))
    return _GROUND_PIXMAP

class CanvasScene(QGraphicsScene):
    # Signals
    tab_changed = pyqtSignal(str)          # 'equipment' or 'clothing'
    item_moved = pyqtSignal(str, int)       # guid, new_slot_id
    item_deleted = pyqtSignal(str)          # guid
    status_message = pyqtSignal(str)
    request_outfit_menu = pyqtSignal(QPointF)

    def __init__(self, inventory_manager: InventoryManager, parent=None):
        super().__init__(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT, parent)
        self.inventory_manager = inventory_manager
        self.active_tab: str = "equipment"

        # Native Layout Rectangles
        self.panel_ground_rect = QRectF(20, 20, 260, 640)
        self.drop_ground_rect = QRectF(35, 75, 230, 565)

        self.panel_equip_rect = QRectF(300, 20, 760, 330)
        self.panel_backpack_rect = QRectF(300, 365, 760, 295)

        # Tab buttons on canvas
        self.tab_btn_equip = QRectF(845, 27, 100, 25)
        self.tab_btn_cloth = QRectF(950, 27, 96, 25)

        # Outfit selection button on Clothing tab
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

        # Filter button rects on backpack header
        self.filter_rects = {
            "all": QRectF(395, 375, 40, 20),
            "weapon": QRectF(440, 375, 54, 20),
            "ammo": QRectF(499, 375, 60, 20),
            "scope": QRectF(564, 375, 54, 20),
            "clothing": QRectF(623, 375, 60, 20),
            "equipment": QRectF(688, 375, 50, 20)
        }

        # Viewport and Scrollbar geometry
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
        """Instantiate SlotGraphicsItems from slot_definitions.json."""
        slots_data = self.inventory_manager.db.get_all_slots()
        for slot in slots_data:
            slot_id = int(slot["id"])
            slot_item = SlotGraphicsItem(slot)
            self.addItem(slot_item)
            self.slot_items[slot_id] = slot_item

    def switch_tab(self, tab: str):
        if tab not in ["equipment", "clothing"]:
            return
        self.active_tab = tab

        # Update slot visibility
        for slot_id, slot_item in self.slot_items.items():
            if slot_item.tab == "both":
                slot_item.setVisible(True)
            elif slot_item.tab == tab:
                slot_item.setVisible(True)
            else:
                slot_item.setVisible(False)

        self.refresh_items()
        self.update()
        self.tab_changed.emit(tab)

    def drawBackground(self, painter: QPainter, rect: QRectF):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 1. Overall Deep Tactical Background covering entire visible view
        full_rect = rect.united(self.sceneRect())
        painter.fillRect(full_rect, QColor(16, 19, 23))

        # Subtle tactical background grid across entire visible view
        painter.setPen(QPen(QColor(24, 28, 35), 1, Qt.PenStyle.DotLine))
        start_x = int(full_rect.left() // 40) * 40
        end_x = int(full_rect.right() + 40)
        start_y = int(full_rect.top() // 40) * 40
        end_y = int(full_rect.bottom() + 40)

        for x in range(start_x, end_x, 40):
            painter.drawLine(x, int(full_rect.top()), x, int(full_rect.bottom()))
        for y in range(start_y, end_y, 40):
            painter.drawLine(int(full_rect.left()), y, int(full_rect.right()), y)

        # 2. Draw Left Panel: "Ground / Wegwerfen"
        self._draw_ground_panel(painter)

        # 3. Draw Right Top Panel: "Ausstattung"
        self._draw_equipment_panel(painter)

        # 4. Draw Right Bottom Panel: "Rucksack"
        self._draw_backpack_panel(painter)

    def _draw_ground_panel(self, painter: QPainter):
        # Panel container
        painter.setBrush(QBrush(QColor(21, 24, 30, 240)))
        painter.setPen(QPen(QColor(37, 43, 53), 1.5))
        painter.drawRoundedRect(self.panel_ground_rect, 6, 6)

        # Panel Header
        painter.setPen(QPen(QColor(200, 210, 225)))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(35, 32, 230, 20), Qt.AlignmentFlag.AlignLeft, "GROUND / WEGWERFEN")

        painter.setPen(QPen(QColor(110, 120, 135)))
        painter.setFont(QFont("Segoe UI", 7))
        painter.drawText(QRectF(35, 52, 230, 16), Qt.AlignmentFlag.AlignLeft, "Items hierher ziehen zum Löschen")

        # Drop Area
        if self.hovered_ground:
            painter.setBrush(QBrush(QColor(231, 76, 60, 45)))
            painter.setPen(QPen(QColor(231, 76, 60, 240), 2.0, Qt.PenStyle.DashLine))
        else:
            painter.setBrush(QBrush(QColor(17, 20, 25, 200)))
            painter.setPen(QPen(QColor(45, 52, 64), 1.5, Qt.PenStyle.DashLine))

        painter.drawRoundedRect(self.drop_ground_rect, 6, 6)

        # Center Drop Area Coordinates
        cx = self.drop_ground_rect.center().x()
        cy = self.drop_ground_rect.center().y()

        # In-game Ground circle-cube icon
        ground_pix = _get_ground_pixmap()
        if ground_pix and not ground_pix.isNull():
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            gw = float(ground_pix.width())
            gh = float(ground_pix.height())
            gx = cx - gw / 2.0
            gy = cy - gh / 2.0 - 25.0
            painter.drawPixmap(int(gx), int(gy), ground_pix)
            painter.restore()

        # Delete Trash Icon outline (shown when dragging over ground to delete)
        if self.hovered_ground:
            painter.setPen(QPen(QColor(231, 76, 60, 220), 2))
            painter.setBrush(QBrush(QColor(231, 76, 60, 40)))
            painter.drawRoundedRect(QRectF(cx - 22, cy - 25, 44, 46), 4, 4)
            painter.drawLine(int(cx - 28), int(cy - 25), int(cx + 28), int(cy - 25))
            painter.drawLine(int(cx - 10), int(cy - 30), int(cx + 10), int(cy - 30))
            painter.drawLine(int(cx - 8), int(cy - 16), int(cx - 8), int(cy + 12))
            painter.drawLine(int(cx), int(cy - 16), int(cx), int(cy + 12))
            painter.drawLine(int(cx + 8), int(cy - 16), int(cx + 8), int(cy + 12))

        # Text prompt
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(231, 76, 60) if self.hovered_ground else QColor(100, 112, 128))
        hint_rect = QRectF(self.drop_ground_rect.x() + 10, cy + 32, self.drop_ground_rect.width() - 20, 40)
        painter.drawText(
            hint_rect,
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            "Item hier ablegen,\num es aus dem Inventar zu entfernen"
        )

    def _draw_equipment_panel(self, painter: QPainter):
        # Panel container
        painter.setBrush(QBrush(QColor(21, 24, 30, 240)))
        painter.setPen(QPen(QColor(37, 43, 53), 1.5))
        painter.drawRoundedRect(self.panel_equip_rect, 6, 6)

        # Panel Title
        painter.setPen(QPen(QColor(200, 210, 225)))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(320, 34, 200, 22), Qt.AlignmentFlag.AlignLeft, "AUSSTATTUNG")

        # In-Canvas Tab Switcher Buttons
        self._draw_tab_button(painter, self.tab_btn_equip, "AUSRÜSTUNG", self.active_tab == "equipment")
        self._draw_tab_button(painter, self.tab_btn_cloth, "KLEIDUNG", self.active_tab == "clothing")

        # Column labels in Equipment Tab
        if self.active_tab == "equipment":
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor(110, 122, 138))
            painter.drawText(QRectF(320, 72, 208, 16), Qt.AlignmentFlag.AlignLeft, "WAFFEN")
            painter.drawText(QRectF(540, 72, 78, 16), Qt.AlignmentFlag.AlignCenter, "MUNITION")
            painter.drawText(QRectF(630, 72, 78, 16), Qt.AlignmentFlag.AlignCenter, "SCOPE")
            painter.drawText(QRectF(732, 72, 166, 16), Qt.AlignmentFlag.AlignLeft, "SCHNELLZUGRIFF / TOOLS")
        else:
            # Center Mannequin Silhouette from game assets
            doll_pix = _get_doll_pixmap()
            if doll_pix and not doll_pix.isNull():
                painter.save()
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                painter.setOpacity(0.55)
                dw = float(doll_pix.width())
                dh = float(doll_pix.height())
                dx = 680.0 - dw / 2.0
                dy = 50.0
                painter.drawPixmap(int(dx), int(dy), doll_pix)
                painter.restore()

            # Authentic In-Game Pointer / Indicator Lines (short, clean ticks)
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            line_pen = QPen(QColor(230, 235, 245, 115), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)
            painter.setPen(line_pen)

            # Slot 24 (Brille / Glasses): Short horizontal indicator towards temple
            painter.drawLine(623, 58, 645, 58)

            # Slot 18 (Oberteil / Shirt): Short diagonal indicator up-right towards waist / elbow
            painter.drawLine(555, 155, 606, 141)

            # Slot 19 (Hose / Pants): Short horizontal indicator towards thigh
            painter.drawLine(585, 257, 630, 257)

            # Slot 21 (Hut / Hat): Short diagonal indicator down-left towards head / hair
            painter.drawLine(745, 63, 709, 53)

            # Slot 22 (Handschuhe / Gloves): Short horizontal indicator towards hand
            painter.drawLine(739, 188, 784, 188)

            # Slot 20 (Schuhe / Boots): Short horizontal indicator towards foot / ankle
            painter.drawLine(754, 302, 769, 302)

            painter.restore()

            # 1-Click Outfit Controls on Left
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            outfit_box = QRectF(320, 60, 126, 60)
            painter.setBrush(QBrush(QColor(22, 26, 33, 200)))
            painter.setPen(QPen(QColor(38, 46, 58), 1))
            painter.drawRoundedRect(outfit_box, 3, 3)

            # Button [ 👔 Outfit wählen ▾ ]
            painter.setBrush(QBrush(QColor(32, 42, 56)))
            painter.setPen(QPen(QColor(56, 75, 102), 1))
            painter.drawRoundedRect(self.btn_outfit_rect, 2, 2)
            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            painter.setPen(QColor(136, 192, 208))
            painter.drawText(self.btn_outfit_rect, Qt.AlignmentFlag.AlignCenter, "👔 Outfit wählen ▾")

            # Active set subtitle
            active_set = self.inventory_manager.get_active_clothing_set()
            if active_set:
                set_label = f"✓ {active_set}"
                color = QColor(163, 190, 140)
            else:
                set_label = "Set: Individuell"
                color = QColor(120, 132, 148)

            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(color)
            painter.drawText(QRectF(324, 94, 118, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, set_label)
            painter.restore()

    def _draw_tab_button(self, painter: QPainter, rect: QRectF, text: str, is_active: bool):
        if is_active:
            painter.setBrush(QBrush(QColor(192, 57, 43, 230))) # Tactical red
            painter.setPen(QPen(QColor(231, 76, 60), 1.5))
        else:
            painter.setBrush(QBrush(QColor(28, 33, 41)))
            painter.setPen(QPen(QColor(48, 56, 68), 1))

        painter.drawRoundedRect(rect, 3, 3)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255) if is_active else QColor(140, 152, 168))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def _draw_backpack_panel(self, painter: QPainter):
        # Panel container
        painter.setBrush(QBrush(QColor(21, 24, 30, 240)))
        painter.setPen(QPen(QColor(37, 43, 53), 1.5))
        painter.drawRoundedRect(self.panel_backpack_rect, 6, 6)

        # Title
        painter.setPen(QPen(QColor(200, 210, 225)))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(320, 377, 100, 20), Qt.AlignmentFlag.AlignLeft, "RUCKSACK")

        # Category Filter Tabs
        filter_labels = {
            "all": "Alle",
            "weapon": "Waffen",
            "ammo": "Munition",
            "scope": "Scopes",
            "clothing": "Kleidung",
            "equipment": "Tools"
        }
        for key, r in self.filter_rects.items():
            is_active = (self.backpack_category_filter == key)
            if is_active:
                painter.setBrush(QBrush(QColor(45, 55, 70)))
                painter.setPen(QPen(QColor(93, 173, 226), 1.2))
                text_color = QColor(240, 248, 255)
            else:
                painter.setBrush(QBrush(QColor(26, 30, 38)))
                painter.setPen(QPen(QColor(40, 48, 58), 1))
                text_color = QColor(130, 140, 155)

            painter.drawRoundedRect(r, 2, 2)
            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold if is_active else QFont.Weight.Normal))
            painter.setPen(text_color)
            painter.drawText(r, Qt.AlignmentFlag.AlignCenter, filter_labels[key])

        # Item Count Label
        clothing_cats = {"shirt", "pants", "boots", "hat", "gloves", "glasses"}
        total_items = len([it for it in self.inventory_manager.items if it.slot == 1])
        if self.backpack_category_filter == "clothing":
            total_filtered = len([it for it in self.inventory_manager.items if it.slot == 1 and it.category in clothing_cats])
        elif self.backpack_category_filter != "all":
            total_filtered = len([it for it in self.inventory_manager.items if it.slot == 1 and it.category == self.backpack_category_filter])
        else:
            total_filtered = total_items

        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.setPen(QColor(180, 192, 205))
        if self.backpack_category_filter == "all":
            count_text = f"{total_filtered} Gegenstände"
        else:
            cat_name = filter_labels.get(self.backpack_category_filter, "")
            count_text = f"{total_filtered} {cat_name} ({total_items})"
        painter.drawText(QRectF(750, 375, 286, 20), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, count_text)

        # Grid Background Box
        grid_bg_rect = QRectF(312, 408, 736, 242)
        painter.setBrush(QBrush(QColor(16, 19, 24, 180)))
        painter.setPen(QPen(QColor(32, 38, 48), 1))
        painter.drawRoundedRect(grid_bg_rect, 4, 4)

        # Subtle tactical empty slot grid placeholders (clipped inside viewport)
        painter.save()
        painter.setClipRect(self.backpack_viewport_rect)
        tile_w = 66
        tile_h = 64
        gap_x = 5
        gap_y = 6
        start_x = 320
        start_y = 414
        cols = 10
        max_row = max((row for _, row, _, _ in self.backpack_placements), default=-1) + 1
        display_rows = max(3, max_row)

        painter.setPen(QPen(QColor(28, 34, 44, 160), 1, Qt.PenStyle.DotLine))
        painter.setBrush(QBrush(QColor(18, 22, 28, 90)))
        vp_top = self.backpack_viewport_rect.top()
        vp_bottom = self.backpack_viewport_rect.bottom()

        for r in range(display_rows):
            y = start_y + r * (tile_h + gap_y) - self.backpack_scroll_y
            if y + tile_h < vp_top or y > vp_bottom:
                continue
            for c in range(cols):
                x = start_x + c * (tile_w + gap_x)
                painter.drawRoundedRect(QRectF(x, y, tile_w, tile_h), 3, 3)
        painter.restore()

        # Tactical Scrollbar Track & Thumb
        painter.setBrush(QBrush(QColor(14, 17, 22, 220)))
        painter.setPen(QPen(QColor(32, 38, 48), 1))
        painter.drawRoundedRect(self.scrollbar_track_rect, 4, 4)

        if self.backpack_max_scroll_y > 0 and self.scrollbar_thumb_rect.isValid():
            if self.is_dragging_scrollbar:
                thumb_color = QColor(93, 173, 226, 230)
                thumb_pen = QColor(140, 210, 255)
            else:
                thumb_color = QColor(50, 60, 75, 200)
                thumb_pen = QColor(70, 84, 105)

            painter.setBrush(QBrush(thumb_color))
            painter.setPen(QPen(thumb_pen, 1))
            painter.drawRoundedRect(self.scrollbar_thumb_rect, 4, 4)

    def refresh_items(self):
        """Re-create and position all draggable items based on current inventory."""
        for it in self.item_graphics.values():
            self.removeItem(it)
        self.item_graphics.clear()

        # Update slot occupancy
        for slot in self.slot_items.values():
            slot.set_occupied(False)

        equipment_items: List[InventoryItem] = []
        backpack_items: List[InventoryItem] = []

        for it in self.inventory_manager.items:
            if it.slot == 1:
                backpack_items.append(it)
            else:
                equipment_items.append(it)

        # 1. Place items in equipment slots
        for it in equipment_items:
            slot_id = it.slot
            slot_obj = self.slot_items.get(slot_id)
            if not slot_obj:
                backpack_items.append(it)
                continue

            if not slot_obj.isVisible():
                continue

            slot_obj.set_occupied(True)
            rect = slot_obj.rect()
            w = rect.width() - 4
            h = rect.height() - 4

            drag_item = DraggableItem(it, w, h)
            drag_item.setPos(rect.x() + 2, rect.y() + 2)
            self.addItem(drag_item)
            self.item_graphics[it.guid] = drag_item

        # 2. Place items in Backpack (Slot 1)
        self._layout_backpack_items(backpack_items)
        self.update()

    def _layout_backpack_items(self, backpack_items: List[InventoryItem]):
        """Lay out all backpack items dynamically in 10 columns with vertical scrolling and 2x1 weapon spans."""
        clothing_cats = {"shirt", "pants", "boots", "hat", "gloves", "glasses"}
        if self.backpack_category_filter == "clothing":
            filtered = [it for it in backpack_items if it.category in clothing_cats]
        elif self.backpack_category_filter != "all":
            filtered = [it for it in backpack_items if it.category == self.backpack_category_filter]
        else:
            filtered = backpack_items

        self.backpack_items_list = filtered

        tile_w = 66
        tile_h = 64
        gap_x = 5
        gap_y = 6
        start_x = 320
        start_y = 414
        cols = 10

        # Compute 2x1 weapon grid packing with row wrapping & gap-filling
        remaining = list(filtered)
        placements: List[Tuple[InventoryItem, int, int, int]] = []
        cur_row = 0
        cur_col = 0

        while remaining:
            free_cols = cols - cur_col
            candidate = remaining[0]
            span = 2 if candidate.category == "weapon" else 1

            if span <= free_cols:
                item = remaining.pop(0)
                placements.append((item, cur_row, cur_col, span))
                cur_col += span
                if cur_col >= cols:
                    cur_row += 1
                    cur_col = 0
            else:
                # span == 2 and free_cols == 1 (only 1 slot left at end of row)
                # Check if there is a 1x1 item later in remaining to fill this gap
                one_slot_idx = next((i for i, it in enumerate(remaining) if it.category != "weapon"), None)
                if one_slot_idx is not None:
                    item = remaining.pop(one_slot_idx)
                    placements.append((item, cur_row, cur_col, 1))
                    cur_row += 1
                    cur_col = 0
                else:
                    # No 1x1 item available; wrap weapon to next row leaving slot empty
                    cur_row += 1
                    cur_col = 0
                    item = remaining.pop(0)
                    placements.append((item, cur_row, cur_col, 2))
                    cur_col = 2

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

            if (y + item_h < vp_top) or (y > vp_bottom):
                drag_item.setVisible(False)
            else:
                drag_item.setVisible(True)

            self.addItem(drag_item)
            self.item_graphics[it.guid] = drag_item

    def _update_scrollbar_thumb(self):
        """Update scrollbar thumb geometry based on content height and scroll position."""
        if self.backpack_max_scroll_y > 0:
            max_row = max((row for _, row, _, _ in self.backpack_placements), default=-1) + 1
            display_rows = max(3, max_row)
            tile_h = 64
            gap_y = 6
            track_h = self.scrollbar_track_rect.height()
            content_h = max(1.0, display_rows * (tile_h + gap_y))
            viewport_h = self.backpack_viewport_rect.height()
            thumb_h = max(24.0, min(track_h, (viewport_h / content_h) * track_h))
            avail_track = track_h - thumb_h
            scroll_ratio = max(0.0, min(1.0, self.backpack_scroll_y / self.backpack_max_scroll_y))
            thumb_y = self.scrollbar_track_rect.y() + scroll_ratio * avail_track
            self.scrollbar_thumb_rect = QRectF(self.scrollbar_track_rect.x(), thumb_y, self.scrollbar_track_rect.width(), thumb_h)
        else:
            self.scrollbar_thumb_rect = QRectF(0, 0, 0, 0)

    def _update_backpack_positions(self):
        """Update positions and visibility of existing backpack items during scrolling."""
        self._update_scrollbar_thumb()
        tile_w = 66
        tile_h = 64
        gap_x = 5
        gap_y = 6
        start_x = 320
        start_y = 414

        vp_top = self.backpack_viewport_rect.top()
        vp_bottom = self.backpack_viewport_rect.bottom()

        for it, row, col, span in self.backpack_placements:
            drag_item = self.item_graphics.get(it.guid)
            if not drag_item:
                continue

            if drag_item.is_dragging:
                continue

            item_w = (2 * tile_w + gap_x) if span == 2 else tile_w
            item_h = tile_h

            x = start_x + col * (tile_w + gap_x)
            y = start_y + row * (tile_h + gap_y) - self.backpack_scroll_y

            drag_item.setPos(x, y)

            if (y + item_h < vp_top) or (y > vp_bottom):
                drag_item.setVisible(False)
            else:
                drag_item.setVisible(True)

        self.update()

    def handle_wheel_scroll(self, scene_pos: QPointF, delta_y: int) -> bool:
        """Handle wheel scrolling when mouse is over the backpack panel."""
        if not self.panel_backpack_rect.contains(scene_pos):
            return False

        if self.backpack_max_scroll_y <= 0:
            return True

        scroll_step = 35.0 if abs(delta_y) <= 120 else 70.0
        if delta_y > 0:
            new_scroll = self.backpack_scroll_y - scroll_step
        else:
            new_scroll = self.backpack_scroll_y + scroll_step

        self.backpack_scroll_y = max(0.0, min(new_scroll, self.backpack_max_scroll_y))
        self._update_backpack_positions()
        return True

    @property
    def backpack_page(self) -> int:
        return 0

    @backpack_page.setter
    def backpack_page(self, val: int):
        pass

    def mousePressEvent(self, event):
        pos = event.scenePos()

        # Canvas Tab Buttons
        if self.tab_btn_equip.contains(pos):
            self.switch_tab("equipment")
            return
        if self.tab_btn_cloth.contains(pos):
            self.switch_tab("clothing")
            return

        # Clothing Tab Outfit Button
        if self.active_tab == "clothing" and hasattr(self, "btn_outfit_rect") and self.btn_outfit_rect.contains(pos):
            self.request_outfit_menu.emit(pos)
            return

        # Backpack Category Filter Buttons
        for key, r in self.filter_rects.items():
            if r.contains(pos):
                self.backpack_category_filter = key
                self.backpack_scroll_y = 0.0
                self.refresh_items()
                return

        # Scrollbar Thumb / Track Click
        if self.scrollbar_thumb_rect.isValid() and self.scrollbar_thumb_rect.contains(pos):
            self.is_dragging_scrollbar = True
            self.scrollbar_drag_offset_y = pos.y() - self.scrollbar_thumb_rect.y()
            self.update()
            return
        elif self.scrollbar_track_rect.contains(pos):
            track_h = self.scrollbar_track_rect.height()
            thumb_h = self.scrollbar_thumb_rect.height() if self.scrollbar_thumb_rect.isValid() else 30
            avail_h = track_h - thumb_h
            if avail_h > 0 and self.backpack_max_scroll_y > 0:
                rel_y = pos.y() - self.scrollbar_track_rect.y() - thumb_h / 2.0
                ratio = max(0.0, min(1.0, rel_y / avail_h))
                self.backpack_scroll_y = ratio * self.backpack_max_scroll_y
                self._update_backpack_positions()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_dragging_scrollbar:
            pos = event.scenePos()
            track_h = self.scrollbar_track_rect.height()
            thumb_h = self.scrollbar_thumb_rect.height()
            avail_h = track_h - thumb_h
            if avail_h > 0 and self.backpack_max_scroll_y > 0:
                thumb_target_y = pos.y() - self.scrollbar_drag_offset_y - self.scrollbar_track_rect.y()
                ratio = max(0.0, min(1.0, thumb_target_y / avail_h))
                self.backpack_scroll_y = ratio * self.backpack_max_scroll_y
                self._update_backpack_positions()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.is_dragging_scrollbar:
            self.is_dragging_scrollbar = False
            self.update()
            event.accept()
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
            else:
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

    def prompt_delete_item(self, guid: str):
        item = self.inventory_manager.get_item_by_guid(guid)
        if not item:
            return

        res = QMessageBox.question(
            None,
            "Item auf Boden ablegen?",
            f"Möchtest du '{item.display_name}' wirklich auf den Boden legen (aus dem Inventar löschen)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if res == QMessageBox.StandardButton.Yes:
            self.inventory_manager.remove_item(guid)
            self.item_deleted.emit(guid)
            self.status_message.emit(f"Item '{item.display_name}' entfernt.")
            self.refresh_items()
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
