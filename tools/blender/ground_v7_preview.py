"""In-game preview sheets for ground v7 (tall grass rows 16-19 of terrain.png: row 16+level-1, column phase*2+half) + v6 + v5 grass (throwaway branch only): grass cells and carpets from v5 build B, dirt, sand, wheat fields
and lakebed from v6.  Layout of grass.png as in ground_v4_preview (columns 28-36 short, 37-45 flower, 46-81 long).

    blender -b --python tools/blender/ground_v6_preview.py -- <v5B dir> <v6 dir> <v7 dir> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d5, d6, d7, out = sys.argv[sys.argv.index("--") + 1:][:4]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_rgba(os.path.join(root, "terrain.png"))
grs = C.load_rgba(os.path.join(root, "grass.png"))
MASKS = [0, 1, 2, 4, 8, 5, 6, 9, 10]


def t5(kind, i, j, m=0):
    return C.load_rgba(os.path.join(d5, f"v5B_{kind}_{i}_{j}" + (f"_m{m}" if kind == "long" else "") + ".png"))


def t6(kind, n):
    P = {"dirt": 3, "sand": 3, "lakebed": 3, "fieldx": 2, "fieldy": 2}[kind]
    return C.load_rgba(os.path.join(d6, f"v6_{kind}_{n % P}_{(n // P) % P}.png"))


if terr.shape[0] < 20 * K:
    terr = np.concatenate([terr, np.zeros((20 * K - terr.shape[0], terr.shape[1], 4), terr.dtype)], axis=0)


def put(c, r, img):
    terr[r * K:(r + 1) * K, c * K:(c + 1) * K] = img


for n, c in enumerate([(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]):
    put(c[0], c[1], t5("grass", n % 3, (n // 3) % 3))
for n, c in enumerate([(2, 0), (3, 0), (14, 8), (15, 8)]):
    put(c[0], c[1], t6("dirt", n * 2))
for n in range(6):
    put(6 + n, 15, t6("sand", n))
put(18, 15, t6("lakebed", 0))
if os.path.exists(os.path.join(d6, "v6_fieldx_0_0.png")):
    put(0, 14, t6("fieldx", 0))
if os.path.exists(os.path.join(d6, "v6_fieldx_0_0.png")):
    put(1, 14, t6("fieldx", 3))
if os.path.exists(os.path.join(d6, "v6_fieldx_0_0.png")):
    put(2, 14, t6("fieldy", 0))
if os.path.exists(os.path.join(d6, "v6_fieldx_0_0.png")):
    put(3, 14, t6("fieldy", 3))
for lv in range(1, 5):
    for ph in range(4):
        for h, half in enumerate(("back", "front")):
            put(ph * 2 + h, 15 + lv, C.load_rgba(os.path.join(d7, f"v7_tall_L{lv}_{ph % 2}_{ph // 2}_{half}.png")))
cells = [t5("short", i % 3, i // 3) for i in range(9)] + [t5("flower", i % 3, i // 3) for i in range(9)]
for m in MASKS:
    for p in range(4):
        cells.append(t5("long", p % 2, p // 2, m))
grs2 = np.concatenate([grs[:, :28 * K], np.concatenate(cells, axis=1)], axis=1)
for c in [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]:  # base grass sits under the carpet and the turf: carpet tone, no bright diamonds
    terr[c[1] * K:(c[1] + 1) * K, c[0] * K:(c[0] + 1) * K, :3] *= 0.72
C.save_rgba(terr, os.path.join(out, "terrain.png"))
C.save_rgba(grs2, os.path.join(out, "grass.png"))
print("v6 preview sheets", grs2.shape, flush=True)
