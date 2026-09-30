from typing import Dict, Optional
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QGraphicsItem,
    QInputDialog,
    QMenu
)
from ..core.item import InventoryItem

# Cache loaded pixmaps to prevent redundant disk reads
_PIXMAP_CACHE: Dict[int, Optional[QPixmap]] = {}

def get_item_pixmap(item_id: int) -> Optional[QPixmap]:
    if item_id in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[item_id]

    from ..core.item_database import ItemDatabase
    db = ItemDatabase()
    p = db.get_item_image_path(item_id)
    if p and p.exists():
        try:
            from PIL import Image
            im = Image.open(p)
            bbox = im.getbbox()
            if bbox and (bbox[0] > 0 or bbox[1] > 0 or bbox[2] < im.width or bbox[3] < im.height):
                cropped = im.crop(bbox)
                data = cropped.convert('RGBA').tobytes('raw', 'RGBA')
                from PyQt6.QtGui import QImage
                qimg = QImage(data, cropped.width, cropped.height, QImage.Format.Format_RGBA8888)
                pm = QPixmap.fromImage(qimg)
            else:
                pm = QPixmap(str(p))
        except Exception:
            pm = QPixmap(str(p))

        if not pm.isNull():
            _PIXMAP_CACHE[item_id] = pm
            return pm

    _PIXMAP_CACHE[item_id] = None
    return None

# Category color themes
CATEGORY_COLORS = {
    "weapon": (220, 140, 40),       # Orange / Bronze
    "ammo": (230, 185, 45),         # Golden Amber
    "scope": (55, 175, 215),        # Cyan / Blue
    "shirt": (145, 110, 215),       # Purple / Violet
    "pants": (120, 100, 200),
    "boots": (100, 90, 185),
    "hat": (160, 120, 230),
    "gloves": (135, 105, 210),
    "glasses": (75, 160, 225),
    "equipment": (50, 185, 110),    # Emerald
    "consumable": (60, 195, 120),
    "caller": (210, 100, 130),
    "unknown": (150, 150, 150)
}

