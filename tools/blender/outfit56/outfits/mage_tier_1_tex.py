"""Sheets of the female mage_tier_1 outfit: worn blue linen, the robe's own sheet (dirt rising from the hem), embroidered borders of made-up angular marks and an
interlaced wave, plain linens, leathers, plaited leather, bone, flask colours.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/mage_tier_1_tex.py -- "<FOLDER>/source/tex" [sheet ...]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as K
from texkit import fbm, lerp, noise, normal_map, ramp, sstep

A = sys.argv[sys.argv.index("--") + 1:]; D = A[0]; ONLY = A[1:]; os.makedirs(D, exist_ok=True)
PAL = {k: np.array(v, float) for k, v in json.load(open(os.path.join(os.path.dirname(D.rstrip("/\\")), "palette.json"), encoding="utf-8")).items()}
want = lambda n: not ONLY or n in ONLY


def threads(h, w, p, seed):
    """plain weave with slubs: height 0..1 and slub noise"""
    y, x = np.mgrid[0:h, 0:w]; a = np.sin(x * np.pi / p) ** 2; b = np.sin(y * np.pi / p) ** 2; o = (x // p + y // p) % 2
    return np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)), noise(h, w, 0.9, seed, 46) * (o == 0) + noise(h, w, 46, seed + 1, 0.9) * (o > 0)


def cloth(name, col, n=1024, p=8, seed=0, wash=0.10, dirt=0.0, contrast=0.42):
    th, sl = threads(n, n, p, seed); big = fbm(n, n, n / 9, seed + 2, 4); t = contrast * (th - 0.55) + 0.09 * sl + wash * big; c = np.asarray(col)[None, None] * (1 + t)[..., None]
    if dirt:
        c = lerp(c, PAL["DIRT"][None, None] * (1 + 0.6 * t)[..., None], dirt * sstep(0.5, 2.2, fbm(n, n, n / 14, seed + 5, 4)))
    K.write(D, name, c, normal_map(th + 0.15 * sl, 1.3), 0.7 + 0.3 * th, np.full((n, n), 0.90), np.zeros((n, n)))


def robe():
    """u 0 = edge of her left front, round the back, 1 = edge of her right front; v 0 = hem .. 1 = waist (about 1.9 x 0.95 m)"""
    h, w = 2048, 4096; th, sl = threads(h, w, 6, 40); V = (np.arange(h)[:, None] + 0.5) / h; big = fbm(h, w, 170, 42, 4); mid = fbm(h, w, 55, 45, 4); st = noise(h, w, 150, 47, 14)
    t = 0.36 * (th - 0.55) + 0.08 * sl + 0.07 * big + 0.022 * st; c = lerp(PAL["MAIN"], PAL["FADED"], np.clip(0.30 + 0.17 * big + 0.045 * st, 0, 1)) * (1 + t)[..., None]
    k = 0.80 * sstep(0.40, 0.0, V + 0.055 * big + 0.020 * mid) ** 1.35 + 0.16 * sstep(1.0, 2.4, mid) * sstep(0.95, 0.35, V)
    c = lerp(c, PAL["DIRT"] * (1 + 0.8 * t)[..., None], np.clip(k, 0, 0.82)); K.write(D, "robe", c, normal_map(th + 0.15 * sl, 1.2), 0.7 + 0.3 * th, np.full((h, w), 0.92), np.zeros((h, w)))


def _arc(x, y, r, a0=0.0, a1=360.0):
    q = np.radians(np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 6)))); return np.column_stack([x + r * np.cos(q), y + r * np.sin(q)])


SIGNS = 12


def sign(s, x, y, a, th, k):
    """one of twelve invented signs, a high, strokes th half wide: rings, crescents, stems, bars and dots, no letters of any real script"""
    L = lambda *p: s.add(np.array(p, float) * a + [x, y], th); O = lambda cx, cy, r, a0=0.0, a1=360.0: s.add(_arc(x + cx * a, y + cy * a, r * a, a0, a1), th); dot = lambda cx, cy: s.add(_arc(x + cx * a, y + cy * a, 0.035 * a), th); k = k % SIGNS
    if k == 0:                                                      # ring on a stem with a hooked foot
        O(0, 0.29, 0.20); L((0, 0.09), (0, -0.30)); O(0.13, -0.33, 0.13, 180, 330); L((-0.24, -0.20), (-0.10, -0.04)); dot(0, 0.29)
    elif k == 1:                                                    # crescent holding a dot
        O(0, 0.12, 0.34, 40, 320); dot(0.06, 0.12); L((-0.10, -0.23), (-0.10, -0.50), (0.20, -0.50))
    elif k == 2:                                                    # peak with a dot under it, on two bars
        L((-0.30, -0.12), (0, 0.48), (0.30, -0.12), (-0.30, -0.12)); dot(0, 0.06); L((-0.20, -0.31), (0.20, -0.31)); L((-0.10, -0.48), (0.10, -0.48))
    elif k == 3:                                                    # two arcs back to back on one line
        O(-0.36, 0, 0.26, -75, 75); O(0.36, 0, 0.26, 105, 255); L((0, 0.50), (0, 0.16)); L((0, -0.16), (0, -0.50)); dot(0, 0)
    elif k == 4:                                                    # lozenge between dots
        L((0, 0.32), (0.26, 0), (0, -0.32), (-0.26, 0), (0, 0.32)); dot(0, 0.48); dot(0, -0.48); L((-0.11, 0), (0.11, 0))
    elif k == 5:                                                    # two open peaks over a ring
        L((-0.28, 0.14), (0, 0.48), (0.28, 0.14)); L((-0.20, -0.08), (0, 0.16), (0.20, -0.08)); O(0, -0.30, 0.18); dot(0, -0.30)
    elif k == 6:                                                    # curl
        q = np.linspace(0, 1, 60); g = np.radians(90 + 620 * q); r = 0.34 * (1 - 0.82 * q); s.add(np.column_stack([x + a * r * np.cos(g), y + a * (0.10 + r * np.sin(g))]), th); L((-0.24, -0.42), (0.24, -0.42))
    elif k == 7:                                                    # cup with a dot over a foot
        O(0, 0.30, 0.30, 180, 360); dot(0, 0.30); L((0, 0.0), (0, -0.46)); L((-0.22, -0.46), (0.22, -0.46)); L((-0.14, -0.22), (0.14, -0.22))
    elif k == 8:                                                    # halved ring with its two dots
        O(0, 0, 0.32); L((0, 0.50), (0, -0.50)); dot(-0.15, 0); dot(0.15, 0)
    elif k == 9:                                                    # wave under a small ring
        q = np.linspace(-0.32, 0.32, 40); O(0, 0.30, 0.15); s.add(np.column_stack([x + a * q, y + a * (-0.06 + 0.09 * np.sin(q * 2 * np.pi / 0.32))]), th); s.add(np.column_stack([x + a * q, y + a * (-0.34 + 0.09 * np.sin(q * 2 * np.pi / 0.32))]), th)
    elif k == 10:                                                   # hourglass with a bar
        L((-0.26, 0.46), (0.26, 0.46), (-0.26, -0.46), (0.26, -0.46), (-0.26, 0.46)); dot(-0.26, 0); dot(0.26, 0)
    else:                                                           # three rays rising from a half ring
        O(0, -0.30, 0.26, 0, 180); L((0, 0.06), (0, 0.50)); L((-0.18, 0.02), (-0.32, 0.34)); L((0.18, 0.02), (0.32, 0.34)); L((-0.34, -0.46), (0.34, -0.46))


def runes():
    """four bands, 1 u = 8 band widths: signs (hem, cuffs, hood edge, hanging bands), zigzag with ticks (tunic), interlaced wave (cowl), plain with edge lines"""
    N = 2048; h = N // 4; C, H, R = np.zeros((N, 2 * N, 3)), np.zeros((N, 2 * N)), np.zeros((N, 2 * N)); w = 2 * N; y, x = np.mgrid[0:h, 0:w]
    for i in range(4):
        th, sl = threads(h, w, 8, 60 + i); big = fbm(h, w, 60, 70 + i, 3); s = K.Strokes(); c = h / 2; g = PAL["BAND"] * (1 + 0.40 * (th - 0.55) + 0.09 * sl + 0.10 * big)[..., None]
        for e in (54, h - 54):
            s.add(np.column_stack([np.linspace(-9, w + 9, 200), e + 2.5 * np.sin(np.linspace(0, 40 * np.pi, 200))]), 8.0 if i else 11.0)
        if i == 0:
            order = (0, 4, 2, 8, 6, 3, 11, 1, 5, 9, 7, 10)
            for k in range(12):
                q = (k + 0.5) * w / 12; sign(s, q, c, 268, 13.0, order[k]); s.add(_arc(q + w / 24, c, 9), 9.0)
        elif i == 1:
            z = np.arange(29) * w / 28; s.add(np.column_stack([z, c + 92 * (np.arange(29) % 2 * 2 - 1)]), 11.0)
            for k in range(28):
                q = (k + 0.5) * w / 28; u = 1 if k % 2 else -1
                if k % 3 != 1:
                    s.add([[q - 40, c + u * 40], [q + 26, c + u * 112]], 9.0)
        elif i == 2:
            z = np.linspace(0, w, 900)
            for d in (0, np.pi):
                s.add(np.column_stack([z, c + 98 * np.sin(2 * np.pi * 9 * z / w + d)]), 11.0)
            for k in range(18):
                s.add([[(k + 0.5) * w / 18 - 34, c], [(k + 0.5) * w / 18 + 34, c]], 7.5)
        m, z = s.raster(h, w); m = m * np.clip((0.96 if i == 0 else 0.92) - (0.20 if i == 0 else 0.35) * sstep(0.8, 2.0, fbm(h, w, 40, 80 + i, 3)), 0, 1); q = np.arange(i * h, i * h + h)
        t = ramp(PAL["THREAD"] * 0.45, PAL["THREAD"], np.minimum(PAL["THREAD"] * 1.4, 1), (z - 0.5) * 1.5); edge = np.maximum(sstep(40, 0, y), sstep(h - 40, h, y)); g = lerp(g, PAL["DIRT"], 0.35 * edge + 0.10 * sstep(0.6, 2, big))
        C[q] = lerp(g, t, m); H[q] = 0.5 * th * (1 - m) + 1.6 * z * m; R[q] = 0.92 - 0.10 * m
    K.write(D, "runes", C, normal_map(H, 1.3), np.ones((N, w)), R, np.zeros((N, w)))


def hemrunes():
    """the signs' band once more for the robe's hem, with the hem's dirt"""
    h, w = 512, 4096; th, sl = threads(h, w, 8, 60); big = fbm(h, w, 60, 70, 3); wide = fbm(h, w, 170, 42, 4); s = K.Strokes(); c = h / 2; order = (0, 4, 2, 8, 6, 3, 11, 1, 5, 9, 7, 10); y = np.arange(h)[:, None] / h
    for e in (54, h - 54):
        s.add(np.column_stack([np.linspace(-9, w + 9, 200), e + 2.5 * np.sin(np.linspace(0, 40 * np.pi, 200))]), 11.0)
    for k in range(12):
        q = (k + 0.5) * w / 12; sign(s, q, c, 268, 13.0, order[k]); s.add(_arc(q + w / 24, c, 9), 9.0)
    m, z = s.raster(h, w); d = np.clip(0.62 - 0.14 * y - 0.08 * wide, 0, 0.8); m = m * 0.96; g = lerp(PAL["BAND"], PAL["DIRT"], d) * (1 + 0.40 * (th - 0.55) + 0.09 * sl + 0.08 * big)[..., None]; t = lerp(ramp(PAL["THREAD"] * 0.45, PAL["THREAD"], np.minimum(PAL["THREAD"] * 1.4, 1), (z - 0.5) * 1.5), PAL["DIRT"], 0.25 * d)
    K.write(D, "hemrunes", lerp(g, t, m), normal_map(0.5 * th * (1 - m) + 1.6 * z * m, 1.3), np.ones((h, w)), 0.92 - 0.10 * m, np.zeros((h, w)))


