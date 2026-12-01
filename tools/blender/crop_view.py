"""Crop and zoom a PNG: blender -b --python crop_view.py -- <in> <out> <x> <y> <w> <h> <zoom>  (no PIL in the project's Python)."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
im = C.load_rgba(a[0])
x, y, w, h, z = (int(v) for v in a[2:7])
c = im[y:y + h, x:x + w]
C.save_rgba(np.repeat(np.repeat(c, z, 0), z, 1), a[1])
