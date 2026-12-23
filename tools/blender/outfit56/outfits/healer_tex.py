"""Own sheets of the healer outfit: the two embroidered tabards, the robe skirt (green, blue-grey, mud), the wine panels, the cape, sash, cuffs,
leather braid and herbs, and the shared sheets in its palette.
blender -b --factory-startup --python-exit-code 1 --python outfits/healer_tex.py -- <tex dir> <palette.json> [name ...]"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import texkit as T
from texkit import noise, fbm, sstep, lerp, ramp, normal_map, Strokes, leaf, spiral, ring, star
from scipy.ndimage import gaussian_filter

GREEN, WINE = np.array([0.180, 0.200, 0.148]), np.array([0.255, 0.130, 0.128]); BLUE, MUD = np.array([0.166, 0.178, 0.188]), np.array([0.265, 0.205, 0.145])
LINEN, GOLD, PURPLE = np.array([0.64, 0.565, 0.435]), np.array([0.42, 0.295, 0.125]), np.array([0.205, 0.135, 0.165])
_w = T.write


def dull(d, name, col, nrm, occ, rough, metal):                    # worn leather, no shine
    _w(d, name, col, nrm, occ, np.maximum(rough, 0.64) if name.startswith("leather") else rough, metal)


T.write = dull


def twill(h, w, seed, p=8):
    Y, X = np.mgrid[0:h, 0:w]; tw = np.sin(2 * np.pi * (X + Y) / p) * 0.6 + 0.4 * np.sin(2 * np.pi * (X - Y) / p)
    return tw, noise(h, w, 0.8, seed, 7) + noise(h, w, 7, seed + 1, 0.8)


def cloth(d, name, base, seed, streak=0.05, extra=None, metal=None):
    """woven cloth from a colour field base (h, w, 3)"""
    h, w = base.shape[:2]; tw, f = twill(h, w, seed); st = noise(h, w, 160, seed + 5, 14); t = 0.09 * tw + 0.05 * f + 0.06 * fbm(h, w, 90, seed + 3, 3) + streak * st
    col = ramp(base * 0.45, base, np.minimum(base * 1.6 + 0.02, 1), t); e = 0 if extra is None else extra
    _w(d, name, col, normal_map(0.28 * tw + 0.12 * f + e, 1.3), np.clip(0.93 + 0.05 * tw, 0, 1), np.clip(0.92 - 0.02 * f, 0.75, 1), np.zeros((h, w)))


# ---------------------------------------------------------------- tabard: x -0.11..0.11, z 0.215..1.535, 512 x 3072
S = 512 / 0.22; Z0 = 0.215


class M:
    """draws in metres on the sheet"""
    def __init__(s): s.st = Strokes(); s.r = np.random.default_rng(5)

    def line(s, p, w):
        p = np.asarray(p, float); q = np.column_stack([(p[:, 0] + 0.11) * S, (p[:, 1] - Z0) * S]); s.st.add(q + s.r.uniform(-0.12, 0.12, q.shape), np.asarray(w) * S * 1.4)

    def leaf(s, x, z, deg, ln, wd): leaf(s.st, (x + 0.11) * S, (z - Z0) * S, np.radians(deg), ln * S * 1.06, wd * S * 1.35)

    def spiral(s, x, z, r, a0, turns, hand, w):
        s.st.add(spiral((x + 0.11) * S, (z - Z0) * S, r * S, a0, turns, hand), np.array([1, 0.9, 0.6]) * w * S)

    def stem(s, pts, w, n=40):
        """smooth curve through a few points; returns points and headings"""
        p = np.asarray(pts, float); t = np.linspace(0, 1, len(p)); from_ = np.linspace(0, 1, n); from scipy.interpolate import PchipInterpolator as Pc
        q = np.column_stack([Pc(t, p[:, 0])(from_), Pc(t, p[:, 1])(from_)]); s.line(q, w); g = np.gradient(q, axis=0); return q, np.degrees(np.arctan2(g[:, 1], g[:, 0]))

    def sprig(s, pts, w, n, ln, wd, spread=42, tip=True, a=0.2):
        """stem with pairs of leaves"""
        q, h = s.stem(pts, w)
        for k in range(n):
            i = int((a + (0.93 - a) * k / max(1, n - 1)) * 39); f = 1 - 0.35 * k / n
            for sg in (1, -1):
                s.leaf(q[i, 0], q[i, 1], h[i] + sg * spread, ln * f, wd * f)
        if tip:
            s.leaf(q[-1, 0], q[-1, 1], h[-1], ln * 0.9, wd * 0.9)

    def flower(s, x, z, r):
        for a, k in ((90, 1.15), (38, 0.95), (142, 0.95), (-8, 0.75), (188, 0.75), (-50, 0.6), (230, 0.6), (270, 0.75)):
            s.leaf(x + 0.12 * r * np.cos(np.radians(a)), z + 0.12 * r * np.sin(np.radians(a)), a, r * k, r * 0.15)

    def sun(s, x, z, r, n=16):
        ring(s.st, (x + 0.11) * S, (z - Z0) * S, r * 0.50 * S, 0.0011 * S); ring(s.st, (x + 0.11) * S, (z - Z0) * S, r * 0.40 * S, 0.0007 * S)
        for k in range(n):
            a = 90 + 360 * k / n; c = np.cos(np.radians(a)), np.sin(np.radians(a)); s.leaf(x + c[0] * r * 0.55, z + c[1] * r * 0.55, a, r * (0.48 if k % 2 == 0 else 0.30), r * 0.055)

    def border(s, zb, zt):
        for x, w in ((0.0985, 0.0011), (0.0925, 0.0006)):
            for sg in (1, -1):
                s.line([(sg * x, zt), (sg * x, zb + 0.098 - x)], w)
            s.line([(-x, zb + 0.098 - x), (x, zb + 0.098 - x)], w)

    def corner_scrolls(s, zb, top):
        """the two rising sprays from the middle of the hem"""
        for g in (1, -1):
            q, h = s.stem([(0, zb + 0.022), (g * 0.030, zb + 0.030), (g * 0.058, zb + 0.062), (g * 0.066, zb + 0.105), (g * 0.062, zb + 0.150), (g * 0.070, top)], 0.0013)
            for i, sd in ((20, 1), (24, -1), (28, 1), (31, -1), (34, 1), (37, -1)):
                s.leaf(q[i, 0], q[i, 1], h[i] + sd * 40, 0.021, 0.0032)
            s.leaf(q[-1, 0], q[-1, 1], h[-1], 0.022, 0.0034)
            s.spiral(g * 0.030, zb + 0.046, 0.013, -np.pi / 2, 1.1, g, 0.0011); s.spiral(g * 0.048, zb + 0.092, 0.011, -np.pi / 2 + g * 0.6, 1.0, -g, 0.0010); s.spiral(g * 0.080, zb + 0.090, 0.009, np.pi / 2 + g * 1.4, 1.0, g, 0.0009)
            for a, k in ((0, 1), (38, 0.9), (-35, 0.9), (75, 0.7), (-70, 0.6)):
                s.leaf(g * 0.056, zb + 0.026, (a if g > 0 else 180 - a), 0.031 * k, 0.0042)
            s.line([(0, zb + 0.022), (g * 0.03, zb + 0.018), (g * 0.056, zb + 0.026)], 0.0011)
        s.leaf(0, zb + 0.020, 270, 0.013, 0.003)


def front(m):
    m.border(0.236, 1.60); m.sun(0, 0.800, 0.043)
    m.stem([(0, 0.505), (0, 0.60), (0, 0.70)], 0.0014); m.flower(0, 0.700, 0.026)
    for g in (1, -1):
        m.sprig([(0, 0.575), (g * 0.030, 0.625), (g * 0.047, 0.680), (g * 0.056, 0.730)], 0.0011, 6, 0.016, 0.0027, 38, a=0.42)
        m.sprig([(0, 0.555), (g * 0.028, 0.578), (g * 0.058, 0.618)], 0.0011, 3, 0.021, 0.0036, 48, a=0.45)
        m.sprig([(0, 0.535), (g * 0.030, 0.545), (g * 0.062, 0.568)], 0.0011, 2, 0.022, 0.0036, 46, a=0.5)
        m.sprig([(0, 0.515), (g * 0.018, 0.500), (g * 0.036, 0.508)], 0.0010, 1, 0.016, 0.0030, 50, a=0.6)
        m.leaf(0, 0.640, 90 - g * 48, 0.022, 0.0034); m.leaf(0, 0.510, 270 + g * 34, 0.024, 0.0033)
    m.leaf(0, 0.510, 270, 0.028, 0.0035)
    m.corner_scrolls(0.240, 0.462); m.flower(0, 0.372, 0.036); m.line([(0, 0.262), (0, 0.345)], 0.0010)
    # chest: a branching plant with two small suns, between belt and cape
    m.stem([(0, 1.238), (0, 1.30), (0, 1.350)], 0.0014); m.leaf(0, 1.345, 90, 0.024, 0.0042)
    for g in (1, -1):
        m.sprig([(0, 1.262), (g * 0.022, 1.300), (g * 0.044, 1.332), (g * 0.060, 1.362)], 0.0012, 4, 0.021, 0.0039, 44, a=0.35); m.leaf(0, 1.305, 90 - g * 40, 0.028, 0.0042); m.leaf(0, 1.27, 90 - g * 62, 0.026, 0.0040)
        m.stem([(0, 1.245), (g * 0.03, 1.252), (g * 0.055, 1.272)], 0.0010); m.sun(g * 0.062, 1.288, 0.017, 12); m.leaf(g * 0.030, 1.252, 90 - g * 88, 0.022, 0.0036)


def back(m):
    m.border(0.236, 1.60); m.corner_scrolls(0.240, 0.490); m.flower(0, 0.375, 0.042); m.line([(0, 0.262), (0, 0.345)], 0.0010)


def tabard(d, name, draw, seed):
    h, w = 3072, 512; tw, f = twill(h, w, seed, 6); m = M(); draw(m); mk, g = m.st.raster(h, w); z = Z0 + (np.arange(h) + 0.5)[:, None] / S * np.ones((1, w)); big = fbm(h, w, 60, seed + 3, 4)
    base = LINEN * np.ones((h, w, 3)); dirt = np.clip(0.62 * sstep(0.36, 0.20, z + 0.035 * big) + 0.18 * sstep(0.8, 1.9, big), 0, 1); base = lerp(base, np.array([0.40, 0.32, 0.225]), dirt)
    t = 0.09 * tw + 0.05 * f + 0.06 * big + 0.07 * noise(h, w, 260, seed + 6, 11); col = ramp(base * 0.50, base, np.minimum(base * 1.35, 1), t)
    th = GOLD * (1 - 0.12 * dirt[..., None]); red = 0.6 * sstep(0.9, 2.2, noise(h, w, 30, seed + 9))[..., None]; th = th * (1 - 0.6 * red) + np.array([0.52, 0.27, 0.15]) * 0.6 * red
    sh = gaussian_filter(mk, 2.5); col = lerp(col * (1 - 0.45 * np.clip(sh - mk, 0, 1))[..., None], ramp(th * 0.45, th, np.minimum(th * 1.5, 1), (g - 0.55) * 1.5), mk)
    _w(d, name, col, normal_map((0.22 * tw + 0.10 * f) * (1 - mk) + 1.5 * g * mk, 1.3), np.clip(0.94 + 0.04 * tw, 0, 1), np.clip(0.90 - 0.30 * mk, 0.4, 1), 0.25 * mk)


def skirt(d):                                                      # u round the body (0.5 front), v = z 0.08..1.20
    h, w = 1536, 2048; z = 0.08 + 1.12 * (np.arange(h) + 0.5)[:, None] / h * np.ones((1, w)); big = fbm(h, w, 110, 31, 4); fine = fbm(h, w, 34, 35, 4)
    b = lerp(GREEN * np.ones((h, w, 3)), BLUE, sstep(0.68, 0.42, z + 0.060 * big)); b = lerp(b, MUD * (1 + 0.10 * fine[..., None]), np.clip(sstep(0.36, 0.17, z + 0.070 * big + 0.030 * fine), 0, 1) * 0.92)
    cloth(d, "h_skirt", b, 40, 0.05)


def wine(d):                                                       # v 0 = hem, 1 = 0.92 m above; u 1 = 0.46 m
    h, w = 1536, 768; z = 0.92 * (np.arange(h) + 0.5)[:, None] / h * np.ones((1, w)); big = fbm(h, w, 70, 51, 4)
    b = lerp(WINE * np.ones((h, w, 3)), np.array([0.26, 0.185, 0.135]), 0.75 * sstep(0.13, 0.0, z + 0.03 * big)); cloth(d, "h_wine", b, 60, 0.06)


def cape(d):                                                       # u = angle (0 front), v 0 hem .. 1 neck, 0.30 m
    h, w = 512, 2048; v = (np.arange(h) + 0.5)[:, None] / h; a = (np.arange(w) + 0.5) / w * 2 * np.pi; big = fbm(h, w, 60, 71, 4); fine = fbm(h, w, 22, 75, 3)
    top = 0.17 + 0.23 * (0.5 - 0.5 * np.cos(a)) + 0.12 * np.sin(a) ** 2; k = sstep(top + 0.24, top - 0.26, v + 0.10 * big + 0.045 * fine); front_ = sstep(0.2, 0.95, np.cos(a))[None]
    tone = WINE * (1 - 0.45 * front_[..., None]) + np.array([0.275, 0.185, 0.14]) * 0.45 * front_[..., None]; b = GREEN * (1 - 0.90 * k[..., None]) + tone * 0.90 * k[..., None]
    b = lerp(b, b * 0.72, sstep(0.05, 0.0, v)); s = np.exp(-((v - 0.075) / 0.007) ** 2) * (np.sin(np.arange(w) * 2 * np.pi / 16)[None] > -0.3)      # stitches along the hem
    b = lerp(b, b * 0.6, 0.8 * s); cloth(d, "h_cape", b, 80, 0.03, 0.8 * s)


def sash(d):
    h, w = 256, 1024; cloth(d, "h_sash", PURPLE * (1 + 0.12 * noise(h, w, 9, 90, 220)[..., None]), 91, 0.0, 0.5 * noise(h, w, 7, 92, 200))


def braid(d):                                                      # a three-strand leather braid, u 1/8 = one period
    h, w = 128, 1024; Y, X = np.mgrid[0:h, 0:w]; y = (Y + 0.5) / h * 2 - 1; q = (X / 64.0 + 0.95 * np.abs(y) + 0.5 * (y > 0)) % 1.0 * 2 - 1; z = np.sqrt(np.clip(1 - np.abs(q) ** 2.4, 0, 1)) * np.sqrt(np.clip(1 - np.abs(y) ** 5, 0, 1)) * (0.62 + 0.38 * sstep(0.02, 0.30, np.abs(y))); f = np.sin(q * 9); L = np.array([0.33, 0.21, 0.135]); t = 1.5 * (z - 0.66) + 0.10 * f + 0.10 * noise(h, w, 14, 95)
    _w(d, "h_braid", ramp(L * 0.28, L, L * 1.55, t), normal_map(9 * z + 0.4 * f, 1.0), np.clip(0.4 + 0.6 * z, 0, 1), np.full((h, w), 0.70), np.zeros((h, w)))


def herb(d):                                                       # 8 columns: sage, dark green, stem, yellow, petal pink, lavender, dark lavender, twine
    C = np.array([[0.33, 0.38, 0.25], [0.20, 0.265, 0.155], [0.34, 0.37, 0.20], [0.56, 0.46, 0.16], [0.55, 0.43, 0.35], [0.36, 0.29, 0.47], [0.27, 0.20, 0.36], [0.43, 0.33, 0.21]]); h, w = 256, 512; cell = w // 8
    b = np.repeat(C, cell, axis=0)[None] * np.ones((h, 1, 1)); x = (np.arange(w) % cell + 0.5) / cell * 2 - 1; v = (np.arange(h) + 0.5)[:, None] / h; rib = np.exp(-(x / 0.12) ** 2)[None]
    t = 0.28 * rib + 0.22 * (v - 0.5) + 0.10 * noise(h, w, 3, 99); _w(d, "h_herb", ramp(b * 0.45, b, np.minimum(b * 1.6, 1), t), normal_map(1.5 * rib * np.ones((h, 1)), 1.0), np.ones((h, w)), np.full((h, w), 0.85), np.zeros((h, w)))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; d, want = a[0], a[2:]; T.set_palette(json.load(open(a[1]))); one = np.ones((1024, 1024, 3))
    J = {"h_tab": lambda: tabard(d, "h_tab", front, 100), "h_tabb": lambda: tabard(d, "h_tabb", back, 120), "h_skirt": lambda: skirt(d), "h_wine": lambda: wine(d), "h_cape": lambda: cape(d), "h_sash": lambda: sash(d), "h_braid": lambda: braid(d),
         "h_herb": lambda: herb(d), "h_cuff": lambda: T._weave(d, "h_cuff", one * np.array([0.38, 0.345, 0.295]), 130), "trim": lambda: T.trim_sheet(d), "leather": lambda: T._leather(d, "leather", np.array([0.33, 0.205, 0.135]), 240, 0.07),
         "leather2": lambda: T._leather(d, "leather2", np.array([0.235, 0.145, 0.10]), 250, 0.07), "leather_boot": lambda: T._leather(d, "leather_boot", np.array([0.27, 0.185, 0.13]), 260, 0.16),
         **{n: (lambda n=n: getattr(T, n)(d)) for n in ("linen", "wool", "wool2", "wood", "bone", "glass", "paper")}}
    for n, f in J.items():
        if not want or n in want:
            f(); print("made", n, flush=True)
    print("TEX DONE")