PAN = dict(z0=0.25, z1=1.15, w=0.200)                               # the front panel's sheet covers this height and width (m); the outfit script lays it 1 : 1
PHW = lambda z: np.interp(z, [0.29, 1.15], [0.090, 0.072])          # half its width at height z; its lower edge runs from 0.292 at the sides to a point at 0.256


def panel():
    """the front panel: a column of signs between corded edges"""
    ppm = 4096 / (PAN["z1"] - PAN["z0"]); h = 4096; w = int(round(PAN["w"] * ppm / 8)) * 8; th, sl = threads(h, w, 8, 140); big = fbm(h, w, 120, 142, 4); mid = fbm(h, w, 40, 143, 3); Y = (np.arange(h)[:, None] + 0.5) / h
    s = K.Strokes(); X = lambda x: w / 2 + x * ppm; Zp = lambda z: (z - PAN["z0"]) * ppm; mm = ppm / 1000
    for d, k in ((0.0095, 1.5), (0.0165, 0.9)):
        z = np.linspace(0.292, 1.15, 60); L = np.column_stack([PHW(z) - d, np.maximum(z, 0.292 + d * 1.15)]); q = np.vstack([L[::-1], [[0, 0.256 + d * 1.15]], L * [-1, 1]]); s.add(np.column_stack([X(q[:, 0]), Zp(q[:, 1])]), k * mm * 1.6)
    zs = np.arange(1.035, 0.37, -0.108)
    for i, z in enumerate(zs):
        sign(s, X(0), Zp(z), 0.074 * ppm, 2.5 * mm, (8, 2, 4, 11, 0, 1, 5)[i % 7])
        if i:
            c = z + 0.054; s.add(np.column_stack([X(np.array([0, 0.007, 0, -0.007, 0])), Zp(c + np.array([0.007, 0, -0.007, 0, 0.007]))]), 1.5 * mm); [s.add(np.column_stack([X(np.array([0.016, 0.046]) * g), Zp(np.array([c, c]))]), 1.1 * mm) for g in (1, -1)]
    c = 0.345; s.add(np.column_stack([X(np.array([-0.030, 0, 0.030])), Zp(np.array([c - 0.008, c - 0.030, c - 0.008]))]), 1.6 * mm)
    m, z = s.raster(h, w); m = m * np.clip(0.96 - 0.20 * sstep(0.9, 2.2, mid), 0, 1); g = lerp(PAL["MAIN"], PAL["DIRT"], np.clip(0.62 * sstep(0.34, 0.0, Y + 0.03 * big + 0.015 * mid) ** 1.3, 0, 0.62)) * (1 + 0.36 * (th - 0.55) + 0.08 * sl + 0.07 * big)[..., None]
    t = ramp(PAL["THREAD"] * 0.45, PAL["THREAD"], np.minimum(PAL["THREAD"] * 1.4, 1), (z - 0.5) * 1.5); K.write(D, "panel", lerp(g, t, m), normal_map(0.5 * th * (1 - m) + 1.6 * z * m, 1.3), np.ones((h, w)), 0.92 - 0.10 * m, np.zeros((h, w)))


