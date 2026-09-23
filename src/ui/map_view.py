"""
Interactive Map View for theHunter: Primal Savegame Editor.
Displays the high-resolution world map, 25 camps with official icons,
smooth zoom/pan, hover tooltips, and click-to-set spawn point.
"""
from pathlib import Path
import json
import math
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import (
    QPoint, QPointF, QRectF, Qt, pyqtSignal, QTimer, QTimeLine
)
from PyQt6.QtGui import (
    QBrush, QColor, QCursor, QFont, QIcon, QPainter, QPen,
    QPixmap, QRadialGradient, QWheelEvent, QMouseEvent
)
from PyQt6.QtWidgets import (
    QGraphicsItem, QGraphicsPixmapItem, QGraphicsScene, QGraphicsView,
    QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget, QFrame,
    QGraphicsDropShadowEffect, QToolTip
)

from ..config import MAP_IMAGE_PATH, CAMPS_DB_PATH, MAP_ICONS_DIR, MAP_DIR


CATEGORY_COLORS = {
    "crown": "#E5A93C",       # Gold
    "research": "#3CB5E5",    # Cyan / Blue
    "military": "#E5453C",    # Red / Crimson
    "pioneer": "#4CAF50",     # Green
    "makeshift": "#FF9800",   # Amber / Orange
    "tribal": "#B388FF",      # Purple / Mystic
}

SPAWN_BTN_DEFAULT_STYLE = """
    QPushButton {
        background-color: #D32F2F;
        color: #FFFFFF;
        border: 1px solid #E53935;
        border-radius: 5px;
        padding: 8px 18px;
        font-size: 12px;
        font-weight: bold;
        letter-spacing: 0.5px;
    }
    QPushButton:hover {
        background-color: #F44336;
        border-color: #FF5252;
    }
    QPushButton:disabled {
        background-color: #2A303A;
        color: #556070;
        border-color: #384250;
    }
"""

SPAWN_BTN_SUCCESS_STYLE = """
    QPushButton {
        background-color: #2E7D32;
        color: #FFFFFF;
        border: 1px solid #4CAF50;
        border-radius: 5px;
        padding: 8px 18px;
        font-size: 12px;
        font-weight: bold;
        letter-spacing: 0.5px;
    }
    QPushButton:hover {
        background-color: #388E3C;
        border-color: #66BB6A;
    }
"""


