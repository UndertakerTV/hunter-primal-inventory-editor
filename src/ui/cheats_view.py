"""
CheatsView: Embedded Trainer / AOB-Cheats page for theHunter: Primal Inventory Editor.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    pyqtProperty,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QKeyEvent, QPainter, QWheelEvent
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.dino_esp import (
    DEFAULT_OUTLINE_THICKNESS,
    SPECIES_META,
    convert_dinos_to_special,
    teleport_dinos_to_player,
)
from ..core.game_patches import (
    GAME_PATCHES,
    detect_patch_status,
    find_pc2_arc,
    set_patch_enabled,
)
from ..core.player_live import (
    read_live_player_stats,
    write_live_health,
    write_live_level,
    write_live_rocks,
    write_live_survival_bonus,
    write_live_tokens,
)
from ..core.trainer_cheats import (
    CHEATS,
    ActiveCheatState,
    CheatSpec,
    LiveParamSpec,
    disable_cheat,
)
from ..core.trainer_memory import MemoryError, ProcessHandle, find_process_by_name
from ..core.world_live import (
    read_live_world_env,
    reveal_full_map,
    set_live_time_frozen,
    set_live_time_of_day,
    set_live_weather_severity,
    teleport_player_to_marker,
)
from ..utils.trainer_hotkeys import GlobalHotkeyManager, format_qt_key_event
from ..utils.trainer_sound import SoundFeedback
from .dino_skin_picker import DinoSkinPickerDialog
from .esp_overlay import DinoEspOverlay
from .theme import (
    ACCENT,
    ACCENT_INK,
    ACCENT_SOFT,
    ACCENT_BORDER,
    BG_ELEVATED,
    BG_GROUND,
    BG_INPUT,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_STRONG,
    BORDER_SUBTLE,
    DANGER,
    DANGER_BORDER,
    DANGER_HOVER,
    DANGER_SOFT,
    FONT_MONO,
    FONT_UI,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
    LIVE,
    LIVE_BORDER,
    LIVE_HOVER,
    LIVE_SOFT,
    RADIUS_CONTROL,
    RADIUS_PANEL,
)

TARGET_EXE = "thehunterprimal.exe"

CHEATS_STYLESHEET = f"""
QWidget#cheatsRoot {{
    background-color: {BG_GROUND};
    color: {INK_PRIMARY};
    font-family: {FONT_UI};
}}
QScrollArea#cheatsScroll {{
    border: none;
    background-color: transparent;
}}
QWidget#cheatsScrollContent {{
    background-color: transparent;
}}
QFrame#cheatsTopBar {{
    background-color: {BG_SURFACE};
    border-bottom: 1px solid {BORDER_DEFAULT};
}}
QFrame#cheatCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_PANEL}px;
}}
QFrame#cheatCard[active="true"] {{
    border: 1px solid {LIVE_BORDER};
    background-color: {LIVE_SOFT};
}}
QFrame#cheatRow {{
    background-color: transparent;
    border: none;
    border-left: 2px solid transparent;
    border-bottom: 1px solid {BORDER_SUBTLE};
}}
QFrame#cheatRow[active="true"] {{
    background-color: {LIVE_SOFT};
    border-left: 2px solid {LIVE};
}}
QFrame#categoryPanel {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_PANEL}px;
}}
QLabel#categoryTitle {{
    font-size: 12px;
    font-weight: 600;
    color: {INK_PRIMARY};
    padding: 8px 14px;
    border-bottom: 1px solid {BORDER_SUBTLE};
    background-color: transparent;
}}
QLabel#cheatName {{
    font-size: 12px;
    font-weight: 600;
    color: {INK_PRIMARY};
}}
QLabel#cheatDesc {{
    font-size: 11px;
    color: {INK_MUTED};
}}
QLabel#paramLabel {{
    font-size: 11px;
    color: {INK_SECONDARY};
}}
QPushButton#hotkeyBtn {{
    background-color: {BG_INPUT};
    color: {INK_SECONDARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 3px 8px;
    font-family: {FONT_MONO};
    font-size: 11px;
    font-weight: 500;
    min-width: 68px;
}}
QPushButton#hotkeyBtn:hover {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
    border-color: {BORDER_STRONG};
}}
QPushButton#hotkeyBtn[listening="true"] {{
    background-color: {ACCENT_SOFT};
    color: {ACCENT};
    border-color: {ACCENT};
}}
QPushButton#cheatsActionBtn {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 500;
}}
QPushButton#cheatsActionBtn:hover {{
    background-color: #2A2F35;
    border-color: {BORDER_STRONG};
}}
QPushButton#cheatsDangerBtn {{
    background-color: {DANGER_SOFT};
    color: {DANGER};
    border: 1px solid {DANGER_BORDER};
    border-radius: {RADIUS_CONTROL}px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}}
QPushButton#cheatsDangerBtn:hover {{
    background-color: #361E20;
    color: {DANGER_HOVER};
    border-color: {DANGER};
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: {BORDER_DEFAULT};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {LIVE};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {INK_PRIMARY};
    border: 2px solid {LIVE};
    width: 12px;
    height: 12px;
    margin: -5px 0;
    border-radius: 7px;
}}
"""


class NoWheelSlider(QSlider):
    """QSlider that ignores mouse wheel events so page scrolling never alters values."""

    def __init__(self, orientation: Qt.Orientation, parent: Optional[QWidget] = None) -> None:
        super().__init__(orientation, parent)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


class NoWheelDoubleSpinBox(QDoubleSpinBox):
    """QDoubleSpinBox that ignores mouse wheel events so page scrolling never alters values."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


