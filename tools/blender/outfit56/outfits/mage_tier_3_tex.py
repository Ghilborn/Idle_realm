"""Sheets of the female mage_tier_3 outfit: heavy plum, indigo and violet wool, the robe's and under-skirt's own sheets (dirt at the hem), embroidered cape, shoulder
collar and tabard (one drawing each, invented circles, stars and moons), borders, tooled girdle and bracer leather, engraved aged brass, small fittings.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/mage_tier_3_tex.py -- "<FOLDER>/source/tex" [sheet ...]
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as K
from texkit import Strokes, fbm, leaf, lerp, noise, normal_map, ramp, ring, spiral, sstep, star

A = sys.argv[sys.argv.index("--") + 1:]; D = A[0]; ONLY = A[1:]; os.makedirs(D, exist_ok=True)
PAL = {k: np.array(v, float) for k, v in json.load(open(os.path.join(os.path.dirname(D.rstrip("/\\")), "palette.json"), encoding="utf-8")).items()}
want = lambda n: not ONLY or n in ONLY
PLUM, INDIGO, THREAD = PAL["MAIN"], PAL["SECOND"], PAL["THREAD"]


# ================================================================ cloth
def nap(h, w, seed):
    """felted heavy wool: tone -1..1 and height"""
    big = fbm(h, w, 110, seed, 3); mid = fbm(h, w, 26, seed + 9, 3); f = noise(h, w, 0.8, seed + 4, 5) + noise(h, w, 5, seed + 5, 0.8); streak = noise(h, w, 60, seed + 6, 5)
    return 0.08 * big + 0.065 * mid + 0.055 * f + 0.022 * streak, 0.10 * f + 0.10 * mid


def cloth(name, ground, h, w, seed, draw=None, scale=1.0, thread=THREAD, binding=None):
    """ground: one colour or an h x w x 3 picture; draw(st) adds gold thread"""
    t, H = nap(h, w, seed); g = np.broadcast_to(np.asarray(ground, float), (h, w, 3)); col = ramp(g * 0.50, g, np.minimum(g * 1.55 + 0.02, 1), t * 1.6); m = np.zeros((h, w)); z = m
    if draw:
        s = Strokes(); draw(s); m, z = s.raster(h, w); col = lerp(col * (1 - 0.40 * np.clip(gaussian_filter(m, 4) - m, 0, 1))[..., None], ramp(thread * 0.34, thread, np.minimum(thread * 1.5, 1), (z - 0.55) * 1.6 + 0.12 * noise(h, w, 9, seed + 20)), m)
    K.write(D, name, np.clip(col, 0, 1), normal_map(H * (1 - m) + 1.5 * z * m, 1.3), np.ones((h, w)), np.clip(0.90 - 0.36 * m, 0.4, 1), 0.40 * m)


def dirt(g, k):
    return lerp(g, PAL["DIRT"] * (0.9 + 0 * g), np.clip(k, 0, 1))


# ================================================================ drawing (all in pixels; s = pixels per metre / 1000)
def line(st, pts, th):
    st.add(np.asarray(pts, float), th)


def arc(st, x, y, r, a0, a1, th):
    a = np.radians(np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 4)))); st.add(np.column_stack([x + r * np.cos(a), y + r * np.sin(a)]), th)


def twinkle(st, x, y, r, th):
    for a in (0, 90):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); st.add([[x - c * r, y - s * r], [x, y], [x + c * r, y + s * r]], [0.4 * th, 1.1 * th, 0.4 * th])
    for a in (45, 135):
        c, s = np.cos(np.radians(a)) * 0.45, np.sin(np.radians(a)) * 0.45; st.add([[x - c * r, y - s * r], [x + c * r, y + s * r]], 0.6 * th)


def moon(st, x, y, r, rot, th):
    a = np.radians(np.linspace(-125, 125, 40) + rot); b = np.radians(np.linspace(-100, 100, 40) + rot); q = np.radians(rot)
    st.add(np.column_stack([x + r * np.cos(a), y + r * np.sin(a)]), th); c = np.array([x, y]) - 0.42 * r * np.array([np.cos(q), np.sin(q)]); e0, e1 = np.array([x + r * np.cos(a[0]), y + r * np.sin(a[0])]), np.array([x + r * np.cos(a[-1]), y + r * np.sin(a[-1])])
    m = np.column_stack([c[0] + 0.90 * r * np.cos(b), c[1] + 0.90 * r * np.sin(b)]); st.add(np.vstack([e0, m[4:-4], e1]), 0.8 * th)


def diamond(st, x, y, w, h, th):
    st.add([[x - w, y], [x, y + h], [x + w, y], [x, y - h], [x - w, y]], th)


def mirror(f, st, x):
    """draw f(st2) and its mirror image about the column x"""
    q = Strokes(); f(q)
    for p, w in zip(q.p, q.w):
        for P in (p, np.column_stack([2 * x - p[:, 0], p[:, 1]])):
            st.add(P, w)


def wheel(st, x, y, R, th, spokes=8, inner=0.42, ticks=24):
    """the great circle: double rim, inner ring, a four-pointed star between them, ticks round the rim"""
    ring(st, x, y, R, th); ring(st, x, y, R * 0.80, th * 0.85); ring(st, x, y, R * inner, th); ring(st, x, y, R * inner * 0.80, th * 0.7)
    for k in range(ticks):
        a = 2 * np.pi * k / ticks; c, s = np.cos(a), np.sin(a)
        if k % (ticks // spokes):
            line(st, [[x + c * R * 0.85, y + s * R * 0.85], [x + c * R * 0.93, y + s * R * 0.93]], th * 0.7)
        else:
            ring(st, x + c * R * 0.90, y + s * R * 0.90, R * 0.055, th * 0.7)
    for k in range(4):
        a = np.pi / 2 * k; c, s = np.cos(a), np.sin(a); n = np.array([-s, c]); o = np.array([x, y]); tip = o + np.array([c, s]) * R * 0.80
        for g in (1, -1):
            t = np.linspace(0, 1, 14)[:, None]; b = o + np.array([np.cos(a + g * 0.42), np.sin(a + g * 0.42)]) * R * inner; st.add(b * (1 - t) + tip * t - n * g * (np.sin(np.pi * t) * R * 0.05), th * 0.85)


# ================================================================ cape: 0.95 m x 1.46 m
def cape():
    w, h = 2048, 3072; px = w / 0.95; py = h / 1.46; Y, X = np.mgrid[0:h, 0:w]; x = (X / w - 0.5) * 0.95; z = 0.14 + Y / h * 1.46; b = fbm(h, w, 150, 41, 3); c = fbm(h, w, 60, 47, 4)
    mid = np.exp(-(x / 0.13) ** 2) * sstep(0.60, 0.80, z + 0.03 * b) * sstep(1.20, 1.02, z + 0.03 * b); k = np.clip(0.75 * mid + 0.12 * b - 0.02, 0, 0.9)
    k = np.maximum(k, 0.35 * sstep(0.33, 0.40, np.abs(x)) * sstep(0.5, 0.9, z)); g = lerp(PLUM, INDIGO, k); d = sstep(0.50, 0.17, z + 0.055 * c + 0.05 * b + 0.18 * np.abs(x)) * (0.62 + 0.14 * np.clip(c, -1, 1)); g = dirt(g, d)

    def draw(st):
        T = 3.1; P = lambda a, q: np.array([(a / 0.95 + 0.5) * w, (q - 0.14) * py]); L = lambda pts, th=T: line(st, [P(*p) for p in pts], th); cx = w / 2
        # upper back: arcs coming from under the collar, two small rings, the great circle, moons beside it
        y = P(0, 1.235)[1]; R = 0.112 * px; wheel(st, cx, y, R, T * 1.05)
        a0 = P(0, 1.50); arc(st, a0[0], a0[1], 0.125 * px, 200, 340, T); diamond(st, cx, P(0, 1.372)[1], 0.008 * px, 0.026 * px, T)

        def side(q):
            Lq = lambda pts, th=T: line(q, [P(*p) for p in pts], th)
            Lq([(-0.150, 1.50), (-0.140, 1.44), (-0.120, 1.40)]); ring(q, *P(-0.112, 1.390), 0.013 * px, T); Lq([(-0.102, 1.381), (-0.075, 1.345)]); Lq([(-0.105, 1.402), (-0.050, 1.445)])
            Lq([(-0.160, 1.345), (-0.112, 1.300)]); Lq([(-0.160, 1.125), (-0.092, 1.168)]); moon(q, *P(-0.145, 1.235), 0.017 * px, 180, T); Lq([(-0.128, 1.235), (-0.112, 1.235)]); Lq([(-0.162, 1.235), (-0.185, 1.235)])
            for a, z_, r in ((-0.165, 1.285, 0.010), (-0.170, 1.185, 0.009), (-0.140, 1.095, 0.008)):
                twinkle(q, *P(a, z_), r * px, T)
            for a, z0, z1 in ((-0.082, 1.150, 1.045), (-0.050, 1.120, 0.985)):          # hanging lines with small signs
                Lq([(a, z0), (a, z1)], T * 0.85); diamond(q, *P(a, z1 - 0.010), 0.006 * px, 0.012 * px, T * 0.85); Lq([(a - 0.010, z1 + 0.035), (a + 0.010, z1 + 0.035)], T * 0.85)
                Lq([(a - 0.009, z1 - 0.030), (a + 0.009, z1 - 0.046), (a - 0.009, z1 - 0.046), (a + 0.009, z1 - 0.030)], T * 0.8)
            Lq([(-0.085, 1.100), (-0.045, 1.060), (-0.008, 1.030)], T * 0.85)
            # lower circle: horns, crescents and stars
            t = np.linspace(0, 1, 30); Lq(list(zip(-0.150 + 0.110 * t, 0.430 - 0.115 * np.sin(t * 2.6) * (1 - 0.35 * t))), T); Lq([(-0.150, 0.430), (-0.143, 0.452), (-0.122, 0.462)], T)
            moon(q, *P(-0.165, 0.440), 0.026 * px, 200, T); Lq([(-0.028, 0.640), (-0.062, 0.590), (-0.072, 0.545), (-0.050, 0.500)], T); Lq([(-0.095, 0.605), (-0.050, 0.565)], T * 0.85); Lq([(0, 0.655), (-0.022, 0.615), (-0.060, 0.585)], T)
            Lq([(-0.115, 0.330), (-0.070, 0.300), (-0.040, 0.258)], T)
            for a, z_, r in ((-0.095, 0.655, 0.010), (-0.045, 0.700, 0.011), (-0.120, 0.530, 0.009), (-0.178, 0.545, 0.012), (-0.092, 0.505, 0.008)):
                twinkle(q, *P(a, z_), r * px, T)
            # corner figures beside the border
            c0 = P(-0.300, 0.500); ring(q, c0[0], c0[1], 0.042 * px, T); arc(q, c0[0], c0[1], 0.031 * px, 40, 290, T); Lq([(-0.335, 0.455), (-0.255, 0.555)], T); v = np.linspace(0, 1, 24); Lq(list(zip(-0.330 - 0.012 * np.sin(np.pi * v) + 0.020 * v, 0.530 + 0.16 * v)), T); Lq(list(zip(-0.275 + 0.012 * np.sin(np.pi * v) - 0.035 * v, 0.536 + 0.154 * v)), T); Lq([(-0.309, 0.556), (-0.309, 0.640)], T * 0.8); twinkle(q, *P(-0.245, 0.625), 0.009 * px, T)
        mirror(side, st, cx)
        for z_, r in ((1.070, 0.024), (0.905, 0.019), (0.832, 0.015)):
            ring(st, cx, P(0, z_)[1], r * px, T)
        L([(0, 1.046), (0, 0.924)]); L([(0, 0.886), (0, 0.847)]); L([(0, 0.817), (0, 0.765)]); L([(-0.010, 0.780), (0.010, 0.780)]); diamond(st, cx, P(0, 0.985)[1], 0.007 * px, 0.016 * px, T)
        L([(0, 0.780 - 0.02), (0, 0.700)], T); L([(-0.011, 0.722), (0.011, 0.722)], T); ring(st, cx, P(0, 0.680)[1], 0.017 * px, T); L([(0, 0.663), (0, 0.300)], T); L([(-0.017, 0.684), (0.017, 0.684)], T * 0.8); diamond(st, cx, P(0, 0.605)[1], 0.011 * px, 0.022 * px, T)
        wheel(st, cx, P(0, 0.415)[1], 0.080 * px, T, inner=0.46, ticks=16); ring(st, cx, P(0, 0.290)[1], 0.013 * px, T)
        for a in range(-60, 61, 30):
            if a:
                q = np.radians(a - 90); c, s = np.cos(q), np.sin(q); L([(0.088 * c, 0.415 + 0.088 * s), (0.118 * c, 0.415 + 0.118 * s)], T * 0.85)
    cloth("cape", g, h, w, 40, draw)


# ================================================================ shoulder collar laid flat: 0.60 m square, front at the bottom
NECK = 0.055; COLW = 0.60


def collar():
    n = 2048; px = n / COLW

    def draw(st):
        T = 4.2; o = n / 2; P = lambda th, a: np.array([o + (NECK + a) * px * np.sin(np.radians(th)), o - (NECK + a) * px * np.cos(np.radians(th))]); L = lambda pts, t=T: line(st, [P(*p) for p in pts], t)
        for c in (0, 180):
            y = 0.105 if c == 0 else 0.120; p = P(c, y); ring(st, *p, 0.034 * px, T); ring(st, *p, 0.026 * px, T * 0.8); ring(st, *p, 0.011 * px, T); star(st, p[0], p[1], 0.019 * px, 4, T * 0.8, 0.35)
            L([(c, y - 0.055), (c, y - 0.034)]); L([(c, y - 0.026), (c, y + 0.026)], T * 0.8); diamond(st, *P(c, y - 0.060), 0.006 * px, 0.012 * px, T)
            for r in (0.052, 0.072):                               # rays and part circles above it, like the lines of a chart
                arc(st, *p, r * px, (15 if c == 0 else 195), (165 if c == 0 else 345), T * 0.85)
            for a in (22, 45, 68, 112, 135, 158):
                q = np.radians(a + c); st.add([p + np.array([np.cos(q), np.sin(q)]) * 0.040 * px, p + np.array([np.cos(q), np.sin(q)]) * 0.080 * px], T * 0.8)
            for s in (1, -1):
                twinkle(st, *P(c + s * 27, 0.088), 0.011 * px, T); twinkle(st, *P(c + s * 34, 0.045), 0.008 * px, T)
        for s in (1, -1):                                          # shoulder panels: a frame line and crossing curves
            for th in (52, 128):
                L([(s * th, 0.010), (s * (th + (4 if th < 90 else -4)), 0.09), (s * (th + (8 if th < 90 else -8)), 0.150)], T * 1.2)
            for a, b in ((66, 104), (114, 76)):
                L([(s * a, 0.045), (s * (a * 0.6 + b * 0.4), 0.085), (s * b, 0.145)]); L([(s * b, 0.045), (s * (0.35 * a + 0.65 * b), 0.105), (s * (b * 0.5 + a * 0.5), 0.150)], T * 0.85)
            for a in (74, 90, 106):
                twinkle(st, *P(s * a, 0.060 if a == 90 else 0.120), 0.009 * px, T)
            arc(st, *P(s * 90, 0.10), 0.022 * px, 0, 360, T)
    b = fbm(n, n, 120, 61, 3); cloth("collar", lerp(PLUM, INDIGO, np.clip(0.16 + 0.12 * b, 0, 0.5)), n, n, 60, draw)


# ================================================================ tabard: 0.1707 m x 1.00 m
def tabard():
    w, h = 512, 3000; px = 3000.0; Y = np.mgrid[0:h, 0:w][0] / h

    def draw(st):
        T = 4.4; x = w / 2; y = lambda z: (z - 0.19) * px; L = lambda q, pts, t=T: line(q, [(x + a * px, y(z)) for a, z in pts], t)

        def side(q):
            L(q, [(-0.050, 1.10), (-0.050, 0.545), (-0.056, 0.525), (-0.050, 0.505)]); L(q, [(-0.027, 0.800), (-0.027, 0.735)]); diamond(q, x - 0.027 * px, y(0.770), 0.004 * px, 0.009 * px, T); ring(q, x - 0.027 * px, y(0.808), 0.006 * px, T)
            t = np.linspace(0, 1, 40); L(q, list(zip(-0.050 - 0.012 * np.sin(np.pi * t) + 0.050 * t ** 2, 0.500 - 0.090 * t)), T); L(q, list(zip(-0.050 - 0.004 * np.sin(np.pi * t) + 0.047 * t ** 1.4, 0.480 - 0.130 * t)), T)
            L(q, [(0, 0.440), (-0.012, 0.405), (-0.022, 0.360), (-0.012, 0.310), (0, 0.262)], T); L(q, [(0, 0.415), (-0.030, 0.395), (-0.058, 0.392)], T)
            for a, z, r, k in ((-0.040, 0.350, 0.019, 1), (-0.026, 0.300, 0.015, -1)):
                q.add(spiral(x + a * px, y(z), r * px, 1.0, 1.7, k), T); ring(q, x + a * px, y(z), r * px, T)
            L(q, [(-0.048, 0.318), (-0.030, 0.272), (0, 0.232)], T); leaf(q, x - 0.012 * px, y(0.262), 2.4, 0.026 * px, T * 1.5)
        mirror(side, st, x); L(st, [(0, 1.10), (0, 0.700)]); L(st, [(0, 0.640), (0, 0.585)]); ring(st, x, y(0.770), 0.012 * px, T); L(st, [(-0.007, 0.812), (0.007, 0.812)])
        for z, a, b in ((0.672, 0.015, 0.040), (0.672, 0.006, 0.013), (0.540, 0.009, 0.030), (0.485, 0.012, 0.030)):
            diamond(st, x, y(z), a * px, b * px, T)
        L(st, [(0, 0.455), (0, 0.240)], T * 0.8); arc(st, x, y(0.985), 0.024 * px, 200, 340, T); twinkle(st, x, y(0.900), 0.011 * px, T)
    b = fbm(h, w, 90, 71, 3); g = lerp(PLUM * 1.04, INDIGO, np.clip(0.10 + 0.10 * b, 0, 0.4)); g = dirt(g, 0.35 * sstep(0.14, 0.0, Y + 0.02 * b)); cloth("tabard", g, h, w, 70, draw)


# ================================================================ robe and under-skirt: 0.75 m round x z 0.10 .. 1.18
def skirts():
    w, h = 1024, 1536; Y = 0.10 + 1.08 * np.mgrid[0:h, 0:w][0] / h; wrapx = lambda s, k: fbm(h, w, s, k, 3); b, c = wrapx(120, 81), fbm(h, w, 45, 85, 4)
    k = np.clip(0.75 * sstep(0.66, 0.36, Y + 0.05 * b) + 0.13 * np.clip(b, -1, 1.5), 0, 0.85); g = lerp(INDIGO, PLUM * 0.98, k); cloth("robe", dirt(g, 0.50 * sstep(0.36, 0.15, Y + 0.045 * c + 0.03 * b)), h, w, 80)
    g = lerp(INDIGO * 0.93, PLUM * 0.85, np.clip(0.45 + 0.2 * b, 0, 0.9)); t = sstep(0.42, 0.19, Y + 0.035 * c + 0.03 * b); g = lerp(g, PAL["BROWN"], t); g = g * (1 - 0.16 * sstep(0.19, 0.10, Y + 0.02 * c))[..., None]

    def draw(st):
        line(st, [(-4, 0.030 * h / 1.08), (w + 4, 0.030 * h / 1.08)], 2.0)
    cloth("under", g, h, w, 88, draw, thread=PAL["BROWN"] * 0.55)


# ================================================================ borders: 6 rows of 256 px, 2048 long (1 u = 8 widths)
def bord():
    N, h = 2048, 256; C, H, R, M = np.zeros((6 * h, N, 3)), np.zeros((6 * h, N)), np.zeros((6 * h, N)), np.zeros((6 * h, N)); c = h / 2; x = np.linspace(-20, N + 20, 1600)
    for i, base in enumerate((PLUM, INDIGO, lerp(PLUM, INDIGO, 0.25), lerp(PLUM, INDIGO, 0.35), PAL["STRAP"], PAL["BINDING"])):
        s = Strokes(); t, H0 = nap(h, N, 100 + i * 3); T = 6.0
        if i < 4:
            for y in (24, h - 24):
                s.add([[-8, y], [N + 8, y]], 5.0)
        if i in (0, 1):                                            # a waving stem crossed by a finer one, rings and curls in the bays
            P = N / 8; w1 = 2 * np.pi / P; s.add(np.column_stack([x, c + 58 * np.sin(w1 * x)]), T); s.add(np.column_stack([x, c - 40 * np.sin(w1 * x)]), T * 0.75)
            for k in range(-1, 9):
                for u, sg in ((0.25, 1), (0.75, -1)):
                    a = (k + u) * P; s.add(spiral(a, c + sg * 10, 27, np.pi / 2 * sg, 1.2, sg), [T * 0.9, T * 0.8, T * 0.5]); leaf(s, a + 38, c - sg * 52, 0.5 * sg, 34, T * 1.2); leaf(s, a - 38, c - sg * 52, np.pi - 0.5 * sg, 34, T * 1.2)
                ring(s, k * P, c + 62, 9, T * 0.7); ring(s, (k + 0.5) * P, c - 62, 9, T * 0.7)
        elif i == 2:                                               # the chest bands: a chain of crossed lines, rings and stars
            P = N / 6
            for k in range(-1, 7):
                a = k * P; s.add([[a, c - 70], [a + P / 2, c + 70], [a + P, c - 70]], T); s.add([[a, c + 70], [a + P / 2, c - 70], [a + P, c + 70]], T); ring(s, a + P / 4, c, 26, T); twinkle(s, a + P * 0.75, c, 44, T); ring(s, a + P / 2, c, 15, T * 0.8); s.add(spiral(a, c, 34, 0.6, 1.1, 1), T * 0.8)
        elif i == 3:                                               # middle band of the chest: tall leaves on a stem
            s.add([[-8, c], [N + 8, c]], T * 0.8); P = N / 6
            for k in range(-1, 7):
                a = k * P; diamond(s, a + P / 2, c, 60, 26, T)
                for g in (1, -1):
                    q = np.linspace(0, 1, 30); s.add(np.column_stack([a + 60 + 150 * q, c + g * (12 + 62 * np.sin(np.pi * q ** 0.8))]), T); s.add(spiral(a + 40, c + g * 50, 24, 0.0, 1.2, g), T * 0.8)
        elif i == 4:                                               # tooled strap
            for y in (22, h - 22):
                s.add([[-8, y], [N + 8, y]], 5.0)
            for k in range(-1, 13):
                a = k * N / 12; q = np.linspace(0, 1, 30); s.add(np.column_stack([a + q * N / 12, c + 46 * np.sin(2 * np.pi * q)]), T); s.add(spiral(a + N / 24, c, 30, 0.3, 1.0, 1), T * 0.8)
        y0 = i * h; Q = np.arange(y0, y0 + h); Y, X = np.mgrid[0:h, 0:N]
        if i == 5:                                                 # woven brown and bronze binding
            z = 0.5 + 0.5 * np.sin(2 * np.pi * (X + np.abs((Y % 64) - 32)) / 16); C[Q] = ramp(base * 0.5, base, base * 1.6, (z - 0.5) * 1.2 + t); H[Q] = 0.8 * z; R[Q] = 0.68; M[Q] = 0.12; continue
        m, z = s.raster(h, N); th = THREAD if i != 4 else THREAD * 0.62; edge = np.clip((18 - np.minimum(Y, h - 1 - Y)) / 6, 0, 1) * (i < 4); g = lerp(np.broadcast_to(base, (h, N, 3)), PAL["BINDING"], edge)
        C[Q] = lerp(ramp(g * 0.5, g, np.minimum(g * 1.55 + 0.02, 1), t * 1.5) * (1 - 0.40 * np.clip(gaussian_filter(m, 5) - m, 0, 1))[..., None], ramp(th * 0.34, th, np.minimum(th * 1.5, 1), (z - 0.55) * 1.6), m); H[Q] = H0 * (1 - m) + 1.5 * z * m; R[Q] = (0.88 if i != 4 else 0.62) - 0.34 * m; M[Q] = 0.40 * m
    K.write(D, "bord", np.clip(C, 0, 1), normal_map(H, 1.3), np.ones(R.shape), R, M)


# ================================================================ leather
def hide_ground(h, w, base, seed, cloud=0.10):
    g = fbm(h, w, 90, seed, 3); f = noise(h, w, 1.4, seed + 3) + 0.6 * noise(h, w, 3.0, seed + 4); return ramp(base * 0.5, base, np.minimum(base * 1.6, 1), cloud * g + 0.07 * f), 0.10 * f


def tooled(name, base, h, w, seed, draw, line_col, rough=0.62):
    col, H = hide_ground(h, w, base, seed); s = Strokes(); draw(s, w, h); m, z = s.raster(h, w); col = lerp(col * (1 - 0.55 * np.clip(gaussian_filter(m, 5) * 1.6 - m, 0, 1))[..., None], ramp(line_col * 0.4, line_col, np.minimum(line_col * 1.5, 1), (z - 0.6) * 1.5 + 0.10 * noise(h, w, 14, seed + 7)), m)
    K.write(D, name, np.clip(col, 0, 1), normal_map(H * (1 - m) + 1.7 * z * m, 1.4), np.ones((h, w)), np.clip(rough - 0.12 * m, 0.3, 1), 0.35 * m)


def girdle(st, w, h):
    """half the girdle, front middle at u = 0; mirrored in the model"""
    T = 5.5; c = h * 0.79                                             # the brass belt covers v 0.33 .. 0.62
    for y in (h * 0.655, h * 0.945, h * 0.05, h * 0.30):
        st.add([[-6, y], [w + 6, y]], T * 0.7)
    st.add([[0, h * 0.66], [30, c], [0, h * 0.93]], T); st.add([[0, h * 0.68], [78, c - 6], [50, h * 0.90], [110, h * 0.90]], T); st.add(spiral(120, c - 4, 40, 2.6, 1.3, -1), T); P = 200
    for k in range(9):
        a = 180 + k * P; q = np.linspace(0, 1, 40); s = 1 if k % 2 == 0 else -1; st.add(np.column_stack([a + P * q, c + s * 52 * np.sin(np.pi * q)]), T); st.add(np.column_stack([a + P * q, c - s * 34 * np.sin(np.pi * q)]), T * 0.8)
        st.add(spiral(a + P * 0.5, c + s * 6, 30, 0.5, 1.3, s), T * 0.9); leaf(st, a + 26, c + s * 40, 0.5 * s, 50, T * 1.4); leaf(st, a + P - 26, c - s * 44, np.pi + 0.5 * s, 44, T * 1.3); ring(st, a, c, 10, T * 0.8)
        st.add(np.column_stack([a - 180 + P * q, h * 0.175 + 34 * np.sin(2 * np.pi * q)]), T); st.add(spiral(a - 180 + P * 0.25, h * 0.165, 20, 0.5, 1.2, 1), T * 0.8); st.add(spiral(a - 180 + P * 0.75, h * 0.185, 20, 3.6, 1.2, 1), T * 0.8)


def bracer(st, w, h):
    """seamless: strapwork loops and knots"""
    T = 5.0; n = 4; S = w / n
    for i in range(-1, n + 1):
        for j in range(-1, n + 1):
            x, y = (i + 0.5) * S, (j + 0.5) * S; t = np.linspace(0, 2 * np.pi, 60)
            st.add(np.column_stack([x + S * 0.40 * np.sin(t), y + S * 0.40 * np.sin(2 * t)]), T); st.add(np.column_stack([x + S * 0.24 * np.sin(2 * t), y + S * 0.46 * np.sin(t)]), T * 0.8); ring(st, x + S / 2, y + S / 2, S * 0.09, T * 0.8)


# ================================================================ brass
def brass(name, h, w, seed, draw, wrap=False):
    s = Strokes(); draw(s, w, h); m, z = s.raster(h, w); g = PAL["GOLD"]; b = fbm(h, w, 60, seed, 4); f = noise(h, w, 1.0, seed + 5); H = 0.05 * f + 1.6 * z * m; low = np.clip(gaussian_filter(m, 7) * 1.5, 0, 1) * (1 - m)
    K.write(D, name, np.clip(ramp(g * 0.22, g, np.minimum(g * 1.65, 1), 0.02 + 0.10 * b + 0.05 * f + 0.55 * (z * m) - 0.95 * low), 0, 1), normal_map(H, 1.6), np.ones((h, w)), np.clip(0.44 + 0.05 * b + 0.25 * low, 0.3, 0.9), 0.85 - 0.35 * low)


def orn(st, w, h):
    """4 x 4 cells of 512 px (rows from the bottom)"""
    S = 512; T = 6.5; C = lambda i, j: (S * (i + 0.5), S * (j + 0.5)); r = 236
    x, y = C(0, 0)                                                 # great disc: flower in scrollwork
    for q, t in ((r, 9), (r * 0.86, 5), (r * 0.30, 6), (r * 0.20, 5)):
        ring(st, x, y, q, t)
    for k in range(8):
        a = 2 * np.pi * k / 8; e = np.array([np.cos(a), np.sin(a)]); n = np.array([-e[1], e[0]]); o = np.array([x, y])
        for g in (1, -1):
            t = np.linspace(0, 1, 24)[:, None]; st.add(o + e * r * (0.32 + 0.46 * t) + n * g * r * 0.12 * np.sin(np.pi * t), T)
        p = o + r * 0.66 * np.array([np.cos(a + np.pi / 8), np.sin(a + np.pi / 8)]); st.add(spiral(*p, r * 0.13, a + 2.0, 1.3, 1 if k % 2 else -1), T * 0.9)
    x, y = C(1, 0)                                                 # belt centre: eight-pointed star
    for a in range(8):
        q = 2 * np.pi * a / 8; L = r * (0.95 if a % 2 == 0 else 0.72)
        for g in (0.20, -0.20):
            st.add([[x + r * 0.28 * np.cos(q + g * 2), y + r * 0.28 * np.sin(q + g * 2)], [x + L * np.cos(q), y + L * np.sin(q)]], T)
        st.add(spiral(x + r * 0.62 * np.cos(q + 0.39), y + r * 0.62 * np.sin(q + 0.39), r * 0.11, q, 1.2, 1 if a % 2 else -1), T * 0.9)
    ring(st, x, y, r * 0.28, 8)
    x, y = C(2, 0)                                                 # diamond plate
    diamond(st, x, y, r * 0.80, r * 0.80, T); diamond(st, x, y, r * 0.30, r * 0.30, T); ring(st, x, y, r * 0.10, T)
    for a in (0, 90, 180, 270):
        q = np.radians(a); st.add(spiral(x + r * 0.46 * np.cos(q), y + r * 0.46 * np.sin(q), r * 0.13, q, 1.3), T); leaf(st, x, y, q + 0.785, r * 0.42, T * 1.6)
    x, y = C(3, 0)                                                 # spade-shaped strap tip
    for g in (1, -1):
        st.add(spiral(x + g * r * 0.40, y + r * 0.35, r * 0.28, np.pi / 2, 1.4, -g), T); st.add([[x, y - r * 0.85], [x + g * r * 0.30, y - r * 0.25], [x, y + r * 0.20]], T); st.add(spiral(x + g * r * 0.24, y - r * 0.12, r * 0.16, 0, 1.3, g), T)
    st.add([[x, y - r * 0.8], [x, y + r * 0.8]], T)
    for i, sp in ((0, 16), (1, 12)):                               # two medals with rays
        x, y = C(i, 1); ring(st, x, y, r, 9); ring(st, x, y, r * 0.84, 5); ring(st, x, y, r * 0.22, 6)
        for k in range(sp):
            a = 2 * np.pi * k / sp; c, s = np.cos(a), np.sin(a); st.add([[x + c * r * 0.26, y + s * r * 0.26], [x + c * r * 0.76, y + s * r * 0.76]], [4, 9, 4])
            if i == 0:
                ring(st, x + r * 0.68 * np.cos(a + np.pi / sp), y + r * 0.68 * np.sin(a + np.pi / sp), r * 0.055, 4)
    x, y = C(2, 1)                                                 # amulet: six-pointed star round a stone
    for k in range(6):
        a = np.pi / 3 * k + np.pi / 6
        for g in (0.32, -0.32):
            st.add([[x + r * 0.42 * np.cos(a + g), y + r * 0.42 * np.sin(a + g)], [x + r * 0.92 * np.cos(a), y + r * 0.92 * np.sin(a)]], T)
    ring(st, x, y, r * 0.42, 9); ring(st, x, y, r * 0.30, 5)
    for y in (S * 2 + 24, S * 2.5 - 24):                           # belt strip: lozenges and scrolls, cells (0..3, 2), 256 px high
        st.add([[-8, y], [w + 8, y]], 8)
    for k in range(-1, 9):
        a = (k + 0.5) * w / 8; y = S * 2.25; diamond(st, a, y, 84, 84, T); ring(st, a, y, 20, T)
        for q in (0, 1.57, 3.14, 4.71):
            leaf(st, a, y, q, 60, T * 1.3)
        for g in (1, -1):
            st.add(spiral(a + 128, y + g * 52, 30, -g * 1.57, 1.3, g), T)


def engr(st, w, h):
    """seamless engraved brass: flowing plumes"""
    for i in range(-1, 5):
        for j in range(-1, 5):
            x, y = (i + 0.5 * (j % 2)) * w / 4, j * h / 4; t = np.linspace(0, 1, 40)
            for k in range(3):
                st.add(np.column_stack([x + 120 * np.sin(np.pi * t) * (1 - 0.28 * k) - 20, y + 300 * t * (1 - 0.13 * k)]), [2.5, 6, 6, 2.5])
            st.add(spiral(x + 40, y + 60, 46, 1.0, 1.5, 1), 5); leaf(st, x + 60, y + 190, 1.9, 90, 9)


def flat(name, base, rough, tone=0.10, n=512, metal=0.0):
    b = fbm(n, n, 40, 311 + len(name), 4); K.write(D, name, np.clip(ramp(base * 0.55, base, np.minimum(base * 1.5, 1), tone * b), 0, 1), normal_map(0.04 * b, 1.0), np.ones((n, n)), np.full((n, n), rough), np.full((n, n), metal))


def smooth_plain(name):
    """the "plain" row of the trim sheet as smooth worn metal, without its grain"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{D}/{name}_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 871), (0, 10), mode="wrap") * np.ones((n, 1))
        if k == "col":
            q[a:b] = (PAL["GOLD"] * 0.92) * (1 + 0.05 * r)[..., None]
        else:
            q[a:b] = [0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.42 + 0.02 * r, 0.2, 0.6), np.full_like(r, 0.80)])
        K.save(np.clip(q, 0, 1), f"{D}/{name}_{k}.png")


