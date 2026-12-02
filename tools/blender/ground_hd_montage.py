"""Current vs new meadow ground tiles (ground_hd.py), one montage: top row current, bottom row new, 1.75x nearest.
The long-grass carpet is shown over a grass tile. Lakebed has no current tile (pebble shore shown).

    blender -b --python tools/blender/ground_hd_montage.py -- <hd_dir> <out.png> --art-scale=2.0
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


def cell(c, r):
    return terr[r * K:(r + 1) * K, c * K:(c + 1) * K].copy()


def over(base, top):
    o = base.copy()
    a = top[..., 3:4]
    o[..., :3] = top[..., :3] * a + base[..., :3] * (1 - a)
    o[..., 3] = np.maximum(base[..., 3], top[..., 3])
    return o


def new(name):
    return C.load_rgba(os.path.join(hd, f"hd_{name}_0.png"))


g_old, g_new = cell(0, 1), new("grass")
cur = [g_old, over(g_old, grs[:, 22 * K:23 * K]), cell(2, 0), cell(6, 15), cell(0, 14), cell(12, 15)]
nw = [g_new, over(g_new, new("carpet")), new("dirt"), new("sand"), new("field"), new("lakebed")]
bg = np.array([0.12, 0.11, 0.09])


def flat(img):
    o = np.zeros_like(img)
    o[..., :3] = img[..., :3] * img[..., 3:4] + bg * (1 - img[..., 3:4])
    o[..., 3] = 1.0
    return o


rows = [np.concatenate([flat(t) for t in r], axis=1) for r in (cur, nw)]
sheet = np.concatenate(rows, axis=0)
S = 1.75
h, w = sheet.shape[:2]
yi = (np.arange(int(h * S)) / S).astype(int)
xi = (np.arange(int(w * S)) / S).astype(int)
C.save_rgba(sheet[yi][:, xi], out)
print("montage ->", out, sheet.shape, flush=True)
