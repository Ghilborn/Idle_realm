"""v6_tiles.png: the new v6 tiles (dirt, sand, lakebed, wheat field furrows along x and along y) at 2x, then 6x6 patches (inner 4x4 of
wheat on its soil for the fields, ringed by dirt).

    blender -b --python tools/blender/ground_v6_tiles.py -- <v6 dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
K = 128
bg = np.array([0.12, 0.11, 0.09])
PER = {"dirt": 3, "sand": 3, "lakebed": 3, "fieldx": 2, "fieldy": 2}
_c = {}


def tile(kind, i, j):
    n = f"v6_{kind}_{i % PER[kind]}_{j % PER[kind]}.png"
    if n not in _c:
        _c[n] = C.load_rgba(os.path.join(d, n))
    return _c[n]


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


def patch(picker, n=6):
    Wd, Hd = (2 * n) * 64, (2 * n - 2) * 32 + 96 + 32 + 32
    cv = np.zeros((Hd, Wd, 4), np.float32)
    cv[..., :3] = bg
    cv[..., 3] = 1.0
    for _, _, x, y in sorted(((x - y), x + y, x, y) for x in range(n) for y in range(n)):
        cx, cy = (x + y) * 64 + 64, (x - y + n - 1) * 32 + 96
        for t in picker(x, y):
            sx, sy = cx - 64, cy - 96
            y0, x0, y1, x1 = max(0, sy), max(0, sx), min(Hd, sy + K), min(Wd, sx + K)
            a = t[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
            reg = cv[y0:y1, x0:x1]
            reg[..., :3] = a[..., :3] * a[..., 3:4] + reg[..., :3] * (1 - a[..., 3:4])
    return nn(cv, 0.9)


def simple(kind):
    return lambda x, y: [tile(kind, x, y)]


def field(kind):
    return lambda x, y: [tile(kind, x, y)] if 1 <= x <= 4 and 1 <= y <= 4 else [tile("dirt", x, y)]


row1 = np.concatenate([zoom(flat(tile(k, 0, 0)), 2) for k in ("dirt", "sand", "lakebed", "fieldx", "fieldy")], axis=0 if False else 1)
ps = [patch(simple("dirt")), patch(simple("sand")), patch(simple("lakebed")), patch(field("fieldx")), patch(field("fieldy"))]
h = max(p.shape[0] for p in ps)
rows = [row1]
for k in range(0, len(ps), 2):
    pair = ps[k:k + 2]
    if len(pair) < 2:
        pair.append(np.zeros_like(pair[0]))
    rows.append(np.concatenate([np.pad(p, ((0, h - p.shape[0]), (0, 0), (0, 0))) for p in pair], axis=1))
w = max(r.shape[1] for r in rows)
sheet = np.concatenate([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows], axis=0)
sheet[..., 3] = 1.0
C.save_rgba(sheet, out)
print("v6 tiles", sheet.shape, flush=True)
