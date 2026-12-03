"""Crop and blow up (nearest) a region of a PNG: blender -b --python tools/blender/mine_crop.py -- <in.png> <out.png> x y w h scale"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import bpy  # noqa: E402,F401
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
x, y, w, h, sc = (int(v) for v in a[2:7])
im = C.load_rgba(src)
gain = float(a[7]) if len(a) > 7 else 1.0
reg = np.clip(im[y:y + h, x:x + w] * np.array([gain, gain, gain, 1.0], np.float32), 0, 1)
reg = np.repeat(np.repeat(reg, sc, 0), sc, 1)
reg[..., 3] = 1
C.save_rgba(reg, out)
print("saved", out, reg.shape)
