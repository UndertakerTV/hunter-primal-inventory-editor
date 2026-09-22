"""
Character selection view for theHunter: Primal Savegame Inventory Editor.
Provides an authentic in-game UI to choose between the 4 playable survivor avatars.
"""
from pathlib import Path
from typing import Dict, Optional
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPen,
    QPixmap
)
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget
)
from ..config import CHARACTERS, CHARACTERS_DIR
from ..core.inventory_manager import InventoryManager


class CharacterCard(QWidget):
    """
    Vertical card representing a single playable character.
    Features the character portrait, glowing red selection border (when active),
    dark subtle border with hover highlight (when inactive), and title/ID labels.
    """
    clicked = pyqtSignal(int)

    def __init__(self, char_data: dict, is_selected: bool = False, parent=None):
        super().__init__(parent)
        self.char_id: int = char_data["id"]
        self.char_name: str = char_data["name"]
        self.image_filename: str = char_data["image"]
        self.is_selected: bool = is_selected
        self._is_hovered: bool = False

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(210)

        self._init_ui()
        self.update_style()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(10)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # 1. Portrait Box (framed container)
        self.portrait_box = QFrame(self)
        self.portrait_box.setFixedSize(196, 420)
        portrait_layout = QVBoxLayout(self.portrait_box)
        portrait_layout.setContentsMargins(0, 0, 0, 0)
        portrait_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Character Image Label
        self.lbl_image = QLabel(self.portrait_box)
        self.lbl_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_image.setStyleSheet("background: transparent;")
        self.lbl_image.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        img_path = CHARACTERS_DIR / self.image_filename
        if img_path.exists():
            pix = QPixmap(str(img_path))
            if not pix.isNull():
                scaled_pix = pix.scaled(
                    188, 410,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.lbl_image.setPixmap(scaled_pix)
        portrait_layout.addWidget(self.lbl_image)

        main_layout.addWidget(self.portrait_box)

        # 2. Labels Area (Below the portrait box)
        labels_layout = QVBoxLayout()
        labels_layout.setContentsMargins(0, 0, 0, 0)
        labels_layout.setSpacing(2)
        labels_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # Name / Title Label
        self.lbl_title = QLabel(self.char_name, self)
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font_title = QFont("Segoe UI", 11, QFont.Weight.Bold)
        self.lbl_title.setFont(font_title)
        labels_layout.addWidget(self.lbl_title)

        # Avatar ID Label
        self.lbl_id = QLabel(f"ID: {self.char_id}", self)
        self.lbl_id.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font_id = QFont("Consolas", 9)
        self.lbl_id.setFont(font_id)
        labels_layout.addWidget(self.lbl_id)

        main_layout.addLayout(labels_layout)

    def set_selected(self, selected: bool):
        if self.is_selected != selected:
            self.is_selected = selected
            self.update_style()

    def update_style(self):
        """Update borders, glowing drop shadow effect, and label colors."""
        if self.is_selected:
            # Striking Red Glowing Border (original game aesthetic)
            self.portrait_box.setStyleSheet("""
                QFrame {
                    background-color: rgba(18, 22, 28, 230);
                    border: 2px solid #FF1A1A;
                    border-radius: 3px;
                }
            """)
            glow = QGraphicsDropShadowEffect(self.portrait_box)
            glow.setBlurRadius(24)
            glow.setColor(QColor(255, 26, 26, 220))
            glow.setOffset(0, 0)
            self.portrait_box.setGraphicsEffect(glow)

            self.lbl_title.setStyleSheet("color: #FF5A5A; font-weight: bold; background: transparent;")
            self.lbl_id.setStyleSheet("color: #D8DEE9; background: transparent;")
        elif self._is_hovered:
            # Hover state for inactive character
            self.portrait_box.setStyleSheet("""
                QFrame {
                    background-color: rgba(22, 28, 38, 230);
                    border: 1px solid #5DADE2;
                    border-radius: 3px;
                }
            """)
            hover_glow = QGraphicsDropShadowEffect(self.portrait_box)
            hover_glow.setBlurRadius(16)
            hover_glow.setColor(QColor(93, 173, 226, 150))
            hover_glow.setOffset(0, 0)
            self.portrait_box.setGraphicsEffect(hover_glow)

            self.lbl_title.setStyleSheet("color: #ECEFF4; background: transparent;")
            self.lbl_id.setStyleSheet("color: #88C0D0; background: transparent;")
        else:
            # Default inactive state: subtle dark border, no glow
            self.portrait_box.setStyleSheet("""
                QFrame {
                    background-color: rgba(14, 18, 24, 200);
                    border: 1px solid #232D3B;
                    border-radius: 3px;
                }
            """)
            self.portrait_box.setGraphicsEffect(None)

            self.lbl_title.setStyleSheet("color: #8C9BB0; background: transparent;")
            self.lbl_id.setStyleSheet("color: #556275; background: transparent;")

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
    """
    Full view for selecting survivor characters.
    Renders the tactical dark grid background and displays the 4 character cards centered.
    """
    avatar_changed = pyqtSignal(int)

    def __init__(self, inventory_manager: InventoryManager, parent=None):
        super().__init__(parent)
        self.inventory_manager = inventory_manager
        self.cards: Dict[int, CharacterCard] = {}

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background-color: #101317;")

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 15, 20, 15)
        main_layout.setSpacing(12)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addStretch(1)

        # Header Title Banner
        header_widget = QWidget(self)
        header_widget.setStyleSheet("background: transparent;")
        header_layout = QVBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(4)
        header_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_header = QLabel("CHARAKTERAUSWAHL", header_widget)
        lbl_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_header.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        lbl_header.setStyleSheet("color: #D8DEE9; letter-spacing: 2px; background: transparent;")
        header_layout.addWidget(lbl_header)

        lbl_sub = QLabel("Wähle deinen Überlebenden für Primal Eden", header_widget)
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setFont(QFont("Segoe UI", 9))
        lbl_sub.setStyleSheet("color: #707D8F; background: transparent;")
        header_layout.addWidget(lbl_sub)

        main_layout.addWidget(header_widget)
        main_layout.addSpacing(10)

        # Cards Row
        cards_widget = QWidget(self)
        cards_widget.setStyleSheet("background: transparent;")
        cards_layout = QHBoxLayout(cards_widget)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setSpacing(24)
        cards_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        cards_layout.addStretch(1)

        current_avatar = self.inventory_manager.avatar
        for char_data in CHARACTERS:
            cid = char_data["id"]
            card = CharacterCard(char_data, is_selected=(cid == current_avatar), parent=cards_widget)
            card.clicked.connect(self._on_card_clicked)
            self.cards[cid] = card
            cards_layout.addWidget(card)

        cards_layout.addStretch(1)
        main_layout.addWidget(cards_widget)

        main_layout.addStretch(2)

    def paintEvent(self, event):
        """Paint the native tactical dotted grid background across the entire view."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(16, 19, 23))

        # Tactical Dot Grid
        painter.setPen(QPen(QColor(24, 28, 35), 1, Qt.PenStyle.DotLine))
        for x in range(0, self.width(), 40):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 40):
            painter.drawLine(0, y, self.width(), y)
        super().paintEvent(event)

    def _on_card_clicked(self, char_id: int):
        """Handler when a character card is clicked."""
        if self.inventory_manager.avatar != char_id:
            self.inventory_manager.avatar = char_id
            self.set_selected_avatar(char_id)
            self.avatar_changed.emit(char_id)

    def set_selected_avatar(self, avatar_id: int):
        """Update card visual states to highlight the specified avatar ID."""
        for cid, card in self.cards.items():
            card.set_selected(cid == avatar_id)

    def update_selection_from_manager(self):
        """Refresh card selection state from current inventory_manager.avatar."""
        self.set_selected_avatar(self.inventory_manager.avatar)
