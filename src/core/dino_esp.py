"""Live Dinosaur ESP memory reader & 3D World-to-Screen projection for theHunter: Primal."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import math
import struct
from dataclasses import dataclass, field
from typing import Optional

from .trainer_memory import MemoryError, ProcessHandle

# Fixed 32-bit manager pointers in thehunterprimal.exe
ADDR_CAMERA_MANAGER_PTR = 0x012631EC
ADDR_ANIMAL_MANAGER_PTR = 0x01263220
ADDR_CHEST_SPAWN_SYSTEM_PTR = 0x01263244

OFF_CAM_POS = 0x70
OFF_CAM_VIEW_PROJ = 0x100

OFF_ANIMAL_MGR_POP = 0x28
OFF_POP_BUCKETS_BEGIN = 0x30
OFF_POP_BUCKETS_END = 0x34

OFF_BUCKET_SPECIES_DEF = 0x04
OFF_BUCKET_DINOS_BEGIN = 0x30
OFF_BUCKET_DINOS_END = 0x34

OFF_SPECIES_NAME_BUF = 0x10
OFF_SPECIES_NAME_LEN = 0x20

OFF_ANIMAL_POS_NORM_PTR = 0x11FC  # pointer to normalized [0..1] world coords (nx, nz, nx, nz)
OFF_ANIMAL_FLIGHT_PTR = 0x1200    # pointer to Quetzalcoatlus flight-spline state
OFF_ANIMAL_FLAGS = 0x121C         # uint32 bitfield (bit 0x80 = spawned, bit 0x200 = harvested)
FLAG_ANIMAL_HARVESTED = 0x00000200
OFF_ANIMAL_GENDER = 0x1234        # uint32 (0 / 1)
OFF_ANIMAL_RENDER_COMP = 0x126C   # pointer to renderable component (+0x0C -> model container +0xB4)
OFF_ANIMAL_HEALTH = 0x134C        # float (> 0.0 = alive, <= 0.0 = dead)
OFF_ANIMAL_VARIATION = 0x141C     # uint32 (1 = normal/common, 0 or >=2 = rare/special/primal)
OFF_ANIMAL_POS_PREV = 0x1458      # 3x float (X, Y, Z)
OFF_ANIMAL_POS = 0x1464           # 3x float (X, Y, Z)

# Native binocular-spotting outline rendering (CAnimal::UpdateOutline & COutline)
ADDR_ANIMAL_UPDATE_OUTLINE = 0x005E6350
ORIG_ANIMAL_UPDATE_OUTLINE = b"\x55\x8B\xEC"  # push ebp; mov ebp, esp
PATCH_ANIMAL_UPDATE_OUTLINE = b"\xC2\x0C\x00"  # ret 0x0C
OFF_RENDER_COMP_OBJ = 0x0C
OFF_RENDER_OBJ_ENTRY = 0x150       # renderable entry ptr (vtable+0x54 returns [ebx+0x204] = [obj+0x150])
OFF_RENDER_ENTRY_FLAGS = 0x20      # uint16 (bit 0x04 = outline enabled)
FLAG_RENDER_ENTRY_OUTLINE = 0x0004
OFF_MODEL_OUTLINE_THICKNESS = 0x10A  # uint8 outline width (1 = razor thin, ~2-3 = crisp, >20 = thick)
OFF_MODEL_OUTLINE_ID = OFF_MODEL_OUTLINE_THICKNESS  # backwards-compatible alias
OFF_MODEL_OUTLINE_RGBA = 0x10C     # 4x uint8 (R, G, B, A)
OFF_MODEL_OUTLINE_FLAGS = 0x114    # uint8 (bit 0x01 = outline enabled)
FLAG_MODEL_OUTLINE = 0x01
DEFAULT_OUTLINE_THICKNESS = 2

# CChestSpawnSystem / CChestSpawnPoint offsets
OFF_CSS_GROUPS_BEGIN = 0x108
OFF_CSS_GROUPS_END = 0x10C
SIZE_CSS_GROUP = 0x44
OFF_CSS_GROUP_POINTS_BEGIN = 0x30
OFF_CSS_GROUP_POINTS_END = 0x34
SIZE_CSS_POINT = 0x24
OFF_CSS_POINT_SPAWNED = 0x00      # uint8 (1 = spawned)
OFF_CSS_POINT_PTR = 0x14          # CChestSpawnPoint*
OFF_CSS_POINT_CTRL = 0x18         # boost::sp_counted_impl_p* (+0x04 = use_count > 0)
OFF_CHEST_POS = 0x74              # 3x float (X, Y, Z) in 4x4 transform matrix
OFF_CHEST_ITEMS_BEGIN = 0xF0      # std::vector<ChestItem> begin
OFF_CHEST_ITEMS_END = 0xF4        # std::vector<ChestItem> end
SIZE_CHEST_ITEM = 0x28            # 40 bytes per item entry
OFF_CHEST_ITEM_NAME_STR = 0x04    # MSVC8 std::string (+0x00 buf/ptr, +0x10 len, +0x14 cap)
OFF_CHEST_ITEM_ID = 0x1C          # uint32 item_id
OFF_CHEST_ITEM_QTY = 0x24         # int32 stack quantity (> 0 = stack count, -2 = single item)

WORLD_MAP_HALF = 16384.0
WORLD_MAP_SIZE = 32768.0

SPECIAL_COLOR_HEX = "#F59E0B"  # Gold/Amber for special variations
DEAD_COLOR_HEX = "#6B7280"     # Gray for dead dinos (if shown)
CHEST_COLOR_HEX = "#22D3EE"    # Cyan for equipment/supply crates

# (display_name, color_hex, radius_xz_meters, y_min_offset, y_max_offset)
SPECIES_META: dict[str, tuple[str, str, float, float, float]] = {
    "animal.t_rex_agent": ("T-Rex", "#EF4444", 3.4, -0.2, 4.4),
    "animal.utahraptor_agent": ("Utahraptor", "#F97316", 1.5, -0.1, 2.2),
    "animal.velociraptor_agent": ("Velociraptor", "#FACC15", 1.0, -0.1, 1.5),
    "animal.triceratops_agent": ("Triceratops", "#22C55E", 2.6, -0.2, 3.1),
    "animal.quetzalcoatlus_agent": ("Quetzalcoatlus", "#38BDF8", 2.8, -0.6, 1.8),
}

# Valid special/rare variation IDs (+0x141C) per species (1 = normal)
SPECIES_SPECIAL_VARIATIONS: dict[str, tuple[int, ...]] = {
    "animal.t_rex_agent": (0, 2),
    "animal.utahraptor_agent": (0, 2),
    "animal.velociraptor_agent": (0, 2),
    "animal.triceratops_agent": (0, 2),
    "animal.quetzalcoatlus_agent": (0, 2),
}

user32 = ctypes.WinDLL("user32", use_last_error=True)


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class _POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


_WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(_RECT)]
user32.GetClientRect.restype = wintypes.BOOL
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(_POINT)]
user32.ClientToScreen.restype = wintypes.BOOL
user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wintypes.HWND


# Exact (variation, gender) pairs that load a genuinely distinct rare/special 3D skin
# (excluding engine duplicates of the standard Var 1 model).
# gender: 0 = male, 1 = female
SPECIES_SPECIAL_COMBOS: dict[str, tuple[tuple[int, int], ...]] = {
    "animal.t_rex_agent": ((0, 0), (0, 1), (2, 1)),           # t_rex_03 (♂), t_rex_05 Alpha (♀), t_rex_04 (♀)
    "animal.utahraptor_agent": ((0, 0), (2, 1)),              # utahraptor_03 Rotkopf (♂), utahraptor_04 (♀)
    "animal.velociraptor_agent": ((0, 0), (2, 0), (2, 1)),    # velociraptor_04 (♂), velociraptor (♂), velociraptor_05 (♀)
    "animal.triceratops_agent": ((0, 0), (2, 0), (2, 1)),     # triceratops_03 (♂), triceratops_04 (♂), triceratops_02 (♀)
    "animal.quetzalcoatlus_agent": ((0, 1), (2, 0), (2, 1)),  # quetzalcoatlus_03 Melanistisch (♀), _02 (♂), _04 (♀)
}


def is_special_dino(species_key: str, variation: int, gender: int, health: float = 0.0) -> bool:
    """Return True only when (species_key, variation, gender) loads a genuinely special 3D skin (or Alpha boss)."""
    if species_key == "animal.t_rex_agent" and health >= 200000.0:
        return True
    combos = SPECIES_SPECIAL_COMBOS.get(species_key)
    if combos is not None:
        return (variation, gender) in combos
    return variation != 1


@dataclass(frozen=True)
class DinoEntry:
    ptr: int
    species_key: str
    display_name: str
    color_hex: str
    radius_xz: float
    y_min: float
    y_max: float
    x: float
    y: float
    z: float
    distance: float
    variation: int = 1
    is_special: bool = False
    is_dead: bool = False
    gender: int = 0
    health: float = 0.0


@dataclass(frozen=True)
class ChestEntry:
    ptr: int
    x: float
    y: float
    z: float
    distance: float
    items: tuple[str, ...] = ()
    item_entries: tuple[tuple[int, str, int], ...] = ()  # (item_id, name, qty)


@dataclass(frozen=True)
class EspFrame:
    camera_pos: tuple[float, float, float]
    view_proj: tuple[float, ...]
    dinos: list[DinoEntry]
    chests: list[ChestEntry] = field(default_factory=list)
    camera_yaw_deg: float = 0.0


def format_species_name(species_key: str) -> tuple[str, str, float, float, float]:
    """Return (display_name, color_hex, radius_xz, y_min, y_max) for an internal species key."""
    if species_key in SPECIES_META:
        return SPECIES_META[species_key]
    clean = species_key.replace("animal.", "").replace("_agent", "").replace("_", " ").strip().title()
    return (clean or "Dino"), "#A78BFA", 1.8, -0.1, 2.5


def _read_std_string_32(proc: ProcessHandle, base_addr: int) -> str:
    """Read an MSVC x86 SSO std::string stored at base_addr (+0x00 buf/ptr, +0x10 len)."""
    length = proc.read_u32(base_addr + 0x10)
    if length == 0 or length > 128:
        return ""
    if length >= 16:
        ptr = proc.read_u32(base_addr)
        if ptr < 0x10000:
            return ""
        raw = proc.read_bytes(ptr, length)
    else:
        raw = proc.read_bytes(base_addr, length)
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="ignore")


def _read_msvc8_string_from_buf(proc: ProcessHandle, buf: bytes, offset: int) -> str:
    """Decode an MSVC8 std::string (+0x00 buf/ptr, +0x10 len, +0x14 cap) from a pre-read buffer."""
    if offset + 0x18 > len(buf):
        return ""
    length, cap = struct.unpack_from("<II", buf, offset + 0x10)
    if length == 0 or length > 128:
        return ""
    if cap >= 16:
        ptr = struct.unpack_from("<I", buf, offset)[0]
        if ptr < 0x10000:
            return ""
        try:
            raw = proc.read_bytes(ptr, length)
        except MemoryError:
            return ""
    else:
        raw = buf[offset : offset + min(length, 16)]
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip()


def project_world_to_screen(
    x: float,
    y: float,
    z: float,
    view_proj: tuple[float, ...],
    width: int,
    height: int,
) -> Optional[tuple[float, float]]:
    """Project 3D world coordinates using a row-major 4x4 ViewProjection matrix."""
    if width <= 0 or height <= 0 or len(view_proj) != 16:
        return None
    cx = x * view_proj[0] + y * view_proj[4] + z * view_proj[8] + view_proj[12]
    cy = x * view_proj[1] + y * view_proj[5] + z * view_proj[9] + view_proj[13]
    cw = x * view_proj[3] + y * view_proj[7] + z * view_proj[11] + view_proj[15]
    if cw <= 0.1:
        return None
    ndc_x = cx / cw
    ndc_y = cy / cw
    sx = (ndc_x * 0.5 + 0.5) * width
    sy = (0.5 - ndc_y * 0.5) * height
    if sx < -250 or sx > width + 250 or sy < -250 or sy > height + 250:
        return None
    return sx, sy


def project_aabb_screen_rect(
    x: float,
    y: float,
    z: float,
    radius_xz: float,
    y_min: float,
    y_max: float,
    view_proj: tuple[float, ...],
    width: int,
    height: int,
) -> Optional[tuple[float, float, float, float]]:
    """Project all 8 corners of a dino's 3D bounding box and return enclosing (left, top, right, bottom)."""
    xs: list[float] = []
    ys: list[float] = []
    for dx in (-radius_xz, radius_xz):
        for dy in (y_min, y_max):
            for dz in (-radius_xz, radius_xz):
                pt = project_world_to_screen(x + dx, y + dy, z + dz, view_proj, width, height)
                if pt is not None:
                    xs.append(pt[0])
                    ys.append(pt[1])
    if len(xs) < 2:
        return None
    left = max(-100.0, min(xs))
    right = min(width + 100.0, max(xs))
    top = max(-100.0, min(ys))
    bottom = min(height + 100.0, max(ys))
    if right <= left or bottom <= top:
        return None
    return left, top, right, bottom


