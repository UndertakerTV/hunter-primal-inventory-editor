"""
MapScene: QGraphicsScene holding the 4096px world map, camps, player marker, and fog overlay.
"""
from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QRectF, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QPixmap
from PyQt6.QtWidgets import QGraphicsPixmapItem, QGraphicsScene

from .camp_marker_item import CampMarkerItem
from .fog_overlay_item import FogOverlayItem
from .player_marker_item import PlayerMarkerItem


class MapScene(QGraphicsScene):
    """Graphics scene holding the stitched world map and interactive markers."""

    camp_clicked = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackgroundBrush(QBrush(QColor("#0D1117")))

        self.map_pixmap_item: Optional[QGraphicsPixmapItem] = None
        self.fog_overlay_item: FogOverlayItem = FogOverlayItem()
        self.fog_outline_item: FogOverlayItem = self.fog_overlay_item  # Alias for backward compatibility
        self.addItem(self.fog_overlay_item)
        self.camp_markers: Dict[str, CampMarkerItem] = {}
        self.player_marker: Optional[PlayerMarkerItem] = None

    def load_map(self, map_path: Path) -> bool:
        """Load background map pixmap."""
        if not map_path.exists():
            return False

        pixmap = QPixmap(str(map_path))
        if pixmap.isNull():
            return False

        if self.map_pixmap_item is not None:
            self.removeItem(self.map_pixmap_item)

        self.map_pixmap_item = QGraphicsPixmapItem(pixmap)
        self.map_pixmap_item.setZValue(0)
        self.addItem(self.map_pixmap_item)
        self.setSceneRect(QRectF(pixmap.rect()))
        return True

    def populate_camps(self, camps: List[Dict[str, Any]]):
        """Clear and create all 25 camp marker items."""
        for marker in self.camp_markers.values():
            self.removeItem(marker)
        self.camp_markers.clear()

        for camp in camps:
            item = CampMarkerItem(camp)
            self.addItem(item)
            self.camp_markers[camp["id"]] = item

        if self.player_marker is None:
            self.player_marker = PlayerMarkerItem()
            self.addItem(self.player_marker)

    def mousePressEvent(self, event):
        item = self.itemAt(event.scenePos(), self.views()[0].transform() if self.views() else None)
        if isinstance(item, CampMarkerItem):
            self.camp_clicked.emit(item.camp)
            event.accept()
            return
        super().mousePressEvent(event)
