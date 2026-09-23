"""
scripts/generate_calibrated_fog.py

Generates the authentic in-game Fog-of-War overlay ('fog_island_overlay.png')
matching the exact coastline, bays, fjords, capes, and satellite islands of theHunter: Primal.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
MAP_DIR = BASE_DIR / "assets" / "map"
WORLD_MAP_PATH = MAP_DIR / "world_map.png"
FOG_OVERLAY_PATH = MAP_DIR / "fog_island_overlay.png"
PREVIEW_CROP_PATH = MAP_DIR / "preview_island_fog_crop.png"


def generate_organic_island_fog():
    print(f"Loading base world map from: {WORLD_MAP_PATH}")
    world_map = cv2.imread(str(WORLD_MAP_PATH))
    if world_map is None:
        raise FileNotFoundError(f"Could not load world map at {WORLD_MAP_PATH}")

    # 1. Precise Landmass Detection via Distance from Ocean Water Reference
    ocean_ref = np.array([120.0, 106.0, 60.5])  # Mean BGR color of open ocean
    dist_land = np.linalg.norm(world_map.astype(np.float32) - ocean_ref, axis=2)
    raw_land = (dist_land > 22.0).astype(np.uint8)

    # Remove thin 1-pixel coordinate grid lines in open ocean
    kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    opened = cv2.morphologyEx(raw_land, cv2.MORPH_OPEN, kernel_open)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(opened)

    # Find main island landmass (largest connected component)
    main_id = np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1
    main_mask = (labels == main_id).astype(np.uint8)
    main_dist = cv2.distanceTransform((main_mask == 0).astype(np.uint8), cv2.DIST_L2, 5)

    def is_known_island(cx: float, cy: float) -> bool:
        """Known satellite islands surrounding the main continent."""
        # SW islands (upper & lower)
        if 2000 <= cy <= 2300 and 1850 <= cx <= 2000:
            return True
        # South horseshoe island
        if 2280 <= cy <= 2400 and 2100 <= cx <= 2250:
            return True
        # Southeast volcano
        if 2050 <= cy <= 2300 and 2550 <= cx <= 2750:
            return True
        return False

    island_mask = np.zeros((4096, 4096), dtype=np.uint8)
    for i in range(1, num_labels):
        cx, cy = centroids[i]
        area = stats[i, cv2.CC_STAT_AREA]
        # Include main landmass, known satellite islands, and close coastal rocks/sandbars
        if i == main_id or is_known_island(cx, cy) or (main_dist[int(cy), int(cx)] < 50.0 and area >= 15):
            island_mask[labels == i] = 1

    # 2. Flood fill interior holes (crater lake, volcano caldera, enclosed lakes)
    h, w = island_mask.shape
    flood_mask = np.zeros((h + 2, w + 2), dtype=np.uint8)
    inv = (1 - island_mask).astype(np.uint8)
    cv2.floodFill(inv, flood_mask, (0, 0), 2)
    island_mask[inv == 1] = 1

    # 3. Tight coastal reveal dilation: radius 14 px (~20-25m in-game)
    kernel_dilate = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))
    dilated = cv2.dilate(island_mask, kernel_dilate)

    # 4. Soft atmospheric Alpha Gradient / Gaussian Blur (15px falloff, sigma 7.0)
    blurred = cv2.GaussianBlur(dilated.astype(np.float32), (31, 31), 7.0)
    M_norm = np.clip(blurred, 0.0, 1.0)

    # 5. Build High-Resolution RGBA Fog Overlay with Subtle Cyan Coastal Rim Glow
    edge_factor = 4.0 * M_norm * (1.0 - M_norm)
    fog_r = np.clip(7 + 32 * edge_factor, 0, 255).astype(np.uint8)
    fog_g = np.clip(10 + 68 * edge_factor, 0, 255).astype(np.uint8)
    fog_b = np.clip(15 + 100 * edge_factor, 0, 255).astype(np.uint8)
    fog_a = np.clip(250.0 * (1.0 - M_norm), 0, 250).astype(np.uint8)

    fog_rgba = np.dstack([fog_r, fog_g, fog_b, fog_a])

    print(f"Saving high-res organic fog overlay to: {FOG_OVERLAY_PATH}")
    Image.fromarray(fog_rgba, mode="RGBA").save(FOG_OVERLAY_PATH, optimize=True)

    # 6. Composite Preview Crop for Inspection
    wm_pil = Image.open(WORLD_MAP_PATH).convert("RGBA")
    fog_pil = Image.open(FOG_OVERLAY_PATH)
    composite = Image.alpha_composite(wm_pil, fog_pil)

    island_crop = composite.crop((1650, 1150, 2900, 2600))
    island_crop.save(PREVIEW_CROP_PATH)
    print(f"Saved inspection preview to: {PREVIEW_CROP_PATH}")


if __name__ == "__main__":
    generate_organic_island_fog()
