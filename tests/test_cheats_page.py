"""Tests for the embedded AOB-Cheats / Trainer page in the Inventory Editor."""

from __future__ import annotations

import os
import struct

from src.core.trainer_cheats import CHEATS, disable_cheat
from src.core.trainer_memory import ModuleInfo, parse_aob_pattern
from src.ui.main_window import MainWindow


class FakeProcessHandle:
    """In-memory 32-bit process mock for AOB cheat verification."""

    def __init__(self) -> None:
        self.mem: dict[int, int] = {}
        self.next_alloc = 0x05000000
        self.freed: list[int] = []
        self.base = 0x00400000

        patterns = [
            (0x00010000, "D9 91 A8 00 00 00 D9 81 A4 00 00 00 DE D9 DF E0"),
            (0x00020000, "DD D9 D9 5C 24 08 D9 44 24 08 D9 59 40 59 C2 04 00"),
            (0x00030000, "8B 8B 34 01 00 00 8B C1 C1 E8 08 83 E8 01 C1 E0 08 33 C1"),
            (0x00040000, "51 56 8B 70 2C 57 8B 7E 50 57 E8 61 62 58 00 8B 4C 24 18 8B 54 24 14"),
            (0x00050000, "8B 7C 24 4C 29 7B 04 68 84 54 CE 00 8D 4C 24 28"),
            (0x00060000, "D9 45 08 D9 54 24 18 8B 0D 00 32 26 01 D9 E8"),
            (0x00070000, "8B 45 08 D9 44 24 04 8B 88 84 00 00 00 D9 99 A4 00 00 00 8B E5 5D C2 08 00"),
            (0x00080000, "8B FB B9 10 00 00 00 8B F0 F3 A5 5F 5E 5B 8B E5 5D"),
            (0x00090000, "D9 81 C0 01 00 00 D9 81 BC 01 00 00 DC C8 D9 C1"),
            (0x000A0000, "DD D8 8B C1 D9 80 B8 01 00 00 83 EC 08 D9 5C 24 04"),
            (0x000B0000, "D9 00 5F D8 44 24 0C 5E D9 18 D9 45 00 D8 44 24 0C D9 5D 00 5D 5B"),
            (0x002CE3A0, "D9 96 A8 00 00 00"),
        ]
        self.pattern_addrs: dict[str, int] = {}
        for off, pat in patterns:
            raw, _ = parse_aob_pattern(pat)
            addr = self.base + off
            self.write_bytes(addr, raw)
            self.pattern_addrs[pat] = addr

    def get_module(self, module_name: str) -> ModuleInfo:
        return ModuleInfo(name=module_name, base_addr=self.base, size=0x01000000, exe_path="")

    def aob_scan_module(self, _module_name: str, pattern: str) -> int:
        return self.pattern_addrs[pattern]

    def resolve_export_32(self, module_name: str, func_name: str) -> int:
        assert module_name.lower() == "user32.dll"
        assert func_name == "GetAsyncKeyState"
        return 0x76123450

    def read_bytes(self, addr: int, size: int) -> bytes:
        return bytes(self.mem.get(addr + i, 0) for i in range(size))

    def write_bytes(self, addr: int, data: bytes) -> None:
        for i, b in enumerate(data):
            self.mem[addr + i] = b

    def write_float(self, addr: int, value: float) -> None:
        self.write_bytes(addr, struct.pack("<f", value))

    def read_float(self, addr: int) -> float:
        return struct.unpack("<f", self.read_bytes(addr, 4))[0]

    def alloc(self, _size: int = 0x1000) -> int:
        addr = self.next_alloc
        self.next_alloc += 0x1000
        return addr

    def free(self, addr: int) -> None:
        self.freed.append(addr)


def test_all_10_aob_cheats_in_editor() -> None:
    proc = FakeProcessHandle()
    assert len(CHEATS) == 10

    for spec in CHEATS:
        params = {p.key: p.default_val for p in spec.live_params}
        state = spec.enable_fn(proc, params)  # type: ignore[arg-type]
        assert len(state.patches) >= 1
        for addr, orig in state.patches:
            assert proc.read_bytes(addr, len(orig)) != orig

        for p in spec.live_params:
            assert p.key in state.param_addrs
            proc.write_float(state.param_addrs[p.key], p.max_val)
            assert abs(proc.read_float(state.param_addrs[p.key]) - p.max_val) < 1e-4

        disable_cheat(proc, state)  # type: ignore[arg-type]
        for addr, orig in state.patches:
            assert proc.read_bytes(addr, len(orig)) == orig


def test_main_window_has_cheats_page(qapp) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    win = MainWindow()
    try:
        assert win.stack.count() == 5
        assert len(win.cheats_view._cards) == 10

        win._switch_page("cheats")
        assert win.stack.currentIndex() == 4
        assert win.btn_nav_cheats.isChecked()
    finally:
        win.close()
        qapp.processEvents()
