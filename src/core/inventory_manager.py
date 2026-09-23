"""
Savegame inventory manager: handles loading, parsing, modifying, and saving tHPsave.sav files.
"""
from datetime import datetime
import json
from pathlib import Path
import shutil
from typing import Any, Dict, List, Optional
from ..config import (
    CLOTHING_SETS,
    FULLY_UNLOCKED_WORLD_MAP,
    FULLY_UNLOCKED_WORLD_MAP_64X64,
    PERFECT_ISLAND_WORLD_MAP,
    PRESETS_FILE_PATH,
    RESET_WORLD_MAP
)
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

    @property
    def rocks(self) -> int:
        coll = self.raw_data.get("collectable")
        if isinstance(coll, dict):
            val = coll.get("rock")
            if val is not None:
                try:
                    return int(val)
                except (ValueError, TypeError):
                    return 0
        return 0

    @rocks.setter
    def rocks(self, value: int):
        if not isinstance(self.raw_data.get("collectable"), dict):
            self.raw_data["collectable"] = {}
        self.raw_data["collectable"]["rock"] = int(value)
        self._is_modified = True

    @property
    def avatar(self) -> int:
        val = self.raw_data.get("avatar")
        if val is None:
            return 1000000
        try:
            return int(val)
        except (ValueError, TypeError):
            return 1000000

    @avatar.setter
    def avatar(self, value: int):
        self.raw_data["avatar"] = int(value)
        self._is_modified = True

    @property
    def seen_intro(self) -> bool:
        return bool(self.raw_data.get("seen_intro", False))

    @seen_intro.setter
    def seen_intro(self, value: bool):
        self.raw_data["seen_intro"] = bool(value)
        self._is_modified = True

    @property
    def unlocked_items(self) -> List[int]:
        items = self.raw_data.get("unlocked_items")
        if not isinstance(items, list):
            return []
        res = []
        for x in items:
            try:
                res.append(int(x))
            except (ValueError, TypeError):
                pass
        return res

    @unlocked_items.setter
    def unlocked_items(self, value: List[int]):
        self.raw_data["unlocked_items"] = [int(x) for x in value]
        self._is_modified = True

    def is_item_unlocked(self, item_id: int) -> bool:
        return int(item_id) in self.unlocked_items

    def unlock_item(self, item_id: int):
        cur = self.unlocked_items
        iid = int(item_id)
        if iid not in cur:
            cur.append(iid)
            self.unlocked_items = cur

    def lock_item(self, item_id: int):
        cur = self.unlocked_items
        iid = int(item_id)
        if iid in cur:
            cur.remove(iid)
            self.unlocked_items = cur

    def unlock_all_items(self, item_ids: Optional[List[int]] = None):
        if item_ids is None:
            item_ids = [1008, 1009, 1010, 1016, 1017, 1018, 1019]
        cur = set(self.unlocked_items)
        for iid in item_ids:
            cur.add(int(iid))
        self.unlocked_items = sorted(list(cur))

    def lock_all_items(self):
        self.unlocked_items = []

    @property
    def world_settings(self) -> Dict[str, Any]:
        world = self.raw_data.get("world")
        if not isinstance(world, dict):
            world = {}
            self.raw_data["world"] = world
        return world

    @property
    def time_of_day(self) -> float:
        w = self.world_settings
        val = w.get("time_of_day", 12.0)
        try:
            return float(val)
        except (ValueError, TypeError):
            return 12.0

    @time_of_day.setter
    def time_of_day(self, value: float):
        self.world_settings["time_of_day"] = float(value)
        self._is_modified = True

    @property
    def weather_severity(self) -> float:
        w = self.world_settings
        val = w.get("severity", 1.0)
        try:
            return float(val)
        except (ValueError, TypeError):
            return 1.0

    @weather_severity.setter
    def weather_severity(self, value: float):
        self.world_settings["severity"] = float(value)
        self._is_modified = True

    @property
    def kill_stats(self) -> Dict[str, int]:
        """Returns dinosaur kill counts as dictionary of {dino_name: int}."""
        raw_kills = self.raw_data.get("kills")
        if not isinstance(raw_kills, dict):
            raw_kills = {}
            self.raw_data["kills"] = raw_kills
        res: Dict[str, int] = {}
        for k, v in raw_kills.items():
            if v is None:
                res[k] = 0
            else:
                try:
                    res[k] = int(v)
                except (ValueError, TypeError):
                    res[k] = 0
        return res

    def get_kill_count(self, dino_key: str) -> int:
        kills = self.kill_stats
        return kills.get(dino_key, 0)

    def set_kill_count(self, dino_key: str, count: int):
        if not isinstance(self.raw_data.get("kills"), dict):
            self.raw_data["kills"] = {}
        self.raw_data["kills"][dino_key] = int(count)
        self._is_modified = True

    @property
    def player_position(self) -> Optional[Dict[str, float]]:
        """Get player 3D spawn coordinates if set."""
        pos = self.raw_data.get("position")
        if isinstance(pos, dict) and "x" in pos and "y" in pos and "z" in pos:
            try:
                return {
                    "x": float(pos["x"]),
                    "y": float(pos["y"]),
                    "z": float(pos["z"]),
                    "yaw": float(pos.get("yaw", 0.0))
                }
            except (ValueError, TypeError):
                return None
        return None

    def set_player_spawn(self, x: float, y: float, z: float, yaw: Optional[float] = None) -> None:
        """Set player spawn position.
        In the Avalanche engine save format:
        - x: horizontal East/West
        - y: altitude / height above terrain
        - z: horizontal North/South
        """
        curr_yaw = 0.0
        curr_pos = self.raw_data.get("position")
        if isinstance(curr_pos, dict):
            try:
                curr_yaw = float(curr_pos.get("yaw", 0.0))
            except (ValueError, TypeError):
                curr_yaw = 0.0

        if "position" not in self.raw_data or not isinstance(self.raw_data["position"], dict):
            self.raw_data["position"] = {}

        self.raw_data["position"]["x"] = float(x)
        self.raw_data["position"]["y"] = float(y)
        self.raw_data["position"]["z"] = float(z)
        self.raw_data["position"]["yaw"] = float(yaw if yaw is not None else curr_yaw)

        self._is_modified = True

    def get_closest_camp(self, camps: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Find the camp closest to the current player position (2D Euclidean distance on horizontal plane)."""
        pos = self.player_position
        if not pos or not camps:
            return None

        # Player horizontal coordinates: px = pos['x'], pz = pos['z']
        # Camp coordinates in data/camps.json: ingame_x, ingame_y (ingame_y corresponds to savegame z)
        px = pos["x"]
        pz = pos["z"]

        closest = None
        min_dist_sq = float("inf")
        for camp in camps:
            cx = camp.get("ingame_x", 0.0)
            cz = camp.get("ingame_y", 0.0)
            dist_sq = (px - cx) ** 2 + (pz - cz) ** 2
            if dist_sq < min_dist_sq:
                min_dist_sq = dist_sq
                closest = camp

        return closest

    @property
    def world_map(self) -> str:
        """Raw base64-encoded, zlib-compressed Fog-of-War bitmask string."""
        return str(self.raw_data.get("world_map", ""))

    @world_map.setter
    def world_map(self, value: str):
        self.raw_data["world_map"] = str(value)
        self._is_modified = True

    def reveal_island_map(self):
        """Set the Fog-of-War bitmask to organic island 100% (natural coastlines, 0 holes)."""
        self.world_map = PERFECT_ISLAND_WORLD_MAP

    def reveal_box_map(self):
        """Set the Fog-of-War bitmask to full 64x64 grid (all 4096 cells / 0xFF)."""
        self.world_map = FULLY_UNLOCKED_WORLD_MAP_64X64

    def reveal_entire_map(self):
        """Set the Fog-of-War bitmask to 100% revealed (defaults to organic island)."""
        self.reveal_island_map()

    def reset_map_fog(self):
        """Reset the Fog-of-War bitmask to 0% (all 4096 cells covered by fog)."""
        self.world_map = RESET_WORLD_MAP

    def set_fog_mode(self, mode: str):
        """Set fog of war mode: 'island', 'box', or 'reset'."""
        if mode == "island":
            self.reveal_island_map()
        elif mode in ("box", "block"):
            self.reveal_box_map()
        elif mode == "reset":
            self.reset_map_fog()

    def get_active_fog_mode(self) -> str:
        """
        Determine current fog mode:
          - 'island': PERFECT_ISLAND_WORLD_MAP (organic island 100%)
          - 'box': FULLY_UNLOCKED_WORLD_MAP_64X64 (rectangular 64x64 box)
          - 'reset': RESET_WORLD_MAP or 0 revealed cells
          - 'custom': partially explored or other mask
        """
        wm = self.world_map
        if not wm:
            return "reset"
        if wm == PERFECT_ISLAND_WORLD_MAP:
            return "island"
        if wm == FULLY_UNLOCKED_WORLD_MAP_64X64:
            return "box"
        if wm == RESET_WORLD_MAP:
            return "reset"
        stats = self.get_map_revealed_stats()
        if stats.get("revealed_cells", 0) == 0:
            return "reset"
        return "custom"

    def get_map_revealed_stats(self) -> Dict[str, Any]:
        """
        Calculate Fog-of-War exploration statistics from the current world_map.
        Returns dict with:
          - 'revealed_cells': int
          - 'total_cells': int (4096)
          - 'percentage': float (0.0 to 100.0)
          - 'is_fully_unlocked': bool
          - 'is_empty': bool
          - 'mode': str ('island', 'box', 'reset', or 'custom')
          - 'active_mode': str
        """
        wm = self.raw_data.get("world_map")
        if not wm:
            return {
                "revealed_cells": 0,
                "total_cells": 4096,
                "percentage": 0.0,
                "is_fully_unlocked": False,
                "is_empty": True,
                "mode": "reset",
                "active_mode": "reset",
            }
        try:
            import base64
            import zlib
            decomp = zlib.decompress(base64.b64decode(wm))
            revealed = sum(bin(b).count("1") for b in decomp)
            total = len(decomp) * 8
            pct = (revealed / total * 100.0) if total > 0 else 0.0
            
            # Determine mode
            if wm == PERFECT_ISLAND_WORLD_MAP:
                mode = "island"
            elif wm == FULLY_UNLOCKED_WORLD_MAP_64X64:
                mode = "box"
            elif wm == RESET_WORLD_MAP or revealed == 0:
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
        except Exception:
            return {
                "revealed_cells": 0,
                "total_cells": 4096,
                "percentage": 0.0,
                "is_fully_unlocked": False,
                "is_empty": False,
                "mode": "custom",
                "active_mode": "custom",
            }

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

        # Ensure xp and health are float format required by the game if present and not None
        if self.raw_data.get("xp") is not None:
            try:
                self.raw_data["xp"] = float(self.raw_data["xp"])
            except (ValueError, TypeError):
                pass

        if self.raw_data.get("health") is not None:
            try:
                self.raw_data["health"] = float(self.raw_data["health"])
            except (ValueError, TypeError):
                pass

        # Ensure world values are float format if present
        if isinstance(self.raw_data.get("world"), dict):
            world_dict = self.raw_data["world"]
            if "time_of_day" in world_dict and world_dict["time_of_day"] is not None:
                try:
                    world_dict["time_of_day"] = float(world_dict["time_of_day"])
                except (ValueError, TypeError):
                    pass
            if "severity" in world_dict and world_dict["severity"] is not None:
                try:
                    world_dict["severity"] = float(world_dict["severity"])
                except (ValueError, TypeError):
                    pass

        # Ensure unlocked_items is integer list
        if isinstance(self.raw_data.get("unlocked_items"), list):
            self.raw_data["unlocked_items"] = [int(x) for x in self.raw_data["unlocked_items"]]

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

    def clear_inventory(self):
        """Remove all items from inventory (equipment, clothing, and backpack)."""
        self.items.clear()
        self.raw_data["inventory"] = []
        self._is_modified = True

    def get_presets(self, file_path: Optional[Path | str] = None) -> Dict[str, Any]:
        """Load and return all saved presets from the presets JSON file."""
        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        if not path.exists():
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_preset(self, name: str, description: str = "", file_path: Optional[Path | str] = None) -> bool:
        """Save the current layout (slots 1..24) into a named preset."""
        name = name.strip()
        if not name:
            return False

        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        presets = self.get_presets(path)

        preset_items = []
        for it in self.items:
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

    def load_preset(self, name: str, file_path: Optional[Path | str] = None) -> bool:
        """Load a named preset and replace the current inventory items 1:1."""
        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        presets = self.get_presets(path)
        preset = presets.get(name)
        if not preset:
            return False

        preset_items = preset.get("items", [])
        self.items.clear()

        # Build fresh inventory items with unique sequential GUIDs
        start_guid = 8001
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
            self.items.append(inv_item)

        self.raw_data["inventory"] = [item.to_dict() for item in self.items]
        self._is_modified = True
        return True

    def delete_preset(self, name: str, file_path: Optional[Path | str] = None) -> bool:
        """Delete a preset by name."""
        path = Path(file_path) if file_path else PRESETS_FILE_PATH
        presets = self.get_presets(path)
        if name in presets:
            del presets[name]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(presets, f, indent=2, ensure_ascii=False)
            return True
        return False

    def apply_clothing_set(self, set_name: str, move_displaced_to_backpack: bool = True) -> List[InventoryItem]:
        """
        Equip a complete clothing set into the 6 clothing slots (18, 19, 20, 21, 22, 24).
        Displaces existing worn clothing into backpack (Slot 1) or removes them if move_displaced_to_backpack is False.
        Reuses matching items from backpack if available, or spawns new ones.
        """
        set_def = CLOTHING_SETS.get(set_name)
        if not set_def:
            return []

        clothing_slot_ids = [18, 19, 20, 21, 22, 24]
        target_slots = set_def.get("slots", {})

        # Step 1: Displace or remove items currently in clothing slots
        for it in list(self.items):
            if it.slot in clothing_slot_ids:
                if move_displaced_to_backpack:
                    it.slot = 1
                else:
                    self.items.remove(it)

        # Step 2: Equip items specified by the set
        equipped_items: List[InventoryItem] = []
        for slot_id, item_id in target_slots.items():
            # Check if this item is in the backpack (slot 1)
            candidate = next((it for it in self.items if it.slot == 1 and it.item_id == item_id), None)
            if candidate:
                candidate.slot = slot_id
                equipped_items.append(candidate)
            else:
                # Add new item to slot
                new_it = self.add_item(item_id, slot=slot_id)
                equipped_items.append(new_it)

        self._is_modified = True
        return equipped_items

    def get_active_clothing_set(self) -> Optional[str]:
        """Detect if the currently worn clothing exactly matches any known CLOTHING_SETS."""
        clothing_items = {it.slot: it.item_id for it in self.items if it.slot in [18, 19, 20, 21, 22, 24]}
        for set_key, set_def in CLOTHING_SETS.items():
            expected_slots = set_def.get("slots", {})
            if clothing_items == expected_slots:
                return set_key
        return None

