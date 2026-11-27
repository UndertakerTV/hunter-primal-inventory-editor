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
    QFrame,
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

TARGET_EXE = "thehunterprimal.exe"

CHEATS_STYLESHEET = """
QWidget#cheatsRoot {
    background-color: #12151A;
    color: #E5E7EB;
    font-family: "Segoe UI", sans-serif;
}
QScrollArea#cheatsScroll {
    border: none;
    background-color: transparent;
}
QWidget#cheatsScrollContent {
    background-color: transparent;
}
QFrame#cheatsHeaderBar {
    background-color: #181C22;
    border: 1px solid #252A33;
    border-radius: 8px;
}
QFrame#cheatCard {
    background-color: #181C22;
    border: 1px solid #252A33;
    border-radius: 8px;
}
QFrame#cheatCard[active="true"] {
    border: 1px solid #10B981;
    background-color: #131F20;
}
QLabel#cheatsTitle {
    font-size: 16px;
    font-weight: 700;
    color: #ECEFF4;
}
QLabel#cheatsSubtitle {
    font-size: 11px;
    color: #9AA0A6;
}
QLabel#cheatName {
    font-size: 13px;
    font-weight: 600;
    color: #F3F4F6;
}
QLabel#cheatDesc {
    font-size: 11px;
    color: #9CA3AF;
}
QLabel#sectionHeader {
    font-size: 11px;
    font-weight: 700;
    color: #5DADE2;
    letter-spacing: 0.8px;
    padding: 8px 2px 2px 2px;
}
QLabel#paramLabel {
    font-size: 11px;
    color: #CBD5E1;
}
QPushButton#hotkeyBtn {
    background-color: #1F242C;
    color: #D1D5DB;
    border: 1px solid #353E4E;
    border-radius: 5px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
    min-width: 74px;
}
QPushButton#hotkeyBtn:hover {
    background-color: #28303D;
    border-color: #5DADE2;
}
QPushButton#hotkeyBtn[listening="true"] {
    background-color: #1E3A5F;
    color: #93C5FD;
    border-color: #3B82F6;
}
QPushButton#cheatsActionBtn {
    background-color: #1F242C;
    color: #E5E7EB;
    border: 1px solid #353E4E;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#cheatsActionBtn:hover {
    background-color: #28303D;
    border-color: #4C566A;
}
QPushButton#cheatsDangerBtn {
    background-color: #2D1B1B;
    color: #FCA5A5;
    border: 1px solid #5B232B;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#cheatsDangerBtn:hover {
    background-color: #3D2222;
    border-color: #EF4444;
}
QSlider::groove:horizontal {
    height: 6px;
    background: #232A3B;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: #10B981;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #F9FAFB;
    border: 2px solid #10B981;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 8px;
}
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
        self.setFixedSize(46, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._thumb_pos = 3.0
        self._anim = QPropertyAnimation(self, b"thumb_pos", self)
        self._anim.setDuration(140)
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
        self._anim.setEndValue(25.0 if checked else 3.0)
        self._anim.start()

    def setCheckedSilent(self, checked: bool) -> None:
        self.blockSignals(True)
        self.setChecked(checked)
        self._thumb_pos = 25.0 if checked else 3.0
        self.blockSignals(False)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_color = QColor("#10B981") if self.isChecked() else QColor("#2D3446")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track_color)
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 12, 12)

        p.setBrush(QColor("#F9FAFB"))
        p.drawEllipse(QRectF(self._thumb_pos, 3, 18, 18))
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
        self.setObjectName("cheatCard")
        self.setProperty("active", False)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(8)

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
        text_col.addWidget(name_lbl)
        text_col.addWidget(desc_lbl)
        top_row.addLayout(text_col, stretch=1)

        self.hotkey_btn = QPushButton(hotkey or "-")
        self.hotkey_btn.setObjectName("hotkeyBtn")
        self.hotkey_btn.setProperty("listening", False)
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
        row.setContentsMargins(56, 0, 0, 0)
        row.setSpacing(8)

        lbl = QLabel(p.label)
        lbl.setObjectName("paramLabel")
        lbl.setFixedWidth(96)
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
        main_layout.setContentsMargins(16, 14, 16, 14)
        main_layout.setSpacing(10)

        # Header Bar
        header = QFrame()
        header.setObjectName("cheatsHeaderBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 10, 14, 10)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_lbl = QLabel("theHunter: Primal — Live-Cheats (AOB-Trainer)")
        title_lbl.setObjectName("cheatsTitle")
        sub_lbl = QLabel("x86 Code-Caves & Live-Parameter für thehunterprimal.exe")
        sub_lbl.setObjectName("cheatsSubtitle")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        header_layout.addLayout(title_col, stretch=1)

        self._proc_badge = QLabel("● Warte auf Spiel...")
        self._proc_badge.setStyleSheet(
            "background-color: #1F2430; color: #FBBF24; border: 1px solid #374151; "
            "border-radius: 12px; padding: 5px 12px; font-size: 12px; font-weight: 600;"
        )
        header_layout.addWidget(self._proc_badge)

        main_layout.addWidget(header)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self._sound_btn = QPushButton("Sound: An" if self._sound_enabled else "Sound: Aus")
        self._sound_btn.setObjectName("cheatsActionBtn")
        self._sound_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._sound_btn.clicked.connect(self._toggle_sound)
        toolbar.addWidget(self._sound_btn)

        toolbar.addStretch(1)

        disable_all_btn = QPushButton("Alle deaktivieren")
        disable_all_btn.setObjectName("cheatsDangerBtn")
        disable_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        disable_all_btn.clicked.connect(self._disable_all_cheats)
        toolbar.addWidget(disable_all_btn)

        main_layout.addLayout(toolbar)

        # Scrollable Cheat List
        scroll = QScrollArea()
        scroll.setObjectName("cheatsScroll")
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_content.setObjectName("cheatsScrollContent")
        cards_layout = QVBoxLayout(scroll_content)
        cards_layout.setContentsMargins(0, 0, 4, 0)
        cards_layout.setSpacing(8)

        # Dino-ESP 3D Overlay Section
        esp_sec = QLabel("DINO-ESP (3D-OVERLAY)")
        esp_sec.setObjectName("sectionHeader")
        cards_layout.addWidget(esp_sec)

        self._esp_card = QFrame()
        self._esp_card.setObjectName("cheatCard")
        self._esp_card.setProperty("active", False)
        esp_root = QVBoxLayout(self._esp_card)
        esp_root.setContentsMargins(14, 10, 14, 10)
        esp_root.setSpacing(8)

        esp_top = QHBoxLayout()
        esp_top.setSpacing(10)

        self._esp_toggle = ToggleSwitch()
        self._esp_toggle.toggled.connect(self._on_toggle_esp)
        esp_top.addWidget(self._esp_toggle)

        esp_txt = QVBoxLayout()
        esp_txt.setSpacing(1)
        esp_name = QLabel("Dino-ESP 3D-Overlay (Fenster / Borderless)")
        esp_name.setObjectName("cheatName")
        esp_desc = QLabel(
            "Zeigt alle gespawnten Dinos (T-Rex, Raptor, Triceratops, Quetzalcoatlus) inkl. Entfernung direkt im Spiel an."
        )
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
        esp_dist_row.setContentsMargins(56, 0, 0, 0)
        esp_dist_row.setSpacing(8)
        dist_lbl = QLabel("Max. Distanz")
        dist_lbl.setObjectName("paramLabel")
        dist_lbl.setFixedWidth(96)
        esp_dist_row.addWidget(dist_lbl)

        self._esp_dist_slider = NoWheelSlider(Qt.Orientation.Horizontal)
        self._esp_dist_slider.setRange(0, 2000)
        self._esp_dist_slider.setSingleStep(50)
        self._esp_dist_slider.setValue(int(self._esp_max_distance))
        esp_dist_row.addWidget(self._esp_dist_slider, stretch=1)

        self._esp_dist_spin = NoWheelDoubleSpinBox()
        self._esp_dist_spin.setRange(0.0, 2000.0)
        self._esp_dist_spin.setSingleStep(50.0)
        self._esp_dist_spin.setDecimals(0)
        self._esp_dist_spin.setSuffix(" m")
        self._esp_dist_spin.setSpecialValueText("Alle")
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

        esp_opts_row = QHBoxLayout()
        esp_opts_row.setContentsMargins(56, 0, 0, 0)
        esp_opts_row.setSpacing(14)
        self._esp_outlines_chk = QCheckBox("Ingame-Outlines (Silhouetten)")
        self._esp_outlines_chk.setChecked(self._esp_show_outlines)
        self._esp_outlines_chk.setStyleSheet("color: #34D399; font-size: 11px; font-weight: 600;")
        self._esp_outlines_chk.setToolTip(
            "Nutzt die native Fernglas-Spotting-Silhouette der Engine, farblich nach Dino-Art (Gold für Spezial-Dinos)."
        )
        self._esp_outlines_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row.addWidget(self._esp_outlines_chk)

        self._esp_outline_thick_spin = QSpinBox()
        self._esp_outline_thick_spin.setRange(1, 20)
        self._esp_outline_thick_spin.setValue(self._esp_outline_thickness)
        self._esp_outline_thick_spin.setSuffix(" px")
        self._esp_outline_thick_spin.setEnabled(self._esp_show_outlines)
        self._esp_outline_thick_spin.setFixedWidth(78)
        self._esp_outline_thick_spin.setToolTip("Dicke der nativen Ingame-Outlines (1 = hauchdünn, 2–3 = scharf).")
        self._esp_outline_thick_spin.valueChanged.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row.addWidget(self._esp_outline_thick_spin)

        self._esp_boxes_chk = QCheckBox("3D-Boxen anzeigen")
        self._esp_boxes_chk.setChecked(self._esp_show_boxes)
        self._esp_boxes_chk.setStyleSheet("color: #CBD5E1; font-size: 11px;")
        self._esp_boxes_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row.addWidget(self._esp_boxes_chk)

        self._esp_labels_chk = QCheckBox("Nametags anzeigen")
        self._esp_labels_chk.setChecked(self._esp_show_labels)
        self._esp_labels_chk.setStyleSheet("color: #CBD5E1; font-size: 11px;")
        self._esp_labels_chk.setToolTip("Blendet Name und Distanz-Etiketten über Dinos ein oder aus.")
        self._esp_labels_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row.addWidget(self._esp_labels_chk)

        self._esp_focus_chk = QCheckBox("Nur wenn Spiel im Fokus")
        self._esp_focus_chk.setChecked(self._esp_only_focused)
        self._esp_focus_chk.setStyleSheet("color: #CBD5E1; font-size: 11px;")
        self._esp_focus_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row.addWidget(self._esp_focus_chk)

        self._esp_hide_dead_chk = QCheckBox("Tote Dinos ausblenden")
        self._esp_hide_dead_chk.setChecked(self._esp_hide_dead)
        self._esp_hide_dead_chk.setStyleSheet("color: #CBD5E1; font-size: 11px;")
        self._esp_hide_dead_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_opts_row.addWidget(self._esp_hide_dead_chk)

        esp_opts_row.addStretch(1)
        esp_root.addLayout(esp_opts_row)

        esp_chests_row = QHBoxLayout()
        esp_chests_row.setContentsMargins(56, 0, 0, 0)
        esp_chests_row.setSpacing(14)
        self._esp_chests_chk = QCheckBox("Kisten anzeigen")
        self._esp_chests_chk.setChecked(self._esp_show_chests)
        self._esp_chests_chk.setStyleSheet("color: #22D3EE; font-size: 11px; font-weight: 600;")
        self._esp_chests_chk.setToolTip(
            "Zeigt alle gespawnten, noch nicht geleerten Ausrüstungs-Kisten im 3D-ESP an."
        )
        self._esp_chests_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_chests_row.addWidget(self._esp_chests_chk)

        self._esp_chest_contents_chk = QCheckBox("Kisten-Inhalt anzeigen")
        self._esp_chest_contents_chk.setChecked(self._esp_show_chest_contents)
        self._esp_chest_contents_chk.setEnabled(self._esp_show_chests)
        self._esp_chest_contents_chk.setStyleSheet("color: #A5F3FC; font-size: 11px;")
        self._esp_chest_contents_chk.setToolTip(
            "Listet alle Items und Stückzahlen direkt über jeder angezeigten Kiste auf."
        )
        self._esp_chest_contents_chk.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_chests_row.addWidget(self._esp_chest_contents_chk)

        esp_chests_row.addStretch(1)
        esp_root.addLayout(esp_chests_row)

        esp_filter_row = QHBoxLayout()
        esp_filter_row.setContentsMargins(56, 0, 0, 0)
        esp_filter_row.setSpacing(10)
        filter_lbl = QLabel("Dino-Arten:")
        filter_lbl.setObjectName("paramLabel")
        filter_lbl.setFixedWidth(72)
        esp_filter_row.addWidget(filter_lbl)

        self._esp_species_checks: dict[str, QCheckBox] = {}
        for sp_key, meta in SPECIES_META.items():
            disp_name, col_hex = meta[0], meta[1]
            chk = QCheckBox(disp_name)
            chk.setChecked(sp_key in self._esp_species_filters)
            chk.setStyleSheet(f"color: {col_hex}; font-size: 11px; font-weight: 600;")
            chk.toggled.connect(lambda _: self._on_esp_options_changed())
            self._esp_species_checks[sp_key] = chk
            esp_filter_row.addWidget(chk)

        btn_all_sp = QPushButton("Alle")
        btn_all_sp.setObjectName("cheatsActionBtn")
        btn_all_sp.setStyleSheet("padding: 2px 8px; font-size: 10px;")
        btn_all_sp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_all_sp.clicked.connect(lambda: self._set_all_species_checked(True))
        esp_filter_row.addWidget(btn_all_sp)

        btn_none_sp = QPushButton("Keine")
        btn_none_sp.setObjectName("cheatsActionBtn")
        btn_none_sp.setStyleSheet("padding: 2px 8px; font-size: 10px;")
        btn_none_sp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_none_sp.clicked.connect(lambda: self._set_all_species_checked(False))
        esp_filter_row.addWidget(btn_none_sp)

        self._esp_special_btn = QPushButton("★ Nur Spezial")
        self._esp_special_btn.setCheckable(True)
        self._esp_special_btn.setChecked(self._esp_only_special)
        self._esp_special_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_special_btn.setToolTip(
            "Zeigt im ESP und beim Teleportieren nur seltene / Spezial-Varianten der ausgewählten Dino-Arten."
        )
        self._esp_special_btn.setStyleSheet(
            "QPushButton { background-color: #1F242C; color: #F59E0B; border: 1px solid #5B4318; "
            "border-radius: 5px; padding: 2px 9px; font-size: 10px; font-weight: 700; }"
            "QPushButton:hover { background-color: #2A251A; border-color: #F59E0B; }"
            "QPushButton:checked { background-color: #F59E0B; color: #111827; border: 1px solid #FDE68A; }"
        )
        self._esp_special_btn.toggled.connect(lambda _: self._on_esp_options_changed())
        esp_filter_row.addWidget(self._esp_special_btn)

        esp_filter_row.addStretch(1)
        esp_root.addLayout(esp_filter_row)

        esp_tp_row = QHBoxLayout()
        esp_tp_row.setContentsMargins(56, 2, 0, 0)
        esp_tp_row.setSpacing(8)
        self._esp_tp_btn = QPushButton("Ausgewählte Dinos zu mir teleportieren")
        self._esp_tp_btn.setObjectName("cheatsActionBtn")
        self._esp_tp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_tp_btn.setToolTip(
            "Teleportiert alle aktuell im ESP ausgewählten (lebenden) Dinos 20 m vor dich."
        )
        self._esp_tp_btn.clicked.connect(self._on_teleport_selected_dinos)
        esp_tp_row.addWidget(self._esp_tp_btn)

        self._esp_tp_hotkey_btn = QPushButton(self._hotkeys.get("esp_tp", "Ctrl+F12"))
        self._esp_tp_hotkey_btn.setObjectName("hotkeyBtn")
        self._esp_tp_hotkey_btn.setProperty("listening", False)
        self._esp_tp_hotkey_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_tp_hotkey_btn.setToolTip("Klicken, um Teleport-Hotkey zu ändern")
        self._esp_tp_hotkey_btn.clicked.connect(lambda: self._start_hotkey_capture("esp_tp"))
        esp_tp_row.addWidget(self._esp_tp_hotkey_btn)

        self._esp_skin_picker_btn = QPushButton("🎨 Skin-Vorschau…")
        self._esp_skin_picker_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_skin_picker_btn.setToolTip(
            "Öffnet die 3D-Vorschau aller Dino-Varianten. Ein Klick setzt Variante & Geschlecht (♂/♀) automatisch."
        )
        self._esp_skin_picker_btn.setStyleSheet(
            "QPushButton { background-color: #1B283B; color: #7DD3FC; border: 1px solid #38BDF8; "
            "border-radius: 6px; padding: 6px 12px; font-size: 12px; font-weight: 600; }"
            "QPushButton:hover { background-color: #243854; border-color: #7DD3FC; }"
        )
        self._esp_skin_picker_btn.clicked.connect(self._on_open_skin_picker)
        esp_tp_row.addWidget(self._esp_skin_picker_btn)

        self._esp_make_special_btn = QPushButton("★ Ausgewählte zu Spezial machen")
        self._esp_make_special_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._esp_make_special_btn.setToolTip(
            "Wandelt alle ausgewählten normalen (lebenden) Dinos in seltene Spezial-Varianten (0/2) um. "
            "Bei noch ungeladenen Dinos (>200m) lädt das Spiel beim Annähern/Teleportieren automatisch den seltenen Skin."
        )
        self._esp_make_special_btn.setStyleSheet(
            "QPushButton { background-color: #2A2315; color: #FBBF24; border: 1px solid #855A18; "
            "border-radius: 6px; padding: 6px 12px; font-size: 12px; font-weight: 600; }"
            "QPushButton:hover { background-color: #3B301B; border-color: #F59E0B; }"
        )
        self._esp_make_special_btn.clicked.connect(self._on_convert_selected_dinos_to_special)
        esp_tp_row.addWidget(self._esp_make_special_btn)

        combo_style = (
            "QComboBox { background-color: #1F242C; color: #E5E7EB; border: 1px solid #353E4E; "
            "border-radius: 5px; padding: 4px 8px; font-size: 11px; }"
            "QComboBox QAbstractItemView { background-color: #181C22; color: #E5E7EB; selection-background-color: #28303D; }"
        )
        self._esp_var_combo = QComboBox()
        self._esp_var_combo.setStyleSheet(combo_style)
        self._esp_var_combo.addItem("Var: Auto (0/2)", None)
        self._esp_var_combo.addItem("Var: 0 (Spezial)", 0)
        self._esp_var_combo.addItem("Var: 2 (Spezial)", 2)
        self._esp_var_combo.addItem("Var: 1 (Normal)", 1)
        self._esp_var_combo.setToolTip("Ziel-Variante für die Umwandlung (+0x141C).")
        esp_tp_row.addWidget(self._esp_var_combo)

        self._esp_gender_combo = QComboBox()
        self._esp_gender_combo.setStyleSheet(combo_style)
        self._esp_gender_combo.addItem("♂/♀: Behalten", None)
        self._esp_gender_combo.addItem("♂ Männlich", 0)
        self._esp_gender_combo.addItem("♀ Weiblich", 1)
        self._esp_gender_combo.setToolTip("Ziel-Geschlecht für die Umwandlung (+0x1234, bestimmt das Skin-Modell mit).")
        esp_tp_row.addWidget(self._esp_gender_combo)

        esp_tp_row.addStretch(1)
        esp_root.addLayout(esp_tp_row)

        cards_layout.addWidget(self._esp_card)

        # Live World & Weather Controls Section
        world_sec = QLabel("WELT & WETTER (LIVE)")
        world_sec.setObjectName("sectionHeader")
        cards_layout.addWidget(world_sec)

        self._world_card = QFrame()
        self._world_card.setObjectName("cheatCard")
        self._world_card.setProperty("active", False)
        world_root = QVBoxLayout(self._world_card)
        world_root.setContentsMargins(14, 10, 14, 10)
        world_root.setSpacing(8)

        world_top = QHBoxLayout()
        world_top.setSpacing(10)
        world_txt = QVBoxLayout()
        world_txt.setSpacing(1)
        world_name = QLabel("Tageszeit & Wetter (Live im Spiel)")
        world_name.setObjectName("cheatName")
        world_desc = QLabel(
            "Ändert Uhrzeit und Wetterstärke (Sonne bis Sturm) direkt im laufenden Spiel."
        )
        world_desc.setObjectName("cheatDesc")
        world_txt.addWidget(world_name)
        world_txt.addWidget(world_desc)
        world_top.addLayout(world_txt, stretch=1)

        self._world_sync_btn = QPushButton("Werte lesen")
        self._world_sync_btn.setObjectName("cheatsActionBtn")
        self._world_sync_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._world_sync_btn.setToolTip("Liest aktuelle Uhrzeit & Wetterstärke aus dem Spiel.")
        self._world_sync_btn.clicked.connect(self._sync_live_world_env)
        world_top.addWidget(self._world_sync_btn)
        world_root.addLayout(world_top)

        # Time of Day row
        tod_row = QHBoxLayout()
        tod_row.setSpacing(8)
        tod_lbl = QLabel("Tageszeit")
        tod_lbl.setObjectName("paramLabel")
        tod_lbl.setFixedWidth(96)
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
        tod_presets.setContentsMargins(104, 0, 0, 0)
        tod_presets.setSpacing(6)
        for label, hrs in (
            ("Morgen 06:00", 6.0),
            ("Mittag 12:00", 12.0),
            ("Abend 18:00", 18.0),
            ("Nacht 00:00", 0.0),
        ):
            btn = QPushButton(label)
            btn.setObjectName("cheatsActionBtn")
            btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, h=hrs: self._live_time_spin.setValue(h))
            tod_presets.addWidget(btn)

        self._live_time_freeze_chk = QCheckBox("Zeit einfrieren")
        self._live_time_freeze_chk.setStyleSheet("color: #CBD5E1; font-size: 11px; margin-left: 8px;")
        self._live_time_freeze_chk.toggled.connect(self._on_toggle_time_freeze)
        tod_presets.addWidget(self._live_time_freeze_chk)
        tod_presets.addStretch(1)
        world_root.addLayout(tod_presets)

        # Weather Severity row
        weather_row = QHBoxLayout()
        weather_row.setSpacing(8)
        weather_lbl = QLabel("Wetterstärke")
        weather_lbl.setObjectName("paramLabel")
        weather_lbl.setFixedWidth(96)
        weather_row.addWidget(weather_lbl)

        self._live_weather_slider = NoWheelSlider(Qt.Orientation.Horizontal)
        self._live_weather_slider.setRange(0, 200)
        self._live_weather_slider.setValue(100)
        weather_row.addWidget(self._live_weather_slider, stretch=1)

        self._live_weather_spin = NoWheelDoubleSpinBox()
        self._live_weather_spin.setRange(0.0, 2.0)
        self._live_weather_spin.setSingleStep(0.1)
        self._live_weather_spin.setDecimals(2)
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
        weather_presets.setContentsMargins(104, 0, 0, 0)
        weather_presets.setSpacing(6)
        for label, sev in (
            ("Klar / Sonnig (0.0)", 0.0),
            ("Leicht (0.5)", 0.5),
            ("Normal (1.0)", 1.0),
            ("Regen (1.5)", 1.5),
            ("Sturm (2.0)", 2.0),
        ):
            btn = QPushButton(label)
            btn.setObjectName("cheatsActionBtn")
            btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, s=sev: self._live_weather_spin.setValue(s))
            weather_presets.addWidget(btn)
        weather_presets.addStretch(1)
        world_root.addLayout(weather_presets)

        # Map Marker Teleport row
        marker_tp_row = QHBoxLayout()
        marker_tp_row.setContentsMargins(0, 4, 0, 0)
        marker_tp_row.setSpacing(8)
        marker_lbl = QLabel("Karten-Teleport")
        marker_lbl.setObjectName("paramLabel")
        marker_lbl.setFixedWidth(96)
        marker_tp_row.addWidget(marker_lbl)

        self._tp_marker_btn = QPushButton("Zum Karten-Marker teleportieren")
        self._tp_marker_btn.setObjectName("cheatsActionBtn")
        self._tp_marker_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tp_marker_btn.setToolTip(
            "Teleportiert dich direkt zu dem Punkt, den du auf der Karte (Tab / HunterMate) markiert hast."
        )
        self._tp_marker_btn.clicked.connect(self._on_teleport_to_marker)
        marker_tp_row.addWidget(self._tp_marker_btn)

        self._tp_marker_hotkey_btn = QPushButton(self._hotkeys.get("tp_marker", "Ctrl+T"))
        self._tp_marker_hotkey_btn.setObjectName("hotkeyBtn")
        self._tp_marker_hotkey_btn.setProperty("listening", False)
        self._tp_marker_hotkey_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tp_marker_hotkey_btn.setToolTip("Klicken, um Karten-Teleport-Hotkey zu ändern")
        self._tp_marker_hotkey_btn.clicked.connect(lambda: self._start_hotkey_capture("tp_marker"))
        marker_tp_row.addWidget(self._tp_marker_hotkey_btn)

        self._reveal_map_btn = QPushButton("Karte komplett aufdecken")
        self._reveal_map_btn.setObjectName("cheatsActionBtn")
        self._reveal_map_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reveal_map_btn.setToolTip(
            "Entfernt den schwarzen Fog-of-War-Schleier komplett von der Karte (live im laufenden Spiel)."
        )
        self._reveal_map_btn.clicked.connect(self._on_reveal_full_map)
        marker_tp_row.addWidget(self._reveal_map_btn)

        marker_tp_row.addStretch(1)
        world_root.addLayout(marker_tp_row)

        cards_layout.addWidget(self._world_card)

        current_category: Optional[str] = None
        for spec in CHEATS:
            if spec.category != current_category:
                current_category = spec.category
                sec_lbl = QLabel(current_category.upper())
                sec_lbl.setObjectName("sectionHeader")
                cards_layout.addWidget(sec_lbl)
            card = CheatCard(
                spec=spec,
                hotkey=self._hotkeys[spec.id],
                param_values=self._param_values[spec.id],
                on_toggle=self._on_toggle_cheat,
                on_hotkey_click=self._start_hotkey_capture,
                on_param_change=self._on_param_changed,
            )
            self._cards[spec.id] = card
            cards_layout.addWidget(card)

        cards_layout.addStretch(1)
        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll, stretch=1)

        self._local_status_lbl = QLabel("Bereit. Starte thehunterprimal.exe, um Cheats zu aktivieren.")
        self._local_status_lbl.setStyleSheet("font-size: 11px; color: #9AA0A6; padding: 2px 4px;")
        main_layout.addWidget(self._local_status_lbl)

    def _set_status(self, text: str, is_error: bool = False) -> None:
        color = "#F87171" if is_error else "#9AA0A6"
        self._local_status_lbl.setStyleSheet(f"font-size: 11px; color: {color}; padding: 2px 4px;")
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
            self._set_status(f"Cheats bereit: Verbunden mit {TARGET_EXE} (PID {pid}).")
        except MemoryError as exc:
            self._update_proc_badge(connected=False)
            self._set_status(str(exc), is_error=True)

    def _update_proc_badge(self, connected: bool, pid: int = 0) -> None:
        if connected:
            self._proc_badge.setText(f"● Verbunden (PID: {pid})")
            self._proc_badge.setStyleSheet(
                "background-color: #0F2922; color: #34D399; border: 1px solid #10B981; "
                "border-radius: 12px; padding: 5px 12px; font-size: 12px; font-weight: 600;"
            )
        else:
            self._proc_badge.setText("● Warte auf Spiel...")
            self._proc_badge.setStyleSheet(
                "background-color: #1F2430; color: #FBBF24; border: 1px solid #374151; "
                "border-radius: 12px; padding: 5px 12px; font-size: 12px; font-weight: 600;"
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
            current_variation=self._esp_var_combo.currentData(),
            current_gender=self._esp_gender_combo.currentData(),
            lock_species=False,
            title="Dinosaurier-Skin mit 3D-Vorschau wählen",
            parent=self,
        )
        if dlg.exec() != DinoSkinPickerDialog.DialogCode.Accepted or dlg.selected_skin is None:
            return
        skin = dlg.selected_skin
        var_idx = self._esp_var_combo.findData(skin.variation)
        if var_idx >= 0:
            self._esp_var_combo.setCurrentIndex(var_idx)
        gen_idx = self._esp_gender_combo.findData(skin.gender)
        if gen_idx >= 0:
            self._esp_gender_combo.setCurrentIndex(gen_idx)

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
                g_sym = "♂" if skin.gender == 0 else "♀"
                if count > 0:
                    self._set_status(
                        f"🎨 {count}× {skin.species_name} auf '{skin.title}' (Var {skin.variation} · {g_sym}) gesetzt."
                    )
                else:
                    self._set_status(
                        f"Skin '{skin.species_name} — {skin.title}' (Var {skin.variation} · {g_sym}) vorausgewählt (keine {skin.species_name} im Bereich)."
                    )
            except Exception as exc:
                self._sound.play_error()
                self._set_status(f"Skin-Umwandlung fehlgeschlagen: {exc}", is_error=True)
        else:
            g_sym = "♂" if skin.gender == 0 else "♀"
            self._set_status(
                f"Skin '{skin.species_name} — {skin.title}' (Var {skin.variation} · {g_sym}) ausgewählt."
            )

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
            target_var = self._esp_var_combo.currentData()
            target_gender = self._esp_gender_combo.currentData()
            count = convert_dinos_to_special(
                self._proc,
                species_filters=self._esp_species_filters,
                max_distance=self._esp_max_distance,
                target_variation=target_var,
                target_gender=target_gender,
            )
            self._sound.play_enable()
            if count > 0:
                v_txt = f"Var {target_var}" if target_var is not None else "Spezial (0/2)"
                g_txt = "" if target_gender is None else (" ♂" if target_gender == 0 else " ♀")
                self._set_status(
                    f"★ {count} Dino(s) auf {v_txt}{g_txt} gesetzt (ungeladene Dinos erhalten automatisch den Skin)."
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
