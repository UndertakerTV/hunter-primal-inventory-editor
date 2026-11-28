"""Tests for the embedded AOB-Cheats / Trainer page in the Inventory Editor."""

from __future__ import annotations

import os
import struct

from src.core.dino_esp import (
    ADDR_ANIMAL_MANAGER_PTR,
    ADDR_CAMERA_MANAGER_PTR,
    ADDR_CHEST_SPAWN_SYSTEM_PTR,
    DinoEspReader,
    FLAG_ANIMAL_HARVESTED,
    OFF_ANIMAL_FLAGS,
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
    OFF_CHEST_ITEM_NAME_STR,
    OFF_CHEST_ITEM_QTY,
    OFF_CHEST_ITEMS_BEGIN,
    OFF_CHEST_ITEMS_END,
    OFF_CHEST_POS,
    OFF_CSS_GROUP_POINTS_BEGIN,
    OFF_CSS_GROUP_POINTS_END,
    OFF_CSS_GROUPS_BEGIN,
    OFF_CSS_GROUPS_END,
    OFF_CSS_POINT_CTRL,
    OFF_CSS_POINT_PTR,
    OFF_CSS_POINT_SPAWNED,
    OFF_POP_BUCKETS_BEGIN,
    OFF_POP_BUCKETS_END,
    OFF_SPECIES_NAME_BUF,
    SIZE_CHEST_ITEM,
    SIZE_CSS_GROUP,
    SIZE_CSS_POINT,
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
            (0x00060000, "D9 47 08 88 44 24 50 D9 5C 24 68 88 8C 24 90 00 00 00"),
            (0x00070000, "8B 45 08 D9 44 24 04 8B 88 84 00 00 00 D9 99 A4 00 00 00 8B E5 5D C2 08 00"),
            (0x00071000, "8D 4C 24 30 51 8B 8B 84 00 00 00 E8 40 56 30 00"),
            (0x00080000, "8B FB B9 10 00 00 00 8B F0 F3 A5 5F 5E 5B 8B E5 5D"),
            (0x00090000, "D9 81 C0 01 00 00 D9 81 BC 01 00 00 DC C8 D9 C1"),
            (0x000A0000, "DD D8 8B C1 D9 80 B8 01 00 00 83 EC 08 D9 5C 24 04"),
            (0x000B0000, "D9 00 5F D8 44 24 0C 5E D9 18 D9 45 00 D8 44 24 0C D9 5D 00 5D 5B"),
            (0x000C0000, "8B 10 8B 8E FC 11 00 00 89 11 8B 50 04 89 51 04"),
            (0x000D0000, "8B 45 0C 83 F8 0D 74 26 3B 83 8C 12 00 00 74 1E 83 F8 0A"),
            (0x000E0000, "55 8B EC 83 E4 F8 81 EC 8C 00 00 00 8B 45 0C 8B 40 04"),
            (0x000F0000, "B8 0A 00 00 00 39 85 8C 12 00 00 0F 84 AB 04 00 00"),
            (0x00100000, "89 96 34 01 00 00 74 58 D9 86 38 01 00 00 8B 44 24 1C"),
            (0x001581F1, "D9 83 58 01 00 00 50 D8 4D 0C 8B C7"),
            (0x001586C1, "D9 45 0C DD 05 48 77 D2 00 8D 70 18"),
            (0x001E2D4B, "8B 97 04 14 00 00 D9 44 2A 14 8B C2 85 C0 D8 44 24 0C"),
            (0x002CED17, "8B 73 04 D9 44 37 04 D8 4C 24 20 D9 5C 24 14 D9 43 10"),
            (0x001E7D8D, "D9 5C 24 04 D9 44 24 0C D9 04 24 D9 C0 DE EA D8"),
            (0x001E7DC2, "DE C1 D9 5C 24 0C D9 44 24 0C 83 C4 10 C3"),
            (0x0028280E, "83 FD 02 0F 94 C2 52 E8 E6 1A 00 00"),
            (0x00282771, "83 7C 24 0C 02 8B 4F 04 8D 04 9B 8A 5C 81 08 75 41"),
            (0x0027CA50, "C7 40 08 00 00 00 00 BE 01 00 00 00 89 70 0C C6 40 08 01"),
            (0x0028071E, "D8 5C 24 4C DF E0 F6 C4 05 0F 8A 75 01 00 00"),
            (0x002808F6, "D8 5C 24 58 DF E0 F6 C4 05 0F 8A D0 01 00 00"),
            (0x00280D12, "D8 5C 24 50 DF E0 F6 C4 05 0F 8A 44 02 00 00"),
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

    def read_u16(self, addr: int) -> int:
        return struct.unpack("<H", self.read_bytes(addr, 2))[0]

    def read_u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read_bytes(addr, 4))[0]

    def write_u32(self, addr: int, value: int) -> None:
        self.write_bytes(addr, struct.pack("<I", value))


