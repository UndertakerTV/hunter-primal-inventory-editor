"""
Database provider for items and slots.
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from ..config import ITEMS_DB_PATH, SLOT_DEFINITIONS_PATH

class ItemDatabase:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ItemDatabase, cls).__new__(cls)
            cls._instance._load_databases()
        return cls._instance

    def _load_databases(self) -> None:
        self.items: Dict[int, Dict[str, Any]] = {}
        if ITEMS_DB_PATH.exists():
            with open(ITEMS_DB_PATH, "r", encoding="utf-8") as f:
                raw_items = json.load(f)
                self.items = {int(k): v for k, v in raw_items.items()}

        self.slots: Dict[int, Dict[str, Any]] = {}
        self.raw_slot_data: Dict[str, Any] = {}
        if SLOT_DEFINITIONS_PATH.exists():
            with open(SLOT_DEFINITIONS_PATH, "r", encoding="utf-8") as f:
                self.raw_slot_data = json.load(f)
                for slot in self.raw_slot_data.get("slots", []):
                    self.slots[int(slot["id"])] = slot

    def get_item_info(self, item_id: Any) -> Optional[Dict[str, Any]]:
        if item_id is None:
            return None
        try:
            return self.items.get(int(item_id))
        except (ValueError, TypeError):
            return None

    def get_all_items(self) -> Dict[int, Dict[str, Any]]:
        return self.items

    def get_slot_info(self, slot_id: Any) -> Optional[Dict[str, Any]]:
        if slot_id is None:
            return None
        try:
            return self.slots.get(int(slot_id))
        except (ValueError, TypeError):
            return None

    def get_all_slots(self) -> List[Dict[str, Any]]:
        return list(self.slots.values())

    def get_slots_for_tab(self, tab: str) -> List[Dict[str, Any]]:
        """Return slot definitions visible in a given tab ('equipment' or 'clothing')."""
        return [
            s for s in self.slots.values()
            if s.get("tab") == tab or s.get("tab") == "both"
        ]

    def can_equip_in_slot(self, item_id: Any, slot_id: Any) -> bool:
        if slot_id is None:
            return False
        try:
            slot_id_int = int(slot_id)
        except (ValueError, TypeError):
            return False

        if slot_id_int == 1:
            return True # Backpack holds any item
        if item_id is None:
            return False
        item_info = self.get_item_info(item_id)
        if not item_info:
            return False
        return slot_id_int in item_info.get("allowed_slots", [])

    def get_item_image_path(self, item_id: Any) -> Optional[Path]:
        """
        Get the image file path for an item, strictly prioritizing assets/icons/item_<id>.png.
        Falls back to assets/items/ (<id>.jpg or <id>.png) if missing, and then to
        generic category placeholder silhouettes.
        """
        if item_id is None:
            return None
        from ..config import ICONS_DIR, ITEMS_DIR, SLOT_PLACEHOLDERS_DIR
        try:
            iid = int(item_id)
        except (ValueError, TypeError):
            iid = item_id

        # 1. Primary priority: assets/icons/ (item_<id>.png, then <id>.png)
        for cand in [ICONS_DIR / f"item_{iid}.png", ICONS_DIR / f"{iid}.png"]:
            if cand.exists():
                return cand

        # 2. Fallback: assets/items/ (<id>.jpg, <id>.png, item_<id>.png)
        for cand in [ITEMS_DIR / f"{iid}.jpg", ITEMS_DIR / f"{iid}.png", ITEMS_DIR / f"item_{iid}.png"]:
            if cand.exists():
                return cand

        # 3. Fallback: generic category silhouette from slot_placeholders
        item_info = self.get_item_info(iid)
        if item_info:
            cat = item_info.get("category", "")
            cat_map = {
                "weapon": "placeholder_rifle.png",
                "ammo": "placeholder_ammo.png",
                "scope": "placeholder_scope.png",
                "glasses": "placeholder_glasses.png",
                "hat": "placeholder_hat.png",
                "shirt": "placeholder_shirt.png",
                "gloves": "placeholder_gloves.png",
                "pants": "placeholder_pants.png",
                "boots": "placeholder_boots.png",
                "equipment": "placeholder_tool.png",
            }
            placeholder_fname = cat_map.get(cat)
            if placeholder_fname:
                ph_path = SLOT_PLACEHOLDERS_DIR / placeholder_fname
                if ph_path.exists():
                    return ph_path

        return None
