"""
Live Windows memory reader/writer for player stats in theHunter: Primal (32-bit x86).
Verified live via Cheat Engine against thehunterprimal.exe (no ASLR, base 0x00400000).

Pointer chains:
  CPlayer*             = [[[0x01263208] + 0x78]]
  CPlayer + 0x1950     -> rocks (i32)
  CCharacter*          = [CPlayer + 0x15D4]  -> +0xA4 max_hp (f32), +0xA8 cur_hp (f32)
  CPlayerProgress*     = [CPlayer + 0x1934]  -> +0x3C survival_bonus (f32), +0x40 max_bonus (f32),
                                                +0x48 tokens (i32), +0x4C level (i32)
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import struct
from typing import Optional

from .trainer_memory import MemoryError, ProcessHandle

# Static manager pointers & verified offsets
ADDR_CHAR_MANAGER_PTR = 0x01263208

OFF_CHAR_MGR_PLAYERS_BEGIN = 0x78
OFF_CHAR_MGR_PLAYERS_END = 0x7C

OFF_PLAYER_CHARACTER = 0x15D4
OFF_CHAR_HEALTH_MAX = 0xA4
OFF_CHAR_HEALTH_CUR = 0xA8

OFF_PLAYER_HEALTH_PTR = 0x192C
OFF_HEALTH_MIRROR = 0x1C

OFF_PLAYER_PROGRESS_PTR = 0x1934
OFF_PROGRESS_SURVIVAL_CUR = 0x3C
OFF_PROGRESS_SURVIVAL_MAX = 0x40
OFF_PROGRESS_TOKENS = 0x48
OFF_PROGRESS_LEVEL = 0x4C

OFF_PLAYER_ROCKS = 0x1950


@dataclass(frozen=True)
class LivePlayerStats:
    health: float
    max_health: float
    tokens: int
    level: int
    survival_bonus: float
    rocks: int


def resolve_player_ptr(proc: ProcessHandle) -> Optional[int]:
    """Resolve the local CPlayer* pointer from CCharacterManager, or None if not in-game."""
    try:
        cm = proc.read_u32(ADDR_CHAR_MANAGER_PTR)
        if cm < 0x10000:
            return None
        vec_b = proc.read_u32(cm + OFF_CHAR_MGR_PLAYERS_BEGIN)
        vec_e = proc.read_u32(cm + OFF_CHAR_MGR_PLAYERS_END)
        if vec_b < 0x10000 or vec_e <= vec_b:
            return None
        player = proc.read_u32(vec_b)
        return player if player >= 0x10000 else None
    except MemoryError:
        return None


def _read_f32(proc: ProcessHandle, addr: int) -> float:
    val = struct.unpack("<f", proc.read_bytes(addr, 4))[0]
    return val if math.isfinite(val) else 0.0


def _read_i32(proc: ProcessHandle, addr: int) -> int:
    return struct.unpack("<i", proc.read_bytes(addr, 4))[0]


def _write_f32(proc: ProcessHandle, addr: int, value: float) -> None:
    proc.write_bytes(addr, struct.pack("<f", float(value)))


def _write_i32(proc: ProcessHandle, addr: int, value: int) -> None:
    proc.write_bytes(addr, struct.pack("<i", int(value)))


def read_live_player_stats(proc: ProcessHandle) -> Optional[LivePlayerStats]:
    """Read live health, tokens, level, survival bonus, and rocks from RAM."""
    player = resolve_player_ptr(proc)
    if player is None:
        return None
    try:
        ch_ptr = proc.read_u32(player + OFF_PLAYER_CHARACTER)
        prog_ptr = proc.read_u32(player + OFF_PLAYER_PROGRESS_PTR)
        if ch_ptr < 0x10000 or prog_ptr < 0x10000:
            return None

        health = _read_f32(proc, ch_ptr + OFF_CHAR_HEALTH_CUR)
        max_health = _read_f32(proc, ch_ptr + OFF_CHAR_HEALTH_MAX)
        tokens = _read_i32(proc, prog_ptr + OFF_PROGRESS_TOKENS)
        level = _read_i32(proc, prog_ptr + OFF_PROGRESS_LEVEL)
        survival_bonus = _read_f32(proc, prog_ptr + OFF_PROGRESS_SURVIVAL_CUR)

        rocks = max(0, _read_i32(proc, player + OFF_PLAYER_ROCKS))

        return LivePlayerStats(
            health=health,
            max_health=max_health,
            tokens=tokens,
            level=level,
            survival_bonus=survival_bonus,
            rocks=rocks,
        )
    except MemoryError:
        return None


def write_live_tokens(proc: ProcessHandle, tokens: int) -> bool:
    player = resolve_player_ptr(proc)
    if player is None:
        return False
    prog = proc.read_u32(player + OFF_PLAYER_PROGRESS_PTR)
    if prog < 0x10000:
        return False
    _write_i32(proc, prog + OFF_PROGRESS_TOKENS, max(0, int(tokens)))
    return True


def write_live_level(proc: ProcessHandle, level: int) -> bool:
    player = resolve_player_ptr(proc)
    if player is None:
        return False
    prog = proc.read_u32(player + OFF_PLAYER_PROGRESS_PTR)
    if prog < 0x10000:
        return False
    _write_i32(proc, prog + OFF_PROGRESS_LEVEL, max(1, min(999, int(level))))
    return True


def write_live_health(proc: ProcessHandle, health: float, max_health: Optional[float] = None) -> bool:
    player = resolve_player_ptr(proc)
    if player is None:
        return False
    ch_ptr = proc.read_u32(player + OFF_PLAYER_CHARACTER)
    if ch_ptr < 0x10000:
        return False
    h = max(1.0, float(health))
    if max_health is not None:
        _write_f32(proc, ch_ptr + OFF_CHAR_HEALTH_MAX, max(h, float(max_health)))
    else:
        cur_max = _read_f32(proc, ch_ptr + OFF_CHAR_HEALTH_MAX)
        if h > cur_max:
            _write_f32(proc, ch_ptr + OFF_CHAR_HEALTH_MAX, h)
    _write_f32(proc, ch_ptr + OFF_CHAR_HEALTH_CUR, h)
    hp_ptr = proc.read_u32(player + OFF_PLAYER_HEALTH_PTR)
    if hp_ptr >= 0x10000:
        _write_f32(proc, hp_ptr + OFF_HEALTH_MIRROR, h)
    return True


def write_live_survival_bonus(proc: ProcessHandle, bonus: float) -> bool:
    player = resolve_player_ptr(proc)
    if player is None:
        return False
    prog = proc.read_u32(player + OFF_PLAYER_PROGRESS_PTR)
    if prog < 0x10000:
        return False
    b = max(1.0, min(20.0, float(bonus)))
    _write_f32(proc, prog + OFF_PROGRESS_SURVIVAL_CUR, b)
    cur_max = _read_f32(proc, prog + OFF_PROGRESS_SURVIVAL_MAX)
    if b > cur_max:
        _write_f32(proc, prog + OFF_PROGRESS_SURVIVAL_MAX, b)
    return True


def write_live_rocks(proc: ProcessHandle, rocks: int) -> bool:
    player = resolve_player_ptr(proc)
    if player is None:
        return False
    _write_i32(proc, player + OFF_PLAYER_ROCKS, max(0, int(rocks)))
    return True
