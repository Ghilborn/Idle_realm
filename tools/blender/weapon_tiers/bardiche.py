"""Bardiche, tiers 1-4, after reference_art/weapons/tiers/bardiche.png, mirrored (the blade looks to +X), at its full 1.70 m."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S = 0.0026


def crude():
    w = Long("bardiche_t1", S, [(65, 1.102), (260, 0.595), (470, -0.330), (586, -0.600)], seed=3)
    # the blade by itself, thin; the shaft over it
    w.cut((-34, 80), (52, 602), lambda r: 11, lambda x, r: "rust_iron" if x > 14 and r < 262 else "old_wood", step=6)
    w.flat = lambda x, r: 4.2 if x > 16 and r < 262 else None
    return w


EDGE = [(12, 60), (38, 85), (56, 115), (66, 150), (68, 182), (63, 215), (53, 250), (45, 276), (41, 300)]
INNER = [(13, 66), (31, 92), (44, 120), (52, 150), (54, 181), (50, 211), (41, 243), (37, 270), (39, 296)]


def fine(t):
    w = Long(f"bardiche_t{t}", S, [(60, 1.102), (310, 0.452), (530, -0.418 - 0.014 * S / 0.0026 * (t == 2)), (586 if t == 2 else 600, -0.600)], seed=t)
    # the blade is cut out along the drawing
    w.cut((10.5, 84), (48, 312), 3.6, w.steel, shut=[(24, 206), (22, 300)], sides="tr", step=7,
          solid=[EDGE + [(33, 279), (22, 267), (10, 264), (10, 246), (21, 242), (29, 226), (33, 204), (32, 187), (24, 174), (10, 170), (10, 148), (25, 138), (28, 125), (23, 114), (16, 107), (19, 84)]])
    shaft = {2: "wood", 3: "wood", 4: "blue_steel"}[t]
    w.haft(142, 572, 10, shaft, seg=10)
    if t == 2:
        w.turned([(136, 7), (139, 10), (144, 10)], "wood", seg=10)
        for a, b in ((146, 170), (244, 264)):
            w.haft(a, b, 12.4, "steel_mid")
        for a, b in ((170, 224), (264, 304)):
            w.plate(both([(0, a - 2), (6, a - 2), (6, b - 8), (0, b)]), w.X(10.8), rim=0.8, wide=0.6, ground="steel_mid", gold="steel_mid")
            for y in np.linspace(a + 8, b - 12, 3):
                for s in (1, -1):
                    w.gem((0, s * w.X(10.6), w.Z(y)), w.X(2.2), "steel", tall=1, seg=6)
        for y in (157, 254):
            for s in (1, -1):
                w.gem((0, s * w.X(12.2), w.Z(y)), w.X(3), "steel", tall=1, seg=6)
        w.ring(444, 12.4, 5, "steel_mid")
        w.bound(450, 558, 10.8, "red_leather", 8)
        w.turned([(556, 11), (558, 13), (570, 14), (581, 13), (586, 8)], "steel_mid")
        return w
    for a, b in ((144, 172), (244, 266), (534, 566)):
        w.haft(a, b, 11.6, w.ground)
        w.ring(a, 13, 3)
        w.ring(b, 13, 3)
        w.studs((a + b) / 2, 11.4, 5, 7.5)
    for a, b in ((174, 226), (268, 304)):
        w.plate(both([(0, a), (10, a), (8.5, a + (b - a) * 0.6), (0, b)]), w.X(10.2), mirror([[(7, a + 6), (3, a + (b - a) * 0.5), (0, b - 8)]]), rim=1.5, wide=1.2)
        w.jewel(0, a + (b - a) * 0.55, 3.4, 6, w.X(10.4))
    for y in (332, 437):
        w.ring(y, 12.4, 4)
    if t == 3:
        w.plait(338, 432, 10.8, "red_leather", "leather", strands=4, turns=3, wide=2.2)
        w.plait(443, 530, 10.8, "red_leather", "leather", strands=4, turns=3, wide=2.2)
    else:
        w.vines(306, 330, 10.2, turns=0.5, wide=1.4)
        w.helix(338, 432, 10, 1.1, "rune", 2.5)
        w.runes([(0, 450 + k * 13) for k in range(6)], (4, 4), w.X(9.8), wide=1.4)
        w.runes([(51, 126), (56, 142), (59, 158), (61, 175), (60, 192), (57, 209), (52, 226), (47, 243)], (3, 5), 0.0066, wide=1.5)
    for y, d in ((141, -1), (569, 1)):  # finials
        w.turned([(y, 8), (y + d * 4, 10), (y + d * (22 if d < 0 else 31), 0.4)], w.gold if t == 3 else "crystal", seg=6, flat=True)
    return w


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, "bardiche.png", (163, 437, 710.5, 983.5), unit=1100, flip=True)
