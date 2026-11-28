"""
Unified Profile View (Tab 3) for theHunter: Primal Savegame Editor.
Combines Survivor selection, Player Attributes, Unlocked Blueprints, and Savegame Info.
World/Environment settings have been removed here since live world controls live on the Live-Cheats tab.
"""
from typing import Dict, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from ..character_select_view import CharacterSelectView
from ..theme import BG_GROUND
from .player_attributes_card import PlayerAttributesCard
from .savegame_info_card import SavegameInfoCard
from .unlocked_items_card import KNOWN_UNLOCKABLE_ITEMS, UnlockedItemsCard


class PlayerWorldSettingsView(QWidget):
    """
    Unified Profile & Savegame view:
      Top:    Survivor selector (4 avatars)
      Left:   Player Attributes + Savegame & Backups
      Right:  Unlocked Blueprints (flat hairline list)
    """

    data_changed = pyqtSignal()
    avatar_changed = pyqtSignal(int)
    status_message = pyqtSignal(str, int)

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.inventory_manager = inventory_manager
        self._init_ui()

    def set_proc_provider(self, get_proc) -> None:
        self.card_player.set_proc_provider(get_proc)

    def _init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet(f"background-color: {BG_GROUND};")

        container = QWidget()
        container.setStyleSheet(f"background-color: {BG_GROUND};")
        page_lay = QVBoxLayout(container)
        page_lay.setContentsMargins(18, 16, 18, 18)
        page_lay.setSpacing(14)

        # 1. Top Strip: Survivor / Character Selector
        self.character_view = CharacterSelectView(self.inventory_manager, container)
        self.character_view.avatar_changed.connect(self.avatar_changed)
        page_lay.addWidget(self.character_view)

        # 2. Bottom 2-Column Workbench
        cols = QHBoxLayout()
        cols.setSpacing(14)

        left_col = QVBoxLayout()
        left_col.setSpacing(14)

        self.card_player = PlayerAttributesCard(self.inventory_manager, container)
        self.card_savegame = SavegameInfoCard(self.inventory_manager, container)
        left_col.addWidget(self.card_player)
        left_col.addWidget(self.card_savegame)
        left_col.addStretch(1)

        self.card_unlocked = UnlockedItemsCard(self.inventory_manager, container)

        cols.addLayout(left_col, 5)
        cols.addWidget(self.card_unlocked, 6)
        page_lay.addLayout(cols, 1)

        # Connect signals
        self.card_player.data_changed.connect(self.data_changed)
        self.card_player.live_status_message.connect(self.status_message)
        self.card_unlocked.data_changed.connect(self.data_changed)
        self.card_savegame.data_changed.connect(self.data_changed)

        # Direct property aliases for test & caller compatibility
        self.spn_tokens: QSpinBox = self.card_player.spn_tokens
        self.spn_xp: QDoubleSpinBox = self.card_player.spn_xp
        self.spn_health: QDoubleSpinBox = self.card_player.spn_health
        self.spn_rocks: QSpinBox = self.card_player.spn_rocks
        self.chk_seen_intro: QCheckBox = self.card_player.chk_seen_intro
        self.unlocked_checkboxes: Dict[int, QCheckBox] = self.card_unlocked.unlocked_checkboxes
        self.kill_spinboxes: Dict[str, QSpinBox] = {}
        self.btn_maximize_all: QPushButton = self.card_player.btn_maximize_all
        self.card_savegame.btn_maximize_all = self.card_player.btn_maximize_all

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def update_view_from_manager(self):
        """Refresh character selection, player attributes, blueprints, and savegame metadata."""
        self.character_view.update_selection_from_manager()
        self.card_player.update_from_manager()
        self.card_unlocked.update_from_manager()
        self.card_savegame.update_from_manager()