class ToggleSwitch(QPushButton):
    """Animated pill toggle switch."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(40, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._thumb_pos = 3.0
        self._anim = QPropertyAnimation(self, b"thumb_pos", self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    @pyqtProperty(float)
    def thumb_pos(self) -> float:
        return self._thumb_pos

    @thumb_pos.setter
    def thumb_pos(self, pos: float) -> None:
        self._thumb_pos = pos
        self.update()

    def _animate(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._thumb_pos)
        self._anim.setEndValue(23.0 if checked else 3.0)
        self._anim.start()

    def setCheckedSilent(self, checked: bool) -> None:
        self.blockSignals(True)
        self.setChecked(checked)
        self._thumb_pos = 23.0 if checked else 3.0
        self.blockSignals(False)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_color = QColor(LIVE) if self.isChecked() else QColor(BORDER_DEFAULT)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track_color)
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 10, 10)

        p.setBrush(QColor(INK_PRIMARY))
        p.drawEllipse(QRectF(self._thumb_pos, 3, 14, 14))
        p.end()


class CheatCard(QFrame):
    """UI card for a single cheat with toggle, hotkey binding, and optional live sliders."""

    def __init__(
        self,
        spec: CheatSpec,
        hotkey: str,
        param_values: dict[str, float],
        on_toggle,
        on_hotkey_click,
        on_param_change,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.spec = spec
        self._on_param_change = on_param_change
        self.setObjectName("cheatRow")
        self.setProperty("active", False)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 7, 12, 7)
        root.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self.toggle = ToggleSwitch()
        self.toggle.toggled.connect(lambda checked: on_toggle(spec.id, checked))
        top_row.addWidget(self.toggle)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        name_lbl = QLabel(spec.name)
        name_lbl.setObjectName("cheatName")
        desc_lbl = QLabel(spec.description)
        desc_lbl.setObjectName("cheatDesc")
        desc_lbl.setWordWrap(True)
        text_col.addWidget(name_lbl)
        text_col.addWidget(desc_lbl)
        top_row.addLayout(text_col, stretch=1)

        self.hotkey_btn = QPushButton(hotkey or "-")
        self.hotkey_btn.setObjectName("hotkeyBtn")
        self.hotkey_btn.setProperty("listening", False)
        self.hotkey_btn.setFixedWidth(74)
        self.hotkey_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hotkey_btn.setToolTip("Klicken, um Hotkey zu ändern (Backspace = Entfernen)")
        self.hotkey_btn.clicked.connect(lambda: on_hotkey_click(spec.id))

        self._expand_btn: Optional[QPushButton] = None
        self._sub_container: Optional[QWidget] = None
        self._sub_toggles: dict[str, ToggleSwitch] = {}
        if spec.sub_cheats:
            self._expand_btn = QPushButton("▸ Optionen")
            self._expand_btn.setObjectName("cheatsActionBtn")
            self._expand_btn.setCheckable(True)
            self._expand_btn.setChecked(False)
            self._expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._expand_btn.setStyleSheet("padding: 4px 10px; font-size: 11px;")
            self._expand_btn.setToolTip("Aufklappen, um einzelne Stealth- & Friedlich-Optionen separat zu schalten.")
            self._expand_btn.toggled.connect(self._on_expand_toggled)
            top_row.addWidget(self._expand_btn)

        top_row.addWidget(self.hotkey_btn)

        root.addLayout(top_row)

        if spec.sub_cheats:
            self._sub_container = QWidget()
            sub_lay = QVBoxLayout(self._sub_container)
            sub_lay.setContentsMargins(52, 4, 0, 2)
            sub_lay.setSpacing(6)
            for sub in spec.sub_cheats:
                sub_row = QHBoxLayout()
                sub_row.setSpacing(10)
                stog = ToggleSwitch()
                stog.toggled.connect(lambda checked, sid=sub.id: on_toggle(sid, checked))
                self._sub_toggles[sub.id] = stog
                sub_row.addWidget(stog)

                stxt = QVBoxLayout()
                stxt.setSpacing(0)
                sname = QLabel(sub.name)
                sname.setStyleSheet("font-size: 12px; font-weight: 600; color: #E5E7EB;")
                sdesc = QLabel(sub.description)
                sdesc.setStyleSheet("font-size: 10px; color: #9CA3AF;")
                stxt.addWidget(sname)
                stxt.addWidget(sdesc)
                sub_row.addLayout(stxt, stretch=1)
                sub_lay.addLayout(sub_row)
            self._sub_container.setVisible(False)
            root.addWidget(self._sub_container)

        self._param_controls: dict[str, tuple[QSlider, QDoubleSpinBox]] = {}
        for p in spec.live_params:
            root.addLayout(self._build_param_row(p, param_values.get(p.key, p.default_val)))

    def _on_expand_toggled(self, expanded: bool) -> None:
        if self._sub_container is not None:
            self._sub_container.setVisible(expanded)
        if self._expand_btn is not None:
            self._expand_btn.setText("▾ Optionen" if expanded else "▸ Optionen")

    def set_sub_active_visual(self, sub_id: str, active: bool) -> None:
        if sub_id in self._sub_toggles:
            self._sub_toggles[sub_id].setCheckedSilent(active)

    def set_card_highlight(self, toggle_checked: bool, border_active: bool) -> None:
        self.toggle.setCheckedSilent(toggle_checked)
        self.setProperty("active", border_active)
        self.style().unpolish(self)
        self.style().polish(self)

    def _build_param_row(self, p: LiveParamSpec, initial: float) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(48, 0, 0, 0)
        row.setSpacing(8)

        lbl = QLabel(p.label)
        lbl.setObjectName("paramLabel")
        lbl.setFixedWidth(116)
        row.addWidget(lbl)

        scale = int(round(1.0 / p.step)) if p.step < 1.0 else 10
        slider = NoWheelSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(int(round(p.min_val * scale)))
        slider.setMaximum(int(round(p.max_val * scale)))
        slider.setValue(int(round(initial * scale)))
        row.addWidget(slider, stretch=1)

        spin = NoWheelDoubleSpinBox()
        spin.setRange(p.min_val, p.max_val)
        spin.setSingleStep(p.step)
        spin.setDecimals(p.decimals)
        spin.setFixedWidth(78)
        spin.setValue(initial)
        if p.suffix:
            spin.setSuffix(f" {p.suffix}")
        row.addWidget(spin)

        def on_slider_moved(val: int) -> None:
            fval = val / scale
            spin.blockSignals(True)
            spin.setValue(fval)
            spin.blockSignals(False)
            self._on_param_change(self.spec.id, p.key, fval)

        def on_spin_changed(fval: float) -> None:
            slider.blockSignals(True)
            slider.setValue(int(round(fval * scale)))
            slider.blockSignals(False)
            self._on_param_change(self.spec.id, p.key, fval)

        slider.valueChanged.connect(on_slider_moved)
        spin.valueChanged.connect(on_spin_changed)
        self._param_controls[p.key] = (slider, spin)
        return row

    def set_active_visual(self, active: bool) -> None:
        self.toggle.setCheckedSilent(active)
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_hotkey_listening(self, listening: bool, current_hotkey: str) -> None:
        self.hotkey_btn.setProperty("listening", listening)
        self.hotkey_btn.setText("Taste..." if listening else (current_hotkey or "-"))
        self.hotkey_btn.style().unpolish(self.hotkey_btn)
        self.hotkey_btn.style().polish(self.hotkey_btn)


class CheatsView(QWidget):
    """Embedded Trainer / AOB-Cheats page inside the Inventory Editor."""

    status_message = pyqtSignal(str, int)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("cheatsRoot")
        self.setStyleSheet(CHEATS_STYLESHEET)

        self._proc: Optional[ProcessHandle] = None
        self._active_cheats: dict[str, ActiveCheatState] = {}
        self._specs: dict[str, CheatSpec] = {}
        self._sub_to_parent: dict[str, str] = {}
        for c in CHEATS:
            self._specs[c.id] = c
            for sub in c.sub_cheats:
                self._specs[sub.id] = sub
                self._sub_to_parent[sub.id] = c.id
        self._cards: dict[str, CheatCard] = {}
        self._listening_cheat_id: Optional[str] = None

        self._config_path = self._get_config_path()
        self._hotkeys: dict[str, str] = {c.id: c.default_hotkey for c in CHEATS}
        self._hotkeys["esp_3d"] = "Ctrl+F11"
        self._hotkeys["esp_tp"] = "Ctrl+F12"
        self._hotkeys["tp_marker"] = "Ctrl+T"
        self._param_values: dict[str, dict[str, float]] = {
            cid: {p.key: p.default_val for p in spec.live_params} for cid, spec in self._specs.items()
        }
        self._sound_enabled = True
        self._esp_max_distance: float = 500.0
        self._esp_show_boxes: bool = False
        self._esp_show_labels: bool = True
        self._esp_show_outlines: bool = True
        self._esp_outline_thickness: int = DEFAULT_OUTLINE_THICKNESS
        self._esp_only_focused: bool = True
        self._esp_hide_dead: bool = False
        self._esp_only_special: bool = False
        self._esp_show_chests: bool = False
        self._esp_show_chest_contents: bool = True
        self._esp_species_filters: set[str] = set(SPECIES_META.keys())
        self._load_config()

        self._sound = SoundFeedback(enabled=self._sound_enabled)
        self._hotkey_mgr: Optional[GlobalHotkeyManager] = None
        self._esp_overlay = DinoEspOverlay(lambda: self._proc)
        self._esp_overlay.set_options(
            max_distance=self._esp_max_distance,
            show_boxes=self._esp_show_boxes,
            show_labels=self._esp_show_labels,
            show_outlines=self._esp_show_outlines,
            outline_thickness=self._esp_outline_thickness,
            only_when_focused=self._esp_only_focused,
            hide_dead=self._esp_hide_dead,
            only_special=self._esp_only_special,
            show_chests=self._esp_show_chests,
            show_chest_contents=self._esp_show_chest_contents,
            species_filters=self._esp_species_filters,
        )

        self._build_ui()

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(1000)
        self._poll_timer.timeout.connect(self._poll_process)

        if not os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            self._init_live_services()

    def _init_live_services(self) -> None:
        if self._hotkey_mgr is None:
            self._hotkey_mgr = GlobalHotkeyManager(self)
            self._hotkey_mgr.triggered.connect(self._on_global_hotkey)
            self._hotkey_mgr.registration_error.connect(
                lambda msg: self._set_status(msg, is_error=True)
            )
            if self._hotkey_mgr is not None:
                self._hotkey_mgr.set_bindings(self._hotkeys)
        if not self._poll_timer.isActive():
            self._poll_timer.start()
            self._poll_process()

    @staticmethod
    def _get_config_path() -> Path:
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "theHunterPrimalEditor" / "trainer_config.json"
        return Path.home() / ".thehunter_primal_editor_cheats.json"

    def _load_config(self) -> None:
        if not self._config_path.exists():
            return
        try:
            data = json.loads(self._config_path.read_text(encoding="utf-8"))
        except Exception:
            return
        self._sound_enabled = bool(data.get("sound_enabled", True))
        self._esp_max_distance = float(data.get("esp_max_distance", 500.0))
        self._esp_show_boxes = bool(data.get("esp_show_boxes", False))
        self._esp_show_labels = bool(data.get("esp_show_labels", True))
        self._esp_show_outlines = bool(data.get("esp_show_outlines", True))
        self._esp_outline_thickness = max(
            1, min(20, int(data.get("esp_outline_thickness", DEFAULT_OUTLINE_THICKNESS)))
        )
        self._esp_only_focused = bool(data.get("esp_only_focused", True))
        self._esp_hide_dead = bool(data.get("esp_hide_dead", False))
        self._esp_only_special = bool(data.get("esp_only_special", False))
        self._esp_show_chests = bool(data.get("esp_show_chests", False))
        self._esp_show_chest_contents = bool(data.get("esp_show_chest_contents", True))
        saved_species = data.get("esp_species_filters")
        if isinstance(saved_species, list):
            self._esp_species_filters = {str(s) for s in saved_species if str(s) in SPECIES_META}
        saved_hk = data.get("hotkeys", {})
        for cid, hk in saved_hk.items():
            if cid in self._hotkeys and isinstance(hk, str):
                self._hotkeys[cid] = hk
        saved_params = data.get("params", {})
        for cid, pmap in saved_params.items():
            if cid in self._param_values and isinstance(pmap, dict):
                for pk, pv in pmap.items():
                    if pk in self._param_values[cid]:
                        try:
                            self._param_values[cid][pk] = float(pv)
                        except (TypeError, ValueError):
                            pass

    def _save_config(self) -> None:
        try:
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "sound_enabled": self._sound_enabled,
                "esp_max_distance": self._esp_max_distance,
                "esp_show_boxes": self._esp_show_boxes,
                "esp_show_labels": self._esp_show_labels,
                "esp_show_outlines": self._esp_show_outlines,
                "esp_outline_thickness": self._esp_outline_thickness,
                "esp_only_focused": self._esp_only_focused,
                "esp_hide_dead": self._esp_hide_dead,
                "esp_only_special": self._esp_only_special,
                "esp_show_chests": self._esp_show_chests,
                "esp_show_chest_contents": self._esp_show_chest_contents,
                "esp_species_filters": sorted(self._esp_species_filters),
                "hotkeys": self._hotkeys,
                "params": self._param_values,
            }
            self._config_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Slim Top Command Bar (replaces bloated header card + separate toolbar)
        top_bar = QFrame()
        top_bar.setObjectName("cheatsTopBar")
        top_lay = QHBoxLayout(top_bar)
        top_lay.setContentsMargins(16, 8, 16, 8)
        top_lay.setSpacing(10)

        self._proc_badge = QLabel("Warte auf thehunterprimal.exe")
        self._proc_badge.setStyleSheet(
            f"background-color: {ACCENT_SOFT}; color: {ACCENT}; border: 1px solid {ACCENT_BORDER}; "
            f"border-radius: {RADIUS_CONTROL}px; padding: 3px 10px; font-family: {FONT_MONO}; font-size: 11px;"
        )
        top_lay.addWidget(self._proc_badge)

        self._local_status_lbl = QLabel("Bereit. Starte thehunterprimal.exe, um Cheats zu aktivieren.")
        self._local_status_lbl.setStyleSheet(f"font-size: 11px; color: {INK_MUTED}; background: transparent;")
        top_lay.addWidget(self._local_status_lbl, stretch=1)

        self._sound_btn = QPushButton("Sound: An" if self._sound_enabled else "Sound: Aus")
        self._sound_btn.setObjectName("cheatsActionBtn")
        self._sound_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._sound_btn.clicked.connect(self._toggle_sound)
        top_lay.addWidget(self._sound_btn)

        disable_all_btn = QPushButton("Alle deaktivieren")
        disable_all_btn.setObjectName("cheatsDangerBtn")
        disable_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        disable_all_btn.clicked.connect(self._disable_all_cheats)
        top_lay.addWidget(disable_all_btn)

        main_layout.addWidget(top_bar)

        # Two-Column Workspace: Left = 12 Live Cheats (compact grouped lists), Right = Dino-ESP + Live World
        workspace = QHBoxLayout()
        workspace.setContentsMargins(16, 14, 16, 14)
        workspace.setSpacing(14)

        # --- LEFT COLUMN: 12 Live Cheats ---
        left_scroll = QScrollArea()
        left_scroll.setObjectName("cheatsScroll")
        left_scroll.setWidgetResizable(True)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_content = QWidget()
        left_content.setObjectName("cheatsScrollContent")
        left_lay = QVBoxLayout(left_content)
        left_lay.setContentsMargins(0, 0, 6, 0)
        left_lay.setSpacing(10)

        current_category: Optional[str] = None
        current_panel_lay: Optional[QVBoxLayout] = None
        for spec in CHEATS:
            if spec.category != current_category:
                current_category = spec.category
                cat_panel = QFrame()
                cat_panel.setObjectName("categoryPanel")
                current_panel_lay = QVBoxLayout(cat_panel)
                current_panel_lay.setContentsMargins(0, 0, 0, 0)
                current_panel_lay.setSpacing(0)
                cat_lbl = QLabel(current_category)
                cat_lbl.setObjectName("categoryTitle")
                current_panel_lay.addWidget(cat_lbl)
                left_lay.addWidget(cat_panel)
            card = CheatCard(
                spec=spec,
                hotkey=self._hotkeys[spec.id],
                param_values=self._param_values[spec.id],
                on_toggle=self._on_toggle_cheat,
                on_hotkey_click=self._start_hotkey_capture,
                on_param_change=self._on_param_changed,
            )
            self._cards[spec.id] = card
            assert current_panel_lay is not None
            current_panel_lay.addWidget(card)

        # Left column: Karte & Teleport panel (relocated from right Live-World panel)
        map_tp_panel = QFrame()
        map_tp_panel.setObjectName("categoryPanel")
        map_tp_lay = QVBoxLayout(map_tp_panel)
        map_tp_lay.setContentsMargins(0, 0, 0, 0)
        map_tp_lay.setSpacing(0)

        map_tp_hdr = QLabel("Karte & Teleport")
        map_tp_hdr.setObjectName("categoryTitle")
        map_tp_lay.addWidget(map_tp_hdr)

        # Row 1: Map Marker Teleport + right-aligned Hotkey
        marker_row_frame = QFrame()
        marker_row_frame.setObjectName("cheatRow")
        mr_lay = QHBoxLayout(marker_row_frame)
        mr_lay.setContentsMargins(12, 8, 12, 8)
        mr_lay.setSpacing(10)

        mr_txt = QVBoxLayout()
        mr_txt.setSpacing(1)
        mr_name = QLabel("Zum Karten-Marker teleportieren")
        mr_name.setObjectName("cheatName")
        mr_desc = QLabel("Teleportiert dich direkt zum gesetzten Ingame-Karten-Marker.")
        mr_desc.setObjectName("cheatDesc")
        mr_desc.setWordWrap(True)
        mr_txt.addWidget(mr_name)
        mr_txt.addWidget(mr_desc)
        mr_lay.addLayout(mr_txt, stretch=1)

        self._tp_marker_btn = QPushButton("Teleportieren")
        self._tp_marker_btn.setObjectName("cheatsActionBtn")
        self._tp_marker_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tp_marker_btn.clicked.connect(self._on_teleport_to_marker)
        mr_lay.addWidget(self._tp_marker_btn)

        self._tp_marker_hotkey_btn = QPushButton(self._hotkeys.get("tp_marker", "Ctrl+T"))
        self._tp_marker_hotkey_btn.setObjectName("hotkeyBtn")
        self._tp_marker_hotkey_btn.setFixedWidth(74)
        self._tp_marker_hotkey_btn.setProperty("listening", False)
        self._tp_marker_hotkey_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tp_marker_hotkey_btn.setToolTip("Klicken, um Karten-Teleport-Hotkey zu ändern")
        self._tp_marker_hotkey_btn.clicked.connect(lambda: self._start_hotkey_capture("tp_marker"))
        mr_lay.addWidget(self._tp_marker_hotkey_btn)
        map_tp_lay.addWidget(marker_row_frame)

        # Row 2: Reveal Full Map Live
        reveal_row_frame = QFrame()
        reveal_row_frame.setObjectName("cheatRow")
        reveal_row_frame.setStyleSheet("QFrame#cheatRow { border-bottom: none; }")
        rv_lay = QHBoxLayout(reveal_row_frame)
        rv_lay.setContentsMargins(12, 8, 12, 8)
        rv_lay.setSpacing(10)

        rv_txt = QVBoxLayout()
        rv_txt.setSpacing(1)
        rv_name = QLabel("Karte komplett aufdecken")
        rv_name.setObjectName("cheatName")
        rv_desc = QLabel("Entfernt den Fog of War sofort live im laufenden Spiel.")
        rv_desc.setObjectName("cheatDesc")
        rv_desc.setWordWrap(True)
        rv_txt.addWidget(rv_name)
        rv_txt.addWidget(rv_desc)
        rv_lay.addLayout(rv_txt, stretch=1)

        self._reveal_map_btn = QPushButton("Aufdecken")
        self._reveal_map_btn.setObjectName("cheatsActionBtn")
        self._reveal_map_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reveal_map_btn.clicked.connect(self._on_reveal_full_map)
        rv_lay.addWidget(self._reveal_map_btn)
        map_tp_lay.addWidget(reveal_row_frame)

        left_lay.addWidget(map_tp_panel)

        left_lay.addStretch(1)
        left_scroll.setWidget(left_content)
        workspace.addWidget(left_scroll, stretch=11)

        # --- RIGHT COLUMN: Dino-ESP & Live World ---
        right_scroll = QScrollArea()
        right_scroll.setObjectName("cheatsScroll")
        right_scroll.setWidgetResizable(True)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        right_content = QWidget()
        right_content.setObjectName("cheatsScrollContent")
        cards_layout = QVBoxLayout(right_content)
        cards_layout.setContentsMargins(0, 0, 4, 0)
        cards_layout.setSpacing(12)

        # 1. Dino-ESP 3D Overlay Panel
        self._esp_card = QFrame()
        self._esp_card.setObjectName("cheatCard")
        self._esp_card.setProperty("active", False)
        esp_root = QVBoxLayout(self._esp_card)
        esp_root.setContentsMargins(14, 12, 14, 12)
        esp_root.setSpacing(9)

        esp_top = QHBoxLayout()
        esp_top.setSpacing(10)

        self._esp_toggle = ToggleSwitch()
        self._esp_toggle.toggled.connect(self._on_toggle_esp)
        esp_top.addWidget(self._esp_toggle)

        esp_txt = QVBoxLayout()
        esp_txt.setSpacing(1)
        esp_name = QLabel("Dino- & Kisten-ESP (3D-Overlay)")
        esp_name.setObjectName("cheatName")
        esp_desc = QLabel("Ingame-Silhouetten, Nametags & Kisten-Inhalte (Fenster / Borderless).")
        esp_desc.setObjectName("cheatDesc")
        esp_desc.setWordWrap(True)
        esp_txt.addWidget(esp_name)
        esp_txt.addWidget(esp_desc)
        esp_top.addLayout(esp_txt, stretch=1)

        self._esp_hotkey_btn = QPushButton(self._hotkeys.get("esp_3d", "Ctrl+F11"))
        self._esp_hotkey_btn.setObjectName("hotkeyBtn")
        self._esp_hotkey_btn.setProperty("listening", False)
        self._esp_hotkey_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_hotkey_btn.setToolTip("Klicken, um ESP-Hotkey zu ändern")
        self._esp_hotkey_btn.clicked.connect(lambda: self._start_hotkey_capture("esp_3d"))
        esp_top.addWidget(self._esp_hotkey_btn)
        esp_root.addLayout(esp_top)

        esp_dist_row = QHBoxLayout()
        esp_dist_row.setSpacing(8)
        dist_lbl = QLabel("Distanz")
        dist_lbl.setObjectName("paramLabel")
        dist_lbl.setFixedWidth(74)
        esp_dist_row.addWidget(dist_lbl)

        self._esp_dist_slider = NoWheelSlider(Qt.Orientation.Horizontal)
        self._esp_dist_slider.setRange(0, 10000)
        self._esp_dist_slider.setSingleStep(100)
        self._esp_dist_slider.setValue(int(self._esp_max_distance))
        esp_dist_row.addWidget(self._esp_dist_slider, stretch=1)

        self._esp_dist_spin = NoWheelDoubleSpinBox()
        self._esp_dist_spin.setRange(0.0, 10000.0)
        self._esp_dist_spin.setSingleStep(100.0)
        self._esp_dist_spin.setDecimals(0)
        self._esp_dist_spin.setSuffix(" m")
        self._esp_dist_spin.setSpecialValueText("Alle")
        self._esp_dist_spin.setFixedWidth(94)
        self._esp_dist_spin.setValue(self._esp_max_distance)
        esp_dist_row.addWidget(self._esp_dist_spin)

        def on_dist_slider(val: int) -> None:
            self._esp_dist_spin.blockSignals(True)
            self._esp_dist_spin.setValue(float(val))
            self._esp_dist_spin.blockSignals(False)
            self._on_esp_options_changed()

        def on_dist_spin(val: float) -> None:
            self._esp_dist_slider.blockSignals(True)
            self._esp_dist_slider.setValue(int(round(val)))
            self._esp_dist_slider.blockSignals(False)
            self._on_esp_options_changed()

        self._esp_dist_slider.valueChanged.connect(on_dist_slider)
        self._esp_dist_spin.valueChanged.connect(on_dist_spin)
        esp_root.addLayout(esp_dist_row)

        # --- Sub-Group 1: Dinos (ESP) ---
        dino_grp_sep = QFrame()
        dino_grp_sep.setFixedHeight(1)
        dino_grp_sep.setStyleSheet(f"background-color: {BORDER_SUBTLE}; border: none;")
        esp_root.addWidget(dino_grp_sep)

        dino_grp_lbl = QLabel("Dinos")
        dino_grp_lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-size: 11px; font-weight: 600; background: transparent;")
        esp_root.addWidget(dino_grp_lbl)

        esp_opts_row1 = QHBoxLayout()
        esp_opts_row1.setSpacing(10)
        self._esp_outlines_chk = QCheckBox("Ingame-Outlines")
        self._esp_outlines_chk.setChecked(self._esp_show_outlines)
        self._esp_outlines_chk.setToolTip(
            "Native Fernglas-Spotting-Silhouette der Engine, farblich nach Dino-Art."
        )
        self._esp_outlines_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row1.addWidget(self._esp_outlines_chk)

        self._esp_outline_thick_spin = QSpinBox()
        self._esp_outline_thick_spin.setRange(1, 20)
        self._esp_outline_thick_spin.setValue(self._esp_outline_thickness)
        self._esp_outline_thick_spin.setSuffix(" px")
        self._esp_outline_thick_spin.setEnabled(self._esp_show_outlines)
        self._esp_outline_thick_spin.setFixedWidth(68)
        self._esp_outline_thick_spin.valueChanged.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row1.addWidget(self._esp_outline_thick_spin)

        self._esp_boxes_chk = QCheckBox("3D-Boxen")
        self._esp_boxes_chk.setChecked(self._esp_show_boxes)
        self._esp_boxes_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row1.addWidget(self._esp_boxes_chk)

        self._esp_labels_chk = QCheckBox("Nametags")
        self._esp_labels_chk.setChecked(self._esp_show_labels)
        self._esp_labels_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row1.addWidget(self._esp_labels_chk)
        esp_opts_row1.addStretch(1)
        esp_root.addLayout(esp_opts_row1)

        esp_opts_row2 = QHBoxLayout()
        esp_opts_row2.setSpacing(12)
        self._esp_focus_chk = QCheckBox("Nur im Fokus")
        self._esp_focus_chk.setChecked(self._esp_only_focused)
        self._esp_focus_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row2.addWidget(self._esp_focus_chk)

        self._esp_hide_dead_chk = QCheckBox("Tote ausblenden")
        self._esp_hide_dead_chk.setChecked(self._esp_hide_dead)
        self._esp_hide_dead_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row2.addWidget(self._esp_hide_dead_chk)
        esp_opts_row2.addStretch(1)
        esp_root.addLayout(esp_opts_row2)

        # Species Filters
        esp_filter_row = QHBoxLayout()
        esp_filter_row.setSpacing(8)
        self._esp_species_checks: dict[str, QCheckBox] = {}
        for sp_key, meta in SPECIES_META.items():
            disp_name = meta[0]
            chk = QCheckBox(disp_name)
            chk.setChecked(sp_key in self._esp_species_filters)
            chk.toggled.connect(lambda _: self._on_esp_options_changed())
            self._esp_species_checks[sp_key] = chk
            esp_filter_row.addWidget(chk)
        esp_filter_row.addStretch(1)
        esp_root.addLayout(esp_filter_row)

        esp_filter_actions = QHBoxLayout()
        esp_filter_actions.setSpacing(6)
        btn_all_sp = QPushButton("Alle Arten")
        btn_all_sp.setObjectName("cheatsActionBtn")
        btn_all_sp.setStyleSheet("padding: 3px 8px; font-size: 10px;")
        btn_all_sp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_all_sp.clicked.connect(lambda: self._set_all_species_checked(True))
        esp_filter_actions.addWidget(btn_all_sp)

        btn_none_sp = QPushButton("Keine")
        btn_none_sp.setObjectName("cheatsActionBtn")
        btn_none_sp.setStyleSheet("padding: 3px 8px; font-size: 10px;")
        btn_none_sp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_none_sp.clicked.connect(lambda: self._set_all_species_checked(False))
        esp_filter_actions.addWidget(btn_none_sp)

        self._esp_special_btn = QPushButton("Nur Spezial")
        self._esp_special_btn.setCheckable(True)
        self._esp_special_btn.setChecked(self._esp_only_special)
        self._esp_special_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_special_btn.setToolTip("Filtert ESP & Teleport auf seltene Spezial-Varianten.")
        self._esp_special_btn.setStyleSheet(
            f"QPushButton {{ background-color: {BG_ELEVATED}; color: {ACCENT}; border: 1px solid {ACCENT_BORDER}; "
            f"border-radius: {RADIUS_CONTROL}px; padding: 3px 9px; font-size: 10px; font-weight: 600; }}"
            f"QPushButton:hover {{ background-color: {ACCENT_SOFT}; border-color: {ACCENT}; }}"
            f"QPushButton:checked {{ background-color: {ACCENT}; color: {ACCENT_INK}; border-color: {ACCENT}; }}"
        )
        self._esp_special_btn.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_filter_actions.addWidget(self._esp_special_btn)
        esp_filter_actions.addStretch(1)
        esp_root.addLayout(esp_filter_actions)

        # --- Sub-Group 2: Kisten (ESP) ---
        chest_grp_sep = QFrame()
        chest_grp_sep.setFixedHeight(1)
        chest_grp_sep.setStyleSheet(f"background-color: {BORDER_SUBTLE}; border: none;")
        esp_root.addWidget(chest_grp_sep)

        chest_grp_row = QHBoxLayout()
        chest_grp_row.setSpacing(12)
        chest_grp_lbl = QLabel("Kisten")
        chest_grp_lbl.setFixedWidth(52)
        chest_grp_lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-size: 11px; font-weight: 600; background: transparent;")
        chest_grp_row.addWidget(chest_grp_lbl)

        self._esp_chests_chk = QCheckBox("Kisten anzeigen")
        self._esp_chests_chk.setChecked(self._esp_show_chests)
        self._esp_chests_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        chest_grp_row.addWidget(self._esp_chests_chk)

        self._esp_chest_contents_chk = QCheckBox("Inhalt als Bilder")
        self._esp_chest_contents_chk.setChecked(self._esp_show_chest_contents)
        self._esp_chest_contents_chk.setEnabled(self._esp_show_chests)
        self._esp_chest_contents_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        chest_grp_row.addWidget(self._esp_chest_contents_chk)
        chest_grp_row.addStretch(1)
        esp_root.addLayout(chest_grp_row)

        # --- Sub-Group 3: Dino-Aktionen (Teleport + Hotkey paired, Skins & Varianten grouped) ---
        esp_sep = QFrame()
        esp_sep.setFixedHeight(1)
        esp_sep.setStyleSheet(f"background-color: {BORDER_SUBTLE}; border: none;")
        esp_root.addWidget(esp_sep)

        tp_pair_row = QHBoxLayout()
        tp_pair_row.setSpacing(8)
        tp_grp_lbl = QLabel("Teleport")
        tp_grp_lbl.setFixedWidth(52)
        tp_grp_lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-size: 11px; font-weight: 600; background: transparent;")
        tp_pair_row.addWidget(tp_grp_lbl)

        self._esp_tp_btn = QPushButton("Ausgewählte Dinos herteleportieren")
        self._esp_tp_btn.setObjectName("cheatsActionBtn")
        self._esp_tp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_tp_btn.setToolTip("Teleportiert alle ausgewählten lebenden Dinos 20 m vor dich.")
        self._esp_tp_btn.clicked.connect(self._on_teleport_selected_dinos)
        tp_pair_row.addWidget(self._esp_tp_btn, stretch=1)

        self._esp_tp_hotkey_btn = QPushButton(self._hotkeys.get("esp_tp", "Ctrl+F12"))
        self._esp_tp_hotkey_btn.setObjectName("hotkeyBtn")
        self._esp_tp_hotkey_btn.setFixedWidth(74)
        self._esp_tp_hotkey_btn.setProperty("listening", False)
        self._esp_tp_hotkey_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_tp_hotkey_btn.setToolTip("Hotkey für 'Dinos herteleportieren' ändern")
        self._esp_tp_hotkey_btn.clicked.connect(lambda: self._start_hotkey_capture("esp_tp"))
        tp_pair_row.addWidget(self._esp_tp_hotkey_btn)
        esp_root.addLayout(tp_pair_row)

        skin_pair_row = QHBoxLayout()
        skin_pair_row.setSpacing(8)
        skin_grp_lbl = QLabel("Skins")
        skin_grp_lbl.setFixedWidth(52)
        skin_grp_lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-size: 11px; font-weight: 600; background: transparent;")
        skin_pair_row.addWidget(skin_grp_lbl)

        self._esp_skin_picker_btn = QPushButton("Skin-Vorschau…")
        self._esp_skin_picker_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_skin_picker_btn.setToolTip("Öffnet die 3D-Vorschau aller 22 Dino-Varianten.")
        self._esp_skin_picker_btn.setStyleSheet(
            f"QPushButton {{ background-color: {LIVE_SOFT}; color: {LIVE_HOVER}; border: 1px solid {LIVE_BORDER}; "
            f"border-radius: {RADIUS_CONTROL}px; padding: 5px 12px; font-size: 11px; font-weight: 600; }}"
            f"QPushButton:hover {{ border-color: {LIVE}; color: {INK_PRIMARY}; }}"
        )
        self._esp_skin_picker_btn.clicked.connect(self._on_open_skin_picker)
        skin_pair_row.addWidget(self._esp_skin_picker_btn, stretch=1)

        self._esp_make_special_btn = QPushButton("Alle zu Spezial")
        self._esp_make_special_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_make_special_btn.setToolTip("Wandelt ausgewählte normale Dinos in seltene Spezial-Varianten um.")
        self._esp_make_special_btn.setStyleSheet(
            f"QPushButton {{ background-color: {ACCENT_SOFT}; color: {ACCENT}; border: 1px solid {ACCENT_BORDER}; "
            f"border-radius: {RADIUS_CONTROL}px; padding: 5px 12px; font-size: 11px; font-weight: 600; }}"
            f"QPushButton:hover {{ border-color: {ACCENT}; }}"
        )
        self._esp_make_special_btn.clicked.connect(self._on_convert_selected_dinos_to_special)
        skin_pair_row.addWidget(self._esp_make_special_btn, stretch=1)
        esp_root.addLayout(skin_pair_row)

        cards_layout.addWidget(self._esp_card)

        # 2. Live World & Weather Panel (focused purely on Time & Weather)
        self._world_card = QFrame()
        self._world_card.setObjectName("cheatCard")
        self._world_card.setProperty("active", False)
        world_root = QVBoxLayout(self._world_card)
        world_root.setContentsMargins(14, 12, 14, 12)
        world_root.setSpacing(9)

        world_top = QHBoxLayout()
        world_top.setSpacing(10)
        world_txt = QVBoxLayout()
        world_txt.setSpacing(1)
        world_name = QLabel("Live-Welt & Wetter")
        world_name.setObjectName("cheatName")
        world_desc = QLabel("Ändert Tageszeit und Sturmstärke direkt im laufenden Spiel.")
        world_desc.setObjectName("cheatDesc")
        world_txt.addWidget(world_name)
        world_txt.addWidget(world_desc)
        world_top.addLayout(world_txt, stretch=1)

        self._world_sync_btn = QPushButton("Werte lesen")
        self._world_sync_btn.setObjectName("cheatsActionBtn")
        self._world_sync_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._world_sync_btn.clicked.connect(self._sync_live_world_env)
        world_top.addWidget(self._world_sync_btn)
        world_root.addLayout(world_top)

        # Time of Day row
        tod_row = QHBoxLayout()
        tod_row.setSpacing(8)
        tod_lbl = QLabel("Tageszeit")
        tod_lbl.setObjectName("paramLabel")
        tod_lbl.setFixedWidth(74)
        tod_row.addWidget(tod_lbl)

        self._live_time_slider = NoWheelSlider(Qt.Orientation.Horizontal)
        self._live_time_slider.setRange(0, 2399)
        self._live_time_slider.setValue(1200)
        tod_row.addWidget(self._live_time_slider, stretch=1)

        self._live_time_spin = NoWheelDoubleSpinBox()
        self._live_time_spin.setRange(0.0, 23.99)
        self._live_time_spin.setSingleStep(0.5)
        self._live_time_spin.setDecimals(2)
        self._live_time_spin.setSuffix(" Uhr")
        self._live_time_spin.setFixedWidth(98)
        self._live_time_spin.setValue(12.0)
        tod_row.addWidget(self._live_time_spin)

        def on_live_time_slider(val: int) -> None:
            hrs = val / 100.0
            self._live_time_spin.blockSignals(True)
            self._live_time_spin.setValue(hrs)
            self._live_time_spin.blockSignals(False)
            self._apply_live_time(hrs)

        def on_live_time_spin(hrs: float) -> None:
            self._live_time_slider.blockSignals(True)
            self._live_time_slider.setValue(int(round(hrs * 100)))
            self._live_time_slider.blockSignals(False)
            self._apply_live_time(hrs)

        self._live_time_slider.valueChanged.connect(on_live_time_slider)
        self._live_time_spin.valueChanged.connect(on_live_time_spin)
        world_root.addLayout(tod_row)

        tod_presets = QHBoxLayout()
        tod_presets.setSpacing(5)
        for label, hrs in (("06:00", 6.0), ("12:00", 12.0), ("18:00", 18.0), ("00:00", 0.0)):
            btn = QPushButton(label)
            btn.setObjectName("cheatsActionBtn")
            btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, h=hrs: self._live_time_spin.setValue(h))
            tod_presets.addWidget(btn)

        self._live_time_freeze_chk = QCheckBox("Zeit einfrieren")
        self._live_time_freeze_chk.toggled.connect(self._on_toggle_time_freeze)
        tod_presets.addWidget(self._live_time_freeze_chk)
        tod_presets.addStretch(1)
        world_root.addLayout(tod_presets)

        # Weather Severity row
        weather_row = QHBoxLayout()
        weather_row.setSpacing(8)
        weather_lbl = QLabel("Wetter")
        weather_lbl.setObjectName("paramLabel")
        weather_lbl.setFixedWidth(74)
        weather_row.addWidget(weather_lbl)

        self._live_weather_slider = NoWheelSlider(Qt.Orientation.Horizontal)
        self._live_weather_slider.setRange(0, 200)
        self._live_weather_slider.setValue(100)
        weather_row.addWidget(self._live_weather_slider, stretch=1)

        self._live_weather_spin = NoWheelDoubleSpinBox()
        self._live_weather_spin.setRange(0.0, 2.0)
        self._live_weather_spin.setSingleStep(0.1)
        self._live_weather_spin.setDecimals(2)
        self._live_weather_spin.setFixedWidth(86)
        self._live_weather_spin.setValue(1.0)
        weather_row.addWidget(self._live_weather_spin)

        def on_live_weather_slider(val: int) -> None:
            sev = val / 100.0
            self._live_weather_spin.blockSignals(True)
            self._live_weather_spin.setValue(sev)
            self._live_weather_spin.blockSignals(False)
            self._apply_live_weather(sev)

        def on_live_weather_spin(sev: float) -> None:
            self._live_weather_slider.blockSignals(True)
            self._live_weather_slider.setValue(int(round(sev * 100)))
            self._live_weather_slider.blockSignals(False)
            self._apply_live_weather(sev)

        self._live_weather_slider.valueChanged.connect(on_live_weather_slider)
        self._live_weather_spin.valueChanged.connect(on_live_weather_spin)
        world_root.addLayout(weather_row)

        weather_presets = QHBoxLayout()
        weather_presets.setSpacing(5)
        for label, sev in (
            ("Klar 0.0", 0.0),
            ("Leicht 0.5", 0.5),
            ("Normal 1.0", 1.0),
            ("Regen 1.5", 1.5),
            ("Sturm 2.0", 2.0),
        ):
            btn = QPushButton(label)
            btn.setObjectName("cheatsActionBtn")
            btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, s=sev: self._live_weather_spin.setValue(s))
            weather_presets.addWidget(btn)
        weather_presets.addStretch(1)
        world_root.addLayout(weather_presets)

        cards_layout.addWidget(self._world_card)

        # 3. Dedicated Live Player Values Section (Tokens, Health, Rocks, Level, Survival Bonus)
        self._live_stats_card = QFrame()
        self._live_stats_card.setObjectName("cheatCard")
        self._live_stats_card.setProperty("active", False)
        ls_root = QVBoxLayout(self._live_stats_card)
        ls_root.setContentsMargins(14, 12, 14, 12)
        ls_root.setSpacing(9)

        ls_top = QHBoxLayout()
        ls_top.setSpacing(10)
        ls_txt = QVBoxLayout()
        ls_txt.setSpacing(1)
        ls_name = QLabel("Live-Spielerwerte (RAM)")
        ls_name.setObjectName("cheatName")
        ls_desc = QLabel("Editiert Tokens, HP, Steine, Level & Survival-Bonus direkt im laufenden Spiel.")
        ls_desc.setObjectName("cheatDesc")
        ls_txt.addWidget(ls_name)
        ls_txt.addWidget(ls_desc)
        ls_top.addLayout(ls_txt, stretch=1)

        self._live_stats_sync_btn = QPushButton("Werte lesen")
        self._live_stats_sync_btn.setObjectName("cheatsActionBtn")
        self._live_stats_sync_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._live_stats_sync_btn.clicked.connect(lambda: self._sync_live_player_stats(silent=False))
        ls_top.addWidget(self._live_stats_sync_btn)
        ls_root.addLayout(ls_top)

        def _make_live_cell(label_text: str, editor: QWidget, quick_btn: QPushButton) -> QFrame:
            cell = QFrame()
            cell.setStyleSheet(
                f"QFrame {{ background-color: {BG_INPUT}; border: 1px solid {BORDER_SUBTLE}; border-radius: {RADIUS_CONTROL}px; }}"
            )
            cl = QVBoxLayout(cell)
            cl.setContentsMargins(8, 6, 8, 6)
            cl.setSpacing(4)
            lbl = QLabel(label_text)
            lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-size: 10px; font-weight: 500; border: none; background: transparent;")
            cl.addWidget(lbl)
            r = QHBoxLayout()
            r.setSpacing(4)
            r.addWidget(editor, 1)
            quick_btn.setObjectName("cheatsActionBtn")
            quick_btn.setStyleSheet("padding: 3px 6px; font-size: 10px;")
            quick_btn.setFixedWidth(48)
            quick_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            r.addWidget(quick_btn)
            cl.addLayout(r)
            return cell

        ls_grid = QGridLayout()
        ls_grid.setContentsMargins(0, 0, 0, 0)
        ls_grid.setHorizontalSpacing(8)
        ls_grid.setVerticalSpacing(8)
        ls_grid.setColumnStretch(0, 1)
        ls_grid.setColumnStretch(1, 1)

        self._ls_tokens = QSpinBox()
        self._ls_tokens.setRange(0, 99999999)
        self._ls_tokens.valueChanged.connect(lambda v: self._apply_live_stat("tokens", v))
        btn_tok = QPushButton("Max")
        btn_tok.clicked.connect(lambda: self._ls_tokens.setValue(999999))
        ls_grid.addWidget(_make_live_cell("Tokens (G)", self._ls_tokens, btn_tok), 0, 0)

        self._ls_health = NoWheelDoubleSpinBox()
        self._ls_health.setRange(1.0, 999999.0)
        self._ls_health.setDecimals(1)
        self._ls_health.setValue(3500.0)
        self._ls_health.valueChanged.connect(lambda v: self._apply_live_stat("health", v))
        btn_hp = QPushButton("3500")
        btn_hp.clicked.connect(lambda: self._ls_health.setValue(3500.0))
        ls_grid.addWidget(_make_live_cell("Gesundheit (HP)", self._ls_health, btn_hp), 0, 1)

        self._ls_rocks = QSpinBox()
        self._ls_rocks.setRange(0, 99999999)
        self._ls_rocks.valueChanged.connect(lambda v: self._apply_live_stat("rocks", v))
        btn_rk = QPushButton("999")
        btn_rk.clicked.connect(lambda: self._ls_rocks.setValue(999))
        ls_grid.addWidget(_make_live_cell("Steine", self._ls_rocks, btn_rk), 1, 0)

        self._ls_level = QSpinBox()
        self._ls_level.setRange(1, 999)
        self._ls_level.setValue(50)
        self._ls_level.valueChanged.connect(lambda v: self._apply_live_stat("level", v))
        btn_lv = QPushButton("50")
        btn_lv.clicked.connect(lambda: self._ls_level.setValue(50))
        ls_grid.addWidget(_make_live_cell("Level", self._ls_level, btn_lv), 1, 1)

        self._ls_survival = NoWheelDoubleSpinBox()
        self._ls_survival.setRange(1.0, 20.0)
        self._ls_survival.setSingleStep(0.25)
        self._ls_survival.setDecimals(2)
        self._ls_survival.setSuffix(" ×")
        self._ls_survival.setValue(2.0)
        self._ls_survival.valueChanged.connect(lambda v: self._apply_live_stat("survival", v))
        btn_sv = QPushButton("2.0×")
        btn_sv.clicked.connect(lambda: self._ls_survival.setValue(2.0))
        ls_grid.addWidget(_make_live_cell("Survival-Bonus", self._ls_survival, btn_sv), 2, 0, 1, 2)

        ls_root.addLayout(ls_grid)
        cards_layout.addWidget(self._live_stats_card)

        # 4. Game Archive Patches (pc2.arc – auto-detected on load)
        self._pc2_arc_path: Optional[Path] = find_pc2_arc()
        self._patch_rows: dict[str, tuple[QLabel, QPushButton]] = {}
        self._patches_card = QFrame()
        self._patches_card.setObjectName("cheatCard")
        self._patches_card.setProperty("active", False)
        gp_root = QVBoxLayout(self._patches_card)
        gp_root.setContentsMargins(14, 12, 14, 12)
        gp_root.setSpacing(8)

        gp_top = QHBoxLayout()
        gp_top.setSpacing(8)
        gp_title = QLabel("Spiel-Patches (pc2.arc)")
        gp_title.setObjectName("cheatTitle")
        gp_top.addWidget(gp_title)
        gp_top.addStretch(1)

        gp_browse_btn = QPushButton("pc2.arc…")
        gp_browse_btn.setObjectName("cheatsActionBtn")
        gp_browse_btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
        gp_browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gp_browse_btn.clicked.connect(self._browse_pc2_arc)
        gp_top.addWidget(gp_browse_btn)

        gp_refresh_btn = QPushButton("Prüfen")
        gp_refresh_btn.setObjectName("cheatsActionBtn")
        gp_refresh_btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
        gp_refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gp_refresh_btn.clicked.connect(self._refresh_game_patches_ui)
        gp_top.addWidget(gp_refresh_btn)
        gp_root.addLayout(gp_top)

        self._gp_path_lbl = QLabel()
        self._gp_path_lbl.setObjectName("cheatDesc")
        self._gp_path_lbl.setWordWrap(True)
        gp_root.addWidget(self._gp_path_lbl)

        for spec in GAME_PATCHES:
            row_box = QFrame()
            row_box.setStyleSheet(
                f"background-color: {BG_INPUT}; border: 1px solid {BORDER_SUBTLE}; "
                f"border-radius: {RADIUS_CONTROL}px;"
            )
            row_l = QHBoxLayout(row_box)
            row_l.setContentsMargins(10, 7, 10, 7)
            row_l.setSpacing(8)

            info_col = QVBoxLayout()
            info_col.setSpacing(2)
            name_lbl = QLabel(spec.name)
            name_lbl.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {INK_PRIMARY}; border: none;")
            desc_lbl = QLabel(spec.description)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet(f"font-size: 10px; color: {INK_MUTED}; border: none;")
            info_col.addWidget(name_lbl)
            info_col.addWidget(desc_lbl)
            row_l.addLayout(info_col, stretch=1)

            status_badge = QLabel("Prüfe…")
            status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            status_badge.setFixedWidth(84)
            row_l.addWidget(status_badge)

            action_btn = QPushButton("Patchen")
            action_btn.setObjectName("cheatsActionBtn")
            action_btn.setFixedWidth(96)
            action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            action_btn.clicked.connect(lambda _=False, pid=spec.id: self._on_toggle_game_patch(pid))
            row_l.addWidget(action_btn)

            self._patch_rows[spec.id] = (status_badge, action_btn)
            gp_root.addWidget(row_box)

        cards_layout.addWidget(self._patches_card)
        cards_layout.addStretch(1)

        right_scroll.setWidget(right_content)
        workspace.addWidget(right_scroll, stretch=10)
        main_layout.addLayout(workspace, stretch=1)

        self._refresh_game_patches_ui()

    def _browse_pc2_arc(self) -> None:
        start_dir = str(self._pc2_arc_path.parent) if self._pc2_arc_path else ""
        chosen, _ = QFileDialog.getOpenFileName(
            self, "pc2.arc auswählen", start_dir, "Archiv-Dateien (pc2.arc);;Alle Dateien (*.*)"
        )
        if chosen:
            self._pc2_arc_path = Path(chosen)
            self._refresh_game_patches_ui()

    def _refresh_game_patches_ui(self) -> None:
        if self._pc2_arc_path is None or not self._pc2_arc_path.is_file():
            self._pc2_arc_path = find_pc2_arc()

        if self._pc2_arc_path and self._pc2_arc_path.is_file():
            self._gp_path_lbl.setText(f"Gefunden: {self._pc2_arc_path} (Spiel vor dem Patchen schließen)")
        else:
            self._gp_path_lbl.setText("pc2.arc nicht automatisch gefunden – bitte manuell auswählen.")

        badge_styles = {
            "patched": (
                "Gepatcht",
                f"background-color: {LIVE_SOFT}; color: {LIVE_HOVER}; border: 1px solid {LIVE_BORDER}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 2px 6px; font-size: 10px; font-weight: 600;",
            ),
            "unpatched": (
                "Original",
                f"background-color: {BG_ELEVATED}; color: {INK_SECONDARY}; border: 1px solid {BORDER_DEFAULT}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 2px 6px; font-size: 10px; font-weight: 600;",
            ),
            "partial": (
                "Teilweise",
                f"background-color: {ACCENT_SOFT}; color: {ACCENT}; border: 1px solid {ACCENT_BORDER}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 2px 6px; font-size: 10px; font-weight: 600;",
            ),
            "unknown": (
                "Unbekannt",
                f"background-color: {DANGER_SOFT}; color: {DANGER}; border: 1px solid {DANGER_BORDER}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 2px 6px; font-size: 10px; font-weight: 600;",
            ),
            "missing": (
                "Fehlt",
                f"background-color: {DANGER_SOFT}; color: {DANGER}; border: 1px solid {DANGER_BORDER}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 2px 6px; font-size: 10px; font-weight: 600;",
            ),
        }

        any_patched = False
        for spec in GAME_PATCHES:
            status = detect_patch_status(self._pc2_arc_path, spec.id)
            badge, btn = self._patch_rows[spec.id]
            label, style = badge_styles[status]
            badge.setText(label)
            badge.setStyleSheet(style)
            if status == "patched":
                any_patched = True
                btn.setText("Zurücksetzen")
                btn.setEnabled(True)
            elif status in ("unpatched", "partial"):
                btn.setText("Patchen")
                btn.setEnabled(True)
            else:
                btn.setText("Patchen")
                btn.setEnabled(False)

        self._patches_card.setProperty("active", any_patched)
        self._patches_card.style().unpolish(self._patches_card)
        self._patches_card.style().polish(self._patches_card)

    def _on_toggle_game_patch(self, patch_id: str) -> None:
        if self._pc2_arc_path is None or not self._pc2_arc_path.is_file():
            self._set_status("pc2.arc nicht gefunden.", is_error=True)
            return
        cur = detect_patch_status(self._pc2_arc_path, patch_id)
        enable = cur != "patched"
        try:
            new_status = set_patch_enabled(self._pc2_arc_path, patch_id, enable)
            self._refresh_game_patches_ui()
            verb = "gepatcht" if new_status == "patched" else "zurückgesetzt"
            self._set_status(f"Spiel-Patch '{patch_id}' erfolgreich {verb} (pc2.arc).")
        except Exception as exc:
            self._set_status(str(exc), is_error=True)

    def _set_status(self, text: str, is_error: bool = False) -> None:
        color = DANGER if is_error else INK_MUTED
        self._local_status_lbl.setStyleSheet(f"font-size: 11px; color: {color}; background: transparent;")
        self._local_status_lbl.setText(text)
        self.status_message.emit(text, 4000)

    def _toggle_sound(self) -> None:
        self._sound_enabled = not self._sound_enabled
        self._sound.enabled = self._sound_enabled
        self._sound_btn.setText("Sound: An" if self._sound_enabled else "Sound: Aus")
        self._save_config()

    def _poll_process(self) -> None:
        if self._proc is not None:
            if self._proc.is_alive():
                return
            self._proc.close()
            self._proc = None
            self._active_cheats.clear()
            for card in self._cards.values():
                card.set_active_visual(False)
                for sub in card.spec.sub_cheats:
                    card.set_sub_active_visual(sub.id, False)
            self._esp_overlay.stop()
            self._esp_toggle.setCheckedSilent(False)
            self._esp_card.setProperty("active", False)
            self._esp_card.style().unpolish(self._esp_card)
            self._esp_card.style().polish(self._esp_card)
            self._update_proc_badge(connected=False)
            self._set_status("Spiel wurde beendet. Alle Cheats zurückgesetzt.")

        pid = find_process_by_name(TARGET_EXE)
        if pid is None:
            self._update_proc_badge(connected=False)
            return

        try:
            proc = ProcessHandle(pid)
            proc.get_module(TARGET_EXE)
            self._proc = proc
            self._update_proc_badge(connected=True, pid=pid)
            self._sync_live_world_env(silent=True)
            self._sync_live_player_stats(silent=True)
            self._set_status(f"Cheats bereit: Verbunden mit {TARGET_EXE} (PID {pid}).")
        except MemoryError as exc:
            self._update_proc_badge(connected=False)
            self._set_status(str(exc), is_error=True)

    def _update_proc_badge(self, connected: bool, pid: int = 0) -> None:
        if connected:
            self._proc_badge.setText(f"Verbunden · PID {pid}")
            self._proc_badge.setStyleSheet(
                f"background-color: {LIVE_SOFT}; color: {LIVE_HOVER}; border: 1px solid {LIVE_BORDER}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 3px 10px; font-family: {FONT_MONO}; font-size: 11px;"
            )
        else:
            self._proc_badge.setText("Warte auf thehunterprimal.exe")
            self._proc_badge.setStyleSheet(
                f"background-color: {ACCENT_SOFT}; color: {ACCENT}; border: 1px solid {ACCENT_BORDER}; "
                f"border-radius: {RADIUS_CONTROL}px; padding: 3px 10px; font-family: {FONT_MONO}; font-size: 11px;"
            )

    def _on_global_hotkey(self, cheat_id: str) -> None:
        if self._listening_cheat_id is not None:
            return
        if cheat_id == "esp_3d":
            self._on_toggle_esp(not self._esp_toggle.isChecked())
            return
        if cheat_id == "esp_tp":
            self._on_teleport_selected_dinos()
            return
        if cheat_id == "tp_marker":
            self._on_teleport_to_marker()
            return
        spec = self._specs.get(cheat_id)
        if spec is not None and spec.sub_cheats:
            all_active = all(sub.id in self._active_cheats for sub in spec.sub_cheats)
            self._on_toggle_cheat(cheat_id, not all_active)
            return
        currently_active = cheat_id in self._active_cheats
        self._on_toggle_cheat(cheat_id, not currently_active)

    def _on_toggle_esp(self, enable: bool) -> None:
        if enable and (self._proc is None or not self._proc.is_alive()):
            self._esp_toggle.setCheckedSilent(False)
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return

        self._esp_toggle.setCheckedSilent(enable)
        self._esp_card.setProperty("active", enable)
        self._esp_card.style().unpolish(self._esp_card)
        self._esp_card.style().polish(self._esp_card)

        if enable:
            self._esp_overlay.start()
            self._sound.play_enable()
            self._set_status("Dino-ESP 3D-Overlay aktiviert (Fenster/Borderless).")
        else:
            self._esp_overlay.stop()
            self._sound.play_disable()
            self._set_status("Dino-ESP 3D-Overlay deaktiviert.")

    def _set_all_species_checked(self, checked: bool) -> None:
        for chk in self._esp_species_checks.values():
            chk.blockSignals(True)
            chk.setChecked(checked)
            chk.blockSignals(False)
        self._on_esp_options_changed()

    def _on_esp_options_changed(self) -> None:
        self._esp_max_distance = float(self._esp_dist_spin.value())
        self._esp_show_outlines = self._esp_outlines_chk.isChecked()
        self._esp_outline_thickness = int(self._esp_outline_thick_spin.value())
        self._esp_outline_thick_spin.setEnabled(self._esp_show_outlines)
        self._esp_show_boxes = self._esp_boxes_chk.isChecked()
        self._esp_show_labels = self._esp_labels_chk.isChecked()
        self._esp_only_focused = self._esp_focus_chk.isChecked()
        self._esp_hide_dead = self._esp_hide_dead_chk.isChecked()
        self._esp_only_special = self._esp_special_btn.isChecked()
        self._esp_show_chests = self._esp_chests_chk.isChecked()
        self._esp_show_chest_contents = self._esp_chest_contents_chk.isChecked()
        self._esp_chest_contents_chk.setEnabled(self._esp_show_chests)
        self._esp_species_filters = {
            sp_key for sp_key, chk in self._esp_species_checks.items() if chk.isChecked()
        }
        self._esp_overlay.set_options(
            max_distance=self._esp_max_distance,
            show_boxes=self._esp_show_boxes,
            show_labels=self._esp_show_labels,
            show_outlines=self._esp_show_outlines,
            outline_thickness=self._esp_outline_thickness,
            only_when_focused=self._esp_only_focused,
            hide_dead=self._esp_hide_dead,
            only_special=self._esp_only_special,
            show_chests=self._esp_show_chests,
            show_chest_contents=self._esp_show_chest_contents,
            species_filters=self._esp_species_filters,
        )
        self._save_config()

    def _sync_live_player_stats(self, silent: bool = False) -> None:
        if self._proc is None or not self._proc.is_alive():
            if not silent:
                self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return
        stats = read_live_player_stats(self._proc)
        if stats is None:
            if not silent:
                self._set_status("Live-Spielerwerte noch nicht im RAM (im Spiel spawnen).", is_error=True)
            return
        for w in (
            self._ls_tokens,
            self._ls_health,
            self._ls_rocks,
            self._ls_level,
            self._ls_survival,
        ):
            w.blockSignals(True)
        self._ls_tokens.setValue(max(0, stats.tokens))
        self._ls_health.setValue(max(1.0, stats.health))
        self._ls_rocks.setValue(max(0, stats.rocks))
        self._ls_level.setValue(max(1, stats.level))
        self._ls_survival.setValue(max(1.0, min(20.0, stats.survival_bonus)))
        for w in (
            self._ls_tokens,
            self._ls_health,
            self._ls_rocks,
            self._ls_level,
            self._ls_survival,
        ):
            w.blockSignals(False)
        if not silent:
            self._set_status(
                f"Live-Werte geladen: {stats.tokens} Tokens | {stats.health:.0f} HP | {stats.rocks} Steine | Lv.{stats.level}"
            )

    def _apply_live_stat(self, key: str, value) -> None:
        if self._proc is None or not self._proc.is_alive():
            return
        try:
            if key == "tokens":
                write_live_tokens(self._proc, int(value))
            elif key == "health":
                write_live_health(self._proc, float(value))
            elif key == "rocks":
                write_live_rocks(self._proc, int(value))
            elif key == "level":
                write_live_level(self._proc, int(value))
            elif key == "survival":
                write_live_survival_bonus(self._proc, float(value))
        except Exception as exc:
            self._set_status(f"Live-Wert '{key}' konnte nicht geschrieben werden: {exc}", is_error=True)

    def _sync_live_world_env(self, silent: bool = False) -> None:
        if self._proc is None or not self._proc.is_alive():
            if not silent:
                self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return
        env = read_live_world_env(self._proc)
        if env is None:
            if not silent:
                self._set_status("Welt-/Wetterdaten konnten nicht gelesen werden.", is_error=True)
            return
        self._live_time_spin.blockSignals(True)
        self._live_time_slider.blockSignals(True)
        self._live_time_spin.setValue(min(23.99, env.time_of_day))
        self._live_time_slider.setValue(int(round(min(23.99, env.time_of_day) * 100)))
        self._live_time_spin.blockSignals(False)
        self._live_time_slider.blockSignals(False)

        self._live_time_freeze_chk.blockSignals(True)
        self._live_time_freeze_chk.setChecked(env.time_scale <= 0.001)
        self._live_time_freeze_chk.blockSignals(False)

        sev = min(2.0, max(0.0, env.weather_severity))
        self._live_weather_spin.blockSignals(True)
        self._live_weather_slider.blockSignals(True)
        self._live_weather_spin.setValue(sev)
        self._live_weather_slider.setValue(int(round(sev * 100)))
        self._live_weather_spin.blockSignals(False)
        self._live_weather_slider.blockSignals(False)

        if not silent:
            self._set_status(
                f"Live gelesen: Tageszeit {env.time_of_day:.2f} Uhr, Wetterstärke {env.weather_severity:.2f}."
            )

    def _apply_live_time(self, hours: float) -> None:
        if self._proc is None or not self._proc.is_alive():
            return
        try:
            set_live_time_of_day(self._proc, hours)
            self._set_status(f"Tageszeit auf {hours:.2f} Uhr gesetzt.")
        except MemoryError as exc:
            self._set_status(str(exc), is_error=True)

    def _on_toggle_time_freeze(self, frozen: bool) -> None:
        if self._proc is None or not self._proc.is_alive():
            return
        try:
            set_live_time_frozen(self._proc, frozen)
            self._set_status("Tageszeit eingefroren." if frozen else "Tageszeit läuft wieder normal.")
        except MemoryError as exc:
            self._set_status(str(exc), is_error=True)

    def _apply_live_weather(self, severity: float) -> None:
        if self._proc is None or not self._proc.is_alive():
            return
        try:
            set_live_weather_severity(self._proc, severity)
            self._set_status(f"Wetterstärke auf {severity:.2f} gesetzt.")
        except MemoryError as exc:
            self._set_status(str(exc), is_error=True)

    def _on_teleport_to_marker(self) -> None:
        if self._proc is None or not self._proc.is_alive():
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return
        try:
            tx, ty, tz = teleport_player_to_marker(self._proc)
            self._sound.play_enable()
            self._set_status(
                f"Zum Karten-Marker teleportiert ({tx:.0f}, {ty:.0f}, {tz:.0f})."
            )
        except MemoryError as exc:
            self._sound.play_error()
            self._set_status(str(exc), is_error=True)

    def _on_reveal_full_map(self) -> None:
        if self._proc is None or not self._proc.is_alive():
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return
        try:
            newly_revealed = reveal_full_map(self._proc)
            self._sound.play_enable()
            if newly_revealed > 0:
                self._set_status(
                    f"Karte komplett aufgedeckt (+{newly_revealed} neue Felder, 100 %)."
                )
            else:
                self._set_status("Karte ist bereits zu 100 % aufgedeckt.")
        except MemoryError as exc:
            self._sound.play_error()
            self._set_status(str(exc), is_error=True)

    def _on_open_skin_picker(self) -> None:
        default_sp = next(iter(self._esp_species_filters), None) if len(self._esp_species_filters) == 1 else None
        dlg = DinoSkinPickerDialog(
            species_key=default_sp,
            lock_species=False,
            title="Dinosaurier-Skin mit 3D-Vorschau wählen",
            parent=self,
        )
        if dlg.exec() != DinoSkinPickerDialog.DialogCode.Accepted or dlg.selected_skin is None:
            return
        skin = dlg.selected_skin
        g_sym = "♂" if skin.gender == 0 else "♀"

        if self._proc is not None and self._proc.is_alive():
            try:
                count = convert_dinos_to_special(
                    self._proc,
                    species_filters={skin.species_key},
                    max_distance=self._esp_max_distance,
                    target_variation=skin.variation,
                    target_gender=skin.gender,
                )
                self._sound.play_enable()
                if count > 0:
                    self._set_status(
                        f"🎨 {count}× {skin.species_name} auf '{skin.title}' (Var {skin.variation} · {g_sym}) gesetzt."
                    )
                else:
                    self._set_status(
                        f"Keine {skin.species_name} im Bereich gefunden (Skin '{skin.title}' gewählt)."
                    )
            except Exception as exc:
                self._sound.play_error()
                self._set_status(f"Skin-Umwandlung fehlgeschlagen: {exc}", is_error=True)
        else:
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)

    def _on_convert_selected_dinos_to_special(self) -> None:
        if self._proc is None or not self._proc.is_alive():
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return
        if not self._esp_species_filters:
            self._sound.play_error()
            self._set_status("Keine Dino-Art ausgewählt.", is_error=True)
            return
        try:
            count = convert_dinos_to_special(
                self._proc,
                species_filters=self._esp_species_filters,
                max_distance=self._esp_max_distance,
            )
            self._sound.play_enable()
            if count > 0:
                self._set_status(
                    f"★ {count} Dino(s) auf Spezial-Variante (0/2) gesetzt (ungeladene Dinos erhalten automatisch den Skin)."
                )
            else:
                self._set_status("Keine passenden Dinos der ausgewählten Arten im Bereich gefunden.")
        except Exception as exc:
            self._sound.play_error()
            self._set_status(f"Spezial-Umwandlung fehlgeschlagen: {exc}", is_error=True)

    def _on_teleport_selected_dinos(self) -> None:
        if self._proc is None or not self._proc.is_alive():
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return
        if not self._esp_species_filters:
            self._sound.play_error()
            self._set_status("Keine Dino-Art ausgewählt.", is_error=True)
            return
        try:
            count = teleport_dinos_to_player(
                self._proc,
                species_filters=self._esp_species_filters,
                max_distance=self._esp_max_distance,
                include_dead=False,
                only_special=self._esp_only_special,
            )
            self._sound.play_enable()
            sp_txt = " Spezial-" if self._esp_only_special else " ausgewählte(r) "
            self._set_status(f"{count}{sp_txt}Dino(s) vor dich teleportiert.")
        except Exception as exc:
            self._sound.play_error()
            self._set_status(f"Dino-Teleport fehlgeschlagen: {exc}", is_error=True)

    def _sync_parent_group_visual(self, parent_id: str) -> None:
        parent_spec = self._specs[parent_id]
        card = self._cards[parent_id]
        sub_ids = [s.id for s in parent_spec.sub_cheats]
        all_on = all(sid in self._active_cheats for sid in sub_ids)
        any_on = any(sid in self._active_cheats for sid in sub_ids)
        card.set_card_highlight(toggle_checked=all_on, border_active=any_on)

    def _on_toggle_cheat(self, cheat_id: str, enable: bool) -> None:
        spec = self._specs[cheat_id]

        # Parent group cheat (e.g. Friedliche Dinos & Stealth): toggle all sub-cheats together
        if spec.sub_cheats:
            card = self._cards[cheat_id]
            if self._proc is None or not self._proc.is_alive():
                card.set_card_highlight(False, False)
                for sub in spec.sub_cheats:
                    card.set_sub_active_visual(sub.id, False)
                self._sound.play_error()
                self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
                return

            errors: list[str] = []
            for sub in spec.sub_cheats:
                if enable:
                    if sub.id not in self._active_cheats:
                        try:
                            state = sub.enable_fn(self._proc, self._param_values.get(sub.id, {}))
                            self._active_cheats[sub.id] = state
                            card.set_sub_active_visual(sub.id, True)
                        except Exception as exc:
                            card.set_sub_active_visual(sub.id, False)
                            errors.append(f"{sub.name}: {exc}")
                else:
                    state = self._active_cheats.pop(sub.id, None)
                    if state is not None:
                        try:
                            disable_cheat(self._proc, state)
                        except Exception as exc:
                            errors.append(f"{sub.name}: {exc}")
                    card.set_sub_active_visual(sub.id, False)

            self._sync_parent_group_visual(cheat_id)
            if errors:
                self._sound.play_error()
                self._set_status(f"Fehler bei {spec.name}: {'; '.join(errors)}", is_error=True)
            elif enable:
                self._sound.play_enable()
                self._set_status(f"{spec.name} (alle Optionen) aktiviert.")
            else:
                self._sound.play_disable()
                self._set_status(f"{spec.name} (alle Optionen) deaktiviert.")
            return

        # Individual sub-cheat inside an expandable parent card
        parent_id = self._sub_to_parent.get(cheat_id)
        if parent_id is not None:
            card = self._cards[parent_id]
            if self._proc is None or not self._proc.is_alive():
                card.set_sub_active_visual(cheat_id, False)
                self._sync_parent_group_visual(parent_id)
                self._sound.play_error()
                self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
                return

            if enable:
                if cheat_id in self._active_cheats:
                    return
                try:
                    state = spec.enable_fn(self._proc, self._param_values.get(cheat_id, {}))
                    self._active_cheats[cheat_id] = state
                    card.set_sub_active_visual(cheat_id, True)
                    self._sync_parent_group_visual(parent_id)
                    self._sound.play_enable()
                    self._set_status(f"{spec.name} aktiviert.")
                except Exception as exc:
                    card.set_sub_active_visual(cheat_id, False)
                    self._sync_parent_group_visual(parent_id)
                    self._sound.play_error()
                    self._set_status(f"Fehler bei {spec.name}: {exc}", is_error=True)
            else:
                state = self._active_cheats.pop(cheat_id, None)
                if state is not None:
                    try:
                        disable_cheat(self._proc, state)
                    except Exception as exc:
                        card.set_sub_active_visual(cheat_id, False)
                        self._sync_parent_group_visual(parent_id)
                        self._sound.play_error()
                        self._set_status(f"Fehler beim Deaktivieren ({spec.name}): {exc}", is_error=True)
                        return
                card.set_sub_active_visual(cheat_id, False)
                self._sync_parent_group_visual(parent_id)
                self._sound.play_disable()
                self._set_status(f"{spec.name} deaktiviert.")
            return

        card = self._cards[cheat_id]

        if self._proc is None or not self._proc.is_alive():
            card.set_active_visual(False)
            self._sound.play_error()
            self._set_status("Spiel nicht verbunden (thehunterprimal.exe).", is_error=True)
            return

        if enable:
            if cheat_id in self._active_cheats:
                return
            try:
                state = spec.enable_fn(self._proc, self._param_values[cheat_id])
                self._active_cheats[cheat_id] = state
                card.set_active_visual(True)
                self._sound.play_enable()
                self._set_status(f"{spec.name} aktiviert.")
            except Exception as exc:
                card.set_active_visual(False)
                self._sound.play_error()
                self._set_status(f"Fehler bei {spec.name}: {exc}", is_error=True)
        else:
            state = self._active_cheats.pop(cheat_id, None)
            if state is None:
                card.set_active_visual(False)
                return
            try:
                disable_cheat(self._proc, state)
                card.set_active_visual(False)
                self._sound.play_disable()
                self._set_status(f"{spec.name} deaktiviert.")
            except Exception as exc:
                card.set_active_visual(False)
                self._sound.play_error()
                self._set_status(f"Fehler beim Deaktivieren ({spec.name}): {exc}", is_error=True)

    def _on_param_changed(self, cheat_id: str, param_key: str, value: float) -> None:
        self._param_values[cheat_id][param_key] = value
        self._save_config()

        state = self._active_cheats.get(cheat_id)
        if state and self._proc is not None and self._proc.is_alive():
            addr = state.param_addrs.get(param_key)
            if addr is not None:
                try:
                    self._proc.write_float(addr, value)
                    self._set_status(f"{self._specs[cheat_id].name}: {param_key} = {value:.2f}")
                except Exception as exc:
                    self._set_status(f"Live-Update fehlgeschlagen: {exc}", is_error=True)

    def _set_hotkey_visual(self, cid: str, listening: bool, hk: str) -> None:
        special_btns = {
            "esp_3d": self._esp_hotkey_btn,
            "esp_tp": self._esp_tp_hotkey_btn,
            "tp_marker": self._tp_marker_hotkey_btn,
        }
        if cid in special_btns:
            btn = special_btns[cid]
            btn.setProperty("listening", listening)
            btn.setText("Taste..." if listening else (hk or "-"))
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        elif cid in self._cards:
            self._cards[cid].set_hotkey_listening(listening, hk)

    def _start_hotkey_capture(self, cheat_id: str) -> None:
        if self._listening_cheat_id is not None:
            prev = self._listening_cheat_id
            self._set_hotkey_visual(prev, False, self._hotkeys[prev])
        self._listening_cheat_id = cheat_id
        self._set_hotkey_visual(cheat_id, True, self._hotkeys[cheat_id])
        self._set_status("Neue Hotkey-Taste drücken (Esc = Abbrechen, Backspace = Löschen)...")
        self.setFocus()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self._listening_cheat_id is None:
            super().keyPressEvent(event)
            return

        cid = self._listening_cheat_id
        key = event.key()

        if key == Qt.Key.Key_Escape:
            self._listening_cheat_id = None
            self._set_hotkey_visual(cid, False, self._hotkeys[cid])
            self._set_status("Hotkey-Änderung abgebrochen.")
            return

        if key == Qt.Key.Key_Backspace:
            self._hotkeys[cid] = "-"
            self._listening_cheat_id = None
            self._set_hotkey_visual(cid, False, "-")
            if self._hotkey_mgr is not None:
                self._hotkey_mgr.set_bindings(self._hotkeys)
            self._save_config()
            name = {
                "esp_3d": "Dino-ESP 3D",
                "esp_tp": "Dino-Teleport",
                "tp_marker": "Karten-Teleport",
            }.get(cid, self._specs[cid].name if cid in self._specs else cid)
            self._set_status(f"Hotkey für {name} entfernt.")
            return

        is_keypad = bool(event.modifiers() & Qt.KeyboardModifier.KeypadModifier)
        formatted = format_qt_key_event(key, event.modifiers(), is_keypad=is_keypad)
        if formatted is None:
            return

        for other_id, other_hk in self._hotkeys.items():
            if other_id != cid and other_hk == formatted:
                self._hotkeys[other_id] = "-"
                self._set_hotkey_visual(other_id, False, "-")

        self._hotkeys[cid] = formatted
        self._listening_cheat_id = None
        self._set_hotkey_visual(cid, False, formatted)
        if self._hotkey_mgr is not None:
            self._hotkey_mgr.set_bindings(self._hotkeys)
        self._save_config()
        name = {
            "esp_3d": "Dino-ESP 3D",
            "esp_tp": "Dino-Teleport",
            "tp_marker": "Karten-Teleport",
        }.get(cid, self._specs[cid].name if cid in self._specs else cid)
        self._set_status(f"Hotkey für {name}: {formatted}")

    def _disable_all_cheats(self) -> None:
        if self._esp_toggle.isChecked():
            self._on_toggle_esp(False)
        if not self._active_cheats:
            return
        for cid in list(self._active_cheats.keys()):
            state = self._active_cheats.pop(cid)
            if self._proc is not None and self._proc.is_alive():
                try:
                    disable_cheat(self._proc, state)
                except Exception:
                    pass
            if cid in self._cards:
                self._cards[cid].set_active_visual(False)
            elif cid in self._sub_to_parent:
                pid = self._sub_to_parent[cid]
                self._cards[pid].set_sub_active_visual(cid, False)
                self._sync_parent_group_visual(pid)
        self._sound.play_disable()
        self._set_status("Alle Cheats deaktiviert.")

    def shutdown(self) -> None:
        self._poll_timer.stop()
        self._esp_overlay.stop()
        self._disable_all_cheats()
        if self._hotkey_mgr is not None:
            self._hotkey_mgr.stop()
            self._hotkey_mgr = None
        if self._proc is not None:
            self._proc.close()
            self._proc = None