for n, col, s in (("plum", PLUM, 11), ("indigo", INDIGO, 21), ("hoodc", PAL["HOOD"], 31), ("violet", PAL["VIOLET"], 36)):
    if want(n):
        cloth(n, col, 1024, 1024, s)
for n, f in (("cape", cape), ("collar", collar), ("tabard", tabard), ("robe", skirts), ("bord", bord)):
    if want(n):
        f()
if want("girdle"):
    tooled("girdle", PAL["GIRDLE"], 512, 2048, 200, girdle, THREAD * 0.80)
if want("tooled"):
    tooled("tooled", PAL["TOOLED"], 1024, 1024, 210, bracer, THREAD * 0.55)
if want("orn"):
    brass("orn", 2048, 2048, 220, orn)
if want("engr"):
    brass("engr", 1024, 1024, 230, engr)
for n, k, s in (("shoe", "LEATHER", 240), ("glove", "GLOVE", 250)):
    if want(n):
        col, H = hide_ground(1024, 1024, PAL[k], s, 0.13); K.write(D, n, np.clip(col, 0, 1), normal_map(H, 1.3), np.ones((1024, 1024)), np.full((1024, 1024), 0.66), np.zeros((1024, 1024)))
for n, r in (("cork", 0.9), ("crystal", 0.18), ("vial", 0.16)):
    if want(n):
        flat(n, PAL[n.upper()], r)
if want("solem"):
    flat("solem", PAL["LEATHER"] * 0.55, 0.85)
if want("trim"):
    K.BURG, K.BURG_HI, K.BURG_LO = PLUM, PLUM * 1.5, PLUM * 0.45; K.LEATHER = PAL["STRAP"]; K.GOLD, K.GOLD_HI, K.GOLD_LO = PAL["GOLD"], PAL["GOLD"] * 1.55, PAL["GOLD"] * 0.28; K.trim_sheet(D); smooth_plain("trim")
print("TEX PASS")
