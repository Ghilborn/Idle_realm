"""Sheets view: for each carpet kind (and the base grass) the current cell above the new one, 2x nearest.

    blender -b --python tools/blender/ground_hd_sheets.py -- <hd_dir> <out.png> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

hd, out = sys.argv[sys.argv.index("--") + 1:][:2]
root = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered")
K = 128
grs = C.load_grass(os.path.join(root, "grass.png"))
terr = C.load_terrain(os.path.join(root, "terrain.png"))
bg = np.array([0.12, 0.11, 0.09])


def flat(img):
    o = np.zeros_like(img)
    o[..., :3] = img[..., :3] * img[..., 3:4] + bg * (1 - img[..., 3:4])
    o[..., 3] = 1.0
    return o


def pair(k):
    if k == "base":
        return terr[K:2 * K, 0:K], C.load_rgba(os.path.join(hd, "hd_grass_0.png"))
    if isinstance(k, str) and k != "base":  # a terrain-sheet tile: name -> (atlas cell, hd file)
        (c, r), f = {"dirt": ((2, 0), "dirt"), "sand": ((6, 15), "sand"), "field": ((0, 14), "field"), "lakebed": ((18, 15), "lakebed")}[k]
        return terr[r * K:(r + 1) * K, c * K:(c + 1) * K], C.load_rgba(os.path.join(hd, f"hd_{f}_0.png"))
    return grs[:, k * K:(k + 1) * K], C.load_rgba(os.path.join(hd, f"hd_c{k}_0.png"))


def block(keys):
    keys = [k for k in keys if k is not None]
    cols = [np.concatenate([flat(a), flat(b)], axis=0) for a, b in (pair(k) for k in keys)]
    return np.concatenate(cols, axis=1)


blocks = [block([0, 6, 8, 9, 10]), block([16, 22, 12, 11, "base"]), block(["dirt", "sand", "field", "lakebed"])]
w = max(b.shape[1] for b in blocks)
sheet = np.concatenate([np.pad(b, ((0, 0), (0, w - b.shape[1]), (0, 0))) for b in blocks], axis=0)
sheet = np.repeat(np.repeat(sheet, 2, axis=0), 2, axis=1)
C.save_rgba(sheet, out)
print("sheets ->", out, sheet.shape, flush=True)
