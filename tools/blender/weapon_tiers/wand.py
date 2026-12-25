"""Wand, tiers 1-4, after reference_art/weapons/tiers/wand.png, measured along the wand (row 0 the tip, 436 the pommel)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S, G = 0.000688, 371


def crude():
    w = Sheet("wand_t1", S, G, seed=7)
    w.cut((-48, 48), (-12, 450), 13, lambda x, r: "crystal" if x > 8 and r < 50 else "old_wood", step=6, solid=[[(20, 12), (30, 25), (30, 42), (21, 55), (12, 49), (8, 34), (10, 23)]])
    return w


def fine(t):
    w = Sheet(f"wand_t{t}", S, G, seed=t)
    wood = {2: "ebony", 3: "wood", 4: "ebony"}[t]
    metal = "steel_mid" if t == 2 else w.gold
    w.stone = {2: "amethyst", 3: "amethyst", 4: "prism"}[t]
    if t == 2:
        w.turned([(404, 12), (340, 12.5), (296, 13), (240, 12.5), (190, 10.5), (130, 8), (70, 5.5), (40, 4.4)], wood, seg=8)
        w.turned([(42, 4.4), (24, 4), (8, 2.6), (0, 0.4)], "amethyst", seg=8)
    else:
        w.turned([(404, 12.5), (340, 13), (296, 13.5), (240, 13), (190, 11.5), (110, 9.5), (74, 9)], wood, seg=8)
        # a crown of leaves holding the crystal
        k = 1.0 if t == 3 else 1.2
        w.turned([(66, 6), (46, 15 * k), (22, 15 * k), (0, 1)], w.stone, seg=6, flat=True)
        w.turned([(92, 11), (84, 13), (76, 12), (64, 8)], metal)
        for q in range(4):
            a = q * TAU / 4
            w.tube([(w.X(r) * math.cos(a), w.X(r) * math.sin(a), w.Z(y)) for r, y in ((9, 84), (17 * k, 62), (17 * k, 46), (22 * k, 28))], [(0, w.X(4)), (0.5, w.X(3.6)), (1, w.X(0.5))], metal, n=8, seg=5)
        w.jewel(0, 72, 5, 10, w.X(12))
    w.helix(290, 200, 12.6, 2.6, metal, 1.0, 0.0)
    w.helix(290, 214, 12.6, 2.2, metal, 0.9, 3.1)
    for s in (1, -1):  # leaves turning out
        for y in (262, 214) if t < 4 else (262, 220, 176):
            w.bough([(s * 11, y + 16), (s * 17, y), (s * 24, y - 14)], 3.4, 0.4, metal, n=6, seg=5)
    w.helix(392, 304, 12.6, 2.2, metal, 1.25, 1.0)
    w.helix(392, 304, 12.6, 2.2, metal, 1.25, 4.1)
    w.ring(296, 17, 5, metal)
    w.ring(400, 16, 5, metal)
    w.turned([(402, 14), (412, 15), (418, 9)], metal, seg=8)
    w.gem((0, 0, w.Z(420)), w.X(10), w.stone, tall=1.6, seg=6)
    if t == 3:
        for y in (182, 238):
            w.jewel(0, y, 4, 8, w.X(12))
    if t == 4:
        w.runes([(0, y) for y in (112, 138, 164, 190, 236, 322, 344, 366)], (5, 8), w.X(10.5), wide=2.2)
    return w


def along(w):
    """The wand lies aslant in the picture: tip and foot of each."""
    from paint import Picture, fit
    (tx, ty), (fx, fy) = (((214, 147), (52, 533)), ((503, 141), (318, 537)), ((776, 146), (592, 537)), ((1051, 139), (866, 537)))[w.t - 1]
    n = math.hypot(fx - tx, fy - ty)
    ax, ay = (fx - tx) / n, (fy - ty) / n
    k = n / 436
    at = [((w.X(x), w.Z(r)), (tx + ax * r * k - ay * -x * k, ty + ay * r * k + ax * -x * k)) for x, r in ((0, 0), (0, 436), (20, 0), (20, 436))]
    return Picture("wand.png", 0, 1100, S, None, affine=fit(at), glow="violet" if w.t == 4 else None, trim=1, skip=("string",))


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, picture=along)
