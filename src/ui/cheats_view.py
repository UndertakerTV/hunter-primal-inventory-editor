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
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..core.trainer_cheats import (
    CHEATS,
    ActiveCheatState,
    CheatSpec,
    LiveParamSpec,
    disable_cheat,
)
from ..core.trainer_memory import MemoryError, ProcessHandle, find_process_by_name
from ..utils.trainer_hotkeys import GlobalHotkeyManager, format_qt_key_event
from ..utils.trainer_sound import SoundFeedback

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
        top_row.addWidget(self.hotkey_btn)

        root.addLayout(top_row)

        self._param_controls: dict[str, tuple[QSlider, QDoubleSpinBox]] = {}
        for p in spec.live_params:
            root.addLayout(self._build_param_row(p, param_values.get(p.key, p.default_val)))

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
        self._specs: dict[str, CheatSpec] = {c.id: c for c in CHEATS}
        self._cards: dict[str, CheatCard] = {}
        self._listening_cheat_id: Optional[str] = None

        self._config_path = self._get_config_path()
        self._hotkeys: dict[str, str] = {c.id: c.default_hotkey for c in CHEATS}
        self._param_values: dict[str, dict[str, float]] = {
            c.id: {p.key: p.default_val for p in c.live_params} for c in CHEATS
        }
        self._sound_enabled = True
        self._load_config()

        self._sound = SoundFeedback(enabled=self._sound_enabled)
        self._hotkey_mgr: Optional[GlobalHotkeyManager] = None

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
        currently_active = cheat_id in self._active_cheats
        self._on_toggle_cheat(cheat_id, not currently_active)

    def _on_toggle_cheat(self, cheat_id: str, enable: bool) -> None:
        card = self._cards[cheat_id]
        spec = self._specs[cheat_id]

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

    def _start_hotkey_capture(self, cheat_id: str) -> None:
        if self._listening_cheat_id is not None:
            prev = self._listening_cheat_id
            self._cards[prev].set_hotkey_listening(False, self._hotkeys[prev])
        self._listening_cheat_id = cheat_id
        self._cards[cheat_id].set_hotkey_listening(True, self._hotkeys[cheat_id])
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
            self._cards[cid].set_hotkey_listening(False, self._hotkeys[cid])
            self._set_status("Hotkey-Änderung abgebrochen.")
            return

        if key == Qt.Key.Key_Backspace:
            self._hotkeys[cid] = "-"
            self._listening_cheat_id = None
            self._cards[cid].set_hotkey_listening(False, "-")
            if self._hotkey_mgr is not None:
                self._hotkey_mgr.set_bindings(self._hotkeys)
            self._save_config()
            self._set_status(f"Hotkey für {self._specs[cid].name} entfernt.")
            return

        is_keypad = bool(event.modifiers() & Qt.KeyboardModifier.KeypadModifier)
        formatted = format_qt_key_event(key, event.modifiers(), is_keypad=is_keypad)
        if formatted is None:
            return

        for other_id, other_hk in self._hotkeys.items():
            if other_id != cid and other_hk == formatted:
                self._hotkeys[other_id] = "-"
                self._cards[other_id].set_hotkey_listening(False, "-")

        self._hotkeys[cid] = formatted
        self._listening_cheat_id = None
        self._cards[cid].set_hotkey_listening(False, formatted)
        self._hotkey_mgr.set_bindings(self._hotkeys)
        self._save_config()
        self._set_status(f"Hotkey für {self._specs[cid].name}: {formatted}")

    def _disable_all_cheats(self) -> None:
        if not self._active_cheats:
            return
        for cid in list(self._active_cheats.keys()):
            state = self._active_cheats.pop(cid)
            if self._proc is not None and self._proc.is_alive():
                try:
                    disable_cheat(self._proc, state)
                except Exception:
                    pass
            self._cards[cid].set_active_visual(False)
        self._sound.play_disable()
        self._set_status("Alle Cheats deaktiviert.")

    def shutdown(self) -> None:
        self._poll_timer.stop()
        self._disable_all_cheats()
        if self._hotkey_mgr is not None:
            self._hotkey_mgr.stop()
            self._hotkey_mgr = None
        if self._proc is not None:
            self._proc.close()
            self._proc = None
