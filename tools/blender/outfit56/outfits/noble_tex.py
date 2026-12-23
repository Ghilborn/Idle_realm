"""Sheets made for the noble outfit only: damask (navy brocade tile), nwine (overskirt and sleeves, embroidered), nplum (cape), npanel (front of the gown), nbands (four woven bands).
  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/noble_tex.py -- <tex dir> <palette json> [name ...]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import texkit as tk
from texkit import spiral, scroll_band, knot_band, ring

a = sys.argv[sys.argv.index("--") + 1:]; D, PAL, ONLY = a[0], json.load(open(a[1])), a[2:]
tk.set_palette(PAL); NAVY = np.array(PAL["SECOND"]); WINE = np.array(PAL["MAIN"]); GOLD = np.array(PAL["GOLD"]); PLUM = np.array([0.105, 0.046, 0.088]); WOVEN = GOLD * 0.72
H = np.pi / 2; J = np.random.default_rng(5)


def leaf(st, x, y, ang, ln, wd, k=0):
    """pointed leaf; k -1 / 1 bends it to one side"""
    t = np.linspace(0, 1, 14); b = 0.20 * k * np.sin(np.pi * t) * ln; c, s = np.cos(ang), np.sin(ang)
    st.add(np.column_stack([x + c * t * ln - s * b, y + s * t * ln + c * b]), [0.35 * wd, 0.85 * wd, wd, 0.7 * wd, 0.1 * wd])


def acanthus(st, x, y, s, n=6, wide=0.42, wd=0.040):
    """tall full palmette: leaves in pairs up a middle line, the lower ones long and curling out"""
    st.add([[x, y], [x, y + 0.86 * s]], wd * s * 0.55); leaf(st, x, y + 0.72 * s, H, 0.28 * s, wd * s * 1.25)
    for i in range(n):
        t = i / (n - 1); z = y + s * (0.10 + 0.66 * t); l = s * wide * (1.0 - 0.62 * t) * (0.80 if i == 0 else 1)
        for k in (1, -1):
            leaf(st, x + k * 0.012 * s, z, H - k * np.radians(78 - 44 * t), l, wd * s * (1.25 - 0.45 * t), k)
            leaf(st, x + k * 0.030 * s, z + 0.045 * s, H - k * np.radians(48 - 25 * t), l * 0.55, wd * s * 0.7, k)


class Tiled:
    """strokes repeated round a tile, so the design has no seam"""
    def __init__(s, st, w, h):
        s.st, s.w, s.h = st, w, h
    def add(s, p, wd):
        p = np.asarray(p, float); m = np.max(wd) + 4
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                q = p + [i * s.w, j * s.h]
                if (q[:, 0] > -m).any() and (q[:, 0] < s.w + m).any() and (q[:, 1] > -m).any() and (q[:, 1] < s.h + m).any():
                    s.st.add(q + J.normal(0, 0.12, q.shape), wd)


def palmette(st, x, y, s, n=4, wd=0.060, spread=25):
    leaf(st, x, y + 0.10 * s, H, s * 0.95, wd * s * 1.3)
    for i in range(1, n + 1):
        for k in (1, -1):
            r = s * (0.86 - 0.12 * i); leaf(st, x + k * 0.03 * s * i, y + 0.13 * s - 0.035 * s * i, H - k * np.radians(spread * i), r, wd * s * (1.12 - 0.08 * i), k)
    for k in (1, -1):
        st.add(spiral(x + k * 0.17 * s, y - 0.10 * s, 0.11 * s, H + k * H, 1.2, -k), wd * s * 0.42)


def frond(st, pts, n, ln, wd, th):
    """a stem with leaflets on both sides, longest in its middle: an acanthus branch"""
    pts = np.asarray(pts, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; at = lambda t: np.array([np.interp(t * L[-1], L, pts[:, k]) for k in (0, 1)])
    st.add(np.array([at(t) for t in np.linspace(0, 1, 60)]), [th, th * 1.2, th * 0.6])
    for i, t in enumerate(np.linspace(0.08, 0.97, n)):
        p, d = at(t), at(min(t + 0.02, 1)) - at(t - 0.02); g = np.arctan2(d[1], d[0]); s = ln * (0.55 + 0.6 * np.sin(np.pi * min(t * 1.1, 1)))
        for k in (1, -1):
            leaf(st, p[0], p[1], g + k * (0.75 - 0.30 * t), s, wd, -k)
    p, d = at(1.0), at(1.0) - at(0.96); leaf(st, p[0], p[1], np.arctan2(d[1], d[0]), ln, wd * 1.1)


def bez(*p):
    p = np.asarray(p, float); t = np.linspace(0, 1, 60)[:, None]; return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t ** 2 * (1 - t) * p[2] + t ** 3 * p[3]


def damask(st, w, h):
    T = Tiled(st, w, h)
    for ox, oy in ((0.5, 0.0), (0.0, 0.5)):                        # half drop: the second motif stands between the first ones
        x, y = ox * w, oy * h; acanthus(T, x, y + 0.075 * h, 0.370 * h, 4, 0.54, 0.084)
        for k in (1, -1):
            frond(T, bez((x + k * 0.03 * w, y + 0.035 * h), (x + k * 0.36 * w, y + 0.01 * h), (x + k * 0.36 * w, y + 0.24 * h), (x + k * 0.23 * w, y + 0.44 * h)), 9, 0.120 * w, 0.0300 * w, 0.0120 * w)
            T.add(spiral(x + k * 0.10 * w, y + 0.005 * h, 0.050 * w, H - k * H, 1.3, k), 0.0075 * w)
        for q in range(8):
            leaf(T, x, y + 0.480 * h, q * np.pi / 4, 0.050 * w * (1.3 if q % 2 == 0 else 1), 0.020 * w)
        for q in range(3):
            leaf(T, x, y + 0.045 * h, H + (q - 1) * 0.6, 0.055 * h, 0.016 * w)


def vine(st, x, y, hgt, side, th, bend=0.16):
    """climbing scroll with curls to both sides, for corners and edges"""
    t = np.linspace(0, 1, 80); X = x + side * bend * hgt * (np.sin(t * 7.2) * (1 - 0.45 * t) * 0.42 + 0.10 * t); Y = y + t * hgt; st.add(np.column_stack([X, Y]), [th * 1.25, th, th * 0.7])
    for i, u in enumerate(np.linspace(0.10, 0.90, 8)):
        k = int(u * 79); s = (1 if i % 2 else -1) * side; R = hgt * 0.085 * (1.35 - 0.75 * u); cx, cy = X[k] + s * R * 1.25, Y[k] + R * 0.8
        st.add(spiral(cx, cy, R, H + s * H, 1.45, -s), [th, th, th * 0.6]); st.add([[X[k], Y[k] - R * 0.6], [cx - s * R, cy]], th)
        leaf(st, cx + s * R * 0.6, cy + R * 0.7, H - s * 0.5, R * 1.25, th * 2.1); leaf(st, cx + s * R * 0.8, cy - R * 0.3, (0 if s > 0 else np.pi) - s * 0.5, R * 1.1, th * 1.9); leaf(st, X[k], Y[k], H + s * 1.0, R * 1.0, th * 1.8)
    for g in (-0.6, 0, 0.6):
        leaf(st, X[-1], Y[-1], H + g, hgt * 0.07, th * 1.8)


def corner(st, x, y, s, side, th):
    """fan of big curls and leaves that fills a hem corner; s = its size, side = the way it runs along the hem"""
    for r, cx, cy, h_ in ((0.23, 0.30, 0.26, 1), (0.17, 0.74, 0.22, -1), (0.16, 0.26, 0.70, -1), (0.11, 0.62, 0.62, 1), (0.10, 1.04, 0.16, 1)):
        st.add(spiral(x + side * cx * s, y + cy * s, r * s, -H, 1.55, h_ * side), [th * 1.2, th * 1.1, th * 0.7])
        for g in (0.2, 1.0, 1.9, 2.8):
            leaf(st, x + side * (cx + r * np.cos(g)) * s, y + (cy + r * np.sin(g)) * s, g if side > 0 else np.pi - g, r * 0.85 * s, th * 2.2)
    st.add(bez((x, y), (x + side * 0.4 * s, y - 0.02 * s), (x + side * 0.9 * s, y + 0.02 * s), (x + side * 1.2 * s, y + 0.10 * s)), th * 1.1)


PX = 1.64e3
def nwine(st, w, h):                                               # 1.25 x 1.06 m, u 0 = the front edge, v 0 = the hem
    T = Tiled(st, w * 9, h * 9); corner(T, 0.052 * PX, 0.050 * PX, 0.175 * PX, 1, 5.0); vine(T, 0.078 * PX, 0.200 * PX, 0.27 * PX, 1, 4.2, 0.20)
    scroll_band(T, 0.31 * PX, 1.25 * PX, 0.078 * PX, 0.034 * PX, 0.188 * PX, 3.8)


PC = 1.92e3
def nplum(st, w, h):                                               # half the cape, 0.40 x 1.33 m, u 0 = its middle, v 0 = the hem
    T = Tiled(st, w * 9, h * 9); y = 0.050 * PC; acanthus(T, 0, y + 0.03 * PC, 0.165 * PC, 5, 0.36, 0.036); T.add([[0, y], [0, y + 0.10 * PC]], 4.5)
    for r, cx, cy, k in ((0.026, 0.036, 0.034, 1), (0.020, 0.083, 0.026, -1), (0.021, 0.050, 0.085, -1), (0.015, 0.122, 0.020, 1), (0.011, 0.150, 0.014, -1)):
        T.add(spiral(cx * PC, y + cy * PC, r * PC, -H, 1.5, k), [4.6, 4.2, 2.8])
        for g in (0.1, 0.9, 1.7, 2.6):
            leaf(T, (cx + r * np.cos(g)) * PC, y + (cy + r * np.sin(g)) * PC, g, r * 0.95 * PC, 8.5)
    T.add(bez((0, y), (0.06 * PC, y - 2), (0.12 * PC, y + 2), (0.17 * PC, y + 0.012 * PC)), 4.4)
    corner(T, 0.355 * PC, 0.055 * PC, 0.115 * PC, -1, 4.2); vine(T, 0.330 * PC, 0.165 * PC, 0.19 * PC, -1, 3.8)


def npanel(st, w, h):                                              # 0.28 x 0.50 m, the middle is the front line
    T = Tiled(st, w * 9, h * 9); p = w / 0.28; c = w / 2; T.add([[c, 0], [c, h]], 3.2)
    for i, z in enumerate(np.arange(0.012, 0.49, 0.082)):
        y = z * p; b = 0.034 if i % 2 else 0.028
        acanthus(T, c, y + 0.022 * p, 0.056 * p, 4, 0.40, 0.055)
        for k in (1, -1):
            T.add(bez((c, y), (c + k * 0.03 * p, y + 0.005 * p), (c + k * 0.055 * p, y + 0.02 * p), (c + k * (0.045 + b * 0) * p, y + 0.052 * p)), [5.2, 5, 4])
            T.add(spiral(c + k * 0.028 * p, y + 0.036 * p, 0.016 * p, H - k * H, 1.4, -k), 4.2); T.add(spiral(c + k * 0.072 * p, y + 0.040 * p, b * 0.62 * p, H + k * H, 1.5, k), 4.6)
            for g, r in ((0.3, 0.024), (1.0, 0.026), (1.7, 0.022)):
                leaf(T, c + k * 0.050 * p, y + 0.050 * p, H - k * (g - 0.6), r * p, 7.5)
            frond(T, bez((c + k * 0.072 * p, y + 0.012 * p), (c + k * 0.10 * p, y + 0.0 * p), (c + k * 0.125 * p, y + 0.03 * p), (c + k * 0.112 * p, y + 0.075 * p)), 5, 0.016 * p, 6, 4)


def line(st, w, *ys, th=5):
    for y in ys:
        st.add(np.column_stack([np.linspace(-20, w + 20, 200), np.full(200, float(y))]), th)
def b_hem(st, w, h):
    T = Tiled(st, w, h * 9); line(st, w, 10, 36, h - 36, h - 10, th=6); n = 10; p = w / n; m = h / 2
    for i in range(n):
        x = (i + 0.5) * p
        for k in (1, -1):
            T.add([[x - k * p / 2, 48], [x + k * p / 2, h - 48]], 5); T.add([[x - k * p / 2 + k * 18, 48], [x, m - 24]], 3); T.add([[x + k * p / 2 - k * 18, h - 48], [x, m + 24]], 3)
        for g in range(8):
            leaf(T, i * p, m, g * np.pi / 4, 44 if g % 2 else 58, 9)
        for g in range(4):
            leaf(T, x, m, g * H + np.pi / 4, 26, 8)
        for y, s in ((58, 1), (h - 58, -1)):
            for g in (-0.7, 0, 0.7):
                leaf(T, x, y, s * H + g, 30, 7)
def b_band(st, w, h):
    line(st, w, 12, h - 12, th=11); line(st, w, 40, h - 40, th=4); knot_band(st, 0, w, h / 2 - 20, 42, 170.67, 8); knot_band(st, 0, w, h / 2 + 20, 42, 170.67, 8)
def b_gold(st, w, h):
    T = Tiled(st, w, h * 9); line(st, w, 10, h - 10, th=9); line(st, w, 34, h - 34, th=4); scroll_band(T, 0, w, h / 2, 74, 256, 6.5)
    for i in range(16):
        T.add(ring_pts(i * 128, h / 2 + (30 if i % 2 else -30), 9), 5)
def ring_pts(x, y, r):
    t = np.linspace(0, 2 * np.pi, 24); return np.column_stack([x + r * np.cos(t), y + r * np.sin(t)])
def b_wine(st, w, h):
    T = Tiled(st, w, h * 9); n = 8; p = w / n
    for i in range(n):
        x = (i + 0.5) * p; acanthus(T, x, 40, 190, 4, 0.34, 0.045); T.add([[x, 0], [x, 90]], 5)
        for k in (1, -1):
            T.add(spiral(x + k * 62, 45, 30, H + k * H, 1.5, k), 5); leaf(T, x + k * 40, 80, H - k * 0.7, 60, 9); T.add(bez((x, 6), (x + k * 20, 4), (x + k * 50, 2), (x + k * 92, 40)), 5)


def bands():
    got = []; real = tk.write; tk.write = lambda d, name, *m: got.append(m)
    for i, (fn, g, t, pile) in enumerate(((b_hem, NAVY * 0.8, WOVEN, "silk"), (b_band, np.array([0.075, 0.052, 0.040]), GOLD, "silk"), (b_gold, GOLD * 0.40, GOLD * 1.05, "silk"), (b_wine, WINE, GOLD, "velvet"))):
        tk.embroidery(D, "x", 2048, 256, fn, g, t, pile, 700 + i)
    col, nrm, occ, ro, me = [np.concatenate([g[k] for g in got], 0) for k in range(5)]; me[512:768] = 0.55 + 0.2 * (me[512:768] > 0.2); ro[512:768] = np.clip(ro[512:768], 0.42, 0.58); real(D, "nbands", col, nrm, occ, ro, me); tk.write = real


JOBS = {"damask": lambda: tk.embroidery(D, "damask", 1024, 1312, damask, NAVY, WOVEN, "silk", 610), "nwine": lambda: tk.embroidery(D, "nwine", 2048, 1744, nwine, WINE, GOLD, "velvet", 620),
        "nplum": lambda: tk.embroidery(D, "nplum", 768, 2560, nplum, PLUM, GOLD, "velvet", 630), "npanel": lambda: tk.embroidery(D, "npanel", 768, 1372, npanel, NAVY, GOLD, "silk", 640), "nbands": bands}
def calm():
    """after texkit: velvet without strong clouds, in the tone of nwine; duller shoe leather"""
    import bpy
    def px(n):
        i = bpy.data.images.load(f"{D}/{n}.png"); a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); return a.reshape(i.size[1], i.size[0], -1)[..., :3].astype(float)
    v, g = px("velvet_col"), np.median(px("nwine_col").reshape(-1, 3), 0); m = v.reshape(-1, 3).mean(0); tk.save((m + (v - m) * 0.45) * (g / m), f"{D}/velvet_col.png"); o = px("leather_orm"); o[..., 1] = np.maximum(o[..., 1], 0.62); tk.save(o, f"{D}/leather_orm.png")


JOBS2 = {**JOBS, "calm": calm}
for n in ONLY or JOBS:
    JOBS2[n](); print("SHEET", n, flush=True)
