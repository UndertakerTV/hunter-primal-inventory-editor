"""
UnlockedItemsCard: UI component for managing unlocked crafting blueprints and items.
"""
from typing import Dict, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from ...config import BASE_DIR
from ...core.inventory_manager import InventoryManager
from .card_frame import CardFrame

KNOWN_UNLOCKABLE_ITEMS = [
    (1017, "Versorgungskapsel-Sender", "Ausrüstung / Transmitter", "assets/icons/item_1017.png"),
    (1008, "Taktische Axt", "Nahkampf / Raven Axe", "assets/icons/item_1008.png"),
    (1016, "Jagd-Armbrust", "Waffe / Crossbow", "assets/icons/item_1016.png"),
    (1019, "Armbrustbolzen", "Munition / Crossbow Bolts", "assets/icons/item_1019.png"),
    (1009, "5.56 Sturmgewehr", "Waffe / Assault Rifle", "assets/icons/item_1009.png"),
    (1010, "5.56 Sturmgewehrmunition", "Munition / 5.56mm Ammo", "assets/icons/item_1010.png"),
    (1018, "T-Rex Duftdrüse", "Verbrauchsgut / Scent Gland", "assets/icons/item_1018.png"),
]


class UnlockedItemsCard(CardFrame):
    """Card B: Unlocked Blueprints & Items."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("🔓  Freigeschaltete Baupläne & Items", parent)
        self.inventory_manager = inventory_manager
        self.unlocked_checkboxes: Dict[int, QCheckBox] = {}
        self._init_ui()

    def _init_ui(self):
        # Header actions
        btn_unlock_all = QPushButton("Alle freischalten")
        btn_unlock_all.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2D3B4E; color: #B4E1EC; border-color: #5DADE2; }
        """)
        btn_unlock_all.clicked.connect(self._on_unlock_all_clicked)
        self.header_actions_layout.addWidget(btn_unlock_all)

        btn_lock_all = QPushButton("Alle sperren")
        btn_lock_all.setStyleSheet("""
            QPushButton {
                background-color: #2D1F23;
                color: #BF616A;
                border: 1px solid #4E353B;
                border-radius: 3px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #3D292F; color: #D08770; border-color: #BF616A; }
        """)
        btn_lock_all.clicked.connect(self._on_lock_all_clicked)
        self.header_actions_layout.addWidget(btn_lock_all)

        # Content grid
        grid = QGridLayout()
        grid.setSpacing(8)

        for idx, (item_id, name, desc, icon_rel) in enumerate(KNOWN_UNLOCKABLE_ITEMS):
            row = idx // 2
            col = (idx % 2) * 2

            icon_lbl = QLabel()
            icon_lbl.setFixedSize(28, 28)
            icon_lbl.setStyleSheet("background-color: #1A1F27; border: 1px solid #2B3340; border-radius: 3px;")
            icon_path = BASE_DIR / icon_rel
            if icon_path.exists():
                pix = QPixmap(str(icon_path)).scaled(
                    24, 24, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                icon_lbl.setPixmap(pix)
                icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

            chk = QCheckBox(f"{name} (#{item_id})")
            chk.setToolTip(f"{desc}\nID: {item_id}")
            chk.setStyleSheet("""
                QCheckBox {
                    color: #D8DEE9;
                    font-size: 11px;
                }
                QCheckBox::indicator {
                    width: 14px;
                    height: 14px;
                }
            """)
            chk.toggled.connect(lambda checked, iid=item_id: self._on_item_toggled(iid, checked))
            self.unlocked_checkboxes[item_id] = chk

            item_box = QHBoxLayout()
            item_box.setSpacing(6)
            item_box.addWidget(icon_lbl)
            item_box.addWidget(chk)
            item_box.addStretch()

            grid.addLayout(item_box, row, col // 2)

        self.content_layout.addLayout(grid)

    def update_from_manager(self):
        unlocked = set(self.inventory_manager.unlocked_items)
        for iid, chk in self.unlocked_checkboxes.items():
            chk.blockSignals(True)
            chk.setChecked(iid in unlocked)
            chk.blockSignals(False)

    def _on_item_toggled(self, item_id: int, checked: bool):
        if checked:
            self.inventory_manager.unlock_item(item_id)
        else:
            self.inventory_manager.lock_item(item_id)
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
