"""
Fog-of-War manager: handles bitmask encoding, decoding, exploration stats, and preset masks.
theHunter: Primal uses a 64x64 bitmask (4096 cells = 512 bytes) compressed via zlib and base64-encoded.
"""
import base64
from typing import Any, Dict, Optional
import zlib

from ..config import (
    FULLY_UNLOCKED_WORLD_MAP_64X64,
    PERFECT_ISLAND_WORLD_MAP,
    RESET_WORLD_MAP,
)

GRID_WIDTH = 64
GRID_HEIGHT = 64
TOTAL_CELLS = GRID_WIDTH * GRID_HEIGHT  # 4096
TOTAL_BYTES = TOTAL_CELLS // 8          # 512


class FogManager:
    """Manages Fog-of-War bitmask operations and presets for the world map."""

    @staticmethod
    def decompress_mask(world_map_b64: Optional[str]) -> Optional[bytes]:
        """Decode base64 and decompress zlib Fog-of-War bitmask."""
        if not world_map_b64:
            return None
        try:
            compressed = base64.b64decode(world_map_b64)
            return zlib.decompress(compressed)
        except Exception:
            return None

    @staticmethod
    def compress_mask(raw_bytes: bytes, level: int = 6) -> str:
        """Compress raw bitmask bytes using zlib and return base64 string."""
        compressed = zlib.compress(raw_bytes, level=level)
        return base64.b64encode(compressed).decode("ascii")

    @classmethod
    def get_map_revealed_stats(cls, world_map_b64: Optional[str]) -> Dict[str, Any]:
        """
        Calculate Fog-of-War exploration statistics from the world_map string.
        Returns dict with:
          - 'revealed_cells': int
          - 'total_cells': int (4096)
          - 'percentage': float (0.0 to 100.0)
          - 'is_fully_unlocked': bool
          - 'is_empty': bool
          - 'mode': str ('island', 'box', 'reset', or 'custom')
          - 'active_mode': str
        """
        default_stats: Dict[str, Any] = {
            "revealed_cells": 0,
            "total_cells": TOTAL_CELLS,
            "percentage": 0.0,
            "is_fully_unlocked": False,
            "is_empty": True,
            "mode": "reset",
            "active_mode": "reset",
        }

        if not world_map_b64:
            return default_stats

        decomp = cls.decompress_mask(world_map_b64)
        if decomp is None:
            default_stats["is_empty"] = False
            default_stats["mode"] = "custom"
            default_stats["active_mode"] = "custom"
            return default_stats

        revealed = sum(bin(b).count("1") for b in decomp)
        total = len(decomp) * 8
        pct = (revealed / total * 100.0) if total > 0 else 0.0

        if world_map_b64 == PERFECT_ISLAND_WORLD_MAP:
            mode = "island"
        elif world_map_b64 == FULLY_UNLOCKED_WORLD_MAP_64X64:
            mode = "box"
        elif world_map_b64 == RESET_WORLD_MAP or revealed == 0:
            mode = "reset"
        else:
            mode = "custom"

        return {
            "revealed_cells": revealed,
            "total_cells": total,
            "percentage": pct,
            "is_fully_unlocked": (revealed >= total and total > 0) or mode in ("island", "box"),
            "is_empty": revealed == 0,
            "mode": mode,
            "active_mode": mode,
        }

    @classmethod
    def get_active_fog_mode(cls, world_map_b64: Optional[str]) -> str:
        """
        Determine current fog mode:
          - 'island': PERFECT_ISLAND_WORLD_MAP (organic island 100%)
          - 'box': FULLY_UNLOCKED_WORLD_MAP_64X64 (rectangular 64x64 box)
          - 'reset': RESET_WORLD_MAP or 0 revealed cells
          - 'custom': partially explored or custom mask
        """
        if not world_map_b64:
            return "reset"
        if world_map_b64 == PERFECT_ISLAND_WORLD_MAP:
            return "island"
        if world_map_b64 == FULLY_UNLOCKED_WORLD_MAP_64X64:
            return "box"
        if world_map_b64 == RESET_WORLD_MAP:
            return "reset"

        stats = cls.get_map_revealed_stats(world_map_b64)
        if stats.get("revealed_cells", 0) == 0:
            return "reset"
        return "custom"

    @staticmethod
    def get_preset_for_mode(mode: str) -> str:
        """Return the pre-calibrated base64 bitmask string for a named mode."""
        if mode == "island":
            return PERFECT_ISLAND_WORLD_MAP
        if mode in ("box", "block"):
            return FULLY_UNLOCKED_WORLD_MAP_64X64
        if mode == "reset":
            return RESET_WORLD_MAP
        raise ValueError(f"Unknown fog mode: {mode}")
