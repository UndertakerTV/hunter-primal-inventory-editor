"""
Visual Outfit Selection Menu for the Clothing Tab.
Renders each clothing set with its authentic in-game item preview icons, name, piece count,
and an integrated backpack displacement toggle.
"""
from typing import Callable, Optional
from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QVBoxLayout,
    QWidget,
    QWidgetAction
)
from ..config import CLOTHING_SETS
from ..core.item_database import ItemDatabase
from .draggable_item import get_item_pixmap

SLOT_DISPLAY_ORDER = [21, 24, 18, 22, 19, 20]
_ITEM_DB = ItemDatabase()


class OutfitItemIcon(QWidget):
    """Compact 32x32 icon tile displaying an individual item thumbnail with tooltip."""

    def __init__(self, item_id: int, parent=None):
        super().__init__(parent)
        self.item_id = item_id
        self.setFixedSize(32, 32)
        self.pixmap: Optional[QPixmap] = get_item_pixmap(item_id)

        info = _ITEM_DB.get_item_info(item_id)
        if info:
            name = info.get("name_de", info.get("name", ""))
            cat = info.get("category", "")
            self.setToolTip(f"{name} ({cat.capitalize()})\nID: {item_id}")
        else:
            self.setToolTip(f"Item #{item_id}")

    def mousePressEvent(self, event):
        # Ignore so clicks propagate to parent OutfitRowWidget
        event.ignore()

    def mouseReleaseEvent(self, event):
        event.ignore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Tile background & border
        painter.setBrush(QBrush(QColor(16, 20, 26)))
        painter.setPen(QPen(QColor(38, 46, 58), 1))
        painter.drawRoundedRect(0, 0, 32, 32, 3, 3)

        # Draw item icon centered
        if self.pixmap and not self.pixmap.isNull():
            scaled = self.pixmap.scaled(
                26, 26,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            x = (32 - scaled.width()) // 2
            y = (32 - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)


class OutfitRowWidget(QWidget):
    """
    A single interactive row in the visual outfit dropdown menu.
    Displays the set title, piece count, and a horizontal row of item preview icons.
    """
    outfit_selected = pyqtSignal(str)

    def __init__(self, set_key: str, set_def: dict, is_active: bool = False, parent=None):
        super().__init__(parent)
        self.set_key = set_key
        self.set_def = set_def
        self.is_active = is_active
        self.is_hovered = False

        self.setFixedHeight(46)
        self.setMinimumWidth(350)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 4, 10, 4)
        main_layout.setSpacing(12)

        # Left: Set Title & Subtitle
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(1)

        name_text = set_def.get("name_de", set_key)
        if is_active:
            name_text = f"✓ {name_text}"

        self.lbl_name = QLabel(name_text)
        self.lbl_name.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_name.setStyleSheet("color: #A3BE8C;" if is_active else "color: #D8DEE9;")
        self.lbl_name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text_layout.addWidget(self.lbl_name)

        slots_dict = set_def.get("slots", {})
        self.lbl_sub = QLabel(f"{len(slots_dict)} Teile")
        self.lbl_sub.setFont(QFont("Segoe UI", 8))
        self.lbl_sub.setStyleSheet("color: #7B889B;")
        self.lbl_sub.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text_layout.addWidget(self.lbl_sub)

        main_layout.addLayout(text_layout, 1)

        # Right: Item preview icon thumbnails
        icons_layout = QHBoxLayout()
        icons_layout.setContentsMargins(0, 0, 0, 0)
        icons_layout.setSpacing(4)

        for slot_id in SLOT_DISPLAY_ORDER:
            if slot_id in slots_dict:
                item_id = slots_dict[slot_id]
                icon_widget = OutfitItemIcon(item_id, self)
                icons_layout.addWidget(icon_widget)

        main_layout.addLayout(icons_layout)

    def enterEvent(self, event):
        self.is_hovered = True
        self.lbl_name.setStyleSheet("color: #5DADE2;" if not self.is_active else "color: #A3BE8C;")
        self.update()

    def leaveEvent(self, event):
        self.is_hovered = False
        self.lbl_name.setStyleSheet("color: #D8DEE9;" if not self.is_active else "color: #A3BE8C;")
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.outfit_selected.emit(self.set_key)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.is_hovered:
            bg = QColor(36, 46, 62)
            pen = QColor(93, 173, 226)
        elif self.is_active:
            bg = QColor(24, 34, 28)
            pen = QColor(68, 114, 83)
        else:
            bg = QColor(21, 25, 31)
            pen = QColor(34, 40, 50)

        painter.setBrush(QBrush(bg))
        painter.setPen(QPen(pen, 1))
        painter.drawRoundedRect(1, 1, self.width() - 2, self.height() - 2, 4, 4)


