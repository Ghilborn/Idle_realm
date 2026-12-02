"""grass_v3.png: base grass and long-grass carpet, current vs previous HD (ground_hd.py) vs v3 (grass_v3.py), at 1x and 2x,
and a 4x4 tiled patch of each (0.75x) to show the seams. Order everywhere: current, previous HD, v3.

    blender -b --python tools/blender/grass_v3_sheet.py -- <hd_dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

hd, out = sys.argv[sys.argv.index("--") + 1:][:2]
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
terr = C.load_terrain(os.path.join(root, "terrain.png"))
grs = C.load_grass(os.path.join(root, "grass.png"))
bg = np.array([0.12, 0.11, 0.09])


def ld(n):
    return C.load_rgba(os.path.join(hd, n))


base = [terr[K:2 * K, 0:K], ld("hd_grass_0.png"), ld("v3_base_0.png")]
long_ = [grs[:, 22 * K:23 * K], ld("hd_c22_0.png"), ld("v3_long_0.png")]


def flat(img):
    o = np.zeros_like(img)
    o[..., :3] = img[..., :3] * img[..., 3:4] + bg * (1 - img[..., 3:4])
    o[..., 3] = 1.0
    return o


def over(b, t):
    o = b.copy()
    a = t[..., 3:4]
    o[..., :3] = t[..., :3] * a + b[..., :3] * (1 - a)
    o[..., 3] = np.maximum(b[..., 3], t[..., 3])
    return o


def zoom(img, f):
    return np.repeat(np.repeat(img, f, axis=0), f, axis=1)


def patch(tile, under=None, n=4):
    W, H = 2 * n * 64 + 0, (2 * n) * 32 + 96
    cv = np.zeros((H, W, 4), dtype=np.float32)
    cv[..., :3] = bg
    cv[..., 3] = 1.0
    for s in range(2 * n - 1):
        for i in range(n):
            j = s - i
            if not 0 <= j < n:
                continue
            sx, sy = W // 2 + (i - j) * 64 - 64, 64 + (i + j) * 32 - 64 + 32
            for t in ([under] if under is not None else []) + [tile]:
                h, w = t.shape[:2]
                y0, x0 = max(0, sy), max(0, sx)
                reg = cv[y0:sy + h, x0:sx + w]
                a = t[y0 - sy:y0 - sy + reg.shape[0], x0 - sx:x0 - sx + reg.shape[1]]
                reg[..., :3] = a[..., :3] * a[..., 3:4] + reg[..., :3] * (1 - a[..., 3:4])
    return cv


def nn(img, f):
    h, w = img.shape[:2]
    yi = (np.arange(int(h * f)) / f).astype(int)
    xi = (np.arange(int(w * f)) / f).astype(int)
    return img[yi][:, xi]


def row(tiles):
    return np.concatenate(tiles, axis=1)


bl = [over(b, l) for b, l in zip(base, long_)]
rows = [
    row([flat(t) for t in base] + [flat(over(b, l)) for b, l in zip(base, long_)]),  # 1x: base trio, carpet over base trio
    row([zoom(flat(t), 2) for t in base]),
    row([zoom(flat(over(b, l)), 2) for b, l in zip(base, long_)]),
    row([nn(patch(t), 0.75) for t in base]),
    row([nn(patch(l, under=b), 0.75) for b, l in zip(base, long_)]),
]
W = max(r.shape[1] for r in rows)
sheet = np.concatenate([np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0)), constant_values=0.0) for r in rows], axis=0)
sheet[..., 3] = 1.0
C.save_rgba(sheet, out)
print("sheet ->", out, sheet.shape, flush=True)
