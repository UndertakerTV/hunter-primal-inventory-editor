"""Tests for the embedded AOB-Cheats / Trainer page in the Inventory Editor."""

from __future__ import annotations

import os
import struct

from src.core.dino_esp import (
    ADDR_ANIMAL_MANAGER_PTR,
    ADDR_CAMERA_MANAGER_PTR,
    DinoEspReader,
    OFF_ANIMAL_HEALTH,
    OFF_ANIMAL_MGR_POP,
    OFF_ANIMAL_POS,
    OFF_ANIMAL_POS_NORM_PTR,
    OFF_ANIMAL_VARIATION,
    OFF_BUCKET_DINOS_BEGIN,
    OFF_BUCKET_DINOS_END,
    OFF_BUCKET_SPECIES_DEF,
    OFF_CAM_POS,
    OFF_CAM_VIEW_PROJ,
    OFF_POP_BUCKETS_BEGIN,
    OFF_POP_BUCKETS_END,
    OFF_SPECIES_NAME_BUF,
    project_aabb_screen_rect,
    project_world_to_screen,
    teleport_dinos_to_player,
)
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
            (0x000C0000, "8B 10 8B 8E FC 11 00 00 89 11 8B 50 04 89 51 04"),
            (0x000D0000, "8B 45 0C 83 F8 0D 74 26 3B 83 8C 12 00 00 74 1E 83 F8 0A"),
            (0x000E0000, "55 8B EC 83 E4 F8 81 EC 8C 00 00 00 8B 45 0C 8B 40 04"),
            (0x000F0000, "B8 0A 00 00 00 39 85 8C 12 00 00 0F 84 AB 04 00 00"),
            (0x00100000, "89 96 34 01 00 00 74 58 D9 86 38 01 00 00 8B 44 24 1C"),
            (0x002CE3A0, "D9 96 A8 00 00 00"),
            (0x0028280E, "83 FD 02 0F 94 C2 52 E8 E6 1A 00 00"),
            (0x00282771, "83 7C 24 0C 02 8B 4F 04 8D 04 9B 8A 5C 81 08 75 41"),
            (0x0027CA50, "C7 40 08 00 00 00 00 BE 01 00 00 00 89 70 0C C6 40 08 01"),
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

    def read_u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read_bytes(addr, 4))[0]

    def write_u32(self, addr: int, value: int) -> None:
        self.write_bytes(addr, struct.pack("<I", value))


def test_all_10_aob_cheats_in_editor() -> None:
    proc = FakeProcessHandle()
    assert len(CHEATS) == 12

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
        assert len(win.cheats_view._cards) == 12

        win._switch_page("cheats")
        assert win.stack.currentIndex() == 4
        assert win.btn_nav_cheats.isChecked()
    finally:
        win.close()
        qapp.processEvents()