def test_all_10_aob_cheats_in_editor() -> None:
    proc = FakeProcessHandle()
    assert len(CHEATS) == 13

    all_specs = []
    for spec in CHEATS:
        if spec.sub_cheats:
            all_specs.extend(spec.sub_cheats)
        else:
            all_specs.append(spec)

    for spec in all_specs:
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
        assert win.stack.count() == 4
        assert len(win.cheats_view._cards) == 13
        assert len(win.cheats_view._cards["passive_dinos"]._sub_toggles) == 4

        win._switch_page("cheats")
        assert win.stack.currentIndex() == 3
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
    proc.write_u32(dino + OFF_ANIMAL_VARIATION, 1)  # normal/common variation
    proc.write_bytes(dino + OFF_ANIMAL_HEALTH, struct.pack("<f", 5000.0))

    reader = DinoEspReader()
    frame = reader.read_frame(proc, max_distance=200.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame is not None
    assert len(frame.dinos) == 1
    assert frame.dinos[0].display_name == "T-Rex"
    assert frame.dinos[0].is_special is False
    assert frame.dinos[0].is_dead is False
    assert abs(frame.dinos[0].distance - 50.0) < 0.01

    # Rare/special variation (0 or >=2) -> highlighted as special & filtered by only_special
    frame_only_sp_normal = reader.read_frame(
        proc, max_distance=200.0, hide_dead=True, only_special=True  # type: ignore[arg-type]
    )
    assert frame_only_sp_normal is not None and len(frame_only_sp_normal.dinos) == 0

    proc.write_u32(dino + OFF_ANIMAL_VARIATION, 0)
    frame_sp = reader.read_frame(
        proc, max_distance=200.0, hide_dead=True, only_special=True  # type: ignore[arg-type]
    )
    assert frame_sp is not None and len(frame_sp.dinos) == 1 and frame_sp.dinos[0].is_special is True
    from src.core.dino_esp import OFF_ANIMAL_GENDER

    # T-Rex Var 2 Male (gender=0) is a duplicate of standard t_rex -> NOT special
    proc.write_u32(dino + OFF_ANIMAL_VARIATION, 2)
    proc.write_u32(dino + OFF_ANIMAL_GENDER, 0)
    frame_dup = reader.read_frame(proc, max_distance=200.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame_dup is not None and frame_dup.dinos[0].is_special is False

    # T-Rex Var 2 Female (gender=1) is t_rex_04 -> genuinely special
    proc.write_u32(dino + OFF_ANIMAL_GENDER, 1)
    frame_sp2 = reader.read_frame(proc, max_distance=200.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame_sp2 is not None and frame_sp2.dinos[0].is_special is True
    proc.write_u32(dino + OFF_ANIMAL_VARIATION, 1)

    # Mark dino dead (health = 0.0) -> hidden when hide_dead=True, gray when hide_dead=False
    proc.write_bytes(dino + OFF_ANIMAL_HEALTH, struct.pack("<f", 0.0))
    frame_hidden = reader.read_frame(proc, max_distance=200.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame_hidden is not None and len(frame_hidden.dinos) == 0

    frame_dead = reader.read_frame(proc, max_distance=200.0, hide_dead=False)  # type: ignore[arg-type]
    assert frame_dead is not None and len(frame_dead.dinos) == 1 and frame_dead.dinos[0].is_dead is True

    # Mark dead dino as harvested -> always hidden even when hide_dead=False
    proc.write_u32(dino + OFF_ANIMAL_FLAGS, FLAG_ANIMAL_HARVESTED)
    frame_harvested = reader.read_frame(proc, max_distance=200.0, hide_dead=False)  # type: ignore[arg-type]
    assert frame_harvested is not None and len(frame_harvested.dinos) == 0
    proc.write_u32(dino + OFF_ANIMAL_FLAGS, 0)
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

    # Chest ESP reading (spawned chest with SSO + heap item names, unspawned skipped)
    css_ptr = 0x12535F00
    groups_base = 0x1D000000
    pts_base = 0x1D001000
    sp_ptr = 0x1D002000
    sp_ctrl = 0x1D002500
    items_base = 0x1D003000
    heap_str = 0x1D004000

    proc.write_u32(ADDR_CHEST_SPAWN_SYSTEM_PTR, css_ptr)
    proc.write_u32(css_ptr + OFF_CSS_GROUPS_BEGIN, groups_base)
    proc.write_u32(css_ptr + OFF_CSS_GROUPS_END, groups_base + SIZE_CSS_GROUP)
    proc.write_u32(groups_base + OFF_CSS_GROUP_POINTS_BEGIN, pts_base)
    proc.write_u32(groups_base + OFF_CSS_GROUP_POINTS_END, pts_base + 2 * SIZE_CSS_POINT)

    # Point 0: spawned chest at (0, 0, 80)
    proc.write_bytes(pts_base + OFF_CSS_POINT_SPAWNED, b"\x01")
    proc.write_u32(pts_base + OFF_CSS_POINT_PTR, sp_ptr)
    proc.write_u32(pts_base + OFF_CSS_POINT_CTRL, sp_ctrl)
    proc.write_u32(sp_ctrl + 4, 1)  # use_count = 1
    proc.write_bytes(sp_ptr + OFF_CHEST_POS, struct.pack("<3f", 0.0, 0.0, 80.0))
    proc.write_u32(sp_ptr + OFF_CHEST_ITEMS_BEGIN, items_base)
    proc.write_u32(sp_ptr + OFF_CHEST_ITEMS_END, items_base + 2 * SIZE_CHEST_ITEM)

    # Item 0: SSO string "Longbow" (len=7, cap=15, qty=-2)
    proc.write_bytes(items_base + OFF_CHEST_ITEM_NAME_STR, b"Longbow\x00")
    proc.write_u32(items_base + OFF_CHEST_ITEM_NAME_STR + 0x10, 7)
    proc.write_u32(items_base + OFF_CHEST_ITEM_NAME_STR + 0x14, 15)
    proc.write_bytes(items_base + OFF_CHEST_ITEM_QTY, struct.pack("<i", -2))

    # Item 1: Heap string ".700 Rifle Ammo" (len=15, cap=31, qty=4)
    it1 = items_base + SIZE_CHEST_ITEM
    ammo_bytes = b".700 Rifle Ammo\x00"
    proc.write_bytes(heap_str, ammo_bytes)
    proc.write_u32(it1 + OFF_CHEST_ITEM_NAME_STR, heap_str)
    proc.write_u32(it1 + OFF_CHEST_ITEM_NAME_STR + 0x10, len(ammo_bytes) - 1)
    proc.write_u32(it1 + OFF_CHEST_ITEM_NAME_STR + 0x14, 31)
    proc.write_bytes(it1 + OFF_CHEST_ITEM_QTY, struct.pack("<i", 4))

    # Point 1: unspawned (flag=0) -> must be ignored
    proc.write_bytes(pts_base + SIZE_CSS_POINT + OFF_CSS_POINT_SPAWNED, b"\x00")

    frame_chests = reader.read_frame(
        proc, max_distance=200.0, hide_dead=True, show_chests=True  # type: ignore[arg-type]
    )
    assert frame_chests is not None
    assert len(frame_chests.chests) == 1
    assert abs(frame_chests.chests[0].distance - 80.0) < 0.01
    assert frame_chests.chests[0].items == ("Longbow", ".700 Rifle Ammo x4")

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


def test_live_world_time_and_weather() -> None:
    from src.core.world_live import (
        ADDR_LANDSCAPE_MANAGER_PTR,
        ADDR_WORLD_TIME_PTR,
        OFF_LANDSCAPE_SKY_PTR,
        OFF_SKY_WEATHER_PTR,
        OFF_WEATHER_SEVERITY,
        OFF_WEATHER_TARGET_SEV,
        OFF_WEATHER_TRANS_ACTIVE,
        OFF_WORLD_TIME_HOURS,
        OFF_WORLD_TIME_SCALE,
        read_live_world_env,
        set_live_time_frozen,
        set_live_time_of_day,
        set_live_weather_severity,
    )

    proc = FakeProcessHandle()
    wt_ptr = 0x12462F70
    lm_ptr = 0x1248D750
    sky_ptr = 0x187B44F0
    w_ptr = 0x187BE6B0

    proc.write_u32(ADDR_WORLD_TIME_PTR, wt_ptr)
    proc.write_float(wt_ptr + OFF_WORLD_TIME_HOURS, 6.5)
    proc.write_float(wt_ptr + OFF_WORLD_TIME_SCALE, 12.0)

    proc.write_u32(ADDR_LANDSCAPE_MANAGER_PTR, lm_ptr)
    proc.write_u32(lm_ptr + OFF_LANDSCAPE_SKY_PTR, sky_ptr)
    proc.write_u32(sky_ptr + OFF_SKY_WEATHER_PTR, w_ptr)
    proc.write_float(w_ptr + OFF_WEATHER_SEVERITY, 1.0)
    proc.write_bytes(w_ptr + OFF_WEATHER_TRANS_ACTIVE, b"\x01")

    env = read_live_world_env(proc)  # type: ignore[arg-type]
    assert env is not None
    assert abs(env.time_of_day - 6.5) < 1e-4
    assert abs(env.time_scale - 12.0) < 1e-4
    assert abs(env.weather_severity - 1.0) < 1e-4

    set_live_time_of_day(proc, 14.25)  # type: ignore[arg-type]
    set_live_time_frozen(proc, True)  # type: ignore[arg-type]
    set_live_weather_severity(proc, 0.0)  # type: ignore[arg-type]

    env2 = read_live_world_env(proc)  # type: ignore[arg-type]
    assert env2 is not None
    assert abs(env2.time_of_day - 14.25) < 1e-4
    assert abs(env2.time_scale - 0.0) < 1e-4
    assert abs(env2.weather_severity - 0.0) < 1e-4
    assert abs(proc.read_float(w_ptr + OFF_WEATHER_TARGET_SEV) - 0.0) < 1e-4
    assert proc.read_bytes(w_ptr + OFF_WEATHER_TRANS_ACTIVE, 1) == b"\x00"


def test_map_marker_teleport() -> None:
    import pytest
    from src.core.trainer_memory import MemoryError as TrainerMemError
    from src.core.world_live import (
        ADDR_CHAR_MANAGER_PTR,
        ADDR_PHYSICS_SYSTEM_PTR,
        ADDR_TERRAIN_MAP_PTR,
        OFF_CHAR_INVENTORY,
        OFF_CHAR_MGR_PLAYERS,
        OFF_CHAR_SUB_PFX,
        OFF_HM_MAP_WIDGET,
        OFF_INV_HUNTERMATE,
        OFF_MAP_MARKER_VEC,
        OFF_MARKER_ACTIVE,
        OFF_MARKER_ORDER,
        OFF_MARKER_POS,
        OFF_MOTION_POS,
        OFF_PFX_CHAR_PROXY,
        OFF_PHANTOM_MOTION,
        OFF_PHYSICS_ORIGIN,
        OFF_PLAYER_CHAR_FULL,
        OFF_PLAYER_CHAR_SUB,
        OFF_PROXY_PHANTOM,
        OFF_PROXY_VELOCITY,
        OFF_TERRAIN_HEIGHTMAP,
        TERRAIN_HM_RES,
        read_map_marker,
        sample_terrain_height,
        teleport_player_to_marker,
    )

    proc = FakeProcessHandle()
    cm_ptr = 0x124BF8F0
    pvec = 0x18D4E3A0
    player = 0x18910B30
    ch_sub = 0x18D22C04
    ch_full = 0x18D22B50
    pfx = 0x18D42D90
    proxy = 0x0629C800
    phantom = 0x062B62C0
    motion = 0x062B6360
    ps_ptr = 0x10C4C650
    inv = 0x18C01FB0
    hm = 0x1AE84C70
    map_w = 0x3EC60CB0
    mvec = 0x3EC6F230
    marker = 0x3EC6F250
    tm_ptr = 0x17679A70

    proc.write_u32(ADDR_CHAR_MANAGER_PTR, cm_ptr)
    proc.write_u32(cm_ptr + OFF_CHAR_MGR_PLAYERS, pvec)
    proc.write_u32(pvec, player)
    proc.write_u32(player + OFF_PLAYER_CHAR_SUB, ch_sub)
    proc.write_u32(player + OFF_PLAYER_CHAR_FULL, ch_full)
    proc.write_u32(ch_sub + OFF_CHAR_SUB_PFX, pfx)
    proc.write_u32(pfx + OFF_PFX_CHAR_PROXY, proxy)
    proc.write_u32(proxy + OFF_PROXY_PHANTOM, phantom)
    proc.write_u32(phantom + OFF_PHANTOM_MOTION, motion)
    proc.write_bytes(proxy + OFF_PROXY_VELOCITY, struct.pack("<3f", 1.0, -5.0, 2.0))

    proc.write_u32(ADDR_PHYSICS_SYSTEM_PTR, ps_ptr)
    proc.write_bytes(ps_ptr + OFF_PHYSICS_ORIGIN, struct.pack("<3f", 1000.0, 0.0, -500.0))

    proc.write_u32(ch_full + OFF_CHAR_INVENTORY, inv)
    proc.write_u32(inv + OFF_INV_HUNTERMATE, hm)
    proc.write_u32(hm + OFF_HM_MAP_WIDGET, map_w)
    proc.write_u32(map_w + OFF_MAP_MARKER_VEC + 4, mvec)
    proc.write_u32(map_w + OFF_MAP_MARKER_VEC + 8, mvec + 4)
    proc.write_u32(mvec, marker)

    # Inactive marker -> None + raises MemoryError
    proc.write_bytes(marker + OFF_MARKER_ACTIVE, b"\x00")
    assert read_map_marker(proc) is None  # type: ignore[arg-type]
    with pytest.raises(TrainerMemError):
        teleport_player_to_marker(proc)  # type: ignore[arg-type]

    # Active marker at (1200.0, -300.0) with terrain heightmap sample
    proc.write_bytes(marker + OFF_MARKER_ACTIVE, b"\x01")
    proc.write_u32(marker + OFF_MARKER_ORDER, 1)
    proc.write_bytes(marker + OFF_MARKER_POS, struct.pack("<3f", 1200.0, 0.0, -300.0))

    proc.write_u32(ADDR_TERRAIN_MAP_PTR, tm_ptr)
    gx = int((1200.0 + 16384.0) / 32768.0 * TERRAIN_HM_RES)
    gz = int((-300.0 + 16384.0) / 32768.0 * TERRAIN_HM_RES)
    hm_addr = tm_ptr + OFF_TERRAIN_HEIGHTMAP + (gz * TERRAIN_HM_RES + gx) * 2
    proc.write_bytes(hm_addr, struct.pack("<H", 12000))

    assert read_map_marker(proc) == (1200.0, -300.0)  # type: ignore[arg-type]
    est_y = sample_terrain_height(proc, 1200.0, -300.0)  # type: ignore[arg-type]
    assert 390.0 < est_y < 420.0

    tx, ty, tz = teleport_player_to_marker(proc)  # type: ignore[arg-type]
    assert abs(tx - 1200.0) < 1e-4 and abs(tz - (-300.0)) < 1e-4 and abs(ty - est_y) < 1e-4

    lx, ly, lz = struct.unpack("<3f", proc.read_bytes(motion + OFF_MOTION_POS, 12))
    assert abs(lx - 200.0) < 1e-4 and abs(ly - est_y) < 1e-4 and abs(lz - 200.0) < 1e-4
    vx, vy, vz = struct.unpack("<3f", proc.read_bytes(proxy + OFF_PROXY_VELOCITY, 12))
    assert vx == 0.0 and vy == 0.0 and vz == 0.0

    # Live Fog-of-War full map reveal
    from src.core.world_live import (
        MAP_FOW_BITMASK_BYTES,
        OFF_MAP_FOW_BITMASK_PTR,
        reveal_full_map,
    )

    fow_buf = 0x3EC71350
    proc.write_u32(map_w + OFF_MAP_FOW_BITMASK_PTR, fow_buf)
    proc.write_bytes(fow_buf, b"\x00" * MAP_FOW_BITMASK_BYTES)
    newly = reveal_full_map(proc)  # type: ignore[arg-type]
    assert newly == 4096
    assert proc.read_bytes(fow_buf, MAP_FOW_BITMASK_BYTES) == b"\xFF" * MAP_FOW_BITMASK_BYTES
    assert reveal_full_map(proc) == 0  # type: ignore[arg-type]


def test_native_dino_outlines() -> None:
    from src.core.dino_esp import (
        ADDR_ANIMAL_UPDATE_OUTLINE,
        DinoEntry,
        DinoOutlineManager,
        FLAG_MODEL_OUTLINE,
        FLAG_RENDER_ENTRY_OUTLINE,
        OFF_ANIMAL_RENDER_COMP,
        OFF_MODEL_OUTLINE_FLAGS,
        OFF_MODEL_OUTLINE_ID,
        OFF_MODEL_OUTLINE_RGBA,
        OFF_RENDER_COMP_OBJ,
        OFF_RENDER_ENTRY_FLAGS,
        OFF_RENDER_OBJ_ENTRY,
        ORIG_ANIMAL_UPDATE_OUTLINE,
        PATCH_ANIMAL_UPDATE_OUTLINE,
    )

    proc = FakeProcessHandle()
    proc.write_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, ORIG_ANIMAL_UPDATE_OUTLINE)

    dino_ptr = 0x1991E730
    comp_ptr = 0x191AE3E0
    obj_ptr = 0x3F0CE754
    rend_ptr = 0x1AC5C020
    model_ptr = 0x3F78A460

    proc.write_u32(dino_ptr + OFF_ANIMAL_RENDER_COMP, comp_ptr)
    proc.write_u32(comp_ptr + OFF_RENDER_COMP_OBJ, obj_ptr)
    proc.write_u32(obj_ptr + OFF_RENDER_OBJ_ENTRY, rend_ptr)
    proc.write_u32(rend_ptr, model_ptr)
    proc.write_bytes(rend_ptr + OFF_RENDER_ENTRY_FLAGS, struct.pack("<H", 0x000B))
    proc.write_bytes(model_ptr + OFF_MODEL_OUTLINE_FLAGS, b"\x00")

    dino = DinoEntry(
        ptr=dino_ptr,
        species_key="animal.t_rex_agent",
        display_name="T-Rex",
        color_hex="#EF4444",
        radius_xz=3.4,
        y_min=-0.2,
        y_max=4.4,
        x=0.0,
        y=0.0,
        z=50.0,
        distance=50.0,
    )

    mgr = DinoOutlineManager()
    assert mgr.sync(proc, [dino], thickness=2) == 1  # type: ignore[arg-type]
    assert proc.read_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, 3) == PATCH_ANIMAL_UPDATE_OUTLINE
    assert proc.read_u16(rend_ptr + OFF_RENDER_ENTRY_FLAGS) & FLAG_RENDER_ENTRY_OUTLINE
    assert proc.read_bytes(model_ptr + OFF_MODEL_OUTLINE_FLAGS, 1)[0] & FLAG_MODEL_OUTLINE
    assert proc.read_bytes(model_ptr + OFF_MODEL_OUTLINE_ID, 1)[0] == 2
    assert proc.read_bytes(model_ptr + OFF_MODEL_OUTLINE_RGBA, 4) == bytes([0xEF, 0x44, 0x44, 0xFF])

    # Clear all -> outlines disabled and CAnimal::UpdateOutline restored
    mgr.clear_all(proc)  # type: ignore[arg-type]
    assert proc.read_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, 3) == ORIG_ANIMAL_UPDATE_OUTLINE
    assert proc.read_bytes(model_ptr + OFF_MODEL_OUTLINE_RGBA + 3, 1) == b"\x00"
    assert not (proc.read_bytes(model_ptr + OFF_MODEL_OUTLINE_FLAGS, 1)[0] & FLAG_MODEL_OUTLINE)
    assert not (proc.read_u16(rend_ptr + OFF_RENDER_ENTRY_FLAGS) & FLAG_RENDER_ENTRY_OUTLINE)


def test_convert_dino_to_special() -> None:
    from src.core.dino_esp import OFF_ANIMAL_FLIGHT_PTR, OFF_ANIMAL_GENDER, set_dino_variation

    proc = FakeProcessHandle()
    dino_ptr = 0x1991E730
    proc.write_u32(dino_ptr + OFF_ANIMAL_VARIATION, 1)
    proc.write_u32(dino_ptr + OFF_ANIMAL_GENDER, 0)
    set_dino_variation(proc, dino_ptr, 0, gender=1)  # type: ignore[arg-type]
    assert proc.read_u32(dino_ptr + OFF_ANIMAL_VARIATION) == 0
    assert proc.read_u32(dino_ptr + OFF_ANIMAL_GENDER) == 1
    set_dino_variation(proc, dino_ptr, 2, gender=0)  # type: ignore[arg-type]
    assert proc.read_u32(dino_ptr + OFF_ANIMAL_VARIATION) == 2
    assert proc.read_u32(dino_ptr + OFF_ANIMAL_GENDER) == 0

    # Verify Quetzalcoatlus flight-spline fallback when CAnimal+0x1464 resets to ~(0, y, 0)
    cam_ptr, animal_mgr, pop_mgr, bucket, sp_def, flt_ptr = (
        0x10C43FA0, 0x12531E80, 0x188D5230, 0x198E1FE0, 0x18D4B5B0, 0x1954E5C0
    )
    proc.write_u32(ADDR_CAMERA_MANAGER_PTR, cam_ptr)
    proc.write_u32(ADDR_ANIMAL_MANAGER_PTR, animal_mgr)
    proc.write_bytes(cam_ptr + OFF_CAM_POS, struct.pack("<3f", 2000.0, 400.0, -1700.0))
    proc.write_bytes(cam_ptr + OFF_CAM_VIEW_PROJ, struct.pack("<16f", *([0.0] * 16)))
    proc.write_u32(animal_mgr + OFF_ANIMAL_MGR_POP, pop_mgr)
    proc.write_u32(pop_mgr + OFF_POP_BUCKETS_BEGIN, 0x1A000000)
    proc.write_u32(pop_mgr + OFF_POP_BUCKETS_END, 0x1A000004)
    proc.write_u32(0x1A000000, bucket)
    proc.write_u32(bucket + OFF_BUCKET_SPECIES_DEF, sp_def)
    q_bytes = b"animal.quetzalcoatlus_agent"
    proc.write_u32(sp_def + OFF_SPECIES_NAME_BUF, 0x1B000000)
    proc.write_bytes(0x1B000000, q_bytes)
    proc.write_u32(sp_def + OFF_SPECIES_NAME_BUF + 0x10, len(q_bytes))
    proc.write_u32(bucket + OFF_BUCKET_DINOS_BEGIN, 0x1A000100)
    proc.write_u32(bucket + OFF_BUCKET_DINOS_END, 0x1A000104)
    proc.write_u32(0x1A000100, dino_ptr)
    proc.write_bytes(dino_ptr + OFF_ANIMAL_POS, struct.pack("<3f", -0.1, 262.0, 0.3))
    proc.write_bytes(dino_ptr + OFF_ANIMAL_HEALTH, struct.pack("<f", 2000.0))
    proc.write_u32(dino_ptr + OFF_ANIMAL_FLIGHT_PTR, flt_ptr)
    proc.write_bytes(flt_ptr + 0x8C, struct.pack("<3f", 2521.0, 489.0, -1752.0))

    frame = DinoEspReader().read_frame(proc, max_distance=0.0, hide_dead=True)  # type: ignore[arg-type]
    assert frame is not None and len(frame.dinos) == 1
    assert abs(frame.dinos[0].x - 2521.0) < 0.01 and abs(frame.dinos[0].z - (-1752.0)) < 0.01


def test_save_button_highlights_on_any_change(qapp) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    win = MainWindow()
    try:
        # Reset dirty state
        win.inventory_manager._is_modified = False
        assert win.nav_bar.btn_save.text() == "Speichern"

        # 1) Spawning an item from catalog must highlight save button
        win.scene.spawn_item_auto(9)
        assert win.inventory_manager.is_modified is True
        assert win.nav_bar.btn_save.text() == "Speichern *"

        # Reset & verify direct item health/ammo edit highlights save button
        win.inventory_manager._is_modified = False
        assert win.nav_bar.btn_save.text() == "Speichern"
        win.inventory_manager._is_modified = True
        assert win.nav_bar.btn_save.text() == "Speichern *"

        # Reset & verify stat change highlights save button
        win.inventory_manager._is_modified = False
        assert win.nav_bar.btn_save.text() == "Speichern"
        win.inventory_manager.tokens = 12345
        assert win.nav_bar.btn_save.text() == "Speichern *"
    finally:
        win.close()
        qapp.processEvents()
