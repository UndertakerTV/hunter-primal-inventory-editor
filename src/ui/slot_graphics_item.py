"""
Interactive visual drop slot for QGraphicsScene with native tactical dark styling and placeholder silhouettes.
"""
from typing import Any, Dict, Optional
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsRectItem

class SlotGraphicsItem(QGraphicsRectItem):
    def __init__(self, slot_data: Dict[str, Any], parent: Optional[QGraphicsItem] = None):
        rect_info = slot_data.get("rect", {})
        x = float(rect_info.get("x", 0))
        y = float(rect_info.get("y", 0))
        w = float(rect_info.get("w", 64))
        h = float(rect_info.get("h", 64))
        super().__init__(x, y, w, h, parent)

        self.slot_data = slot_data
        self.slot_id = int(slot_data.get("id", 0))
        self.name = slot_data.get("name", "")
        self.name_de = slot_data.get("name_de", self.name)
        self.category = slot_data.get("category", "")
        self.allowed_categories = slot_data.get("allowed_categories", [])
        self.tab = slot_data.get("tab", "both")
        self.placeholder_text = slot_data.get("placeholder", self.name_de)

        # Slot states
        self.is_hovered = False
        self.is_valid_drop = False
        self.is_invalid_drop = False
        self.is_occupied = False

        self.setAcceptHoverEvents(True)
        self.setZValue(1) # Under items, above panels

        cats_str = ", ".join(self.allowed_categories) if self.allowed_categories != ["all"] else "Alle Items"
        self.setToolTip(f"Slot {self.slot_id}: {self.name_de}\nErlaubt: {cats_str}")

    def set_drop_highlight(self, is_valid: bool, active: bool = True):
        """Highlight slot during drag: green if allowed, red if disallowed."""
        if not active:
            self.is_valid_drop = False
            self.is_invalid_drop = False
        else:
            self.is_valid_drop = is_valid
            self.is_invalid_drop = not is_valid
        self.update()

    def set_occupied(self, occupied: bool):
        self.is_occupied = occupied
        self.update()

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()

        # Slot 1 is the large backpack area (handled as subtle panel)
        if self.slot_id == 1:
            self._paint_backpack_slot(painter, rect)
            return

        # 1. Background & Border
        if self.is_valid_drop:
            # Glowing neon lime green
            bg_brush = QBrush(QColor(46, 204, 113, 50))
            border_pen = QPen(QColor(46, 204, 113, 240), 2.0)
        elif self.is_invalid_drop:
            # Glowing neon red
            bg_brush = QBrush(QColor(231, 76, 60, 50))
            border_pen = QPen(QColor(231, 76, 60, 240), 2.0)
        elif self.is_hovered:
            # Tactical blue hover
            bg_brush = QBrush(QColor(93, 173, 226, 35))
            border_pen = QPen(QColor(93, 173, 226, 200), 1.5)
        else:
            # Tactical dark theme (#1b1e23, border #353a42)
            bg_brush = QBrush(QColor(27, 30, 35, 235))
            border_pen = QPen(QColor(53, 58, 66, 220), 1.2)

        painter.setBrush(bg_brush)
        painter.setPen(border_pen)
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 4, 4)

        # 2. Draw placeholder content if empty
        if not self.is_occupied and not self.is_valid_drop and not self.is_invalid_drop:
            self._paint_placeholder(painter, rect)

    def _paint_placeholder(self, painter: QPainter, rect: QRectF):
        """Draw subtle vector placeholder silhouettes and slot text."""
        # Top slot number badge
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.setPen(QColor(75, 84, 98))
        badge_rect = QRectF(rect.x() + 4, rect.y() + 3, 24, 12)
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{self.slot_id}")

        # Draw category-specific vector silhouette
        painter.setPen(QPen(QColor(60, 68, 80, 160), 1.2))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        cx = rect.center().x()
        cy = rect.center().y() - 4

        if self.category == "weapon":
            # Rifle silhouette / crosshair line
            painter.drawLine(int(cx - 35), int(cy), int(cx + 35), int(cy))
            painter.drawRect(int(cx - 15), int(cy - 4), 30, 8)
            painter.drawRect(int(cx - 28), int(cy - 2), 10, 4)
            painter.drawLine(int(cx - 10), int(cy + 4), int(cx - 5), int(cy + 12))
        elif self.category == "ammo":
            # 3 vertical bullets
            for off in [-8, 0, 8]:
                painter.drawRoundedRect(QRectF(cx + off - 2, cy - 8, 5, 16), 1, 1)
        elif self.category == "scope":
            # Reticle / circle crosshair
            painter.drawEllipse(QPointF(cx, cy), 11, 11)
            painter.drawLine(int(cx - 14), int(cy), int(cx + 14), int(cy))
            painter.drawLine(int(cx), int(cy - 14), int(cx), int(cy + 14))
        elif self.category == "glasses":
            # Sunglasses outline
            painter.drawRoundedRect(QRectF(cx - 14, cy - 5, 11, 9), 2, 2)
            painter.drawRoundedRect(QRectF(cx + 3, cy - 5, 11, 9), 2, 2)
            painter.drawLine(int(cx - 3), int(cy - 2), int(cx + 3), int(cy - 2))
        elif self.category == "hat":
            # Cap / Helmet outline
            painter.drawArc(int(cx - 13), int(cy - 8), 26, 20, 0, 180 * 16)
            painter.drawLine(int(cx - 16), int(cy + 2), int(cx + 16), int(cy + 2))
        elif self.category == "shirt":
            # Shirt / Jacket outline
            painter.drawRect(int(cx - 12), int(cy - 8), 24, 18)
            painter.drawLine(int(cx - 12), int(cy - 8), int(cx - 16), int(cy))
            painter.drawLine(int(cx + 12), int(cy - 8), int(cx + 16), int(cy))
        elif self.category == "gloves":
            # Glove outline
            painter.drawRoundedRect(QRectF(cx - 8, cy - 9, 16, 18), 3, 3)
        elif self.category == "pants":
            # Pants outline
            painter.drawRect(int(cx - 10), int(cy - 9), 20, 8)
            painter.drawRect(int(cx - 10), int(cy - 1), 9, 12)
            painter.drawRect(int(cx + 1), int(cy - 1), 9, 12)
        elif self.category == "boots":
            # Boots outline
            painter.drawRoundedRect(QRectF(cx - 10, cy - 8, 8, 16), 1, 1)
            painter.drawRoundedRect(QRectF(cx + 2, cy - 8, 8, 16), 1, 1)
        else:
            # Default cube / tool box
            painter.drawRoundedRect(QRectF(cx - 10, cy - 10, 20, 20), 2, 2)

        # Bottom label
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor(85, 95, 110))
        label_rect = QRectF(rect.x() + 2, rect.bottom() - 15, rect.width() - 4, 13)
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, self.placeholder_text)

    def _paint_backpack_slot(self, painter: QPainter, rect: QRectF):
        """Paint Slot 1 Backpack outer drop highlight when dragging over."""
        if self.is_valid_drop:
            painter.setBrush(QBrush(QColor(46, 204, 113, 25)))
            painter.setPen(QPen(QColor(46, 204, 113, 200), 2.0))
            painter.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 6, 6)

    def hoverEnterEvent(self, event):
        self.is_hovered = True
        self.update()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.is_hovered = False
        self.update()
        super().hoverLeaveEvent(event)
