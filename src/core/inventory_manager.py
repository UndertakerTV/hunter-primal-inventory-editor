"""
Savegame inventory manager: handles loading, parsing, modifying, and saving tHPsave.sav files.
Coordinates inventory slots, character stats, world settings, presets, and fog-of-war.
"""
from datetime import datetime
import json
from pathlib import Path
import shutil
from typing import Any, Callable, Dict, List, Optional

from ..config import (
    CLOTHING_SETS,
    FULLY_UNLOCKED_WORLD_MAP_64X64,
    PERFECT_ISLAND_WORLD_MAP,
    PRESETS_FILE_PATH,
    RESET_WORLD_MAP,
)
from .fog_manager import FogManager
from .item import InventoryItem
from .item_database import ItemDatabase
from .item_rules import CLOTHING_SLOT_IDS, ItemRules
from .live_memory import (
    GameProcess,
    LiveMemoryError,
    apply_live_inventory,
    find_game_pid,
    read_live_inventory,
)
from .preset_manager import PresetManager


class InventoryManager:
    """Core savegame manager providing full control over items, stats, world, and fog."""

    def __init__(self):
        self.db = ItemDatabase()
        self.preset_mgr = PresetManager(self.db)
        self.current_filepath: Optional[Path] = None
        self.raw_data: Dict[str, Any] = {}
        self.items: List[InventoryItem] = []
        self._modified_listeners: List[Callable[[bool], None]] = []
        self.__is_modified: bool = False
        self.live_mode: bool = False
        self.live_pid: Optional[int] = None
        self._live_guid_to_local_id: Dict[str, int] = {}

    @property
    def _is_modified(self) -> bool:
        return self.__is_modified

    @_is_modified.setter
    def _is_modified(self, value: bool) -> None:
        new_val = bool(value)
        changed = self.__is_modified != new_val
        self.__is_modified = new_val
        if changed:
            for cb in list(self._modified_listeners):
                cb(new_val)

    def add_modified_listener(self, callback: Callable[[bool], None]) -> None:
        if callback not in self._modified_listeners:
            self._modified_listeners.append(callback)

    @property
    def is_modified(self) -> bool:
        return self.__is_modified

    # --------------------------------------------------------------------------
    # Player Stats & Attributes
    # --------------------------------------------------------------------------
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
    def avatar_gender(self) -> str:
        """Return gender ('male' or 'female') for the current avatar."""
        from ..config import get_avatar_gender
        return get_avatar_gender(self.avatar)

    @property
    def seen_intro(self) -> bool:
        return bool(self.raw_data.get("seen_intro", False))

    @seen_intro.setter
    def seen_intro(self, value: bool):
        self.raw_data["seen_intro"] = bool(value)
        self._is_modified = True

    # --------------------------------------------------------------------------
    # Blueprints / Unlocked Items
    # --------------------------------------------------------------------------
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

    # --------------------------------------------------------------------------
    # World Environment & Dinosaur Kills
    # --------------------------------------------------------------------------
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
        return self.kill_stats.get(dino_key, 0)

    def set_kill_count(self, dino_key: str, count: int):
        if not isinstance(self.raw_data.get("kills"), dict):
            self.raw_data["kills"] = {}
        self.raw_data["kills"][dino_key] = int(count)
        self._is_modified = True

    # --------------------------------------------------------------------------
    # Player Spawn Position & Map
    # --------------------------------------------------------------------------
    @property
    def player_position(self) -> Optional[Dict[str, float]]:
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
        pos = self.player_position
        if not pos or not camps:
            return None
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

    # --------------------------------------------------------------------------
    # Fog of War Delegations (FogManager)
    # --------------------------------------------------------------------------
    @property
    def world_map(self) -> str:
        return str(self.raw_data.get("world_map", ""))

    @world_map.setter
    def world_map(self, value: str):
        self.raw_data["world_map"] = str(value)
        self._is_modified = True

    def reveal_island_map(self):
        self.world_map = FogManager.get_preset_for_mode("island")

    def reveal_box_map(self):
        self.world_map = FogManager.get_preset_for_mode("box")

    def reveal_entire_map(self):
        self.reveal_island_map()

    def reset_map_fog(self):
        self.world_map = FogManager.get_preset_for_mode("reset")

    def set_fog_mode(self, mode: str):
        self.world_map = FogManager.get_preset_for_mode(mode)

    def get_active_fog_mode(self) -> str:
        return FogManager.get_active_fog_mode(self.world_map)

    def get_map_revealed_stats(self) -> Dict[str, Any]:
        return FogManager.get_map_revealed_stats(self.raw_data.get("world_map"))

    # --------------------------------------------------------------------------
    # Savegame File I/O
    # --------------------------------------------------------------------------
    def load_file(self, filepath: str | Path) -> bool:
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.current_filepath = path
        self.raw_data = data
        self.items = []
        self.live_mode = False
        self.live_pid = None
        self._live_guid_to_local_id.clear()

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
        if target_path:
            save_path = Path(target_path)
        elif self.current_filepath:
            save_path = self.current_filepath
        else:
            raise ValueError("No file path specified to save.")

        if create_backup and save_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = save_path.with_name(f"{save_path.name}.bak_{timestamp}")
            shutil.copy2(save_path, backup_path)

        self.raw_data["inventory"] = [item.to_dict() for item in self.items]

        for float_field in ("xp", "health"):
            if self.raw_data.get(float_field) is not None:
                try:
                    self.raw_data[float_field] = float(self.raw_data[float_field])
                except (ValueError, TypeError):
                    pass

        if isinstance(self.raw_data.get("world"), dict):
            for wf in ("time_of_day", "severity"):
                if self.raw_data["world"].get(wf) is not None:
                    try:
                        self.raw_data["world"][wf] = float(self.raw_data["world"][wf])
                    except (ValueError, TypeError):
                        pass

        if isinstance(self.raw_data.get("unlocked_items"), list):
            self.raw_data["unlocked_items"] = [int(x) for x in self.raw_data["unlocked_items"]]

        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(self.raw_data, f, indent=None, separators=(',', ':'))

        self.current_filepath = save_path
        self._is_modified = False
        return save_path

    # --------------------------------------------------------------------------
    # Live Game Memory I/O
    # --------------------------------------------------------------------------
    @staticmethod
    def is_game_running() -> Optional[int]:
        """Return PID of theHunterPrimal.exe if running, else None."""
        return find_game_pid()

    def load_live_inventory(self, pid: Optional[int] = None) -> bool:
        """Read current inventory directly from the running game's CItemManager."""
        target_pid = pid if pid is not None else find_game_pid()
        if not target_pid:
            raise LiveMemoryError("Spielprozess (theHunterPrimal.exe) läuft nicht.")

        with GameProcess(target_pid) as proc:
            live_entries = read_live_inventory(proc)

        self.items = []
        self._live_guid_to_local_id = {}
        for entry in live_entries:
            item_id = entry["item_id"]
            info = self.db.get_item_info(item_id) if item_id is not None else None
            inv_item = InventoryItem.from_dict(
                {
                    "guid": entry["guid"],
                    "health": entry["health"],
                    "item_id": item_id,
                    "slot": entry["slot"],
                },
                info,
            )
            self.items.append(inv_item)
            self._live_guid_to_local_id[inv_item.guid] = int(entry["local_id"])

        self.live_mode = True
        self.live_pid = target_pid
        self._is_modified = False
        return True

    def save_live_inventory(self) -> tuple[int, int, int, int]:
        """Synchronize current editor items into the running game's CItemManager."""
        target_pid = find_game_pid() or self.live_pid
        if not target_pid:
            raise LiveMemoryError("Spielprozess (theHunterPrimal.exe) läuft nicht mehr.")

        desired = [it.to_dict() for it in self.items]
        with GameProcess(target_pid) as proc:
            stats = apply_live_inventory(proc, desired, self._live_guid_to_local_id)

        self.load_live_inventory(target_pid)
        return stats

    def create_manual_backup(self) -> Optional[Path]:
        """Create a timestamped backup copy of current savegame (tHPsave.sav.bak_YYYYMMDD_HHMMSS)."""
        if not self.current_filepath or not self.current_filepath.exists():
            return None
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.current_filepath.with_name(f"{self.current_filepath.name}.bak_{timestamp}")
        shutil.copy2(self.current_filepath, backup_path)
        return backup_path

    # --------------------------------------------------------------------------
    # Inventory Item Operations
    # --------------------------------------------------------------------------
    def get_item_by_guid(self, guid: str) -> Optional[InventoryItem]:
        for it in self.items:
            if it.guid == guid:
                return it
        return None

    def get_items_in_slot(self, slot_id: int) -> List[InventoryItem]:
        return [it for it in self.items if it.slot == slot_id]

    def move_item_to_slot(self, guid: str, new_slot_id: int) -> bool:
        item = self.get_item_by_guid(guid)
        if not item:
            return False

        if not ItemRules.is_slot_allowed(item, new_slot_id):
            return False

        if new_slot_id != 1:
            for occupant in self.get_items_in_slot(new_slot_id):
                if occupant.guid != guid:
                    occupant.slot = 1

        item.slot = new_slot_id
        self._is_modified = True
        return True

    def add_item(self, item_id: int, slot: int = 1, health: Optional[float] = None) -> InventoryItem:
        info = self.db.get_item_info(item_id)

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
        before_len = len(self.items)
        self.items = [it for it in self.items if it.guid != guid]
        if len(self.items) < before_len:
            self._is_modified = True
            return True
        return False

    def clear_inventory(self):
        self.items.clear()
        self.raw_data["inventory"] = []
        self._is_modified = True

    # --------------------------------------------------------------------------
    # Presets & Clothing Sets
    # --------------------------------------------------------------------------
    def get_presets(self, file_path: Optional[Path | str] = None) -> Dict[str, Any]:
        return self.preset_mgr.get_presets(file_path)

    def save_preset(self, name: str, description: str = "", file_path: Optional[Path | str] = None) -> bool:
        return self.preset_mgr.save_preset(name, self.items, description, file_path)

    def load_preset(self, name: str, file_path: Optional[Path | str] = None) -> bool:
        presets = self.get_presets(file_path)
        preset = presets.get(name)
        if not preset:
            return False

        self.items = self.preset_mgr.build_items_from_preset(preset)
        self.raw_data["inventory"] = [item.to_dict() for item in self.items]
        self._is_modified = True
        return True

    def delete_preset(self, name: str, file_path: Optional[Path | str] = None) -> bool:
        return self.preset_mgr.delete_preset(name, file_path)

    def apply_clothing_set(self, set_name: str, move_displaced_to_backpack: bool = True) -> List[InventoryItem]:
        set_def = CLOTHING_SETS.get(set_name)
        if not set_def:
            return []

        target_slots = set_def.get("slots", {})

        for it in list(self.items):
            if it.slot in CLOTHING_SLOT_IDS:
                if move_displaced_to_backpack:
                    it.slot = 1
                else:
                    self.items.remove(it)

        equipped_items: List[InventoryItem] = []
        for slot_id, item_id in target_slots.items():
            candidate = next((it for it in self.items if it.slot == 1 and it.item_id == item_id), None)
            if candidate:
                candidate.slot = slot_id
                equipped_items.append(candidate)
            else:
                new_it = self.add_item(item_id, slot=slot_id)
                equipped_items.append(new_it)

        self._is_modified = True
        return equipped_items

    def get_active_clothing_set(self) -> Optional[str]:
        return ItemRules.detect_active_clothing_set(self.items)
