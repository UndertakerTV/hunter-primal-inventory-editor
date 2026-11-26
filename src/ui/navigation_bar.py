"""
NavigationBar: top navigation header with tab switcher and quick actions (Presets, Clear).
"""
from typing import Optional
from PyQt6.QtCore import QSize, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QWidget,
)


class NavigationBar(QFrame):
    """Top header bar containing view tabs and quick-action buttons."""

    page_switch_requested = pyqtSignal(str)
    presets_menu_requested = pyqtSignal()
    clear_inventory_requested = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setStyleSheet("background-color: #15191F; border-bottom: 1px solid #232832; padding: 4px;")

        self._init_ui()

    def minimumSizeHint(self) -> QSize:
        return QSize(600, 36)

    def _init_ui(self):
        header_layout = QHBoxLayout(self)
        header_layout.setContentsMargins(15, 3, 15, 3)

        self.nav_button_group = QButtonGroup(self)
        self.nav_button_group.setExclusive(True)

        self.btn_nav_inventory = QPushButton("🎒  Inventar")
        self.btn_nav_inventory.setCheckable(True)
        self.btn_nav_inventory.setChecked(True)
        self.btn_nav_inventory.setToolTip("Zu Inventar & Ausrüstung wechseln (Strg+1)")
        self.nav_button_group.addButton(self.btn_nav_inventory)

        self.btn_nav_map = QPushButton("🗺  Karte && Spawnpunkte")
        self.btn_nav_map.setCheckable(True)
        self.btn_nav_map.setChecked(False)
        self.btn_nav_map.setToolTip("Zur Weltkarte & Spawnpunkt-Auswahl wechseln (Strg+2)")
        self.nav_button_group.addButton(self.btn_nav_map)

        self.btn_nav_character = QPushButton("👤  Charakter")
        self.btn_nav_character.setCheckable(True)
        self.btn_nav_character.setChecked(False)
        self.btn_nav_character.setToolTip("Zur Charakterauswahl wechseln (Strg+3)")
        self.nav_button_group.addButton(self.btn_nav_character)

        self.btn_nav_player_world = QPushButton("⚙️  Spieler && Welt")
        self.btn_nav_player_world.setCheckable(True)
        self.btn_nav_player_world.setChecked(False)
        self.btn_nav_player_world.setToolTip("Zu Spieler- & Welteinstellungen wechseln (Strg+4)")
        self.nav_button_group.addButton(self.btn_nav_player_world)

        self.btn_nav_cheats = QPushButton("⚡  Cheats")
        self.btn_nav_cheats.setCheckable(True)
        self.btn_nav_cheats.setChecked(False)
        self.btn_nav_cheats.setToolTip("Zum AOB-Trainer / Live-Cheats wechseln (Strg+5)")
        self.nav_button_group.addButton(self.btn_nav_cheats)

        nav_btn_style = """
            QPushButton {
                background-color: #1A1F27;
                color: #8C9BB0;
                border: 1px solid #2B3340;
                border-radius: 3px;
                padding: 4px 14px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #242C38;
                color: #ECEFF4;
                border-color: #4C5E78;
            }
            QPushButton:checked {
                background-color: #1F2836;
                color: #5DADE2;
                border: 1px solid #3A628A;
            }
        """
        for btn in (
            self.btn_nav_inventory,
            self.btn_nav_map,
            self.btn_nav_character,
            self.btn_nav_player_world,
            self.btn_nav_cheats,
        ):
            btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
            btn.setStyleSheet(nav_btn_style)

        self.btn_nav_inventory.clicked.connect(lambda: self.page_switch_requested.emit("inventory"))
        self.btn_nav_map.clicked.connect(lambda: self.page_switch_requested.emit("map"))
        self.btn_nav_character.clicked.connect(lambda: self.page_switch_requested.emit("character"))
        self.btn_nav_player_world.clicked.connect(lambda: self.page_switch_requested.emit("player_world"))
        self.btn_nav_cheats.clicked.connect(lambda: self.page_switch_requested.emit("cheats"))

        header_layout.addWidget(self.btn_nav_inventory)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_map)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_character)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_player_world)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_cheats)
        header_layout.addStretch()

        # Presets Button
        self.btn_presets = QPushButton("⚡ Presets ▾")
        self.btn_presets.setToolTip("Preset-Manager: Komplette Loadouts speichern & laden")
        self.btn_presets.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #2D3B4E;
                color: #B4E1EC;
                border-color: #5DADE2;
            }
        """)
        self.btn_presets.clicked.connect(self.presets_menu_requested.emit)
        header_layout.addWidget(self.btn_presets)
        header_layout.addSpacing(8)

        # Clear Entire Inventory Button
        self.btn_clear_inventory = QPushButton("🗑 Inventar leeren")
        self.btn_clear_inventory.setToolTip("Gesamtes Inventar (Ausrüstung, Kleidung, Rucksack) leeren")
        self.btn_clear_inventory.setStyleSheet("""
            QPushButton {
                background-color: #2D1B1B;
                color: #E74C3C;
                border: 1px solid #4D2626;
                border-radius: 3px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #3D2222;
                color: #FF6B6B;
                border-color: #7D3535;
            }
        """)
        self.btn_clear_inventory.clicked.connect(self.clear_inventory_requested.emit)
        header_layout.addWidget(self.btn_clear_inventory)

    def set_active_page(self, page_name: str):
        mapping = {
            "inventory": self.btn_nav_inventory,
            "map": self.btn_nav_map,
            "character": self.btn_nav_character,
            "player_world": self.btn_nav_player_world,
            "cheats": self.btn_nav_cheats,
        }
        btn = mapping.get(page_name)
        if btn:
            btn.setChecked(True)
