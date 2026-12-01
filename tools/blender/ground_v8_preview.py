"""In-game preview sheets for the swamp ground (throwaway branch only): appends the turf / mud-bank carpets to grass.png (columns 82-99,
variant = i + 3 j, i.e. TerrainArt._v4_phase), writes the reed sheet swamp_reeds.png (its own sheet, the meadow tall_grass.png stays; same layout: 8 columns of 128 px, one 256 px row per
slot 0-19; slots that were not rendered copy the nearest rendered mask by dropping edge bits) and copies the floaters sheet.

    blender -b --python tools/blender/ground_v8_preview.py -- <v8 dir> <out dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
grs = C.load_rgba(os.path.join(root, "grass.png"))
grs = grs[:, :82 * 128]  # (columns 82+ are the swamp carpets: replaced)
cells = [C.load_rgba(os.path.join(d, f"v8_{k}_{n % 3}_{n // 3}.png")) for k in ("turf", "mud") for n in range(9)]


def lift_blacks(c, floor=26.0 / 255.0):
    """Black cavities (the deepest AO between hummocks, mostly along the cell edges) read as pinholes in game: blend them to dark olive."""
    lum = c[..., :3].mean(-1)
    w = np.clip((floor - lum) / floor, 0, 1)[..., None] * (c[..., 3:4] > 0.5)
    olive = np.array([0.045, 0.062, 0.022], np.float32)
    c = c.copy()
    c[..., :3] = c[..., :3] + (np.maximum(c[..., :3], olive * (floor / 0.045)) - c[..., :3]) * w
    return c


cells = [lift_blacks(c) for c in cells]
C.save_rgba(np.concatenate([grs] + cells, axis=1), os.path.join(out, "grass.png"))
sheet = np.zeros((256 * 40, 128 * 8, 4), np.float32)  # rows 0-19 reeds on land (with moss), 20-39 reeds in water (no moss)
for row in range(40):
    pre, slot = ("v8_reed", row) if row < 20 else ("v8_wreed", row - 20)
    have = sorted(int(f.split("_s")[1].split("_")[0]) for f in os.listdir(d) if f.startswith(pre + "_s") and f.endswith("_0_0_back.png"))
    src = slot
    while src not in have:
        src = src & (src - 1) if 0 < src < 16 else 0
    for p in range(4):
        for h, half in enumerate(("back", "front")):
            sheet[row * 256:(row + 1) * 256, (p * 2 + h) * 128:(p * 2 + h + 1) * 128] = C.load_rgba(os.path.join(d, f"{pre}_s{src}_{p % 2}_{p // 2}_{half}.png"))
C.save_rgba(sheet, os.path.join(out, "swamp_reeds.png"))
print("preview sheets", grs.shape, sheet.shape, flush=True)
