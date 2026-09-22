"""
Map Stitcher for theHunter: Primal.
Assembles the 16x16 (256 tiles, 4096x4096px) map from the game files into assets/map/world_map.png.
"""
from pathlib import Path
from PIL import Image
import json
import os
import sys

DEFAULT_GAME_FILES = Path(r"D:\The Hunter Primal\Game Files")
OUTPUT_PATH = Path("assets/map/world_map.png")
MAPPING_CACHE = Path("assets/map/tile_mapping.json")

def find_game_files_dir() -> Path:
    if DEFAULT_GAME_FILES.exists():
        return DEFAULT_GAME_FILES
    # Check env var or relative search
    env_dir = os.environ.get("HUNTER_PRIMAL_GAME_FILES")
    if env_dir and Path(env_dir).exists():
        return Path(env_dir)
    raise FileNotFoundError(f"Game files directory not found at: {DEFAULT_GAME_FILES}")

def build_or_load_mapping(game_dir: Path) -> dict:
    """Build or load the spatial tile permutation mapping for Level 4 (4060..4315)."""
    if MAPPING_CACHE.exists():
        with open(MAPPING_CACHE, "r", encoding="utf-8") as f:
            return {int(k): tuple(v) for k, v in json.load(f).items()}

    import numpy as np

    # Build quarters dictionary from Level 3 (8x8 = 64 tiles, 3996..4059)
    quarters_8 = {}
    for j in range(3996, 4060):
        c8 = (j - 3996) // 8
        r8 = 7 - ((j - 3996) % 8)
        orig = np.array(Image.open(game_dir / f"Unnamed File {j:06d}.png").convert("RGB"))
        quarters_8[(c8 * 2, r8 * 2)] = orig[0:128, 0:128]          # TL
        quarters_8[(c8 * 2 + 1, r8 * 2)] = orig[0:128, 128:256]      # TR
        quarters_8[(c8 * 2, r8 * 2 + 1)] = orig[128:256, 0:128]      # BL
        quarters_8[(c8 * 2 + 1, r8 * 2 + 1)] = orig[128:256, 128:256]  # BR

    mapping = {}
    for i in range(4060, 4316):
        tile_path = game_dir / f"Unnamed File {i:06d}.png"
        t = np.array(Image.open(tile_path).convert("RGB").resize((128, 128), Image.Resampling.LANCZOS))
        best_pos = None
        best_diff = float("inf")
        for pos, q in quarters_8.items():
            diff = np.abs(q.astype(int) - t.astype(int)).mean()
            if diff < best_diff:
                best_diff = diff
                best_pos = pos
        mapping[i] = best_pos

    MAPPING_CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(MAPPING_CACHE, "w", encoding="utf-8") as f:
        json.dump({str(k): list(v) for k, v in mapping.items()}, f, indent=2)

    return mapping

def stitch_world_map(game_dir: Path, output_path: Path):
    """Stitch 256 tiles (16x16 grid of 256x256) into a 4096x4096 full island map."""
    print(f"Loading tile mapping...")
    mapping = build_or_load_mapping(game_dir)

    print(f"Stitching 256 tiles from {game_dir}...")
    canvas = Image.new("RGB", (16 * 256, 16 * 256))

    for file_id, (col, row) in mapping.items():
        tile_path = game_dir / f"Unnamed File {file_id:06d}.png"
        tile = Image.open(tile_path).convert("RGB")
        canvas.paste(tile, (col * 256, row * 256))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Saving world map to {output_path}...")
    canvas.save(output_path, format="PNG", optimize=True)
    print(f"Success! World map saved ({output_path.stat().st_size / (1024*1024):.2f} MB, {canvas.size[0]}x{canvas.size[1]} px).")

if __name__ == "__main__":
    try:
        g_dir = find_game_files_dir()
        stitch_world_map(g_dir, OUTPUT_PATH)
    except Exception as e:
        print(f"Error stitching map: {e}", file=sys.stderr)
        sys.exit(1)
