"""Live Time-of-Day and Weather memory controls for theHunter: Primal (32-bit)."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from typing import Optional

from .trainer_memory import MemoryError, ProcessHandle

# Fixed 32-bit manager pointers in thehunterprimal.exe
ADDR_WORLD_TIME_PTR = 0x012631F4
ADDR_PHYSICS_SYSTEM_PTR = 0x01263200
ADDR_CHAR_MANAGER_PTR = 0x01263208
ADDR_TERRAIN_MAP_PTR = 0x01263214
ADDR_LANDSCAPE_MANAGER_PTR = 0x01263230

# CCharacterManager -> CPlayer -> CCharacter -> HunterMate -> Map Marker offsets
OFF_CHAR_MGR_PLAYERS = 0x78
OFF_PLAYER_CHAR_SUB = 0x1C        # CCharacter base sub-object (+0x100 -> CPfxCharacterInstance)
OFF_PLAYER_CHAR_FULL = 0x15D4     # CCharacter* (+0x480 -> CInventory)
OFF_CHAR_SUB_PFX = 0x100          # CPfxCharacterInstance*
OFF_PFX_CHAR_PROXY = 0x84         # hkpCharacterProxy*
OFF_PROXY_VELOCITY = 0x10         # 3x float velocity
OFF_PROXY_PHANTOM = 0x30          # hkpShapePhantom*
OFF_PHANTOM_MOTION = 0x18         # hkMotionState*
OFF_MOTION_POS = 0x30             # 3x float local physics position
OFF_PHYSICS_ORIGIN = 0x30         # 3x float world-to-physics origin offset

OFF_CHAR_INVENTORY = 0x480        # CInventory*
OFF_INV_HUNTERMATE = 0x34         # CHunterMate*
OFF_HM_MAP_WIDGET = 0x13C         # Map widget*
OFF_MAP_FOW_LAST_POS = 0x53C      # 3x float last player pos for FOW update
OFF_MAP_FOW_BITMASK_PTR = 0x54C   # pointer to 512-byte (64x64) Fog-of-War bitmask
MAP_FOW_BITMASK_BYTES = 512       # 64 * 64 / 8
OFF_MAP_MARKER_VEC = 0x6FC        # vector header (+0x04 begin, +0x08 end of Marker*)
OFF_MARKER_POS = 0x04             # 3x float (X, Y, Z)
OFF_MARKER_ACTIVE = 0x2C          # uint8 (1 = active)
OFF_MARKER_ORDER = 0xC8           # uint32 (increasing placement counter)

# CTerrainMap 512x512 uint16 global heightmap
OFF_TERRAIN_HEIGHTMAP = 0x331008
TERRAIN_HM_RES = 512
TERRAIN_WORLD_SIZE = 32768.0
TERRAIN_WORLD_HALF = 16384.0
TERRAIN_HEIGHT_SCALE = 2200.0

# CWorldTime offsets
OFF_WORLD_TIME_HOURS = 0x20       # float [0.0 .. 24.0)
OFF_WORLD_TIME_SCALE = 0x24       # float (default 12.0, 0.0 = frozen)
DEFAULT_WORLD_TIME_SCALE = 12.0

# CLandscapeManager -> Sky (+0x2C) -> WeatherObject (+0xDE8)
OFF_LANDSCAPE_SKY_PTR = 0x2C
OFF_SKY_WEATHER_PTR = 0xDE8

# WeatherObject offsets
OFF_WEATHER_TIME = 0x1B8          # float (ticking weather simulation clock)
OFF_WEATHER_SEVERITY = 0x1C0      # float (0.0 = clear/sunny, 1.0 = normal, 2.0 = heavy storm)
OFF_WEATHER_TARGET_SEV = 0x1D4    # float (lerp target for severity transitions)
OFF_WEATHER_TRANS_TIME = 0x1D8    # float (remaining transition time in seconds)
OFF_WEATHER_TRANS_ACTIVE = 0x222  # uint8 (1 = lerping severity, 0 = hold)


@dataclass(frozen=True)
class LiveWorldEnv:
    time_of_day: float
    time_scale: float
    weather_severity: float
    weather_time: float


def _resolve_weather_ptr(proc: ProcessHandle) -> int:
    lm_ptr = proc.read_u32(ADDR_LANDSCAPE_MANAGER_PTR)
    if lm_ptr < 0x10000:
        return 0
    sky_ptr = proc.read_u32(lm_ptr + OFF_LANDSCAPE_SKY_PTR)
    if sky_ptr < 0x10000:
        return 0
    w_ptr = proc.read_u32(sky_ptr + OFF_SKY_WEATHER_PTR)
    return w_ptr if w_ptr >= 0x10000 else 0


def read_live_world_env(proc: ProcessHandle) -> Optional[LiveWorldEnv]:
    """Read live time of day, time scale, and weather severity from the running game."""
    try:
        wt_ptr = proc.read_u32(ADDR_WORLD_TIME_PTR)
        if wt_ptr < 0x10000:
            return None
        tod = proc.read_float(wt_ptr + OFF_WORLD_TIME_HOURS)
        scale = proc.read_float(wt_ptr + OFF_WORLD_TIME_SCALE)
        if not math.isfinite(tod):
            tod = 12.0
        if not math.isfinite(scale):
            scale = DEFAULT_WORLD_TIME_SCALE

        sev = 1.0
        wtime = 0.0
        w_ptr = _resolve_weather_ptr(proc)
        if w_ptr >= 0x10000:
            raw_sev = proc.read_float(w_ptr + OFF_WEATHER_SEVERITY)
            raw_wt = proc.read_float(w_ptr + OFF_WEATHER_TIME)
            if math.isfinite(raw_sev):
                sev = raw_sev
            if math.isfinite(raw_wt):
                wtime = raw_wt

        return LiveWorldEnv(
            time_of_day=max(0.0, min(24.0, tod)),
            time_scale=scale,
            weather_severity=max(0.0, min(2.5, sev)),
            weather_time=wtime,
        )
    except MemoryError:
        return None


def set_live_time_of_day(proc: ProcessHandle, hours: float) -> None:
    """Set the live in-game time of day in hours [0.0 .. 24.0)."""
    wt_ptr = proc.read_u32(ADDR_WORLD_TIME_PTR)
    if wt_ptr < 0x10000:
        raise MemoryError("CWorldTime nicht initialisiert (bist du in einer Spielwelt?).")
    clamped = float(hours) % 24.0
    proc.write_float(wt_ptr + OFF_WORLD_TIME_HOURS, clamped)


def set_live_time_frozen(proc: ProcessHandle, frozen: bool) -> None:
    """Freeze (scale=0.0) or resume (scale=12.0) the in-game day/night cycle."""
    wt_ptr = proc.read_u32(ADDR_WORLD_TIME_PTR)
    if wt_ptr < 0x10000:
        raise MemoryError("CWorldTime nicht initialisiert.")
    proc.write_float(wt_ptr + OFF_WORLD_TIME_SCALE, 0.0 if frozen else DEFAULT_WORLD_TIME_SCALE)


def set_live_weather_severity(proc: ProcessHandle, severity: float) -> None:
    """Set the live weather severity (0.0 = clear/sunny, 1.0 = normal, 2.0 = heavy storm)."""
    w_ptr = _resolve_weather_ptr(proc)
    if w_ptr < 0x10000:
        raise MemoryError("Wetter-System nicht initialisiert (bist du in einer Spielwelt?).")
    val = max(0.0, min(2.5, float(severity)))
    proc.write_float(w_ptr + OFF_WEATHER_SEVERITY, val)
    proc.write_float(w_ptr + OFF_WEATHER_TARGET_SEV, val)
    proc.write_float(w_ptr + OFF_WEATHER_TRANS_TIME, 0.0)
    proc.write_bytes(w_ptr + OFF_WEATHER_TRANS_ACTIVE, struct.pack("<B", 0))


def _resolve_local_player(proc: ProcessHandle) -> int:
    cm_ptr = proc.read_u32(ADDR_CHAR_MANAGER_PTR)
    if cm_ptr < 0x10000:
        return 0
    vec_begin = proc.read_u32(cm_ptr + OFF_CHAR_MGR_PLAYERS)
    if vec_begin < 0x10000:
        return 0
    player_ptr = proc.read_u32(vec_begin)
    return player_ptr if player_ptr >= 0x10000 else 0


def read_map_marker(proc: ProcessHandle) -> Optional[tuple[float, float]]:
    """Return (x, z) of the active map marker placed on the HunterMate map, or None."""
    try:
        player_ptr = _resolve_local_player(proc)
        if player_ptr < 0x10000:
            return None
        char_ptr = proc.read_u32(player_ptr + OFF_PLAYER_CHAR_FULL)
        if char_ptr < 0x10000:
            return None
        inv_ptr = proc.read_u32(char_ptr + OFF_CHAR_INVENTORY)
        if inv_ptr < 0x10000:
            return None
        hm_ptr = proc.read_u32(inv_ptr + OFF_INV_HUNTERMATE)
        if hm_ptr < 0x10000:
            return None
        map_ptr = proc.read_u32(hm_ptr + OFF_HM_MAP_WIDGET)
        if map_ptr < 0x10000:
            return None

        m_begin, m_end = struct.unpack(
            "<II", proc.read_bytes(map_ptr + OFF_MAP_MARKER_VEC + 4, 8)
        )
        if m_begin < 0x10000 or m_end <= m_begin or (m_end - m_begin) > 64 * 4:
            return None

        count = (m_end - m_begin) // 4
        ptrs = struct.unpack(f"<{count}I", proc.read_bytes(m_begin, count * 4))

        best_order = -1
        best_pos: Optional[tuple[float, float]] = None
        for mp in ptrs:
            if mp < 0x10000:
                continue
            active = proc.read_bytes(mp + OFF_MARKER_ACTIVE, 1)[0]
            if active != 1:
                continue
            mx, _my, mz = struct.unpack("<3f", proc.read_bytes(mp + OFF_MARKER_POS, 12))
            if not (math.isfinite(mx) and math.isfinite(mz)):
                continue
            order = proc.read_u32(mp + OFF_MARKER_ORDER)
            if order >= best_order:
                best_order = order
                best_pos = (mx, mz)
        return best_pos
    except MemoryError:
        return None


def sample_terrain_height(proc: ProcessHandle, x: float, z: float) -> float:
    """Estimate safe ground Y height at world (x, z) from CTerrainMap's 512x512 heightmap."""
    try:
        tm_ptr = proc.read_u32(ADDR_TERRAIN_MAP_PTR)
        if tm_ptr < 0x10000:
            return 350.0
        gx = int(math.floor((x + TERRAIN_WORLD_HALF) / TERRAIN_WORLD_SIZE * TERRAIN_HM_RES))
        gz = int(math.floor((z + TERRAIN_WORLD_HALF) / TERRAIN_WORLD_SIZE * TERRAIN_HM_RES))
        gx = max(0, min(TERRAIN_HM_RES - 2, gx))
        gz = max(0, min(TERRAIN_HM_RES - 2, gz))

        hm_base = tm_ptr + OFF_TERRAIN_HEIGHTMAP
        max_raw = 0
        for dz in (0, 1):
            row_addr = hm_base + ((gz + dz) * TERRAIN_HM_RES + gx) * 2
            h0, h1 = struct.unpack("<HH", proc.read_bytes(row_addr, 4))
            max_raw = max(max_raw, h0, h1)

        est_y = (max_raw / 65535.0) * TERRAIN_HEIGHT_SCALE + 4.0
        return max(202.0, min(1200.0, est_y))
    except MemoryError:
        return 350.0


