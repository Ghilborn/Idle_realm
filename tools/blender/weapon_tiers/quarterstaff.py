"""Quarterstaff, tiers 1-4, after reference_art/weapons/tiers/quarterstaff.png, at its full 2.16 m (the picture draws it short)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S = 0.00120


def crude():
    w = Long("quarterstaff_t1", S, [(112, 1.082), (782, -1.082)], seed=9)
    w.stick([(0, 112, 18), (2, 160, 18), (4, 215, 19), (-2, 262, 18), (-4, 318, 19), (2, 370, 18), (4, 432, 19), (-2, 490, 18), (-4, 546, 19), (3, 610, 18), (2, 700, 19), (0, 782, 18)],
            knots=[(-14, 318, -9, -2, 9), (14, 216, 8, -2, 8), (-12, 546, -9, -2, 8), (12, 432, 8, -1, 7)], n=44)
    for y in (111, 783):
        w.turned([(y - 0.6, 14), (y + 0.6, 14)], "bone", seg=8)
    return w


def fine(t):
    bands = [(192, 232), (328, 372), (534, 574), (712, 736)]
    w = Long(f"quarterstaff_t{t}", S, [(105, 1.082), (236, 0.925), (326, 0.560), (374, 0.502), (532, -0.450), (576, -0.503), (708, -0.985), (788, -1.082)], seed=t)
    shaft = {2: "bark", 3: "gold_dark", 4: "bark"}[t]
    w.haft(238 if t == 4 else 190, 740, 18 if t == 2 else 19, shaft, seg=8 if t == 2 else 10)
    if t == 2:
        # a faceted knob of bronze
        w.turned([(108, 5), (118, 22), (134, 34), (152, 33), (178, 19), (194, 19)], w.gold, seg=8, flat=True)
        for q in range(4):
            a = q * TAU / 4 + TAU / 8
            w.tube([(w.X(r) * math.cos(a), w.X(r) * math.sin(a), w.Z(y)) for r, y in ((20, 120), (35, 142), (31, 158), (19, 184))], [(0, w.X(3)), (0.5, w.X(5)), (1, w.X(3))], "bronze", n=8, seg=5)
        for a, b in bands[:3]:
            m = "steel_mid" if a == 534 else w.gold
            w.haft(a, b, 20, "steel_dark" if a == 534 else "bronze")
            w.vines(a + 3, b - 3, 20.5, m, turns=0.5, wide=2.4)
            w.ring(a, 24, 5, m), w.ring(b, 24, 5, m)
        w.vines(240, 322, 18.6, turns=1.0, wide=2.6)
        for x in (-11, 0, 11):
            w.strokes([[(w.X(x), w.Z(380)), (w.X(x), w.Z(526))]], w.X(17), w.X(2), "steel_dark")
        w.bound(580, 738, 20, "red_leather", 9)
        w.turned([(738, 20), (742, 26), (752, 28), (776, 14), (788, 8)], w.gold, seg=8, flat=True)
        return w
    for a, b in bands[t == 4:]:
        w.haft(a, b, 21, w.ground if t == 3 else "blue_steel")
        w.ring(a, 25, 5), w.ring(b, 25, 5)
        if b - a > 30:
            w.studs((a + b) / 2, 20.5, 8, 14, n=6)
    if t == 3:
        # a crown over a round stone, at both ends
        for y, r, d in ((142, 34, 1), (762, 26, -1)):
            w.ball(0, y, r, "sapphire", seg=12)
            w.haft(*sorted((y + d * r * 0.8, y + d * (r + 20 * (d > 0) + 2))), 15, w.gold)
            for q in range(8):
                a = q * TAU / 8
                w.tube([(w.X(p) * math.cos(a), w.X(p) * math.sin(a), w.Z(y + d * v)) for p, v in ((21, r * 1.1), (r * 1.18, r * 0.45), (r * 1.22, -r * 0.25), (r * 0.92, -r * 0.85))], [(0, w.X(4)), (0.6, w.X(5)), (1, w.X(2.4))], w.gold, n=8, seg=5)
            w.lathe([(w.Z(y - d * r * 0.05) - w.X(4), w.X(r * 1.05)), (w.Z(y - d * r * 0.05), w.X(r * 1.24)), (w.Z(y - d * r * 0.05) + w.X(4), w.X(r * 1.05))], w.gold, seg=16)
        w.vines(240, 322, 19.4, turns=1.0, wide=3)
        w.jewel(0, 281, 7, 11, w.X(19.6))
        w.plait(378, 528, 19.6, w.gold, w.ground, strands=3, turns=2.5, wide=2.4)
        w.plait(580, 706, 19.6, w.gold, w.ground, strands=4, turns=1.5, wide=3.2)
        return w
    # divine: a star stone held between golden wings, under a crown of crystals
    w.ball(0, 196, 27, "star", seg=16, n=9, squash=0.55)
    a = np.linspace(0, TAU, 29)
    w.tube([(w.X(43) * math.cos(q), 0, w.Z(196) + w.X(43) * math.sin(q)) for q in a], [(0, w.X(5)), (0.5, w.X(5)), (1, w.X(5))], w.gold, n=29, seg=8)
    w.tube([(w.X(29) * math.cos(q), 0, w.Z(196) + w.X(29) * math.sin(q)) for q in a], [(0, w.X(2.4)), (0.5, w.X(2.4)), (1, w.X(2.4))], w.gold, n=29, seg=6)
    for q in range(8):  # thin spokes hold the star in its ring
        c, d = math.cos(q * TAU / 8 + 0.39), math.sin(q * TAU / 8 + 0.39)
        w.tube([(w.X(r) * c, 0, w.Z(196) + w.X(r) * d) for r in (28, 35, 42)], [(0, w.X(1.6)), (0.5, w.X(1.6)), (1, w.X(1.6))], w.gold, n=3, seg=5)
    for s in (1, -1):
        w.bough([(s * 14, 252), (s * 30, 240), (s * 48, 214), (s * 52, 186), (s * 40, 158)], 7, 4, w.gold)
        for k, (x, y) in enumerate(((71, 176), (69, 194), (63, 211), (55, 222))):  # feathers, one over the other
            w.bough([(s * 24, 236 - k * 2), (s * (x - 22), y + 22), (s * (x - 6), y + 10), (s * x, y)], 7.5 - k * 0.7, 0.8, w.gold, n=9, seg=6)
        for x, y, r, long, lean in ((49, 158, 12, 30, 0.75), (35, 126, 5, 11, -0.3), (58, 244, 6, 13, 1.1), (55, 272, 6, 13, -0.6)):  # crystals that circle the head
            d = np.array([math.sin(lean) * s, 0, math.cos(lean)]) * w.X(long)
            c = np.array([w.X(s * x), 0, w.Z(y)])
            w.tube([c - d, c - d * 0.4, c + d * 0.35, c + d], [(0, w.X(0.4)), (0.35, w.X(r)), (0.65, w.X(r)), (1, w.X(0.4))], "crystal", n=7, seg=6, flat=True)
    w.gem((0, 0, w.Z(126)), w.X(15), "crystal", tall=2.5, seg=6)
    w.turned([(236, 12), (240, 24), (246, 26), (251, 24), (253, 20)], w.gold, seg=10)
    w.jewel(0, 236, 9, 15, w.X(22))
    w.haft(246, 326, 20, w.ground)
    w.vines(254, 324, 20.5, turns=1.0, wide=3)
    w.jewel(0, 281, 7, 11, w.X(20.5))
    w.runes([(0, 388 + k * 11.5) for k in range(12)], (8, 13), w.X(18.4), wide=2.6)
    w.helix(580, 706, 19, 1.7, "rune", 4.0)
    for q in range(6):
        a = q * TAU / 6
        w.cone((w.X(20) * math.cos(a), w.X(20) * math.sin(a), w.Z(742)), (math.cos(a) * 0.35, math.sin(a) * 0.35, -1), w.X(8), w.X(26), w.gold, seg=4)
    w.turned([(738, 14), (756, 20), (770, 15), (788, 0.6)], "crystal", seg=6, flat=True)
    return w


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, "quarterstaff.png", (153, 418, 683.5, 946), unit=1100, skip=("string", "godgold"))
