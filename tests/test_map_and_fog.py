"""
Tests for Map View, Camp Coordinates, Player Marker Spawning, and Fog of War modes.
"""
from pathlib import Path
import base64
import json
import os
import sys
import unittest
import zlib

# Ensure headless Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QApplication

from src.config import (
    CAMPS_DB_PATH,
    FULLY_UNLOCKED_WORLD_MAP,
    FULLY_UNLOCKED_WORLD_MAP_64X64,
    FULLY_UNLOCKED_WORLD_MAP_128X128,
    FULLY_UNLOCKED_WORLD_MAP_256X256,
    MAP_ICONS_DIR,
    MAP_IMAGE_PATH,
    PERFECT_ISLAND_WORLD_MAP,
    RESET_WORLD_MAP,
)
from src.core import InventoryManager
from src.ui.main_window import MainWindow
from src.ui.map_view import CampMarkerItem, MapView, PlayerMarkerItem


def test_map_and_spawn_point_feature():
    app = QApplication.instance() or QApplication([])

    # 1. Verify Assets
    assert MAP_IMAGE_PATH.exists(), f"Map image missing: {MAP_IMAGE_PATH}"
    assert MAP_IMAGE_PATH.stat().st_size > 1024 * 1024, "Map image suspiciously small"

    assert CAMPS_DB_PATH.exists(), f"Camps DB missing: {CAMPS_DB_PATH}"
    with open(CAMPS_DB_PATH, "r", encoding="utf-8") as f:
        camps = json.load(f)
    assert len(camps) == 25, f"Expected exactly 25 camps, found {len(camps)}"

    expected_icons = ["crown.png", "research.png", "military.png", "pioneer.png", "makeshift.png", "tribal.png", "player.png"]
    for icon_name in expected_icons:
        ipath = MAP_ICONS_DIR / icon_name
        assert ipath.exists(), f"Icon {icon_name} missing from {MAP_ICONS_DIR}"
        pm = QPixmap(str(ipath))
        assert not pm.isNull(), f"Failed to load QPixmap for {icon_name}"

    # 2. Verify InventoryManager Spawn Logic
    im = InventoryManager()
    assert im.player_position is None

    # Test setting spawn with dead player (health <= 0)
    im.player_health = -10.0
    im.set_player_spawn(x=440.0, y=301.5, z=-1451.0, yaw=1.57)
    assert im.player_position is not None
    assert im.player_position["x"] == 440.0
    assert im.player_position["y"] == 301.5
    assert im.player_position["z"] == -1451.0
    assert im.player_position["yaw"] == 1.57
    assert im.is_modified is True

    # Test get_closest_camp
    closest = im.get_closest_camp(camps)
    assert closest is not None
    assert closest["id"] == "sir_arthurs_folly", f"Expected Sir Arthur's Folly, got {closest['name']}"

    # Test closest camp to far south Site A (x=2400, y=-5400)
    im.set_player_spawn(x=2400.0, y=205.0, z=-5400.0)
    closest_site_a = im.get_closest_camp(camps)
    assert closest_site_a["id"] == "site_a"

    # 3. Verify MapView Widget
    map_view = MapView()
    map_view.resize(1000, 700)
    app.processEvents()

    assert len(map_view.scene.camp_markers) == 25, f"Expected 25 markers in scene, got {len(map_view.scene.camp_markers)}"

    # Test selection (preview)
    selected_signals = []
    map_view.camp_selected.connect(selected_signals.append)

    map_view.select_camp("bushwhack_meadows")
    assert map_view.selected_camp is not None
    assert map_view.selected_camp["id"] == "bushwhack_meadows"
    assert map_view.scene.camp_markers["bushwhack_meadows"].is_selected is True
    assert map_view.scene.camp_markers["sir_arthurs_folly"].is_selected is False
    assert len(selected_signals) == 1
    assert selected_signals[0]["id"] == "bushwhack_meadows"
    assert map_view.btn_set_spawn.isEnabled() is True
    assert "📍" in map_view.btn_set_spawn.text()

    # Test visual feedback on button
    map_view.show_spawn_confirmed()
    assert "✓" in map_view.btn_set_spawn.text()
    map_view._reset_spawn_button()
    assert "📍" in map_view.btn_set_spawn.text()

    # Test setting active camp by coordinates
    map_view.set_active_camp_by_coordinates(440.0, -1451.0)
    assert map_view.selected_camp["id"] == "sir_arthurs_folly"
    assert map_view.scene.camp_markers["sir_arthurs_folly"].is_selected is True

    # Test clearing player marker
    map_view.clear_player_marker()
    assert map_view.selected_camp is None
    assert map_view.btn_set_spawn.isEnabled() is False

    # 4. Verify MainWindow Integration
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()

    # Check navigation tabs
    assert hasattr(win, "btn_nav_map")
    assert win.btn_nav_map in win.nav_button_group.buttons()
    assert len(win.nav_button_group.buttons()) == 5

    # Switch to Map page via navigation (now page 1)
    win._switch_page("map")
    app.processEvents()
    assert win.stack.currentIndex() == 1
    assert win.btn_nav_map.isChecked() is True

    # Preview selection
    old_pos = dict(win.inventory_manager.player_position) if win.inventory_manager.player_position else None
    win.map_view.select_camp("the_great_egg")
    app.processEvents()

    assert win.map_view.selected_camp["id"] == "the_great_egg"
    assert win.map_view.scene.camp_markers["the_great_egg"].is_selected is True
    assert "📍" in win.map_view.btn_set_spawn.text()
    assert win.inventory_manager.player_position == old_pos

    # Active Commit
    win.map_view.btn_set_spawn.click()
    app.processEvents()

    pos = win.inventory_manager.player_position
    assert pos is not None
    assert pos["x"] == 4711.0
    assert pos["z"] == -3341.0
    assert pos["y"] == 301.5
    assert win.map_view.scene.player_marker.isVisible() is True
    assert win.map_view.scene.player_marker.pos().x() == 2048.0 + 4711.0 / 8.0
    assert win.map_view.scene.player_marker.pos().y() == 2048.0 + (-3341.0) / 8.0
    assert "✓" in win.map_view.btn_set_spawn.text()
    assert "Spawnpunkt erfolgreich auf" in win.statusBar().currentMessage()


