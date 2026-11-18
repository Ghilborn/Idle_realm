"""Halves a PNG (2x2 box filter on premultiplied colour): blender -b --python tools/blender/half.py -- <in> <out>"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
px = C.load_rgba(a[0])
h, w = px.shape[0] // 2 * 2, px.shape[1] // 2 * 2
px = px[:h, :w]
al = px[..., 3:4]
pm = np.concatenate([px[..., :3] * al, al], axis=2)
s = pm.reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3))
out = s.copy()
nz = s[..., 3:4] > 1e-6
out[..., :3] = np.where(nz, s[..., :3] / np.maximum(s[..., 3:4], 1e-6), 0)
C.save_rgba(out, a[1])
