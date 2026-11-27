"""
Interactive Map View for theHunter: Primal Savegame Editor.
Displays the high-resolution world map, 25 camps with official icons,
smooth zoom/pan, hover tooltips, and click-to-set spawn point.
"""
import json
import math
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QRectF, Qt, QTimer, pyqtSignal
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
    SPECIES_SPECIAL_VARIATIONS,
    set_dino_variation,
)
from ...core.world_live import sample_terrain_height, teleport_player_to_coords
from ..dino_skin_picker import DinoSkinPickerDialog, find_skin_spec
from .camp_marker_item import CATEGORY_COLORS
from .map_controls_hud import (
    MapControlsPanel,
    SPAWN_BTN_DEFAULT_STYLE,
    SPAWN_BTN_SUCCESS_STYLE,
    SelectedCampCardPanel,
)
from .map_scene import MapScene


class MapView(QWidget):
    """
    Main interactive Map widget with zooming, panning, HUD, and camp controls.
    """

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

        self._init_ui()
        self._load_camps_data()
        self._load_map_graphics()

        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._on_pulse_tick)
        self._pulse_timer.start(30)

        self._spawn_btn_timer = QTimer(self)
        self._spawn_btn_timer.setSingleShot(True)
        self._spawn_btn_timer.timeout.connect(self._reset_spawn_button)

        self._live_map_timer = QTimer(self)
        self._live_map_timer.setInterval(500)
        self._live_map_timer.timeout.connect(self._poll_live_entities)
        if not os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            self._live_map_timer.start()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Header
        header = QFrame()
        header.setFixedHeight(44)
        header.setStyleSheet("QFrame { background-color: #151922; border-bottom: 1px solid #242C38; }")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(16, 0, 16, 0)

        title_lbl = QLabel("🗺  INSEL-WELTKARTE & SPAWNPUNKTE")
        title_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #E0E6ED; letter-spacing: 1px;")
        h_layout.addWidget(title_lbl)
        h_layout.addStretch()

        legend_layout = QHBoxLayout()
        legend_layout.setSpacing(12)
        for cat_name, col in [("Krone", "#E5A93C"), ("Forschung", "#3CB5E5"), ("Militär", "#E5453C"),
                              ("Pionier", "#4CAF50"), ("Behelfsmäßig", "#FF9800"), ("Tribal", "#B388FF")]:
            dot_lbl = QLabel(f"<span style='color: {col};'>●</span> <span style='color: #8F9CAE; font-size: 11px;'>{cat_name}</span>")
            legend_layout.addWidget(dot_lbl)
        h_layout.addLayout(legend_layout)
        main_layout.addWidget(header)

        # 2. View & Scene
        view_container = QWidget()
        v_container_layout = QVBoxLayout(view_container)
        v_container_layout.setContentsMargins(0, 0, 0, 0)

        self.scene = MapScene(self)
        self.scene.camp_clicked.connect(self._on_marker_clicked)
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
            self._update_controls_position()
        self.graphics_view.resizeEvent = _on_gv_resize

        v_container_layout.addWidget(self.graphics_view)
        main_layout.addWidget(view_container, stretch=1)

        # 3. HUD Controls Panel
        self.controls_panel = MapControlsPanel(self.graphics_view)
        self.controls_panel.btn_zoom_in.clicked.connect(lambda: self._zoom(1.25))
        self.controls_panel.btn_zoom_out.clicked.connect(lambda: self._zoom(0.8))
        self.controls_panel.btn_fit_island.clicked.connect(self.fit_island_in_view)
        self.controls_panel.btn_fit_map.clicked.connect(self.fit_map_in_view)
        self.controls_panel.btn_100.clicked.connect(self.reset_zoom)
        self.controls_panel.btn_fog_toggle.clicked.connect(self.toggle_fog_visibility)
        self.controls_panel.btn_fog_island.clicked.connect(self._on_fog_island_clicked)
        self.controls_panel.btn_fog_box.clicked.connect(self._on_fog_box_clicked)
        self.controls_panel.btn_fog_reset.clicked.connect(self._on_fog_reset_clicked)

        # Aliases for direct attribute access
        self.btn_fog_toggle = self.controls_panel.btn_fog_toggle
        self.btn_fog_island = self.controls_panel.btn_fog_island
        self.btn_fog_box = self.controls_panel.btn_fog_box
        self.btn_fog_reset = self.controls_panel.btn_fog_reset
        self.btn_fog_reveal = self.controls_panel.btn_fog_reveal

        self.controls_panel.update_fog_buttons_style("island", self.fog_visible)
        self.controls_panel.adjustSize()
        self.controls_panel.move(20, 20)

        # 3b. Floating Live-Radar & Layer Filter HUD (top-left, collapsible)
        self._live_hud = QFrame(self.graphics_view)
        self._live_hud.setStyleSheet(
            "QFrame { background-color: rgba(21, 25, 34, 0.92); border: 1px solid #2B3545; border-radius: 8px; }"
            "QPushButton { background-color: #1D232F; color: #9CA3AF; border: 1px solid #313D50; "
            "border-radius: 4px; font-size: 11px; font-weight: bold; padding: 4px 8px; }"
            "QPushButton:checked { background-color: #16302A; color: #34D399; border: 1px solid #10B981; }"
            "QPushButton:hover { border-color: #5DADE2; }"
            "QCheckBox { color: #CBD5E1; font-size: 11px; font-weight: 600; spacing: 5px; }"
        )
        hud_root = QVBoxLayout(self._live_hud)
        hud_root.setContentsMargins(8, 6, 8, 6)
        hud_root.setSpacing(6)

        top_bar = QHBoxLayout()
        top_bar.setSpacing(6)

        self._live_status_lbl = QLabel("○ Live-Radar")
        self._live_status_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: bold; border: none;")
        top_bar.addWidget(self._live_status_lbl)

        self._btn_live_dinos = QPushButton("🦖 Dinos")
        self._btn_live_dinos.setCheckable(True)
        self._btn_live_dinos.setChecked(self._show_live_dinos)
        self._btn_live_dinos.setToolTip("Blendet alle Live-Dinos auf der Karte ein oder aus.")
        self._btn_live_dinos.toggled.connect(self._on_live_filter_changed)
        top_bar.addWidget(self._btn_live_dinos)

        self._btn_live_special = QPushButton("★ Spezial")
        self._btn_live_special.setCheckable(True)
        self._btn_live_special.setChecked(self._show_live_special_only)
        self._btn_live_special.setToolTip("Filtert die Live-Karte auf seltene Spezial-Dinos.")
        self._btn_live_special.toggled.connect(self._on_live_filter_changed)
        top_bar.addWidget(self._btn_live_special)

        self._btn_live_chests = QPushButton("📦 Kisten")
        self._btn_live_chests.setCheckable(True)
        self._btn_live_chests.setChecked(self._show_live_chests)
        self._btn_live_chests.setToolTip("Blendet alle gespawnten Kisten ein oder aus.")
        self._btn_live_chests.toggled.connect(self._on_live_filter_changed)
        top_bar.addWidget(self._btn_live_chests)

        self._btn_live_expand = QPushButton("▾ Filter")
        self._btn_live_expand.setCheckable(True)
        self._btn_live_expand.setChecked(True)
        self._btn_live_expand.setToolTip("Filter- & Größen-Optionen ein-/ausklappen.")
        self._btn_live_expand.toggled.connect(self._on_live_panel_toggled)
        top_bar.addWidget(self._btn_live_expand)
        hud_root.addLayout(top_bar)

        self._live_filter_panel = QWidget()
        self._live_filter_panel.setStyleSheet("background: transparent; border: none;")
        fp_lay = QVBoxLayout(self._live_filter_panel)
        fp_lay.setContentsMargins(2, 2, 2, 2)
        fp_lay.setSpacing(5)

        # Row 1: Map layers (Camps & Player)
        layer_row = QHBoxLayout()
        layer_row.setSpacing(10)
        self._chk_show_camps = QCheckBox("Lager (25)")
        self._chk_show_camps.setChecked(self._show_camps)
        self._chk_show_camps.toggled.connect(self._on_live_filter_changed)
        layer_row.addWidget(self._chk_show_camps)

        self._chk_show_player = QCheckBox("Spieler")
        self._chk_show_player.setChecked(self._show_player)
        self._chk_show_player.toggled.connect(self._on_live_filter_changed)
        layer_row.addWidget(self._chk_show_player)

        btn_sp_all = QPushButton("Alle Arten")
        btn_sp_all.setStyleSheet("padding: 2px 6px; font-size: 10px;")
        btn_sp_all.clicked.connect(lambda: self._set_all_live_species(True))
        layer_row.addWidget(btn_sp_all)

        btn_sp_none = QPushButton("Keine")
        btn_sp_none.setStyleSheet("padding: 2px 6px; font-size: 10px;")
        btn_sp_none.clicked.connect(lambda: self._set_all_live_species(False))
        layer_row.addWidget(btn_sp_none)
        layer_row.addStretch(1)
        fp_lay.addLayout(layer_row)

        # Row 2: Per-species checkboxes
        sp_row = QHBoxLayout()
        sp_row.setSpacing(8)
        self._live_species_checks: dict[str, QCheckBox] = {}
        for sp_key, meta in SPECIES_META.items():
            disp, col_hex = meta[0], meta[1]
            chk = QCheckBox(disp)
            chk.setChecked(True)
            chk.setStyleSheet(f"color: {col_hex}; font-size: 11px; font-weight: 600;")
            chk.toggled.connect(self._on_live_filter_changed)
            self._live_species_checks[sp_key] = chk
            sp_row.addWidget(chk)
        sp_row.addStretch(1)
        fp_lay.addLayout(sp_row)

        # Row 3: Icon size slider
        size_row = QHBoxLayout()
        size_row.setSpacing(8)
        sz_lbl = QLabel("Icon-Größe:")
        sz_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: 600;")
        size_row.addWidget(sz_lbl)

        self._live_size_slider = QSlider(Qt.Orientation.Horizontal)
        self._live_size_slider.setRange(16, 60)
        self._live_size_slider.setValue(self._live_icon_size)
        self._live_size_slider.setFixedWidth(160)
        self._live_size_slider.valueChanged.connect(self._on_live_size_changed)
        size_row.addWidget(self._live_size_slider)

        self._live_size_val_lbl = QLabel(f"{self._live_icon_size} px")
        self._live_size_val_lbl.setStyleSheet("color: #E5E7EB; font-size: 11px; font-weight: 600; min-width: 36px;")
        size_row.addWidget(self._live_size_val_lbl)
        size_row.addStretch(1)
        fp_lay.addLayout(size_row)

        hud_root.addWidget(self._live_filter_panel)
        self._live_hud.adjustSize()
        self._live_hud.move(20, 20)

        # 4. Bottom Selected Camp Card Panel
        self.card_panel = SelectedCampCardPanel()
        self.card_panel.btn_set_spawn.clicked.connect(self._on_set_spawn_clicked)

        self.btn_set_spawn = self.card_panel.btn_set_spawn
        self.card_icon_lbl = self.card_panel.card_icon_lbl
        self.card_title_lbl = self.card_panel.card_title_lbl
        self.card_subtitle_lbl = self.card_panel.card_subtitle_lbl

        main_layout.addWidget(self.card_panel)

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

    def _update_controls_position(self):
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

    def _on_pulse_tick(self):
        if self.selected_camp:
            marker = self.scene.camp_markers.get(self.selected_camp["id"])
            if marker:
                marker._pulse_phase += 0.15
                if marker._pulse_phase > 2 * math.pi:
                    marker._pulse_phase -= 2 * math.pi
                marker.update()

    def _on_marker_clicked(self, camp: Dict[str, Any]):
        self.select_camp(camp["id"], emit_signal=True)

    def _on_set_spawn_clicked(self):
        if self.selected_camp:
            self.spawn_committed.emit(self.selected_camp)

    def show_spawn_confirmed(self):
        self._spawn_btn_timer.stop()
        self.btn_set_spawn.setStyleSheet(SPAWN_BTN_SUCCESS_STYLE)
        self.btn_set_spawn.setText("✓  Spawnpunkt gespeichert!")
        self._spawn_btn_timer.start(2000)

    def _reset_spawn_button(self):
        self.btn_set_spawn.setStyleSheet(SPAWN_BTN_DEFAULT_STYLE)
        self.btn_set_spawn.setText("📍  Als Spawnpunkt festlegen")

    def select_camp(self, camp_id: str, emit_signal: bool = True, center_view: bool = False):
        camp = next((c for c in self.camps if c["id"] == camp_id), None)
        if not camp:
            return

        self.selected_camp = camp
        for cid, marker in self.scene.camp_markers.items():
            marker.is_selected = (cid == camp_id)
            marker.update()

        cat = camp.get("category", "Lager")
        cat_id = camp.get("category_id", "crown")
        col = CATEGORY_COLORS.get(cat_id, "#E5A93C")
        name = camp.get("name", "Unbekannt")
        x, y, z = camp.get("ingame_x", 0), camp.get("ingame_y", 0), camp.get("ingame_z", 0)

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

        self.btn_set_spawn.setEnabled(True)
        self._reset_spawn_button()

        if center_view and marker:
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
            self.scene.player_marker.setVisible(True)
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
        self.card_title_lbl.setText("Kein Lager ausgewählt")
        self.card_subtitle_lbl.setText("Klicke auf ein Lager-Icon auf der Karte, um es als Spawnpunkt festzulegen.")
        self.card_icon_lbl.clear()
        self._reset_spawn_button()
        self.btn_set_spawn.setEnabled(False)

    def set_fog_visibility(self, visible: bool):
        self.fog_visible = visible
        if hasattr(self, "scene") and hasattr(self.scene, "fog_overlay_item") and self.scene.fog_overlay_item:
            self.scene.fog_overlay_item.set_overlay_visible(visible)
        self.controls_panel.update_fog_toggle_style(self.fog_visible)

    def toggle_fog_visibility(self):
        self.set_fog_visibility(not self.fog_visible)

    def set_fog_mode(self, mode: str):
        self.current_fog_mode = mode
        if hasattr(self, "scene") and hasattr(self.scene, "fog_overlay_item") and self.scene.fog_overlay_item:
            self.scene.fog_overlay_item.set_mode(mode)
        self.controls_panel.update_fog_buttons_style(mode, self.fog_visible)

    def _on_fog_island_clicked(self):
        self.set_fog_mode("island")
        self.fog_mode_selected.emit("island")
        self.reveal_map_requested.emit()

    def _on_fog_box_clicked(self):
        self.set_fog_mode("box")
        self.fog_mode_selected.emit("box")

    def set_proc_provider(self, get_proc: Callable[[], Any]) -> None:
        self._get_proc = get_proc

    def _on_live_panel_toggled(self, expanded: bool) -> None:
        self._live_filter_panel.setVisible(expanded)
        self._btn_live_expand.setText("▾ Filter" if expanded else "▸ Filter")
        self._live_hud.adjustSize()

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
        self._show_camps = self._chk_show_camps.isChecked()
        self._show_player = self._chk_show_player.isChecked()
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
            self._live_status_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: bold; border: none;")
            self._live_hud.adjustSize()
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
            if self.scene.player_marker is not None:
                self.scene.player_marker.setVisible(self._show_player)

        dinos = frame.dinos if self._show_live_dinos else []
        chests = frame.chests if self._show_live_chests else []
        self.scene.update_live_dinos(dinos, icon_size=float(self._live_icon_size))
        self.scene.update_live_chests(chests, icon_size=float(max(16, self._live_icon_size - 4)))

        self._live_status_lbl.setText(f"● Live ({len(dinos)} Dinos | {len(chests)} Kisten)")
        self._live_status_lbl.setStyleSheet("color: #34D399; font-size: 11px; font-weight: bold; border: none;")
        self._live_hud.adjustSize()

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
            label = f"Spezial-Variante {variation}{g_txt}" if variation != 1 else f"Normal (1){g_txt}"
            self.status_message.emit(f"{dino.display_name} auf {label} gesetzt.", 4000)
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
        except Exception as exc:
            self.status_message.emit(f"Karten-Teleport fehlgeschlagen: {exc}", 4000)

    def _on_fog_reset_clicked(self):
        self.set_fog_mode("reset")
        self.fog_mode_selected.emit("reset")
        self.reset_fog_requested.emit()
