"""
Visual Outfit Selection Menu for the Clothing Tab.
Image-first 2-column card grid in the Hallmark Console theme (Basalt + Field Amber).
"""
import re
from typing import Callable, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from ..config import CLOTHING_SETS
from ..core.item_database import ItemDatabase
from ..theme import (
    ACCENT,
    ACCENT_SOFT,
    BG_ELEVATED,
    BG_GROUND,
    BG_INPUT,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_STRONG,
    BORDER_SUBTLE,
    FONT_UI,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
)
from .draggable_item import get_item_pixmap

SLOT_DISPLAY_ORDER = [21, 24, 18, 22, 19, 20]
_ITEM_DB = ItemDatabase()


def _clean_set_name(raw_name: str) -> str:
    """Strip redundant '(N Teile)' suffixes since the icons themselves show the pieces."""
    return re.sub(r"\s*\(\d+\s*Teile\)\s*$", "", raw_name).strip()


class OutfitItemIcon(QWidget):
    """Prominent 42x42 icon tile displaying an individual clothing piece with tooltip."""

    def __init__(self, item_id: int, size: int = 42, parent=None):
        super().__init__(parent)
        self.item_id = item_id
        self._size = size
        self.setFixedSize(size, size)
        self.pixmap: Optional[QPixmap] = get_item_pixmap(item_id)

        info = _ITEM_DB.get_item_info(item_id)
        if info:
            name = info.get("name_de", info.get("name", ""))
            cat = info.get("category", "")
            self.setToolTip(f"{name} ({cat.capitalize()}) · #{item_id}")
        else:
            self.setToolTip(f"Item #{item_id}")

    def mousePressEvent(self, event):
        event.ignore()

    def mouseReleaseEvent(self, event):
        event.ignore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        painter.setBrush(QBrush(QColor(BG_GROUND)))
        painter.setPen(QPen(QColor(BORDER_SUBTLE), 1))
        painter.drawRoundedRect(0, 0, self._size - 1, self._size - 1, 4, 4)

        if self.pixmap and not self.pixmap.isNull():
            pad = 6
            scaled = self.pixmap.scaled(
                self._size - pad,
                self._size - pad,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self._size - scaled.width()) // 2
            y = (self._size - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)


class OutfitRowWidget(QWidget):
    """
    Image-first outfit card: large clothing icons on top, clean 1-line label below.
    Uses Field Amber accent for active and hover states.
    """
    outfit_selected = pyqtSignal(str)

    def __init__(self, set_key: str, set_def: dict, is_active: bool = False, parent=None):
        super().__init__(parent)
        self.set_key = set_key
        self.set_def = set_def
        self.is_active = is_active
        self.is_hovered = False

        self.setFixedHeight(78)
        self.setMinimumWidth(244)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 8, 10, 7)
        main_layout.setSpacing(6)

        # Top: Prominent row of 42x42 clothing icons
        icons_layout = QHBoxLayout()
        icons_layout.setContentsMargins(0, 0, 0, 0)
        icons_layout.setSpacing(5)

        slots_dict = set_def.get("slots", {})
        for slot_id in SLOT_DISPLAY_ORDER:
            if slot_id in slots_dict:
                icons_layout.addWidget(OutfitItemIcon(slots_dict[slot_id], size=42, parent=self))
        icons_layout.addStretch(1)
        main_layout.addLayout(icons_layout)

        # Bottom: Clean 1-line title + subtle active indicator
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(6)

        clean_name = _clean_set_name(set_def.get("name_de", set_key))
        self.lbl_name = QLabel(clean_name)
        self.lbl_name.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.lbl_name.setStyleSheet(f"color: {ACCENT if is_active else INK_PRIMARY}; background: transparent;")
        self.lbl_name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        title_row.addWidget(self.lbl_name)
        title_row.addStretch(1)

        if is_active:
            lbl_active = QLabel("Aktiv")
            lbl_active.setStyleSheet(f"color: {ACCENT}; font-size: 10px; font-weight: 600; background: transparent;")
            lbl_active.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            title_row.addWidget(lbl_active)

        main_layout.addLayout(title_row)

    def enterEvent(self, event):
        self.is_hovered = True
        self.lbl_name.setStyleSheet(f"color: {ACCENT}; background: transparent;")
        self.update()

    def leaveEvent(self, event):
        self.is_hovered = False
        self.lbl_name.setStyleSheet(f"color: {ACCENT if self.is_active else INK_PRIMARY}; background: transparent;")
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.outfit_selected.emit(self.set_key)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.is_active:
            bg = QColor(ACCENT_SOFT)
            pen = QColor(ACCENT)
            width = 1.5
        elif self.is_hovered:
            bg = QColor(BG_ELEVATED)
            pen = QColor(ACCENT)
            width = 1.2
        else:
            bg = QColor(BG_INPUT)
            pen = QColor(BORDER_DEFAULT)
            width = 1.0

        painter.setBrush(QBrush(bg))
        painter.setPen(QPen(pen, width))
        painter.drawRoundedRect(1, 1, self.width() - 2, self.height() - 2, 5, 5)


