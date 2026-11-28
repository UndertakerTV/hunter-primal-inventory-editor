"""
UnlockedItemsCard: Image-first visual tile grid for unlocked crafting blueprints.
Large item artwork leads each tile; minimal 1-line title below.
"""
from typing import Dict, Optional
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...config import BASE_DIR
from ...core.inventory_manager import InventoryManager
from ..theme import (
    BG_ELEVATED,
    BG_INPUT,
    BORDER_DEFAULT,
    BORDER_STRONG,
    FONT_MONO,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
    LIVE,
    LIVE_BORDER,
    LIVE_SOFT,
    RADIUS_CONTROL,
    button_danger_qss,
    button_secondary_qss,
)
from .card_frame import CardFrame, CompactLabel

KNOWN_UNLOCKABLE_ITEMS = [
    (1017, "Kapsel-Sender", "Ausrüstung / Versorgungskapsel-Sender", "assets/icons/item_1017.png"),
    (1008, "Taktische Axt", "Nahkampf / Raven Axe", "assets/icons/item_1008.png"),
    (1016, "Jagd-Armbrust", "Waffe / Crossbow", "assets/icons/item_1016.png"),
    (1019, "Armbrustbolzen", "Munition / Crossbow Bolts", "assets/icons/item_1019.png"),
    (1009, "5.56 Sturmgewehr", "Waffe / Assault Rifle", "assets/icons/item_1009.png"),
    (1010, "5.56 Munition", "Munition / 5.56mm Ammo", "assets/icons/item_1010.png"),
    (1018, "T-Rex Duftdrüse", "Verbrauchsgut / Scent Gland", "assets/icons/item_1018.png"),
]


