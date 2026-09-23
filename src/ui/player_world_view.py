"""
Player & World Settings View for theHunter: Primal Savegame Editor.
Provides controls for player stats, unlocked blueprints/items, world environment, and dino kills.
"""
from pathlib import Path
from typing import Dict, List, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget
)
from ..config import BASE_DIR
from ..core.inventory_manager import InventoryManager

KNOWN_UNLOCKABLE_ITEMS = [
    (1017, "Versorgungskapsel-Sender", "Ausrüstung / Transmitter", "assets/icons/item_1017.png"),
    (1008, "Taktische Axt", "Nahkampf / Raven Axe", "assets/icons/item_1008.png"),
    (1016, "Jagd-Armbrust", "Waffe / Crossbow", "assets/icons/item_1016.png"),
    (1019, "Armbrustbolzen", "Munition / Crossbow Bolts", "assets/icons/item_1019.png"),
    (1009, "5.56 Sturmgewehr", "Waffe / Assault Rifle", "assets/icons/item_1009.png"),
    (1010, "5.56 Sturmgewehrmunition", "Munition / 5.56mm Ammo", "assets/icons/item_1010.png"),
    (1018, "T-Rex Duftdrüse", "Verbrauchsgut / Scent Gland", "assets/icons/item_1018.png"),
]

DINO_CONFIG = [
    ("t_rex", "Tyrannosaurus Rex", "🦖", "#E06C75"),
    ("t_rex_primal", "T-Rex Primal (Apex)", "👑", "#E5C07B"),
    ("triceratops", "Triceratops", "🦏", "#98C379"),
    ("utahraptor", "Utahraptor", "🦅", "#61AFEF"),
    ("velociraptor", "Velociraptor", "🦎", "#D19A66"),
    ("quetzalcoatlus", "Quetzalcoatlus", "🪽", "#C678DD"),
]


