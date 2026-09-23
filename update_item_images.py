"""
update_item_images.py

Utility script to import, match, and rename high-resolution item images from
'D:\\The Hunter Primal\\Bilder without correct ids' into the project's asset directories.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
from typing import Dict, List, Optional, Tuple

# Project Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ITEMS_DB_PATH = DATA_DIR / "items_db.json"
ASSETS_DIR = BASE_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
ITEMS_DIR = ASSETS_DIR / "items"

DEFAULT_SOURCE_DIR = Path(r"D:\The Hunter Primal\Bilder without correct ids")

# Canonical Mapping from Archive File Indices to theHunter: Primal Item IDs
ARCHIVE_INDEX_TO_ITEM_ID: Dict[str, int] = {
    # Waffen (15)
    "pc2_arc-0000001125.png": 1005,  # Improvised Machete
    "pc2_arc-0000001126.png": 1006,  # .50 Spec-Ops Sniper Rifle
    "pc2_arc-0000001128.png": 1008,  # Raven Tactical Axe
    "pc2_arc-0000001129.png": 1009,  # 5.56 Assault Rifle
    "pc2_arc-0000001131.png": 1016,  # Fang Hunting Crossbow
    "pc2_arc-0000001135.png": 5,     # .243 Bolt Action Rifle
    "pc2_arc-0000001136.png": 112,   # .700 Double Rifle
    "pc2_arc-0000001138.png": 348,   # .308 Anti-Personnel Rifle
    "pc2_arc-0000001151.png": 215,   # .308 Dueling Pistol
    "pc2_arc-0000001154.png": 232,   # Wooden Bow
    "pc2_arc-0000001163.png": 345,   # .44 Disciplinary Handgun
    "pc2_arc-0000001164.png": 129,   # .308 Marksman Rifle
    "pc2_arc-0000001169.png": 384,   # 12 GA Riot Shotgun / Massaker-Schrotflinte (Green)
    "pc2_arc-0000001186.png": 85,    # Talon Hunting Bow
    "pc2_arc-0000001191.png": 9,     # 12 GA Crowd Control Shotgun (Black)

    # Scopes (4)
    "pc2_arc-0000001124.png": 1004,  # .50 Spec-Ops Scope
    "pc2_arc-0000001140.png": 130,   # .308 Marksman Scope
    "pc2_arc-0000001158.png": 118,   # 2x Red Dot Shotgun Scope
    "pc2_arc-0000001170.png": 4,     # Revolver Scope

    # Munition (10)
    "pc2_arc-0000001120.png": 1000,  # .700 Rifle Ammo
    "pc2_arc-0000001127.png": 1007,  # .50 Rifle Ammo
    "pc2_arc-0000001130.png": 1010,  # 5.56 AMMO
    "pc2_arc-0000001134.png": 1019,  # Fang Crossbow Bolts
    "pc2_arc-0000001137.png": 113,   # 12 GA Slug
    "pc2_arc-0000001139.png": 13,    # .44 Revolver Ammo
    "pc2_arc-0000001141.png": 131,   # .308 Rifle Ammo
    "pc2_arc-0000001155.png": 233,   # Wooden Arrows
    "pc2_arc-0000001185.png": 69,    # 12 GA Buckshot
    "pc2_arc-0000001187.png": 86,    # Talon Arrows

    # Items / Equipment / Consumables (8)
    "pc2_arc-0000001121.png": 1001,  # Health Canister Low Grade
    "pc2_arc-0000001122.png": 1002,  # Health Canister Medium Grade
    "pc2_arc-0000001123.png": 1003,  # Health Canister High Grade
    "pc2_arc-0000001132.png": 1017,  # Drop Pod Beacon
    "pc2_arc-0000001133.png": 1018,  # T-Rex Scent Gland
    "pc2_arc-0000001142.png": 150,   # Triceratops Caller
    "pc2_arc-0000001143.png": 173,   # Merc Binoculars
    "pc2_arc-0000001166.png": 363,   # Map Fragment

    # Kleidung - Eyewear (6)
    "pc2_arc-0000001144.png": 174,   # Pilot Sunglasses
    "pc2_arc-0000001145.png": 175,   # Black Sunglasses
    "pc2_arc-0000001146.png": 176,   # Black Rimmed Glasses
    "pc2_arc-0000001147.png": 177,   # Horn Rimmed Glasses
    "pc2_arc-0000001178.png": 49,    # Wayfarer Sunglasses
    "pc2_arc-0000001179.png": 50,    # Correctional Pilot Glasses

    # Kleidung - Handschuhe (5)
    "pc2_arc-0000001152.png": 22,    # Settler Gloves
    "pc2_arc-0000001153.png": 23,    # Merc Grunt Gloves
    "pc2_arc-0000001156.png": 24,    # Merc Navy Gloves
    "pc2_arc-0000001157.png": 25,    # Merc Spec-Ops Gloves
    "pc2_arc-0000001188.png": 87,    # Noble Hunting Gloves

    # Kleidung - Schuhe / Stiefel (6)
    "pc2_arc-0000001180.png": 59,    # Merc Navy Boots
    "pc2_arc-0000001181.png": 60,    # Settler Shoes
    "pc2_arc-0000001182.png": 61,    # Noble Hunting Boots
    "pc2_arc-0000001183.png": 62,    # Merc Grunt Boots
    "pc2_arc-0000001184.png": 63,    # Pioneer Shoes
    "pc2_arc-0000001193.png": 91,    # Merc Spec-Ops Boots

    # Kleidung - Hosen (6)
    "pc2_arc-0000001165.png": 36,    # Settler Pants
    "pc2_arc-0000001167.png": 37,    # Pioneer Pants
    "pc2_arc-0000001168.png": 38,    # Merc Navy Pants
    "pc2_arc-0000001171.png": 40,    # Merc Grunt Pants
    "pc2_arc-0000001172.png": 41,    # Noble Hunting Pants
    "pc2_arc-0000001190.png": 89,    # Merc Spec-Ops Pants

    # Kleidung - Oberteile / Shirts (6)
    "pc2_arc-0000001148.png": 188,   # Pioneer T-Shirt
    "pc2_arc-0000001159.png": 26,    # Merc Navy Shirt
    "pc2_arc-0000001160.png": 29,    # Settler T-Shirt
    "pc2_arc-0000001161.png": 32,    # Merc Grunt Shirt
    "pc2_arc-0000001162.png": 33,    # Noble Hunting Shirt
    "pc2_arc-0000001189.png": 88,    # Merc Spec-Ops Shirt

    # Kleidung - Hüte / Helme / Caps (6)
    "pc2_arc-0000001173.png": 44,    # Merc Spec-Ops Boonie
    "pc2_arc-0000001174.png": 45,    # Merc Grunt Boonie
    "pc2_arc-0000001175.png": 46,    # Noble Camo Hunting Hat
    "pc2_arc-0000001176.png": 47,    # Settler Cap
    "pc2_arc-0000001177.png": 48,    # Merc Navy Cap
    "pc2_arc-0000001192.png": 90,    # Noble Khaki Hunting Hat
}

def normalize_string(s: str) -> str:
    """Normalize string for fuzzy matching (lowercase, alphanumeric only)."""
    return re.sub(r"[^a-z0-9]", "", s.lower())

def match_by_name(file_path: Path, items_db: Dict[int, dict]) -> Optional[int]:
    """Attempt to match a file by filename or parent folder to items in the database."""
    stem_norm = normalize_string(file_path.stem)
    parent_norm = normalize_string(file_path.parent.name)

    # Check for direct item ID in filename (e.g. 1005.png, item_1005.png)
    id_match = re.search(r"(?:item_)?(\d+)", file_path.stem)
    if id_match:
        cand_id = int(id_match.group(1))
        if cand_id in items_db:
            return cand_id

    # Check item name matches
    for item_id, item_data in items_db.items():
        name_en = normalize_string(item_data.get("name", ""))
        name_de = normalize_string(item_data.get("name_de", ""))

        if name_en and name_en in stem_norm:
            return item_id
        if name_de and name_de in stem_norm:
            return item_id

    return None

def update_images(source_dir: Path) -> None:
    if not source_dir.exists():
        print(f"[FEHLER] Quellverzeichnis nicht gefunden: {source_dir}")
        return

    # Load items database
    if not ITEMS_DB_PATH.exists():
        print(f"[FEHLER] items_db.json nicht gefunden unter: {ITEMS_DB_PATH}")
        return

    with open(ITEMS_DB_PATH, "r", encoding="utf-8") as f:
        raw_db = json.load(f)
    items_db = {int(k): v for k, v in raw_db.items()}

    # Ensure target directories exist
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    ITEMS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print(f"STARTE BILD-UPDATE AUS: {source_dir}")
    print(f"ZIELVERZEICHNISSE:\n  - Icons: {ICONS_DIR}\n  - Items: {ITEMS_DIR}")
    print("=" * 70)

    # Find all images
    valid_extensions = {".png", ".jpg", ".jpeg"}
    image_files: List[Path] = []
    for root, _, files in os.walk(source_dir):
        for f in files:
            p = Path(root) / f
            if p.suffix.lower() in valid_extensions:
                image_files.append(p)

    image_files.sort()
    print(f"Gefundene Bilddateien im Quellordner: {len(image_files)}")

    matched_count = 0
    unmatched_files: List[Tuple[Path, str]] = []

    for img_path in image_files:
        filename = img_path.name

        # 1. Match via canonical archive index map
        item_id = ARCHIVE_INDEX_TO_ITEM_ID.get(filename)

        # 2. Fallback: match by filename text
        if item_id is None:
            item_id = match_by_name(img_path, items_db)

        if item_id and item_id in items_db:
            item_info = items_db[item_id]
            target_icon = ICONS_DIR / f"item_{item_id}.png"
            target_item = ITEMS_DIR / f"{item_id}.png"

            # Copy file to both assets/icons/item_<id>.png and assets/items/<id>.png
            shutil.copy2(img_path, target_icon)
            shutil.copy2(img_path, target_item)

            # Update DB entry icon path
            raw_db[str(item_id)]["icon"] = f"assets/icons/item_{item_id}.png"

            cat = item_info.get("category", "")
            name = item_info.get("name_de", item_info.get("name", ""))
            print(f"  [OK] {filename:24s} -> ID {item_id:4d} | {name:30s} ({cat})")
            matched_count += 1
        else:
            reason = "Kein Eintrag in items_db" if item_id else "Keine passende Item-ID zugeordnet"
            unmatched_files.append((img_path, reason))

    # Save updated items_db.json
    with open(ITEMS_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(raw_db, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 70)
    print(f"UPDATE ZUSAMMENFASSUNG:")
    print(f"  Erfolgreich zugeordnet und kopiert: {matched_count} von {len(image_files)} Dateien")
    print(f"  items_db.json erfolgreich aktualisiert.")

    if unmatched_files:
        print(f"\nNICHT ZUGEORDNETE DATEIEN ({len(unmatched_files)}):")
        for uf, reason in unmatched_files:
            rel_path = uf.relative_to(source_dir) if source_dir in uf.parents else uf.name
            print(f"  - {str(rel_path):32s} -> {reason}")
    else:
        print("\nAlle Bilder wurden vollständig zugeordnet!")

    print("=" * 70)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Update high-res item images from external folder.")
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE_DIR,
        help="Path to source directory containing new item images."
    )
    args = parser.parse_args()
    update_images(args.source)