def teleport_player_to_coords(
    proc: ProcessHandle, x: float, y: float, z: float
) -> tuple[float, float, float]:
    """Teleport the local player's Havok character proxy to world coordinates (x, y, z)."""
    player_ptr = _resolve_local_player(proc)
    if player_ptr < 0x10000:
        raise MemoryError("Spieler nicht gefunden (bist du in einer Spielwelt?).")
    ps_ptr = proc.read_u32(ADDR_PHYSICS_SYSTEM_PTR)
    if ps_ptr < 0x10000:
        raise MemoryError("CPhysicsSystem nicht initialisiert.")

    char_sub = proc.read_u32(player_ptr + OFF_PLAYER_CHAR_SUB)
    pfx_ptr = proc.read_u32(char_sub + OFF_CHAR_SUB_PFX) if char_sub >= 0x10000 else 0
    proxy_ptr = proc.read_u32(pfx_ptr + OFF_PFX_CHAR_PROXY) if pfx_ptr >= 0x10000 else 0
    phantom_ptr = proc.read_u32(proxy_ptr + OFF_PROXY_PHANTOM) if proxy_ptr >= 0x10000 else 0
    motion_ptr = proc.read_u32(phantom_ptr + OFF_PHANTOM_MOTION) if phantom_ptr >= 0x10000 else 0
    if motion_ptr < 0x10000:
        raise MemoryError("Spieler-Physikobjekt nicht initialisiert.")

    ox, oy, oz = struct.unpack("<3f", proc.read_bytes(ps_ptr + OFF_PHYSICS_ORIGIN, 12))
    lx, ly, lz = x - ox, y - oy, z - oz

    proc.write_bytes(motion_ptr + OFF_MOTION_POS, struct.pack("<3f", lx, ly, lz))
    proc.write_bytes(proxy_ptr + OFF_PROXY_VELOCITY, struct.pack("<3f", 0.0, 0.0, 0.0))

    # Keep Fly Cheat's cached world coordinates in sync if Fly is currently active
    from .trainer_cheats import sync_fly_position_if_active
    sync_fly_position_if_active(proc, x, y, z)
    return (x, y, z)


