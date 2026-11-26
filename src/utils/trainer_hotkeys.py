"""Global Windows hotkey manager using RegisterHotKey on a dedicated Win32 message thread."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import queue
import threading
from typing import Optional

from PyQt6.QtCore import QObject, Qt, pyqtSignal

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
kernel32.GetCurrentThreadId.argtypes = []
kernel32.GetCurrentThreadId.restype = wintypes.DWORD

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
WM_APP_SYNC = 0x8001

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000

VK_MAP: dict[str, int] = {
    **{f"F{i}": 0x70 + (i - 1) for i in range(1, 13)},
    **{f"NUMPAD {i}": 0x60 + i for i in range(10)},
    "NUMPAD *": 0x6A,
    "NUMPAD +": 0x6B,
    "NUMPAD -": 0x6D,
    "NUMPAD .": 0x6E,
    "NUMPAD /": 0x6F,
    "INSERT": 0x2D,
    "DELETE": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PAGEDOWN": 0x22,
    "PAUSE": 0x13,
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    **{str(i): 0x30 + i for i in range(10)},
}

QT_KEY_TO_NAME: dict[int, str] = {
    **{getattr(Qt.Key, f"Key_F{i}"): f"F{i}" for i in range(1, 13)},
    Qt.Key.Key_Insert: "Insert",
    Qt.Key.Key_Delete: "Delete",
    Qt.Key.Key_Home: "Home",
    Qt.Key.Key_End: "End",
    Qt.Key.Key_PageUp: "PageUp",
    Qt.Key.Key_PageDown: "PageDown",
    Qt.Key.Key_Pause: "Pause",
    **{getattr(Qt.Key, f"Key_{chr(c)}"): chr(c) for c in range(ord("A"), ord("Z") + 1)},
    **{getattr(Qt.Key, f"Key_{i}"): str(i) for i in range(10)},
}


def parse_hotkey_string(hotkey: str) -> Optional[tuple[int, int]]:
    """Parse 'Ctrl+F1' or 'Numpad 1' into (win32_modifiers, vk_code), or None if empty."""
    text = hotkey.strip()
    if not text or text == "-":
        return None
    parts = [p.strip().upper() for p in text.split("+") if p.strip()]
    if not parts:
        return None

    mods = MOD_NOREPEAT
    key_part = parts[-1]
    for mod in parts[:-1]:
        if mod in ("CTRL", "CONTROL"):
            mods |= MOD_CONTROL
        elif mod == "ALT":
            mods |= MOD_ALT
        elif mod == "SHIFT":
            mods |= MOD_SHIFT
        else:
            return None

    vk = VK_MAP.get(key_part)
    if vk is None:
        return None
    return mods, vk


def format_qt_key_event(key: int, modifiers: Qt.KeyboardModifier, is_keypad: bool = False) -> Optional[str]:
    """Convert a Qt key press into a normalized hotkey string, or None for pure modifiers."""
    if key in (
        Qt.Key.Key_Control,
        Qt.Key.Key_Shift,
        Qt.Key.Key_Alt,
        Qt.Key.Key_Meta,
        Qt.Key.Key_unknown,
    ):
        return None

    base_name: Optional[str] = None
    if is_keypad and Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
        base_name = f"Numpad {key - Qt.Key.Key_0}"
    elif is_keypad and key == Qt.Key.Key_Plus:
        base_name = "Numpad +"
    elif is_keypad and key == Qt.Key.Key_Minus:
        base_name = "Numpad -"
    elif is_keypad and key == Qt.Key.Key_Asterisk:
        base_name = "Numpad *"
    elif is_keypad and key == Qt.Key.Key_Slash:
        base_name = "Numpad /"
    elif is_keypad and key == Qt.Key.Key_Period:
        base_name = "Numpad ."
    else:
        base_name = QT_KEY_TO_NAME.get(key)

    if not base_name:
        return None

    mods: list[str] = []
    if modifiers & Qt.KeyboardModifier.ControlModifier:
        mods.append("Ctrl")
    if modifiers & Qt.KeyboardModifier.AltModifier:
        mods.append("Alt")
    if modifiers & Qt.KeyboardModifier.ShiftModifier:
        mods.append("Shift")
    mods.append(base_name)
    return "+".join(mods)


class GlobalHotkeyManager(QObject):
    """Registers and listens for global Win32 hotkeys in a background message loop."""

    triggered = pyqtSignal(str)
    registration_error = pyqtSignal(str)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._thread_id: Optional[int] = None
        self._ready = threading.Event()
        self._cmd_queue: queue.Queue[dict[str, str]] = queue.Queue()
        self._stop_flag = False
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=2.0)

    def set_bindings(self, bindings: dict[str, str]) -> None:
        """Update all hotkey bindings: {cheat_id: hotkey_str}."""
        self._cmd_queue.put(dict(bindings))
        if self._thread_id is not None:
            user32.PostThreadMessageW(self._thread_id, WM_APP_SYNC, 0, 0)

    def stop(self) -> None:
        self._stop_flag = True
        if self._thread_id is not None:
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self._thread.join(timeout=1.5)

    def _run_loop(self) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        # Force message queue creation before signaling ready
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._ready.set()

        id_to_cheat: dict[int, str] = {}

        def sync_bindings(bindings: dict[str, str]) -> None:
            for hk_id in list(id_to_cheat.keys()):
                user32.UnregisterHotKey(None, hk_id)
            id_to_cheat.clear()

            failed: list[str] = []
            next_id = 1
            for cheat_id, hk_str in bindings.items():
                parsed = parse_hotkey_string(hk_str)
                if parsed is None:
                    continue
                mods, vk = parsed
                if user32.RegisterHotKey(None, next_id, mods, vk):
                    id_to_cheat[next_id] = cheat_id
                    next_id += 1
                else:
                    failed.append(hk_str)
            if failed:
                self.registration_error.emit(
                    f"Hotkey(s) bereits belegt: {', '.join(failed)}"
                )

        while not self._stop_flag:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:  # 0 = WM_QUIT, -1 = error
                break
            if msg.message == WM_APP_SYNC:
                while not self._cmd_queue.empty():
                    sync_bindings(self._cmd_queue.get_nowait())
            elif msg.message == WM_HOTKEY:
                cheat_id = id_to_cheat.get(int(msg.wParam))
                if cheat_id:
                    self.triggered.emit(cheat_id)

        for hk_id in list(id_to_cheat.keys()):
            user32.UnregisterHotKey(None, hk_id)
        id_to_cheat.clear()