def find_game_client_rect(pid: int) -> Optional[tuple[int, int, int, int, bool]]:
    """Return (x, y, width, height, is_foreground) for the target process's main window."""
    if not pid:
        return None
    fg_hwnd = user32.GetForegroundWindow()
    result: list[tuple[int, int, int, int, bool]] = []

    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        win_pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(win_pid))
        if win_pid.value != pid:
            return True
        rect = _RECT()
        if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
            return True
        w = int(rect.right - rect.left)
        h = int(rect.bottom - rect.top)
        if w < 200 or h < 200:
            return True
        pt = _POINT(0, 0)
        user32.ClientToScreen(hwnd, ctypes.byref(pt))
        result.append((int(pt.x), int(pt.y), w, h, hwnd == fg_hwnd))
        return False

    proc_cb = _WNDENUMPROC(callback)
    user32.EnumWindows(proc_cb, 0)
    return result[0] if result else None


class DinoEspReader:
    """Reads camera matrix and all spawned dinosaurs from thehunterprimal.exe."""

    def __init__(self) -> None:
        self._species_cache: dict[int, tuple[str, str, str, float, float, float]] = {}

    def clear_cache(self) -> None:
        self._species_cache.clear()

    def _read_chests(
        self,
        proc: ProcessHandle,
        cam_pos: tuple[float, float, float],
        max_distance: float,
    ) -> list[ChestEntry]:
        """Read all currently spawned, non-empty loot crates from CChestSpawnSystem."""
        try:
            css_ptr = proc.read_u32(ADDR_CHEST_SPAWN_SYSTEM_PTR)
            if css_ptr < 0x10000:
                return []
            g_begin = proc.read_u32(css_ptr + OFF_CSS_GROUPS_BEGIN)
            g_end = proc.read_u32(css_ptr + OFF_CSS_GROUPS_END)
            if g_begin < 0x10000 or g_end <= g_begin or (g_end - g_begin) > 512 * SIZE_CSS_GROUP:
                return []
            groups_raw = proc.read_bytes(g_begin, g_end - g_begin)
        except MemoryError:
            return []

        cx, cy, cz = cam_pos
        chests: list[ChestEntry] = []
        g_count = len(groups_raw) // SIZE_CSS_GROUP

        for gi in range(g_count):
            g_off = gi * SIZE_CSS_GROUP
            p_begin, p_end = struct.unpack_from("<II", groups_raw, g_off + OFF_CSS_GROUP_POINTS_BEGIN)
            if p_begin < 0x10000 or p_end <= p_begin or (p_end - p_begin) > 256 * SIZE_CSS_POINT:
                continue
            try:
                pts_raw = proc.read_bytes(p_begin, p_end - p_begin)
            except MemoryError:
                continue

            p_count = len(pts_raw) // SIZE_CSS_POINT
            for pi in range(p_count):
                p_off = pi * SIZE_CSS_POINT
                if pts_raw[p_off + OFF_CSS_POINT_SPAWNED] != 1:
                    continue
                sp_ptr, sp_ctrl = struct.unpack_from("<II", pts_raw, p_off + OFF_CSS_POINT_PTR)
                if sp_ptr < 0x10000 or sp_ctrl < 0x10000:
                    continue
                try:
                    if proc.read_u32(sp_ctrl + 4) == 0:
                        continue
                    x, y, z = struct.unpack("<3f", proc.read_bytes(sp_ptr + OFF_CHEST_POS, 12))
                except MemoryError:
                    continue

                if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
                    continue
                if abs(x) < 1.0 and abs(z) < 1.0:
                    continue
                dist = math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
                if max_distance > 0.0 and dist > max_distance:
                    continue

                try:
                    i_begin, i_end = struct.unpack("<II", proc.read_bytes(sp_ptr + OFF_CHEST_ITEMS_BEGIN, 8))
                except MemoryError:
                    continue
                if i_begin < 0x10000 or i_end <= i_begin or (i_end - i_begin) > 64 * SIZE_CHEST_ITEM:
                    continue
                try:
                    items_raw = proc.read_bytes(i_begin, i_end - i_begin)
                except MemoryError:
                    continue

                items_list: list[str] = []
                entries_list: list[tuple[int, str, int]] = []
                i_count = len(items_raw) // SIZE_CHEST_ITEM
                for ki in range(i_count):
                    it_off = ki * SIZE_CHEST_ITEM
                    name = _read_msvc8_string_from_buf(proc, items_raw, it_off + OFF_CHEST_ITEM_NAME_STR)
                    if not name:
                        continue
                    item_id = struct.unpack_from("<I", items_raw, it_off + OFF_CHEST_ITEM_ID)[0]
                    qty = struct.unpack_from("<i", items_raw, it_off + OFF_CHEST_ITEM_QTY)[0]
                    if 0 < qty < 10000:
                        items_list.append(f"{name} x{qty}")
                        entries_list.append((item_id, name, qty))
                    else:
                        items_list.append(name)
                        entries_list.append((item_id, name, 1))

                if not items_list:
                    continue

                chests.append(
                    ChestEntry(
                        ptr=sp_ptr,
                        x=x,
                        y=y,
                        z=z,
                        distance=dist,
                        items=tuple(items_list),
                        item_entries=tuple(entries_list),
                    )
                )

        return chests

    def read_frame(
        self,
        proc: ProcessHandle,
        max_distance: float = 0.0,
        hide_dead: bool = False,
        species_filters: Optional[set[str]] = None,
        only_special: bool = False,
        show_chests: bool = False,
    ) -> Optional[EspFrame]:
        try:
            cam_ptr = proc.read_u32(ADDR_CAMERA_MANAGER_PTR)
            animal_mgr = proc.read_u32(ADDR_ANIMAL_MANAGER_PTR)
            if cam_ptr == 0 or animal_mgr == 0:
                return None

            cam_pos = struct.unpack("<3f", proc.read_bytes(cam_ptr + OFF_CAM_POS, 12))
            view_proj = struct.unpack("<16f", proc.read_bytes(cam_ptr + OFF_CAM_VIEW_PROJ, 64))
            camera_yaw_deg = 0.0
            try:
                back_x, _back_y, back_z = struct.unpack("<3f", proc.read_bytes(cam_ptr + 0x60, 12))
                if math.isfinite(back_x) and math.isfinite(back_z) and (abs(back_x) > 1e-4 or abs(back_z) > 1e-4):
                    # Forward = (-back_x, -back_z); map +X=East, +Z=South, 0 deg = North (-Z)
                    camera_yaw_deg = math.degrees(math.atan2(-back_x, back_z))
            except MemoryError:
                pass

            pop_mgr = proc.read_u32(animal_mgr + OFF_ANIMAL_MGR_POP)
            if pop_mgr == 0:
                return EspFrame(camera_pos=cam_pos, view_proj=view_proj, dinos=[], camera_yaw_deg=camera_yaw_deg)

            b_begin = proc.read_u32(pop_mgr + OFF_POP_BUCKETS_BEGIN)
            b_end = proc.read_u32(pop_mgr + OFF_POP_BUCKETS_END)
            if b_begin == 0 or b_end <= b_begin or (b_end - b_begin) > 64 * 4:
                return EspFrame(camera_pos=cam_pos, view_proj=view_proj, dinos=[])

            bucket_ptrs = struct.unpack(
                f"<{(b_end - b_begin) // 4}I",
                proc.read_bytes(b_begin, b_end - b_begin),
            )

            cx, cy, cz = cam_pos
            dinos: list[DinoEntry] = []

            for bucket in bucket_ptrs:
                if bucket < 0x10000:
                    continue
                sp_def = proc.read_u32(bucket + OFF_BUCKET_SPECIES_DEF)
                if sp_def not in self._species_cache:
                    sp_key = _read_std_string_32(proc, sp_def + OFF_SPECIES_NAME_BUF) if sp_def else ""
                    disp_name, color_hex, r_xz, y_min, y_max = format_species_name(sp_key)
                    self._species_cache[sp_def] = (sp_key, disp_name, color_hex, r_xz, y_min, y_max)
                sp_key, disp_name, color_hex, r_xz, y_min, y_max = self._species_cache[sp_def]
                if species_filters is not None and sp_key not in species_filters:
                    continue

                d_begin = proc.read_u32(bucket + OFF_BUCKET_DINOS_BEGIN)
                d_end = proc.read_u32(bucket + OFF_BUCKET_DINOS_END)
                if d_begin == 0 or d_end <= d_begin or (d_end - d_begin) > 1024 * 4:
                    continue

                count = (d_end - d_begin) // 4
                dino_ptrs = struct.unpack(f"<{count}I", proc.read_bytes(d_begin, count * 4))

                for d_ptr in dino_ptrs:
                    if d_ptr < 0x10000:
                        continue
                    try:
                        x, y, z = struct.unpack("<3f", proc.read_bytes(d_ptr + OFF_ANIMAL_POS, 12))
                        variation = proc.read_u32(d_ptr + OFF_ANIMAL_VARIATION)
                        health = proc.read_float(d_ptr + OFF_ANIMAL_HEALTH)
                        flags = proc.read_u32(d_ptr + OFF_ANIMAL_FLAGS)
                        gender = proc.read_u32(d_ptr + OFF_ANIMAL_GENDER)
                    except MemoryError:
                        continue
                    is_dead = (not math.isfinite(health)) or (health <= 0.0)
                    safe_hp = 0.0 if is_dead else float(health)
                    is_harvested = bool(flags & FLAG_ANIMAL_HARVESTED)
                    if is_dead and is_harvested:
                        continue
                    if hide_dead and is_dead:
                        continue
                    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
                        continue
                    if abs(x) < 1.0 and abs(z) < 1.0:
                        # Quetzalcoatlus resets CAnimal+0x1464 to ~(0, y, 0) when its flight spline
                        # activates; read the live flying coordinates from flight_ptr + 0x8C instead.
                        if sp_key == "animal.quetzalcoatlus_agent":
                            try:
                                flt_ptr = proc.read_u32(d_ptr + OFF_ANIMAL_FLIGHT_PTR)
                                if flt_ptr >= 0x10000:
                                    fx, fy, fz = struct.unpack("<3f", proc.read_bytes(flt_ptr + 0x8C, 12))
                                    if (
                                        math.isfinite(fx)
                                        and math.isfinite(fy)
                                        and math.isfinite(fz)
                                        and (abs(fx) >= 1.0 or abs(fz) >= 1.0)
                                    ):
                                        x, y, z = fx, fy, fz
                            except MemoryError:
                                pass
                    if abs(x) < 1.0 and abs(z) < 1.0:
                        continue
                    dx, dy, dz = x - cx, y - cy, z - cz
                    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
                    if max_distance > 0.0 and dist > max_distance:
                        continue
                    is_special = is_special_dino(sp_key, variation, gender, safe_hp)
                    if only_special and not is_special:
                        continue
                    entry_color = DEAD_COLOR_HEX if is_dead else (SPECIAL_COLOR_HEX if is_special else color_hex)
                    dinos.append(
                        DinoEntry(
                            ptr=d_ptr,
                            species_key=sp_key,
                            display_name=disp_name,
                            color_hex=entry_color,
                            radius_xz=r_xz,
                            y_min=y_min,
                            y_max=y_max,
                            x=x,
                            y=y,
                            z=z,
                            distance=dist,
                            variation=variation,
                            is_special=is_special,
                            is_dead=is_dead,
                            gender=gender,
                            health=safe_hp,
                        )
                    )

            chests = self._read_chests(proc, cam_pos, max_distance) if show_chests else []
            return EspFrame(
                camera_pos=cam_pos,
                view_proj=view_proj,
                dinos=dinos,
                chests=chests,
                camera_yaw_deg=camera_yaw_deg,
            )
        except MemoryError:
            return None


