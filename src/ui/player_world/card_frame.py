"""
CardFrame: container card with military-dark aesthetic and header action bar.
"""
from typing import Optional
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class CompactLabel(QLabel):
    """QLabel with controlled minimum size hint to prevent rigid layout inflation."""

    def minimumSizeHint(self) -> QSize:
        return QSize(50, super().minimumSizeHint().height())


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
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 6, 12, 6)

        self.lbl_title = CompactLabel(title)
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
