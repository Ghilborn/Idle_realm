"""A small iso scene from the 2x voxel terrain atlas with the voxel hero standing in it,
to check every model's size against the hero.

    blender -b --python tools/blender/voxel_scene_preview.py -- <atlas.png> <sheets_dir> <out.png>
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

K = 2
CELL = 64 * K
argv = sys.argv[sys.argv.index("--") + 1:]
atlas = C.load_rgba(argv[0])
sheets = argv[1]
out = argv[2]


def cell(cx, cy, w=1, h=1):
    return atlas[cy * CELL:(cy + h) * CELL, cx * CELL:(cx + w) * CELL]


def hero():
    f = 256
    img = None
    for name in ("clothes", "male_head1", "longsword"):
        layer = C.load_rgba(os.path.join(sheets, f"{name}.png"))[5 * f:6 * f, 0:f]
        if img is None:
            img = layer.copy()
        else:
            a = layer[..., 3:4]
            img[..., 0:3] = layer[..., 0:3] * a + img[..., 0:3] * (1.0 - a)
            img[..., 3:4] = a + img[..., 3:4] * (1.0 - a)
    return img


N = 8
W, H = N * 128 + 256, N * 64 + 700
canvas = np.zeros((H, W, 4), dtype=np.float32)
canvas[..., 0:3] = (0.12, 0.11, 0.09)
canvas[..., 3] = 1.0
OX, OY = W // 2, 560


def iso(i, j):
    return OX + (i - j) * 64, OY + (i + j) * 32


def paste(img, x, y):
    h, w = img.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    src = img[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[..., 3:4]
    canvas[y0:y1, x0:x1, 0:3] = src[..., 0:3] * a + canvas[y0:y1, x0:x1, 0:3] * (1.0 - a)


grass = [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1)]
road = [(14, 8), (15, 8)]
for i in range(N):
    for j in range(N):
        cx, cy = road[(i + j) % 2] if j == 4 else grass[(i * 3 + j * 5) % len(grass)]
        sx, sy = iso(i, j)
        paste(cell(cx, cy), sx - CELL // 2, sy - (CELL - 32))
# Objects, sorted back to front: (i, j, (cell x, y, w, h)) or the hero.
objs = [
    (1, 1, (10, 0, 2, 3)), (0, 3, (12, 0, 2, 3)), (1, 6, (14, 0, 2, 4)), (5, 1, (12, 4, 4, 4)),
    (6, 6, (18, 0, 2, 4)), (3, 2, (0, 5, 1, 1)), (2, 6, (8, 12, 1, 1)), (6, 3, (1, 12, 1, 1)),
    (4, 6, (4, 12, 1, 1)), (7, 2, (6, 12, 1, 1)), (3, 4, "hero"),
]
for i, j, what in sorted(objs, key=lambda o: o[0] + o[1]):
    sx, sy = iso(i, j)
    if what == "hero":
        paste(hero(), sx - 128, sy - 196)
    else:
        cx, cy, w, h = what
        img = cell(cx, cy, w, h)
        paste(img, sx - img.shape[1] // 2, sy - (img.shape[0] - 32))
C.save_rgba(canvas, out)
print("scene ->", out, flush=True)
