"""Live Dinosaur ESP memory reader & 3D World-to-Screen projection for theHunter: Primal."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import math
import struct
from dataclasses import dataclass
from typing import Optional

from .trainer_memory import MemoryError, ProcessHandle

# Fixed 32-bit manager pointers in thehunterprimal.exe
ADDR_CAMERA_MANAGER_PTR = 0x012631EC
ADDR_ANIMAL_MANAGER_PTR = 0x01263220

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
OFF_ANIMAL_GENDER = 0x1234        # uint32 (0 / 1)
OFF_ANIMAL_VARIATION = 0x128C     # uint32 (1 = normal, >1 = special/rare variation)
OFF_ANIMAL_HEALTH = 0x134C        # float (> 0.0 = alive, <= 0.0 = dead)
OFF_ANIMAL_POS_PREV = 0x1458      # 3x float (X, Y, Z)
OFF_ANIMAL_POS = 0x1464           # 3x float (X, Y, Z)

WORLD_MAP_HALF = 16384.0
WORLD_MAP_SIZE = 32768.0

SPECIAL_COLOR_HEX = "#F59E0B"  # Gold/Amber for special variations
DEAD_COLOR_HEX = "#6B7280"     # Gray for dead dinos (if shown)

# (display_name, color_hex, radius_xz_meters, y_min_offset, y_max_offset)
SPECIES_META: dict[str, tuple[str, str, float, float, float]] = {
    "animal.t_rex_agent": ("T-Rex", "#EF4444", 3.4, -0.2, 4.4),
    "animal.utahraptor_agent": ("Utahraptor", "#F97316", 1.5, -0.1, 2.2),
    "animal.velociraptor_agent": ("Velociraptor", "#FACC15", 1.0, -0.1, 1.5),
    "animal.triceratops_agent": ("Triceratops", "#22C55E", 2.6, -0.2, 3.1),
    "animal.quetzalcoatlus_agent": ("Quetzalcoatlus", "#38BDF8", 2.8, -0.6, 1.8),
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


@dataclass(frozen=True)
class EspFrame:
    camera_pos: tuple[float, float, float]
    view_proj: tuple[float, ...]
    dinos: list[DinoEntry]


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

    def read_frame(
        self,
        proc: ProcessHandle,
        max_distance: float = 0.0,
        hide_dead: bool = False,
        species_filters: Optional[set[str]] = None,
    ) -> Optional[EspFrame]:
        try:
            cam_ptr = proc.read_u32(ADDR_CAMERA_MANAGER_PTR)
            animal_mgr = proc.read_u32(ADDR_ANIMAL_MANAGER_PTR)
            if cam_ptr == 0 or animal_mgr == 0:
                return None

            cam_pos = struct.unpack("<3f", proc.read_bytes(cam_ptr + OFF_CAM_POS, 12))
            view_proj = struct.unpack("<16f", proc.read_bytes(cam_ptr + OFF_CAM_VIEW_PROJ, 64))

            pop_mgr = proc.read_u32(animal_mgr + OFF_ANIMAL_MGR_POP)
            if pop_mgr == 0:
                return EspFrame(camera_pos=cam_pos, view_proj=view_proj, dinos=[])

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
                    except MemoryError:
                        continue
                    is_dead = (not math.isfinite(health)) or (health <= 0.0)
                    if hide_dead and is_dead:
                        continue
                    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
                        continue
                    if abs(x) < 1.0 and abs(z) < 1.0:
                        continue
                    dx, dy, dz = x - cx, y - cy, z - cz
                    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
                    if max_distance > 0.0 and dist > max_distance:
                        continue
                    is_special = False
                    entry_color = DEAD_COLOR_HEX if is_dead else color_hex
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
                        )
                    )

            return EspFrame(camera_pos=cam_pos, view_proj=view_proj, dinos=dinos)
        except MemoryError:
            return None


def teleport_dinos_to_player(
    proc: ProcessHandle,
    species_filters: Optional[set[str]] = None,
    max_distance: float = 0.0,
    include_dead: bool = False,
    forward_distance: float = 20.0,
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
    )
    if frame is None or not frame.dinos:
        return 0

    base_tx = cx + fx * forward_distance
    base_tz = cz + fz * forward_distance

    count = 0
    for idx, dino in enumerate(frame.dinos):
        # Quetzalcoatlus uses CFloatingAnimalController (spline flight) which overrides world pos every frame
        if dino.species_key == "animal.quetzalcoatlus_agent":
            continue
        # Spread multiple dinos in small concentric rings so they don't stack identically
        if idx == 0:
            tx, tz = base_tx, base_tz
        else:
            ring = (idx - 1) // 8 + 1
            angle = ((idx - 1) % 8) * (2.0 * math.pi / 8.0)
            radius = ring * 4.5
            tx = base_tx + math.cos(angle) * radius
            tz = base_tz + math.sin(angle) * radius

        nx = max(0.001, min(0.999, (tx + WORLD_MAP_HALF) / WORLD_MAP_SIZE))
        nz = max(0.001, min(0.999, (WORLD_MAP_HALF - tz) / WORLD_MAP_SIZE))

        norm_ptr = proc.read_u32(dino.ptr + OFF_ANIMAL_POS_NORM_PTR)
        if norm_ptr < 0x10000:
            continue
        proc.write_bytes(norm_ptr, struct.pack("<4f", nx, nz, nx, nz))
        proc.write_bytes(dino.ptr + OFF_ANIMAL_POS_PREV, struct.pack("<3f", tx, cy, tz))
        proc.write_bytes(dino.ptr + OFF_ANIMAL_POS, struct.pack("<3f", tx, cy, tz))
        count += 1

    return count
