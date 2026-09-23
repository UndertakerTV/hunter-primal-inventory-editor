import json
import base64
import zlib
from pathlib import Path
import numpy as np

p = Path(r"D:\The Hunter Primal\tHPsave\alle Items und Ganze Karte.txt")
with open(p, "r", encoding="utf-8") as f:
    data = json.load(f)

raw = zlib.decompress(base64.b64decode(data["world_map"]))
grid = np.zeros((64, 64), dtype=np.uint8)
for i, b in enumerate(raw):
    for bit in range(8):
        bit_idx = i * 8 + bit
        r = bit_idx // 64
        c = bit_idx % 64
        if (b >> bit) & 1:
            grid[r, c] = 1

with open("data/camps.json", "r", encoding="utf-8") as f:
    camps = json.load(f)

camp_coords = [(c["name"], c["ingame_x"], c["ingame_y"], c["map_x"], c["map_y"]) for c in camps]

# Search for cell_size S and (X0, Y0)
# Range for S: between 100 and 160 meters
# Let's test grid candidates
best_fits = []

for S in np.arange(115.0, 145.0, 0.5):
    # For a given S:
    # row = (ingame_y - Y0) / S
    # col = (ingame_x - X0) / S
    # We want 0 <= col < 64 and 0 <= row < 64 and grid[int(row), int(col)] == 1 for all camps!
    min_ix = min(c[1] for c in camp_coords)
    max_ix = max(c[1] for c in camp_coords)
    min_iy = min(c[2] for c in camp_coords)
    max_iy = max(c[2] for c in camp_coords)

    # Search X0 such that 0 <= (min_ix - X0)/S and (max_ix - X0)/S < 64
    x0_min = max_ix - 63 * S
    x0_max = min_ix
    y0_min = max_iy - 63 * S
    y0_max = min_iy

    if x0_min >= x0_max or y0_min >= y0_max:
        continue

    for X0 in np.arange(x0_min, x0_max, 10.0):
        for Y0 in np.arange(y0_min, y0_max, 10.0):
            # Check how many camps are on a 1-bit in grid
            score = 0
            all_valid = True
            for name, ix, iy, mx, my in camp_coords:
                c = int((ix - X0) / S)
                r = int((iy - Y0) / S)
                if 0 <= r < 64 and 0 <= c < 64:
                    if grid[r, c] == 1:
                        score += 1
                else:
                    all_valid = False
                    break
            if all_valid and score == 25:
                best_fits.append((score, S, X0, Y0))

print(f"Found {len(best_fits)} candidate alignments with 25/25 camps covered!")
if best_fits:
    # Sort by how well-centered or balanced they are
    for item in best_fits[:10]:
        print(f"S={item[1]:.1f}m, X0={item[2]:.1f}, Y0={item[3]:.1f}")
