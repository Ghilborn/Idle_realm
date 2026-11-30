"""v5_compare.png: build A (mesh blades) above build B (1/84 voxels): every grass kind at 2x, then a 6x6 patch with long grass
(4x4, edge masks) fading into short grass with scattered flower cells.

    blender -b --python tools/blender/ground_v5_compare.py -- <dir with v5A/ and v5B/> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

root, out = sys.argv[sys.argv.index("--") + 1:][:2]
K = 128
bg = np.array([0.12, 0.11, 0.09])
PER = {"grass": 3, "short": 3, "flower": 3, "long": 2}
_c = {}


def tile(b, kind, i, j, m=0):
    n = f"v5{b}_{kind}_{i % PER[kind]}_{j % PER[kind]}" + (f"_m{m}" if kind == "long" else "") + ".png"
    if (b, n) not in _c:
        _c[(b, n)] = C.load_rgba(os.path.join(root, f"v5{b}", n))
    return _c[(b, n)]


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


def patch(b, n=6):
    Wd, Hd = (2 * n) * 64, (2 * n - 2) * 32 + 96 + 32 + 32
    cv = np.zeros((Hd, Wd, 4), np.float32)
    cv[..., :3] = bg
    cv[..., 3] = 1.0
    for _, _, x, y in sorted(((x - y), x + y, x, y) for x in range(n) for y in range(n)):
        cx, cy = (x + y) * 64 + 64, (x - y + n - 1) * 32 + 96
        layers = [tile(b, "grass", x, y)]
        if 1 <= x <= 4 and 1 <= y <= 4:
            a, c = x - 1, y - 1
            m = (1 if a == 0 else 0) | (2 if a == 3 else 0) | (4 if c == 0 else 0) | (8 if c == 3 else 0)
            layers.append(tile(b, "long", x, y, m))
        else:
            layers.append(tile(b, "flower" if (x * 7 + y * 13) % 4 == 0 else "short", x, y))
        for t in layers:
            sx, sy = cx - 64, cy - 96
            y0, x0, y1, x1 = max(0, sy), max(0, sx), min(Hd, sy + K), min(Wd, sx + K)
            a_ = t[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
            reg = cv[y0:y1, x0:x1]
            reg[..., :3] = a_[..., :3] * a_[..., 3:4] + reg[..., :3] * (1 - a_[..., 3:4])
    return nn(cv, 0.9)


rows = []
for b in "AB":
    tiles = [zoom(flat(t), 2) for t in (tile(b, "grass", 0, 0), tile(b, "short", 0, 0), tile(b, "flower", 0, 0), tile(b, "long", 0, 0))]
    rows.append(np.concatenate(tiles, axis=1))
rows += [patch(b) for b in "AB"]
w = max(r.shape[1] for r in rows)
sheet = np.concatenate([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows], axis=0)
sheet[..., 3] = 1.0
C.save_rgba(sheet, out)
print("compare", sheet.shape, flush=True)
