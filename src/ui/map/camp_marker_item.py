"""
CampMarkerItem: interactive map marker for camps on the world map.
Renders official category icons, glowing pulse rings, and tactical tooltips.
"""
from pathlib import Path
from typing import Any, Dict

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QGraphicsItem, QToolTip

from ...config import MAP_ICONS_DIR, resource_path

CATEGORY_COLORS: Dict[str, str] = {
    "crown": "#E5A93C",       # Gold
    "research": "#3CB5E5",    # Cyan / Blue
    "military": "#E5453C",    # Red / Crimson
    "pioneer": "#4CAF50",     # Green
    "makeshift": "#FF9800",   # Amber / Orange
    "tribal": "#B388FF",      # Purple / Mystic
}


class CampMarkerItem(QGraphicsItem):
    """Interactive marker for a single camp on the world map."""

    def __init__(self, camp_data: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.camp = camp_data
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setZValue(10)

        self.is_selected: bool = False
        self.is_hovered: bool = False
        self._pulse_phase: float = 0.0

        icon_rel = self.camp.get("icon", "")
        icon_path = resource_path(icon_rel) if icon_rel else Path("")
        if not icon_rel or not icon_path.exists():
            icon_path = MAP_ICONS_DIR / f"{self.camp.get('category_id', 'crown')}.png"

        if icon_path.exists():
            self.icon_pixmap = QPixmap(str(icon_path))
        else:
            self.icon_pixmap = QPixmap(32, 32)
            self.icon_pixmap.fill(QColor("#E5A93C"))

        self.icon_size = 32.0
        self.half_size = self.icon_size / 2.0
        self.setPos(float(self.camp.get("map_x", 0)), float(self.camp.get("map_y", 0)))

    def boundingRect(self) -> QRectF:
        margin = 36.0
        return QRectF(-margin, -margin, margin * 2, margin * 2)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        cat_id = self.camp.get("category_id", "crown")
        cat_color = QColor(CATEGORY_COLORS.get(cat_id, "#E5A93C"))

        # 1. Pulsing ring when selected
        if self.is_selected:
            pulse_radius = 24.0 + 8.0 * abs(self._pulse_phase)
            pulse_alpha = int(180 * (1.0 - abs(self._pulse_phase) * 0.7))
            pulse_color = QColor(cat_color.red(), cat_color.green(), cat_color.blue(), pulse_alpha)
            painter.setPen(QPen(pulse_color, 2.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0), pulse_radius, pulse_radius)

            # Static inner highlight ring
            painter.setPen(QPen(QColor("#FFFFFF"), 2.0))
            painter.drawEllipse(QPointF(0, 0), 22, 22)

        # 2. Hover glow
        if self.is_hovered:
            glow = QRadialGradient(0, 0, 26)
            glow.setColorAt(0.0, QColor(cat_color.red(), cat_color.green(), cat_color.blue(), 120))
            glow.setColorAt(1.0, QColor(cat_color.red(), cat_color.green(), cat_color.blue(), 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(QPointF(0, 0), 26, 26)

        # 3. Base circular plate
        plate_radius = self.half_size + 3.0
        painter.setPen(QPen(cat_color, 1.5))
        painter.setBrush(QBrush(QColor(16, 20, 26, 220)))
        painter.drawEllipse(QPointF(0, 0), plate_radius, plate_radius)

        # 4. Official Camp Icon
        if not self.icon_pixmap.isNull():
            target_rect = QRectF(-self.half_size, -self.half_size, self.icon_size, self.icon_size)
            painter.drawPixmap(target_rect.toRect(), self.icon_pixmap)

    def set_selected(self, selected: bool):
        self.is_selected = selected
        self.update()

    def update_pulse(self, phase: float):
        self._pulse_phase = phase
        if self.is_selected:
            self.update()

    def hoverEnterEvent(self, event):
        self.is_hovered = True
        self.update()
        super().hoverEnterEvent(event)
        self._show_tooltip(event.screenPos())

    def hoverLeaveEvent(self, event):
        self.is_hovered = False
        self.update()
        QToolTip.hideText()
        super().hoverLeaveEvent(event)

    def _show_tooltip(self, screen_pos):
        name = self.camp.get("name", "Unbekanntes Lager")
        cat = self.camp.get("category", "")
        color_hex = CATEGORY_COLORS.get(self.camp.get("category_id", ""), "#E5A93C")
        x = self.camp.get("ingame_x", 0)
        y = self.camp.get("ingame_y", 0)
        z = self.camp.get("ingame_z", 0)

        html = f"""
        <div style="background-color: #11151A; color: #E0E6ED; border: 1px solid #2B3442;
                    border-radius: 6px; padding: 8px 12px; font-family: 'Segoe UI', sans-serif;">
            <div style="font-size: 13px; font-weight: bold; color: #FFFFFF; margin-bottom: 2px;">
                {name}
            </div>
            <div style="font-size: 11px; font-weight: 600; color: {color_hex}; margin-bottom: 6px;">
                ● {cat}
            </div>
            <div style="font-size: 11px; color: #8F9CAE; line-height: 1.4;">
                <span style="color: #4CAF50;">X:</span> <b>{x:+.0f}</b> &nbsp;|&nbsp;
                <span style="color: #4CAF50;">Y:</span> <b>{y:+.0f}</b> (Nord/Süd)<br>
                <span style="color: #3CB5E5;">Höhe:</span> <b>{z:.0f} m</b>
            </div>
            <div style="font-size: 10px; color: #E5A93C; margin-top: 6px; border-top: 1px solid #222933; padding-top: 4px;">
                <i>Klicken zum Festlegen als Spawnpunkt</i>
            </div>
        </div>
        """
        QToolTip.showText(screen_pos, html)
