"""
PlayerMarkerItem: displays the player's current saved spawn position on the map with a glowing marker.
"""
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen, QPixmap, QPolygonF, QRadialGradient
from PyQt6.QtWidgets import QGraphicsItem

from ...config import MAP_ICONS_DIR


class PlayerMarkerItem(QGraphicsItem):
    """Displays the player's position and live facing direction on the map."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setZValue(25)
        self.setVisible(False)

        player_icon_path = MAP_ICONS_DIR / "player.png"
        if player_icon_path.exists():
            self.pixmap = QPixmap(str(player_icon_path))
        else:
            self.pixmap = QPixmap(24, 24)
            self.pixmap.fill(QColor("#2ECC71"))

        self.size = 24.0
        self.yaw: float = 0.0

    def set_yaw(self, yaw_deg: float) -> None:
        self.yaw = float(yaw_deg)
        self.update()

    def boundingRect(self) -> QRectF:
        m = 36.0
        return QRectF(-m, -m, m * 2, m * 2)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # 1. Outer soft green glow
        glow_grad = QRadialGradient(0, 0, 22.0)
        glow_grad.setColorAt(0.0, QColor(46, 204, 113, 160))
        glow_grad.setColorAt(0.7, QColor(46, 204, 113, 50))
        glow_grad.setColorAt(1.0, QColor(46, 204, 113, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(glow_grad))
        painter.drawEllipse(QPointF(0, 0), 22, 22)

        # 2. Rotated directional cone & pointer arrow (0 deg = North / Up)
        painter.save()
        painter.rotate(self.yaw)
        cone = QPolygonF([QPointF(0, 0), QPointF(-15, -34), QPointF(15, -34)])
        cone_grad = QRadialGradient(0, 0, 35.0)
        cone_grad.setColorAt(0.0, QColor(52, 211, 153, 165))
        cone_grad.setColorAt(1.0, QColor(52, 211, 153, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(cone_grad))
        painter.drawPolygon(cone)

        arrow = QPolygonF([QPointF(0, -24), QPointF(-7, -12), QPointF(7, -12)])
        painter.setPen(QPen(QColor(16, 44, 22, 230), 1.5))
        painter.setBrush(QBrush(QColor(52, 211, 153, 255)))
        painter.drawPolygon(arrow)
        painter.restore()

        # 3. Green circle background with bright border
        painter.setPen(QPen(QColor(46, 204, 113, 255), 2.5))
        painter.setBrush(QBrush(QColor(16, 44, 22, 230)))
        painter.drawEllipse(QPointF(0, 0), 14, 14)

        # 4. Player icon rotated with facing direction
        if not self.pixmap.isNull():
            painter.save()
            painter.rotate(self.yaw)
            painter.drawPixmap(
                QRectF(-self.size / 2, -self.size / 2, self.size, self.size).toRect(),
                self.pixmap
            )
            painter.restore()
