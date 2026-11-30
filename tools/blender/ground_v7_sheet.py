"""Packs the ground_v7.py tiles into assets/rendered/tall_grass.png: 8 columns (phase * 2 + half; phase = i + 2 * j; half 0 back, 1 front) of
128 px, one 256 px row per edge-mask slot (masks 0,1,2,4,8,5,6,9,10 = slots 0..8, as TerrainArt.V4_MASK_SLOT).

    blender -b --python tools/blender/ground_v7_sheet.py -- <v7 dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
MASKS = [0, 1, 2, 4, 8, 5, 6, 9, 10]
sheet = np.zeros((256 * len(MASKS), 128 * 8, 4), np.float32)
for slot, m in enumerate(MASKS):
    for p in range(4):
        for h, half in enumerate(("back", "front")):
            sheet[slot * 256:(slot + 1) * 256, (p * 2 + h) * 128:(p * 2 + h + 1) * 128] = C.load_rgba(os.path.join(d, f"v7_tall_m{m}_{p % 2}_{p // 2}_{half}.png"))
C.save_rgba(sheet, out)
print("tall sheet", sheet.shape, flush=True)
