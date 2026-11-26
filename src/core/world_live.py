"""Live Time-of-Day and Weather memory controls for theHunter: Primal (32-bit)."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from typing import Optional

from .trainer_memory import MemoryError, ProcessHandle

# Fixed 32-bit manager pointers in thehunterprimal.exe
ADDR_WORLD_TIME_PTR = 0x012631F4
ADDR_LANDSCAPE_MANAGER_PTR = 0x01263230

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
