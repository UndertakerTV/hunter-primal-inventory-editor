"""
CatalogItemDelegate: custom QStyledItemDelegate for rendering item catalog tiles.
Renders thumbnail with proportional bounds, German item name with elision, and ID.
"""
from typing import Optional
from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPen,
)
from PyQt6.QtWidgets import (
    QStyle,
    QStyledItemDelegate,
)

from .draggable_item import get_item_pixmap


class CatalogItemDelegate(QStyledItemDelegate):
    """Custom delegate to render compact 2-column grid item card."""

    def __init__(self, parent=None):
        super().__init__(parent)

    def sizeHint(self, option, index) -> QSize:
        return QSize(130, 86)

    def paint(self, painter: QPainter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = option.rect
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        # 1. Tile Container Background & Border (#1B1E23 with #2B313C)
        if is_selected:
            bg_color = QColor(34, 51, 72, 245)
            border_color = QColor(93, 173, 226, 230)
        elif is_hovered:
            bg_color = QColor(37, 44, 55, 230)
            border_color = QColor(76, 89, 109, 200)
        else:
            bg_color = QColor(27, 30, 35, 215)
            border_color = QColor(43, 49, 60, 180)

        card_rect = rect.adjusted(2, 2, -2, -2)
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(border_color, 1.0))
        painter.drawRoundedRect(card_rect, 4, 4)

        # 2. Fixed Image Bounding Box (Upper area: 112x44 px, centered)
        box_w = 112
        box_h = 44
        box_x = card_rect.x() + (card_rect.width() - box_w) // 2
        box_y = card_rect.y() + 4
        img_box = QRect(box_x, box_y, box_w, box_h)

        # Inset image background
        painter.setBrush(QBrush(QColor(18, 21, 26, 230)))
        painter.setPen(QPen(QColor(36, 41, 51, 160), 1.0))
        painter.drawRoundedRect(img_box, 3, 3)

        item_id = index.data(Qt.ItemDataRole.UserRole)
        category = index.data(Qt.ItemDataRole.UserRole + 1) or ""
        pixmap = get_item_pixmap(item_id) if item_id is not None else None
        if pixmap and not pixmap.isNull():
            pm_w = pixmap.width()
            pm_h = pixmap.height()
            ar = pm_w / pm_h if pm_h > 0 else 1.0

            if category == "weapon":
                max_w = 88
                max_h = 36
            elif ar > 1.8:
                max_w = 76
                max_h = 32
            else:
                max_w = 68
                max_h = 36

            scaled_pm = pixmap.scaled(
                max_w,
                max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            px = img_box.x() + (box_w - scaled_pm.width()) / 2.0
            py = img_box.y() + (box_h - scaled_pm.height()) / 2.0
            painter.drawPixmap(int(round(px)), int(round(py)), scaled_pm)

        # 3. Item Name
        name_de = index.data(Qt.ItemDataRole.DisplayRole) or ""
        name_y = box_y + box_h + 3
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(236, 239, 244))
        name_rect = QRect(card_rect.x() + 4, name_y, card_rect.width() - 8, 14)
        elided_name = painter.fontMetrics().elidedText(name_de, Qt.TextElideMode.ElideRight, name_rect.width())
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignCenter, elided_name)

        # 4. Item ID
        id_y = name_y + 14
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor(140, 155, 176))
        id_rect = QRect(card_rect.x() + 4, id_y, card_rect.width() - 8, 13)
        painter.drawText(id_rect, Qt.AlignmentFlag.AlignCenter, f"ID: {item_id}")

        painter.restore()
