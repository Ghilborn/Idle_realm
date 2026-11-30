"""v4_scene.png: one 720x1280 phone frame composed from the ground_v4.py cells at in-game scale (128 px cells drawn at 64),
in-game variants (x mod P, y mod P), painter's order. Meadow of short/base grass with flower cells, a long-grass patch
fading into short (edge masks), a dirt path, a 4x6 wheat field, a sand shore and a lake (lakebed + flat blue stand-in).

    blender -b --python tools/blender/ground_v4_scene.py -- <v4_dir> <out.png> --art-scale=2.0
"""
import math
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

v4, out = sys.argv[sys.argv.index("--") + 1:][:2]
PER = {"grass": 3, "short": 3, "flower": 3, "long": 2, "dirt": 3, "sand": 3, "lakebed": 3, "field": 2}
_c = {}


def tile(kind, x, y, mask=0):
    P = PER[kind]
    n = f"v4_{kind}_{x % P}_{y % P}" + (f"_m{mask}" if kind == "long" else "") + ".png"
    if n not in _c:
        _c[n] = C.downsample(C.load_rgba(os.path.join(v4, n)), 2)
    return _c[n]


W, H = 720, 1280
canvas = np.zeros((H, W, 4), np.float32)
canvas[..., :3] = (0.10, 0.16, 0.08)
canvas[..., 3] = 1.0


def paste(img, cx, cy, ax=32, ay=48):
    sx, sy = int(cx - ax), int(cy - ay)
    h, w = img.shape[:2]
    y0, x0, y1, x1 = max(0, sy), max(0, sx), min(H, sy + h), min(W, sx + w)
    if y0 >= y1 or x0 >= x1:
        return
    a = img[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
    reg = canvas[y0:y1, x0:x1]
    reg[..., :3] = a[..., :3] * a[..., 3:4] + reg[..., :3] * (1 - a[..., 3:4])


def hash01(x, y, s=0):
    return ((x * 73856093) ^ (y * 19349663) ^ (s * 83492791)) % 1000 / 1000.0


N = 60
CX = CY = 30  # the frame centre cell
FIELD = (lambda x, y: 17 <= x < 23 and 31 <= y < 35)
LONG = (lambda x, y: 28 <= x < 33 and 22 <= y < 27)


def ab(x, y):
    return x + y - 2 * CX, x - y


def lake_r(x, y):
    a, b = ab(x, y)
    return math.hypot(a / 6.0, (b - 28) / 9.0)


def path_dist(x, y):
    a, b = ab(x, y)
    return abs(a - (5.0 * math.sin(b / 10.0 + 0.5) + 2.0))


cells = sorted(((x - y), (x + y), x, y) for x in range(N) for y in range(N))
for b, _, x, y in cells:
    a = x + y - 2 * CX
    cx, cy = 360 + a * 32, 640 + b * 16
    if not (-70 < cx < W + 70 and -70 < cy < H + 120):
        continue
    r = lake_r(x, y)
    under = tile("grass", x, y)
    if r < 1.0:
        t = tile("lakebed", x, y).copy()
        al = (0.40 + 0.35 * (1.0 - r)) * t[..., 3:4]
        blue = np.array([0.10, 0.34, 0.56])
        t[..., :3] = t[..., :3] * (1 - al) + blue * al
        paste(t, cx, cy)
        continue
    if r < 1.45:
        paste(tile("sand", x, y), cx, cy)
        continue
    if FIELD(x, y):
        paste(tile("dirt", x, y), cx, cy)
        paste(tile("field", x, y), cx, cy)
        continue
    if path_dist(x, y) < 1.25 and b < 22:
        paste(tile("dirt", x, y), cx, cy)
        continue
    paste(under, cx, cy)
    if LONG(x, y):
        m = (1 if not LONG(x - 1, y) else 0) | (2 if not LONG(x + 1, y) else 0) | (4 if not LONG(x, y - 1) else 0) | (8 if not LONG(x, y + 1) else 0)
        paste(tile("long", x, y, m), cx, cy)
        continue
    n = math.sin(x * 0.5) + math.sin(y * 0.45 + 1.0) + math.sin((x + y) * 0.3)
    if True:  # short carpet everywhere (the bare base is much darker)
        paste(tile("flower" if hash01(x, y) < 0.16 else "short", x, y), cx, cy)

# the hero for scale: SE frame of the base layer
try:
    sheet = C.load_rgba(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered", "layers", "hero_m_base.png"))
    f = sheet.shape[1] // 32
    fr = sheet[5 * f:6 * f, 0:f]
    fr = C.downsample(fr, max(1, f // 128)) if f > 128 else fr
    paste(fr, 360 + 6 * 32 + 32, 640 + 4 * 16, ax=fr.shape[1] // 2, ay=int(fr.shape[0] * 98 / 128))
except Exception as e:  # noqa: BLE001
    print("no hero:", e)
C.save_rgba(canvas, out)
print("scene ->", out, flush=True)
