"""
Capture fresh screenshots of all 4 pages and key sub-views of theHunter: Primal Inventory Editor.
"""
import os
from pathlib import Path
import sys
import time

# Skip global hotkey registration during automated screenshot capture while
# keeping native Windows font rendering (do NOT use offscreen, which lacks fonts).
os.environ["PYTEST_CURRENT_TEST"] = "capture_screenshots"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtWidgets import QApplication
from src.config import DEFAULT_WINDOW_HEIGHT, DEFAULT_WINDOW_WIDTH
from src.ui.main_window import MainWindow


def _settle(app: QApplication, delay: float = 0.08) -> None:
    app.processEvents()
    time.sleep(delay)
    app.processEvents()


def capture_all() -> None:
    app = QApplication.instance() or QApplication(sys.argv)

    win = MainWindow()
    win.resize(1440, 960)
    win.show()
    _settle(app, 0.15)

    # Ensure inventory screenshot shows a realistic loadout (in memory only, never saved)
    if not win.inventory_manager.items:
        for item_id, slot, qty in [
            (346, 2, 1),   # .700 Rifle
            (350, 8, 20),  # .700 Ammo
            (181, 5, 1),   # Scope
            (369, 3, 1),   # Crossbow
            (370, 9, 30),  # Bolts
            (352, 4, 1),   # Machete
            (165, 11, 5),  # Medkit
            (365, 12, 1),  # Binoculars / Tool
            (384, 1, 1),   # Massacre Shotgun
            (351, 1, 25),  # Ammo
            (367, 1, 1),   # Tactical Axe
            (366, 1, 1),   # Transmitter
            (372, 1, 1),   # 5.56 Rifle
            (373, 1, 60),  # 5.56 Ammo
        ]:
            if win.inventory_manager.db.get_item_info(item_id):
                win.inventory_manager.add_item(item_id, slot)
        win.inventory_manager.apply_clothing_set("xenocorps", False)
        win.inventory_manager._is_modified = False
        win.scene.refresh_items()
        _settle(app, 0.1)

    out_dir = Path("assets/images")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Page 1: Inventory - Equipment Tab
    win._switch_page("inventory")
    win.scene.switch_tab("equipment")
    _settle(app)
    pix_inv = win.grab()
    pix_inv.save(str(out_dir / "screenshot_page_inventory.png"))
    pix_inv.save(str(out_dir / "screenshot_equipment.png"))
    print("Saved screenshot_page_inventory.png")

    # 1b. Page 1: Inventory - Clothing Tab
    win.scene.switch_tab("clothing")
    _settle(app)
    win.grab().save(str(out_dir / "screenshot_clothing.png"))
    print("Saved screenshot_clothing.png")

    # 1c. Page 1: Inventory - Image-first Outfit Menu popup
    from src.ui.outfit_menu import OutfitMenu

    outfit_menu = OutfitMenu(
        active_set="xenocorps",
        move_to_bp_checked=True,
        parent=win,
    )
    outfit_menu.adjustSize()
    outfit_menu.show()
    _settle(app, 0.12)
    outfit_menu.grab().save(str(out_dir / "screenshot_outfit_menu.png"))
    outfit_menu.close()
    _settle(app)
    print("Saved screenshot_outfit_menu.png")

    # 1d. Page 1: Inventory - Catalog Drawer Open
    win.scene.switch_tab("equipment")
    if not win.catalog_drawer.isVisible():
        win._toggle_catalog()
    _settle(app)
    win.grab().save(str(out_dir / "screenshot_catalog.png"))
    print("Saved screenshot_catalog.png")
    if win.catalog_drawer.isVisible():
        win._toggle_catalog()
    _settle(app)

    # 2. Page 2: Map & Spawn Points
    win._switch_page("map")
    _settle(app, 0.15)
    win.map_view.fit_island_in_view()
    _settle(app)
    win.grab().save(str(out_dir / "screenshot_page_map.png"))
    print("Saved screenshot_page_map.png")

    # Fog of War modes (Island, Block 64x64, Reset)
    if hasattr(win.map_view, "btn_fog_island"):
        win.map_view.btn_fog_island.click()
        win.map_view.fit_island_in_view()
        _settle(app)
        win.grab().save(str(out_dir / "screenshot_map_island.png"))
        print("Saved screenshot_map_island.png")

        win.map_view.btn_fog_box.click()
        _settle(app)
        win.grab().save(str(out_dir / "screenshot_map_box.png"))
        print("Saved screenshot_map_box.png")

        win.map_view.btn_fog_reset.click()
        _settle(app)
        win.grab().save(str(out_dir / "screenshot_map_reset.png"))
        print("Saved screenshot_map_reset.png")

        # Restore organic island mode
        win.map_view.btn_fog_island.click()
        _settle(app)

    # 3. Page 3: Profil (Character + Attributes + Blueprints + Savegame Info)
    win._switch_page("player_world")
    _settle(app, 0.12)
    pix_prof = win.grab()
    pix_prof.save(str(out_dir / "screenshot_page_profile.png"))
    pix_prof.save(str(out_dir / "screenshot_page_player_world.png"))
    print("Saved screenshot_page_profile.png")

    # 4. Page 4: Live-Cheats (13 Cheats, Dino-ESP, Live World & Weather, Live Player Stats)
    win._switch_page("cheats")
    _settle(app, 0.12)
    win.grab().save(str(out_dir / "screenshot_page_cheats.png"))
    print("Saved screenshot_page_cheats.png")

    win.close()
    _settle(app)


if __name__ == "__main__":
    capture_all()
