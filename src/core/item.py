"""
Item representation for theHunter: Primal inventory items.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

@dataclass
class InventoryItem:
    guid: str
    item_id: int
    health: float
    slot: int
    # Extended metadata resolved from ItemDatabase
    name: str = ""
    name_de: str = ""
    category: str = "unknown"
    subcategory: str = ""
    allowed_slots: List[int] = field(default_factory=lambda: [1])
    compatible_weapons: List[int] = field(default_factory=list)
    ammo_ids: List[int] = field(default_factory=list)
    scope_ids: List[int] = field(default_factory=list)
    icon_path: Optional[str] = None
    extra_fields: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any], item_info: Optional[Dict[str, Any]] = None) -> "InventoryItem":
        try:
            item_id = int(data.get("item_id", 0)) if data.get("item_id") is not None else 0
        except (ValueError, TypeError):
            item_id = 0

        raw_guid = data.get("guid")
        guid = str(raw_guid) if raw_guid is not None else ""

        try:
            health = float(data.get("health", -2)) if data.get("health") is not None else -2.0
        except (ValueError, TypeError):
            health = -2.0

        try:
            slot = int(data.get("slot", 1)) if data.get("slot") is not None else 1
        except (ValueError, TypeError):
            slot = 1

        # Store any unknown/extra keys present in JSON so we never lose data
        known_keys = {"item_id", "guid", "health", "slot"}
        extra = {k: v for k, v in data.items() if k not in known_keys}

        item = cls(
            guid=guid,
            item_id=item_id,
            health=health,
            slot=slot,
            extra_fields=extra
        )

        if item_info:
            item.name = item_info.get("name", f"Item #{item_id}")
            item.name_de = item_info.get("name_de", item.name)
            item.category = item_info.get("category", "unknown")
            item.subcategory = item_info.get("type", "")
            item.allowed_slots = item_info.get("allowed_slots", [1])
            item.compatible_weapons = item_info.get("compatible_weapons", [])
            item.ammo_ids = item_info.get("ammo_ids", [])
            item.scope_ids = item_info.get("scope_ids", [])
        else:
            item.name = f"Item #{item_id}"
            item.name_de = item.name
            item.allowed_slots = [1]

        return item

    def to_dict(self) -> Dict[str, Any]:
        """Convert back to the game's exact inventory item JSON structure."""
        out = {
            "guid": self.guid,
            "health": int(self.health) if self.health == int(self.health) else self.health,
            "item_id": self.item_id,
            "slot": self.slot
        }
        # Include any extra preserved fields
        for k, v in self.extra_fields.items():
            out[k] = v
        return out

    def is_slot_allowed(self, target_slot_id: int) -> bool:
        """Check if this item is allowed in the specified slot ID."""
        # Slot 1 (Backpack) accepts all items
        if target_slot_id == 1:
            return True
        return target_slot_id in self.allowed_slots

    @property
    def display_name(self) -> str:
        return self.name_de if self.name_de else self.name or f"Item #{self.item_id}"
