"""
Configuration constants and paths for hunter-Primal-Inventory-Editor.
"""
from pathlib import Path
import sys


def resource_path(relative_path: str | Path) -> Path:
    """
    Resolve absolute path to a resource file/folder.
    Supports both normal development mode and PyInstaller frozen executables (sys._MEIPASS).
    """
    if hasattr(sys, "_MEIPASS"):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).resolve().parent.parent
    return (base_dir / relative_path).resolve()


BASE_DIR = resource_path("")
DATA_DIR = resource_path("data")
ASSETS_DIR = resource_path("assets")
IMAGES_DIR = ASSETS_DIR / "images"
ICONS_DIR = ASSETS_DIR / "icons"
ITEMS_DIR = ASSETS_DIR / "items"
SLOT_PLACEHOLDERS_DIR = ASSETS_DIR / "slot_placeholders"
CHARACTERS_DIR = ASSETS_DIR / "characters"
MAP_DIR = ASSETS_DIR / "map"
MAP_IMAGE_PATH = MAP_DIR / "world_map.png"
MAP_ICONS_DIR = MAP_DIR / "icons"
APP_ICON_PATH = resource_path("assets/icons/app_icon.ico")

ITEMS_DB_PATH = DATA_DIR / "items_db.json"
SLOT_DEFINITIONS_PATH = DATA_DIR / "slot_definitions.json"
PRESETS_FILE_PATH = DATA_DIR / "presets.json"
CAMPS_DB_PATH = DATA_DIR / "camps.json"

DEFAULT_WINDOW_WIDTH = 1320
DEFAULT_WINDOW_HEIGHT = 850

# Playable Characters in theHunter: Primal
CHARACTERS = [
    {"id": 1000000, "name": "Charakter 1", "gender": "male", "image": "character_1000000.png"},
    {"id": 1000001, "name": "Charakter 2", "gender": "male", "image": "character_1000001.png"},
    {"id": 1000002, "name": "Charakter 3", "gender": "female", "image": "character_1000002.png"},
    {"id": 1000003, "name": "Charakter 4", "gender": "female", "image": "character_1000003.png"},
]

MALE_AVATAR_IDS = {1000000, 1000001}
FEMALE_AVATAR_IDS = {1000002, 1000003}

DOLL_MALE_PATH = IMAGES_DIR / "doll_male.png"
DOLL_FEMALE_PATH = IMAGES_DIR / "doll_female.png"


def get_avatar_gender(avatar_id: int) -> str:
    """Return gender ('male' or 'female') for the given avatar ID."""
    if avatar_id in MALE_AVATAR_IDS:
        return "male"
    return "female"

