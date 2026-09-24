"""
Backpack layout algorithms for inventory grid packing, weapon spanning, and scrollbar calculations.
"""
from typing import List, Tuple
from PyQt6.QtCore import QRectF

from ..core.item import InventoryItem


def calculate_backpack_placements(
    items: List[InventoryItem],
    cols: int = 10
) -> List[Tuple[InventoryItem, int, int, int]]:
    """
    Compute 2x1 weapon grid packing with row wrapping and 1x1 gap-filling.
    Returns list of (item, row, col, span).
    """
    remaining = list(items)
    placements: List[Tuple[InventoryItem, int, int, int]] = []
    cur_row = 0
    cur_col = 0

    while remaining:
        free_cols = cols - cur_col
        candidate = remaining[0]
        span = 2 if candidate.category == "weapon" else 1

        if span <= free_cols:
            item = remaining.pop(0)
            placements.append((item, cur_row, cur_col, span))
            cur_col += span
            if cur_col >= cols:
                cur_row += 1
                cur_col = 0
        else:
            # 1 slot left in row, but candidate requires 2 slots
            one_slot_idx = next((i for i, it in enumerate(remaining) if it.category != "weapon"), None)
            if one_slot_idx is not None:
                item = remaining.pop(one_slot_idx)
                placements.append((item, cur_row, cur_col, 1))
                cur_row += 1
                cur_col = 0
            else:
                # Wrap weapon to next row
                cur_row += 1
                cur_col = 0
                item = remaining.pop(0)
                placements.append((item, cur_row, cur_col, 2))
                cur_col = 2

    return placements


def calculate_scrollbar_thumb(
    track_rect: QRectF,
    display_rows: int,
    viewport_h: float,
    scroll_y: float,
    max_scroll_y: float,
    tile_h: float = 64.0,
    gap_y: float = 6.0
) -> QRectF:
    """Calculate the geometry of the scrollbar thumb."""
    if max_scroll_y <= 0:
        return QRectF(0, 0, 0, 0)

    track_h = track_rect.height()
    content_h = max(1.0, display_rows * (tile_h + gap_y))
    thumb_h = max(24.0, min(track_h, (viewport_h / content_h) * track_h))
    avail_track = track_h - thumb_h
    scroll_ratio = max(0.0, min(1.0, scroll_y / max_scroll_y))
    thumb_y = track_rect.y() + scroll_ratio * avail_track

    return QRectF(track_rect.x(), thumb_y, track_rect.width(), thumb_h)
