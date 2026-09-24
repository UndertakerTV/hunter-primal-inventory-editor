"""
HuntStatisticsCard: UI component for viewing and modifying dinosaur kill statistics.
"""
from typing import Dict, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from .card_frame import CardFrame

DINO_CONFIG = [
    ("t_rex", "Tyrannosaurus Rex", "🦖", "#E06C75"),
    ("t_rex_primal", "T-Rex Primal (Apex)", "👑", "#E5C07B"),
    ("triceratops", "Triceratops", "🦏", "#98C379"),
    ("utahraptor", "Utahraptor", "🦅", "#61AFEF"),
    ("velociraptor", "Velociraptor", "🦎", "#D19A66"),
    ("quetzalcoatlus", "Quetzalcoatlus", "🪽", "#C678DD"),
]


class HuntStatisticsCard(CardFrame):
    """Card D: Dinosaur Hunt Statistics & Kills."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("🦖  Jagdstatistiken & Dinosaurier-Abschüsse", parent)
        self.inventory_manager = inventory_manager
        self.kill_spinboxes: Dict[str, QSpinBox] = {}
        self._init_ui()

    def _init_ui(self):
        # Header actions
        btn_reset_kills = QPushButton("Zähler auf 0")
        btn_reset_kills.setStyleSheet("""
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
        btn_reset_kills.clicked.connect(self._reset_all_kills)
        self.header_actions_layout.addWidget(btn_reset_kills)

        btn_boost_kills = QPushButton("🏆 Meister-Jäger (+100)")
        btn_boost_kills.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #E5C07B;
                border: 1px solid #483C25;
                border-radius: 3px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2D3A4E; color: #F8D88A; }
        """)
        btn_boost_kills.clicked.connect(self._boost_all_kills)
        self.header_actions_layout.addWidget(btn_boost_kills)

        btn_all_999 = QPushButton("Alle auf 999")
        btn_all_999.setStyleSheet("""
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
        btn_all_999.clicked.connect(lambda: self._set_all_kills(999))
        self.header_actions_layout.addWidget(btn_all_999)

        # Content list
        vbox = QVBoxLayout()
        vbox.setSpacing(8)

        btn_small_style = """
            QPushButton {
                background-color: #1A1F27;
                color: #D8DEE9;
                border: 1px solid #2B3340;
                border-radius: 3px;
                padding: 2px 6px;
                font-size: 11px;
            }
            QPushButton:hover { background-color: #242C38; border-color: #4C5E78; }
        """

        for dino_key, dino_name, emoji, color_hex in DINO_CONFIG:
            row = QHBoxLayout()
            row.setSpacing(8)

            lbl_icon = QLabel(emoji)
            lbl_icon.setFixedWidth(24)
            lbl_icon.setStyleSheet("font-size: 16px;")

            lbl_name = QLabel(dino_name)
            lbl_name.setFixedWidth(160)
            lbl_name.setStyleSheet(f"color: {color_hex}; font-weight: bold; font-size: 12px;")

            spn = QSpinBox()
            spn.setRange(0, 999999)
            spn.setFixedWidth(80)
            spn.valueChanged.connect(lambda val, k=dino_key: self._on_kill_changed(k, val))
            self.kill_spinboxes[dino_key] = spn

            btn_p1 = QPushButton("+1")
            btn_p1.setStyleSheet(btn_small_style)
            btn_p1.setFixedWidth(32)
            btn_p1.clicked.connect(lambda _, s=spn: s.setValue(s.value() + 1))

            btn_p10 = QPushButton("+10")
            btn_p10.setStyleSheet(btn_small_style)
            btn_p10.setFixedWidth(38)
            btn_p10.clicked.connect(lambda _, s=spn: s.setValue(s.value() + 10))

            btn_p100 = QPushButton("+100")
            btn_p100.setStyleSheet(btn_small_style)
            btn_p100.setFixedWidth(46)
            btn_p100.clicked.connect(lambda _, s=spn: s.setValue(s.value() + 100))

            btn_max = QPushButton("Max (9999)")
            btn_max.setStyleSheet(btn_small_style)
            btn_max.clicked.connect(lambda _, s=spn: s.setValue(9999))

            row.addWidget(lbl_icon)
            row.addWidget(lbl_name)
            row.addWidget(spn)
            row.addWidget(btn_p1)
            row.addWidget(btn_p10)
            row.addWidget(btn_p100)
            row.addWidget(btn_max)
            row.addStretch()

            vbox.addLayout(row)

        self.content_layout.addLayout(vbox)

    def update_from_manager(self):
        kills = self.inventory_manager.kill_stats
        for k, spn in self.kill_spinboxes.items():
            spn.blockSignals(True)
            spn.setValue(kills.get(k, 0))
            spn.blockSignals(False)

    def _on_kill_changed(self, dino_key: str, val: int):
        self.inventory_manager.set_kill_count(dino_key, val)
        self.data_changed.emit()

    def _set_all_kills(self, val: int):
        for k, spn in self.kill_spinboxes.items():
            spn.setValue(val)
        self.data_changed.emit()

    def _boost_all_kills(self):
        for k, spn in self.kill_spinboxes.items():
            spn.setValue(spn.value() + 100)
        self.data_changed.emit()

    def _reset_all_kills(self):
        for k, spn in self.kill_spinboxes.items():
            spn.setValue(0)
        self.data_changed.emit()
