"""Bow, tiers 1-4, after reference_art/weapons/tiers/bow.png: belly to -X, string to +X, the grip at the origin."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S = 0.00276


def crude():
    w = Sheet("bow_t1", S, 334, seed=12)
    w.cut((-34, 112), (72, 598), 12, "old_wood", shut=[(45, 334)], drop=[[(72, 152), (95, 152), (95, 518), (72, 518)]], thin=1.6, step=6)
    w.tube([(w.X(79), 0, w.Z(128)), (w.X(79), 0, w.Z(334)), (w.X(79), 0, w.Z(544))], [(0, w.X(1.4)), (0.5, w.X(1.4)), (1, w.X(1.4))], "string", n=3, seg=5)
    for y in (124, 542):
        w.rope(y - 8, y + 8, 8, 3, thick=1.7, x=77)
    return w


def fine(t):
    w = Sheet(f"bow_t{t}", S, 334, seed=t)
    metal = {2: "steel_dark", 3: "gold", 4: "godgold"}[t]

    def mat(x, r):
        d = abs(r - 334)
        return metal if 40 < d < 118 or d > 206 or 26 < d < 34 else {2: "wood", 3: "wood", 4: "red_leather"}[t]
    more = {}
    if t > 2:  # the outline is broken by the bright gold, or melts into the fire: the shape is given
        more = {"solid": [], "ink": 0.20, "grey": 2 if t == 3 else False}
        limb = [(0, 0, 10), (0, 40, 10), (6, 88, 9.5), (20, 132, 8), (44, 168, 7), (74, 196, 6.5), (90, 214, 7)]
        for s in (1, -1):
            for a, b in zip(limb, limb[1:]):
                q = np.array([-(b[1] - a[1]), b[0] - a[0]]) / math.hypot(b[0] - a[0], b[1] - a[1])
                more["solid"].append([(p[0] + e * q[0] * p[2], 334 - s * (p[1] + e * q[1] * p[2])) for p, e in ((a, 1), (b, 1), (b, -1), (a, -1))])
            if t == 3:  # an eagle's head and its swept feathers
                eagle = [(337, 487), (330, 455), (338, 425), (350, 385), (357, 350), (375, 325), (388, 305), (395, 285), (412, 262), (420, 235), (441, 200), (452, 215), (450, 250), (462, 300), (480, 272), (498, 258), (490, 285), (497, 305),
                         (492, 325), (498, 338), (478, 370), (462, 385), (452, 400), (445, 437), (425, 425), (405, 450), (380, 445), (355, 455)]
                q = [((x - 323) / 2.115 - 38.4, 75.3 + y / 2.115) for x, y in eagle]
                more["solid"].append(q if s > 0 else [(x, 668 - y) for x, y in q])
            for shape in (((-33, 40), (-14, 48), (12, 42), (17, 66), (15, 90), (10, 112), (4, 140), (-1, 124), (-8, 112), (-10, 88), (-19, 66)), ((82, 206), (96, 206), (102, 222), (100, 240), (93, 254), (93, 236), (86, 222)))[t == 3:]:
                more["solid"].append([(x, 334 - s * d) for x, d in shape])
    w.cut((-60, 116), (70, 598), 13, mat, shut=[(55, 334), (88, 334)], thin=1.6, step=6, drop=[[(82, 138), (112, 138), (112, 530), (82, 530)]], **more)
    if t == 4:  # tongues of flame behind the guards
        for s in (1, -1):
            for x, d, x2, d2, r, y in ((8, 66, 50, 64, 5, 0), (8, 72, 62, 80, 6, 3), (8, 78, 70, 100, 6, -3), (8, 84, 58, 108, 6, 4), (8, 90, 66, 126, 6, -4), (9, 96, 48, 126, 5.5, 2), (10, 102, 54, 148, 5.5, 0), (12, 110, 38, 150, 5, -3), (14, 118, 40, 172, 4.5, 2)):
                mx, my, bend = (x + x2) / 2, (d + d2) / 2, 5 + abs(y)
                w.bough([(x, 334 - s * d), (mx - 5, 334 - s * (my - bend)), (mx + 9, 334 - s * (my - 1)), (x2 - 6, 334 - s * (d2 + 1)), (x2 + 2, 334 - s * (d2 + 15))], r, 0.2, "flame", y=w.X(y), n=16, seg=6)
    w.tube([(w.X(97), 0, w.Z(108)), (w.X(97), 0, w.Z(334)), (w.X(97), 0, w.Z(560))], [(0, w.X(1.2)), (0.5, w.X(1.2)), (1, w.X(1.2))], "string", n=3, seg=5)
    return w


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, "bow.png", (99, 363, 636, 907), unit=1100, glow="red", skip=("string",))