class OutfitMenu(QMenu):
    """
    Image-first 2-column Outfit Picker popup in Hallmark Console styling.
    """

    def __init__(
        self,
        active_set: Optional[str] = None,
        move_to_bp_checked: bool = True,
        on_select: Optional[Callable[[str], None]] = None,
        on_toggle_bp: Optional[Callable[[bool], None]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.on_select = on_select
        self.on_toggle_bp = on_toggle_bp

        self.setStyleSheet(
            f"QMenu {{"
            f"  background-color: {BG_SURFACE};"
            f"  border: 1px solid {BORDER_STRONG};"
            f"  padding: 6px;"
            f"}}"
            f"QMenu::separator {{"
            f"  height: 1px;"
            f"  background: {BORDER_SUBTLE};"
            f"  margin: 6px 4px;"
            f"}}"
        )

        # 1. Clean Header (sentence case, no ALL-CAPS eyebrow)
        header = QWidget(self)
        header.setStyleSheet("background: transparent;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(6, 2, 6, 4)

        lbl_head = QLabel("Outfits & Kleidungssets", header)
        lbl_head.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        lbl_head.setStyleSheet(f"color: {INK_PRIMARY}; background: transparent;")
        h_layout.addWidget(lbl_head)
        h_layout.addStretch(1)

        lbl_sub = QLabel("1-Klick anlegen", header)
        lbl_sub.setStyleSheet(f"color: {INK_MUTED}; font-size: 10px; background: transparent;")
        h_layout.addWidget(lbl_sub)

        header_action = QWidgetAction(self)
        header_action.setDefaultWidget(header)
        self.addAction(header_action)
        self.addSeparator()

        # 2. Image-First 2-Column Outfit Grid
        grid_container = QWidget(self)
        grid_container.setStyleSheet("background: transparent;")
        grid = QGridLayout(grid_container)
        grid.setContentsMargins(4, 2, 4, 2)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)

        for idx, (set_key, set_def) in enumerate(CLOTHING_SETS.items()):
            card = OutfitRowWidget(
                set_key=set_key,
                set_def=set_def,
                is_active=(active_set == set_key),
                parent=grid_container,
            )
            card.outfit_selected.connect(self._on_set_clicked)
            grid.addWidget(card, idx // 2, idx % 2)

        grid_action = QWidgetAction(self)
        grid_action.setDefaultWidget(grid_container)
        self.addAction(grid_action)
        self.addSeparator()

        # 3. Footer Toggle (Field Amber checkbox)
        footer = QWidget(self)
        footer.setStyleSheet("background: transparent;")
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(6, 2, 6, 2)

        self.chk_bp = QCheckBox("Vorherige Kleidung in Rucksack verschieben", footer)
        self.chk_bp.setChecked(move_to_bp_checked)
        self.chk_bp.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_bp.setStyleSheet(f"""
            QCheckBox {{
                color: {INK_SECONDARY};
                font-family: {FONT_UI};
                font-size: 11px;
                spacing: 8px;
            }}
            QCheckBox:hover {{
                color: {INK_PRIMARY};
            }}
            QCheckBox::indicator {{
                width: 14px;
                height: 14px;
                background-color: {BG_INPUT};
                border: 1px solid {BORDER_STRONG};
                border-radius: 3px;
            }}
            QCheckBox::indicator:hover {{
                border-color: {ACCENT};
            }}
            QCheckBox::indicator:checked {{
                background-color: {ACCENT};
                border-color: {ACCENT};
            }}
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
