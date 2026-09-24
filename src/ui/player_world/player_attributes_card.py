"""
PlayerAttributesCard: UI component for player stats, resources, health, tokens, XP, rocks, and intro toggle.
"""
from typing import Optional
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from .card_frame import CardFrame
from .unlocked_items_card import KNOWN_UNLOCKABLE_ITEMS


class PlayerAttributesCard(CardFrame):
    """Card A: Player Attributes & Resources (Tokens, XP, Health, Rocks, Intro)."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("👤  Spieler-Attribute & Ressourcen", parent)
        self.inventory_manager = inventory_manager
        self._init_ui()

    def _init_ui(self):
        layout = self.content_layout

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
        self.spn_rocks.setRange(0, 99999999)
        self.spn_rocks.setFixedWidth(120)
        self.spn_rocks.valueChanged.connect(self._on_rocks_changed)

        btn_max_rocks = QPushButton("Max (999.999)")
        btn_max_rocks.setStyleSheet(btn_style)
        btn_max_rocks.setToolTip("Setzt gesammelte Steine auf das empfohlene Maximum")
        btn_max_rocks.clicked.connect(lambda: self.spn_rocks.setValue(999999))

        r4.addWidget(lbl_rocks)
        r4.addWidget(self.spn_rocks)
        r4.addWidget(btn_max_rocks)
        r4.addStretch()
        layout.addLayout(r4)

        # Row 5: Intro Skip Checkbox
        r5 = QHBoxLayout()
        lbl_intro = QLabel("Intro überspringen:")
        lbl_intro.setFixedWidth(150)
        lbl_intro.setStyleSheet("color: #D8DEE9; font-weight: bold;")
        self.chk_seen_intro = QCheckBox("seen_intro = True (kein Fallschirm-Drop)")
        self.chk_seen_intro.setStyleSheet("color: #ECEFF4; font-size: 11px;")
        self.chk_seen_intro.setToolTip("Wenn aktiv, startet das Spiel direkt am ausgewählten Lager ohne Intro-Sequenz.")
        self.chk_seen_intro.toggled.connect(self._on_seen_intro_toggled)

        r5.addWidget(lbl_intro)
        r5.addWidget(self.chk_seen_intro)
        r5.addStretch()
        layout.addLayout(r5)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #232832; margin-top: 4px; margin-bottom: 4px;")
        layout.addWidget(sep)

        # Full-width prominent action button: Maximize Character & Equipment
        self.btn_maximize_all = QPushButton("⚡  Maximiere Charakter && Ausrüstung")
        self.btn_maximize_all.setToolTip(
            "Setzt Tokens (999.999), Gesundheit (3.500), alle Baupläne und Intro-Skip mit einem Klick auf Maximum."
        )
        self.btn_maximize_all.setStyleSheet("""
            QPushButton {
                background-color: #383015;
                color: #F1C40F;
                border: 1px solid #F1C40F;
                border-radius: 4px;
                padding: 7px 14px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #4B411C;
                color: #F7DC6F;
                border-color: #F7DC6F;
            }
        """)
        self.btn_maximize_all.clicked.connect(self._on_maximize_all_clicked)
        layout.addWidget(self.btn_maximize_all)
        layout.addStretch()

    def update_from_manager(self):
        self.spn_tokens.blockSignals(True)
        self.spn_xp.blockSignals(True)
        self.spn_health.blockSignals(True)
        self.spn_rocks.blockSignals(True)
        self.chk_seen_intro.blockSignals(True)

        self.spn_tokens.setValue(self.inventory_manager.tokens)
        self.spn_xp.setValue(self.inventory_manager.xp)
        self.spn_health.setValue(self.inventory_manager.player_health)
        self.spn_rocks.setValue(self.inventory_manager.rocks)
        self.chk_seen_intro.setChecked(self.inventory_manager.seen_intro)

        self.spn_tokens.blockSignals(False)
        self.spn_xp.blockSignals(False)
        self.spn_health.blockSignals(False)
        self.spn_rocks.blockSignals(False)
        self.chk_seen_intro.blockSignals(False)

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

    def _on_maximize_all_clicked(self):
        """Quick action: max out tokens (999,999), HP (3,500), unlock all blueprints, and set seen_intro."""
        reply = QMessageBox.question(
            self,
            "Charakter & Ausrüstung maximieren",
            "Möchtest du den Charakter und alle Ausrüstungs-Baupläne auf das Maximum setzen?\n\n"
            "• Tokens (G-Währung): 999.999\n"
            "• Gesundheit (HP): 3.500\n"
            "• Alle Baupläne freischalten: Ja\n"
            "• Intro-Sequenz überspringen (seen_intro): Ja",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.inventory_manager.tokens = 999999
            self.inventory_manager.player_health = 3500.0
            all_ids = [item_id for item_id, _, _, _ in KNOWN_UNLOCKABLE_ITEMS]
            self.inventory_manager.unlock_all_items(all_ids)
            self.inventory_manager.seen_intro = True

            self.data_changed.emit()

            # Refresh all sibling cards in view if present
            parent_view = self.parent()
            while parent_view is not None and not hasattr(parent_view, "update_view_from_manager"):
                parent_view = parent_view.parent()

            if parent_view and hasattr(parent_view, "update_view_from_manager"):
                parent_view.update_view_from_manager()
            else:
                self.update_from_manager()

            QMessageBox.information(
                self,
                "Erfolgreich maximiert",
                "✓ Charakterwerte und Baupläne wurden erfolgreich auf das Maximum gesetzt.",
            )
