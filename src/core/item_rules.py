"""
Item rules & slot validation for theHunter: Primal inventory management.
Defines slot constraints, displacement behaviors, and clothing set rules.
"""
from typing import Any, Dict, List, Optional
from ..config import CLOTHING_SETS
from .item import InventoryItem

CLOTHING_SLOT_IDS = [18, 19, 20, 21, 22, 24]
BACKPACK_SLOT_ID = 1


class ItemRules:
    """Encapsulates item slot placement rules and displacement logic."""

    @staticmethod
    def is_slot_allowed(item: InventoryItem, target_slot_id: int) -> bool:
        """Check whether an item is permitted to be equipped in target_slot_id."""
        if target_slot_id == BACKPACK_SLOT_ID:
            return True
        return item.is_slot_allowed(target_slot_id)

    @staticmethod
    def can_equip_in_slot(item_info: Optional[Dict[str, Any]], target_slot_id: int) -> bool:
        """Check whether an item dictionary definition allows placement in target_slot_id."""
        if target_slot_id == BACKPACK_SLOT_ID:
            return True
        if not item_info:
            return False
        allowed = item_info.get("allowed_slots", [])
        return target_slot_id in allowed

    @staticmethod
    def detect_active_clothing_set(items: List[InventoryItem]) -> Optional[str]:
        """Detect if currently worn items in slots 18, 19, 20, 21, 22, 24 match a known clothing set."""
        worn = {it.slot: it.item_id for it in items if it.slot in CLOTHING_SLOT_IDS}
        for set_key, set_def in CLOTHING_SETS.items():
            expected = set_def.get("slots", {})
            if worn == expected:
                return set_key
        return None
