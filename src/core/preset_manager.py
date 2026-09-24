"""
Preset Manager: handles serialization, persistence, and loading of custom inventory loadouts.
"""
from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from ..config import PRESETS_FILE_PATH
from .item import InventoryItem
from .item_database import ItemDatabase


class PresetManager:
    """Manages reading, writing, and applying saved inventory presets."""

    def __init__(self, db: Optional[ItemDatabase] = None):
        self.db = db or ItemDatabase()

    @staticmethod
    def get_presets(file_path: Optional[Path | str] = None) -> Dict[str, Any]:
        """Load and return all saved presets from the presets JSON file."""
        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        if not path.exists():
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    @classmethod
    def save_preset(
        cls,
        name: str,
        items: List[InventoryItem],
        description: str = "",
        file_path: Optional[Path | str] = None
    ) -> bool:
        """Save the current layout into a named preset."""
        name = name.strip()
        if not name:
            return False

        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        presets = cls.get_presets(path)

        preset_items = []
        for it in items:
            preset_items.append({
                "item_id": it.item_id,
                "slot": it.slot,
                "health": int(it.health) if it.health == int(it.health) else it.health
            })

        presets[name] = {
            "name": name,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "items": preset_items
        }

        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(presets, f, indent=2, ensure_ascii=False)
        return True

    @classmethod
    def delete_preset(cls, name: str, file_path: Optional[Path | str] = None) -> bool:
        """Delete a preset by name."""
        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        presets = cls.get_presets(path)
        if name in presets:
            del presets[name]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(presets, f, indent=2, ensure_ascii=False)
            return True
        return False

    def build_items_from_preset(self, preset: Dict[str, Any], start_guid: int = 8001) -> List[InventoryItem]:
        """Instantiate InventoryItem list from a preset dictionary."""
        items: List[InventoryItem] = []
        preset_items = preset.get("items", [])

        for idx, item_dict in enumerate(preset_items):
            item_id = item_dict.get("item_id")
            if item_id is None:
                continue
            guid = str(start_guid + idx)
            slot = int(item_dict.get("slot", 1))
            health = item_dict.get("health", -2)

            info = self.db.get_item_info(item_id)
            raw = {
                "guid": guid,
                "item_id": item_id,
                "slot": slot,
                "health": health
            }
            inv_item = InventoryItem.from_dict(raw, info)
            items.append(inv_item)

        return items
