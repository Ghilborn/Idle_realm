"""Mean colour (over the diamond, carpet over the grass ground) of grass.png columns: blender -b --python tools/blender/carpet_stats.py -- <first col> <last col>"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "rendered")
t = C.load_terrain(os.path.join(root, "terrain.png"))
g = C.load_grass(os.path.join(root, "grass.png"))
K = 128
ys, xs = np.mgrid[0:K, 0:K]
m = (np.abs(xs + 0.5 - 64) / 64 + np.abs(ys + 0.5 - 96) / 32) < 0.8
ground = t[K:2 * K, 0:K]
for col in range(int(a[0]), int(a[1]) + 1):
    car = g[0:K, col * K:(col + 1) * K]
    al = car[..., 3:4]
    rgb = car[..., :3] * al + ground[..., :3] * (1 - al)
    print("col", col, rgb[m].mean(0).round(3), "alpha", round(float(al[m].mean()), 3))
