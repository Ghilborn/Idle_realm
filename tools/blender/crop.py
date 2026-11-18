"""Crop and nearest-upscale a PNG: blender -b --python tools/blender/crop.py -- <in> <out> x0 y0 x1 y1 scale (y from top)."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
img = C.load_rgba(a[0])
x0, y0, x1, y1, s = (int(v) for v in a[2:7])
c = img[y0:y1, x0:x1]
c = np.repeat(np.repeat(c, s, 0), s, 1)
C.save_rgba(c, a[1])
