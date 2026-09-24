"""
Unified verification test runner for theHunter: Primal Savegame & Inventory GUI Editor.
Modularized into submodules:
- test_inventory_core.py
- test_character_and_world.py
- test_map_and_fog.py
- test_ui_components.py
"""
from pathlib import Path
import os
import sys

# Force Qt offscreen platform for headless execution without blocking
os.environ["QT_QPA_PLATFORM"] = "offscreen"

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Import and re-export all test functions for complete backward compatibility
from tests.test_inventory_core import (
    test_databases,
    test_inventory_manager,
    test_rocks_and_enlarged_slots,
    test_asset_cleanup_and_loading_priority,
    test_clear_inventory_feature,
    test_preset_system_feature,
    test_clothing_sets_feature,
)

from tests.test_character_and_world import (
    test_character_selection_feature,
    test_player_and_world_settings_feature,
    test_dynamic_character_doll_gender_feature,
)

from tests.test_map_and_fog import (
    test_map_and_spawn_point_feature,
    test_fog_of_war_feature,
)

from tests.test_ui_components import (
    test_qt_ui,
    test_auto_scaling_and_drag_precision,
    test_ui_redundancy_cleanup,
    test_image_quality_and_slot_fill,
    test_item_catalog_drawer_and_spawning,
    test_proportional_scaling_for_wide_items,
)

__all__ = [
    "test_databases",
    "test_inventory_manager",
    "test_qt_ui",
    "test_auto_scaling_and_drag_precision",
    "test_ui_redundancy_cleanup",
    "test_rocks_and_enlarged_slots",
    "test_image_quality_and_slot_fill",
    "test_asset_cleanup_and_loading_priority",
    "test_item_catalog_drawer_and_spawning",
    "test_proportional_scaling_for_wide_items",
    "test_clear_inventory_feature",
    "test_preset_system_feature",
    "test_clothing_sets_feature",
    "test_character_selection_feature",
    "test_map_and_spawn_point_feature",
    "test_player_and_world_settings_feature",
    "test_dynamic_character_doll_gender_feature",
    "test_fog_of_war_feature",
]


def run_all_tests():
    """Execute all modular test suites in logical dependency order."""
    print("Running Core Inventory & Database tests...")
    test_databases()
    print("[OK] test_databases")
    test_inventory_manager()
    print("[OK] test_inventory_manager")
    test_rocks_and_enlarged_slots()
    print("[OK] test_rocks_and_enlarged_slots")
    test_asset_cleanup_and_loading_priority()
    print("[OK] test_asset_cleanup_and_loading_priority")
    test_clear_inventory_feature()
    print("[OK] test_clear_inventory_feature")
    test_preset_system_feature()
    print("[OK] test_preset_system_feature")
    test_clothing_sets_feature()
    print("[OK] test_clothing_sets_feature")

    print("\nRunning Character & World Settings tests...")
    test_character_selection_feature()
    print("[OK] test_character_selection_feature")
    test_player_and_world_settings_feature()
    print("[OK] test_player_and_world_settings_feature")
    test_dynamic_character_doll_gender_feature()
    print("[OK] test_dynamic_character_doll_gender_feature")

    print("\nRunning Map & Fog of War tests...")
    test_map_and_spawn_point_feature()
    print("[OK] test_map_and_spawn_point_feature")
    test_fog_of_war_feature()
    print("[OK] test_fog_of_war_feature")

    print("\nRunning UI & Canvas Component tests...")
    test_qt_ui()
    print("[OK] test_qt_ui")
    test_auto_scaling_and_drag_precision()
    print("[OK] test_auto_scaling_and_drag_precision")
    test_ui_redundancy_cleanup()
    print("[OK] test_ui_redundancy_cleanup")
    test_image_quality_and_slot_fill()
    print("[OK] test_image_quality_and_slot_fill")
    test_item_catalog_drawer_and_spawning()
    print("[OK] test_item_catalog_drawer_and_spawning")
    test_proportional_scaling_for_wide_items()
    print("[OK] test_proportional_scaling_for_wide_items")

    print("\n" + "=" * 50)
    print("ALL 17 TEST SUITES PASSED SUCCESSFULLY!")
    print("=" * 50)


if __name__ == "__main__":
    run_all_tests()