# Defined 1-Click Clothing Sets
# Slots: 18: Oberteil, 19: Hose, 20: Schuhe, 21: Hut/Helm, 22: Handschuhe, 24: Brille
CLOTHING_SETS = {
    "Pioneer Gear": {
        "name": "Pioneer Gear",
        "name_de": "Pionier-Set (3 Teile)",
        "slots": {
            18: 188,  # Pioneer T-Shirt
            19: 37,   # Pioneer Pants
            20: 63,   # Pioneer Shoes
        }
    },
    "Settler Gear": {
        "name": "Settler Gear",
        "name_de": "Siedler-Set (5 Teile)",
        "slots": {
            21: 47,   # Settler Cap
            18: 29,   # Settler T-Shirt
            22: 22,   # Settler Gloves
            19: 36,   # Settler Pants
            20: 60,   # Settler Shoes
        }
    },
    "Merc Navy": {
        "name": "Merc Navy",
        "name_de": "Merc Navy Set (5 Teile)",
        "slots": {
            21: 48,   # Merc Navy Cap
            18: 26,   # Merc Navy Shirt
            22: 24,   # Merc Navy Gloves
            19: 38,   # Merc Navy Pants
            20: 59,   # Merc Navy Boots
        }
    },
    "Merc Grunt": {
        "name": "Merc Grunt",
        "name_de": "Merc Grunt Set (5 Teile)",
        "slots": {
            21: 45,   # Merc Grunt Boonie
            18: 32,   # Merc Grunt Shirt
            22: 23,   # Merc Grunt Gloves
            19: 40,   # Merc Grunt Pants
            20: 62,   # Merc Grunt Boots
        }
    },
    "Merc Spec Ops": {
        "name": "Merc Spec Ops",
        "name_de": "Merc Spec-Ops Set (5 Teile)",
        "slots": {
            21: 44,   # Merc Spec-Ops Boonie
            18: 88,   # Merc Spec-Ops Shirt
            22: 25,   # Merc Spec-Ops Gloves
            19: 89,   # Merc Spec-Ops Pants
            20: 91,   # Merc Spec-Ops Boots
        }
    },
    "Noble Hunting (Khaki)": {
        "name": "Noble Hunting (Khaki)",
        "name_de": "Noble Hunting Khaki (5 Teile)",
        "slots": {
            21: 90,   # Noble Khaki Hunting Hat
            18: 33,   # Noble Hunting Shirt
            22: 87,   # Noble Hunting Gloves
            19: 41,   # Noble Hunting Pants
            20: 61,   # Noble Hunting Boots
        }
    },
    "Noble Hunting (Camo)": {
        "name": "Noble Hunting (Camo)",
        "name_de": "Noble Hunting Camo (5 Teile)",
        "slots": {
            21: 46,   # Noble Camo Hunting Hat
            18: 33,   # Noble Hunting Shirt
            22: 87,   # Noble Hunting Gloves
            19: 41,   # Noble Hunting Pants
            20: 61,   # Noble Hunting Boots
        }
    },
    "XenoCorps": {
        "name": "XenoCorps",
        "name_de": "XenoCorps Rüstungs-Set (5 Teile)",
        "slots": {
            21: 1013, # XenoCorps Helmet
            18: 1015, # XenoCorps Jacket
            22: 1012, # XenoCorps Gloves
            19: 1014, # XenoCorps Pants
            20: 1011, # XenoCorps Boots
        }
    }
}

BG_EQUIPMENT_PATH = IMAGES_DIR / "bg_equipment.png"
BG_CLOTHING_PATH = IMAGES_DIR / "bg_clothing.png"

# Canvas native dimensions
CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 680

# Tactical Dark Colors & Styling
COLOR_CANVAS_BG = "#101317"
COLOR_PANEL_BG = "#15181E"
COLOR_PANEL_BORDER = "#252B35"
COLOR_SLOT_BG = "#1B1E24"
COLOR_SLOT_BORDER = "#353A42"
COLOR_SLOT_TEXT = "#606875"
COLOR_VALID_DROP = "#2ECC71"      # Neon lime green
COLOR_INVALID_DROP = "#E74C3C"    # Danger red
COLOR_HOVER_DROP = "#5DADE2"      # Tactical blue
COLOR_ACCENT_RED = "#C0392B"

def get_steam_userdata_dirs() -> list[Path]:
    """Find all potential Steam userdata directory paths."""
    candidates: list[Path] = []

    # 1. Primary check: Windows Registry
    if sys.platform == "win32":
        try:
            import winreg
            for root_key in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                for subkey in (r"Software\Valve\Steam", r"SOFTWARE\WOW6432Node\Valve\Steam"):
                    try:
                        with winreg.OpenKey(root_key, subkey) as key:
                            for val_name in ("SteamPath", "InstallPath"):
                                try:
                                    val, _ = winreg.QueryValueEx(key, val_name)
                                    if val:
                                        p = Path(val) / "userdata"
                                        if p.is_dir() and p not in candidates:
                                            candidates.append(p)
                                except OSError:
                                    pass
                    except OSError:
                        pass
        except Exception:
            pass

    # 2. Fallback search across standard directories and drives
    standard_paths = [
        Path("C:/Program Files (x86)/Steam/userdata"),
        Path("C:/Program Files/Steam/userdata"),
        Path("D:/Steam/userdata"),
        Path("E:/Steam/userdata"),
        Path("F:/Steam/userdata"),
    ]
    for p in standard_paths:
        try:
            if p.is_dir() and p not in candidates:
                candidates.append(p)
        except OSError:
            pass

    return candidates