def _teleport_quetzalcoatlus_flight(
    proc: ProcessHandle, dino_ptr: int, tx: float, ty: float, tz: float
) -> None:
    """Shift a Quetzalcoatlus's flight-spline waypoints, cached points, and transform to (tx, ty, tz)."""
    flt_ptr = proc.read_u32(dino_ptr + OFF_ANIMAL_FLIGHT_PTR)
    if flt_ptr < 0x10000:
        return

    cur_x, cur_y, cur_z = struct.unpack("<3f", proc.read_bytes(flt_ptr + 0x8C, 12))
    if not (math.isfinite(cur_x) and math.isfinite(cur_y) and math.isfinite(cur_z)):
        return
    dx, dy, dz = tx - cur_x, ty - cur_y, tz - cur_z

    # Shift all spline control points (std::vector<vec4> at +0x1C..+0x20, 16 bytes per point)
    vec_begin = proc.read_u32(flt_ptr + 0x1C)
    vec_end = proc.read_u32(flt_ptr + 0x20)
    if vec_begin >= 0x10000 and vec_end > vec_begin and (vec_end - vec_begin) <= 256 * 16:
        num_pts = (vec_end - vec_begin) // 16
        raw = proc.read_bytes(vec_begin, num_pts * 16)
        shifted = bytearray()
        for i in range(num_pts):
            px, py, pz, pw = struct.unpack_from("<4f", raw, i * 16)
            shifted.extend(struct.pack("<4f", px + dx, py + dy, pz + dz, pw))
        proc.write_bytes(vec_begin, bytes(shifted))

    # Shift flight bounding box (+0x4C min, +0x58 max) and cached spline points (+0x68, +0x74, +0x80)
    for vec3_off in (0x4C, 0x58, 0x68, 0x74, 0x80):
        vx, vy, vz = struct.unpack("<3f", proc.read_bytes(flt_ptr + vec3_off, 12))
        proc.write_bytes(flt_ptr + vec3_off, struct.pack("<3f", vx + dx, vy + dy, vz + dz))

    # Update current flight position (+0x8C) and 4x4 transform matrix translation (+0xD8)
    new_pos = struct.pack("<3f", tx, ty, tz)
    proc.write_bytes(flt_ptr + 0x8C, new_pos)
    proc.write_bytes(flt_ptr + 0xD8, new_pos)


