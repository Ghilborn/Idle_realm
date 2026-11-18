"""Composite a see-through circle: inside it the scene without the front walls, outside it
the scene with them (a mock-up of the in-game cutaway round the hero).

    blender -b --python tools/blender/cutaway_compose.py -- <open.png> <full.png> <out.png> <cx> <cy> <radius>
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
a, b = C.load_rgba(argv[0]), C.load_rgba(argv[1])
cx, cy, rad = float(argv[3]), float(argv[4]), float(argv[5])
h, w = a.shape[:2]
ys, xs = np.mgrid[0:h, 0:w]
d = np.sqrt((xs - cx) ** 2 + ((ys - cy) * 1.0) ** 2)
t = np.clip((d - rad) / 40.0, 0.0, 1.0)[..., None]  # 0 inside, 1 outside, soft 40px edge
C.save_rgba(a * (1.0 - t) + b * t, argv[2])
print("cutaway ->", argv[2], flush=True)
