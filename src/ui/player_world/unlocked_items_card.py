"""
UnlockedItemsCard: UI component for managing unlocked crafting blueprints and items.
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
from .card_frame import CardFrame, CompactLabel

KNOWN_UNLOCKABLE_ITEMS = [
    (1017, "Versorgungskapsel-Sender", "Ausrüstung / Transmitter", "assets/icons/item_1017.png"),
    (1008, "Taktische Axt", "Nahkampf / Raven Axe", "assets/icons/item_1008.png"),
    (1016, "Jagd-Armbrust", "Waffe / Crossbow", "assets/icons/item_1016.png"),
    (1019, "Armbrustbolzen", "Munition / Crossbow Bolts", "assets/icons/item_1019.png"),
    (1009, "5.56 Sturmgewehr", "Waffe / Assault Rifle", "assets/icons/item_1009.png"),
    (1010, "5.56 Sturmgewehrmunition", "Munition / 5.56mm Ammo", "assets/icons/item_1010.png"),
    (1018, "T-Rex Duftdrüse", "Verbrauchsgut / Scent Gland", "assets/icons/item_1018.png"),
]


class BlueprintRowFrame(QFrame):
    """Interactive card row for a blueprint item with hover and active state styling."""

    def __init__(self, chk: QCheckBox, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.chk = chk
        self.setObjectName("BlueprintRowFrame")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style(chk.isChecked())
        chk.toggled.connect(self._update_style)

    def _update_style(self, checked: bool):
        if checked:
            self.setStyleSheet("""
                QFrame#BlueprintRowFrame {
                    background-color: #152220;
                    border: 1px solid #285A48;
                    border-radius: 4px;
                }
                QFrame#BlueprintRowFrame:hover {
                    background-color: #1A2A27;
                    border-color: #3B7D66;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame#BlueprintRowFrame {
                    background-color: #151921;
                    border: 1px solid #242B38;
                    border-radius: 4px;
                }
                QFrame#BlueprintRowFrame:hover {
                    background-color: #1A1F29;
                    border-color: #354054;
                }
            """)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # If clicked on the row frame rather than directly on the checkbox indicator, toggle it
            child = self.childAt(event.pos())
            if child is not self.chk:
                self.chk.toggle()
        super().mousePressEvent(event)

    def minimumSizeHint(self) -> QSize:
        return QSize(160, 48)


class UnlockedItemsCard(CardFrame):
    """Card B: Unlocked Blueprints & Items with padded mini-cards, 36x36 px icons, and formatted entries."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("🔓  Freigeschaltete Baupläne & Items", parent)
        self.inventory_manager = inventory_manager
        self.unlocked_checkboxes: Dict[int, QCheckBox] = {}
        self._init_ui()

    def _init_ui(self):
        # Header actions with ample padding and distinct styling
        btn_unlock_all = QPushButton("🔓  Alle freischalten")
        btn_unlock_all.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 4px 10px;
                font-size: 11px;
                font-weight: bold;
                font-family: 'Segoe UI';
            }
            QPushButton:hover {
                background-color: #2D3B4E;
                color: #B4E1EC;
                border-color: #5DADE2;
            }
        """)
        btn_unlock_all.clicked.connect(self._on_unlock_all_clicked)
        self.header_actions_layout.addWidget(btn_unlock_all)

        btn_lock_all = QPushButton("🔒  Alle sperren")
        btn_lock_all.setStyleSheet("""
            QPushButton {
                background-color: #2D1F23;
                color: #BF616A;
                border: 1px solid #4E353B;
                border-radius: 3px;
                padding: 4px 10px;
                font-size: 11px;
                font-weight: bold;
                font-family: 'Segoe UI';
            }
            QPushButton:hover {
                background-color: #3D292F;
                color: #D08770;
                border-color: #BF616A;
            }
        """)
        btn_lock_all.clicked.connect(self._on_lock_all_clicked)
        self.header_actions_layout.addWidget(btn_lock_all)

        # Content 2-column grid
        grid = QGridLayout()
        grid.setSpacing(6)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        for idx, (item_id, name, desc, icon_rel) in enumerate(KNOWN_UNLOCKABLE_ITEMS):
            row = idx // 2
            col = idx % 2

            # Checkbox
            chk = QCheckBox()
            chk.setToolTip(f"{name} (ID: {item_id})\n{desc}")
            chk.setFixedWidth(18)
            chk.setStyleSheet("QCheckBox::indicator { width: 15px; height: 15px; }")
            chk.setCursor(Qt.CursorShape.PointingHandCursor)
            chk.toggled.connect(lambda checked, iid=item_id: self._on_item_toggled(iid, checked))
            self.unlocked_checkboxes[item_id] = chk

            # Row container frame
            row_frame = BlueprintRowFrame(chk)
            chk.row_frame = row_frame
            row_frame.setToolTip(f"{name} (ID: {item_id})\n{desc}\nKlicken zum Freischalten/Sperren")

            # Icon Box: 40x40 container with 36x36 px scaled icon
            icon_frame = QFrame()
            icon_frame.setFixedSize(40, 40)
            icon_frame.setStyleSheet("""
                QFrame {
                    background-color: #101318;
                    border: 1px solid #28303E;
                    border-radius: 4px;
                }
            """)
            icon_layout = QHBoxLayout(icon_frame)
            icon_layout.setContentsMargins(0, 0, 0, 0)
            icon_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            icon_lbl = QLabel()
            icon_lbl.setStyleSheet("background: transparent; border: none;")
            icon_path = BASE_DIR / icon_rel
            if icon_path.exists():
                pix = QPixmap(str(icon_path)).scaled(
                    36, 36, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                icon_lbl.setPixmap(pix)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_layout.addWidget(icon_lbl)

            # Text labels: Name bold + [ID xxxx], subtitle desc below
            text_layout = QVBoxLayout()
            text_layout.setContentsMargins(0, 0, 0, 0)
            text_layout.setSpacing(2)

            lbl_title = CompactLabel(
                f"<span style='color: #ECEFF4; font-weight: bold; font-size: 11px;'>{name}</span>"
                f"&nbsp;&nbsp;<span style='color: #7E8C9E; font-size: 10px; font-family: Consolas, monospace;'>[ID {item_id}]</span>"
            )
            lbl_title.setTextFormat(Qt.TextFormat.RichText)
            lbl_title.setStyleSheet("background: transparent; border: none;")

            lbl_desc = CompactLabel(desc)
            lbl_desc.setStyleSheet("color: #7E8C9E; font-size: 10px; background: transparent; border: none;")

            text_layout.addWidget(lbl_title)
            text_layout.addWidget(lbl_desc)

            # Assemble row layout
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(6, 4, 8, 4)
            row_layout.setSpacing(6)
            row_layout.addWidget(chk)
            row_layout.addWidget(icon_frame)
            row_layout.addLayout(text_layout, 1)

            grid.addWidget(row_frame, row, col)

        self.content_layout.addLayout(grid)

    def update_from_manager(self):
        unlocked = set(self.inventory_manager.unlocked_items)
        for iid, chk in self.unlocked_checkboxes.items():
            chk.blockSignals(True)
            chk.setChecked(iid in unlocked)
            chk.blockSignals(False)
            if hasattr(chk, "row_frame") and chk.row_frame:
                chk.row_frame._update_style(iid in unlocked)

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
