"""
Shared test fixtures, mock savegame data, and helpers for theHunter: Primal Inventory Editor test suite.
"""
import copy
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Dict, Generator, Optional

import pytest

from src.config import PERFECT_ISLAND_WORLD_MAP

# Force Qt offscreen platform for headless execution without display errors
os.environ["QT_QPA_PLATFORM"] = "offscreen"

SAMPLE_SAVEGAME_DATA: Dict[str, Any] = {
    "avatar": 1000000,
    "collectable": {
        "rock": 50
    },
    "health": 3062.5,
    "inventory": [
        {"guid": "8001", "health": -2.0, "item_id": 1005, "slot": 2},  # Improvised Machete
        {"guid": "8002", "health": -2.0, "item_id": 1006, "slot": 3},  # .50 Sniper Rifle
        {"guid": "8003", "health": -2.0, "item_id": 1004, "slot": 5},  # .50 Scope
        {"guid": "8004", "health": -2.0, "item_id": 1007, "slot": 8},  # .50 Ammo
        {"guid": "8005", "health": -2.0, "item_id": 1001, "slot": 11}, # Health Canister Low
        {"guid": "8006", "health": -2.0, "item_id": 174, "slot": 24},  # Pilot Sunglasses
        {"guid": "8007", "health": -2.0, "item_id": 47, "slot": 21},   # Settler Cap
        {"guid": "8008", "health": -2.0, "item_id": 29, "slot": 18},   # Settler T-Shirt
        {"guid": "8009", "health": -2.0, "item_id": 22, "slot": 22},   # Settler Gloves
        {"guid": "8010", "health": -2.0, "item_id": 36, "slot": 19},   # Settler Pants
        {"guid": "8011", "health": -2.0, "item_id": 60, "slot": 20},   # Settler Shoes
        {"guid": "8012", "health": -2.0, "item_id": 1017, "slot": 1},  # Supply Drop Beacon
        {"guid": "8013", "health": -2.0, "item_id": 1008, "slot": 1},  # Tactical Axe
        {"guid": "8014", "health": -2.0, "item_id": 1016, "slot": 1},  # Crossbow
        {"guid": "8015", "health": -2.0, "item_id": 1019, "slot": 1},  # Crossbow Bolts
    ],
    "kills": {
        "quetzalcoatlus": 4,
        "t_rex": 12,
        "t_rex_primal": 2,
        "triceratops": 8,
        "utahraptor": 15,
        "velociraptor": 30
    },
    "position": {
        "x": 24.0,
        "y": 206.5,
        "yaw": 0.5,
        "z": -450.0
    },
    "seen_intro": True,
    "tokens": 999999,
    "unlocked_items": [1008, 1009, 1010, 1016, 1017, 1018, 1019],
    "world": {
        "severity": 1.25,
        "time_of_day": 14.5
    },
    "world_map": PERFECT_ISLAND_WORLD_MAP
}


def get_sample_savegame_dict() -> Dict[str, Any]:
    """Return a deep copy of the standard sample savegame dictionary."""
    return copy.deepcopy(SAMPLE_SAVEGAME_DATA)


def create_temp_savegame(data: Optional[Dict[str, Any]] = None) -> Path:
    """Create a temporary savegame file on disk populated with valid JSON."""
    payload = data if data is not None else get_sample_savegame_dict()
    fd, path_str = tempfile.mkstemp(suffix=".sav", prefix="tHPsave_test_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    return Path(path_str)


def get_headless_app():
    """Ensure a headless QApplication instance is initialized with dark theme."""
    from PyQt6.QtWidgets import QApplication
    from src.utils.window_utils import setup_dark_theme
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    setup_dark_theme(app)
    return app


@pytest.fixture
def sample_save_data() -> Dict[str, Any]:
    """Pytest fixture returning sample savegame dictionary."""
    return get_sample_savegame_dict()


@pytest.fixture
def temp_save_file() -> Generator[Path, None, None]:
    """Pytest fixture providing a temporary savegame file on disk, automatically cleaned up."""
    p = create_temp_savegame()
    yield p
    if p.exists():
        try:
            p.unlink()
        except OSError:
            pass


@pytest.fixture(scope="session")
def qapp():
    """Pytest fixture initializing QApplication for GUI tests."""
    return get_headless_app()