class DraggableItem(QGraphicsItem):
    def __init__(self, inv_item: InventoryItem, width: float = 50, height: float = 50, parent=None):
        super().__init__(parent)
        self.inv_item = inv_item
        self.width = width
        self.height = height

        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setAcceptHoverEvents(True)
        self.setZValue(10) # Over slots

        self.is_dragging = False
        self.drag_start_pos = QPointF(0, 0)
        self.drag_offset = QPointF(0, 0)
        self.original_slot = inv_item.slot

        self._update_tooltip()

    @property
    def item(self) -> InventoryItem:
        return self.inv_item

    def revert_position(self):
        self.setPos(self.drag_start_pos)

    def set_tile_size(self, w: float, h: float):
        self.prepareGeometryChange()
        self.width = w
        self.height = h
        self.update()

    def boundingRect(self) -> QRectF:
        return QRectF(0, 0, self.width, self.height)

    def _update_tooltip(self):
        compat_info = ""
        if self.inv_item.ammo_ids:
            compat_info += f"\nPassende Munition: {self.inv_item.ammo_ids}"
        if self.inv_item.scope_ids:
            compat_info += f"\nPassende Scopes: {self.inv_item.scope_ids}"
        if self.inv_item.compatible_weapons:
            compat_info += f"\nKompatibel mit Waffen: {self.inv_item.compatible_weapons}"

        durability_str = "Unzerstörbar (∞)" if self.inv_item.health == -2 else f"{int(self.inv_item.health)}"

        tip = (
            f"<b>{self.inv_item.display_name}</b><br>"
            f"Item-ID: <code>{self.inv_item.item_id}</code> | GUID: <code>{self.inv_item.guid}</code><br>"
            f"Kategorie: {self.inv_item.category.capitalize()}<br>"
            f"Aktueller Slot: {self.inv_item.slot}<br>"
            f"Health / Munition: <b>{durability_str}</b><br>"
            f"Erlaubte Slots: {self.inv_item.allowed_slots}"
            f"{compat_info}"
        )
        self.setToolTip(tip)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # Restrict painting to backpack viewport when resting in Slot 1
        if not self.is_dragging and self.inv_item.slot == 1:
            sc = self.scene()
            if sc and hasattr(sc, "backpack_viewport_rect"):
                clip_poly = self.mapFromScene(sc.backpack_viewport_rect)
                painter.setClipRect(clip_poly.boundingRect(), Qt.ClipOperation.IntersectClip)

        rect = self.boundingRect()
        r, g, b = CATEGORY_COLORS.get(self.inv_item.category, CATEGORY_COLORS["unknown"])

        # Subtle container background & glowing border
        if self.isSelected() or self.is_dragging:
            bg_brush = QBrush(QColor(r, g, b, 70))
            border_pen = QPen(QColor(255, 220, 50, 240), 2.0)
        else:
            bg_brush = QBrush(QColor(18, 22, 28, 245))
            border_pen = QPen(QColor(r, g, b, 140), 1.2)

        painter.setBrush(bg_brush)
        painter.setPen(border_pen)
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 3, 3)

        # Draw actual Item Pixmap from assets/items/
        pixmap = get_item_pixmap(self.inv_item.item_id)
        if pixmap and not pixmap.isNull():
            pm_w = float(pixmap.width())
            pm_h = float(pixmap.height())
            ar = pm_w / pm_h if pm_h > 0 else 1.0

            # Proportional scaling:
            # - Weapons keep 0.88 fill ratio to fill weapon slots and backpack spans nicely.
            # - Very wide non-weapon items (AR > 1.8 like glasses, supply drop transmitter)
            #   in square slots are bounded to max 70% width (or width - 20) so they maintain
            #   harmonious proportion with at least 10-12px padding to slot borders.
            # - Normal items use 0.84 fill ratio.
            if self.inv_item.category == "weapon":
                fill_ratio = 0.88
                target_w = rect.width() * fill_ratio
                target_h = rect.height() * fill_ratio
            elif ar > 1.8:
                target_w = max(4.0, min(rect.width() * 0.70, rect.width() - 20.0))
                target_h = max(4.0, rect.height() * 0.70)
            else:
                fill_ratio = 0.84
                target_w = rect.width() * fill_ratio
                target_h = rect.height() * fill_ratio

            # Calculate exact destination bounding box preserving aspect ratio (KeepAspectRatio)
            if ar > (target_w / target_h):
                draw_w = target_w
                draw_h = target_w / ar
            else:
                draw_h = target_h
                draw_w = target_h * ar

            draw_x = rect.x() + (rect.width() - draw_w) / 2.0
            draw_y = rect.y() + (rect.height() - draw_h) / 2.0
            target_rect = QRectF(draw_x, draw_y, draw_w, draw_h)

            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

            # Draw original full-resolution pixmap directly into target_rect with SmoothPixmapTransform.
            # This samples the uncompressed original image at native viewport resolution,
            # ensuring razor-sharp clarity without lossy intermediate downsampling.
            painter.drawPixmap(target_rect, pixmap, QRectF(0.0, 0.0, pm_w, pm_h))
        else:
            # Fallback text if no image exists
            painter.setPen(QColor(240, 240, 240))
            painter.setFont(QFont("Segoe UI", 7))
            display_text = self.inv_item.display_name
            painter.drawText(rect.adjusted(3, 3, -3, -3), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, display_text)

        # Draw quantity badge only for consumables, ammo, or items with positive health/count
        if self.inv_item.health > 0:
            badge_font = QFont("Arial", 8, QFont.Weight.Bold)
            painter.setFont(badge_font)

            val = int(self.inv_item.health) if self.inv_item.health == int(self.inv_item.health) else self.inv_item.health
            badge_text = f"{val}"
            badge_color = QColor(255, 225, 90)

            # Badge pill background
            metrics = painter.fontMetrics()
            bw = metrics.horizontalAdvance(badge_text) + 6
            bh = 13
            bx = rect.right() - bw - 2
            by = rect.bottom() - bh - 2

            painter.setBrush(QBrush(QColor(10, 14, 18, 220)))
            painter.setPen(QPen(QColor(r, g, b, 200), 1))
            painter.drawRoundedRect(QRectF(bx, by, bw, bh), 2, 2)

            painter.setPen(badge_color)
            painter.drawText(QRectF(bx, by, bw, bh), Qt.AlignmentFlag.AlignCenter, badge_text)

    def _get_scene_pos(self, event) -> QPointF:
        if hasattr(event, "scenePos"):
            sp = event.scenePos
            return sp() if callable(sp) else sp
        if hasattr(event, "pos"):
            p = event.pos
            pt = p() if callable(p) else p
            return self.mapToScene(QPointF(pt))
        return self.pos()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.drag_start_pos = self.pos()
            # Click-centering: Center the item under the mouse cursor
            self.drag_offset = QPointF(self.width / 2.0, self.height / 2.0)
            scene_pos = self._get_scene_pos(event)
            self.setPos(scene_pos - self.drag_offset)
            self.original_slot = self.inv_item.slot
            self.setZValue(100) # Lift up while dragging
            self.update()
            if self.scene():
                self.scene().on_item_drag_start(self)
                self.scene().on_item_dragging(self, scene_pos)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_dragging:
            scene_pos = self._get_scene_pos(event)
            new_pos = scene_pos - self.drag_offset
            self.setPos(new_pos)
            if self.scene():
                self.scene().on_item_dragging(self, scene_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_dragging:
            self.is_dragging = False
            self.setZValue(10)
            self.update()
            scene_pos = self._get_scene_pos(event)
            if self.scene():
                self.scene().on_item_drag_end(self, scene_pos)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: #1E2228;
                color: #ECEFF4;
                border: 1px solid #434C5E;
                padding: 4px;
                font-family: 'Segoe UI';
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 2px;
            }
            QMenu::item:selected {
                background-color: #3B4252;
                color: #88C0D0;
            }
        """)

        title_action = menu.addAction(f"Item: {self.inv_item.display_name}")
        title_action.setEnabled(False)
        menu.addSeparator()

        act_edit_health = menu.addAction("Health / Munition bearbeiten...")
        act_to_backpack = menu.addAction("In den Rucksack (Slot 1)")
        act_delete = menu.addAction("Auf Boden ablegen (Entfernen)")

        action = menu.exec(event.screenPos())
        if action == act_edit_health:
            self._edit_health_dialog()
        elif action == act_to_backpack:
            if self.scene():
                self.scene().move_item_to_slot(self.inv_item.guid, 1)
        elif action == act_delete:
            if self.scene():
                self.scene().prompt_delete_item(self.inv_item.guid)

    def _edit_health_dialog(self):
        cur_val = int(self.inv_item.health)
        val, ok = QInputDialog.getInt(
            None,
            "Wert bearbeiten",
            f"Health / Munitionsanzahl für '{self.inv_item.display_name}' (-2 für unzerstörbar):",
            cur_val,
            -2,
            999999
        )
        if ok:
            self.inv_item.health = val
            self._update_tooltip()
            self.update()
            if self.scene() and hasattr(self.scene(), "inventory_manager"):
                self.scene().inventory_manager._is_modified = True
