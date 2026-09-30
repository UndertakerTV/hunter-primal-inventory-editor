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
    QFontMetrics,
    QPainter,
    QPen,
)
from PyQt6.QtWidgets import (
    QStyle,
    QStyledItemDelegate,
)

from .draggable_item import get_item_pixmap

TILE_WIDTH = 214
TILE_HEIGHT = 126

BOX_WIDTH = 196
BOX_HEIGHT = 70


class CatalogItemDelegate(QStyledItemDelegate):
    """Custom delegate to render enlarged 2-column grid item card."""

    def __init__(self, parent=None):
        super().__init__(parent)

    def sizeHint(self, option, index) -> QSize:
        return QSize(TILE_WIDTH, TILE_HEIGHT)

    def paint(self, painter: QPainter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = option.rect
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        # 1. Tile Container Background & Border (#161B22 / #1A1F26 with #2B313C)
        # Hover effect: subtle cyan glow (#38BDF8) and slightly brightened background (#22272E)
        if is_selected:
            bg_color = QColor("#1E2A38")
            border_color = QColor("#38BDF8")
            border_width = 1.5
        elif is_hovered:
            bg_color = QColor("#22272E")
            border_color = QColor("#38BDF8")
            border_width = 1.5
        else:
            bg_color = QColor("#161B22")
            border_color = QColor("#2B313C")
            border_width = 1.0

        card_rect = rect.adjusted(1, 1, -1, -1)
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(border_color, border_width))
        painter.drawRoundedRect(card_rect, 6, 6)

        # 2. Fixed Image Bounding Box: ~190x70 px, centered horizontally in upper area
        box_w = BOX_WIDTH
        box_h = BOX_HEIGHT
        box_x = card_rect.x() + (card_rect.width() - box_w) // 2
        box_y = card_rect.y() + 6
        img_box = QRect(box_x, box_y, box_w, box_h)

        # Inset image background
        inset_bg = QColor("#0F1318") if is_hovered else QColor("#0D1117")
        inset_border = QColor("#2A3340") if is_hovered else QColor("#21262D")
        painter.setBrush(QBrush(inset_bg))
        painter.setPen(QPen(inset_border, 1.0))
        painter.drawRoundedRect(img_box, 4, 4)

        item_id = index.data(Qt.ItemDataRole.UserRole)
        category = index.data(Qt.ItemDataRole.UserRole + 1) or ""
        pixmap = get_item_pixmap(item_id) if item_id is not None else None
        if pixmap and not pixmap.isNull():
            max_w = box_w - 6
            max_h = box_h - 6

            scaled_pm = pixmap.scaled(
                max_w,
                max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            px = img_box.x() + (box_w - scaled_pm.width()) / 2.0
            py = img_box.y() + (box_h - scaled_pm.height()) / 2.0
            painter.drawPixmap(int(round(px)), int(round(py)), scaled_pm)

        # 3. Item Name: >= 10 pt font size, fully visible without premature ellipsis
        name_de = index.data(Qt.ItemDataRole.DisplayRole) or ""
        name_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
        painter.setFont(name_font)
        name_color = QColor("#FFFFFF") if is_hovered else QColor("#E6EDF3")
        painter.setPen(name_color)
        name_y = box_y + box_h + 5
        name_rect = QRect(card_rect.x() + 6, name_y, card_rect.width() - 12, 18)
        fm = QFontMetrics(name_font)
        elided_name = fm.elidedText(name_de, Qt.TextElideMode.ElideRight, name_rect.width())
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter, elided_name)

        # 4. Item ID as subtle badge (e.g. "#1006") in the right lower corner
        id_text = f"#{item_id}" if item_id is not None else ""
        badge_font = QFont("Segoe UI", 8, QFont.Weight.Medium)
        painter.setFont(badge_font)
        badge_fm = QFontMetrics(badge_font)
        text_w = badge_fm.horizontalAdvance(id_text)
        badge_w = text_w + 10
        badge_h = 16
        badge_x = card_rect.right() - badge_w - 7
        badge_y = card_rect.bottom() - badge_h - 5
        badge_rect = QRect(badge_x, badge_y, badge_w, badge_h)

        badge_bg = QColor("#2A3342") if is_hovered else QColor("#1B2028")
        badge_border = QColor("#38BDF8") if is_hovered else QColor("#2D3540")
        badge_text_color = QColor("#38BDF8") if is_hovered else QColor("#8B949E")

        painter.setBrush(QBrush(badge_bg))
        painter.setPen(QPen(badge_border, 1.0))
        painter.drawRoundedRect(badge_rect, 3, 3)

        painter.setPen(badge_text_color)
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter, id_text)

        # Category indicator on bottom left
        cat_names = {
            "weapon": "Waffe",
            "ammo": "Munition",
            "scope": "Optik",
            "equipment": "Ausrüstung",
            "consumable": "Verbrauchsgut",
            "caller": "Lockmittel",
            "shirt": "Oberteil",
            "pants": "Hose",
            "boots": "Schuhe",
            "hat": "Hut",
            "gloves": "Handschuhe",
            "glasses": "Brille",
        }
        cat_label = cat_names.get(category, category.capitalize())
        if cat_label:
            cat_font = QFont("Segoe UI", 8)
            painter.setFont(cat_font)
            painter.setPen(QColor("#6E7681") if not is_hovered else QColor("#8B949E"))
            cat_rect = QRect(card_rect.x() + 8, badge_y, badge_x - card_rect.x() - 12, badge_h)
            painter.drawText(cat_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, cat_label)

        painter.restore()
