"""Meadow check: grass rising from ankle to knee to waist toward a meadow's middle, bushes,
and the hero standing in the tall grass (drawn between its back and front halves).

    blender -b --python tools/blender/voxel_meadow_preview.py -- <atlas.png> <sheets_dir> <out.png>
"""
import math
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

CELL = 128
argv = sys.argv[sys.argv.index("--") + 1:]
atlas = C.load_rgba(argv[0])
sheets, out = argv[1], argv[2]


def cell(cx, cy):
    return atlas[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL]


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


N = 9
W, H = N * 128 + 256, N * 64 + 520
canvas = np.zeros((H, W, 4), dtype=np.float32)
canvas[..., 0:3] = (0.12, 0.11, 0.09)
canvas[..., 3] = 1.0
OX, OY = W // 2, 380


def iso(i, j):
    return OX + (i - j) * 64, OY + (i + j) * 32


def paste(img, x, y):
    h, w = img.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    src = img[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[..., 3:4]
    canvas[y0:y1, x0:x1, 0:3] = src[..., 0:3] * a + canvas[y0:y1, x0:x1, 0:3] * (1.0 - a)


def at_ground(img, i, j):
    sx, sy = iso(i, j)
    paste(img, sx - img.shape[1] // 2, sy - (img.shape[0] - 32))


grass_tiles = [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1)]
for i in range(N):
    for j in range(N):
        at_ground(cell(*grass_tiles[(i * 3 + j * 5) % 6]), i, j)
# Sprites as (depth, kind, i, j, image): back grass just before, front grass just after.
draw = []
mid = (5.0, 4.0)
for i in range(N):
    for j in range(N):
        d = math.hypot(i - mid[0], j - mid[1])
        v = (i * 7 + j * 3) % 2
        bands = [(1.7, 7), (2.5, 15), (3.2, 3), (3.9, 11)]  # waist, thigh, knee, shin: first back cell column
        col = next((c for lim, c in bands if d < lim), None)
        if col is not None:
            draw.append((i + j - 0.2, cell(col + v * 2, 9), i, j))
            draw.append((i + j + 0.2, cell(col + 1 + v * 2, 9), i, j))
        else:
            draw.append((i + j - 0.2, cell((i + j) % 3, 9), i, j))
draw.append((1 + 7, cell(8, 12), 1, 7))
draw.append((7 + 1, cell(0, 12), 7, 1))
draw.append((1 + 2, cell(1, 12), 1, 2))
hi, hj = 5, 4
draw.append((hi + hj, "hero", hi, hj))
for depth, img, i, j in sorted(draw, key=lambda d: d[0]):
    if isinstance(img, str):
        sx, sy = iso(i, j)
        paste(hero(), sx - 128, sy - 196)
    else:
        at_ground(img, i, j)
C.save_rgba(canvas, out)
print("meadow ->", out, flush=True)
