"""Recolours the swamp water bed cells (terrain.png row 15, columns 0-5) from teal-grey to dark moss, so the bed that shows at the thin edge
of the water is not a pale blue-grey line.  blender -b --python tools/blender/swamp_bed_tint.py -- <terrain.png>  (idempotent: it scales to a fixed mean)"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

path = sys.argv[sys.argv.index("--") + 1]
im = C.load_rgba(path)
TARGET = np.array([40, 54, 28], np.float32) / 255.0
for i in range(6):
    c = im[15 * 128:16 * 128, i * 128:(i + 1) * 128]
    m = c[..., 3] > 0.5
    mean = c[m][:, :3].mean(0)
    c[..., :3] = np.clip(c[..., :3] * (TARGET / mean), 0, 1)
C.save_rgba(im, path)
print("bed tinted", flush=True)
