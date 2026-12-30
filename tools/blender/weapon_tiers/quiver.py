"""Quiver, tiers 1-4, after reference_art/weapons/tiers/quiver.png: measured upright (row 0 the arrows, 480 the foot), then leant as it hangs on the back."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S, G, R = 0.00125, 240, 48  # R: the leather's radius


def on_round(v):
    """Lay a flat picture round the leather."""
    a, d = v[0] / (R * S), abs(v[1])
    return np.array([d * math.sin(a), math.copysign(d, v[1]) * math.cos(a), v[2]])


def start(t):
    return Sheet(f"quiver_t{t}", S, G, seed=t + 20)


def end(w):
    a = math.radians(12.6)
    c, s = math.cos(a), math.sin(a)
    w.place([[c, 0, s, -0.025], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])
    return w


def arrows(w, shaft, vane, nock, heads=None):
    for k, (x, y, top, lean) in enumerate(((-28, -6, 14, -5), (-13, 10, 2, -2), (2, -12, 10, 0), (17, 9, 4, 3), (31, -5, 20, 7))):
        w.tube([(w.X(x), w.X(y), w.Z(130)), (w.X(x + lean * 0.5), w.X(y), w.Z(70)), (w.X(x + lean), w.X(y), w.Z(top))], [(0, w.X(2.6)), (0.5, w.X(2.6)), (1, w.X(2.6))], shaft, n=3, seg=5)
        if heads and k in heads:
            w.slab(w.P((x + lean, top - 14), (x + lean + 8, top + 10), (x + lean + 3, top + 14), (x + lean - 3, top + 14), (x + lean - 8, top + 10)), w.X(4), "crude_iron" if w.t == 1 else "ember", y=w.X(y), bevel=w.X(1))
            if w.t == 1:
                continue
        f0, f1 = top + 10 + (12 if heads and k in heads else 0), top + 66
        m = vane[k % len(vane)] if isinstance(vane, tuple) else vane
        for turn in (0, 1):
            V = [(-1, f0 + 8), (-8, f0), (-10, f1 - 16), (-1, f1), (1, f1), (10, f1 - 16), (8, f0), (1, f0 + 8)]
            c = [(x + lean * (1 - (v - top) / 120), v, d) for d, v in V]
            P = [((w.X(a), w.X(y + d)) if turn else (w.X(a + d), w.X(y))) + (w.Z(v),) for a, v, d in c]
            th = w.X(0.8)
            off = (th, 0, 0) if turn else (0, th, 0)
            n = len(P)
            w.mesh([tuple(np.array(p) - off) for p in P] + [tuple(np.array(p) + off) for p in P], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, flat=True)
        if nock:
            w.turned([(top - 1, 3.4), (top + 5, 3.4)], nock, seg=6) if False else None


def strap(w, pts, mat, wide=8):
    w.tube([(w.X(x), 0, w.Z(y)) for x, y in pts], [(0, w.X(wide * 0.7)), (0.5, w.X(wide * 0.7)), (1, w.X(wide * 0.7))], "strap", n=len(pts) * 3, seg=6, squash=0.45)


def crude():
    w = start(1)
    w.turned([(478, 26), (470, 40), (440, 49), (390, 50), (330, 45), (270, 47), (200, 44), (176, 42), (156, 47), (138, 52), (134, 48), (160, 40), (170, 5)], "sack", seg=14, squash=0.88)
    w.warp = lambda v: on_round(v) * np.array([1, 0.88, 1])
    w.fine = True
    for x, y, a, b, m in ((-34, 268, 18, 34, "patch_green"), (30, 304, 20, 32, "patch_blue"), (-4, 330, 24, 40, "patch_red"), (-30, 400, 26, 36, "patch_green"), (26, 432, 26, 26, "cloth"), (14, 250, 22, 30, "patch_red")):
        rows = [(y - b * 0.8, a * 0.9), (y - b * 0.3, a), (y + b * 0.4, a * 0.92), (y + b * 0.8, a * 0.8)]
        w.patch(rows, m, w.X(52), thick=w.X(3), off=x)
        for k in range(5):  # stitches
            f = -0.7 + 0.35 * k
            for s in (1, -1):
                w.strokes([w.P((x + s * a * 0.82, y + f * b), (x + s * a * 1.12, y + f * b + 2))], w.X(52.5), w.X(1.6), "cord")
    w.fine, w.warp = False, None
    w.rope(176, 192, 46, 2, thick=2.6, squash=0.88)
    w.rope(396, 418, 51, 2, thick=2.6, squash=0.88)
    for s in (1, -1):
        w.bough([(0, 184), (s * 14, 200), (s * 9, 226)], 2.4, 1.6, "cord", y=-w.X(42), n=7, seg=5)
        w.bough([(0, 184), (s * 13, 176), (s * 3, 188)], 2.4, 2.0, "cord", y=-w.X(43), n=7, seg=5)
    strap(w, [(42, 190), (66, 230), (78, 300), (80, 380), (66, 416), (46, 408)], "sack")
    arrows(w, "old_wood", ("sack", "sack", "cloth", "sack", "cloth"), None, heads=(1, 3))
    return end(w)


def fleur(w, x, y, k, y0, mat):
    """A lily, k: its half height in steps."""
    w.ribbon([(x, y - k), (x, y - k * 0.35), (x, y + k * 0.3)], [(0, 0.5), (0.45, k * 0.24), (1, k * 0.07)], mat, y0, n=9)
    for s in (1, -1):
        w.ribbon([(x + s * k * 0.10, y + k * 0.28), (x + s * k * 0.34, y - k * 0.20), (x + s * k * 0.66, y - k * 0.36), (x + s * k * 0.76, y - k * 0.02), (x + s * k * 0.56, y + k * 0.06)], [(0, k * 0.06), (0.5, k * 0.15), (1, k * 0.05)], mat, y0, n=10)
        w.ribbon([(x, y + k * 0.36), (x + s * k * 0.20, y + k * 0.62), (x + s * k * 0.36, y + k * 0.56)], [(0, k * 0.08), (0.5, k * 0.08), (1, k * 0.02)], mat, y0, n=7)
    w.ribbon([(x, y + k * 0.36), (x, y + k * 0.84)], [(0, k * 0.09), (1, 0.4)], mat, y0, n=4)
    w.ribbon([(x - k * 0.34, y + k * 0.30), (x + k * 0.34, y + k * 0.30)], [(0, k * 0.07), (1, k * 0.07)], mat, y0, n=4)


def fine(t):
    w = start(t)
    sq = 0.88
    body = {2: "wood", 3: "wood", 4: "ebony"}[t]
    if t == 4:
        w.stone = "ember"
    w.turned([(478, 44), (474, 48), (300, 48), (122, 48), (116, 48), (118, 42), (150, 40), (152, 4)], body, seg=16, squash=sq)
    w.turned([(480, 40), (480, 50), (466, 51), (464, 47)], w.gold, seg=16, squash=sq)
    w.turned([(126, 47), (124, 51), (113, 51), (112, 44), (118, 42)], w.gold, seg=16, squash=sq)
    w.warp = lambda v: on_round(v) * np.array([1, sq, 1])
    d = w.X(48.8)
    w.fine = True
    # the cloth panel, pointed below, with a gold border
    for grow, m, y in ((4, w.gold, d), (0, {2: "royal", 3: "royal", 4: "night"}[t], d + 0.0006)):
        w.patch([(196 - grow, 16 + grow), (210, 34 + grow), (240, 44 + grow), (330, 44 + grow), (364, 40 + grow), (396, 14 + grow), (408 + grow, 1 + grow * 0.5)], m, y, thick=w.X(3))
    w.fine = False
    fleur(w, 0, 290, 38, d + 0.0014, w.gold if t < 4 else "lava")
    if t == 2:
        fleur(w, 0, 388, 13, d + 0.0014, w.gold)
    else:
        for s in (1, -1):
            for x, y, r, a in ((26, 224, 9, 0), (32, 256, 8, 2), (32, 326, 8, 3), (26, 352, 9, 5), (10, 372, 8, 1), (14, 212, 6, 4)):
                w.strokes([w.P(*scroll(s * x, y, r, 1.2, a, s))], d + 0.0012, w.X(1.8), w.gold)
            for x, y, r, a in ((16, 146, 9, 1), (36, 150, 8, 3), (18, 444, 9, 2), (38, 440, 8, 0), (56, 150, 8, 2), (58, 444, 8, 4), (60, 392, 8, 1)):
                w.strokes([w.P(*scroll(s * x, y, r, 1.2, a, s))], d + 0.0004, w.X(1.8), w.gold)
    for s in (1, -1):
        w.strokes([w.P((s * 4, 130), (s * 18, 134), (s * 34, 130), (s * 52, 136))], d, w.X(2.4), w.gold)
        w.strokes([w.P((s * 8, 462), (s * 24, 456), (s * 40, 462), (s * 58, 456))], d, w.X(2.4), w.gold)
        for x in (18, 40):
            w.patch([(414, s * x - 4, s * x + 4), (436, s * x - 4, s * x + 4)], w.gold, w.X(52.5), thick=w.X(4), cols=3)
    w.warp = None
    for y in (180, 425):  # belts
        w.turned([(y - 9, 49), (y - 8, 51), (y + 8, 51), (y + 9, 49)], "leather" if t < 4 else "red_leather", seg=16, squash=sq)
    w.jewel(0, 184, 9, 15, w.X(51 * sq + 1), w.X(4))
    w.jewel(0, 134, 5, 7, w.X(48 * sq + 1.5))
    w.jewel(0, 426, 5, 7, w.X(51 * sq + 1))
    if t == 4:  # horns over the mouth, a burning mark, runes down the sides
        for f in (1, -1):
            y = f * w.X(44)
            for s in (1, -1):
                w.bough([(0, 160), (s * 20, 150), (s * 40, 130), (s * 40, 104), (s * 30, 92)], 8, 0.7, "horn", y=y, n=12)
            w.slab(w.P((0, 176), (12, 160), (8, 144), (0, 136), (-8, 144), (-12, 160)), w.X(10), "horn", y=y, bevel=w.X(3))
        w.warp = lambda v: on_round(v) * np.array([1, sq, 1])
        w.runes([(s * 58, 226 + 18 * k) for s in (1, -1) for k in range(9)], (4, 6), d, wide=1.8, mat="lava")
        w.warp = None
    strap(w, [(46, 172), (62, 196), (78, 240), (70, 300), (58, 340), (66, 390), (62, 424), (46, 428)] if t == 2 else [(46, 172), (66, 200), (80, 250), (72, 310), (58, 350), (68, 396), (62, 426), (46, 430)], "leather" if t < 4 else "red_leather")
    w.rope(330, 344, 6, 2, thick=2, mat=w.gold, x=60)
    arrows(w, "wood" if t < 4 else "ebony", {2: "white", 3: "gold", 4: "night_leather"}[t], None, heads=None if t < 4 else (0, 2, 4))
    end(w)
    if t == 4:
        hangings(w)
    return w


def hangings(w):
    """The loose straps, the chain and the charms of the divine quiver, at the places they have in the picture."""
    def at(px, py, y=0.0):
        return np.array([(px / 2.618 - 132) * S - 0.025, y, (330 - py * 0.382) * S])
    for pts in (((462, 900), (474, 1000), (520, 1100), (562, 1190), (572, 1290)), ((232, 890), (150, 960), (97, 1035), (102, 1115))):
        w.tube([at(*p) for p in pts], [(0, w.X(6)), (0.5, w.X(6.5)), (1, w.X(5))], "strap", n=14, seg=6, squash=0.35)
        w.gem(tuple(at(*pts[-1])), w.X(5), "godgold", tall=1.3, seg=4)
    link = [(492, 1170), (486, 1240), (478, 1310), (452, 1385), (410, 1395), (384, 1340), (378, 1270)]
    p = spline([at(*q) for q in link], 17)
    for k, (a, b) in enumerate(zip(p, p[1:])):  # links turned by a quarter, one after another
        d, m = (b - a) * 0.72, (a + b) / 2
        n = np.cross(d, (0, 1, 0)) if k % 2 else np.array([0, np.linalg.norm(d), 0])
        n = n / np.linalg.norm(n) * w.X(3.2)
        w.tube([m + d * math.cos(q) + n * math.sin(q) for q in np.linspace(0, TAU, 9)], [(0, w.X(1.1)), (0.5, w.X(1.1)), (1, w.X(1.1))], "steel_dark", n=9, seg=4)
    for p0, p1 in (((572, 1290), (552, 1360)), ((102, 1115), (113, 1168)), ((520, 1100), (492, 1172)), ((384, 1290), (350, 1240))):  # what they hang by
        w.tube([at(*p0), (at(*p0) + at(*p1)) / 2, at(*p1)], [(0, w.X(1.5)), (0.5, w.X(1.5)), (1, w.X(1.5))], "steel_dark", n=3, seg=5)
    c = at(550, 1366)  # the star
    w.gem(tuple(c), w.X(8), "godgold", tall=1, seg=8)
    w.gem(tuple(c - (0, w.X(5), 0)), w.X(4), "ember", tall=1, seg=6)
    for q in range(8):
        d = np.array([math.cos(q * TAU / 8), 0, math.sin(q * TAU / 8)])
        w.cone(c + d * w.X(5), d, w.X(3.6), w.X(13 if q % 2 == 0 else 9), "godgold", seg=4)
    c = at(114, 1165)  # the arrowhead
    w.cone(c, (0.1, 0, -1), w.X(6), w.X(16), "steel_dark", seg=4)


def leaning(w):
    from paint import Picture
    x, y = ((139, 335), (408, 335), (683, 333), (957, 330))[w.t - 1]
    return Picture("quiver.png", 0, 1100, S, None, affine=[[1 / S, 0, x + 0.025 / S], [0, -1 / S, y]], glow="red" if w.t == 4 else None, skip=("string", "strap", "steel_dark"))


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, picture=leaning)
