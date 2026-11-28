"""
PlayerAttributesCard: Clean 2x2 stat-block grid for Savegame player attributes
(Tokens, XP, Health, Rocks, Intro Skip, and Maximize).
Live RAM editing now lives in its own dedicated section on the Live-Cheats page.
"""
from typing import Any, Callable, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from ..theme import (
    BG_INPUT,
    BORDER_SUBTLE,
    INK_PRIMARY,
    INK_SECONDARY,
    RADIUS_CONTROL,
    button_primary_qss,
    button_secondary_qss,
)
from .card_frame import CardFrame
from .unlocked_items_card import KNOWN_UNLOCKABLE_ITEMS


class PlayerAttributesCard(CardFrame):
    """Savegame Player Attributes & Resources in a balanced 2x2 stat-block grid."""

    data_changed = pyqtSignal()
    live_status_message = pyqtSignal(str, int)

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("Spieler-Attribute (Savegame)", parent)
        self.inventory_manager = inventory_manager
        self._get_proc: Optional[Callable[[], Any]] = None
        self._init_ui()

    def set_proc_provider(self, get_proc: Callable[[], Any]) -> None:
        self._get_proc = get_proc

    def _init_ui(self):
        layout = self.content_layout
        layout.setSpacing(12)

        sec_btn_qss = button_secondary_qss(padding="4px 9px", font_size=11)

        def _make_stat_cell(label_text: str, editor: QWidget, action_btn: QPushButton) -> QFrame:
            cell = QFrame()
            cell.setObjectName("statCell")
            cell.setStyleSheet(
                f"QFrame#statCell {{"
                f"  background-color: {BG_INPUT};"
                f"  border: 1px solid {BORDER_SUBTLE};"
                f"  border-radius: {RADIUS_CONTROL}px;"
                f"}}"
            )
            c_lay = QVBoxLayout(cell)
            c_lay.setContentsMargins(10, 8, 10, 9)
            c_lay.setSpacing(6)

            lbl = QLabel(label_text)
            lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-size: 11px; font-weight: 500; background: transparent; border: none;")
            c_lay.addWidget(lbl)

            row = QHBoxLayout()
            row.setSpacing(6)
            row.addWidget(editor, 1)
            action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            action_btn.setStyleSheet(sec_btn_qss)
            action_btn.setFixedWidth(58)
            row.addWidget(action_btn)
            c_lay.addLayout(row)
            return cell

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.spn_tokens = QSpinBox()
        self.spn_tokens.setRange(0, 99999999)
        self.spn_tokens.valueChanged.connect(self._on_tokens_changed)
        btn_max_tokens = QPushButton("Max")
        btn_max_tokens.setToolTip("Setzt Tokens auf 999.999")
        btn_max_tokens.clicked.connect(lambda: self.spn_tokens.setValue(999999))
        grid.addWidget(_make_stat_cell("Tokens (G)", self.spn_tokens, btn_max_tokens), 0, 0)

        self.spn_xp = QDoubleSpinBox()
        self.spn_xp.setRange(0.0, 99999999.0)
        self.spn_xp.setDecimals(2)
        self.spn_xp.valueChanged.connect(self._on_xp_changed)
        btn_max_xp = QPushButton("Lv. 50")
        btn_max_xp.setToolTip("Setzt XP auf 1.500.000")
        btn_max_xp.clicked.connect(lambda: self.spn_xp.setValue(1500000.0))
        grid.addWidget(_make_stat_cell("Erfahrung (XP)", self.spn_xp, btn_max_xp), 0, 1)

        self.spn_health = QDoubleSpinBox()
        self.spn_health.setRange(0.0, 3500.0)
        self.spn_health.setDecimals(1)
        self.spn_health.valueChanged.connect(self._on_health_changed)
        btn_heal = QPushButton("Heilen")
        btn_heal.setToolTip("Setzt Gesundheit auf 3.500")
        btn_heal.clicked.connect(lambda: self.spn_health.setValue(3500.0))
        grid.addWidget(_make_stat_cell("Gesundheit (HP)", self.spn_health, btn_heal), 1, 0)

        self.spn_rocks = QSpinBox()
        self.spn_rocks.setRange(0, 99999999)
        self.spn_rocks.valueChanged.connect(self._on_rocks_changed)
        btn_max_rocks = QPushButton("Max")
        btn_max_rocks.setToolTip("Setzt Steine auf 999.999")
        btn_max_rocks.clicked.connect(lambda: self.spn_rocks.setValue(999999))
        grid.addWidget(_make_stat_cell("Steine", self.spn_rocks, btn_max_rocks), 1, 1)

        layout.addLayout(grid)

        footer = QHBoxLayout()
        footer.setSpacing(10)

        self.chk_seen_intro = QCheckBox("Intro überspringen")
        self.chk_seen_intro.setStyleSheet(f"color: {INK_PRIMARY}; font-size: 12px;")
        self.chk_seen_intro.setToolTip("Startet direkt am gewählten Lager ohne Fallschirm-Sequenz.")
        self.chk_seen_intro.toggled.connect(self._on_seen_intro_toggled)
        footer.addWidget(self.chk_seen_intro)
        footer.addStretch(1)

        self.btn_maximize_all = QPushButton("Alles maximieren")
        self.btn_maximize_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_maximize_all.setToolTip(
            "Setzt Tokens (999.999), Gesundheit (3.500), alle Baupläne und Intro-Skip auf Maximum."
        )
        self.btn_maximize_all.setStyleSheet(button_primary_qss(padding="6px 14px", font_size=11))
        self.btn_maximize_all.clicked.connect(self._on_maximize_all_clicked)
        footer.addWidget(self.btn_maximize_all)

        layout.addLayout(footer)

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
        reply = QMessageBox.question(
            self,
            "Charakter & Ausrüstung maximieren",
            "Möchtest du den Charakter und alle Baupläne auf das Maximum setzen?\n\n"
            "• Tokens: 999.999\n"
            "• Gesundheit: 3.500 HP\n"
            "• Alle Baupläne freischalten: Ja\n"
            "• Intro überspringen: Ja",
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

            parent_view = self.parent()
            while parent_view is not None and not hasattr(parent_view, "update_view_from_manager"):
                parent_view = parent_view.parent()

            if parent_view and hasattr(parent_view, "update_view_from_manager"):
                parent_view.update_view_from_manager()
            else:
                self.update_from_manager()
