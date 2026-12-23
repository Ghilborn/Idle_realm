"""Male healer texture sheets (adapted from female healer_tex.py to match Male Healer.png):
dark forest-green matte wool robe/hood/skirt, burgundy embroidered front & back tabards with gold cross & botanical sprays,
gold-embroidered dark-green shoulder cape, weathered tan cuffs & hood lining, worn matte leather, herbs, glass, wood.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/healer_m_tex.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import texkit as T
from texkit import noise, fbm, sstep, lerp, ramp, normal_map, Strokes, leaf, spiral, ring
from scipy.ndimage import gaussian_filter

TEX_DIR = r"A:\IdleRealm\3d assets\56 outfits\working\male\healer\source\tex"
PALETTE = r"A:\IdleRealm\3d assets\56 outfits\working\male\healer\source\palette.json"

GREEN = np.array([0.145, 0.195, 0.145])
BURGUNDY = np.array([0.335, 0.115, 0.105])
MUD = np.array([0.275, 0.210, 0.140])
GOLD = np.array([0.52, 0.39, 0.18])
_w = T.write


def dull(d, name, col, nrm, occ, rough, metal):
    if name.startswith("leather"):
        rough = np.maximum(rough, 0.68)
    elif name in ("wool", "wool2", "linen", "paper", "h_cuff"):
        rough = np.maximum(rough, 0.92)
    _w(d, name, col, nrm, occ, rough, metal)


T.write = dull


def twill(h, w, seed, p=8):
    Y, X = np.mgrid[0:h, 0:w]
    tw = np.sin(2 * np.pi * (X + Y) / p) * 0.6 + 0.4 * np.sin(2 * np.pi * (X - Y) / p)
    return tw, noise(h, w, 0.8, seed, 7) + noise(h, w, 7, seed + 1, 0.8)


def cloth(d, name, base, seed, streak=0.05, extra=None):
    h, w = base.shape[:2]
    tw, f = twill(h, w, seed)
    st = noise(h, w, 160, seed + 5, 14)
    t = 0.09 * tw + 0.05 * f + 0.06 * fbm(h, w, 90, seed + 3, 3) + streak * st
    col = ramp(base * 0.45, base, np.minimum(base * 1.55 + 0.02, 1), t)
    e = 0 if extra is None else extra
    _w(d, name, col, normal_map(0.30 * tw + 0.14 * f + e, 1.4), np.clip(0.92 + 0.05 * tw, 0, 1),
       np.clip(0.95 - 0.02 * f, 0.90, 0.99), np.zeros((h, w)))


# ---------------------------------------------------------------- burgundy tabard with gold cross & botanical embroidery
S = 512 / 0.22
Z0 = 0.215


class M:
    def __init__(s):
        s.st = Strokes()
        s.r = np.random.default_rng(7)

    def line(s, p, w):
        p = np.asarray(p, float)
        q = np.column_stack([(p[:, 0] + 0.11) * S, (p[:, 1] - Z0) * S])
        s.st.add(q + s.r.uniform(-0.12, 0.12, q.shape), np.asarray(w) * S * 1.45)

    def leaf(s, x, z, deg, ln, wd):
        leaf(s.st, (x + 0.11) * S, (z - Z0) * S, np.radians(deg), ln * S * 1.06, wd * S * 1.35)

    def spiral(s, x, z, r, a0, turns, hand, w):
        s.st.add(spiral((x + 0.11) * S, (z - Z0) * S, r * S, a0, turns, hand), np.array([1, 0.9, 0.6]) * w * S)

    def stem(s, pts, w, n=40):
        p = np.asarray(pts, float)
        t = np.linspace(0, 1, len(p))
        from_ = np.linspace(0, 1, n)
        from scipy.interpolate import PchipInterpolator as Pc
        q = np.column_stack([Pc(t, p[:, 0])(from_), Pc(t, p[:, 1])(from_)])
        s.line(q, w)
        g = np.gradient(q, axis=0)
        return q, np.degrees(np.arctan2(g[:, 1], g[:, 0]))

    def sprig(s, pts, w, n, ln, wd, spread=42, tip=True, a=0.2):
        q, h = s.stem(pts, w)
        for k in range(n):
            i = int((a + (0.93 - a) * k / max(1, n - 1)) * 39)
            f = 1 - 0.35 * k / n
            for sg in (1, -1):
                s.leaf(q[i, 0], q[i, 1], h[i] + sg * spread, ln * f, wd * f)
        if tip:
            s.leaf(q[-1, 0], q[-1, 1], h[-1], ln * 0.9, wd * 0.9)

    def cross(s, x, z, sz):
        """Flared medieval healer cross emblem."""
        s.line([(x, z - sz), (x, z + sz)], 0.0028)
        s.line([(x - sz * 0.78, z + sz * 0.12), (x + sz * 0.78, z + sz * 0.12)], 0.0028)
        for dx, dz, ang in ((0, sz, 90), (0, -sz, 270), (sz * 0.78, sz * 0.12, 0), (-sz * 0.78, sz * 0.12, 180)):
            s.leaf(x + dx, z + dz, ang, sz * 0.30, sz * 0.12)
        ring(s.st, (x + 0.11) * S, (z + sz * 0.12 - Z0) * S, sz * 0.22 * S, 0.0014 * S)

    def border(s, zb, zt):
        for x, w in ((0.0985, 0.0014), (0.0915, 0.0008)):
            for sg in (1, -1):
                s.line([(sg * x, zt), (sg * x, zb + 0.098 - x)], w)
            s.line([(-x, zb + 0.098 - x), (x, zb + 0.098 - x)], w)

    def botanical_panel(s, zb):
        s.cross(0, zb + 0.115, 0.056)
        s.stem([(0, zb + 0.185), (0, zb + 0.32), (0, zb + 0.45)], 0.0015)
        s.leaf(0, zb + 0.45, 90, 0.028, 0.0046)
        for g in (1, -1):
            s.sprig([(0, zb + 0.22), (g * 0.032, zb + 0.29), (g * 0.056, zb + 0.36), (g * 0.068, zb + 0.43)], 0.0012, 5, 0.020, 0.0034, 42, a=0.35)
            s.sprig([(0, zb + 0.19), (g * 0.036, zb + 0.22), (g * 0.068, zb + 0.26)], 0.0011, 3, 0.022, 0.0036, 46, a=0.40)
            s.spiral(g * 0.044, zb + 0.065, 0.015, -np.pi / 2, 1.1, g, 0.0012)
            s.spiral(g * 0.068, zb + 0.135, 0.012, -np.pi / 2 + g * 0.6, 1.0, -g, 0.0010)


def draw_tabard(m):
    m.border(0.236, 1.60)
    m.botanical_panel(0.245)


def tabard(d, name, seed):
    h, w = 3072, 512
    tw, f = twill(h, w, seed, 6)
    m = M()
    draw_tabard(m)
    mk, g = m.st.raster(h, w)
    z = Z0 + (np.arange(h) + 0.5)[:, None] / S * np.ones((1, w))
    big = fbm(h, w, 60, seed + 3, 4)
    base = BURGUNDY * np.ones((h, w, 3))
    dirt = np.clip(0.55 * sstep(0.36, 0.20, z + 0.035 * big) + 0.14 * sstep(0.9, 1.9, big), 0, 1)
    base = lerp(base, MUD * 0.85, dirt)
    t = 0.09 * tw + 0.05 * f + 0.06 * big + 0.06 * noise(h, w, 260, seed + 6, 11)
    col = ramp(base * 0.48, base, np.minimum(base * 1.40, 1), t)
    th = GOLD * (1 - 0.15 * dirt[..., None])
    sh = gaussian_filter(mk, 2.5)
    col = lerp(col * (1 - 0.42 * np.clip(sh - mk, 0, 1))[..., None],
               ramp(th * 0.45, th, np.minimum(th * 1.5, 1), (g - 0.55) * 1.5), mk)
    _w(d, name, col, normal_map((0.24 * tw + 0.11 * f) * (1 - mk) + 1.6 * g * mk, 1.3),
       np.clip(0.93 + 0.04 * tw, 0, 1), np.clip(0.95 - 0.25 * mk, 0.55, 0.99), 0.22 * mk)


def skirt(d):
    h, w = 1536, 2048
    z = 0.08 + 1.12 * (np.arange(h) + 0.5)[:, None] / h * np.ones((1, w))
    big = fbm(h, w, 110, 31, 4)
    fine = fbm(h, w, 34, 35, 4)
    b = GREEN * np.ones((h, w, 3))
    b = lerp(b, MUD * (1 + 0.10 * fine[..., None]), np.clip(sstep(0.36, 0.16, z + 0.065 * big + 0.030 * fine), 0, 1) * 0.92)
    cloth(d, "h_skirt", b, 40, 0.05)


def cape(d):
    """Dark forest-green wool shoulder cape with gold cross & botanical border embroidery (Male Healer.png)."""
    h, w = 512, 2048
    v = (np.arange(h) + 0.5)[:, None] / h
    big = fbm(h, w, 60, 71, 4)
    b = GREEN * (1 + 0.08 * big[..., None])
    b = lerp(b, b * 0.72, sstep(0.06, 0.0, v))
    # Gold border vine & cross emblem at front (u=0.5) and back (u=0.0/1.0)
    st = Strokes()
    for yy in (int(h * 0.06), int(h * 0.11)):
        st.add(np.column_stack([np.linspace(0, w - 1, 200), np.full(200, yy)]), 3.5)
    # Vine wave along lower hem of cape
    xs = np.linspace(0, w - 1, 240)
    ys = h * (0.21 + 0.055 * np.sin(xs / w * 2 * np.pi * 10))
    st.add(np.column_stack([xs, ys]), 3.8)
    for k in range(40):
        xk = (k + 0.5) / 40 * w
        yk = h * (0.21 + 0.055 * np.sin(xk / w * 2 * np.pi * 10))
        sgn = 1 if k % 2 == 0 else -1
        leaf(st, xk, yk, np.radians(90 + sgn * 52), 34, 8)
    # Center front (x = w*0.5) and center back (x = 0, w) embroidered crosses
    for cx in (w * 0.5, 4.0, w - 4.0):
        cy_c = h * 0.34
        st.add(np.array([[cx, cy_c - 64], [cx, cy_c + 64]]), 8.0)
        st.add(np.array([[cx - 50, cy_c + 8], [cx + 50, cy_c + 8]]), 8.0)
    mk, g = st.raster(h, w)
    tw, f = twill(h, w, 80)
    col = ramp(b * 0.45, b, np.minimum(b * 1.55 + 0.02, 1), 0.09 * tw + 0.05 * f + 0.05 * big)
    sh = gaussian_filter(mk, 2.5)
    col = lerp(col * (1 - 0.42 * np.clip(sh - mk, 0, 1))[..., None],
               ramp(GOLD * 0.45, GOLD, np.minimum(GOLD * 1.5, 1), (g - 0.55) * 1.5), mk)
    _w(d, "h_cape", col, normal_map((0.28 * tw + 0.12 * f) * (1 - mk) + 1.5 * g * mk, 1.3),
       np.clip(0.93 + 0.05 * tw, 0, 1), np.clip(0.95 - 0.25 * mk, 0.55, 0.99), 0.22 * mk)


def braid(d):
    h, w = 128, 1024
    Y, X = np.mgrid[0:h, 0:w]
    y = (Y + 0.5) / h * 2 - 1
    q = (X / 64.0 + 0.95 * np.abs(y) + 0.5 * (y > 0)) % 1.0 * 2 - 1
    z = np.sqrt(np.clip(1 - np.abs(q) ** 2.4, 0, 1)) * np.sqrt(np.clip(1 - np.abs(y) ** 5, 0, 1)) * (0.62 + 0.38 * sstep(0.02, 0.30, np.abs(y)))
    f = np.sin(q * 9)
    L = np.array([0.48, 0.40, 0.28])
    t = 1.5 * (z - 0.66) + 0.10 * f + 0.10 * noise(h, w, 14, 95)
    _w(d, "h_braid", ramp(L * 0.28, L, L * 1.45, t), normal_map(9 * z + 0.4 * f, 1.0),
       np.clip(0.4 + 0.6 * z, 0, 1), np.full((h, w), 0.92), np.zeros((h, w)))


def herb(d):
    C = np.array([
        [0.33, 0.38, 0.25], [0.20, 0.265, 0.155], [0.34, 0.37, 0.20], [0.64, 0.56, 0.26],
        [0.68, 0.62, 0.42], [0.36, 0.29, 0.47], [0.27, 0.20, 0.36], [0.43, 0.33, 0.21],
    ])
    h, w = 256, 512
    cell = w // 8
    b = np.repeat(C, cell, axis=0)[None] * np.ones((h, 1, 1))
    x = (np.arange(w) % cell + 0.5) / cell * 2 - 1
    v = (np.arange(h) + 0.5)[:, None] / h
    rib = np.exp(-(x / 0.12) ** 2)[None]
    t = 0.28 * rib + 0.22 * (v - 0.5) + 0.10 * noise(h, w, 3, 99)
    _w(d, "h_herb", ramp(b * 0.45, b, np.minimum(b * 1.6, 1), t),
       normal_map(1.5 * rib * np.ones((h, 1)), 1.0), np.ones((h, w)), np.full((h, w), 0.88), np.zeros((h, w)))


if __name__ == "__main__":
    os.makedirs(TEX_DIR, exist_ok=True)
    T.set_palette(json.load(open(PALETTE)))
    one = np.ones((1024, 1024, 3))
    tabard(TEX_DIR, "h_tab", 100)
    tabard(TEX_DIR, "h_tabb", 120)
    skirt(TEX_DIR)
    cape(TEX_DIR)
    braid(TEX_DIR)
    herb(TEX_DIR)
    T._weave(TEX_DIR, "h_cuff", one * np.array([0.46, 0.41, 0.33]), 130)
    T.trim_sheet(TEX_DIR)
    T._leather(TEX_DIR, "leather", np.array([0.31, 0.19, 0.115]), 240, 0.07)
    T._leather(TEX_DIR, "leather2", np.array([0.22, 0.135, 0.085]), 250, 0.07)
    T._leather(TEX_DIR, "leather_boot", np.array([0.25, 0.17, 0.115]), 260, 0.14)
    for n in ("linen", "wool", "wool2", "wood", "bone", "glass", "paper"):
        getattr(T, n)(TEX_DIR)
    print("MALE HEALER TEX PASS")