def get_active_steam_user() -> int | None:
    """
    Attempt to read the currently active Steam user ID from the Windows Registry:
    HKEY_CURRENT_USER\\Software\\Valve\\Steam\\ActiveProcess (Wert: ActiveUser).
    Returns the integer account ID if logged in (> 0), or None.
    """
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess") as key:
            val, _ = winreg.QueryValueEx(key, "ActiveUser")
            if isinstance(val, int) and val > 0:
                return val
    except Exception:
        pass
    return None


def find_all_steam_savegames(custom_userdata_path: Path | str | None = None) -> list[Path]:
    """
    Find all theHunter: Primal tHPsave.sav files across Steam userdata folders.
    Pattern: Steam\\userdata\\<Steam-ID>\\322920\\remote\\tHPsave.sav
    Returns a list of unique savegame paths sorted newest first.
    """
    savegames: list[Path] = []
    seen = set()

    if custom_userdata_path:
        dirs = [Path(custom_userdata_path)]
    else:
        dirs = get_steam_userdata_dirs()

    for udir in dirs:
        try:
            if not udir.is_dir():
                continue
            for save_file in udir.glob("*/322920/remote/tHPsave.sav"):
                try:
                    resolved = save_file.resolve()
                    if resolved not in seen and save_file.is_file():
                        seen.add(resolved)
                        savegames.append(save_file)
                except OSError:
                    continue
        except OSError:
            continue

    def _safe_mtime(path: Path) -> float:
        try:
            return path.stat().st_mtime if path.exists() else 0.0
        except OSError:
            return 0.0

    savegames.sort(key=_safe_mtime, reverse=True)
    return savegames


def find_steam_savegame(custom_userdata_path: Path | str | None = None) -> Path | None:
    """
    Attempt to auto-detect the user's theHunter: Primal savegame path.
    1. If 1 save exists: load directly.
    2. If MULTIPLE saves exist:
       a) Primary: match the currently logged in Steam user via Windows Registry (ActiveUser).
       b) Fallback: return the most recently modified savegame.
    """
    savegames = find_all_steam_savegames(custom_userdata_path)
    if not savegames:
        return None
    if len(savegames) == 1:
        return savegames[0]

    active_user = get_active_steam_user()
    if active_user:
        for s in savegames:
            if s.parent.parent.parent.name == str(active_user):
                return s

    return savegames[0]

# Fog of War ("world_map") presets:
# 1. 100% Organisch aufgedeckte Insel (512 Bytes, kalibriert nach 'alle Items und Ganze Karte.txt', alle Lücken gefüllt, inkl. Rand-Lager):
PERFECT_ISLAND_WORLD_MAP = "eJxl0TsOwjAMAFBHHbIgMrAgMfgoPQpHSRAH4SgNO3eAA4DUESSI8Y+qgJeX1LHjqAD1gCAxkkqkFraPvGi8SDOfdkDy1ANUMbsU3M7yk0H7yl77UHSTOwTtKwd0z51NtHrCixlHs7u7BiU3G0Nurp1P2eo79DnX33P9W+bvYq3+Y3STiz4+wrXZ+KdqltG+lwdzZG/SfglF8rsMFblg75JoF9bzjzRz4IHay3+UC8HlF2zVJvNy3Cc3KixWMMUbLsdB2g=="

# 2. Maximaler 512-Byte-Rechteck-Puffer (alle 4096 Zellen 0xFF):
FULLY_UNLOCKED_WORLD_MAP_64X64 = "eJz7/38UjGQAAB7x/hA="

# 3. Experimentelle Multi-Raster Puffer (werden von der Vanilla-Engine als ungültig abgewiesen):
FULLY_UNLOCKED_WORLD_MAP_128X128 = "eJz7/38UjIJRMApGwSgYBSMNAADia/hq"
FULLY_UNLOCKED_WORLD_MAP_256X256 = "eJztwQENAAAAwqD+qW8ON6AAAAAAAAAAgHcD9KPh0g=="

FULLY_UNLOCKED_WORLD_MAP = PERFECT_ISLAND_WORLD_MAP
RESET_WORLD_MAP = "eNpjYBgFIxkAAAIAAAE="