def teleport_dinos_to_player(
    proc: ProcessHandle,
    species_filters: Optional[set[str]] = None,
    max_distance: float = 0.0,
    include_dead: bool = False,
    forward_distance: float = 20.0,
    only_special: bool = False,
) -> int:
    """Teleport all ESP-selected dinosaurs to a spot in front of the player's camera."""
    cam_ptr = proc.read_u32(ADDR_CAMERA_MANAGER_PTR)
    if cam_ptr == 0:
        raise MemoryError("CCameraManager nicht initialisiert.")

    cx, cy, cz = struct.unpack("<3f", proc.read_bytes(cam_ptr + OFF_CAM_POS, 12))
    # Row 2 (+0x60, +0x68) points backward from camera view direction
    bx, _by, bz = struct.unpack("<3f", proc.read_bytes(cam_ptr + 0x60, 12))
    horiz_len = math.hypot(bx, bz)
    if horiz_len > 1e-4:
        fx, fz = -bx / horiz_len, -bz / horiz_len
    else:
        fx, fz = 0.0, -1.0

    reader = DinoEspReader()
    frame = reader.read_frame(
        proc,
        max_distance=max_distance,
        hide_dead=not include_dead,
        species_filters=species_filters,
        only_special=only_special,
    )
    if frame is None or not frame.dinos:
        return 0

    base_tx = cx + fx * forward_distance
    base_tz = cz + fz * forward_distance

    count = 0
    for idx, dino in enumerate(frame.dinos):
        # Spread multiple dinos in small concentric rings so they don't stack identically
        if idx == 0:
            tx, tz = base_tx, base_tz
        else:
            ring = (idx - 1) // 8 + 1
            angle = ((idx - 1) % 8) * (2.0 * math.pi / 8.0)
            radius = ring * 4.5
            tx = base_tx + math.cos(angle) * radius
            tz = base_tz + math.sin(angle) * radius

        is_quetzal = dino.species_key == "animal.quetzalcoatlus_agent"
        ty = (cy + 6.0) if is_quetzal else cy

        if is_quetzal:
            _teleport_quetzalcoatlus_flight(proc, dino.ptr, tx, ty, tz)

        nx = max(0.001, min(0.999, (tx + WORLD_MAP_HALF) / WORLD_MAP_SIZE))
        nz = max(0.001, min(0.999, (WORLD_MAP_HALF - tz) / WORLD_MAP_SIZE))

        norm_ptr = proc.read_u32(dino.ptr + OFF_ANIMAL_POS_NORM_PTR)
        if norm_ptr >= 0x10000:
            proc.write_bytes(norm_ptr, struct.pack("<4f", nx, nz, nx, nz))
        proc.write_bytes(dino.ptr + OFF_ANIMAL_POS_PREV, struct.pack("<3f", tx, ty, tz))
        proc.write_bytes(dino.ptr + OFF_ANIMAL_POS, struct.pack("<3f", tx, ty, tz))
        count += 1

    return count


