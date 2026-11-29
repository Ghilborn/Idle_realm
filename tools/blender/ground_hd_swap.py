"""Builds mock-up copies of terrain.png and grass.png with the ground_hd.py tiles pasted over the meadow cells
(for an in-game look at tier 1; nothing is wired). Lakebed goes to atlas cell (18, 15) (spare).

    blender -b --python tools/blender/ground_hd_swap.py -- <hd_dir> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

hd, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_rgba(os.path.join(root, "terrain.png"))
grs = C.load_rgba(os.path.join(root, "grass.png"))


def tile(name, v):
    p = os.path.join(hd, f"hd_{name}_{v}.png")
    if not os.path.exists(p):
        p = os.path.join(hd, f"hd_{name}_0.png")
    return C.load_rgba(p)


def put(sheet, c, r, img):
    sheet[r * K:(r + 1) * K, c * K:(c + 1) * K] = img


for i, c in enumerate([(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]):
    put(terr, c[0], c[1], tile("grass", i % 4))
for i, c in enumerate([(2, 0), (3, 0)]):
    put(terr, c[0], c[1], tile("dirt", i))
for i in range(6):
    put(terr, 6 + i, 15, tile("sand", i % 4))
put(terr, 18, 15, tile("lakebed", 0))
f = tile("field", 0)
for col in range(4):  # wheat: along x, then mirrored for along y
    put(terr, col, 14, f if col < 2 else f[:, ::-1])
for i in range(grs.shape[1] // K):  # every carpet cell (c<k> from --only=carpets), else the long carpet
    p = os.path.join(hd, f"hd_c{i}_0.png")
    grs[:, i * K:(i + 1) * K] = C.load_rgba(p) if os.path.exists(p) else tile("carpet", i % 4)
C.save_rgba(terr, os.path.join(out, "terrain.png"))
C.save_rgba(grs, os.path.join(out, "grass.png"))
print("swap ->", out, flush=True)
