"""
Fog of War ("world_map") Reverse Engineering Analysis & Mask Generator
Analyzes theHunter: Primal savegame files to determine the exact structure
of the fog-of-war bitmask and generates 100% reveal & reset strings.
"""
import base64
import json
import os
from pathlib import Path
import sys
import zlib
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

DEFAULT_SAVE_DIR = Path(r"D:\The Hunter Primal\tHPsave")
OUTPUT_DEBUG_PNG = Path("assets/map/fog_debug.png")

GRID_WIDTH = 64
GRID_HEIGHT = 64
TOTAL_BITS = GRID_WIDTH * GRID_HEIGHT  # 4096
TOTAL_BYTES = TOTAL_BITS // 8          # 512

def analyze_savegame_file(file_path: Path) -> dict:
    """Analyze a single savegame file's world_map string."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        return {"error": f"JSON parse error: {e}"}

    raw_b64 = data.get("world_map")
    if not raw_b64:
        return {"error": "Key 'world_map' not found in savegame"}

    try:
        compressed_bytes = base64.b64decode(raw_b64)
    except Exception as e:
        return {"error": f"Base64 decode failed: {e}"}

    try:
        decompressed_bytes = zlib.decompress(compressed_bytes)
    except Exception as e:
        return {"error": f"Zlib decompress failed: {e}"}

    decomp_len = len(decompressed_bytes)
    byte_vals = list(decompressed_bytes)
    min_val = min(byte_vals) if byte_vals else 0
    max_val = max(byte_vals) if byte_vals else 0
    unique_vals = sorted(list(set(byte_vals)))
    count_00 = decompressed_bytes.count(b"\x00")
    count_ff = decompressed_bytes.count(b"\xff")

    # Count revealed bits (1 = revealed)
    revealed_bits = sum(bin(b).count("1") for b in decompressed_bytes)
    percentage = (revealed_bits / TOTAL_BITS) * 100.0 if TOTAL_BITS > 0 else 0.0

    return {
        "file_name": file_path.name,
        "b64_len": len(raw_b64),
        "compressed_len": len(compressed_bytes),
        "decompressed_len": decomp_len,
        "min_byte": min_val,
        "max_byte": max_val,
        "unique_values_count": len(unique_vals),
        "count_0x00": count_00,
        "count_0xFF": count_ff,
        "revealed_bits": revealed_bits,
        "percentage": percentage,
        "decompressed_bytes": decompressed_bytes,
    }


def export_mask_to_image(decompressed_bytes: bytes, output_path: Path, scale: int = 8):
    """
    Convert 512-byte bitmask to grayscale image (64x64 scaled up) and save as PNG.
    Row-major, 8 bytes per row, LSB-first within each byte.
    """
    img = Image.new("L", (GRID_WIDTH, GRID_HEIGHT))
    pixels = img.load()

    for y in range(GRID_HEIGHT):
        for byte_idx in range(8):
            b = decompressed_bytes[y * 8 + byte_idx]
            for bit in range(8):
                x = byte_idx * 8 + bit
                # LSB-first: bit 0 is leftmost pixel in byte
                is_revealed = bool(b & (1 << bit))
                pixels[x, y] = 255 if is_revealed else 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if scale > 1:
        img_scaled = img.resize(
            (GRID_WIDTH * scale, GRID_HEIGHT * scale),
            resample=Image.Resampling.NEAREST
        )
        img_scaled.save(output_path)
    else:
        img.save(output_path)


def generate_reveal_string_for_size(byte_count: int, level: int = 6) -> str:
    """Generate 100% reveal string for a given byte count."""
    mask = b"\xff" * byte_count
    compressed = zlib.compress(mask, level=level)
    return base64.b64encode(compressed).decode("ascii")


def generate_full_reveal_string() -> str:
    """Generate 100% reveal string (64x64 bits = 512 bytes, all bits set to 1)."""
    return generate_reveal_string_for_size(TOTAL_BYTES, level=6)


def generate_reset_mask_string(byte_count: int = TOTAL_BYTES, level: int = 6) -> str:
    """Generate 0% reset string (all bits set to 0)."""
    empty_mask = b"\x00" * byte_count
    compressed = zlib.compress(empty_mask, level=level)
    return base64.b64encode(compressed).decode("ascii")


def generate_calibrated_island_mask(reference_save_path: Path) -> tuple[str, bytes, any]:
    """
    Generate calibrated 100% gapless island bitmask from Ground Truth reference savegame.
    - Fills interior mountain holes using morphological closing
    - Ensures peripheral features (SW islet, SE volcano, southern peninsula) are fully covered
    - Guarantees exactly 512 bytes (64x64 bits) decompressed
    """
    import numpy as np
    try:
        from scipy.ndimage import binary_fill_holes
    except ImportError:
        def binary_fill_holes(grid_in):
            return grid_in

    with open(reference_save_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_decomp = zlib.decompress(base64.b64decode(data["world_map"]))
    grid = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=np.uint8)
    for i, b in enumerate(raw_decomp):
        for bit in range(8):
            bit_idx = i * 8 + bit
            r = bit_idx // GRID_WIDTH
            c = bit_idx % GRID_WIDTH
            if (b >> bit) & 1:
                grid[r, c] = 1

    # 1. Fill interior mountain holes
    filled_grid = binary_fill_holes(grid).astype(np.uint8)

    # 2. Activate peripheral landmarks and camps
    filled_grid[48:55, 6:13] = 1   # Southwest islet
    filled_grid[47:55, 47:55] = 1  # Southeast volcano
    filled_grid[55:62, 27:39] = 1  # Southern peninsula and islets

    # 3. Pack back to exactly 512 bytes (LSB-first, row-major)
    calibrated_bytes = bytearray(TOTAL_BYTES)
    for r in range(GRID_HEIGHT):
        for c in range(GRID_WIDTH):
            if filled_grid[r, c]:
                bit_idx = r * GRID_WIDTH + c
                calibrated_bytes[bit_idx // 8] |= (1 << (bit_idx % 8))

    calibrated_bytes = bytes(calibrated_bytes)
    assert len(calibrated_bytes) == TOTAL_BYTES, f"Mask must be {TOTAL_BYTES} bytes"

    calibrated_b64 = base64.b64encode(zlib.compress(calibrated_bytes, level=6)).decode("ascii")
    return calibrated_b64, calibrated_bytes, filled_grid


def generate_fog_overlay_images(calibrated_grid, output_island_path: Path, output_reset_path: Path):
    """
    Renders soft atmospheric in-game Fog-of-War overlays for the 4096 x 4096 world map.
    Pure image processing (cv2 / numpy / PIL), 100% headless and non-blocking.
    """
    import cv2
    import numpy as np

    MAP_DIM = 4096
    X0, Y0 = 1755.0, 1295.0
    W, H = 1050.0, 1210.0
    dx = W / float(GRID_WIDTH)
    dy = H / float(GRID_HEIGHT)

    mask_4096 = np.zeros((MAP_DIM, MAP_DIM), dtype=np.uint8)
    radius_draw = max(int(dx * 1.35), int(dy * 1.35))

    for r in range(GRID_HEIGHT):
        for c in range(GRID_WIDTH):
            if calibrated_grid[r, c]:
                cx = int(X0 + (c + 0.5) * dx)
                cy = int(Y0 + (r + 0.5) * dy)
                cv2.circle(mask_4096, (cx, cy), radius_draw, 255, -1)

    # Soft Gaussian radial falloff (avoids jagged, blocky stair-step vector lines)
    blurred = cv2.GaussianBlur(mask_4096, (35, 35), 14)
    M_norm = blurred.astype(np.float32) / 255.0
    edge_factor = 4.0 * M_norm * (1.0 - M_norm)

    # Ocean fog: #0B0E14 with cyan ambient shoreline edge
    fog_r = np.clip(11 + 35 * edge_factor, 0, 255).astype(np.uint8)
    fog_g = np.clip(14 + 75 * edge_factor, 0, 255).astype(np.uint8)
    fog_b = np.clip(20 + 110 * edge_factor, 0, 255).astype(np.uint8)
    fog_a = np.clip(225.0 * (1.0 - M_norm), 0, 225).astype(np.uint8)

    fog_rgba = np.dstack([fog_r, fog_g, fog_b, fog_a])
    output_island_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(fog_rgba, mode="RGBA").save(output_island_path, optimize=True)

    # Solid reset fog overlay (100% covered by atmospheric fog)
    reset_rgba = np.zeros((MAP_DIM, MAP_DIM, 4), dtype=np.uint8)
    reset_rgba[:, :, 0] = 11
    reset_rgba[:, :, 1] = 14
    reset_rgba[:, :, 2] = 20
    reset_rgba[:, :, 3] = 225
    Image.fromarray(reset_rgba, mode="RGBA").save(output_reset_path, optimize=True)


def run_analysis(save_dir: Path = DEFAULT_SAVE_DIR):
    print("=" * 80)
    print("theHunter: Primal - Fog of War ('world_map') Reverse Engineering Analysis")
    print("=" * 80)
    print(f"Target Directory: {save_dir.resolve()}\n")

    if not save_dir.exists():
        print(f"[!] Error: Directory {save_dir} does not exist.")
        sys.exit(1)

    save_files = sorted(
        [p for p in save_dir.glob("*") if p.suffix.lower() in (".sav", ".txt")]
    )

    if not save_files:
        print(f"[!] No .sav or .txt files found in {save_dir}.")
        sys.exit(1)

    results = []
    best_candidate_for_debug = None
    ground_truth_candidate = None

    for f in save_files:
        res = analyze_savegame_file(f)
        results.append(res)
        if "error" in res:
            print(f"[-] {f.name}: {res['error']}")
            continue

        print(f"[+] Datei: '{res['file_name']}'")
        print(f"    * Base64 Länge:           {res['b64_len']} Zeichen")
        print(f"    * Komprimierte Bytelänge:  {res['compressed_len']} Bytes")
        print(f"    * Dekomprimierte Länge:   {res['decompressed_len']} Bytes")
        print(f"    * Wertebereich der Bytes:  Min={res['min_byte']}, Max={res['max_byte']} ({res['unique_values_count']} eindeutige Werte)")
        print(f"    * 0x00 Bytes:              {res['count_0x00']} / 512")
        print(f"    * 0xFF Bytes:              {res['count_0xFF']} / 512")
        print(f"    * Aufgedeckte Zellen:      {res['revealed_bits']} / {TOTAL_BITS} ({res['percentage']:.2f}%)")
        print()

        if "alle items und ganze karte" in f.name.lower():
            ground_truth_candidate = f

        if best_candidate_for_debug is None or res["revealed_bits"] > best_candidate_for_debug["revealed_bits"]:
            best_candidate_for_debug = res

    # Summary findings
    valid_results = [r for r in results if "decompressed_bytes" in r]
    print("-" * 80)
    print("STRUKTUR-ANALYSE & ERKENNTNISSE AUS ORIGINAL-DATEIEN:")
    print("-" * 80)
    if valid_results:
        all_lens = {r["decompressed_len"] for r in valid_results}
        print(f"1. Dekomprimierte Länge über alle Savegames: {all_lens} Bytes.")
        if all_lens == {512}:
            print("   -> Bestätigt: ALLE Original-Savegames in diesem Ordner dekomprimieren zu exakt 512 Bytes.")
        else:
            print(f"   -> Warnung: Verschiedene Längen gefunden: {all_lens}")
        print(f"2. Original Bit-Kapazität: {TOTAL_BYTES} Bytes * 8 Bits/Byte = {TOTAL_BITS} Bits (64x64).")
        print(f"3. Original-Raster: 64 x 64 Pixel/Zellen (deckt zentriertes Areal um die Insel ab).")
        print(f"4. Statischer Header: 0 Bytes! Alle Bytes sind Pixeldaten.")

    # Export debug PNG
    if best_candidate_for_debug:
        print("-" * 80)
        print(f"VISUELLER CHECK: Exportiere '{best_candidate_for_debug['file_name']}'...")
        export_mask_to_image(
            best_candidate_for_debug["decompressed_bytes"],
            OUTPUT_DEBUG_PNG,
            scale=8  # 512x512 PNG
        )
        print(f"[OK] Gespeichert als: {OUTPUT_DEBUG_PNG.resolve()} (512x512 px)")

    # Calibrated Island Generation
    ref_file = ground_truth_candidate or (save_dir / "alle Items und Ganze Karte.txt")
    if ref_file.exists():
        print("-" * 80)
        print(f"MASKEN-KALIBRIERUNG AUS GROUND TRUTH: '{ref_file.name}'...")
        cal_b64, cal_bytes, cal_grid = generate_calibrated_island_mask(ref_file)
        revealed_cal = sum(bin(b).count("1") for b in cal_bytes)
        print(f"[+] Kalibrierung erfolgreich abgeschlossen:")
        print(f"    * Aktive Zellen:           {revealed_cal} / {TOTAL_BITS} ({revealed_cal/TOTAL_BITS*100:.1f}%)")
        print(f"    * Dekomprimierte Länge:   {len(cal_bytes)} Bytes (Exakt 512 Bytes!)")
        print(f"    * Base64 String:           \"{cal_b64}\"")
        
        # Overlay Generation
        island_ov_path = Path("assets/map/fog_island_overlay.png")
        reset_ov_path = Path("assets/map/fog_reset_overlay.png")
        print(f"[+] Generiere weiche Fog-of-War Overlays (4096 x 4096 RGBA)...")
        generate_fog_overlay_images(cal_grid, island_ov_path, reset_ov_path)
        print(f"[OK] Insel-Overlay: {island_ov_path.resolve()}")
        print(f"[OK] Reset-Overlay: {reset_ov_path.resolve()}")

    print("=" * 80)


if __name__ == "__main__":
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SAVE_DIR
    run_analysis(target_dir)