def unlock_trex_alpha_skin(proc: ProcessHandle) -> bool:
    """Patch normal T-Rex species_def Var 0 Female ('t_rex_02_male.cdoll') -> 't_rex_05_male.cdoll'.

    In theHunter: Primal, the normal T-Rex population bucket duplicates 't_rex_02_male.cdoll'
    on both Var 0 Female and Var 1 Female, while 't_rex_05_male.cdoll' (the 350k HP egg/Mama T-Rex)
    is normally restricted to a separate 1-slot rare bucket. Both strings are 19 bytes long (cap 31),
    so patching Var 0 Female in-place lets any normal T-Rex spawn with the Alpha/Mama t_rex_05 model
    while Var 1 Female still keeps t_rex_02.
    """
    try:
        mgr = proc.read_u32(ADDR_ANIMAL_MANAGER_PTR)
        if mgr < 0x10000:
            return False
        pop = proc.read_u32(mgr + OFF_ANIMAL_MGR_POP)
        if pop < 0x10000:
            return False
        b_beg = proc.read_u32(pop + OFF_POP_BUCKETS_BEGIN)
        b_end = proc.read_u32(pop + OFF_POP_BUCKETS_END)
        if b_beg < 0x10000 or b_end <= b_beg or (b_end - b_beg) > 0x1000:
            return False

        patched = False
        for ptr_addr in range(b_beg, b_end, 4):
            bucket = proc.read_u32(ptr_addr)
            if bucket < 0x10000:
                continue
            spdef = proc.read_u32(bucket + OFF_BUCKET_SPECIES_DEF)
            if spdef < 0x10000:
                continue
            sp_len = proc.read_u32(spdef + OFF_SPECIES_NAME_LEN)
            sp_cap = proc.read_u32(spdef + OFF_SPECIES_NAME_LEN + 4)
            if sp_len <= 0 or sp_len > 64:
                continue
            name_ptr = proc.read_u32(spdef + OFF_SPECIES_NAME_BUF) if sp_cap >= 16 else (spdef + OFF_SPECIES_NAME_BUF)
            if name_ptr < 0x10000:
                continue
            sp_name = proc.read_bytes(name_ptr, sp_len).decode("ascii", errors="ignore")
            if sp_name != "animal.t_rex_agent":
                continue

            vec_beg = proc.read_u32(spdef + 0x2C)
            vec_end = proc.read_u32(spdef + 0x30)
            # Normal T-Rex bucket has 3 variation entries * 68 bytes = 204 bytes
            if vec_beg < 0x10000 or (vec_end - vec_beg) < 204:
                continue

            # Var 0 Female std::string sits at vec_beg + 0x20
            str_obj = vec_beg + 0x20
            s_len = proc.read_u32(str_obj + 0x10)
            s_cap = proc.read_u32(str_obj + 0x14)
            if s_len != 19 or s_cap < 19:
                continue
            s_buf = proc.read_u32(str_obj) if s_cap >= 16 else str_obj
            if s_buf < 0x10000:
                continue
            cur = proc.read_bytes(s_buf, 19)
            if cur == b"t_rex_05_male.cdoll":
                patched = True
            elif cur == b"t_rex_02_male.cdoll":
                proc.write_bytes(s_buf, b"t_rex_05_male.cdoll")
                patched = True
        return patched
    except MemoryError:
        return False