class OutfitMenu(QMenu):
    """
    Visual Popup Menu displaying all outfits with preview thumbnails,
    current set highlight, and backpack displacement toggle.
    """

    def __init__(
        self,
        active_set: Optional[str] = None,
        move_to_bp_checked: bool = True,
        on_select: Optional[Callable[[str], None]] = None,
        on_toggle_bp: Optional[Callable[[bool], None]] = None,
        parent=None
    ):
        super().__init__(parent)
        self.on_select = on_select
        self.on_toggle_bp = on_toggle_bp

        self.setStyleSheet("""
            QMenu {
                background-color: #14181F;
                border: 1px solid #2F3A4B;
                padding: 4px;
            }
        """)

        # 1. Header Banner
        header = QWidget(self)
        h_layout = QVBoxLayout(header)
        h_layout.setContentsMargins(10, 4, 10, 6)
        h_layout.setSpacing(1)

        lbl_head = QLabel("OUTFITS & KLEIDUNGSSETS", header)
        lbl_head.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl_head.setStyleSheet("color: #88C0D0; letter-spacing: 0.5px;")
        h_layout.addWidget(lbl_head)

        lbl_sub = QLabel("1-Klick Ausrüstung mit Set-Vorschau", header)
        lbl_sub.setFont(QFont("Segoe UI", 7))
        lbl_sub.setStyleSheet("color: #6C7A8E;")
        h_layout.addWidget(lbl_sub)

        header_action = QWidgetAction(self)
        header_action.setDefaultWidget(header)
        self.addAction(header_action)

        self.addSeparator()

        # 2. Visual Outfit Rows
        for set_key, set_def in CLOTHING_SETS.items():
            row = OutfitRowWidget(
                set_key=set_key,
                set_def=set_def,
                is_active=(active_set == set_key),
                parent=self
            )
            row.outfit_selected.connect(self._on_set_clicked)
            action = QWidgetAction(self)
            action.setDefaultWidget(row)
            self.addAction(action)

        self.addSeparator()

        # 3. Footer Toggle: Vorherige Kleidung in Rucksack verschieben
        footer = QWidget(self)
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(10, 5, 10, 5)

        self.chk_bp = QCheckBox("Vorherige Kleidung in Rucksack verschieben", footer)
        self.chk_bp.setChecked(move_to_bp_checked)
        self.chk_bp.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_bp.setStyleSheet("""
            QCheckBox {
                color: #A0B0C0;
                font-family: 'Segoe UI';
                font-size: 11px;
                spacing: 8px;
            }
            QCheckBox:hover {
                color: #ECEFF4;
            }
            QCheckBox::indicator {
                width: 14px;
                height: 14px;
                background-color: #1A1F28;
                border: 1px solid #3B485A;
                border-radius: 2px;
            }
            QCheckBox::indicator:hover {
                border-color: #5DADE2;
            }
            QCheckBox::indicator:checked {
                background-color: #2E5B88;
                border-color: #5DADE2;
            }
        """)
        if on_toggle_bp:
            self.chk_bp.toggled.connect(on_toggle_bp)

        f_layout.addWidget(self.chk_bp)
        footer_action = QWidgetAction(self)
        footer_action.setDefaultWidget(footer)
        self.addAction(footer_action)

    def _on_set_clicked(self, set_key: str):
        self.close()
        if self.on_select:
            self.on_select(set_key)
