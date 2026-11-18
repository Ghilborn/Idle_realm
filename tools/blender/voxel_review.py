"""Review image for a layered character sheet: all 32 frames of one facing row, layers
stacked (body, head, weapon), in two lines of 16 on a dark background.

    blender -b --python tools/blender/voxel_review.py -- <out.png> <row> <sheet.png> [sheet.png ...]
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
out, row, sheets = argv[0], int(argv[1]), argv[2:]
layers = [C.load_rgba(s) for s in sheets]
h, w = layers[0].shape[:2]
f = h // 8
strip = np.zeros((f, w, 4), dtype=np.float32)
strip[..., 0:3] = (0.12, 0.11, 0.09)
strip[..., 3] = 1.0
for img in layers:
    part = img[row * f:(row + 1) * f]
    a = part[..., 3:4]
    strip[..., 0:3] = part[..., 0:3] * a + strip[..., 0:3] * (1.0 - a)
half = w // 2
sheet = np.concatenate([strip[:, :half], strip[:, half:]], axis=0)
C.save_rgba(sheet, out)
print("review ->", out, flush=True)
