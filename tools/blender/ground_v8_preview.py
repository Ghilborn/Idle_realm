"""In-game preview sheets for the swamp ground (throwaway branch only): appends the turf / mud-bank carpets to grass.png (columns 82-90 turf P=3, 91-94 mud bank P=2;
variant = i + P j, i.e. TerrainArt._v4_phase), writes the reed sheet swamp_reeds.png (its own sheet, the meadow tall_grass.png stays; 8 columns of 128 px = 4 phases x back/front, one 256 px row
per RENDERED edge mask: the 9 masks of RENDERED_SLOTS on land (with moss), then the same 9 in water (no moss) = 18 rows. Masks that were
not rendered are not stored twice: TerrainArt.REED_ROW_OF_SLOT maps them to the nearest rendered mask by dropping edge bits) and copies the floaters sheet.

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
grs = C.load_grass(os.path.join(root, "grass.png"))
grs = grs[:, :82 * 128]  # (columns 82+ are the swamp carpets: replaced)
cells = [C.load_rgba(os.path.join(d, f"v8_turf_{n % 3}_{n // 3}.png")) for n in range(9)]
cells += [C.load_rgba(os.path.join(d, f"v8_mud_{n % 2}_{n // 2}.png")) for n in range(4)]


def lift_blacks(c, floor=26.0 / 255.0):
    """Black cavities (the deepest AO between hummocks, mostly along the cell edges) read as pinholes in game: blend them to dark olive."""
    lum = c[..., :3].mean(-1)
    w = np.clip((floor - lum) / floor, 0, 1)[..., None] * (c[..., 3:4] > 0.5)
    olive = np.array([0.045, 0.062, 0.022], np.float32)
    c = c.copy()
    c[..., :3] = c[..., :3] + (np.maximum(c[..., :3], olive * (floor / 0.045)) - c[..., :3]) * w
    return c


cells = [lift_blacks(c) for c in cells]
C.save_grass(np.concatenate([grs] + cells, axis=1), os.path.join(out, "grass.png"))
RENDERED_SLOTS = [0, 1, 2, 4, 5, 6, 8, 9, 10]  # sorted; sheet row = index (+9 in water)
sheet = np.zeros((256 * 2 * len(RENDERED_SLOTS), 128 * 8, 4), np.float32)
for row in range(2 * len(RENDERED_SLOTS)):
    pre, slot = ("v8_reed", RENDERED_SLOTS[row]) if row < 9 else ("v8_wreed", RENDERED_SLOTS[row - 9])
    for p in range(4):
        for h, half in enumerate(("back", "front")):
            sheet[row * 256:(row + 1) * 256, (p * 2 + h) * 128:(p * 2 + h + 1) * 128] = C.load_rgba(os.path.join(d, f"{pre}_s{slot}_{p % 2}_{p // 2}_{half}.png"))
C.save_rgba(C.fold_slots(sheet, C.REED_PER), os.path.join(out, "swamp_reeds.png"))  # (two blocks of slots side by side: under 4096 px)
print("preview sheets", grs.shape, sheet.shape, flush=True)
