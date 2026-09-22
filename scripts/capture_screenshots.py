"""
Capture screenshots of all 4 pages and sub-views of theHunter: Primal Inventory Editor.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from src.ui.main_window import MainWindow

def capture_all():
    app = QApplication.instance() or QApplication(sys.argv)
    
    win = MainWindow()
    win.resize(1366, 850)
    win.show()
    app.processEvents()

    # Load savegame if exists
    save_path = Path(r"C:\Program Files (x86)\Steam\userdata\1121263014\322920\remote\tHPsave.sav")
    if save_path.exists():
        win._load_savegame(save_path)
        app.processEvents()

    out_dir = Path("assets/images")
    out_dir.mkdir(parents=True, exist_ok=True)
    current_artifacts_dir = Path(r"C:\Users\timon\.gemini\antigravity\brain\660a41bf-fcc9-49d8-a8d9-03b4ee2a1176")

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

    # 1b. Page 1: Inventory - Clothing Tab
    win.scene.switch_tab("clothing")
    app.processEvents()
    time.sleep(0.1)
    app.processEvents()
    pix_cloth = win.grab()
    pix_cloth.save(str(out_dir / "screenshot_clothing.png"))
    if current_artifacts_dir.exists():
        pix_cloth.save(str(current_artifacts_dir / "screenshot_clothing.png"))
    print("Saved clothing tab screenshot.")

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

    # 4. Page 4: Player & World Settings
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
