"""v6_2_sand.png: the v6.2 sand tile at 2x and a 6x6 patch.

    blender -b --python tools/blender/ground_v6_sand.py -- <v6 dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
K, n = 128, 6
bg = np.array([0.12, 0.11, 0.09])
T = {(i, j): C.load_rgba(os.path.join(d, f"v6_sand_{i}_{j}.png")) for i in range(3) for j in range(3)}


def flat(t):
    o = np.zeros_like(t)
    o[..., :3] = t[..., :3] * t[..., 3:4] + bg * (1 - t[..., 3:4])
    o[..., 3] = 1.0
    return o


Wd, Hd = 2 * n * 64, (2 * n - 2) * 32 + 96 + 64
cv = np.zeros((Hd, Wd, 4), np.float32)
cv[..., :3] = bg
cv[..., 3] = 1.0
for _, _, x, y in sorted(((x - y), x + y, x, y) for x in range(n) for y in range(n)):
    cx, cy = (x + y) * 64 + 64, (x - y + n - 1) * 32 + 96
    t = T[(x % 3, y % 3)]
    sx, sy = cx - 64, cy - 96
    reg = cv[sy:sy + K, sx:sx + K]
    reg[..., :3] = t[..., :3] * t[..., 3:4] + reg[..., :3] * (1 - t[..., 3:4])
big = np.repeat(np.repeat(flat(T[(0, 0)]), 2, 0), 2, 1)
w = max(big.shape[1], cv.shape[1])
sheet = np.concatenate([np.pad(big, ((0, 0), (0, w - big.shape[1]), (0, 0))), np.pad(cv, ((0, 0), (0, w - cv.shape[1]), (0, 0)))], axis=0)
sheet[..., 3] = 1.0
C.save_rgba(sheet, out)
print("sand sheet", sheet.shape, flush=True)
