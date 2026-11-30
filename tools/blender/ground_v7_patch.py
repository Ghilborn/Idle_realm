"""6x6 iso patch mixing long (m0) and flower carpet cells, to check that their heights match.

    blender -b --python tools/blender/ground_v7_patch.py -- <v5 dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
N = 6
W, H = (2 * N) * 64 + 64, (2 * N) * 32 + 192
canvas = np.zeros((H, W, 4), np.float32)
canvas[..., :3] = (0.12, 0.2, 0.1)
canvas[..., 3] = 1
for s in range(2 * N - 1):
    for x in range(N):
        y = s - x
        if not 0 <= y < N:
            continue
        flower = (x * 2 + y * 3) % 7 < 3
        n = f"v5B_flower_{x % 3}_{(-y) % 3}.png" if flower else f"v5B_long_{x % 2}_{(-y) % 2}_m0.png"
        t = C.load_rgba(os.path.join(d, n))
        sx, sy = (x - y) * 64 + (N - 1) * 64, (x + y) * 32 + 64
        reg = canvas[sy:sy + 128, sx:sx + 128]
        a = t[..., 3:4]
        reg[..., :3] = t[..., :3] * a + reg[..., :3] * (1 - a)
C.save_rgba(canvas, out)
print("patch", out, flush=True)
