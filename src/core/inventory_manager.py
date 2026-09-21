"""
Savegame inventory manager: handles loading, parsing, modifying, and saving tHPsave.sav files.
"""
from datetime import datetime
import json
from pathlib import Path
import shutil
from typing import Any, Dict, List, Optional
from .item import InventoryItem
from .item_database import ItemDatabase

class InventoryManager:
    def __init__(self):
        self.db = ItemDatabase()
        self.current_filepath: Optional[Path] = None
        self.raw_data: Dict[str, Any] = {}
        self.items: List[InventoryItem] = []
        self._is_modified: bool = False

    @property
    def is_modified(self) -> bool:
        return self._is_modified

    @property
    def tokens(self) -> int:
        val = self.raw_data.get("tokens")
        if val is None:
            return 0
        try:
            return int(val)
        except (ValueError, TypeError):
            return 0

    @tokens.setter
    def tokens(self, value: int):
        self.raw_data["tokens"] = int(value)
        self._is_modified = True

    @property
    def xp(self) -> float:
        val = self.raw_data.get("xp")
        if val is None:
            return 0.0
        try:
            return float(val)
        except (ValueError, TypeError):
            return 0.0

    @xp.setter
    def xp(self, value: float):
        self.raw_data["xp"] = float(value)
        self._is_modified = True

    @property
    def player_health(self) -> float:
        val = self.raw_data.get("health")
        if val is None:
            return 100.0
        try:
            return float(val)
        except (ValueError, TypeError):
            return 100.0

    @player_health.setter
    def player_health(self, value: float):
        self.raw_data["health"] = float(value)
        self._is_modified = True

    def load_file(self, filepath: str | Path) -> bool:
        """Load and parse a savegame file."""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.current_filepath = path
        self.raw_data = data
        self.items = []

        raw_inventory = data.get("inventory") or []
        for item_dict in raw_inventory:
            if not isinstance(item_dict, dict):
                continue
            item_id = item_dict.get("item_id")
            info = self.db.get_item_info(item_id) if item_id is not None else None
            inv_item = InventoryItem.from_dict(item_dict, info)
            self.items.append(inv_item)

        self._is_modified = False
        return True

    def save_file(self, target_path: Optional[str | Path] = None, create_backup: bool = True) -> Path:
        """Save the updated inventory back to file, with automatic backup."""
        if target_path:
            save_path = Path(target_path)
        elif self.current_filepath:
            save_path = self.current_filepath
        else:
            raise ValueError("No file path specified to save.")

        # Create backup if file already exists
        if create_backup and save_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = save_path.with_name(f"{save_path.name}.bak_{timestamp}")
            shutil.copy2(save_path, backup_path)

        # Update inventory array in raw_data
        self.raw_data["inventory"] = [item.to_dict() for item in self.items]

        # Ensure xp is float format required by the game if present and not None
        if self.raw_data.get("xp") is not None:
            try:
                self.raw_data["xp"] = float(self.raw_data["xp"])
            except (ValueError, TypeError):
                pass

        # Write formatted JSON
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(self.raw_data, f, indent=None, separators=(',', ':'))

        self.current_filepath = save_path
        self._is_modified = False
        return save_path

    def get_item_by_guid(self, guid: str) -> Optional[InventoryItem]:
        for it in self.items:
            if it.guid == guid:
                return it
        return None

    def get_items_in_slot(self, slot_id: int) -> List[InventoryItem]:
        return [it for it in self.items if it.slot == slot_id]

    def move_item_to_slot(self, guid: str, new_slot_id: int) -> bool:
        """Move an item to a new slot if allowed."""
        item = self.get_item_by_guid(guid)
        if not item:
            return False

        # Slot 1 is backpack (always allowed)
        if new_slot_id != 1 and not item.is_slot_allowed(new_slot_id):
            return False

        # If targeting a single-item slot that is already occupied, swap or move occupant to backpack
        if new_slot_id != 1:
            existing_occupants = self.get_items_in_slot(new_slot_id)
            for occupant in existing_occupants:
                if occupant.guid != guid:
                    occupant.slot = 1 # Displace existing item to backpack

        item.slot = new_slot_id
        self._is_modified = True
        return True

    def add_item(self, item_id: int, slot: int = 1, health: Optional[float] = None) -> InventoryItem:
        """Create and add a new item to the inventory with a unique GUID."""
        info = self.db.get_item_info(item_id)

        # Generate unique numeric GUID
        existing_guids = []
        for it in self.items:
            try:
                existing_guids.append(int(it.guid))
            except ValueError:
                pass
        next_guid = str(max(existing_guids, default=8000) + 1)

        default_health = info.get("default_health", -2) if info else -2
        item_health = health if health is not None else default_health

        raw_item = {
            "guid": next_guid,
            "health": item_health,
            "item_id": item_id,
            "slot": slot
        }

        new_item = InventoryItem.from_dict(raw_item, info)
        self.items.append(new_item)
        self._is_modified = True
        return new_item

    def remove_item(self, guid: str) -> bool:
        """Remove an item by GUID."""
        before_len = len(self.items)
        self.items = [it for it in self.items if it.guid != guid]
        if len(self.items) < before_len:
            self._is_modified = True
            return True
        return False
