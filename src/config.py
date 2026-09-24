"""
Configuration constants and paths for hunter-Primal-Inventory-Editor.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
ICONS_DIR = ASSETS_DIR / "icons"
ITEMS_DIR = ASSETS_DIR / "items"
SLOT_PLACEHOLDERS_DIR = ASSETS_DIR / "slot_placeholders"
CHARACTERS_DIR = ASSETS_DIR / "characters"
MAP_DIR = ASSETS_DIR / "map"
MAP_IMAGE_PATH = MAP_DIR / "world_map.png"
MAP_ICONS_DIR = MAP_DIR / "icons"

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

def find_steam_savegame() -> Path | None:
    """Attempt to auto-detect the user's theHunter: Primal savegame path."""
    steam_path = Path("C:/Program Files (x86)/Steam/userdata")
    if not steam_path.exists():
        return None
    
    matches = list(steam_path.glob("*/322920/remote/tHPsave.sav"))
    if matches:
        return matches[0]
    return None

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

