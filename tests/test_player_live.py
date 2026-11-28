"""Unit tests for live player stats memory reading/writing (src.core.player_live)."""
from __future__ import annotations

import struct

from src.core.player_live import (
    ADDR_CHAR_MANAGER_PTR,
    OFF_CHAR_HEALTH_CUR,
    OFF_CHAR_HEALTH_MAX,
    OFF_CHAR_MGR_PLAYERS_BEGIN,
    OFF_CHAR_MGR_PLAYERS_END,
    OFF_PLAYER_CHARACTER,
    OFF_PLAYER_HEALTH_PTR,
    OFF_PLAYER_PROGRESS_PTR,
    OFF_PLAYER_ROCKS,
    OFF_PROGRESS_LEVEL,
    OFF_PROGRESS_SURVIVAL_CUR,
    OFF_PROGRESS_SURVIVAL_MAX,
    OFF_PROGRESS_TOKENS,
    read_live_player_stats,
    write_live_health,
    write_live_level,
    write_live_rocks,
    write_live_survival_bonus,
    write_live_tokens,
)


class _MockProc:
    def __init__(self) -> None:
        self.mem: dict[int, int] = {}

    def is_alive(self) -> bool:
        return True

    def read_bytes(self, addr: int, size: int) -> bytes:
        return bytes(self.mem.get(addr + i, 0) for i in range(size))

    def write_bytes(self, addr: int, data: bytes) -> None:
        for i, b in enumerate(data):
            self.mem[addr + i] = b

    def read_u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read_bytes(addr, 4))[0]

    def write_u32(self, addr: int, val: int) -> None:
        self.write_bytes(addr, struct.pack("<I", val))

    def write_f32(self, addr: int, val: float) -> None:
        self.write_bytes(addr, struct.pack("<f", val))


def _build_mock_player() -> _MockProc:
    proc = _MockProc()
    cm = 0x124C4A40
    vec = 0x18000000
    player = 0x18915F40
    ch = 0x18D27BF0
    hp = 0x18C06D10
    prog = 0x18D3B8F0

    proc.write_u32(ADDR_CHAR_MANAGER_PTR, cm)
    proc.write_u32(cm + OFF_CHAR_MGR_PLAYERS_BEGIN, vec)
    proc.write_u32(cm + OFF_CHAR_MGR_PLAYERS_END, vec + 4)
    proc.write_u32(vec, player)

    proc.write_u32(player + OFF_PLAYER_CHARACTER, ch)
    proc.write_f32(ch + OFF_CHAR_HEALTH_MAX, 3500.0)
    proc.write_f32(ch + OFF_CHAR_HEALTH_CUR, 3325.0)
    proc.write_u32(player + OFF_PLAYER_HEALTH_PTR, hp)

    proc.write_u32(player + OFF_PLAYER_PROGRESS_PTR, prog)
    proc.write_f32(prog + OFF_PROGRESS_SURVIVAL_CUR, 1.85)
    proc.write_f32(prog + OFF_PROGRESS_SURVIVAL_MAX, 2.0)
    proc.write_u32(prog + OFF_PROGRESS_TOKENS, 1006588)
    proc.write_u32(prog + OFF_PROGRESS_LEVEL, 50)
    proc.write_u32(player + OFF_PLAYER_ROCKS, 3)
    return proc


def test_read_and_write_live_player_stats() -> None:
    proc = _build_mock_player()
    stats = read_live_player_stats(proc)  # type: ignore[arg-type]
    assert stats is not None
    assert stats.health == 3325.0
    assert stats.max_health == 3500.0
    assert stats.tokens == 1006588
    assert stats.level == 50
    assert abs(stats.survival_bonus - 1.85) < 0.01
    assert stats.rocks == 3

    assert write_live_tokens(proc, 777777)  # type: ignore[arg-type]
    assert write_live_level(proc, 60)  # type: ignore[arg-type]
    assert write_live_health(proc, 5000.0)  # type: ignore[arg-type]
    assert write_live_survival_bonus(proc, 3.5)  # type: ignore[arg-type]
    assert write_live_rocks(proc, 999)  # type: ignore[arg-type]

    updated = read_live_player_stats(proc)  # type: ignore[arg-type]
    assert updated is not None
    assert updated.tokens == 777777
    assert updated.level == 60
    assert updated.health == 5000.0
    assert updated.max_health == 5000.0
    assert abs(updated.survival_bonus - 3.5) < 0.01
    assert updated.rocks == 999
