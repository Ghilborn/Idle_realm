"""In-game preview sheets for ground v6 + v5 grass (throwaway branch only): grass cells and carpets from v5 build B, dirt, sand, wheat fields
and lakebed from v6.  Layout of grass.png as in ground_v4_preview (columns 28-36 short, 37-45 flower, 46-81 long).

    blender -b --python tools/blender/ground_v6_preview.py -- <v5B dir> <v6 dir> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d5, d6, out = sys.argv[sys.argv.index("--") + 1:][:3]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_terrain(os.path.join(root, "terrain.png"))
grs = C.load_grass(os.path.join(root, "grass.png"))
MASKS = [0, 1, 2, 4, 8, 5, 6, 9, 10]


def t5(kind, i, j, m=0):
    return C.load_rgba(os.path.join(d5, f"v5B_{kind}_{i}_{j}" + (f"_m{m}" if kind == "long" else "") + ".png"))


def t6(kind, n):
    P = {"dirt": 3, "sand": 3, "lakebed": 3, "fieldx": 2, "fieldy": 2}[kind]
    return C.load_rgba(os.path.join(d6, f"v6_{kind}_{n % P}_{(n // P) % P}.png"))


def put(c, r, img):
    terr[r * K:(r + 1) * K, c * K:(c + 1) * K] = img


for n, c in enumerate([(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]):
    put(c[0], c[1], t5("grass", n % 3, (n // 3) % 3))
for n, c in enumerate([(2, 0), (3, 0), (14, 8), (15, 8)]):
    put(c[0], c[1], t6("dirt", n * 2))
for n in range(6):
    put(6 + n, 15, t6("sand", n))
put(18, 15, t6("lakebed", 0))
put(0, 14, t6("fieldx", 0))
put(1, 14, t6("fieldx", 3))
put(2, 14, t6("fieldy", 0))
put(3, 14, t6("fieldy", 3))
cells = [t5("short", i % 3, i // 3) for i in range(9)] + [t5("flower", i % 3, i // 3) for i in range(9)]
for m in MASKS:
    for p in range(4):
        cells.append(t5("long", p % 2, p // 2, m))
grs2 = np.concatenate([grs[:, :28 * K], np.concatenate(cells, axis=1)], axis=1)
C.save_terrain(terr, os.path.join(out, "terrain.png"))
C.save_grass(grs2, os.path.join(out, "grass.png"))
print("v6 preview sheets", grs2.shape, flush=True)