def flat(name, col, rough, n=256, amp=0.10, seed=5):
    b = fbm(n, n, 30, seed, 3); K.write(D, name, np.asarray(col) * (1 + amp * b)[..., None], normal_map(0.2 * b, 0.8), np.ones((n, n)), np.full((n, n), rough), np.zeros((n, n)))


_write = K.write


def leatherish(d, name, col, nrm, occ, rough, metal):               # the shared hides shine too much; plaited leather is no metal
    if name != "ltrim":
        m = col.mean((0, 1)); col = m + 0.55 * (col - m)
    _write(d, name, col, nrm, occ, np.clip(rough + 0.18, 0.62, 0.95), 0 * metal)


for n, a in {"blue": dict(col=lerp(PAL["MAIN"], PAL["FADED"], np.array(0.30)), n=2048, p=6, seed=10, wash=0.055, dirt=0.22), "fray": dict(col=lerp(PAL["MAIN"], PAL["DIRT"], np.array(0.45)), seed=12), "linen": dict(col=PAL["LINEN"], seed=20, dirt=0.25), "wrapc": dict(col=PAL["WRAP"], seed=22, dirt=0.3),
             "handc": dict(col=PAL["HANDC"], seed=24), "trous": dict(col=PAL["TROUS"], seed=26), "sashc": dict(col=PAL["SASH"], seed=28), "canvas": dict(col=PAL["CANVAS"], p=4, seed=30, dirt=0.3), "sackc": dict(col=PAL["SACK"], seed=32, dirt=0.3)}.items():
    if want(n):
        cloth(n, **a)
