"""
FogOverlayItem: Renders authentic in-game Fog-of-War directly on the world map.
Uses high-resolution soft-blurred atmospheric overlays matching the Avalanche engine:
  - 'island': Darkened ocean (#0B0E14) with natural coastline falloff & ambient mist.
  - 'box': Full 64x64 bounding box reveal.
  - 'reset': Dense atmospheric fog covering the entire map (0% revealed).
"""
from typing import Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QPixmap
from PyQt6.QtWidgets import QGraphicsItem

from ...config import MAP_DIR


class FogOverlayItem(QGraphicsItem):
    """QGraphicsItem overlay that paints atmospheric Fog of War above the world map."""

    MAP_BOUNDS = QRectF(0.0, 0.0, 4096.0, 4096.0)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setZValue(6)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.mode: str = "island"
        self.overlay_visible: bool = True

        self._island_pixmap: Optional[QPixmap] = None
        self._box_pixmap: Optional[QPixmap] = None
        self._reset_pixmap: Optional[QPixmap] = None

        island_file = MAP_DIR / "fog_island_overlay.png"
        if island_file.exists():
            self._island_pixmap = QPixmap(str(island_file))

        box_file = MAP_DIR / "fog_box_overlay.png"
        if box_file.exists():
            self._box_pixmap = QPixmap(str(box_file))

        reset_file = MAP_DIR / "fog_reset_overlay.png"
        if reset_file.exists():
            self._reset_pixmap = QPixmap(str(reset_file))

    def boundingRect(self) -> QRectF:
        return self.MAP_BOUNDS

    def set_mode(self, mode: str):
        if self.mode != mode:
            self.mode = mode
            self.update()

    def set_overlay_visible(self, visible: bool):
        if self.overlay_visible != visible:
            self.overlay_visible = visible
            self.update()

    def paint(self, painter: QPainter, option, widget=None):
        if not self.overlay_visible:
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        if self.mode == "island":
            if self._island_pixmap and not self._island_pixmap.isNull():
                painter.drawPixmap(0, 0, self._island_pixmap)
        elif self.mode in ("box", "block"):
            if self._box_pixmap and not self._box_pixmap.isNull():
                painter.drawPixmap(0, 0, self._box_pixmap)
        elif self.mode == "reset":
            if self._reset_pixmap and not self._reset_pixmap.isNull():
                painter.drawPixmap(0, 0, self._reset_pixmap)

        painter.restore()
