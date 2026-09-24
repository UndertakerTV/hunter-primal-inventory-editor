"""
Player & World Settings View for theHunter: Primal Savegame Editor.
Orchestrates player attributes, unlocked blueprints, world settings, and savegame file info cards.
"""
from typing import Dict, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from .player_attributes_card import PlayerAttributesCard
from .savegame_info_card import SavegameInfoCard
from .unlocked_items_card import KNOWN_UNLOCKABLE_ITEMS, UnlockedItemsCard
from .world_environment_card import WorldEnvironmentCard


class PlayerWorldSettingsView(QWidget):
    """
    Dashboard view for player attributes, unlocked items, world environment, and savegame info.
    """

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.inventory_manager = inventory_manager

        self._init_ui()

    def _init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("background-color: #12151A;")

        container = QWidget()
        container.setStyleSheet("background-color: #12151A;")
        grid_layout = QGridLayout(container)
        grid_layout.setContentsMargins(16, 16, 16, 16)
        grid_layout.setSpacing(16)

        # 4 Cards
        self.card_player = PlayerAttributesCard(self.inventory_manager, self)
        self.card_unlocked = UnlockedItemsCard(self.inventory_manager, self)
        self.card_world = WorldEnvironmentCard(self.inventory_manager, self)
        self.card_savegame = SavegameInfoCard(self.inventory_manager, self)

        # Connect signals
        self.card_player.data_changed.connect(self.data_changed)
        self.card_unlocked.data_changed.connect(self.data_changed)
        self.card_world.data_changed.connect(self.data_changed)
        self.card_savegame.data_changed.connect(self.data_changed)

        # Direct property aliases for test and caller compatibility
        self.spn_tokens: QSpinBox = self.card_player.spn_tokens
        self.spn_xp: QDoubleSpinBox = self.card_player.spn_xp
        self.spn_health: QDoubleSpinBox = self.card_player.spn_health
        self.spn_rocks: QSpinBox = self.card_player.spn_rocks
        self.chk_seen_intro: QCheckBox = self.card_player.chk_seen_intro

        self.unlocked_checkboxes: Dict[int, QCheckBox] = self.card_unlocked.unlocked_checkboxes
        self.kill_spinboxes: Dict[str, QSpinBox] = {}

        self.spn_time: QDoubleSpinBox = self.card_world.spn_time
        self.slider_time: QSlider = self.card_world.slider_time
        self.spn_severity: QDoubleSpinBox = self.card_world.spn_severity
        self.slider_severity: QSlider = self.card_world.slider_severity

        # Action button aliases for compatibility
        self.btn_maximize_all: QPushButton = self.card_player.btn_maximize_all
        self.card_savegame.btn_maximize_all = self.card_player.btn_maximize_all

        # Grid placement: 2x2
        grid_layout.addWidget(self.card_player, 0, 0)
        grid_layout.addWidget(self.card_unlocked, 0, 1)
        grid_layout.addWidget(self.card_world, 1, 0)
        grid_layout.addWidget(self.card_savegame, 1, 1)

        grid_layout.setColumnStretch(0, 1)
        grid_layout.setColumnStretch(1, 1)
        grid_layout.setRowStretch(0, 1)
        grid_layout.setRowStretch(1, 1)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def update_view_from_manager(self):
        """Update all 4 dashboard cards from loaded inventory manager savegame data."""
        self.card_player.update_from_manager()
        self.card_unlocked.update_from_manager()
        self.card_world.update_from_manager()
        self.card_savegame.update_from_manager()