def teleport_player_to_marker(proc: ProcessHandle) -> tuple[float, float, float]:
    """Teleport the local player to the currently placed HunterMate map marker."""
    marker = read_map_marker(proc)
    if marker is None:
        raise MemoryError(
            "Kein Karten-Marker gesetzt! Setze zuerst einen Punkt auf der Karte (Tab / HunterMate)."
        )
    mx, mz = marker
    safe_y = sample_terrain_height(proc, mx, mz)
    return teleport_player_to_coords(proc, mx, safe_y, mz)


def reveal_full_map(proc: ProcessHandle) -> int:
    """Reveal the entire 64x64 Fog-of-War bitmask live in memory. Returns newly revealed cells."""
    player_ptr = _resolve_local_player(proc)
    if player_ptr < 0x10000:
        raise MemoryError("Spieler nicht gefunden (bist du in einer Spielwelt?).")
    char_ptr = proc.read_u32(player_ptr + OFF_PLAYER_CHAR_FULL)
    inv_ptr = proc.read_u32(char_ptr + OFF_CHAR_INVENTORY) if char_ptr >= 0x10000 else 0
    hm_ptr = proc.read_u32(inv_ptr + OFF_INV_HUNTERMATE) if inv_ptr >= 0x10000 else 0
    map_ptr = proc.read_u32(hm_ptr + OFF_HM_MAP_WIDGET) if hm_ptr >= 0x10000 else 0
    fow_buf = proc.read_u32(map_ptr + OFF_MAP_FOW_BITMASK_PTR) if map_ptr >= 0x10000 else 0
    if fow_buf < 0x10000:
        raise MemoryError("Karten-Fog-of-War-Puffer nicht initialisiert.")

    before = proc.read_bytes(fow_buf, MAP_FOW_BITMASK_BYTES)
    before_bits = sum(bin(b).count("1") for b in before)
    proc.write_bytes(fow_buf, b"\xFF" * MAP_FOW_BITMASK_BYTES)
    # Reset last-reveal position so the map widget refreshes its FOW texture on next tick
    proc.write_bytes(map_ptr + OFF_MAP_FOW_LAST_POS, struct.pack("<3f", 0.0, 0.0, 0.0))
    return (MAP_FOW_BITMASK_BYTES * 8) - before_bits
