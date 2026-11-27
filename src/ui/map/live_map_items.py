"""Live Dinosaur & Loot Crate QGraphicsItems for the interactive 4K world map."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QGraphicsItem

from ...config import MAP_ICONS_DIR
from ...core.dino_esp import CHEST_COLOR_HEX, ChestEntry, DinoEntry

SPECIES_ICON_FILES: dict[str, str] = {
    "animal.t_rex_agent": "dino_t_rex.png",
    "animal.utahraptor_agent": "dino_utahraptor.png",
    "animal.velociraptor_agent": "dino_velociraptor.png",
    "animal.triceratops_agent": "dino_triceratops.png",
    "animal.quetzalcoatlus_agent": "dino_quetzalcoatlus.png",
}
CHEST_ICON_FILE = "chest_crate.png"

_PIXMAP_CACHE: dict[str, QPixmap] = {}


def _get_cached_icon(filename: str) -> Optional[QPixmap]:
    if filename in _PIXMAP_CACHE:
        pm = _PIXMAP_CACHE[filename]
        return pm if not pm.isNull() else None
    path: Path = MAP_ICONS_DIR / filename
    pm = QPixmap(str(path)) if path.exists() else QPixmap()
    _PIXMAP_CACHE[filename] = pm
    return pm if not pm.isNull() else None


def world_to_map_coords(ingame_x: float, ingame_z: float) -> tuple[float, float]:
    """Convert in-game world (X, Z) in [-16384, +16384] to 4096x4096 map pixel coordinates."""
    return 2048.0 + float(ingame_x) / 8.0, 2048.0 + float(ingame_z) / 8.0


class LiveDinoMarkerItem(QGraphicsItem):
    """Zoom-invariant live dinosaur icon on the 4K world map."""

    def __init__(self, dino: DinoEntry, icon_size: float = 32.0) -> None:
        super().__init__()
        self.dino = dino
        self._icon_size = max(14.0, min(72.0, float(icon_size)))
        self._icon = _get_cached_icon(SPECIES_ICON_FILES.get(dino.species_key, ""))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        self.setAcceptHoverEvents(True)
        self.setZValue(32 if dino.is_special else 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        mx, my = world_to_map_coords(dino.x, dino.z)
        self.setPos(mx, my)

        gender_txt = "♂ Männlich" if dino.gender == 0 else "♀ Weiblich"
        hp_txt = (
            "Tot"
            if dino.is_dead
            else (f"{dino.health / 1000.0:.0f}k HP" if dino.health >= 10000.0 else f"{int(round(dino.health))} HP")
        )
        sp_badge = " <b style='color:#F59E0B;'>★ SPEZIAL</b>" if dino.is_special else ""
        self.setToolTip(
            f"<b>{dino.display_name}</b>{sp_badge}<br>"
            f"{gender_txt} | {hp_txt}<br>"
            f"Entfernung: <b>{int(round(dino.distance))} m</b><br>"
            f"X: {dino.x:+.0f} | Z: {dino.z:+.0f}<br>"
            f"<span style='color:#34D399;'>Doppelklick: Hierhin teleportieren</span>"
        )

    def boundingRect(self) -> QRectF:
        is_sp = self.dino.is_special and not self.dino.is_dead
        r = (self._icon_size * 0.68) + (4.0 if is_sp else 2.0)
        return QRectF(-r, -r, r * 2.0, r * 2.0)

    def paint(self, painter: QPainter, _option, _widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        col = QColor(self.dino.color_hex)

        if self._icon is not None:
            is_sp = self.dino.is_special and not self.dino.is_dead
            icon_sz = self._icon_size * (1.15 if is_sp else 1.0)
            rad = icon_sz * 0.58
            # Dark circular badge with species-colored border so the silhouette pops on any terrain
            painter.setPen(QPen(col, 2.4 if is_sp else 1.6))
            painter.setBrush(QBrush(QColor(15, 20, 28, 225 if is_sp else 205)))
            painter.drawEllipse(QPointF(0.0, 0.0), rad, rad)
            if is_sp:
                painter.setPen(QPen(QColor("#FEF08A"), 1.2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QPointF(0.0, 0.0), rad + 2.2, rad + 2.2)

            target = QRectF(-icon_sz / 2.0, -icon_sz / 2.0, icon_sz, icon_sz)
            painter.drawPixmap(target, self._icon, QRectF(self._icon.rect()))
            return

        # Fallback if icon file missing
        painter.setPen(QPen(QColor(0, 0, 0, 200), 1.5))
        painter.setBrush(QBrush(col))
        painter.drawEllipse(QPointF(0.0, 0.0), 5.0, 5.0)


class LiveChestMarkerItem(QGraphicsItem):
    """Zoom-invariant live loot crate icon on the 4K world map."""

    def __init__(self, chest: ChestEntry, icon_size: float = 28.0) -> None:
        super().__init__()
        self.chest = chest
        self._icon_size = max(14.0, min(64.0, float(icon_size)))
        self._icon = _get_cached_icon(CHEST_ICON_FILE)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        self.setAcceptHoverEvents(True)
        self.setZValue(26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        mx, my = world_to_map_coords(chest.x, chest.z)
        self.setPos(mx, my)

        items_html = "<br>".join(f"• {it}" for it in chest.items[:10])
        if len(chest.items) > 10:
            items_html += f"<br><i>+{len(chest.items) - 10} weitere...</i>"
        self.setToolTip(
            f"<b style='color:{CHEST_COLOR_HEX};'>📦 Ausrüstungs-Kiste ({len(chest.items)})</b><br>"
            f"Entfernung: <b>{int(round(chest.distance))} m</b><br>"
            f"{items_html}<br>"
            f"<span style='color:#34D399;'>Doppelklick: Hierhin teleportieren</span>"
        )

    def boundingRect(self) -> QRectF:
        r = self._icon_size * 0.62
        return QRectF(-r, -r, r * 2.0, r * 2.0)

    def paint(self, painter: QPainter, _option, _widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        if self._icon is not None:
            half = self._icon_size * 0.55
            painter.setPen(QPen(QColor(CHEST_COLOR_HEX), 1.5))
            painter.setBrush(QBrush(QColor(12, 20, 28, 215)))
            painter.drawRoundedRect(QRectF(-half, -half, half * 2.0, half * 2.0), 4.0, 4.0)
            ih = self._icon_size * 0.5
            painter.drawPixmap(QRectF(-ih, -ih, ih * 2.0, ih * 2.0), self._icon, QRectF(self._icon.rect()))
            return

        painter.setPen(QPen(QColor(0, 0, 0, 210), 1.5))
        painter.setBrush(QBrush(QColor(CHEST_COLOR_HEX)))
        painter.drawRect(QRectF(-5.0, -5.0, 10.0, 10.0))
