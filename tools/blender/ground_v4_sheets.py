"""v4_sheets.png (current vs v4, 2x, every kind) and v4_patches.png (6x6 patches per kind from the torus variants, plus a
long-into-short transition) from ground_v4.py output.

    blender -b --python tools/blender/ground_v4_sheets.py -- <v4_dir> <out_dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

v4, out = sys.argv[sys.argv.index("--") + 1:][:2]
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_terrain(os.path.join(root, "terrain.png"))
grs = C.load_grass(os.path.join(root, "grass.png"))
bg = np.array([0.12, 0.11, 0.09])
PER = {"grass": 3, "short": 3, "flower": 3, "long": 2, "dirt": 3, "sand": 3, "lakebed": 3, "field": 2}
_cache = {}


def tile(kind, i, j, mask=0):
    name = f"v4_{kind}_{i}_{j}" + (f"_m{mask}" if kind == "long" else "") + ".png"
    if name not in _cache:
        _cache[name] = C.load_rgba(os.path.join(v4, name))
    return _cache[name]


def flat(img):
    o = np.zeros_like(img)
    o[..., :3] = img[..., :3] * img[..., 3:4] + bg * (1 - img[..., 3:4])
    o[..., 3] = 1.0
    return o


def zoom(img, f):
    return np.repeat(np.repeat(img, f, axis=0), f, axis=1)


def nn(img, f):
    h, w = img.shape[:2]
    return img[(np.arange(int(h * f)) / f).astype(int)][:, (np.arange(int(w * f)) / f).astype(int)]


def tc(c, r):
    return terr[r * K:(r + 1) * K, c * K:(c + 1) * K]


def gc(k):
    return grs[:, k * K:(k + 1) * K]


# --- sheets -------------------------------------------------------------------------------------------------------
pairs = [("grass", tc(0, 1)), ("short", gc(16)), ("flower", gc(6)), ("long", gc(22)),
         ("dirt", tc(2, 0)), ("sand", tc(6, 15)), ("field", tc(0, 14)), ("lakebed", np.zeros((K, K, 4), np.float32))]
cols = [np.concatenate([zoom(flat(cur), 2), zoom(flat(tile(k, 0, 0)), 2)], axis=0) for k, cur in pairs]
sheet = np.concatenate([np.concatenate(cols[:4], axis=1), np.concatenate(cols[4:], axis=1)], axis=0)
C.save_rgba(sheet, os.path.join(out, "v4_sheets.png"))
print("sheets", sheet.shape, flush=True)


# --- patches ------------------------------------------------------------------------------------------------------
def patch(n, picker):
    """picker(x, y) -> list of tiles drawn in order (under to over) for cell (x, y); world x goes right-down, y right-up."""
    Wd, Hd = (2 * n) * 64, (2 * n - 2) * 32 + 96 + 32 + 32
    cv = np.zeros((Hd, Wd, 4), np.float32)
    cv[..., :3] = bg
    cv[..., 3] = 1.0
    order = sorted(((x - y), x + y, x, y) for x in range(n) for y in range(n))
    for _, _, x, y in order:
        cx, cy = (x + y) * 64 + 64, (x - y + n - 1) * 32 + 96
        for t in picker(x, y):
            sx, sy = cx - 64, cy - 96
            y0, x0 = max(0, sy), max(0, sx)
            y1, x1 = min(Hd, sy + K), min(Wd, sx + K)
            a = t[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
            reg = cv[y0:y1, x0:x1]
            reg[..., :3] = a[..., :3] * a[..., 3:4] + reg[..., :3] * (1 - a[..., 3:4])
    return cv


def under(x, y):
    return tile("grass", x % 3, y % 3)


def simple(kind, over_grass=False):
    P = PER[kind]
    return lambda x, y: ([under(x, y)] if over_grass else []) + [tile(kind, x % P, y % P)]


def flowers(x, y):
    return [under(x, y), tile("flower" if (x * 7 + y * 13) % 3 == 0 else "short", x % 3, y % 3)]


def transition(x, y):
    if 1 <= x <= 4 and 1 <= y <= 4:
        a, b = x - 1, y - 1
        m = (1 if a == 0 else 0) | (2 if a == 3 else 0) | (4 if b == 0 else 0) | (8 if b == 3 else 0)
        return [under(x, y), tile("long", x % 2, y % 2, m)]
    return [under(x, y), tile("short", x % 3, y % 3)]


plans = [simple("grass"), simple("short", True), flowers, simple("long", True), simple("dirt"), simple("sand"), simple("field"),
         simple("lakebed"), transition]
ps = [nn(patch(6, p), 0.9) for p in plans]
h = max(p.shape[0] for p in ps)
w = ps[0].shape[1]
rows = []
for k in range(0, len(ps), 2):
    pair = ps[k:k + 2]
    if len(pair) < 2:
        pair.append(np.zeros_like(pair[0]))
    rows.append(np.concatenate([np.pad(p, ((0, h - p.shape[0]), (0, 0), (0, 0))) for p in pair], axis=1))
big = np.concatenate(rows, axis=0)
big[..., 3] = 1.0
C.save_rgba(big, os.path.join(out, "v4_patches.png"))
print("patches", big.shape, flush=True)