def set_dino_gender(proc: ProcessHandle, dino_ptr: int, gender: int) -> None:
    """Write gender (+0x1234: 0 = male, 1 = female) to a CAnimal."""
    if dino_ptr < 0x10000:
        raise MemoryError("Ungültiger Dino-Pointer.")
    proc.write_bytes(dino_ptr + OFF_ANIMAL_GENDER, struct.pack("<I", 1 if int(gender) else 0))


def set_dino_variation(
    proc: ProcessHandle,
    dino_ptr: int,
    variation: int,
    gender: Optional[int] = None,
    species_key: Optional[str] = None,
) -> None:
    """Write a specific variation ID (+0x141C: 1 = normal, 0/2 = special) and optional gender (+0x1234)."""
    if dino_ptr < 0x10000:
        raise MemoryError("Ungültiger Dino-Pointer.")
    if int(variation) == 0 and gender == 1 and species_key in (None, "animal.t_rex_agent"):
        unlock_trex_alpha_skin(proc)
    proc.write_bytes(dino_ptr + OFF_ANIMAL_VARIATION, struct.pack("<I", int(variation) & 0xFFFFFFFF))
    if gender is not None:
        set_dino_gender(proc, dino_ptr, gender)


def convert_dinos_to_special(
    proc: ProcessHandle,
    species_filters: Optional[set[str]] = None,
    max_distance: float = 0.0,
    target_variation: Optional[int] = None,
    target_gender: Optional[int] = None,
) -> int:
    """Convert selected alive dinosaurs to a target variation (+0x141C) and optional gender (+0x1234)."""
    reader = DinoEspReader()
    frame = reader.read_frame(
        proc,
        max_distance=max_distance,
        hide_dead=True,
        species_filters=species_filters,
        only_special=False,
    )
    if frame is None or not frame.dinos:
        return 0

    converted = 0
    for idx, dino in enumerate(frame.dinos):
        if target_variation is not None:
            var = int(target_variation)
            gen = target_gender
        else:
            if dino.is_special and target_gender is None:
                continue
            combos = SPECIES_SPECIAL_COMBOS.get(dino.species_key)
            if combos:
                # Prefer a real special combo matching the dino's current gender if available
                preferred = [c for c in combos if c[1] == (target_gender if target_gender is not None else dino.gender)]
                pool = preferred if preferred else list(combos)
                var, gen = pool[idx % len(pool)]
            else:
                valid = SPECIES_SPECIAL_VARIATIONS.get(dino.species_key, (0, 2))
                if not valid:
                    continue
                var = valid[idx % len(valid)]
                gen = target_gender
        try:
            set_dino_variation(proc, dino.ptr, var, gender=gen, species_key=dino.species_key)
            converted += 1
        except MemoryError:
            continue
    return converted


