"""
CardFrame: Clean Console hairline panel without nested shadows or emoji headers.
"""
from typing import Optional
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..theme import (
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_SUBTLE,
    FONT_UI,
    INK_PRIMARY,
    RADIUS_PANEL,
)


class CompactLabel(QLabel):
    """QLabel with controlled minimum size hint to prevent rigid layout inflation."""

    def minimumSizeHint(self) -> QSize:
        return QSize(50, super().minimumSizeHint().height())


class CardFrame(QFrame):
    """Hairline-bordered panel in the Console design system."""

    def __init__(self, title: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("CardFrame")
        self.setStyleSheet(
            f"QFrame#CardFrame {{"
            f"  background-color: {BG_SURFACE};"
            f"  border: 1px solid {BORDER_DEFAULT};"
            f"  border-radius: {RADIUS_PANEL}px;"
            f"}}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("CardHeader")
        header.setStyleSheet(
            f"QFrame#CardHeader {{"
            f"  background-color: transparent;"
            f"  border: none;"
            f"  border-bottom: 1px solid {BORDER_SUBTLE};"
            f"}}"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 10, 16, 10)

        self.lbl_title = CompactLabel(title)
        self.lbl_title.setStyleSheet(
            f"color: {INK_PRIMARY}; font-weight: 600; font-size: 13px;"
            f"font-family: {FONT_UI}; background: transparent; border: none;"
        )
        header_layout.addWidget(self.lbl_title)
        header_layout.addStretch()

        self.header_actions_layout = QHBoxLayout()
        self.header_actions_layout.setContentsMargins(0, 0, 0, 0)
        self.header_actions_layout.setSpacing(6)
        header_layout.addLayout(self.header_actions_layout)

        layout.addWidget(header)

        self.content_widget = QWidget()
        self.content_widget.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(16, 14, 16, 14)
        self.content_layout.setSpacing(10)
        layout.addWidget(self.content_widget, 1)
