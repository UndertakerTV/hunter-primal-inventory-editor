"""
Interactive Map View for theHunter: Primal Savegame Editor.
Unified non-overlapping toolbar, 4K world map, live dino & chest radar,
click-to-inspect chest loot with real item icons, and right-click camp/dino menus.
"""
import json
import os
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QPoint, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter, QWheelEvent
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ...config import CAMPS_DB_PATH, MAP_IMAGE_PATH
from ...core.dino_esp import (
    DinoEspReader,
    SPECIES_META,
    set_dino_variation,
)
from ...core.world_live import sample_terrain_height, teleport_player_to_coords
from ..dino_skin_picker import DinoSkinPickerDialog, find_skin_spec
from ..theme import (
    ACCENT,
    ACCENT_BORDER,
    ACCENT_SOFT,
    BG_ELEVATED,
    BG_GROUND,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_STRONG,
    INK_PRIMARY,
    INK_SECONDARY,
    LIVE,
    LIVE_BORDER,
    LIVE_HOVER,
    LIVE_SOFT,
    RADIUS_CONTROL,
)
from .chest_loot_popup import ChestLootPopup
from .dino_info_popup import DinoInfoPopup
from .map_scene import MapScene

_UNIFIED_BAR_STYLE = f"""
QFrame#mapToolbar {{
    background-color: {BG_SURFACE};
    border-bottom: 1px solid {BORDER_DEFAULT};
}}
QFrame#mapFilterDrawer {{
    background-color: {BG_GROUND};
    border-bottom: 1px solid {BORDER_DEFAULT};
}}
QPushButton#layerPill {{
    background-color: {BG_ELEVATED};
    color: {INK_SECONDARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 500;
}}
QPushButton#layerPill:hover {{
    color: {INK_PRIMARY};
    border-color: {BORDER_STRONG};
}}
QPushButton#layerPill:checked {{
    background-color: {LIVE_SOFT};
    color: {LIVE_HOVER};
    border: 1px solid {LIVE_BORDER};
}}
QPushButton#specialPill {{
    background-color: {BG_ELEVATED};
    color: {INK_SECONDARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 500;
}}
QPushButton#specialPill:hover {{
    color: {ACCENT};
    border-color: {ACCENT_BORDER};
}}
QPushButton#specialPill:checked {{
    background-color: {ACCENT_SOFT};
    color: {ACCENT};
    border: 1px solid {ACCENT_BORDER};
}}
QPushButton#viewBtn {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 500;
}}
QPushButton#viewBtn:hover {{
    background-color: #2A2F35;
    color: {INK_PRIMARY};
    border-color: {BORDER_STRONG};
}}
QPushButton#viewBtn:checked {{
    background-color: {ACCENT_SOFT};
    color: {ACCENT};
    border: 1px solid {ACCENT_BORDER};
}}
QCheckBox {{
    color: {INK_PRIMARY};
    font-size: 11px;
    font-weight: 500;
    spacing: 5px;
}}
"""