def _hex_to_rgb(color_hex: str) -> tuple[int, int, int]:
    """Convert '#RRGGBB' to (R, G, B) integers in 0..255."""
    s = color_hex.lstrip("#")
    if len(s) != 6:
        return (255, 255, 255)
    try:
        return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        return (255, 255, 255)


class DinoOutlineManager:
    """Applies native 3D engine outlines (binocular silhouette shader) to dinosaurs."""

    def __init__(self) -> None:
        self._patched_pid: Optional[int] = None
        # dino_ptr -> (rend_entry_ptr, model_ptr, thickness, (r, g, b, a))
        self._outlined: dict[int, tuple[int, int, int, tuple[int, int, int, int]]] = {}

    def _ensure_patched(self, proc: ProcessHandle) -> bool:
        pid = getattr(proc, "pid", 0)
        if self._patched_pid == pid:
            return True
        try:
            cur = proc.read_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, len(ORIG_ANIMAL_UPDATE_OUTLINE))
            if cur == ORIG_ANIMAL_UPDATE_OUTLINE:
                proc.write_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, PATCH_ANIMAL_UPDATE_OUTLINE)
                self._patched_pid = pid
                return True
            if cur == PATCH_ANIMAL_UPDATE_OUTLINE:
                self._patched_pid = pid
                return True
        except MemoryError:
            return False
        return False

    @staticmethod
    def _resolve_model_ptrs(proc: ProcessHandle, dino_ptr: int) -> Optional[tuple[int, int]]:
        """Resolve (renderable_entry_ptr, model_ptr) for a loaded CAnimal, or None if unstreamed."""
        try:
            comp = proc.read_u32(dino_ptr + OFF_ANIMAL_RENDER_COMP)
            if comp < 0x10000:
                return None
            obj = proc.read_u32(comp + OFF_RENDER_COMP_OBJ)
            if obj < 0x10000:
                return None
            rend = proc.read_u32(obj + OFF_RENDER_OBJ_ENTRY)
            if rend < 0x10000:
                return None
            model = proc.read_u32(rend)
            if model < 0x10000:
                return None
            return rend, model
        except MemoryError:
            return None

    @staticmethod
    def _write_outline(
        proc: ProcessHandle,
        rend: int,
        model: int,
        thickness: int,
        rgba: tuple[int, int, int, int],
    ) -> None:
        r, g, b, a = rgba
        t = max(1, min(255, int(thickness)))
        w20 = proc.read_u16(rend + OFF_RENDER_ENTRY_FLAGS)
        if not (w20 & FLAG_RENDER_ENTRY_OUTLINE):
            proc.write_bytes(rend + OFF_RENDER_ENTRY_FLAGS, struct.pack("<H", w20 | FLAG_RENDER_ENTRY_OUTLINE))
        b114 = proc.read_bytes(model + OFF_MODEL_OUTLINE_FLAGS, 1)[0]
        if not (b114 & FLAG_MODEL_OUTLINE):
            proc.write_bytes(model + OFF_MODEL_OUTLINE_FLAGS, bytes([b114 | FLAG_MODEL_OUTLINE]))
        proc.write_bytes(model + OFF_MODEL_OUTLINE_THICKNESS, bytes([t, 0xFF, r, g, b, a]))

    @staticmethod
    def _clear_outline(proc: ProcessHandle, rend: int, model: int) -> None:
        try:
            proc.write_bytes(model + OFF_MODEL_OUTLINE_RGBA + 3, b"\x00")
            b114 = proc.read_bytes(model + OFF_MODEL_OUTLINE_FLAGS, 1)[0]
            if b114 & FLAG_MODEL_OUTLINE:
                proc.write_bytes(model + OFF_MODEL_OUTLINE_FLAGS, bytes([b114 & ~FLAG_MODEL_OUTLINE]))
            w20 = proc.read_u16(rend + OFF_RENDER_ENTRY_FLAGS)
            if w20 & FLAG_RENDER_ENTRY_OUTLINE:
                proc.write_bytes(
                    rend + OFF_RENDER_ENTRY_FLAGS, struct.pack("<H", w20 & ~FLAG_RENDER_ENTRY_OUTLINE)
                )
        except MemoryError:
            pass

    def sync(
        self,
        proc: ProcessHandle,
        dinos: list[DinoEntry],
        thickness: int = DEFAULT_OUTLINE_THICKNESS,
    ) -> int:
        """Enable/update native 3D outlines for all dinos in list and clear outlines for removed ones."""
        if not self._ensure_patched(proc):
            return 0

        base_thickness = max(1, min(50, int(thickness)))
        active_ptrs = {d.ptr for d in dinos}
        for old_ptr in list(self._outlined.keys()):
            if old_ptr not in active_ptrs:
                rend, model, _, _ = self._outlined.pop(old_ptr)
                self._clear_outline(proc, rend, model)

        applied = 0
        for dino in dinos:
            ptrs = self._resolve_model_ptrs(proc, dino.ptr)
            if ptrs is None:
                prev = self._outlined.pop(dino.ptr, None)
                if prev is not None:
                    self._clear_outline(proc, prev[0], prev[1])
                continue

            rend, model = ptrs
            r, g, b = _hex_to_rgb(dino.color_hex)
            a = 180 if dino.is_dead else 255
            rgba = (r, g, b, a)
            dino_thickness = min(50, base_thickness + 1) if (dino.is_special and not dino.is_dead) else base_thickness
            prev = self._outlined.get(dino.ptr)
            if prev != (rend, model, dino_thickness, rgba):
                try:
                    self._write_outline(proc, rend, model, dino_thickness, rgba)
                    self._outlined[dino.ptr] = (rend, model, dino_thickness, rgba)
                except MemoryError:
                    continue
            applied += 1

        return applied

    def clear_all(self, proc: Optional[ProcessHandle]) -> None:
        """Disable all active native outlines and restore CAnimal::UpdateOutline."""
        if proc is not None and (not hasattr(proc, "is_alive") or proc.is_alive()):
            for rend, model, _, _ in list(self._outlined.values()):
                self._clear_outline(proc, rend, model)
            pid = getattr(proc, "pid", 0)
            if self._patched_pid == pid:
                try:
                    cur = proc.read_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, len(PATCH_ANIMAL_UPDATE_OUTLINE))
                    if cur == PATCH_ANIMAL_UPDATE_OUTLINE:
                        proc.write_bytes(ADDR_ANIMAL_UPDATE_OUTLINE, ORIG_ANIMAL_UPDATE_OUTLINE)
                except MemoryError:
                    pass
        self._outlined.clear()
        self._patched_pid = None