class CampMarkerItem(QGraphicsItem):
    """Interactive marker for a single camp on the world map."""

    def __init__(self, camp_data: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.camp = camp_data
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setZValue(10)

        # Marker properties
        self.is_selected: bool = False
        self.is_hovered: bool = False
        self._pulse_phase: float = 0.0

        # Load icon
        icon_path = Path(self.camp.get("icon", ""))
        if not icon_path.exists():
            # Fallback to local icons dir
            icon_path = MAP_ICONS_DIR / f"{self.camp.get('category_id', 'crown')}.png"

        if icon_path.exists():
            self.icon_pixmap = QPixmap(str(icon_path))
        else:
            self.icon_pixmap = QPixmap(32, 32)
            self.icon_pixmap.fill(QColor("#E5A93C"))

        # Icon size on map
        self.icon_size = 32.0
        self.half_size = self.icon_size / 2.0

        # Place at map coordinates
        self.setPos(float(self.camp.get("map_x", 0)), float(self.camp.get("map_y", 0)))

    def boundingRect(self) -> QRectF:
        # Include space for the selection ring and pulse effect (radius ~32)
        margin = 36.0
        return QRectF(-margin, -margin, margin * 2, margin * 2)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        cat_id = self.camp.get("category_id", "crown")
        cat_color = QColor(CATEGORY_COLORS.get(cat_id, "#E5A93C"))

        # 1. Selection glowing reticle (active spawn point)
        if self.is_selected:
            pulse_radius = 24.0 + math.sin(self._pulse_phase) * 3.0
            alpha = int(180 + math.sin(self._pulse_phase) * 60)

            # Outer glow
            glow_grad = QRadialGradient(0, 0, pulse_radius + 12)
            glow_grad.setColorAt(0.0, QColor(255, 26, 26, 120))
            glow_grad.setColorAt(0.6, QColor(255, 26, 26, 60))
            glow_grad.setColorAt(1.0, QColor(255, 26, 26, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(glow_grad))
            painter.drawEllipse(QPointF(0, 0), pulse_radius + 12, pulse_radius + 12)

            # Pulsing target ring
            ring_pen = QPen(QColor(255, 40, 40, alpha), 2.5)
            painter.setPen(ring_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0), pulse_radius, pulse_radius)

            # 4 Tactical corner crosshairs
            ch_pen = QPen(QColor(255, 80, 80, 220), 2.0)
            painter.setPen(ch_pen)
            d1, d2 = pulse_radius - 4, pulse_radius + 5
            painter.drawLine(QPointF(0, -d1), QPointF(0, -d2))
            painter.drawLine(QPointF(0, d1), QPointF(0, d2))
            painter.drawLine(QPointF(-d1, 0), QPointF(-d2, 0))
            painter.drawLine(QPointF(d1, 0), QPointF(d2, 0))

        # 2. Hover ring
        elif self.is_hovered:
            hover_pen = QPen(cat_color, 2.0)
            painter.setPen(hover_pen)
            painter.setBrush(QBrush(QColor(cat_color.red(), cat_color.green(), cat_color.blue(), 40)))
            painter.drawEllipse(QPointF(0, 0), 22.0, 22.0)

        # 3. Base icon backdrop shadow
        shadow_pen = QPen(QColor(0, 0, 0, 180), 1.0)
        painter.setPen(shadow_pen)
        painter.setBrush(QBrush(QColor(15, 18, 22, 230)))
        painter.drawRoundedRect(
            QRectF(-self.half_size - 1, -self.half_size - 1, self.icon_size + 2, self.icon_size + 2),
            3, 3
        )

        # 4. Draw original icon pixmap
        painter.drawPixmap(
            QRectF(-self.half_size, -self.half_size, self.icon_size, self.icon_size).toRect(),
            self.icon_pixmap
        )

        # 5. Category accent border
        border_pen = QPen(cat_color if (self.is_hovered or self.is_selected) else QColor(180, 195, 210, 180), 1.5)
        painter.setPen(border_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(
            QRectF(-self.half_size, -self.half_size, self.icon_size, self.icon_size),
            2, 2
        )

    def hoverEnterEvent(self, event):
        self.is_hovered = True
        self.update()
        self._show_tactical_tooltip(event.screenPos())
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.is_hovered = False
        self.update()
        QToolTip.hideText()
        super().hoverLeaveEvent(event)

    def _show_tactical_tooltip(self, screen_pos: QPoint):
        cat = self.camp.get("category", "Lager")
        cat_id = self.camp.get("category_id", "crown")
        color_hex = CATEGORY_COLORS.get(cat_id, "#E5A93C")
        name = self.camp.get("name", "Unbekannt")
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


class PlayerMarkerItem(QGraphicsItem):
    """Displays the player's exact current saved position on the map with a glowing green marker."""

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

    def boundingRect(self) -> QRectF:
        m = 26.0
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

        # 2. Distinct green circle background with bright crisp border
        painter.setPen(QPen(QColor(46, 204, 113, 255), 2.5))
        painter.setBrush(QBrush(QColor(16, 44, 22, 230)))
        painter.drawEllipse(QPointF(0, 0), 14, 14)

        # 3. Draw player icon
        if not self.pixmap.isNull():
            painter.drawPixmap(
                QRectF(-self.size / 2, -self.size / 2, self.size, self.size).toRect(),
                self.pixmap
            )


class FogOverlayItem(QGraphicsItem):
    """
    Renders authentic in-game Fog-of-War directly on the world map.
    Uses high-resolution soft-blurred atmospheric overlays matching the Avalanche engine:
      - 'island': Darkened ocean (#0B0E14, 88% opacity) with natural coastline falloff & ambient mist.
                  Reveals 100% of the island landmass, southern peninsula, SW islet, SE volcano, and all camps.
      - 'reset': Dense atmospheric fog covering the entire map (0% revealed).
    """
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

    # Aliases for backward compatibility
    set_outline_visible = set_overlay_visible

    @property
    def outline_visible(self) -> bool:
        return self.overlay_visible

    @outline_visible.setter
    def outline_visible(self, val: bool):
        self.set_overlay_visible(val)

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


# Backward compatibility alias
FogOutlineItem = FogOverlayItem


class MapScene(QGraphicsScene):
    """Graphics scene holding the stitched world map and interactive markers."""

    camp_clicked = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackgroundBrush(QBrush(QColor("#0D1117")))

        self.map_pixmap_item: Optional[QGraphicsPixmapItem] = None
        self.fog_overlay_item: FogOverlayItem = FogOverlayItem()
        self.fog_outline_item: FogOverlayItem = self.fog_overlay_item  # Alias
        self.addItem(self.fog_overlay_item)
        self.camp_markers: Dict[str, CampMarkerItem] = {}
        self.player_marker: Optional[PlayerMarkerItem] = None
        self.camp_markers: Dict[str, CampMarkerItem] = {}
        self.player_marker: Optional[PlayerMarkerItem] = None

    def load_map(self, map_path: Path):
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

        # Player marker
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


class MapView(QWidget):
    """
    Main interactive Map widget with zooming, panning, HUD, and camp controls.
    """
    camp_selected = pyqtSignal(dict)      # Preview / selection
    spawn_committed = pyqtSignal(dict)    # Active user confirmation via button
    fog_mode_selected = pyqtSignal(str)   # Mode changed: "island", "box", "reset"
    reveal_map_requested = pyqtSignal()   # User requested 100% full map reveal
    reset_fog_requested = pyqtSignal()    # User requested fog reset

    def __init__(self, parent=None):
        super().__init__(parent)

        self.camps: List[Dict[str, Any]] = []
        self.selected_camp: Optional[Dict[str, Any]] = None
        self._current_zoom: float = 1.0
        self.current_fog_mode: str = "island"
        self.fog_visible: bool = True
        self.outline_visible: bool = True  # Backward compatibility alias

        self._init_ui()
        self._load_camps_data()
        self._load_map_graphics()

        # Pulse timer for selected camp marker animation
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._on_pulse_tick)
        self._pulse_timer.start(30)  # ~33 FPS

        # Feedback reset timer for spawn button
        self._spawn_btn_timer = QTimer(self)
        self._spawn_btn_timer.setSingleShot(True)
        self._spawn_btn_timer.timeout.connect(self._reset_spawn_button)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Top status / search header
        header = QFrame()
        header.setFixedHeight(44)
        header.setStyleSheet("""
            QFrame {
                background-color: #151922;
                border-bottom: 1px solid #242C38;
            }
        """)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(16, 0, 16, 0)

        title_lbl = QLabel("🗺  INSEL-WELTKARTE & SPAWNPUNKTE")
        title_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #E0E6ED; letter-spacing: 1px;")
        h_layout.addWidget(title_lbl)

        h_layout.addStretch()

        # Legend badges
        legend_layout = QHBoxLayout()
        legend_layout.setSpacing(12)
        for cat_name, col in [("Krone", "#E5A93C"), ("Forschung", "#3CB5E5"), ("Militär", "#E5453C"),
                              ("Pionier", "#4CAF50"), ("Behelfsmäßig", "#FF9800"), ("Tribal", "#B388FF")]:
            dot_lbl = QLabel(f"<span style='color: {col};'>●</span> <span style='color: #8F9CAE; font-size: 11px;'>{cat_name}</span>")
            legend_layout.addWidget(dot_lbl)
        h_layout.addLayout(legend_layout)

        main_layout.addWidget(header)

        # 2. Map View Container (with overlay floating controls)
        view_container = QWidget()
        v_container_layout = QVBoxLayout(view_container)
        v_container_layout.setContentsMargins(0, 0, 0, 0)

        self.scene = MapScene(self)
        self.scene.camp_clicked.connect(self._on_marker_clicked)

        self.graphics_view = QGraphicsView(self.scene)
        self.graphics_view.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.graphics_view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.graphics_view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.graphics_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.graphics_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.graphics_view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.graphics_view.setStyleSheet("background-color: #0D1117; border: none;")

        # Custom mouse event handling for smooth panning and zooming
        self.graphics_view.wheelEvent = self._handle_wheel_zoom

        orig_gv_resize = self.graphics_view.resizeEvent
        def _on_gv_resize(event):
            orig_gv_resize(event)
            self._update_controls_position()
        self.graphics_view.resizeEvent = _on_gv_resize

        v_container_layout.addWidget(self.graphics_view)
        main_layout.addWidget(view_container, stretch=1)

        # 3. Floating HUD Control Panel (Zoom & Fit buttons)
        self.controls_panel = QFrame(self.graphics_view)
        self.controls_panel.setStyleSheet("""
            QFrame {
                background-color: rgba(21, 25, 34, 0.90);
                border: 1px solid #2B3545;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #1D232F;
                color: #C8D4E2;
                border: 1px solid #313D50;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #262F3E;
                color: #FFFFFF;
                border-color: #4C5F7A;
            }
        """)
        cp_layout = QHBoxLayout(self.controls_panel)
        cp_layout.setContentsMargins(8, 6, 8, 6)
        cp_layout.setSpacing(6)

        btn_zoom_in = QPushButton("➕")
        btn_zoom_in.setToolTip("Vergrößern")
        btn_zoom_in.clicked.connect(lambda: self._zoom(1.25))
        cp_layout.addWidget(btn_zoom_in)

        btn_zoom_out = QPushButton("➖")
        btn_zoom_out.setToolTip("Verkleinern")
        btn_zoom_out.clicked.connect(lambda: self._zoom(0.8))
        cp_layout.addWidget(btn_zoom_out)

        btn_fit_island = QPushButton("🏝 Insel")
        btn_fit_island.setToolTip("Auf Insel zentrieren und einpassen")
        btn_fit_island.clicked.connect(self.fit_island_in_view)
        cp_layout.addWidget(btn_fit_island)

        btn_fit_map = QPushButton("⛶ Weltkarte")
        btn_fit_map.setToolTip("Gesamte 4096px Weltkarte anzeigen")
        btn_fit_map.clicked.connect(self.fit_map_in_view)
        cp_layout.addWidget(btn_fit_map)

        btn_100 = QPushButton("1:1")
        btn_100.setToolTip("Originalgröße (100%)")
        btn_100.clicked.connect(self.reset_zoom)
        cp_layout.addWidget(btn_100)

        # Separator 1: Between Navigation and Group A (Lokale Ansicht)
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.VLine)
        sep1.setStyleSheet("color: #313D50; margin-left: 3px; margin-right: 3px;")
        cp_layout.addWidget(sep1)

        # Gruppe A: Lokale Ansicht (Verändert NICHT das Savegame)
        lbl_view_hud = QLabel("Ansicht:")
        lbl_view_hud.setStyleSheet("color: #8F9CAE; font-size: 11px; font-weight: bold; margin-right: 2px;")
        cp_layout.addWidget(lbl_view_hud)

        self.btn_fog_toggle = QPushButton("[ 👁️ Nebel anzeigen ]")
        self.btn_fog_toggle.setToolTip("Schaltet die visuelle Nebel-Ebene in der Karte ein oder aus (verändert nicht das Savegame).")
        self.btn_fog_toggle.clicked.connect(self.toggle_fog_visibility)
        cp_layout.addWidget(self.btn_fog_toggle)

        # Separator 2: Between Group A and Group B (Savegame-Aufdeckung)
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.VLine)
        sep2.setStyleSheet("color: #313D50; margin-left: 3px; margin-right: 3px;")
        cp_layout.addWidget(sep2)

        # Gruppe B: Savegame-Aufdeckung (Schreibt in raw_data["world_map"])
        lbl_save_hud = QLabel("Savegame:")
        lbl_save_hud.setStyleSheet("color: #8F9CAE; font-size: 11px; font-weight: bold; margin-right: 2px;")
        cp_layout.addWidget(lbl_save_hud)

        self.btn_fog_island = QPushButton("🏝️ Insel (Organisch)")
        self.btn_fog_island.setToolTip("Deckt die Insel organisch entlang der Küstenlinie auf (Original-Ingame-Look).")
        self.btn_fog_island.clicked.connect(self._on_fog_island_clicked)
        cp_layout.addWidget(self.btn_fog_island)

        self.btn_fog_box = QPushButton("⏹️ Block (64x64)")
        self.btn_fog_box.setToolTip("Deckt das maximale 64x64-Zentrumsraster auf. Der äußere Ozean bleibt ingame technisch bedingt schwarz.")
        self.btn_fog_box.clicked.connect(self._on_fog_box_clicked)
        cp_layout.addWidget(self.btn_fog_box)

        self.btn_fog_reset = QPushButton("🌫️ Reset")
        self.btn_fog_reset.setToolTip("Setzt alle Bytes auf 0x00 (vollständiger Nebel).")
        self.btn_fog_reset.clicked.connect(self._on_fog_reset_clicked)
        cp_layout.addWidget(self.btn_fog_reset)

        # Backward compatibility aliases
        self.btn_fog_reveal = self.btn_fog_island
        self.btn_fog_outline = None

        self._update_fog_buttons_style("island")

        # Position controls in top-right corner
        self.controls_panel.adjustSize()
        self.controls_panel.move(20, 20)

        # 4. Bottom Selected Camp HUD Card
        self.card_panel = QFrame()
        self.card_panel.setFixedHeight(64)
        self.card_panel.setStyleSheet("""
            QFrame {
                background-color: #12161F;
                border-top: 1px solid #222B38;
            }
        """)
        card_layout = QHBoxLayout(self.card_panel)
        card_layout.setContentsMargins(20, 0, 20, 0)
        card_layout.setSpacing(16)

        self.card_icon_lbl = QLabel()
        self.card_icon_lbl.setFixedSize(36, 36)
        self.card_icon_lbl.setStyleSheet("background-color: #1A212D; border: 1px solid #2B374A; border-radius: 4px;")
        card_layout.addWidget(self.card_icon_lbl)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        info_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.card_title_lbl = QLabel("Kein Lager ausgewählt")
        self.card_title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #FFFFFF;")
        info_layout.addWidget(self.card_title_lbl)

        self.card_subtitle_lbl = QLabel("Klicke auf ein Lager-Icon auf der Karte, um es als Spawnpunkt festzulegen.")
        self.card_subtitle_lbl.setStyleSheet("font-size: 11px; color: #8F9CAE;")
        info_layout.addWidget(self.card_subtitle_lbl)
        card_layout.addLayout(info_layout, stretch=1)

        self.btn_set_spawn = QPushButton("📍  Als Spawnpunkt festlegen")
        self.btn_set_spawn.setEnabled(False)
        self.btn_set_spawn.setStyleSheet(SPAWN_BTN_DEFAULT_STYLE)
        self.btn_set_spawn.clicked.connect(self._on_set_spawn_clicked)
        card_layout.addWidget(self.btn_set_spawn)

        main_layout.addWidget(self.card_panel)

    def _load_camps_data(self):
        """Load camp coordinates and definitions from data/camps.json."""
        if not CAMPS_DB_PATH.exists():
            return
        try:
            with open(CAMPS_DB_PATH, "r", encoding="utf-8") as f:
                self.camps = json.load(f)
        except Exception as e:
            print(f"Error loading camps: {e}")
            self.camps = []

    def _load_map_graphics(self):
        """Load world map image and populate markers."""
        if MAP_IMAGE_PATH.exists():
            self.scene.load_map(MAP_IMAGE_PATH)
        self.scene.populate_camps(self.camps)
        QTimer.singleShot(100, self.fit_island_in_view)

    def _update_controls_position(self):
        """Keep controls positioned nicely in the top-right corner."""
        if hasattr(self, "controls_panel") and hasattr(self, "graphics_view"):
            self.controls_panel.adjustSize()
            x = max(20, self.graphics_view.width() - self.controls_panel.width() - 20)
            self.controls_panel.move(x, 20)

    def showEvent(self, event):
        super().showEvent(event)
        self._update_controls_position()
        self.fit_island_in_view()
        QTimer.singleShot(0, self.fit_island_in_view)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_controls_position()

    def _handle_wheel_zoom(self, event: QWheelEvent):
        """Zoom in/out with mouse wheel, centered on mouse pointer."""
        angle = event.angleDelta().y()
        if angle == 0:
            return
        factor = 1.15 if angle > 0 else (1.0 / 1.15)
        self._zoom(factor)
        event.accept()

    def _zoom(self, factor: float):
        new_zoom = self._current_zoom * factor
        # Clamp zoom level
        if 0.10 <= new_zoom <= 4.0:
            self._current_zoom = new_zoom
            self.graphics_view.scale(factor, factor)

    def reset_zoom(self):
        """Reset view zoom to 1:1 scale."""
        self.graphics_view.resetTransform()
        self._current_zoom = 1.0

    def fit_island_in_view(self):
        """Fit the main island and all camps inside the current view."""
        island_rect = QRectF(1760, 1260, 1000, 1180)
        self.graphics_view.resetTransform()
        self.graphics_view.fitInView(island_rect, Qt.AspectRatioMode.KeepAspectRatio)
        self._current_zoom = self.graphics_view.transform().m11()

    def fit_map_in_view(self):
        """Fit the entire island map inside the current view."""
        rect = self.scene.sceneRect()
        if rect.isValid() and not rect.isEmpty():
            self.graphics_view.resetTransform()
            self.graphics_view.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
            self._current_zoom = self.graphics_view.transform().m11()

    def _on_pulse_tick(self):
        """Animate the pulsing glowing target reticle around the selected camp."""
        if self.selected_camp:
            marker = self.scene.camp_markers.get(self.selected_camp["id"])
            if marker:
                marker._pulse_phase += 0.15
                if marker._pulse_phase > 2 * math.pi:
                    marker._pulse_phase -= 2 * math.pi
                marker.update()

    def _on_marker_clicked(self, camp: Dict[str, Any]):
        """Handler when a camp marker on the scene is clicked."""
        self.select_camp(camp["id"], emit_signal=True)

    def _on_set_spawn_clicked(self):
        """Button click to actively commit currently selected camp as spawn point."""
        if self.selected_camp:
            self.spawn_committed.emit(self.selected_camp)

    def show_spawn_confirmed(self):
        """Show green confirmation state on button for 2 seconds."""
        self._spawn_btn_timer.stop()
        self.btn_set_spawn.setStyleSheet(SPAWN_BTN_SUCCESS_STYLE)
        self.btn_set_spawn.setText("✓  Spawnpunkt gespeichert!")
        self._spawn_btn_timer.start(2000)

    def _reset_spawn_button(self):
        """Reset button to normal red style."""
        self.btn_set_spawn.setStyleSheet(SPAWN_BTN_DEFAULT_STYLE)
        self.btn_set_spawn.setText("📍  Als Spawnpunkt festlegen")

    def select_camp(self, camp_id: str, emit_signal: bool = True, center_view: bool = False):
        """Select a camp by its unique ID for preview (red reticle + HUD card)."""
        camp = next((c for c in self.camps if c["id"] == camp_id), None)
        if not camp:
            return

        self.selected_camp = camp

        # Update marker selection states (red reticle for preview)
        for cid, marker in self.scene.camp_markers.items():
            marker.is_selected = (cid == camp_id)
            marker.update()

        # Update HUD Card
        cat = camp.get("category", "Lager")
        cat_id = camp.get("category_id", "crown")
        col = CATEGORY_COLORS.get(cat_id, "#E5A93C")
        name = camp.get("name", "Unbekannt")
        x = camp.get("ingame_x", 0)
        y = camp.get("ingame_y", 0)
        z = camp.get("ingame_z", 0)

        self.card_title_lbl.setText(name)
        self.card_subtitle_lbl.setText(
            f"<b style='color: {col};'>{cat}</b> &nbsp;|&nbsp; "
            f"X: <b>{x:+.0f}</b> &nbsp;|&nbsp; Y: <b>{y:+.0f}</b> &nbsp;|&nbsp; Höhe: <b>{z:.0f} m</b>"
        )

        marker = self.scene.camp_markers.get(camp_id)
        if marker and not marker.icon_pixmap.isNull():
            self.card_icon_lbl.setPixmap(
                marker.icon_pixmap.scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )

        # Enable spawn button in its normal red state (preview)
        self.btn_set_spawn.setEnabled(True)
        self._reset_spawn_button()

        if center_view and marker:
            self.graphics_view.centerOn(marker)

        if emit_signal:
            self.camp_selected.emit(camp)

    def set_player_marker_position(self, ingame_x: float, ingame_z: float):
        """Place or move the green player marker to exact ingame coordinates."""
        if self.scene.player_marker:
            # Map coordinates: px = 2048 + x/8, py = 2048 + y/8 (ingame_z corresponds to savegame z / North-South)
            px = 2048.0 + float(ingame_x) / 8.0
            py = 2048.0 + float(ingame_z) / 8.0
            self.scene.player_marker.setPos(px, py)
            self.scene.player_marker.setVisible(True)
            self.scene.player_marker.update()

    def set_active_camp_by_coordinates(self, ingame_x: float, ingame_z: float):
        """Highlight closest camp as preview and place green player marker at current coordinates."""
        if not self.camps:
            return

        min_dist_sq = float("inf")
        closest = None
        for camp in self.camps:
            cx = camp.get("ingame_x", 0)
            cz = camp.get("ingame_y", 0)
            dist_sq = (ingame_x - cx) ** 2 + (ingame_z - cz) ** 2
            if dist_sq < min_dist_sq:
                min_dist_sq = dist_sq
                closest = camp

        if closest:
            self.select_camp(closest["id"], emit_signal=False, center_view=False)

        # Place green player marker
        self.set_player_marker_position(ingame_x, ingame_z)

    def clear_player_marker(self):
        """Hide player marker when no position exists."""
        if self.scene.player_marker:
            self.scene.player_marker.setVisible(False)
        for marker in self.scene.camp_markers.values():
            marker.is_selected = False
            marker.update()
        self.selected_camp = None
        self.card_title_lbl.setText("Kein Lager ausgewählt")
        self.card_subtitle_lbl.setText("Klicke auf ein Lager-Icon auf der Karte, um es als Spawnpunkt festzulegen.")
        self.card_icon_lbl.clear()
        self._reset_spawn_button()
        self.btn_set_spawn.setEnabled(False)

    def set_fog_visibility(self, visible: bool):
        """Toggle local visibility of the dark fog layer without altering savegame data."""
        self.fog_visible = visible
        self.outline_visible = visible
        if hasattr(self, "scene") and hasattr(self.scene, "fog_overlay_item") and self.scene.fog_overlay_item:
            self.scene.fog_overlay_item.set_overlay_visible(visible)
        self._update_fog_toggle_style()

    def toggle_fog_visibility(self):
        """Toggle fog visibility on/off."""
        self.set_fog_visibility(not self.fog_visible)

    def _update_fog_toggle_style(self):
        """Update toggle button visual appearance (text remains fixed)."""
        if not hasattr(self, "btn_fog_toggle") or not self.btn_fog_toggle:
            return
        self.btn_fog_toggle.setText("[ 👁️ Nebel anzeigen ]")
        self.btn_fog_toggle.setToolTip("Schaltet die visuelle Nebel-Ebene in der Karte ein oder aus (verändert nicht das Savegame).")
        if self.fog_visible:
            # Active/Visible on map: Button glows blue
            self.btn_fog_toggle.setStyleSheet("""
                QPushButton {
                    background-color: #1E3A5F;
                    color: #FFFFFF;
                    border: 1px solid #3498DB;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 5px 10px;
                }
                QPushButton:hover {
                    background-color: #2980B9;
                    color: #FFFFFF;
                    border-color: #5DADE2;
                }
            """)
        else:
            # Inactive/Hidden: Dark tactic button
            self.btn_fog_toggle.setStyleSheet("""
                QPushButton {
                    background-color: #1D232F;
                    color: #8F9CAE;
                    border: 1px solid #313D50;
                    border-radius: 4px;
                    font-size: 11px;
                    padding: 5px 10px;
                }
                QPushButton:hover {
                    background-color: #263242;
                    color: #C8D4E2;
                    border-color: #4C5F7A;
                }
            """)

    def _update_fog_buttons_style(self, active_mode: str):
        """Update color feedback on Fog-of-War buttons depending on the active mode."""
        self._update_fog_toggle_style()

        # 1. Island Button: Neon emerald styling when active
        if hasattr(self, "btn_fog_island") and self.btn_fog_island:
            if active_mode == "island":
                self.btn_fog_island.setStyleSheet("""
                    QPushButton {
                        background-color: #1A3828;
                        color: #2ECC71;
                        border: 2px solid #2ECC71;
                        border-radius: 4px;
                        font-size: 11px;
                        font-weight: bold;
                        padding: 5px 10px;
                    }
                    QPushButton:hover {
                        background-color: #244C36;
                        color: #40E386;
                    }
                """)
            else:
                self.btn_fog_island.setStyleSheet("""
                    QPushButton {
                        background-color: #1D232F;
                        color: #8F9CAE;
                        border: 1px solid #313D50;
                        border-radius: 4px;
                        font-size: 11px;
                        padding: 5px 10px;
                    }
                    QPushButton:hover {
                        background-color: #263242;
                        color: #2ECC71;
                        border-color: #2ECC71;
                    }
                """)

        # 2. Block (64x64) Button: Amber / Gold styling when active
        if hasattr(self, "btn_fog_box") and self.btn_fog_box:
            if active_mode in ("box", "block"):
                self.btn_fog_box.setStyleSheet("""
                    QPushButton {
                        background-color: #383015;
                        color: #F1C40F;
                        border: 2px solid #F1C40F;
                        border-radius: 4px;
                        font-size: 11px;
                        font-weight: bold;
                        padding: 5px 10px;
                    }
                    QPushButton:hover {
                        background-color: #4B411C;
                        color: #F7DC6F;
                    }
                """)
            else:
                self.btn_fog_box.setStyleSheet("""
                    QPushButton {
                        background-color: #1D232F;
                        color: #8F9CAE;
                        border: 1px solid #313D50;
                        border-radius: 4px;
                        font-size: 11px;
                        padding: 5px 10px;
                    }
                    QPushButton:hover {
                        background-color: #263242;
                        color: #F1C40F;
                        border-color: #F1C40F;
                    }
                """)

        # 3. Reset Button: Crimson styling when active
        if hasattr(self, "btn_fog_reset") and self.btn_fog_reset:
            if active_mode == "reset":
                self.btn_fog_reset.setStyleSheet("""
                    QPushButton {
                        background-color: #381A1D;
                        color: #E74C3C;
                        border: 2px solid #E74C3C;
                        border-radius: 4px;
                        font-size: 11px;
                        font-weight: bold;
                        padding: 5px 10px;
                    }
                    QPushButton:hover {
                        background-color: #4D2327;
                        color: #FF6B6B;
                    }
                """)
            else:
                self.btn_fog_reset.setStyleSheet("""
                    QPushButton {
                        background-color: #1D232F;
                        color: #8F9CAE;
                        border: 1px solid #313D50;
                        border-radius: 4px;
                        font-size: 11px;
                        padding: 5px 10px;
                    }
                    QPushButton:hover {
                        background-color: #263242;
                        color: #E74C3C;
                        border-color: #E74C3C;
                    }
                """)

    def set_fog_mode(self, mode: str):
        """Set the active fog mode ('island', 'box', 'reset', or 'custom') and update visuals."""
        self.current_fog_mode = mode
        if hasattr(self, "scene") and hasattr(self.scene, "fog_overlay_item") and self.scene.fog_overlay_item:
            self.scene.fog_overlay_item.set_mode(mode)
        self._update_fog_buttons_style(mode)

    def _on_fog_island_clicked(self):
        self.set_fog_mode("island")
        self.fog_mode_selected.emit("island")
        self.reveal_map_requested.emit()

    def _on_fog_box_clicked(self):
        self.set_fog_mode("box")
        self.fog_mode_selected.emit("box")

    def _on_fog_reset_clicked(self):
        self.set_fog_mode("reset")
        self.fog_mode_selected.emit("reset")
        self.reset_fog_requested.emit()

    def _on_outline_toggled(self, checked: bool):
        self.set_fog_visibility(checked)

    def set_outline_visible(self, visible: bool):
        self.set_fog_visibility(visible)
