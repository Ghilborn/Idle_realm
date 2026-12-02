"""In-game preview sheets for ground v5 (throwaway branch only): takes the preview branch's terrain.png / grass.png (ground v4 layout:
grass.png columns 28-36 short, 37-45 flower, 46-81 long = mask slot * 4 + phase) and replaces the grass cells with build A or B.

    blender -b --python tools/blender/ground_v5_preview.py -- <v5 build dir> <build letter> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, b, out = sys.argv[sys.argv.index("--") + 1:][:3]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_terrain(os.path.join(root, "terrain.png"))
grs = C.load_grass(os.path.join(root, "grass.png"))
MASKS = [0, 1, 2, 4, 8, 5, 6, 9, 10]
PER = {"grass": 3, "short": 3, "flower": 3, "long": 2}


def t(kind, i, j, m=0):
    return C.load_rgba(os.path.join(d, f"v5{b}_{kind}_{i}_{j}" + (f"_m{m}" if kind == "long" else "") + ".png"))


for n, c in enumerate([(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]):
    terr[c[1] * K:(c[1] + 1) * K, c[0] * K:(c[0] + 1) * K] = t("grass", n % 3, (n // 3) % 3)
cells = [t("short", i % 3, i // 3) for i in range(9)] + [t("flower", i % 3, i // 3) for i in range(9)]
for m in MASKS:
    for p in range(4):
        cells.append(t("long", p % 2, p // 2, m))
grs2 = np.concatenate([grs[:, :28 * K], np.concatenate(cells, axis=1)], axis=1)
C.save_terrain(terr, os.path.join(out, "terrain.png"))
C.save_grass(grs2, os.path.join(out, "grass.png"))
print("v5 preview sheets", b, grs2.shape, flush=True)