def test_fog_of_war_feature():
    # 1. Test config constants
    for const_str, expected_len in [
        (FULLY_UNLOCKED_WORLD_MAP_64X64, 512),
        (FULLY_UNLOCKED_WORLD_MAP_128X128, 2048),
        (FULLY_UNLOCKED_WORLD_MAP_256X256, 8192),
    ]:
        decomp = zlib.decompress(base64.b64decode(const_str))
        assert len(decomp) == expected_len, f"Expected {expected_len} bytes, got {len(decomp)}"
        assert all(b == 255 for b in decomp), "All bytes must be 0xFF"

    decomp_reset = zlib.decompress(base64.b64decode(RESET_WORLD_MAP))
    assert len(decomp_reset) == 512, f"Expected 512 bytes, got {len(decomp_reset)}"
    assert all(b == 0 for b in decomp_reset), "All bytes in RESET_WORLD_MAP must be 0x00"

    # 2. Test InventoryManager Fog of War methods
    im = InventoryManager()
    initial_stats = im.get_map_revealed_stats()
    assert initial_stats["revealed_cells"] == 0
    assert initial_stats["is_empty"] is True
    assert im.get_active_fog_mode() == "reset"

    # Reveal island map (organic 100%)
    im.reveal_island_map()
    assert im.is_modified is True
    assert im.world_map == PERFECT_ISLAND_WORLD_MAP
    assert im.get_active_fog_mode() == "island"
    stats_isl = im.get_map_revealed_stats()
    assert stats_isl["percentage"] > 60.0
    assert stats_isl["revealed_cells"] == 2615
    assert stats_isl["mode"] == "island"

    # Reveal box map (full 64x64 / 0xFF)
    im.reveal_box_map()
    assert im.world_map == FULLY_UNLOCKED_WORLD_MAP_64X64
    assert im.get_active_fog_mode() == "box"
    stats_box = im.get_map_revealed_stats()
    assert stats_box["percentage"] == 100.0
    assert stats_box["revealed_cells"] == 4096
    assert stats_box["mode"] == "box"

    # Reset map fog
    im.reset_map_fog()
    assert im.world_map == RESET_WORLD_MAP
    assert im.get_active_fog_mode() == "reset"
    stats_reset = im.get_map_revealed_stats()
    assert stats_reset["revealed_cells"] == 0
    assert stats_reset["total_cells"] == 4096
    assert stats_reset["percentage"] == 0.0
    assert stats_reset["is_fully_unlocked"] is False
    assert stats_reset["is_empty"] is True
    assert stats_reset["mode"] == "reset"

    # 3. Test UI integration in PlayerWorldSettingsView and MapView
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    app.processEvents()

    pw_view = win.player_world_view
    map_view = win.map_view

    # Verify fog controls are removed from card_world (clean UI)
    assert not hasattr(pw_view.card_world, "btn_reveal_island")
    assert not hasattr(pw_view.card_world, "btn_reveal_box")
    assert not hasattr(pw_view.card_world, "btn_reset_fog")
    assert not hasattr(pw_view.card_world, "lbl_fog_status")

    # Verify buttons and overlay item in MapView
    assert hasattr(map_view, "btn_fog_island")
    assert hasattr(map_view, "btn_fog_box")
    assert hasattr(map_view, "btn_fog_reset")
    assert hasattr(map_view, "btn_fog_toggle")
    assert map_view.scene.fog_overlay_item is not None
    assert map_view.scene.fog_outline_item is not None

    # Test island button in MapView
    map_view.btn_fog_island.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "island"
    assert map_view.scene.fog_overlay_item.mode == "island"
    assert "#2ECC71" in map_view.btn_fog_island.styleSheet()

    # Test box button in MapView
    map_view.btn_fog_box.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "box"
    assert map_view.scene.fog_overlay_item.mode in ("box", "block")
    assert "#F1C40F" in map_view.btn_fog_box.styleSheet()

    # Test reset button in MapView
    map_view.btn_fog_reset.click()
    app.processEvents()
    assert win.inventory_manager.get_active_fog_mode() == "reset"
    assert map_view.scene.fog_overlay_item.mode == "reset"
    assert "#E74C3C" in map_view.btn_fog_reset.styleSheet()

    # Test local view toggle button
    assert map_view.fog_visible is True
    assert map_view.scene.fog_overlay_item.overlay_visible is True
    assert map_view.btn_fog_toggle.text() == "[ 👁️ Nebel anzeigen ]"
    assert "#1E3A5F" in map_view.btn_fog_toggle.styleSheet()

    map_view.btn_fog_toggle.click()
    app.processEvents()
    assert map_view.fog_visible is False
    assert map_view.scene.fog_overlay_item.overlay_visible is False
    assert map_view.btn_fog_toggle.text() == "[ 👁️ Nebel anzeigen ]"
    assert "#1D232F" in map_view.btn_fog_toggle.styleSheet()
    assert win.inventory_manager.get_active_fog_mode() == "reset"

    map_view.btn_fog_toggle.click()
    app.processEvents()
    assert map_view.fog_visible is True
    assert map_view.scene.fog_overlay_item.overlay_visible is True
    assert map_view.btn_fog_toggle.text() == "[ 👁️ Nebel anzeigen ]"
    assert "#1E3A5F" in map_view.btn_fog_toggle.styleSheet()

    # Verify that PERFECT_ISLAND_WORLD_MAP decompresses to exactly 512 bytes
    island_decomp = zlib.decompress(base64.b64decode(PERFECT_ISLAND_WORLD_MAP))
    assert len(island_decomp) == 512, f"Expected 512 bytes, got {len(island_decomp)}"

    win.close()
    app.processEvents()


class TestMapAndFog(unittest.TestCase):
    def test_map_and_spawn_point_feature(self):
        test_map_and_spawn_point_feature()

    def test_fog_of_war_feature(self):
        test_fog_of_war_feature()


if __name__ == "__main__":
    unittest.main()