if want("robe"):
    robe()
if want("runes"):
    runes()
if want("hemrunes"):
    hemrunes()
if want("panel"):
    panel()
K.PAPER = PAL["PAPER"]
if want("paper"):
    K.paper(D)
for n, r in (("g_green", 0.12), ("g_wine", 0.12), ("g_clear", 0.10), ("cork", 0.9)):
    if want(n):
        flat(n, PAL[n.upper()], r)
K.BURG = PAL["CORD"]; K.BURG_HI = PAL["CORD"] * 1.5; K.BURG_LO = PAL["CORD"] * 0.42; K.LEATHER = PAL["STRAP"]
K.GOLD, K.GOLD_HI, K.GOLD_LO = PAL["METAL"], PAL["METAL"] * 1.45, PAL["METAL"] * 0.3
if want("trim"):
    K.trim_sheet(D)
K.write = leatherish; K.GOLD, K.GOLD_HI, K.GOLD_LO = PAL["BRAID"], PAL["BRAID"] * 1.45, PAL["BRAID"] * 0.32
if want("ltrim"):
    K.trim_sheet(D, "ltrim")
for n, k, s in (("bootl", "BOOT", 210), ("leather", "LEATHER", 220), ("leather2", "CUFF", 230)):
    if want(n):
        K._leather(D, n, PAL[k], s, 0.13)
print("TEX PASS")
