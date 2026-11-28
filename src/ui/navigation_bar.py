"""
NavigationBar: Clean 4-tab Console header with balanced proportions,
context-aware Inventory actions, Save button, and compact Live/Save status pill.
"""
from typing import Optional
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from ..theme import (
    ACCENT,
    BG_ELEVATED,
    BG_GROUND,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_SUBTLE,
    FONT_MONO,
    FONT_UI,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
    LIVE,
    LIVE_BORDER,
    LIVE_HOVER,
    LIVE_SOFT,
    button_danger_qss,
    button_primary_qss,
    button_secondary_qss,
)


class NavigationBar(QFrame):
    """Top header bar with 4 flat tabs, context-aware inventory actions, Save, and compact status pill."""

    page_switch_requested = pyqtSignal(str)
    presets_menu_requested = pyqtSignal()
    clear_inventory_requested = pyqtSignal()
    save_requested = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("navBar")
        self.setFixedHeight(42)
        self.setStyleSheet(
            f"QFrame#navBar {{"
            f"  background-color: {BG_SURFACE};"
            f"  border-bottom: 1px solid {BORDER_DEFAULT};"
            f"}}"
        )
        self._init_ui()

    def minimumSizeHint(self) -> QSize:
        return QSize(640, 42)

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(2)

        self.nav_button_group = QButtonGroup(self)
        self.nav_button_group.setExclusive(True)

        tab_qss = f"""
            QPushButton {{
                background-color: transparent;
                color: {INK_SECONDARY};
                border: none;
                border-bottom: 2px solid transparent;
                border-radius: 0px;
                padding: 10px 14px 8px 14px;
                font-family: {FONT_UI};
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                color: {INK_PRIMARY};
                background-color: {BG_ELEVATED};
            }}
            QPushButton:checked {{
                color: {INK_PRIMARY};
                font-weight: 600;
                border-bottom: 2px solid {ACCENT};
                background-color: transparent;
            }}
        """

        self.btn_nav_inventory = QPushButton("Inventar")
        self.btn_nav_inventory.setCheckable(True)
        self.btn_nav_inventory.setChecked(True)
        self.btn_nav_inventory.setToolTip("Inventar & Ausrüstung (Strg+1)")

        self.btn_nav_map = QPushButton("Karte")
        self.btn_nav_map.setCheckable(True)
        self.btn_nav_map.setToolTip("Weltkarte, Live-Radar & Spawnpunkte (Strg+2)")

        self.btn_nav_profile = QPushButton("Profil")
        self.btn_nav_profile.setCheckable(True)
        self.btn_nav_profile.setToolTip("Charakter, Attribute, Baupläne & Savegame (Strg+3)")

        self.btn_nav_cheats = QPushButton("Live-Cheats")
        self.btn_nav_cheats.setCheckable(True)
        self.btn_nav_cheats.setToolTip("Live-Cheats, Dino-ESP & Live-Weltsteuerung (Strg+4)")

        # Backward-compatibility aliases
        self.btn_nav_character = self.btn_nav_profile
        self.btn_nav_player_world = self.btn_nav_profile

        for btn, page in (
            (self.btn_nav_inventory, "inventory"),
            (self.btn_nav_map, "map"),
            (self.btn_nav_profile, "profile"),
            (self.btn_nav_cheats, "cheats"),
        ):
            btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(tab_qss)
            self.nav_button_group.addButton(btn)
            btn.clicked.connect(lambda _=False, p=page: self.page_switch_requested.emit(p))
            layout.addWidget(btn)

        layout.addStretch(1)

        # Context-aware Inventory actions (visible only on Inventory tab)
        self.inventory_actions_widget = QWidget(self)
        self.inventory_actions_widget.setStyleSheet("background: transparent;")
        inv_act_lay = QHBoxLayout(self.inventory_actions_widget)
        inv_act_lay.setContentsMargins(0, 0, 0, 0)
        inv_act_lay.setSpacing(6)

        self.btn_presets = QPushButton("Presets ▾")
        self.btn_presets.setFixedHeight(26)
        self.btn_presets.setToolTip("Loadout-Presets speichern & laden")
        self.btn_presets.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_presets.setStyleSheet(button_secondary_qss(padding="0px 10px", font_size=11))
        self.btn_presets.clicked.connect(self.presets_menu_requested.emit)
        inv_act_lay.addWidget(self.btn_presets)

        self.btn_clear_inventory = QPushButton("Inventar leeren")
        self.btn_clear_inventory.setFixedHeight(26)
        self.btn_clear_inventory.setToolTip("Gesamtes Inventar (Ausrüstung, Kleidung, Rucksack) leeren")
        self.btn_clear_inventory.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_inventory.setStyleSheet(button_danger_qss(padding="0px 10px", font_size=11))
        self.btn_clear_inventory.clicked.connect(self.clear_inventory_requested.emit)
        inv_act_lay.addWidget(self.btn_clear_inventory)

        sep = QFrame()
        sep.setFixedSize(1, 16)
        sep.setStyleSheet(f"background-color: {BORDER_DEFAULT}; border: none; margin: 0 2px;")
        inv_act_lay.addWidget(sep)

        layout.addWidget(self.inventory_actions_widget)
        layout.addSpacing(4)

        # Save Button (before status pill, uniform 26px height)
        self.btn_save = QPushButton("Speichern")
        self.btn_save.setFixedHeight(26)
        self.btn_save.setToolTip("Änderungen speichern (Strg+S)")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setStyleSheet(button_secondary_qss(padding="0px 12px", font_size=11))
        self.btn_save.clicked.connect(self.save_requested.emit)
        layout.addWidget(self.btn_save)
        layout.addSpacing(8)

        # Compact uniform-height status pill at far right
        self.lbl_status_pill = QLabel("Savegame")
        self.lbl_status_pill.setFixedHeight(26)
        self.lbl_status_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status_pill.setStyleSheet(
            f"background-color: {BG_GROUND}; color: {INK_MUTED};"
            f"border: 1px solid {BORDER_SUBTLE}; border-radius: 4px;"
            f"padding: 0px 9px; font-family: {FONT_MONO}; font-size: 11px;"
        )
        layout.addWidget(self.lbl_status_pill)

    def set_active_page(self, page_name: str):
        mapping = {
            "inventory": self.btn_nav_inventory,
            "map": self.btn_nav_map,
            "profile": self.btn_nav_profile,
            "character": self.btn_nav_profile,
            "player_world": self.btn_nav_profile,
            "cheats": self.btn_nav_cheats,
        }
        btn = mapping.get(page_name)
        if btn:
            btn.setChecked(True)
        self.inventory_actions_widget.setVisible(page_name == "inventory")

    def set_connection_status(self, live_mode: bool, label: str, modified: bool = False):
        """Update the compact status pill and save button emphasis."""
        if live_mode:
            self.lbl_status_pill.setText("● Live")
            self.lbl_status_pill.setToolTip(f"Verbunden mit laufendem Spiel: {label}")
            self.lbl_status_pill.setStyleSheet(
                f"background-color: {LIVE_SOFT}; color: {LIVE_HOVER};"
                f"border: 1px solid {LIVE_BORDER}; border-radius: 4px;"
                f"padding: 0px 9px; font-family: {FONT_MONO}; font-size: 11px; font-weight: 600;"
            )
        else:
            short_lbl = label if len(label) <= 18 else label[:15] + "…"
            self.lbl_status_pill.setText(short_lbl)
            self.lbl_status_pill.setToolTip(f"Aktive Savegame-Datei: {label}")
            self.lbl_status_pill.setStyleSheet(
                f"background-color: {BG_GROUND}; color: {INK_MUTED};"
                f"border: 1px solid {BORDER_SUBTLE}; border-radius: 4px;"
                f"padding: 0px 9px; font-family: {FONT_MONO}; font-size: 11px;"
            )

        if modified:
            self.btn_save.setText("Speichern *")
            self.btn_save.setStyleSheet(button_primary_qss(padding="0px 12px", font_size=11))
        else:
            self.btn_save.setText("Speichern")
            self.btn_save.setStyleSheet(button_secondary_qss(padding="0px 12px", font_size=11))
