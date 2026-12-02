"""Mock-up copies of terrain.png and grass.png with the ground_v4.py tiles pasted over the meadow cells (tier-1 in-game look
only; the game picks atlas cells by hash, so seams between variants are not matched here). Lakebed goes to cell (18, 15).

    blender -b --python tools/blender/ground_v4_swap.py -- <v4_dir> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

v4, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_terrain(os.path.join(root, "terrain.png"))
grs = C.load_grass(os.path.join(root, "grass.png"))
PER = {"grass": 3, "short": 3, "flower": 3, "long": 2, "dirt": 3, "sand": 3, "lakebed": 3, "field": 2}


def t(kind, n):
    P = PER[kind]
    i, j = (n % P), (n // P) % P
    return C.load_rgba(os.path.join(v4, f"v4_{kind}_{i}_{j}" + ("_m0" if kind == "long" else "") + ".png"))


def put(sheet, c, r, img):
    sheet[r * K:(r + 1) * K, c * K:(c + 1) * K] = img


for n, c in enumerate([(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]):
    put(terr, c[0], c[1], t("grass", n * 2 + 1))
for n, c in enumerate([(2, 0), (3, 0)]):
    put(terr, c[0], c[1], t("dirt", n * 4))
for n in range(6):
    put(terr, 6 + n, 15, t("sand", n * 2))
put(terr, 18, 15, t("lakebed", 0))
for col in range(4):
    f = t("field", col % 2 * 2)
    put(terr, col, 14, f if col < 2 else f[:, ::-1])
for k in range(grs.shape[1] // K):
    kind = "long" if k >= 22 else "flower" if 6 <= k <= 10 else "short"
    grs[:, k * K:(k + 1) * K] = t(kind, k * 2 + k // 3)
C.save_terrain(terr, os.path.join(out, "terrain.png"))
C.save_grass(grs, os.path.join(out, "grass.png"))
print("swap ->", out, flush=True)