def test_dino_esp_reader_and_projection() -> None:
    proc = FakeProcessHandle()
    cam_ptr = 0x10C43FA0
    animal_mgr = 0x12531E80
    pop_mgr = 0x188D5230
    bucket = 0x198E1FE0
    sp_def = 0x18D4B5B0
    dino = 0x1991E260

    proc.write_u32(ADDR_CAMERA_MANAGER_PTR, cam_ptr)
    proc.write_u32(ADDR_ANIMAL_MANAGER_PTR, animal_mgr)

    proc.write_bytes(cam_ptr + OFF_CAM_POS, struct.pack("<3f", 0.0, 0.0, 0.0))
    # Identity-like view-proj matrix (row-major): x->x, y->y, z->w (forward = +Z)
    vp = (
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 1.0,
        0.0, 0.0, 0.0, 0.0,
    )
    proc.write_bytes(cam_ptr + OFF_CAM_VIEW_PROJ, struct.pack("<16f", *vp))

    proc.write_u32(animal_mgr + OFF_ANIMAL_MGR_POP, pop_mgr)
    proc.write_u32(pop_mgr + OFF_POP_BUCKETS_BEGIN, 0x1A000000)
    proc.write_u32(pop_mgr + OFF_POP_BUCKETS_END, 0x1A000004)
    proc.write_u32(0x1A000000, bucket)

    proc.write_u32(bucket + OFF_BUCKET_SPECIES_DEF, sp_def)
    sp_bytes = b"animal.t_rex_agent"
    proc.write_u32(sp_def + OFF_SPECIES_NAME_BUF, 0x1B000000)
    proc.write_bytes(0x1B000000, sp_bytes)
    proc.write_u32(sp_def + OFF_SPECIES_NAME_BUF + 0x10, len(sp_bytes))

    proc.write_u32(bucket + OFF_BUCKET_DINOS_BEGIN, 0x1A000100)
    proc.write_u32(bucket + OFF_BUCKET_DINOS_END, 0x1A000104)
    proc.write_u32(0x1A000100, dino)
    proc.write_bytes(dino + OFF_ANIMAL_POS, struct.pack("<3f", 0.0, 0.0, 50.0))
    proc.write_u32(dino + OFF_ANIMAL_VARIATION, 10)  # special variation
    proc.write_bytes(dino + OFF_ANIMAL_HEALTH, struct.pack("<f", 5000.0))

    reader = DinoEspReader()
    frame = reader.read_frame(proc, max_distance=200.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame is not None
    assert len(frame.dinos) == 1
    assert frame.dinos[0].display_name == "T-Rex"
    assert frame.dinos[0].is_special is False
    assert frame.dinos[0].is_dead is False
    assert abs(frame.dinos[0].distance - 50.0) < 0.01

    # Mark dino dead (health = 0.0) -> hidden when hide_dead=True, gray when hide_dead=False
    proc.write_bytes(dino + OFF_ANIMAL_HEALTH, struct.pack("<f", 0.0))
    frame_hidden = reader.read_frame(proc, max_distance=200.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame_hidden is not None and len(frame_hidden.dinos) == 0

    frame_dead = reader.read_frame(proc, max_distance=200.0, hide_dead=False)  # type: ignore[arg-type]
    assert frame_dead is not None and len(frame_dead.dinos) == 1 and frame_dead.dinos[0].is_dead is True
    # Multi-species filter check (combination set)
    frame_trex = reader.read_frame(
        proc,
        max_distance=200.0,
        hide_dead=False,
        species_filters={"animal.t_rex_agent", "animal.utahraptor_agent"},  # type: ignore[arg-type]
    )
    assert frame_trex is not None and len(frame_trex.dinos) == 1
    frame_other = reader.read_frame(
        proc,
        max_distance=200.0,
        hide_dead=False,
        species_filters={"animal.triceratops_agent"},  # type: ignore[arg-type]
    )
    assert frame_other is not None and len(frame_other.dinos) == 0

    # Teleport selected alive dino to player
    proc.write_bytes(dino + OFF_ANIMAL_HEALTH, struct.pack("<f", 5000.0))
    proc.write_bytes(cam_ptr + 0x60, struct.pack("<3f", 0.0, 0.0, 1.0))  # backward=+Z -> forward=-Z
    proc.write_u32(dino + OFF_ANIMAL_POS_NORM_PTR, 0x1C000000)
    teleported = teleport_dinos_to_player(
        proc,  # type: ignore[arg-type]
        species_filters={"animal.t_rex_agent"},
        max_distance=200.0,
        forward_distance=20.0,
    )
    assert teleported == 1
    nx, nz, nx2, nz2 = struct.unpack("<4f", proc.read_bytes(0x1C000000, 16))
    assert abs(nx - 0.5) < 1e-4 and nx == nx2
    assert nz == nz2 and nz > 0.5  # forward=-Z moves +nz

    pt = project_world_to_screen(0.0, 0.0, 50.0, frame.view_proj, 1920, 1080)
    assert pt is not None
    assert abs(pt[0] - 960.0) < 1e-3
    assert abs(pt[1] - 540.0) < 1e-3
    assert project_world_to_screen(0.0, 0.0, -10.0, frame.view_proj, 1920, 1080) is None

    aabb_rect = project_aabb_screen_rect(
        0.0,
        0.0,
        50.0,
        frame.dinos[0].radius_xz,
        frame.dinos[0].y_min,
        frame.dinos[0].y_max,
        frame.view_proj,
        1920,
        1080,
    )
    assert aabb_rect is not None
    left, top, right, bottom = aabb_rect
    assert right > left and bottom > top
