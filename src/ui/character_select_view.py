"""
Character selection panel for theHunter: Primal Savegame Editor.
Image-first portrait cards with large survivor artwork and minimal label below.
"""
from typing import Dict
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)
from ..config import CHARACTERS, CHARACTERS_DIR
from ..core.inventory_manager import InventoryManager
from .theme import (
    ACCENT,
    ACCENT_SOFT,
    BG_ELEVATED,
    BG_INPUT,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_STRONG,
    BORDER_SUBTLE,
    FONT_MONO,
    FONT_UI,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
    RADIUS_CONTROL,
    RADIUS_PANEL,
)


class CharacterCard(QWidget):
    """Image-first portrait card for a single playable survivor."""

    clicked = pyqtSignal(int)

    def __init__(self, char_data: dict, is_selected: bool = False, compact: bool = True, parent=None):
        super().__init__(parent)
        self.char_id: int = char_data["id"]
        self.char_name: str = char_data["name"]
        self.image_filename: str = char_data["image"]
        self.is_selected: bool = is_selected
        self._is_hovered: bool = False
        self._compact: bool = compact

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"{self.char_name} (Avatar #{self.char_id})")
        self._init_ui()
        self.update_style()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.portrait_box = QFrame(self)
        self.portrait_box.setObjectName("charPortraitBox")
        box_layout = QVBoxLayout(self.portrait_box)
        box_layout.setContentsMargins(8, 10, 8, 8)
        box_layout.setSpacing(6)
        box_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Large prominent survivor portrait
        self.lbl_image = QLabel(self.portrait_box)
        self.lbl_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_image.setStyleSheet("background: transparent; border: none;")
        self.lbl_image.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        img_path = CHARACTERS_DIR / self.image_filename
        if img_path.exists():
            pix = QPixmap(str(img_path))
            if not pix.isNull():
                target_h = 142 if self._compact else 280
                scaled_pix = pix.scaled(
                    140, target_h,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.lbl_image.setPixmap(scaled_pix)
        box_layout.addWidget(self.lbl_image)

        # Minimal 1-line footer (Name + subtle active indicator)
        footer = QHBoxLayout()
        footer.setContentsMargins(4, 0, 4, 0)
        footer.setSpacing(6)

        self.lbl_title = QLabel(self.char_name, self.portrait_box)
        self.lbl_title.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        footer.addWidget(self.lbl_title)
        footer.addStretch(1)

        self.lbl_badge = QLabel("Aktiv", self.portrait_box)
        self.lbl_badge.setStyleSheet(
            f"color: {ACCENT}; font-family: {FONT_UI}; font-size: 10px;"
            f"font-weight: 600; background: transparent; border: none;"
        )
        footer.addWidget(self.lbl_badge)

        box_layout.addLayout(footer)
        main_layout.addWidget(self.portrait_box)

    def set_selected(self, selected: bool):
        if self.is_selected != selected:
            self.is_selected = selected
            self.update_style()

    def update_style(self):
        self.portrait_box.setGraphicsEffect(None)
        if self.is_selected:
            self.portrait_box.setStyleSheet(
                f"QFrame#charPortraitBox {{"
                f"  background-color: {ACCENT_SOFT};"
                f"  border: 2px solid {ACCENT};"
                f"  border-radius: {RADIUS_CONTROL}px;"
                f"}}"
            )
            self.lbl_title.setStyleSheet(f"color: {INK_PRIMARY}; font-weight: 600; background: transparent; border: none;")
            self.lbl_badge.setVisible(True)
        elif self._is_hovered:
            self.portrait_box.setStyleSheet(
                f"QFrame#charPortraitBox {{"
                f"  background-color: {BG_ELEVATED};"
                f"  border: 1px solid {BORDER_STRONG};"
                f"  border-radius: {RADIUS_CONTROL}px;"
                f"}}"
            )
            self.lbl_title.setStyleSheet(f"color: {INK_PRIMARY}; background: transparent; border: none;")
            self.lbl_badge.setVisible(False)
        else:
            self.portrait_box.setStyleSheet(
                f"QFrame#charPortraitBox {{"
                f"  background-color: {BG_INPUT};"
                f"  border: 1px solid {BORDER_DEFAULT};"
                f"  border-radius: {RADIUS_CONTROL}px;"
                f"}}"
            )
            self.lbl_title.setStyleSheet(f"color: {INK_SECONDARY}; background: transparent; border: none;")
            self.lbl_badge.setVisible(False)

    def enterEvent(self, event):
        self._is_hovered = True
        self.update_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._is_hovered = False
        self.update_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.char_id)
            event.accept()
            return
        super().mousePressEvent(event)


class CharacterSelectView(QWidget):
    """Image-first survivor selector panel (4 portrait tiles)."""

    avatar_changed = pyqtSignal(int)

    def __init__(self, inventory_manager: InventoryManager, parent=None):
        super().__init__(parent)
        self.inventory_manager = inventory_manager
        self.cards: Dict[int, CharacterCard] = {}

        self.setObjectName("characterSelectPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QWidget#characterSelectPanel {{"
            f"  background-color: {BG_SURFACE};"
            f"  border: 1px solid {BORDER_DEFAULT};"
            f"  border-radius: {RADIUS_PANEL}px;"
            f"}}"
        )
        self._init_ui()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("charPanelHeader")
        header.setStyleSheet(
            f"QFrame#charPanelHeader {{"
            f"  background-color: transparent;"
            f"  border: none;"
            f"  border-bottom: 1px solid {BORDER_SUBTLE};"
            f"}}"
        )
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(16, 9, 16, 9)

        lbl_title = QLabel("Überlebender")
        lbl_title.setStyleSheet(
            f"color: {INK_PRIMARY}; font-family: {FONT_UI}; font-size: 13px;"
            f"font-weight: 600; background: transparent; border: none;"
        )
        h_lay.addWidget(lbl_title)
        h_lay.addStretch(1)

        self.lbl_active_id = QLabel(f"#{self.inventory_manager.avatar}")
        self.lbl_active_id.setStyleSheet(
            f"color: {INK_MUTED}; font-family: {FONT_MONO}; font-size: 11px;"
            f"background: transparent; border: none;"
        )
        h_lay.addWidget(self.lbl_active_id)
        root.addWidget(header)

        cards_wrap = QWidget()
        cards_wrap.setStyleSheet("background: transparent;")
        cards_layout = QHBoxLayout(cards_wrap)
        cards_layout.setContentsMargins(14, 12, 14, 12)
        cards_layout.setSpacing(12)

        current_avatar = self.inventory_manager.avatar
        for char_data in CHARACTERS:
            cid = char_data["id"]
            card = CharacterCard(char_data, is_selected=(cid == current_avatar), compact=True, parent=cards_wrap)
            card.clicked.connect(self._on_card_clicked)
            self.cards[cid] = card
            cards_layout.addWidget(card, 1)

        root.addWidget(cards_wrap)

    def paintEvent(self, event):
        if event is None:
            return
        super().paintEvent(event)

    def _on_card_clicked(self, char_id: int):
        if self.inventory_manager.avatar != char_id:
            self.inventory_manager.avatar = char_id
            self.set_selected_avatar(char_id)
            self.avatar_changed.emit(char_id)

    def set_selected_avatar(self, avatar_id: int):
        for cid, card in self.cards.items():
            card.set_selected(cid == avatar_id)
        self.lbl_active_id.setText(f"#{avatar_id}")

    def update_selection_from_manager(self):
        self.set_selected_avatar(self.inventory_manager.avatar)