class CardFrame(QFrame):
    """Container card with military-dark aesthetic."""
    def __init__(self, title: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("CardFrame")
        self.setStyleSheet("""
            QFrame#CardFrame {
                background-color: #171B22;
                border: 1px solid #282E3A;
                border-radius: 6px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header Bar
        header = QFrame()
        header.setStyleSheet("""
            background-color: #1E232D;
            border-top-left-radius: 5px;
            border-top-right-radius: 5px;
            border-bottom: 1px solid #282E3A;
            padding: 4px 10px;
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 6, 8, 6)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("color: #ECEFF4; font-weight: bold; font-size: 12px; font-family: 'Segoe UI';")
        header_layout.addWidget(self.lbl_title)
        header_layout.addStretch()

        self.header_actions_layout = QHBoxLayout()
        self.header_actions_layout.setContentsMargins(0, 0, 0, 0)
        self.header_actions_layout.setSpacing(6)
        header_layout.addLayout(self.header_actions_layout)

        layout.addWidget(header)

        # Content Area
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(14, 12, 14, 14)
        self.content_layout.setSpacing(10)
        layout.addWidget(self.content_widget, 1)


class PlayerWorldSettingsView(QWidget):
    """
    Dashboard view for player attributes, unlocked items, world environment, and hunt statistics.
    """
    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.inventory_manager = inventory_manager

        self.unlocked_checkboxes: Dict[int, QCheckBox] = {}
        self.kill_spinboxes: Dict[str, QSpinBox] = {}

        self._init_ui()

    def _init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: #12151A;")

        container = QWidget()
        container.setStyleSheet("background-color: #12151A;")
        grid_layout = QGridLayout(container)
        grid_layout.setContentsMargins(16, 16, 16, 16)
        grid_layout.setSpacing(16)

        # Build 4 Tiles
        self.card_player = self._build_player_card()
        self.card_unlocked = self._build_unlocked_items_card()
        self.card_world = self._build_world_card()
        self.card_kills = self._build_kills_card()

        # Grid placement: 2x2
        grid_layout.addWidget(self.card_player, 0, 0)
        grid_layout.addWidget(self.card_unlocked, 0, 1)
        grid_layout.addWidget(self.card_world, 1, 0)
        grid_layout.addWidget(self.card_kills, 1, 1)

        # Equal column stretch
        grid_layout.setColumnStretch(0, 1)
        grid_layout.setColumnStretch(1, 1)
        grid_layout.setRowStretch(0, 1)
        grid_layout.setRowStretch(1, 1)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    # --------------------------------------------------------------------------
    # Card A: Player Attributes & Resources
    # --------------------------------------------------------------------------
    def _build_player_card(self) -> QWidget:
        card = CardFrame("👤  Spieler-Attribute & Ressourcen")
        layout = card.content_layout

        btn_style = """
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 3px 8px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #2D3B4E;
                color: #B4E1EC;
                border-color: #5DADE2;
            }
        """

        # Row 1: Tokens
        r1 = QHBoxLayout()
        lbl_tokens = QLabel("Tokens (G-Währung):")
        lbl_tokens.setFixedWidth(150)
        lbl_tokens.setStyleSheet("color: #D8DEE9; font-weight: bold;")
        self.spn_tokens = QSpinBox()
        self.spn_tokens.setRange(0, 99999999)
        self.spn_tokens.setFixedWidth(120)
        self.spn_tokens.valueChanged.connect(self._on_tokens_changed)
        btn_max_tokens = QPushButton("Max (999.999)")
        btn_max_tokens.setStyleSheet(btn_style)
        btn_max_tokens.setToolTip("Setzt Tokens auf das empfohlene Maximum von 999.999 G")
        btn_max_tokens.clicked.connect(lambda: self.spn_tokens.setValue(999999))
        r1.addWidget(lbl_tokens)
        r1.addWidget(self.spn_tokens)
        r1.addWidget(btn_max_tokens)
        r1.addStretch()
        layout.addLayout(r1)

        # Row 2: XP
        r2 = QHBoxLayout()
        lbl_xp = QLabel("Erfahrungspunkte (XP):")
        lbl_xp.setFixedWidth(150)
        lbl_xp.setStyleSheet("color: #D8DEE9; font-weight: bold;")
        self.spn_xp = QDoubleSpinBox()
        self.spn_xp.setRange(0.0, 99999999.0)
        self.spn_xp.setDecimals(2)
        self.spn_xp.setFixedWidth(120)
        self.spn_xp.valueChanged.connect(self._on_xp_changed)
        btn_max_xp = QPushButton("Max Level")
        btn_max_xp.setStyleSheet(btn_style)
        btn_max_xp.setToolTip("Setzt Erfahrungspunkte auf Maximum für Level 50 (1.500.000 XP)")
        btn_max_xp.clicked.connect(lambda: self.spn_xp.setValue(1500000.0))
        r2.addWidget(lbl_xp)
        r2.addWidget(self.spn_xp)
        r2.addWidget(btn_max_xp)
        r2.addStretch()
        layout.addLayout(r2)

        # Row 3: Health
        r3 = QHBoxLayout()
        lbl_health = QLabel("Gesundheit (Health):")
        lbl_health.setFixedWidth(150)
        lbl_health.setStyleSheet("color: #D8DEE9; font-weight: bold;")
        self.spn_health = QDoubleSpinBox()
        self.spn_health.setRange(0.0, 3500.0)
        self.spn_health.setDecimals(1)
        self.spn_health.setFixedWidth(120)
        self.spn_health.valueChanged.connect(self._on_health_changed)
        btn_heal = QPushButton("Voll heilen (3500)")
        btn_heal.setStyleSheet("""
            QPushButton {
                background-color: #1E2D24;
                color: #A3BE8C;
                border: 1px solid #2E4E3A;
                border-radius: 3px;
                padding: 3px 8px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #263B30;
                color: #C3E8A7;
                border-color: #4E8B62;
            }
        """)
        btn_heal.setToolTip("Setzt Gesundheit auf das Maximum von 3500.0")
        btn_heal.clicked.connect(lambda: self.spn_health.setValue(3500.0))
        r3.addWidget(lbl_health)
        r3.addWidget(self.spn_health)
        r3.addWidget(btn_heal)
        r3.addStretch()
        layout.addLayout(r3)

        # Row 4: Rocks
        r4 = QHBoxLayout()
        lbl_rocks = QLabel("Gesammelte Steine (Rocks):")
        lbl_rocks.setFixedWidth(150)
        lbl_rocks.setStyleSheet("color: #D8DEE9; font-weight: bold;")
        self.spn_rocks = QSpinBox()
        self.spn_rocks.setRange(0, 9999)
        self.spn_rocks.setFixedWidth(120)
        self.spn_rocks.valueChanged.connect(self._on_rocks_changed)
        btn_max_rocks = QPushButton("Max Steine (9999)")
        btn_max_rocks.setStyleSheet(btn_style)
        btn_max_rocks.clicked.connect(lambda: self.spn_rocks.setValue(9999))
        r4.addWidget(lbl_rocks)
        r4.addWidget(self.spn_rocks)
        r4.addWidget(btn_max_rocks)
        r4.addStretch()
        layout.addLayout(r4)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #232832; margin-top: 4px; margin-bottom: 4px;")
        layout.addWidget(sep)

        # Row 5: seen_intro
        chk_unchecked_path = (BASE_DIR / "assets/icons/chk_unchecked.png").as_posix()
        chk_checked_path = (BASE_DIR / "assets/icons/chk_checked.png").as_posix()
        chk_style = f"""
            QCheckBox {{
                color: #ECEFF4;
                font-weight: bold;
                font-size: 11px;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
            }}
            QCheckBox::indicator:unchecked {{
                image: url("{chk_unchecked_path}");
            }}
            QCheckBox::indicator:checked {{
                image: url("{chk_checked_path}");
            }}
        """

        self.chk_seen_intro = QCheckBox("Intro-Sequenz überspringen (seen_intro)")
        self.chk_seen_intro.setStyleSheet(chk_style)
        self.chk_seen_intro.setToolTip("Markiert das Intro-Video als gesehen. Startet das Spiel direkt am Spawnpunkt.")
        self.chk_seen_intro.toggled.connect(self._on_seen_intro_toggled)
        layout.addWidget(self.chk_seen_intro)

        layout.addStretch()
        return card

    # --------------------------------------------------------------------------
    # Card B: Unlocked Blueprints / Items (unlocked_items)
    # --------------------------------------------------------------------------
    def _build_unlocked_items_card(self) -> QWidget:
        card = CardFrame("🔓  Freigeschaltete Baupläne / Items (unlocked_items)")
        
        # Header action buttons: Unlock All / Lock All
        btn_unlock_all = QPushButton("🔓 Alle freischalten")
        btn_unlock_all.setStyleSheet("""
            QPushButton {
                background-color: #1F2E26;
                color: #A3BE8C;
                border: 1px solid #2E4E3A;
                border-radius: 3px;
                padding: 2px 8px;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #2B3F35;
                color: #C3E8A7;
            }
        """)
        btn_unlock_all.clicked.connect(self._unlock_all_items)
        card.header_actions_layout.addWidget(btn_unlock_all)

        btn_lock_all = QPushButton("🔒 Alle sperren")
        btn_lock_all.setStyleSheet("""
            QPushButton {
                background-color: #2B1D22;
                color: #E06C75;
                border: 1px solid #4D2628;
                border-radius: 3px;
                padding: 2px 8px;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #3D262D;
                color: #FF858F;
            }
        """)
        btn_lock_all.clicked.connect(self._lock_all_items)
        card.header_actions_layout.addWidget(btn_lock_all)

        layout = card.content_layout

        desc = QLabel("Verwaltet freigeschaltete Baupläne und Spezial-Ausrüstung im Savegame:")
        desc.setStyleSheet("color: #8C9BB0; font-size: 11px;")
        layout.addWidget(desc)

        # Scroll area for items checklist
        items_scroll = QScrollArea()
        items_scroll.setWidgetResizable(True)
        items_scroll.setFrameShape(QFrame.Shape.NoFrame)
        items_scroll.setStyleSheet("background-color: transparent;")

        self.items_container = QWidget()
        self.items_layout = QVBoxLayout(self.items_container)
        self.items_layout.setContentsMargins(0, 4, 0, 4)
        self.items_layout.setSpacing(6)

        self._populate_unlocked_items_list()

        items_scroll.setWidget(self.items_container)
        layout.addWidget(items_scroll, 1)

        return card

    def _populate_unlocked_items_list(self):
        """Build item rows for all known unlockables."""
        # Clear existing
        while self.items_layout.count():
            w = self.items_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.unlocked_checkboxes.clear()

        # Combine known items and any extra currently in the savegame
        items_to_show = list(KNOWN_UNLOCKABLE_ITEMS)
        current_unlocked = self.inventory_manager.unlocked_items
        known_ids = {item_id for item_id, _, _, _ in KNOWN_UNLOCKABLE_ITEMS}

        for extra_id in current_unlocked:
            if extra_id not in known_ids:
                info = self.inventory_manager.db.get_item_info(extra_id)
                name = info.get("name_de", info.get("name", f"Item #{extra_id}")) if info else f"Item #{extra_id}"
                cat = info.get("category", "Spezial") if info else "Spezial"
                icon_path = info.get("icon", f"assets/icons/item_{extra_id}.png") if info else ""
                items_to_show.append((extra_id, name, cat, icon_path))

        for item_id, name, cat, icon_path in items_to_show:
            row_frame = QFrame()
            row_frame.setStyleSheet("""
                QFrame {
                    background-color: #1C212B;
                    border: 1px solid #282E3A;
                    border-radius: 4px;
                    padding: 2px 6px;
                }
                QFrame:hover {
                    background-color: #222834;
                    border-color: #35495E;
                }
            """)
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(4, 3, 4, 3)
            row_layout.setSpacing(8)

            chk_unchecked_path = (BASE_DIR / "assets/icons/chk_unchecked.png").as_posix()
            chk_checked_path = (BASE_DIR / "assets/icons/chk_checked.png").as_posix()
            chk = QCheckBox()
            chk.setStyleSheet(f"""
                QCheckBox::indicator {{
                    width: 16px;
                    height: 16px;
                }}
                QCheckBox::indicator:unchecked {{
                    image: url("{chk_unchecked_path}");
                }}
                QCheckBox::indicator:checked {{
                    image: url("{chk_checked_path}");
                }}
            """)
            chk.setChecked(self.inventory_manager.is_item_unlocked(item_id))
            chk.toggled.connect(lambda checked, iid=item_id: self._on_item_unlock_toggled(iid, checked))
            self.unlocked_checkboxes[item_id] = chk
            row_layout.addWidget(chk)

            # Icon
            lbl_icon = QLabel()
            lbl_icon.setFixedSize(28, 28)
            lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            resolved_icon = BASE_DIR / icon_path if icon_path else None
            if resolved_icon and resolved_icon.exists():
                pix = QPixmap(str(resolved_icon)).scaled(
                    26, 26, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                lbl_icon.setPixmap(pix)
            else:
                lbl_icon.setText("📦")
                lbl_icon.setStyleSheet("font-size: 14px;")
            row_layout.addWidget(lbl_icon)

            # Name & Category
            lbl_name = QLabel(f"<b>{name}</b>")
            lbl_name.setStyleSheet("color: #ECEFF4; font-size: 11px;")
            lbl_desc = QLabel(f"<span style='color: #8C9BB0; font-size: 10px;'>({cat} • ID {item_id})</span>")
            
            row_layout.addWidget(lbl_name)
            row_layout.addWidget(lbl_desc)
            row_layout.addStretch()

            self.items_layout.addWidget(row_frame)

    # --------------------------------------------------------------------------
    # Card C: World & Environment
    # --------------------------------------------------------------------------
    def _build_world_card(self) -> QWidget:
        card = CardFrame("🌍  Welt & Umwelt (world)")
        layout = card.content_layout

        btn_style = """
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 3px 8px;
                font-family: 'Segoe UI';
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2D3B4E;
                color: #B4E1EC;
                border-color: #5DADE2;
            }
        """

        # Section: Time of day
        lbl_time_title = QLabel("Tageszeit (world.time_of_day):")
        lbl_time_title.setStyleSheet("color: #D8DEE9; font-weight: bold; font-size: 11px;")
        layout.addWidget(lbl_time_title)

        time_row = QHBoxLayout()
        self.slider_time = QSlider(Qt.Orientation.Horizontal)
        self.slider_time.setRange(0, 2400)
        self.slider_time.setValue(1200)
        self.slider_time.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #1F242C;
                border: 1px solid #3B4252;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #3A628A;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #88C0D0;
                border: 1px solid #ECEFF4;
                width: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
            }
        """)
        self.slider_time.valueChanged.connect(self._on_time_slider_changed)

        self.spn_time = QDoubleSpinBox()
        self.spn_time.setRange(0.0, 24.0)
        self.spn_time.setDecimals(2)
        self.spn_time.setSuffix(" Uhr")
        self.spn_time.setFixedWidth(105)
        self.spn_time.valueChanged.connect(self._on_time_spinbox_changed)

        time_row.addWidget(self.slider_time, 1)
        time_row.addWidget(self.spn_time)
        layout.addLayout(time_row)

        # Quick preset buttons for Time
        presets_time_row = QHBoxLayout()
        presets_time_row.setSpacing(6)

        btn_morning = QPushButton("🌅 Morgen 06:00")
        btn_morning.setStyleSheet(btn_style)
        btn_morning.clicked.connect(lambda: self.spn_time.setValue(6.0))
        presets_time_row.addWidget(btn_morning)

        btn_noon = QPushButton("☀️ Mittag 12:00")
        btn_noon.setStyleSheet(btn_style)
        btn_noon.clicked.connect(lambda: self.spn_time.setValue(12.0))
        presets_time_row.addWidget(btn_noon)

        btn_evening = QPushButton("🌇 Abend 18:00")
        btn_evening.setStyleSheet(btn_style)
        btn_evening.clicked.connect(lambda: self.spn_time.setValue(18.0))
        presets_time_row.addWidget(btn_evening)

        btn_night = QPushButton("🌙 Nacht 00:00")
        btn_night.setStyleSheet(btn_style)
        btn_night.clicked.connect(lambda: self.spn_time.setValue(0.0))
        presets_time_row.addWidget(btn_night)

        layout.addLayout(presets_time_row)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #232832; margin-top: 4px; margin-bottom: 4px;")
        layout.addWidget(sep)

        # Section: Weather Severity
        lbl_sev_title = QLabel("Wetterschärfe / Sturmstärke (world.severity):")
        lbl_sev_title.setStyleSheet("color: #D8DEE9; font-weight: bold; font-size: 11px;")
        layout.addWidget(lbl_sev_title)

        sev_row = QHBoxLayout()
        self.slider_severity = QSlider(Qt.Orientation.Horizontal)
        self.slider_severity.setRange(0, 200)
        self.slider_severity.setValue(100)
        self.slider_severity.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #1F242C;
                border: 1px solid #3B4252;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #B48EAD;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #D08770;
                border: 1px solid #ECEFF4;
                width: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
            }
        """)
        self.slider_severity.valueChanged.connect(self._on_severity_slider_changed)

        self.spn_severity = QDoubleSpinBox()
        self.spn_severity.setRange(0.0, 2.0)
        self.spn_severity.setDecimals(2)
        self.spn_severity.setFixedWidth(80)
        self.spn_severity.valueChanged.connect(self._on_severity_spinbox_changed)

        sev_row.addWidget(self.slider_severity, 1)
        sev_row.addWidget(self.spn_severity)
        layout.addLayout(sev_row)

        # Weather presets
        presets_sev_row = QHBoxLayout()
        presets_sev_row.setSpacing(6)

        btn_sev_calm = QPushButton("🌤 Ruhig (0.2)")
        btn_sev_calm.setStyleSheet(btn_style)
        btn_sev_calm.clicked.connect(lambda: self.spn_severity.setValue(0.2))
        presets_sev_row.addWidget(btn_sev_calm)

        btn_sev_normal = QPushButton("🌦 Normal (1.0)")
        btn_sev_normal.setStyleSheet(btn_style)
        btn_sev_normal.clicked.connect(lambda: self.spn_severity.setValue(1.0))
        presets_sev_row.addWidget(btn_sev_normal)

        btn_sev_storm = QPushButton("⛈ Starker Sturm (2.0)")
        btn_sev_storm.setStyleSheet(btn_style)
        btn_sev_storm.clicked.connect(lambda: self.spn_severity.setValue(2.0))
        presets_sev_row.addWidget(btn_sev_storm)

        layout.addLayout(presets_sev_row)

        # Section: Fog of War / Map Uncovering
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color: #232832; margin-top: 6px; margin-bottom: 6px;")
        layout.addWidget(sep2)

        lbl_fog_title = QLabel("Karten-Erkundung / Nebel des Krieges (world_map):")
        lbl_fog_title.setStyleSheet("color: #D8DEE9; font-weight: bold; font-size: 11px;")
        layout.addWidget(lbl_fog_title)

        self.lbl_fog_status = QLabel("Status: Nebel aktiv (0.0% aufgedeckt)")
        self.lbl_fog_status.setStyleSheet("color: #8C9BB0; font-size: 11px;")
        layout.addWidget(self.lbl_fog_status)

        fog_btns_row = QHBoxLayout()
        fog_btns_row.setSpacing(8)

        self.btn_reveal_island = QPushButton("🏝️  Insel (Organisch)")
        self.btn_reveal_island.setToolTip("Deckt die Insel organisch entlang der Küstenlinie auf (Original-Ingame-Look).")
        self.btn_reveal_island.clicked.connect(self._on_reveal_island_clicked)
        fog_btns_row.addWidget(self.btn_reveal_island)

        self.btn_reveal_box = QPushButton("⏹️  Block (64x64)")
        self.btn_reveal_box.setToolTip("Deckt das maximale 64x64-Zentrumsraster auf. Der äußere Ozean bleibt ingame technisch bedingt schwarz.")
        self.btn_reveal_box.clicked.connect(self._on_reveal_box_clicked)
        fog_btns_row.addWidget(self.btn_reveal_box)

        self.btn_reset_fog = QPushButton("🌫️  Reset")
        self.btn_reset_fog.setToolTip("Setzt alle Bytes auf 0x00 (vollständiger Nebel).")
        self.btn_reset_fog.clicked.connect(self._on_reset_fog_clicked)
        fog_btns_row.addWidget(self.btn_reset_fog)

        # Backward compatibility aliases
        self.btn_reveal_map = self.btn_reveal_island

        layout.addLayout(fog_btns_row)
        layout.addStretch()

        return card

    # --------------------------------------------------------------------------
    # Card D: Dinosaur Kill Statistics (kills)
    # --------------------------------------------------------------------------
    def _build_kills_card(self) -> QWidget:
        card = CardFrame("🦖  Jagd-Statistiken (kills)")
        layout = card.content_layout

        desc = QLabel("Zähler für erlegte Dinosaurier aus dem 'kills'-Bereich des Savegames:")
        desc.setStyleSheet("color: #8C9BB0; font-size: 11px;")
        layout.addWidget(desc)

        grid = QGridLayout()
        grid.setSpacing(8)

        for idx, (key, label_name, icon, color) in enumerate(DINO_CONFIG):
            row = idx // 2
            col = (idx % 2) * 2

            lbl = QLabel(f"{icon} <b style='color: {color};'>{label_name}:</b>")
            lbl.setStyleSheet("font-size: 11px;")

            spn = QSpinBox()
            spn.setRange(0, 999999)
            spn.setFixedWidth(80)
            spn.valueChanged.connect(lambda val, k=key: self._on_kill_count_changed(k, val))
            self.kill_spinboxes[key] = spn

            grid.addWidget(lbl, row, col)
            grid.addWidget(spn, row, col + 1)

        layout.addLayout(grid)

        # Quick action row: Reset to 0 / Max Hunt Master
        act_row = QHBoxLayout()
        act_row.addStretch()

        btn_reset_kills = QPushButton("Zähler auf 0")
        btn_reset_kills.setStyleSheet("""
            QPushButton {
                background-color: #221D22;
                color: #E06C75;
                border: 1px solid #4D2628;
                border-radius: 3px;
                padding: 3px 8px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #381E22;
                color: #FF858F;
            }
        """)
        btn_reset_kills.clicked.connect(self._reset_all_kills)
        act_row.addWidget(btn_reset_kills)

        btn_boost_kills = QPushButton("🏆 Meister-Jäger (+100)")
        btn_boost_kills.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #E5C07B;
                border: 1px solid #483C25;
                border-radius: 3px;
                padding: 3px 8px;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2D3A4E;
                color: #F8D88A;
            }
        """)
        btn_boost_kills.clicked.connect(self._boost_all_kills)
        act_row.addWidget(btn_boost_kills)

        layout.addLayout(act_row)
        layout.addStretch()

        return card

    # --------------------------------------------------------------------------
    # Update View & Synchronization
    # --------------------------------------------------------------------------
    def update_view_from_manager(self):
        """Update all widgets from current InventoryManager state without triggering change signals."""
        self.blockSignals(True)

        # 1. Player attributes
        self.spn_tokens.blockSignals(True)
        self.spn_tokens.setValue(self.inventory_manager.tokens)
        self.spn_tokens.blockSignals(False)

        self.spn_xp.blockSignals(True)
        self.spn_xp.setValue(self.inventory_manager.xp)
        self.spn_xp.blockSignals(False)

        self.spn_health.blockSignals(True)
        self.spn_health.setValue(self.inventory_manager.player_health)
        self.spn_health.blockSignals(False)

        self.spn_rocks.blockSignals(True)
        self.spn_rocks.setValue(self.inventory_manager.rocks)
        self.spn_rocks.blockSignals(False)

        self.chk_seen_intro.blockSignals(True)
        self.chk_seen_intro.setChecked(self.inventory_manager.seen_intro)
        self.chk_seen_intro.blockSignals(False)

        # 2. Unlocked items
        self._populate_unlocked_items_list()

        # 3. World settings
        self.slider_time.blockSignals(True)
        self.spn_time.blockSignals(True)
        tod = self.inventory_manager.time_of_day
        self.spn_time.setValue(tod)
        self.slider_time.setValue(int(tod * 100))
        self.slider_time.blockSignals(False)
        self.spn_time.blockSignals(False)

        self.slider_severity.blockSignals(True)
        self.spn_severity.blockSignals(True)
        sev = self.inventory_manager.weather_severity
        self.spn_severity.setValue(sev)
        self.slider_severity.setValue(int(sev * 100))
        self.slider_severity.blockSignals(False)
        self.spn_severity.blockSignals(False)

        # 4. Kills
        for key, spn in self.kill_spinboxes.items():
            spn.blockSignals(True)
            spn.setValue(self.inventory_manager.get_kill_count(key))
            spn.blockSignals(False)

        # 5. Fog of War
        self._update_fog_status_label()

        self.blockSignals(False)

    # --------------------------------------------------------------------------
    # Event Handlers
    # --------------------------------------------------------------------------
    def _on_tokens_changed(self, val: int):
        self.inventory_manager.tokens = val
        self.data_changed.emit()

    def _on_xp_changed(self, val: float):
        self.inventory_manager.xp = val
        self.data_changed.emit()

    def _on_health_changed(self, val: float):
        self.inventory_manager.player_health = val
        self.data_changed.emit()

    def _on_rocks_changed(self, val: int):
        self.inventory_manager.rocks = val
        self.data_changed.emit()

    def _on_seen_intro_toggled(self, checked: bool):
        self.inventory_manager.seen_intro = checked
        self.data_changed.emit()

    def _on_item_unlock_toggled(self, item_id: int, checked: bool):
        if checked:
            self.inventory_manager.unlock_item(item_id)
        else:
            self.inventory_manager.lock_item(item_id)
        self.data_changed.emit()

    def _unlock_all_items(self):
        all_ids = [item_id for item_id, _, _, _ in KNOWN_UNLOCKABLE_ITEMS]
        for chk in self.unlocked_checkboxes.values():
            chk.blockSignals(True)
            chk.setChecked(True)
            chk.blockSignals(False)
        self.inventory_manager.unlock_all_items(all_ids)
        self.data_changed.emit()

    def _lock_all_items(self):
        for chk in self.unlocked_checkboxes.values():
            chk.blockSignals(True)
            chk.setChecked(False)
            chk.blockSignals(False)
        self.inventory_manager.lock_all_items()
        self.data_changed.emit()

    def _on_time_slider_changed(self, int_val: int):
        float_val = int_val / 100.0
        self.spn_time.blockSignals(True)
        self.spn_time.setValue(float_val)
        self.spn_time.blockSignals(False)
        self.inventory_manager.time_of_day = float_val
        self.data_changed.emit()

    def _on_time_spinbox_changed(self, float_val: float):
        int_val = int(round(float_val * 100))
        self.slider_time.blockSignals(True)
        self.slider_time.setValue(int_val)
        self.slider_time.blockSignals(False)
        self.inventory_manager.time_of_day = float_val
        self.data_changed.emit()

    def _on_severity_slider_changed(self, int_val: int):
        float_val = int_val / 100.0
        self.spn_severity.blockSignals(True)
        self.spn_severity.setValue(float_val)
        self.spn_severity.blockSignals(False)
        self.inventory_manager.weather_severity = float_val
        self.data_changed.emit()

    def _on_severity_spinbox_changed(self, float_val: float):
        int_val = int(round(float_val * 100))
        self.slider_severity.blockSignals(True)
        self.slider_severity.setValue(int_val)
        self.slider_severity.blockSignals(False)
        self.inventory_manager.weather_severity = float_val
        self.data_changed.emit()

    def _on_kill_count_changed(self, dino_key: str, count: int):
        self.inventory_manager.set_kill_count(dino_key, count)
        self.data_changed.emit()

    def _reset_all_kills(self):
        for key, spn in self.kill_spinboxes.items():
            spn.setValue(0)

    def _boost_all_kills(self):
        for key, spn in self.kill_spinboxes.items():
            spn.setValue(spn.value() + 100)

    def _on_reveal_island_clicked(self):
        self.inventory_manager.reveal_island_map()
        self._update_fog_status_label()
        self.data_changed.emit()

    def _on_reveal_box_clicked(self):
        self.inventory_manager.reveal_box_map()
        self._update_fog_status_label()
        self.data_changed.emit()

    def _on_reveal_map_clicked(self):
        self._on_reveal_island_clicked()

    def _on_reset_fog_clicked(self):
        self.inventory_manager.reset_map_fog()
        self._update_fog_status_label()
        self.data_changed.emit()

    def _update_fog_status_label(self):
        if not hasattr(self, "lbl_fog_status"):
            return
        stats = self.inventory_manager.get_map_revealed_stats()
        pct = stats["percentage"]
        rev = stats["revealed_cells"]
        tot = stats["total_cells"]
        mode = self.inventory_manager.get_active_fog_mode()

        if mode == "island":
            badge = "<span style='background-color: #1A3828; color: #2ECC71; border: 1px solid #2ECC71; padding: 2px 7px; border-radius: 3px; font-weight: bold;'>✓ INSEL VOLLSTÄNDIG AUFGEDECKT</span>"
            txt = f"{badge} <span style='color: #8C9BB0; font-size: 11px;'>— {rev:,} von {tot:,} Zellen ({pct:.1f}% • Natürliche Küstenlinie)</span>"
        elif mode == "box":
            badge = "<span style='background-color: #383015; color: #F1C40F; border: 1px solid #F1C40F; padding: 2px 7px; border-radius: 3px; font-weight: bold;'>✓ VOLL-RASTER (64×64 BOX)</span>"
            txt = f"{badge} <span style='color: #8C9BB0; font-size: 11px;'>— {rev:,} von {tot:,} Zellen ({pct:.1f}% • Alle 512 Bytes 0xFF)</span>"
        elif mode == "reset":
            badge = "<span style='background-color: #381A1D; color: #E74C3C; border: 1px solid #E74C3C; padding: 2px 7px; border-radius: 3px; font-weight: bold;'>🌫 NEBEL AKTIV (0% RESET)</span>"
            txt = f"{badge} <span style='color: #8C9BB0; font-size: 11px;'>— 0 von {tot:,} Zellen erkundet (0.0% • Verdeckt)</span>"
        else:
            badge = "<span style='background-color: #182C3D; color: #3CB5E5; border: 1px solid #3CB5E5; padding: 2px 7px; border-radius: 3px; font-weight: bold;'>🗺 TEILWEISE ERKUNDET</span>"
            txt = f"{badge} <span style='color: #8C9BB0; font-size: 11px;'>— {rev:,} von {tot:,} Zellen ({pct:.1f}%)</span>"

        self.lbl_fog_status.setText(f"Status: {txt}")

        # Dynamic color feedback on buttons
        # 1. Island Button
        if getattr(self, "btn_reveal_island", None) is not None:
            if mode == "island":
                self.btn_reveal_island.setStyleSheet("""
                    QPushButton {
                        background-color: #1A3828;
                        color: #2ECC71;
                        border: 2px solid #2ECC71;
                        border-radius: 4px;
                        padding: 7px 12px;
                        font-weight: bold;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        background-color: #244C36;
                        color: #40E386;
                    }
                """)
            else:
                self.btn_reveal_island.setStyleSheet("""
                    QPushButton {
                        background-color: #1A212D;
                        color: #8F9CAE;
                        border: 1px solid #313D50;
                        border-radius: 4px;
                        padding: 7px 12px;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        background-color: #252E3D;
                        color: #2ECC71;
                        border-color: #2ECC71;
                    }
                """)

        # 2. Block (64x64) Button
        if getattr(self, "btn_reveal_box", None) is not None:
            if mode in ("box", "block"):
                self.btn_reveal_box.setStyleSheet("""
                    QPushButton {
                        background-color: #383015;
                        color: #F1C40F;
                        border: 2px solid #F1C40F;
                        border-radius: 4px;
                        padding: 7px 12px;
                        font-weight: bold;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        background-color: #4B411C;
                        color: #F7DC6F;
                    }
                """)
            else:
                self.btn_reveal_box.setStyleSheet("""
                    QPushButton {
                        background-color: #1A212D;
                        color: #8F9CAE;
                        border: 1px solid #313D50;
                        border-radius: 4px;
                        padding: 7px 12px;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        background-color: #252E3D;
                        color: #F1C40F;
                        border-color: #F1C40F;
                    }
                """)

        # 3. Reset Button
        if getattr(self, "btn_reset_fog", None) is not None:
            if mode == "reset":
                self.btn_reset_fog.setStyleSheet("""
                    QPushButton {
                        background-color: #381A1D;
                        color: #E74C3C;
                        border: 2px solid #E74C3C;
                        border-radius: 4px;
                        padding: 7px 12px;
                        font-weight: bold;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        background-color: #4D2327;
                        color: #FF6B6B;
                    }
                """)
            else:
                self.btn_reset_fog.setStyleSheet("""
                    QPushButton {
                        background-color: #1A212D;
                        color: #8F9CAE;
                        border: 1px solid #313D50;
                        border-radius: 4px;
                        padding: 7px 12px;
                        font-size: 11px;
                    }
                    QPushButton:hover {
                        background-color: #252E3D;
                        color: #E74C3C;
                        border-color: #E74C3C;
                    }
                """)

