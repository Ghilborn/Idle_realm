"""In-game preview sheets for ground v7 (tall grass rows 16-19 of terrain.png: row 16+level-1, column phase*2+half) + v6 + v5 grass (throwaway branch only): grass cells and carpets from v5 build B, dirt, sand, wheat fields
and lakebed from v6.  Layout of grass.png as in ground_v4_preview (columns 28-36 short, 37-45 flower, 46-81 long).

    blender -b --python tools/blender/ground_v6_preview.py -- <v5B dir> <v6 dir> <v7 dir> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

K = 128
# Ground cells that must be solid to their diamond edge (the carpet, fringes and water draw over them;
# a soft edge let whatever lay under the ground layer show as thin lines along cell edges).
GROUND_CELLS = [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0),
                (2, 0), (3, 0), (14, 8), (15, 8)] + [(6 + n, 15) for n in range(6)] + [(c, 14) for c in range(4)]


def opaque_ground(sheet):
    """Make each ground cell's base diamond (bottom 64 px of the 128 px cell) opaque exactly to its edge, and clear
    outside it. The soft edge is premultiplied-like (colour falls with alpha), so it is composited over the cell mean."""
    ys, xs = np.mgrid[0:K // 2, 0:K]
    d = np.abs(xs - (K / 2 - 0.5)) / (K / 2) + np.abs(ys - (K / 4 - 0.5)) / (K / 4)
    inside = d <= 1.0  # no bleed: a bleed drew a thin grass line over the neighbouring sand cells
    for c, r in GROUND_CELLS:
        if (r + 1) * K > sheet.shape[0] or (c + 1) * K > sheet.shape[1]:
            continue
        cell = sheet[r * K + K // 2:(r + 1) * K, c * K:(c + 1) * K]
        a = cell[..., 3:4]
        solid = a[..., 0] > 0.9
        if not solid.any():
            continue
        mean = cell[..., :3][solid].mean(axis=0)  # composite the faded edge over the cell's own mean colour (no lighter ring)
        rgb = np.clip(cell[..., :3] + (1.0 - a) * mean, 0.0, 1.0)
        cell[..., :3] = np.where(inside[..., None], rgb, cell[..., :3])
        cell[..., 3] = np.where(inside, 1.0, 0.0)  # and nothing past it: the soft overhang (alpha ~0.44) lay over the neighbouring sand as grass streaks
    return sheet


_argv = sys.argv[sys.argv.index("--") + 1:]
if _argv and _argv[0] == "--fix-only":  # ... -- --fix-only <terrain.png in> <terrain.png out>
    C.save_rgba(opaque_ground(C.load_rgba(_argv[1])), _argv[2])
    sys.exit(0)
d5, d6, d7, out = _argv[:4]
os.makedirs(out, exist_ok=True)
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
terr = C.load_terrain(os.path.join(root, "terrain.png"))
grs = C.load_grass(os.path.join(root, "grass.png"))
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
opaque_ground(terr)
C.save_terrain(terr, os.path.join(out, "terrain.png"))
C.save_grass(grs2, os.path.join(out, "grass.png"))
print("v6 preview sheets", grs2.shape, flush=True)