class MapView(QWidget):
    """Main interactive 4K Map widget with unified toolbar, live radar, and right-click menus."""

    camp_selected = pyqtSignal(dict)
    spawn_committed = pyqtSignal(dict)
    fog_mode_selected = pyqtSignal(str)
    reveal_map_requested = pyqtSignal()
    reset_fog_requested = pyqtSignal()
    status_message = pyqtSignal(str, int)

    def __init__(self, parent=None, get_proc: Optional[Callable[[], Any]] = None):
        super().__init__(parent)

        self.camps: List[Dict[str, Any]] = []
        self.selected_camp: Optional[Dict[str, Any]] = None
        self._current_zoom: float = 1.0
        self.current_fog_mode: str = "island"
        self.fog_visible: bool = True
        self._get_proc = get_proc
        self._live_reader = DinoEspReader()
        self._show_live_dinos: bool = True
        self._show_live_special_only: bool = False
        self._show_live_chests: bool = True
        self._show_camps: bool = True
        self._show_player: bool = True
        self._live_species_filters: set[str] = set(SPECIES_META.keys())
        self._live_icon_size: int = 32
        self._active_chest_popup: Optional[ChestLootPopup] = None
        self._active_dino_popup: Optional[DinoInfoPopup] = None

        self._init_ui()
        self._load_camps_data()
        self._load_map_graphics()

        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._hide_toast)

        self._live_map_timer = QTimer(self)
        self._live_map_timer.setInterval(500)
        self._live_map_timer.timeout.connect(self._poll_live_entities)
        if not os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            self._live_map_timer.start()

    def _init_ui(self):
        self.setStyleSheet(_UNIFIED_BAR_STYLE)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Unified non-overlapping Top Toolbar (Live status + all 5 Layer Pills + Filter + View Controls)
        toolbar = QFrame()
        toolbar.setObjectName("mapToolbar")
        tb_lay = QHBoxLayout(toolbar)
        tb_lay.setContentsMargins(12, 7, 12, 7)
        tb_lay.setSpacing(6)

        self._live_status_lbl = QLabel("○ Live-Radar")
        self._live_status_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: 700; margin-right: 4px;")
        tb_lay.addWidget(self._live_status_lbl)

        # All 5 layer toggles unified in one consistent pill row (no emoji icons)
        self._btn_live_dinos = QPushButton("Dinos")
        self._btn_live_dinos.setObjectName("layerPill")
        self._btn_live_dinos.setCheckable(True)
        self._btn_live_dinos.setChecked(self._show_live_dinos)
        self._btn_live_dinos.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_live_dinos.setToolTip("Blendet alle Live-Dinos auf der Karte ein oder aus.")
        self._btn_live_dinos.toggled.connect(self._on_live_filter_changed)
        tb_lay.addWidget(self._btn_live_dinos)

        self._btn_live_special = QPushButton("Spezial")
        self._btn_live_special.setObjectName("specialPill")
        self._btn_live_special.setCheckable(True)
        self._btn_live_special.setChecked(self._show_live_special_only)
        self._btn_live_special.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_live_special.setToolTip("Filtert die Live-Karte auf seltene Spezial-Dinos.")
        self._btn_live_special.toggled.connect(self._on_live_filter_changed)
        tb_lay.addWidget(self._btn_live_special)

        self._btn_live_chests = QPushButton("Kisten")
        self._btn_live_chests.setObjectName("layerPill")
        self._btn_live_chests.setCheckable(True)
        self._btn_live_chests.setChecked(self._show_live_chests)
        self._btn_live_chests.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_live_chests.setToolTip("Blendet alle gespawnten Kisten ein oder aus (Linksklick zeigt Inhalt).")
        self._btn_live_chests.toggled.connect(self._on_live_filter_changed)
        tb_lay.addWidget(self._btn_live_chests)

        self._btn_show_camps = QPushButton("Lager")
        self._btn_show_camps.setObjectName("layerPill")
        self._btn_show_camps.setCheckable(True)
        self._btn_show_camps.setChecked(self._show_camps)
        self._btn_show_camps.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_show_camps.setToolTip("Blendet die 25 Lager ein oder aus (Rechtsklick: Teleport / Spawnpunkt).")
        self._btn_show_camps.toggled.connect(self._on_live_filter_changed)
        tb_lay.addWidget(self._btn_show_camps)

        self._btn_show_player = QPushButton("Spieler")
        self._btn_show_player.setObjectName("layerPill")
        self._btn_show_player.setCheckable(True)
        self._btn_show_player.setChecked(self._show_player)
        self._btn_show_player.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_show_player.setToolTip("Blendet deine Spielerposition & Blickrichtung ein oder aus.")
        self._btn_show_player.toggled.connect(self._on_live_filter_changed)
        tb_lay.addWidget(self._btn_show_player)

        self._btn_filter_drawer = QPushButton("▸ Filter")
        self._btn_filter_drawer.setObjectName("viewBtn")
        self._btn_filter_drawer.setCheckable(True)
        self._btn_filter_drawer.setChecked(False)
        self._btn_filter_drawer.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_filter_drawer.setToolTip("Dino-Arten, Icon-Größe & Nebel-Optionen ein-/ausblenden.")
        self._btn_filter_drawer.toggled.connect(self._on_filter_drawer_toggled)
        tb_lay.addWidget(self._btn_filter_drawer)

        tb_lay.addStretch(1)

        # Single Zoom-Reset + Zoom In/Out on the right (Fog controls unified inside Filter drawer)
        btn_island = QPushButton("Zentrieren")
        btn_island.setObjectName("viewBtn")
        btn_island.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_island.setToolTip("Ansicht auf die Insel zentrieren")
        btn_island.clicked.connect(self.fit_island_in_view)
        tb_lay.addWidget(btn_island)

        btn_zi = QPushButton("+")
        btn_zi.setObjectName("viewBtn")
        btn_zi.setFixedWidth(28)
        btn_zi.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_zi.clicked.connect(lambda: self._zoom(1.25))
        tb_lay.addWidget(btn_zi)

        btn_zo = QPushButton("−")
        btn_zo.setObjectName("viewBtn")
        btn_zo.setFixedWidth(28)
        btn_zo.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_zo.clicked.connect(lambda: self._zoom(0.8))
        tb_lay.addWidget(btn_zo)

        main_layout.addWidget(toolbar)

        # 2. Collapsible Filter & Fog Drawer (docked cleanly underneath toolbar, NEVER overlaps the map)
        self._filter_drawer = QFrame()
        self._filter_drawer.setObjectName("mapFilterDrawer")
        self._filter_drawer.setVisible(False)
        dr_lay = QHBoxLayout(self._filter_drawer)
        dr_lay.setContentsMargins(14, 6, 14, 6)
        dr_lay.setSpacing(10)

        sp_lbl = QLabel("Arten:")
        sp_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: 700;")
        dr_lay.addWidget(sp_lbl)

        self._live_species_checks: dict[str, QCheckBox] = {}
        for sp_key, meta in SPECIES_META.items():
            disp, col_hex = meta[0], meta[1]
            chk = QCheckBox(disp)
            chk.setChecked(True)
            chk.setStyleSheet(f"color: {col_hex}; font-size: 11px; font-weight: 600;")
            chk.toggled.connect(self._on_live_filter_changed)
            self._live_species_checks[sp_key] = chk
            dr_lay.addWidget(chk)

        btn_sp_all = QPushButton("Alle")
        btn_sp_all.setObjectName("viewBtn")
        btn_sp_all.setStyleSheet("padding: 2px 7px; font-size: 10px;")
        btn_sp_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_sp_all.clicked.connect(lambda: self._set_all_live_species(True))
        dr_lay.addWidget(btn_sp_all)

        btn_sp_none = QPushButton("Keine")
        btn_sp_none.setObjectName("viewBtn")
        btn_sp_none.setStyleSheet("padding: 2px 7px; font-size: 10px;")
        btn_sp_none.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_sp_none.clicked.connect(lambda: self._set_all_live_species(False))
        dr_lay.addWidget(btn_sp_none)

        sep1 = QFrame()
        sep1.setFixedWidth(1)
        sep1.setFixedHeight(18)
        sep1.setStyleSheet("background-color: #2B3442;")
        dr_lay.addWidget(sep1)

        sz_lbl = QLabel("Icons:")
        sz_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: 700;")
        dr_lay.addWidget(sz_lbl)

        self._live_size_slider = QSlider(Qt.Orientation.Horizontal)
        self._live_size_slider.setRange(16, 60)
        self._live_size_slider.setValue(self._live_icon_size)
        self._live_size_slider.setFixedWidth(110)
        self._live_size_slider.valueChanged.connect(self._on_live_size_changed)
        dr_lay.addWidget(self._live_size_slider)

        self._live_size_val_lbl = QLabel(f"{self._live_icon_size} px")
        self._live_size_val_lbl.setStyleSheet("color: #E5E7EB; font-size: 11px; font-weight: 600; min-width: 34px;")
        dr_lay.addWidget(self._live_size_val_lbl)

        sep2 = QFrame()
        sep2.setFixedWidth(1)
        sep2.setFixedHeight(18)
        sep2.setStyleSheet("background-color: #2B3442;")
        dr_lay.addWidget(sep2)

        fog_lbl = QLabel("Nebel:")
        fog_lbl.setStyleSheet("color: #A6B0BA; font-size: 11px; font-weight: 600;")
        dr_lay.addWidget(fog_lbl)

        self.btn_fog_toggle = QPushButton("Anzeigen")
        self.btn_fog_toggle.setObjectName("viewBtn")
        self.btn_fog_toggle.setCheckable(True)
        self.btn_fog_toggle.setChecked(self.fog_visible)
        self.btn_fog_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fog_toggle.setToolTip("Nebel-Vorschau auf der Karte ein-/ausblenden")
        self.btn_fog_toggle.clicked.connect(self.toggle_fog_visibility)
        dr_lay.addWidget(self.btn_fog_toggle)

        self.btn_fog_island = QPushButton("Insel")
        self.btn_fog_island.setObjectName("viewBtn")
        self.btn_fog_island.setCheckable(True)
        self.btn_fog_island.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fog_island.clicked.connect(self._on_fog_island_clicked)
        dr_lay.addWidget(self.btn_fog_island)

        self.btn_fog_box = QPushButton("Block 64×64")
        self.btn_fog_box.setObjectName("viewBtn")
        self.btn_fog_box.setCheckable(True)
        self.btn_fog_box.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fog_box.clicked.connect(self._on_fog_box_clicked)
        dr_lay.addWidget(self.btn_fog_box)

        self.btn_fog_reset = QPushButton("Reset")
        self.btn_fog_reset.setObjectName("viewBtn")
        self.btn_fog_reset.setCheckable(True)
        self.btn_fog_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fog_reset.clicked.connect(self._on_fog_reset_clicked)
        dr_lay.addWidget(self.btn_fog_reset)
        self.btn_fog_reveal = self.btn_fog_island  # Backwards-compat alias

        dr_lay.addStretch(1)
        main_layout.addWidget(self._filter_drawer)

        # 3. Full-bleed 4K Map GraphicsView (no bottom bar!)
        self.scene = MapScene(self)
        self.scene.camp_clicked.connect(self._on_marker_clicked)
        self.scene.camp_context_menu.connect(self._on_camp_context_menu)
        self.scene.chest_clicked.connect(self._on_chest_clicked)
        self.scene.dino_clicked.connect(self._on_dino_clicked)
        self.scene.live_teleport_requested.connect(self._on_live_teleport_requested)
        self.scene.live_dino_context_menu.connect(self._on_live_dino_context_menu)

        self.graphics_view = QGraphicsView(self.scene)
        self.graphics_view.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.graphics_view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.graphics_view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.graphics_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.graphics_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.graphics_view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.graphics_view.setStyleSheet("background-color: #0D1117; border: none;")
        self.graphics_view.wheelEvent = self._handle_wheel_zoom

        orig_resize = self.graphics_view.resizeEvent
        def _on_gv_resize(event):
            orig_resize(event)
            self._position_toast()
        self.graphics_view.resizeEvent = _on_gv_resize

        main_layout.addWidget(self.graphics_view, stretch=1)

        # 4. Floating Toast Banner for visual spawn/teleport confirmation
        self._toast_lbl = QLabel(self.graphics_view)
        self._toast_lbl.setVisible(False)
        self._toast_lbl.setStyleSheet(
            "QLabel { background-color: rgba(15, 41, 34, 240); color: #34D399; "
            "border: 1px solid #10B981; border-radius: 8px; padding: 8px 16px; "
            "font-size: 12px; font-weight: 700; }"
        )

        self._sync_fog_buttons()

    def _show_toast(self, text: str, duration_ms: int = 2600) -> None:
        self._toast_lbl.setText(text)
        self._toast_lbl.adjustSize()
        self._position_toast()
        self._toast_lbl.setVisible(True)
        self._toast_lbl.raise_()
        self._toast_timer.start(duration_ms)

    def _hide_toast(self) -> None:
        self._toast_lbl.setVisible(False)

    def _position_toast(self) -> None:
        if hasattr(self, "_toast_lbl") and self._toast_lbl.isVisible():
            w = self._toast_lbl.width()
            h = self._toast_lbl.height()
            gx = max(12, (self.graphics_view.width() - w) // 2)
            gy = max(12, self.graphics_view.height() - h - 22)
            self._toast_lbl.move(gx, gy)

    def _load_camps_data(self):
        if not CAMPS_DB_PATH.exists():
            return
        try:
            with open(CAMPS_DB_PATH, "r", encoding="utf-8") as f:
                self.camps = json.load(f)
        except Exception as e:
            print(f"Error loading camps: {e}")
            self.camps = []

    def _load_map_graphics(self):
        if MAP_IMAGE_PATH.exists():
            self.scene.load_map(MAP_IMAGE_PATH)
        self.scene.populate_camps(self.camps)
        QTimer.singleShot(100, self.fit_island_in_view)

    def showEvent(self, event):
        super().showEvent(event)
        self.fit_island_in_view()
        QTimer.singleShot(0, self.fit_island_in_view)

    def _handle_wheel_zoom(self, event: QWheelEvent):
        angle = event.angleDelta().y()
        if angle == 0:
            return
        factor = 1.15 if angle > 0 else (1.0 / 1.15)
        self._zoom(factor)
        event.accept()

    def _zoom(self, factor: float):
        new_zoom = self._current_zoom * factor
        if 0.10 <= new_zoom <= 4.0:
            self._current_zoom = new_zoom
            self.graphics_view.scale(factor, factor)

    def reset_zoom(self):
        self.graphics_view.resetTransform()
        self._current_zoom = 1.0

    def fit_island_in_view(self):
        island_rect = QRectF(1760, 1260, 1000, 1180)
        self.graphics_view.resetTransform()
        self.graphics_view.fitInView(island_rect, Qt.AspectRatioMode.KeepAspectRatio)
        self._current_zoom = self.graphics_view.transform().m11()

    def fit_map_in_view(self):
        rect = self.scene.sceneRect()
        if rect.isValid() and not rect.isEmpty():
            self.graphics_view.resetTransform()
            self.graphics_view.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
            self._current_zoom = self.graphics_view.transform().m11()

    def _on_marker_clicked(self, camp: Dict[str, Any]):
        self.select_camp(camp["id"], emit_signal=True)

    def _on_camp_context_menu(self, camp: Dict[str, Any], screen_pos) -> None:
        menu = QMenu(self)
        name = camp.get("name", "Lager")
        hdr = menu.addAction(f"🏕 {name}")
        hdr.setEnabled(False)
        menu.addSeparator()

        act_tp = menu.addAction(f"📍 Zu {name} teleportieren")
        act_tp.triggered.connect(
            lambda _=False, c=camp: self._on_live_teleport_requested(
                float(c.get("ingame_x", 0.0)),
                float(c.get("ingame_y", 0.0)),
                c.get("name", "Lager"),
            )
        )

        act_spawn = menu.addAction("⚑ Als Spawnpunkt im Savegame festlegen")
        act_spawn.triggered.connect(lambda _=False, c=camp: self._commit_camp_spawn(c))

        menu.exec(screen_pos)

    def _commit_camp_spawn(self, camp: Dict[str, Any]) -> None:
        self.select_camp(camp["id"], emit_signal=False)
        self.spawn_committed.emit(camp)

    def show_spawn_confirmed(self):
        name = self.selected_camp.get("name", "Lager") if self.selected_camp else "Lager"
        self._show_toast(f"✓ Spawnpunkt auf „{name}“ gespeichert!")

    def select_camp(self, camp_id: str, emit_signal: bool = True, center_view: bool = False):
        camp = next((c for c in self.camps if c["id"] == camp_id), None)
        if not camp:
            return
        self.selected_camp = camp
        for cid, marker in self.scene.camp_markers.items():
            marker.is_selected = (cid == camp_id)
            marker.update()
        if center_view:
            marker = self.scene.camp_markers.get(camp_id)
            if marker:
                self.graphics_view.centerOn(marker)
        if emit_signal:
            self.camp_selected.emit(camp)

    def set_player_marker_position(self, ingame_x: float, ingame_z: float, yaw_deg: Optional[float] = None):
        if self.scene.player_marker:
            px = 2048.0 + float(ingame_x) / 8.0
            py = 2048.0 + float(ingame_z) / 8.0
            self.scene.player_marker.setPos(px, py)
            if yaw_deg is not None:
                self.scene.player_marker.set_yaw(yaw_deg)
            self.scene.player_marker.setVisible(self._show_player)
            self.scene.player_marker.update()

    def set_active_camp_by_coordinates(self, ingame_x: float, ingame_z: float):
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
        self.set_player_marker_position(ingame_x, ingame_z)

    def clear_player_marker(self):
        if self.scene.player_marker:
            self.scene.player_marker.setVisible(False)
        for marker in self.scene.camp_markers.values():
            marker.is_selected = False
            marker.update()
        self.selected_camp = None

    def _sync_fog_buttons(self) -> None:
        self.btn_fog_toggle.blockSignals(True)
        self.btn_fog_toggle.setChecked(self.fog_visible)
        self.btn_fog_toggle.blockSignals(False)
        self.btn_fog_island.setChecked(self.current_fog_mode == "island")
        self.btn_fog_box.setChecked(self.current_fog_mode == "box")
        self.btn_fog_reset.setChecked(self.current_fog_mode == "reset")

    def set_fog_visibility(self, visible: bool):
        self.fog_visible = visible
        if hasattr(self, "scene") and self.scene.fog_overlay_item:
            self.scene.fog_overlay_item.set_overlay_visible(visible)
        self._sync_fog_buttons()

    def toggle_fog_visibility(self):
        self.set_fog_visibility(not self.fog_visible)

    def set_fog_mode(self, mode: str):
        self.current_fog_mode = mode
        if hasattr(self, "scene") and self.scene.fog_overlay_item:
            self.scene.fog_overlay_item.set_mode(mode)
        self._sync_fog_buttons()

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

    def set_proc_provider(self, get_proc: Callable[[], Any]) -> None:
        self._get_proc = get_proc

    def _on_filter_drawer_toggled(self, expanded: bool) -> None:
        self._filter_drawer.setVisible(expanded)
        self._btn_filter_drawer.setText("▾ Filter" if expanded else "▸ Filter")

    def _set_all_live_species(self, checked: bool) -> None:
        for chk in self._live_species_checks.values():
            chk.blockSignals(True)
            chk.setChecked(checked)
            chk.blockSignals(False)
        self._on_live_filter_changed()

    def _on_live_size_changed(self, value: int) -> None:
        self._live_icon_size = int(value)
        self._live_size_val_lbl.setText(f"{self._live_icon_size} px")
        self._poll_live_entities()

    def _on_live_filter_changed(self) -> None:
        self._show_live_dinos = self._btn_live_dinos.isChecked()
        self._show_live_special_only = self._btn_live_special.isChecked()
        self._show_live_chests = self._btn_live_chests.isChecked()
        self._show_camps = self._btn_show_camps.isChecked()
        self._show_player = self._btn_show_player.isChecked()
        self._live_species_filters = {
            k for k, chk in self._live_species_checks.items() if chk.isChecked()
        }
        self.scene.set_camps_visible(self._show_camps)
        if self.scene.player_marker is not None:
            self.scene.player_marker.setVisible(self._show_player)
        self._poll_live_entities()

    def _poll_live_entities(self) -> None:
        if not self.isVisible() or self._get_proc is None:
            return
        proc = self._get_proc()
        if proc is None or not proc.is_alive():
            self.scene.clear_live_entities()
            self._live_status_lbl.setText("○ Live-Radar")
            self._live_status_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: 700; margin-right: 4px;")
            return

        frame = self._live_reader.read_frame(
            proc,
            max_distance=0.0,
            hide_dead=True,
            species_filters=self._live_species_filters,
            only_special=self._show_live_special_only,
            show_chests=self._show_live_chests,
        )
        if frame is None:
            return

        cx, _cy, cz = frame.camera_pos
        if abs(cx) > 1.0 or abs(cz) > 1.0:
            self.set_player_marker_position(cx, cz, yaw_deg=frame.camera_yaw_deg)

        dinos = frame.dinos if self._show_live_dinos else []
        chests = frame.chests if self._show_live_chests else []
        self.scene.update_live_dinos(dinos, icon_size=float(self._live_icon_size))
        self.scene.update_live_chests(chests, icon_size=float(max(16, self._live_icon_size - 4)))

        self._live_status_lbl.setText(f"● Live ({len(dinos)} Dinos | {len(chests)} Kisten)")
        self._live_status_lbl.setStyleSheet("color: #34D399; font-size: 11px; font-weight: 700; margin-right: 4px;")

    def _on_dino_clicked(self, dino, screen_pos) -> None:
        if self._active_dino_popup is not None:
            try:
                self._active_dino_popup.close()
            except RuntimeError:
                pass
            self._active_dino_popup = None

        popup = DinoInfoPopup(
            dino=dino,
            on_teleport=self._on_live_teleport_requested,
            on_change_skin=self._open_live_dino_skin_picker,
            parent=self,
        )
        self._active_dino_popup = popup
        popup.adjustSize()
        pos = QPoint(int(screen_pos.x()) + 14, int(screen_pos.y()) - 20)
        popup.move(pos)
        popup.show()

    def _on_chest_clicked(self, chest, screen_pos) -> None:
        if self._active_chest_popup is not None:
            try:
                self._active_chest_popup.close()
            except RuntimeError:
                pass
            self._active_chest_popup = None

        popup = ChestLootPopup(
            chest=chest,
            on_teleport=self._on_live_teleport_requested,
            parent=self,
        )
        self._active_chest_popup = popup
        popup.adjustSize()
        pos = QPoint(int(screen_pos.x()) + 14, int(screen_pos.y()) - 20)
        popup.move(pos)
        popup.show()

    def _on_live_dino_context_menu(self, dino, screen_pos) -> None:
        menu = QMenu(self)
        g_sym = "♂" if dino.gender == 0 else "♀"
        cur_skin = find_skin_spec(dino.species_key, dino.variation, dino.gender)
        skin_txt = f" · {cur_skin.title}" if cur_skin else ""
        hdr = menu.addAction(f"{dino.display_name}{skin_txt}  (Var {dino.variation} | {g_sym})")
        hdr.setEnabled(False)
        menu.addSeparator()

        act_tp = menu.addAction(f"📍 Zu {dino.display_name} teleportieren")
        act_tp.triggered.connect(
            lambda: self._on_live_teleport_requested(
                dino.x, dino.z, f"{dino.display_name} ({int(round(dino.distance))}m)"
            )
        )

        act_picker = menu.addAction("🎨 Aussehen / Skin mit Vorschau wählen…")
        act_picker.triggered.connect(lambda _=False, d=dino: self._open_live_dino_skin_picker(d))

        menu.exec(screen_pos)

    def _open_live_dino_skin_picker(self, dino) -> None:
        dlg = DinoSkinPickerDialog(
            species_key=dino.species_key,
            current_variation=dino.variation,
            current_gender=dino.gender,
            lock_species=True,
            title=f"{dino.display_name} — Aussehen (Skin) wählen",
            parent=self,
        )
        if dlg.exec() == DinoSkinPickerDialog.DialogCode.Accepted and dlg.selected_skin is not None:
            skin = dlg.selected_skin
            self._apply_live_dino_variation(dino, skin.variation, skin.gender)

    def _apply_live_dino_variation(self, dino, variation: int, gender: Optional[int] = None) -> None:
        if self._get_proc is None:
            return
        proc = self._get_proc()
        if proc is None or not proc.is_alive():
            self.status_message.emit("Spiel nicht verbunden.", 4000)
            return
        try:
            set_dino_variation(proc, dino.ptr, variation, gender=gender, species_key=dino.species_key)
            g_txt = "" if gender is None else (" ♂" if gender == 0 else " ♀")
            skin = find_skin_spec(dino.species_key, variation, gender if gender is not None else dino.gender)
            label = skin.title if skin else f"Var {variation}{g_txt}"
            self.status_message.emit(f"{dino.display_name} auf {label} gesetzt.", 4000)
            self._show_toast(f"🎨 {dino.display_name} → {label}")
            self._poll_live_entities()
        except Exception as exc:
            self.status_message.emit(f"Variante konnte nicht gesetzt werden: {exc}", 4000)

    def _on_live_teleport_requested(self, x: float, z: float, label: str) -> None:
        if self._get_proc is None:
            return
        proc = self._get_proc()
        if proc is None or not proc.is_alive():
            self.status_message.emit("Spiel nicht verbunden (Teleport nicht möglich).", 4000)
            return
        try:
            safe_y = sample_terrain_height(proc, x, z)
            tx, ty, tz = teleport_player_to_coords(proc, x, safe_y, z)
            self.status_message.emit(
                f"Live-Karte Teleport -> {label} ({tx:.0f}, {ty:.0f}, {tz:.0f}).", 4000
            )
            self._show_toast(f"📍 Teleportiert → {label}")
        except Exception as exc:
            self.status_message.emit(f"Karten-Teleport fehlgeschlagen: {exc}", 4000)