class BlueprintRowFrame(QFrame):
    """Image-first clickable tile for a blueprint item."""

    def __init__(self, chk: QCheckBox, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.chk = chk
        self.setObjectName("BlueprintTile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style(chk.isChecked())
        chk.toggled.connect(self._update_style)

    def _update_style(self, checked: bool):
        if checked:
            self.setStyleSheet(
                f"QFrame#BlueprintTile {{"
                f"  background-color: {LIVE_SOFT};"
                f"  border: 1px solid {LIVE};"
                f"  border-radius: {RADIUS_CONTROL}px;"
                f"}}"
                f"QFrame#BlueprintTile:hover {{"
                f"  background-color: #1D3133;"
                f"  border-color: {LIVE};"
                f"}}"
            )
        else:
            self.setStyleSheet(
                f"QFrame#BlueprintTile {{"
                f"  background-color: {BG_INPUT};"
                f"  border: 1px solid {BORDER_DEFAULT};"
                f"  border-radius: {RADIUS_CONTROL}px;"
                f"}}"
                f"QFrame#BlueprintTile:hover {{"
                f"  background-color: {BG_ELEVATED};"
                f"  border-color: {BORDER_STRONG};"
                f"}}"
            )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.pos())
            if child is not self.chk:
                self.chk.toggle()
        super().mousePressEvent(event)

    def minimumSizeHint(self) -> QSize:
        return QSize(120, 108)


class UnlockedItemsCard(CardFrame):
    """Unlocked Blueprints as an image-first 4-column visual grid."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("Freigeschaltete Baupläne", parent)
        self.inventory_manager = inventory_manager
        self.unlocked_checkboxes: Dict[int, QCheckBox] = {}
        self._init_ui()

    def _init_ui(self):
        self.lbl_count = QLabel(f"0 / {len(KNOWN_UNLOCKABLE_ITEMS)}")
        self.lbl_count.setStyleSheet(
            f"color: {INK_MUTED}; font-family: {FONT_MONO}; font-size: 11px; margin-right: 6px;"
        )
        self.header_actions_layout.addWidget(self.lbl_count)

        btn_unlock_all = QPushButton("Alle aktivieren")
        btn_unlock_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_unlock_all.setStyleSheet(button_secondary_qss(padding="3px 9px", font_size=11))
        btn_unlock_all.clicked.connect(self._on_unlock_all_clicked)
        self.header_actions_layout.addWidget(btn_unlock_all)

        btn_lock_all = QPushButton("Alle sperren")
        btn_lock_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_lock_all.setStyleSheet(button_danger_qss(padding="3px 9px", font_size=11))
        btn_lock_all.clicked.connect(self._on_lock_all_clicked)
        self.header_actions_layout.addWidget(btn_lock_all)

        self.content_layout.setContentsMargins(14, 12, 14, 14)
        self.content_layout.setSpacing(0)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        cols = 4
        for c in range(cols):
            grid.setColumnStretch(c, 1)

        for idx, (item_id, name, desc, icon_rel) in enumerate(KNOWN_UNLOCKABLE_ITEMS):
            r = idx // cols
            c = idx % cols

            chk = QCheckBox()
            chk.setFixedSize(16, 16)
            chk.setCursor(Qt.CursorShape.PointingHandCursor)
            chk.toggled.connect(lambda checked, iid=item_id: self._on_item_toggled(iid, checked))
            self.unlocked_checkboxes[item_id] = chk

            tile = BlueprintRowFrame(chk)
            chk.row_frame = tile
            tile.setToolTip(f"{name} (#{item_id})\n{desc}\nKlicken zum Freischalten/Sperren")

            t_lay = QVBoxLayout(tile)
            t_lay.setContentsMargins(8, 7, 8, 8)
            t_lay.setSpacing(6)

            # Top row: subtle status checkbox in top-right
            top_row = QHBoxLayout()
            top_row.setContentsMargins(0, 0, 0, 0)
            top_row.addStretch(1)
            top_row.addWidget(chk)
            t_lay.addLayout(top_row)

            # Large centered item artwork
            icon_lbl = QLabel()
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_lbl.setFixedHeight(64)
            icon_lbl.setStyleSheet("background: transparent; border: none;")
            icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            icon_path = BASE_DIR / icon_rel
            if icon_path.exists():
                pix = QPixmap(str(icon_path)).scaled(
                    112, 62, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                icon_lbl.setPixmap(pix)
            t_lay.addWidget(icon_lbl)

            # Compact 1-line title centered below image
            lbl_title = CompactLabel(name)
            lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_title.setStyleSheet(
                f"color: {INK_PRIMARY}; font-weight: 500; font-size: 11px; background: transparent; border: none;"
            )
            t_lay.addWidget(lbl_title)

            grid.addWidget(tile, r, c)

        self.content_layout.addLayout(grid)
        self.content_layout.addStretch(1)

    def _refresh_count(self):
        active = sum(1 for chk in self.unlocked_checkboxes.values() if chk.isChecked())
        self.lbl_count.setText(f"{active} / {len(KNOWN_UNLOCKABLE_ITEMS)}")

    def update_from_manager(self):
        unlocked = set(self.inventory_manager.unlocked_items)
        for iid, chk in self.unlocked_checkboxes.items():
            chk.blockSignals(True)
            chk.setChecked(iid in unlocked)
            chk.blockSignals(False)
            if hasattr(chk, "row_frame") and chk.row_frame:
                chk.row_frame._update_style(iid in unlocked)
        self._refresh_count()

    def _on_item_toggled(self, item_id: int, checked: bool):
        if checked:
            self.inventory_manager.unlock_item(item_id)
        else:
            self.inventory_manager.lock_item(item_id)
        self._refresh_count()
        self.data_changed.emit()

    def _on_unlock_all_clicked(self):
        all_ids = [iid for iid, _, _, _ in KNOWN_UNLOCKABLE_ITEMS]
        self.inventory_manager.unlock_all_items(all_ids)
        self.update_from_manager()
        self.data_changed.emit()

    def _on_lock_all_clicked(self):
        self.inventory_manager.lock_all_items()
        self.update_from_manager()
        self.data_changed.emit()
