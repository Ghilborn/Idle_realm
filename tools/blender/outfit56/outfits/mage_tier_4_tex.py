"""Sheets of mage_tier_4: blender -b --factory-startup --python-exit-code 1 --python outfits/mage_tier_4_tex.py -- <tex dir> [sheet ...]
All drawings are in millimetres, y up from the lower edge of the sheet; the garment script lays its UVs over the same millimetres."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from texkit import *
import texkit as T

INDIGO, PURPLE, HIDE_, DUSK = (np.array(c) for c in ((0.118, 0.111, 0.158), (0.160, 0.100, 0.146), (0.140, 0.110, 0.122), (0.142, 0.112, 0.145)))
THREAD, BRASS, MUD = np.array((0.43, 0.345, 0.215)), np.array((0.33, 0.255, 0.145)), np.array((0.215, 0.165, 0.125))


class Pen:
    """strokes in millimetres, moved by (x0, y0)"""
    def __init__(s, st, k, x0=0.0, y0=0.0, th=1.1):
        s.st, s.k, s.o, s.th = st, k, np.array([x0, y0], float), th

    def at(s, x, y):
        return Pen(s.st, s.k, s.o[0] + x, s.o[1] + y, s.th)

    def line(s, pts, th=None, close=False):
        p = np.asarray(pts, float); p = np.vstack([p, p[:1]]) if close else p; w = np.asarray(s.th if th is None else th, float) * s.k; s.st.add((p + s.o) * s.k, w)

    def ring(s, x, y, r, th=None, a0=0, a1=360):
        a = np.radians(np.linspace(a0, a1, max(14, int(abs(a1 - a0) / 4)))); s.line(np.column_stack([x + r * np.cos(a), y + r * np.sin(a)]), th)

    def star(s, x, y, r, n, inner=0.45, th=None, rot=90):
        a = np.radians(rot + np.arange(2 * n) * 180 / n); q = np.where(np.arange(2 * n) % 2 == 0, r, r * inner); s.line(np.column_stack([x + q * np.cos(a), y + q * np.sin(a)]), th, True)

    def poly(s, x, y, r, n, step=1, th=None, rot=90):
        a = np.radians(rot + np.arange(n) * step * 360 / n); s.line(np.column_stack([x + r * np.cos(a), y + r * np.sin(a)]), th, True)

    def curl(s, x, y, r, a0, turns, hand=1, th=None):
        w = s.th if th is None else th; s.line(spiral(x, y, r, np.radians(a0), turns, hand), [w, w, w * 0.7])

    def moon(s, x, y, r, up=1, th=None):
        a = np.radians(np.linspace(-215, 35, 60)); s.line(np.column_stack([x + r * np.cos(a), y + up * r * np.sin(a)]), th)
        e = np.array([np.cos(a[-1]), np.sin(a[-1])]) * r; q = np.hypot(e[0], e[1] - 0.42 * r); b0 = np.arctan2(e[1] - 0.42 * r, e[0]); b = np.linspace(b0, -np.pi - b0, 50)
        s.line(np.column_stack([x + q * np.cos(b), y + up * (0.42 * r + q * np.sin(b))]), th)

    def sign(s, x, y, h, rng, rot=0.0, th=None):
        """an invented angular sign h high"""
        w = 0.36 * h; H = h / 2; L = []; k = rng.integers(0, 7)
        L.append([(0, -H), (0, H)]) if k != 4 else L.extend([[(-w * .6, -H), (-w * .6, H * .5)], [(w * .6, -H * .5), (w * .6, H)]])
        if k in (0, 5): L.append([(-w, H * .75), (0, H * .15), (w, H * .75)])
        if k in (1, 4): L.append([(-w, H * .1), (w, H * .1)]); L.append([(-w * .8, -H * .75), (w * .8, -H * .75)])
        if k in (2, 6): L.append([(-w, -H * .85), (w, -H * .85)]); L.append([(-w, H * .3), (w, H * .3)])
        if k == 3: L.append([(-w, H * .1), (0, H * .7), (w, H * .1), (0, -H * .5), (-w, H * .1)])
        if k in (5, 6): L.append([(-w * .8, -H * .2), (0, -H * .6), (w * .8, -H * .2)])
        if k == 1: L.append([(-w * .7, H * .1), (0, H * .8), (w * .7, H * .1)])
        a = np.radians(rot); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        for q in L:
            s.line(np.array(q) @ R + (x, y), th)

    def band(s, p0, p1, kind, amp, period, th=None, rng=None, up=None):
        """vine, knot or signs from p0 to p1; up = turn of the signs in degrees (default: along the band)"""
        p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); t = (p1 - p0) / L; n = np.array([-t[1], t[0]]); w = s.th if th is None else th
        if kind == "sign":
            m = max(1, int(L / period)); a = np.degrees(np.arctan2(t[1], t[0])) if up is None else up
            for i in range(m):
                q = p0 + t * L * (i + .5) / m; s.sign(q[0], q[1], amp * 2, rng, a, w)
            return
        sub = Strokes(); (scroll_band if kind == "vine" else knot_band)(sub, 0, L, 0, amp, period, w)
        for p, ww in zip(sub.p, sub.w):
            s.line(p0 + p[:, :1] * t + p[:, 1:] * n, ww)

    def scrolls(s, x0, y0, x1, y1, r, rng, th=None, keep=None):
        """a field of paired curls"""
        nx, ny = max(1, int((x1 - x0) / (2.05 * r))), max(1, int((y1 - y0) / (2.0 * r)))
        for i in range(nx):
            for j in range(ny):
                x = x0 + (x1 - x0) * (i + .5) / nx; y = y0 + (y1 - y0) * (j + .5) / ny; h = 1 if (i + j) % 2 else -1; q = r * rng.uniform(.82, .98)
                if keep is None or keep(x, y):
                    s.curl(x, y, q, 90 + 90 * h, 1.45, h, th); s.line([(x + h * q, y), (x + h * q * 1.25, y + q * .7), (x + h * q * .8, y + q * 1.2)], th); s.ring(x - h * q * .95, y + q * .95, q * .10, th)

    def frame(s, x0, y0, x1, y1, insets, th=None):
        for i in insets:
            s.line([(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i)], th, True)


def paint(h, w, base, other, seed, share=0.55):
    """one cloth colour drifting softly toward another"""
    m = np.clip(0.5 + 0.42 * fbm(h, w, min(h, w) / 9, seed, 3), 0, 1)[..., None] * share; return np.asarray(base) * (1 - m) + np.asarray(other) * m


def sheet(d, name, wmm, hmm, k, draw=None, ground=None, dirt=0.0, dirt_h=0.12, seed=1, leathery=0.0, smooth=None):
    h, w = int(round(hmm * k)), int(round(wmm * k)); Y = np.mgrid[0:h, 0:w][0] / h; X = np.mgrid[0:h, 0:w][1]
    f = noise(h, w, 0.9, seed + 4) ; big = fbm(h, w, 60, seed + 1, 3); wv = np.sin(2 * np.pi * (X + Y * h) / 6); cr = fbm(h, w, 9, seed + 2, 3)
    t = 0.05 * f + 0.05 * wv * (1 - leathery) + 0.05 * big + 0.03 * cr; g = ground(h, w) if callable(ground) else np.broadcast_to(ground, (h, w, 3)); col = g * (1 + 1.5 * t)[..., None]
    if dirt:
        q = dirt * sstep(dirt_h, 0.0, Y + 0.035 * big); col = lerp(col, MUD * (1 + t)[..., None], q)
    m = np.zeros((h, w)); z = m
    if draw:
        s = Strokes(); draw(Pen(s, k)); J = np.random.default_rng(1); s.p = [q + J.uniform(-0.15, 0.15, q.shape) for q in s.p]; m, z = s.raster(h, w); worn = np.clip(1.02 - 0.22 * np.clip(fbm(h, w, 25, seed + 8, 3), 0, 2), 0.55, 1); m = m * worn
        col = col * (1 - 0.40 * np.clip(gaussian_filter(m, 1.6 * k) - m, 0, 1))[..., None]; col = lerp(col, ramp(THREAD * 0.34, THREAD, THREAD * 1.55, (z - 0.55) * 1.6 + 0.08 * f), m)
    rough = np.clip(0.90 - 0.12 * leathery + 0.05 * f - 0.42 * m, 0.35, 1); metal = 0.45 * m
    if smooth is not None:                                     # brass areas
        b = smooth(h, w); metal = np.maximum(metal, 0.75 * b); rough = rough * (1 - b) + 0.48 * b
    write(d, name, np.clip(col, 0, 1), normal_map((0.10 * wv * (1 - leathery) + 0.06 * f + 0.25 * cr) * (1 - m) + 1.5 * z * m, 1.2), np.ones((h, w)), rough, metal); print("made", name, w, h)


def tile_indigo(d): sheet(d, "indigo", 500, 500, 2.048, None, lambda h, w: paint(h, w, INDIGO, PURPLE, 31, 0.35), seed=30)
def tile_purple(d): sheet(d, "purple", 500, 500, 2.048, None, lambda h, w: paint(h, w, PURPLE, INDIGO, 41, 0.35), seed=40)
def under(d): sheet(d, "under", 500, 1100, 1.6, None, lambda h, w: paint(h, w, DUSK, INDIGO, 51, 0.5), dirt=0.62, dirt_h=0.20, seed=50)


def cape(d):
    """1000 x 1430, her back; the middle is x 500, y 0 = the tip at the hem"""
    g = np.random.default_rng(5)
    def draw(p):
        c = p.at(500, 0); t = 1.45; fine = 1.05
        c.ring(0, 1090, 135, t); c.ring(0, 1090, 126, fine)                                             # the sun
        c.star(0, 1090, 98, 16, 0.76, t); c.ring(0, 1090, 70, t); c.ring(0, 1090, 63, fine); c.ring(0, 1090, 40, t); c.star(0, 1090, 38, 8, 0.55, fine); c.poly(0, 1090, 22, 3, 1, fine); c.poly(0, 1090, 22, 3, 1, fine, 270); c.ring(0, 1090, 8, fine)
        for i in range(24):
            a = np.radians(i * 15 + 7.5); c.sign(52 * np.cos(a), 1090 + 52 * np.sin(a), 11, g, np.degrees(a) - 90, 0.7)
        for x, y in ((-130, 1090), (130, 1090), (0, 960), (0, 1222)):
            c.ring(x, y, 19, t); c.ring(x, y, 13, fine); c.sign(x, y, 16, g, 0, fine)
        c.ring(0, 795, 142, t); c.ring(0, 795, 124, t); c.poly(0, 795, 122, 7, 3, t); c.ring(0, 795, 52, t); c.ring(0, 795, 46, fine); c.ring(0, 795, 24, fine); c.moon(0, 795, 15, 1, fine)      # the star of seven points
        for i in range(36):
            a = np.radians(i * 10 + 5); c.sign(133 * np.cos(a), 795 + 133 * np.sin(a), 11, g, np.degrees(a) - 90, 0.7)
        for x, y in ((-133, 795), (133, 795), (0, 662), (0, 928)):
            c.ring(x, y, 19, t); c.ring(x, y, 13, fine); c.sign(x, y, 16, g, 0, fine)
        c.ring(0, 318, 56, t); c.ring(0, 318, 49, fine); c.ring(0, 318, 30, t); c.star(0, 318, 22, 4, 0.34, t); c.star(0, 318, 12, 4, 0.5, fine, 135)      # the compass by the hem
        for a in (0, 90, 180, 270):
            u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); n = np.array([-u[1], u[0]]); o = np.array([0, 318]); c.line([o + u * 36, o + u * 58 + n * 8, o + u * 88, o + u * 58 - n * 8], t, True)
        for y0, y1 in ((640, 430),):
            c.line([(0, y0), (0, y1 - 20)], fine)
        for y, q in ((625, "s"), (590, "d"), (550, "x"), (512, "d"), (470, "x"), (432, "d")):
            c.star(0, y, 13, 5, 0.42, fine) if q == "s" else (c.line([(0, y - 13), (6, y), (0, y + 13), (-6, y)], fine, True) if q == "d" else [c.line([(-9 * np.cos(b), y - 9 * np.sin(b)), (9 * np.cos(b), y + 9 * np.sin(b))], fine) for b in np.radians((30, 90, 150))])
        for r, a0, a1 in ((225, 200, 340), (300, 190, 350), (308, 190, 350), (430, 215, 325)):              # wide arcs with signs, and the rays between
            c.ring(0, 795, r, fine if r != 300 else t, a0, a1)
        for r, n, h in ((263, 15, 24), (369, 17, 24)):
            for i in range(n):
                a = np.radians(202 + 136 * (i + .5) / n)
                if abs(np.cos(a)) * r > 26: c.sign(r * np.cos(a), 795 + r * np.sin(a), h, g, np.degrees(a) + 90, fine)
        for a in (208, 224, 241, 257, 283, 299, 316, 332):
            u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); c.line([(0 + u[0] * 142, 795 + u[1] * 142), (u[0] * 470, 795 + u[1] * 470)], fine); q = u * 338 + (0, 795); c.line([q + (0, 12), q + (7, 0), q + (0, -12), q + (-7, 0)], fine, True)
        for s in (-1, 1):
            c.ring(s * 195, 420, 30, t); c.ring(s * 195, 420, 23, fine); c.sign(s * 195, 420, 26, g, 0, fine); c.ring(s * 215, 930, 24, fine); c.moon(s * 215, 930, 14, 1, fine); c.ring(0, 1090, 215, fine, 0 if s > 0 else 180, s * 38 if s > 0 else 142); c.ring(0, 1090, 215, fine, -40 if s > 0 else 180, 0 if s > 0 else 220)
            for i in range(9):
                a = np.radians(-38 + i * 9.5); c.sign(s * 180 * np.cos(a), 1090 + 180 * np.sin(a), 15, g, s * (np.degrees(a) - 90), fine)
            for x, y, r, a0, h in ((300, 215, 34, 200, 1), (352, 290, 26, 230, -1), (290, 300, 22, 0, -1), (385, 205, 30, 160, -1), (255, 175, 24, 20, 1), (350, 365, 18, 200, 1)):      # corner scrolls
                c.curl(s * x, y, r, a0 if s > 0 else 180 - a0, 1.4, h * s, t)
            c.line([(s * 235, 150), (s * 300, 180), (s * 350, 245), (s * 372, 330), (s * 368, 420)], t)
            for i in range(5):
                c.sign(s * (52 + 27 * i), 212 + 5 * i, 24, g, -s * 8, t)
            a = np.linspace(0, 1, 30); c.line(np.column_stack([s * (6 + 95 * a ** 1.7), 205 - 125 * np.sin(np.pi / 2 * a) ** 2]), t); c.curl(s * 80, 96, 20, 270, 1.4, s, t); c.line([(0, 212), (s * 22, 130), (0, 62)], t); c.line([(0, 190), (s * 45, 72)], fine)
        c.line([(0, 235), (0, 60)], t)
    sheet(d, "cape", 1000, 1430, 2.0, draw, lambda h, w: paint(h, w, INDIGO * 0.97, PURPLE, 61, 0.55), dirt=0.40, dirt_h=0.17, seed=60)


def tabard(d):
    """190 x 960, y 0 = its point"""
    g = np.random.default_rng(6)
    def draw(p):
        t, fine = 1.1, 0.8; W, H, D = 190, 960, 92
        for i, w in ((3, 1.6), (9, fine), (30, fine), (35, 1.3)):
            q = i * 0.45; p.line([(i, H), (i, D + q), (W / 2, i * 1.4), (W - i, D + q), (W - i, H)], w)
        for s in (0, 1):
            x = 19.5 if s == 0 else W - 19.5; p.band((x, 105), (x, 955), "sign", 6.5, 17, 0.8, g, 0); p.band((x + (4 if s == 0 else -4), 88), (W / 2 + (-9 if s == 0 else 9), 31), "sign", 6.5, 17, 0.8, g, 0)
        c = p.at(W / 2, 0); c.moon(0, 492, 32, 1, 1.3); c.moon(0, 425, 30, 1, 1.3); c.line([(0, 545), (0, 505)], fine); c.star(0, 552, 11, 4, 0.35, t); c.line([(0, 462), (0, 448)], fine); c.line([(0, 395), (0, 215)], fine)
        for y, k in ((378, 0), (342, 1), (305, 0), (272, 2), (238, 1)):
            c.line([(0, y - 13), (7, y), (0, y + 13), (-7, y)], t, True) if k == 0 else [c.line([(-r * np.cos(b), y - r * np.sin(b)), (r * np.cos(b), y + r * np.sin(b))], fine) for r in (8 + k * 2,) for b in np.radians((30, 90, 150))]
        c.ring(0, 152, 41, 1.3); c.ring(0, 152, 35, fine); c.ring(0, 152, 22, t); c.star(0, 152, 17, 4, 0.34, t); c.star(0, 152, 9, 4, 0.5, fine, 135)
        for a in (0, 90, 180, 270):
            u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); n = np.array([-u[1], u[0]]); o = np.array([0, 152]); c.line([o + u * 24, o + u * 41 + n * 5, o + u * 54, o + u * 41 - n * 5], fine, True)
        for s in (-1, 1):
            c.line([(s * 52, 330), (s * 5, 212)], fine); c.line([(s * 50, 250), (s * 50, 300)], fine); c.curl(s * 36, 212, 11, 90, 1.3, s, fine); c.curl(s * 40, 96, 10, 90, 1.3, -s, fine); c.line([(s * 14, 205), (0, 232)], fine)
            for y in range(600, 940, 85):
                c.curl(s * 20, y, 15, 270, 1.4, s, t); c.curl(s * 26, y + 38, 11, 90, 1.3, -s, fine)
        c.line([(0, 575), (0, 945)], fine)
    sheet(d, "tabard", 190, 960, 2.7, draw, lambda h, w: paint(h, w, INDIGO, PURPLE, 71, 0.30), dirt=0.30, dirt_h=0.10, seed=70)


def robe(d):
    """960 x 960, half the robe: x 0 = its front edge, y 0 = its hem; the other half is its mirror"""
    g = np.random.default_rng(7)
    def draw(p):
        t, fine = 1.2, 0.9
        for i, w in ((3, 1.7), (10, fine), (42, fine), (48, 1.4)):
            p.line([(i, 958), (i, i), (958, i)], w)
        p.band((26, 60), (26, 955), "vine", 12, 46, 0.9); p.band((55, 26), (955, 26), "sign", 9.5, 27, 1.0, g, 0)
        for x, y, r, a0, h in ((92, 92, 32, 200, 1), (152, 100, 27, 180, -1), (88, 168, 28, 250, -1), (120, 232, 24, 200, 1), (82, 290, 20, 260, -1), (205, 88, 24, 160, 1), (150, 170, 20, 20, 1), (250, 76, 16, 170, -1), (92, 350, 15, 200, 1)):
            p.curl(x, y, r, a0, 1.45, h, t)
        p.line([(62, 62), (70, 200), (105, 300), (98, 420)], t); p.line([(62, 62), (180, 72), (290, 66)], t); p.line([(62, 62), (125, 135), (165, 215)], t)
        for x0 in (400, 640, 880):
            q = p.at(x0, 0)
            for s in (-1, 1):
                q.curl(s * 26, 85, 24, 90 - s * 90, 1.4, -s, t); q.curl(s * 58, 78, 18, 90 - s * 90, 1.4, s, t); q.curl(s * 17, 135, 16, 90 - s * 90, 1.4, s, t)
            q.line([(0, 52), (0, 205)], t); q.star(0, 215, 11, 4, 0.35, fine)
    sheet(d, "robe", 960, 960, 1.75, draw, lambda h, w: paint(h, w, INDIGO, PURPLE, 81, 0.40), dirt=0.35, dirt_h=0.10, seed=80)


def stole(d):
    """four strips of 60 x 860, y 0 = the point: her left stole, her right stole, short front band, short back band; lowest 80 (36 for the short ones) = the brass tip"""
    g = np.random.default_rng(8); tip = (82, 82, 40, 40)
    def draw(p):
        for j in range(4):
            q = p.at(60 * j, 0); h = tip[j]; a = 26
            for i, w in ((2.5, 1.7), (8, 0.8)):
                q.line([(i, 860), (i, a + i * .4), (30, i * 1.3), (60 - i, a + i * .4), (60 - i, 860)], w)
            q.line([(2, h), (58, h)], 1.6); q.line([(2, h + 5), (58, h + 5)], 0.8)
            y = h + 34; k = 0; big = 31 if j < 2 else 27
            while y < 850:
                if j < 2 and k == 0: q.ring(30, y, 15, 1.2); q.star(30, y, 13, 4, 0.4, 0.9)
                elif k % 9 == 5: q.ring(30, y, 12, 1.2); q.line([(30, y - 17), (30, y + 17)], 1.1)
                elif k % 9 == 7: q.poly(30, y - 3, 15, 3, 1, 1.2)
                else: q.sign(30, y, big, g, 0, 1.3)
                y += 45 if j < 2 else 40; k += 1
            if j < 2: q.line([(30, 14), (47, 45), (30, 74), (13, 45)], 1.1, True); q.line([(30, 25), (39, 45), (30, 63), (21, 45)], 0.9, True); q.line([(13, 45), (47, 45)], 0.9); q.line([(30, 14), (30, 74)], 0.9)
            else: q.line([(30, 10), (42, 25), (30, 36), (18, 25)], 1.0, True)
    def area(h, w):
        Y, X = np.mgrid[0:h, 0:w] / (h / 860); return (Y < np.array(tip)[np.clip((X // 60).astype(int), 0, 3)]).astype(float)
    sheet(d, "stole", 240, 860, 3.0, draw, lambda h, w: lerp(paint(h, w, PURPLE * 1.04, INDIGO, 91, 0.22), np.broadcast_to(BRASS * 0.75, (h, w, 3)), area(h, w)), seed=90, smooth=lambda h, w: area(h, w) * 0.6)


def bands(d):
    """six running bands, each 1024 x 128 mm: signs on indigo, signs on purple, vine on indigo, vine on purple, dense vine on hide, knot on hide"""
    g = np.random.default_rng(9); gr = (INDIGO, PURPLE, INDIGO * .9, PURPLE, HIDE_, HIDE_)
    def draw(p):
        for j in range(6):
            q = p.at(0, 128 * j)
            for y, w in ((8, 5.0), (22, 2.2), (106, 2.2), (120, 5.0)):
                q.line([(-10, y), (1034, y)], w)
            if j < 2: q.band((0, 64), (1024, 64), "sign", 27, 64, 3.2, g, 90 if j else 0)
            elif j == 5: q.band((0, 64), (1024, 64), "knot", 26, 146, 3.4)
            else: q.band((0, 64), (1024, 64), "vine", 38, 146, 2.7 if j < 4 else 3.1)
    sheet(d, "bands", 1024, 768, 2.0, draw, lambda h, w: np.array(gr)[np.clip((np.mgrid[0:h, 0:w][0] * 6 // h), 0, 5)], seed=100)


def plates(d):
    """700 x 512. x, y, width, height of its cells in CELLS (also in the outfit script)"""
    g = np.random.default_rng(10); reg = np.array
    def draw(p):
        t = 1.15; f = 0.85
        q = p.at(0, 0)                                          # A collar plate, half: x 0 = front middle, 400 = back middle; y 0 = lower edge
        for y, w in ((8, 1.5), (30, f), (35, t), (142, t), (150, f)): q.line([(0, y), (400, y)], w)
        q.band((0, 19), (400, 19), "vine", 8, 33, f); q.band((0, 159), (400, 159), "vine", 6, 26, 0.75)
        for x in (0, 400):
            s = 1 if x == 0 else -1; q.ring(x, 88, 20, 1.4); q.ring(x, 88, 13, t); q.star(x, 88, 11, 6, 0.5, f); a = np.linspace(0, 1, 30); q.line(np.column_stack([x + s * 34 * np.sin(np.pi * a), 40 + 98 * a]), t); q.line(np.column_stack([x + s * 27 * np.sin(np.pi * a), 46 + 86 * a]), f); q.line([(x, 40), (x, 66)], t); q.line([(x, 110), (x, 138)], t)
        q.scrolls(48, 40, 352, 138, 17, g, t)
        q = p.at(0, 170); q.frame(0, 0, 240, 130, (5, 20, 25), t); q.band((14, 12.5), (226, 12.5), "vine", 5.5, 24, 0.75); q.band((14, 117.5), (226, 117.5), "vine", 5.5, 24, 0.75); q.scrolls(28, 28, 212, 102, 13.5, g, t)      # B big shoulder plate
        q = p.at(0, 305); q.frame(0, 0, 240, 70, (4, 13), t); q.scrolls(16, 14, 224, 56, 13, g, t)                                      # C lames
        q = p.at(245, 170); q.frame(0, 0, 90, 220, (4, 15, 19), t); q.band((9.5, 20), (9.5, 200), "sign", 3.6, 11, 0.7, g, 0); q.band((80.5, 20), (80.5, 200), "sign", 3.6, 11, 0.7, g, 0); q.line([(45, 195), (68, 110), (45, 25), (22, 110)], t, True); q.line([(45, 170), (58, 110), (45, 50), (32, 110)], f, True); q.line([(45, 195), (45, 25)], f); q.star(45, 110, 12, 4, 0.4, f)
        for s in (-1, 1): q.curl(45 + s * 15, 178, 9, 90, 1.3, s, f); q.curl(45 + s * 15, 42, 9, 270, 1.3, -s, f)
        for x0, y0, kind in ((400, 0, "in"), (400, 135, "out")):                    # F inside, E outside of the flared collar, half: x 0 = front end, 300 = back middle; y 130 = top edge
            q = p.at(x0, y0)
            for y, w in ((125, 1.6), (119, f), (96, f), (91, t)): q.line([(8, y), (300, y)], w)
            q.band((14, 107.5), (298, 107.5), "sign" if kind == "in" else "vine", 7, 20 if kind == "in" else 32, 0.9, g, 0); q.line([(8, 0), (8, 125)], 1.4); q.line([(14, 0), (14, 91)], f)
            if kind == "out":
                a = np.linspace(0, 1, 30); q.line(np.column_stack([300 - 26 * np.sin(np.pi * a), 22 + 64 * a]), t); q.ring(300, 58, 12, t); q.line([(300, 10), (300, 88)], t); q.curl(258, 66, 18, 0, 1.4, 1, t); q.curl(228, 76, 11, 0, 1.3, -1, f); q.line([(290, 40), (262, 46), (232, 62)], f); q.star(190, 62, 7, 4, .35, f); q.star(150, 72, 6, 4, .35, f)
            else:
                q.scrolls(30, 45, 290, 84, 15, g, f)
        q = p.at(340, 270); q.line([(0, 4), (360, 4)], 1.6); q.line([(0, 46), (360, 46)], 1.6); q.line([(0, 10), (360, 10)], f); q.line([(0, 40), (360, 40)], f); q.band((0, 25), (360, 25), "vine", 11, 45, t)      # G belt, 50 high
        q = p.at(340, 325)                                      # H standing collar, half: x 0 = its front end
        for i, w in ((3, 1.6), (9, f), (18, f)): q.line([(i, 0), (i, 70 - i), (360, 70 - i)], w)
        q.scrolls(24, 6, 356, 48, 14, g, f)
        q = p.at(340, 400); q.line([(5, 4), (50, 106), (95, 4)], 1.6); q.line([(18, 4), (50, 80), (82, 4)], t); q.line([(50, 104), (50, 10)], f); q.line([(50, 14), (60, 34), (50, 58), (40, 34)], t, True)      # I brow ornament, 100 x 110
        for s in (-1, 1): q.curl(50 + s * 16, 16, 9, 90, 1.3, s, f)
    def ground(h, w):
        G = np.broadcast_to(HIDE_, (h, w, 3)).copy(); k = h / 512
        for x, y, a, b, c in ((400, 0, 300, 132, PURPLE * 1.05), (400, 135, 300, 132, INDIGO), (340, 325, 360, 72, INDIGO), (340, 400, 100, 112, INDIGO)):
            G[int(y * k):int((y + b) * k), int(x * k):int((x + a) * k)] = c
        return G
    sheet(d, "plates", 700, 512, 3.4, draw, ground, seed=110, leathery=0.7)


def emblem(d):
    """260 x 360, the breast: x 130 = the middle, y 0 = z 1.16. The crossing edges run from x +-115 at the top to +-42 at y 60"""
    g = np.random.default_rng(12); edge = lambda y: np.interp(y, [0, 60, 330, 360], [30, 44, 112, 118])
    def draw(p):
        t, f = 1.1, 0.8; c = p.at(130, 0)
        for s in (-1, 1):
            for o, w in ((0, 1.7), (-5, f), (-25, f), (-30, 1.4)): c.line([(s * (edge(y) + o), y) for y in (0, 60, 330, 360)], w)
            c.band((s * (edge(62) - 15), 62), (s * (edge(332) - 15), 332), "vine", 7.5, 30, 0.85)
        y0 = 238; c.ring(0, y0, 25, 1.6); c.ring(0, y0, 19, 1.2); c.star(0, y0, 40, 12, 0.74, 1.2); c.star(0, y0, 15, 6, 0.5, 1.2); c.ring(0, y0, 5, 2.0); c.line([(0, y0 - 42), (0, 30)], t); c.line([(0, y0 + 40), (0, 335)], t)
        for s in (-1, 1):
            for x, y, r, h in ((22, 172, 13, 1), (17, 140, 11, -1), (24, 114, 10, 1), (13, 84, 8, -1), (56, 262, 13, 1), (40, 296, 14, -1), (18, 300, 9, 1), (50, 218, 10, -1), (62, 300, 11, 1)): c.curl(s * x, y, r, 90 + s * 90, 1.4, h * s, t if r > 9 else f)
            c.line([(0, 188), (s * 16, 160), (0, 122), (s * 11, 98), (0, 62)], t); c.line([(s * 27, y0 + 10), (s * 62, 285), (s * 72, 330)], f)
    def ground(h, w):
        Y, X = np.mgrid[0:h, 0:w] / (h / 360); e = edge(Y); x = np.abs(X - 130); b = ((x > e - 30) & (x < e + 6)).astype(float); G = lerp(paint(h, w, INDIGO, PURPLE, 121, 0.3), np.broadcast_to(PURPLE, (h, w, 3)), b); r = np.hypot(X - 130, Y - 238)
        return G + np.array([0.42, 0.36, 0.17]) * (np.exp(-(r / 17) ** 2) * 0.95 + 0.16 * np.exp(-(r / 42) ** 2))[..., None]
    sheet(d, "emblem", 260, 360, 3.6, draw, ground, seed=120)


FN = {"indigo": tile_indigo, "purple": tile_purple, "under": under, "cape": cape, "tabard": tabard, "robe": robe, "stole": stole, "bands": bands, "plates": plates, "emblem": emblem}
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    for n in a[1:] or FN:
        FN[n](a[0])
