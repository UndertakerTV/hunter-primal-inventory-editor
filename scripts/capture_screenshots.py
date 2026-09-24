"""
Capture screenshots of all 4 pages and sub-views of theHunter: Primal Inventory Editor.
"""
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from src.config import DEFAULT_WINDOW_HEIGHT, DEFAULT_WINDOW_WIDTH
from src.ui.main_window import MainWindow

def capture_all():
    app = QApplication.instance() or QApplication(sys.argv)
    
    win = MainWindow()
    win.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
    win.show()
    app.processEvents()

    # Load savegame if exists
    save_path = Path(r"C:\Program Files (x86)\Steam\userdata\1121263014\322920\remote\tHPsave.sav")
    if save_path.exists():
        win._load_savegame(save_path)
        app.processEvents()

    out_dir = Path("assets/images")
    out_dir.mkdir(parents=True, exist_ok=True)
    current_artifacts_dir = Path(r"C:\Users\timon\.gemini\antigravity\brain\53ea3ae3-9324-46d8-9601-d8e86aedfaab")

    # 1. Page 1: Inventory - Equipment Tab
    win._switch_page("inventory")
    win.scene.switch_tab("equipment")
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_inv = win.grab()
    pix_inv.save(str(out_dir / "screenshot_page_inventory.png"))
    pix_inv.save(str(out_dir / "screenshot_equipment.png"))
    if current_artifacts_dir.exists():
        pix_inv.save(str(current_artifacts_dir / "screenshot_page_inventory.png"))
        pix_inv.save(str(current_artifacts_dir / "screenshot_equipment.png"))
    print("Saved inventory equipment screenshot.")

    # 1b. Page 1: Inventory - Clothing Tab (Male Silhouette)
    win.inventory_manager.avatar = 1000000
    win.scene.update_doll()
    win.scene.switch_tab("clothing")
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_cloth_male = win.grab()
    pix_cloth_male.save(str(out_dir / "screenshot_clothing_male.png"))
    if current_artifacts_dir.exists():
        pix_cloth_male.save(str(current_artifacts_dir / "screenshot_clothing_male.png"))
    print("Saved clothing tab male screenshot.")

    # 1c. Page 1: Inventory - Clothing Tab (Female Silhouette)
    win.inventory_manager.avatar = 1000002
    win.scene.update_doll()
    win.scene.switch_tab("clothing")
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_cloth_female = win.grab()
    pix_cloth_female.save(str(out_dir / "screenshot_clothing.png"))
    pix_cloth_female.save(str(out_dir / "screenshot_clothing_female.png"))
    if current_artifacts_dir.exists():
        pix_cloth_female.save(str(current_artifacts_dir / "screenshot_clothing.png"))
        pix_cloth_female.save(str(current_artifacts_dir / "screenshot_clothing_female.png"))
    print("Saved clothing tab female screenshot.")

    # 1c. Page 1: Inventory - Catalog Drawer Open
    win.scene.switch_tab("equipment")
    if not win.catalog_drawer.isVisible():
        win._toggle_catalog()
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_cat = win.grab()
    pix_cat.save(str(out_dir / "screenshot_catalog.png"))
    if current_artifacts_dir.exists():
        pix_cat.save(str(current_artifacts_dir / "screenshot_catalog.png"))
    print("Saved catalog drawer screenshot.")

    # Close catalog drawer for subsequent screenshots
    if win.catalog_drawer.isVisible():
        win._toggle_catalog()
    app.processEvents()

    # 2. Page 2: Character Selection
    win._switch_page("character")
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_char = win.grab()
    pix_char.save(str(out_dir / "screenshot_page_character.png"))
    if current_artifacts_dir.exists():
        pix_char.save(str(current_artifacts_dir / "screenshot_page_character.png"))
    print("Saved character screenshot.")

    # 3. Page 3: Map & Spawn Points
    win._switch_page("map")
    app.processEvents()

    # Step A: Place green player marker at Sir Arthur's Folly
    win.map_view.set_player_marker_position(440.0, -1451.0)
    # Step B: Select The Great Egg purely for preview (red reticle)
    win.map_view.select_camp("the_great_egg", emit_signal=True)
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()

    pix_map_prev = win.grab()
    pix_map_prev.save(str(out_dir / "screenshot_page_map_preview.png"))
    if current_artifacts_dir.exists():
        pix_map_prev.save(str(current_artifacts_dir / "screenshot_page_map_preview.png"))
    print("Saved map preview screenshot.")

    # Step C: Commit spawn point
    win.map_view.btn_set_spawn.click()
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()

    pix_map = win.grab()
    pix_map.save(str(out_dir / "screenshot_page_map.png"))
    if current_artifacts_dir.exists():
        pix_map.save(str(current_artifacts_dir / "screenshot_page_map.png"))
    print("Saved map committed screenshot.")

    # Step D: Map Fog Mode - Island Revealed (Organisch)
    win.map_view.btn_fog_island.click()
    win.map_view.fit_island_in_view()
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_island = win.grab()
    pix_island.save(str(out_dir / "screenshot_map_island.png"))
    if current_artifacts_dir.exists():
        pix_island.save(str(current_artifacts_dir / "screenshot_map_island.png"))
    print("Saved map island revealed screenshot.")

    # Step E: Map Fog Mode - Block 64x64
    win.map_view.btn_fog_box.click()
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_box = win.grab()
    pix_box.save(str(out_dir / "screenshot_map_box.png"))
    if current_artifacts_dir.exists():
        pix_box.save(str(current_artifacts_dir / "screenshot_map_box.png"))
    print("Saved map box revealed screenshot.")

    # Step F: Map View Toggle - Fog Hidden (Freie 4K-Sicht)
    win.map_view.btn_fog_toggle.click()
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_nofog = win.grab()
    pix_nofog.save(str(out_dir / "screenshot_map_no_fog.png"))
    if current_artifacts_dir.exists():
        pix_nofog.save(str(current_artifacts_dir / "screenshot_map_no_fog.png"))
    print("Saved map no fog (unobstructed) screenshot.")

    # Re-enable fog visibility for next step
    win.map_view.btn_fog_toggle.click()
    app.processEvents()

    # Step G: Map Fog Mode - Fog Reset
    win.map_view.btn_fog_reset.click()
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_reset = win.grab()
    pix_reset.save(str(out_dir / "screenshot_map_reset.png"))
    if current_artifacts_dir.exists():
        pix_reset.save(str(current_artifacts_dir / "screenshot_map_reset.png"))
    print("Saved map fog reset screenshot.")

    # 4. Page 4: Player & World Settings (Reset to Island mode first)
    win.map_view.btn_fog_island.click()
    win._switch_page("player_world")
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_pw = win.grab()
    pix_pw.save(str(out_dir / "screenshot_page_player_world.png"))
    if current_artifacts_dir.exists():
        pix_pw.save(str(current_artifacts_dir / "screenshot_page_player_world.png"))
    print("Saved player_world screenshot.")

if __name__ == "__main__":
    capture_all()
