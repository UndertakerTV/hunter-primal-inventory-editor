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
from .live_map_items import LiveChestMarkerItem, LiveDinoMarkerItem
from .player_marker_item import PlayerMarkerItem


class MapScene(QGraphicsScene):
    """Graphics scene holding the stitched world map and interactive markers."""

    camp_clicked = pyqtSignal(dict)
    camp_context_menu = pyqtSignal(dict, object)       # (camp_dict, QPoint global_pos)
    chest_clicked = pyqtSignal(object, object)         # (ChestEntry, QPoint global_pos)
    dino_clicked = pyqtSignal(object, object)          # (DinoEntry, QPoint global_pos)
    live_teleport_requested = pyqtSignal(float, float, str)
    live_dino_context_menu = pyqtSignal(object, object)  # (DinoEntry, QPoint global_pos)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackgroundBrush(QBrush(QColor("#0D1117")))

        self.map_pixmap_item: Optional[QGraphicsPixmapItem] = None
        self.fog_overlay_item: FogOverlayItem = FogOverlayItem()
        self.fog_outline_item: FogOverlayItem = self.fog_overlay_item  # Alias for backward compatibility
        self.addItem(self.fog_overlay_item)
        self.camp_markers: Dict[str, CampMarkerItem] = {}
        self.player_marker: Optional[PlayerMarkerItem] = None
        self._live_dino_items: List[LiveDinoMarkerItem] = []
        self._live_chest_items: List[LiveChestMarkerItem] = []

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

    def update_live_dinos(self, dinos, icon_size: float = 32.0) -> None:
        """Replace live dinosaur markers on the map."""
        for item in self._live_dino_items:
            self.removeItem(item)
        self._live_dino_items.clear()
        for dino in dinos:
            item = LiveDinoMarkerItem(dino, icon_size=icon_size)
            self.addItem(item)
            self._live_dino_items.append(item)

    def update_live_chests(self, chests, icon_size: float = 28.0) -> None:
        """Replace live loot crate markers on the map."""
        for item in self._live_chest_items:
            self.removeItem(item)
        self._live_chest_items.clear()
        for chest in chests:
            item = LiveChestMarkerItem(chest, icon_size=icon_size)
            self.addItem(item)
            self._live_chest_items.append(item)

    def set_camps_visible(self, visible: bool) -> None:
        for marker in self.camp_markers.values():
            marker.setVisible(visible)

    def clear_live_entities(self) -> None:
        self.update_live_dinos([])
        self.update_live_chests([])

    def mousePressEvent(self, event):
        if event.button() == event.button().LeftButton:
            item = self.itemAt(event.scenePos(), self.views()[0].transform() if self.views() else None)
            if isinstance(item, LiveDinoMarkerItem):
                self.dino_clicked.emit(item.dino, event.screenPos())
                event.accept()
                return
            if isinstance(item, LiveChestMarkerItem):
                self.chest_clicked.emit(item.chest, event.screenPos())
                event.accept()
                return
            if isinstance(item, CampMarkerItem):
                self.camp_clicked.emit(item.camp)
                event.accept()
                return
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        item = self.itemAt(event.scenePos(), self.views()[0].transform() if self.views() else None)
        if isinstance(item, LiveDinoMarkerItem):
            self.live_dino_context_menu.emit(item.dino, event.screenPos())
            event.accept()
            return
        if isinstance(item, CampMarkerItem):
            self.camp_context_menu.emit(item.camp, event.screenPos())
            event.accept()
            return
        super().contextMenuEvent(event)

    def mouseDoubleClickEvent(self, event):
        item = self.itemAt(event.scenePos(), self.views()[0].transform() if self.views() else None)
        if isinstance(item, LiveDinoMarkerItem):
            self.live_teleport_requested.emit(
                item.dino.x, item.dino.z, f"{item.dino.display_name} ({int(round(item.dino.distance))}m)"
            )
            event.accept()
            return
        if isinstance(item, LiveChestMarkerItem):
            self.live_teleport_requested.emit(
                item.chest.x, item.chest.z, f"Kiste ({len(item.chest.items)} Items)"
            )
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
