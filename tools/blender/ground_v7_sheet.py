"""Packs the ground_v7.py tiles into assets/rendered/tall_grass.png: 8 columns (phase * 2 + half; phase = i + 2 * j; half 0 back, 1 front) of
128 px, one 256 px row per slot (0-15 edge masks, 16-19 concave corners).

    blender -b --python tools/blender/ground_v7_sheet.py -- <v7 dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
MASKS = list(range(20))
sheet = np.zeros((256 * len(MASKS), 128 * 8, 4), np.float32)
for slot, m in enumerate(MASKS):
    for p in range(4):
        for h, half in enumerate(("back", "front")):
            sheet[slot * 256:(slot + 1) * 256, (p * 2 + h) * 128:(p * 2 + h + 1) * 128] = C.load_rgba(os.path.join(d, f"v7_tall_s{m}_{p % 2}_{p // 2}_{half}.png"))
C.save_rgba(C.fold_slots(sheet, C.TALL_PER), out)  # (two blocks of slots side by side: under 4096 px)
print("tall sheet", sheet.shape, flush=True)
