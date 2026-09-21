"""
Configuration constants and paths for hunter-Primal-Inventory-Editor.
"""
from pathlib import Path
import glob
import json
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
ICONS_DIR = ASSETS_DIR / "icons"
ITEMS_DIR = ASSETS_DIR / "items"
SLOT_PLACEHOLDERS_DIR = ASSETS_DIR / "slot_placeholders"

ITEMS_DB_PATH = DATA_DIR / "items_db.json"
SLOT_DEFINITIONS_PATH = DATA_DIR / "slot_definitions.json"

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
