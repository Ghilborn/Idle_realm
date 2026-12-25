"""Spear, tiers 1-4, after reference_art/weapons/tiers/spear.png, at its full 2.62 m."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S = 0.0026


def crude():
    w = Long("spear_t1", S, [(80, 1.337), (215, 0.986), (860, -1.280)], seed=4)
    w.cut((-42, 42), (62, 872), lambda r: 6 if r < 172 else 11, lambda x, r: "rust_iron" if r < 180 else "old_wood", step=6, eps=0.4)
    return w


def fine(t):
    w = Long(f"spear_t{t}", S, [(62, 1.337), (240, 0.8742), (822, -1.163), (867, -1.280)], seed=t)
    y0, y1 = 188, 62
    w.blade(w.Z(y0), w.Z(y1), [((y0 - y) / 126, w.X(r)) for y, r in ((188, 9), (168, 9.5), (156, 12), (146, 17), (136, 19), (122, 16), (100, 10.5), (80, 5), (62, 0.3))], [(0, 0.0085), (0.4, 0.0085), (0.8, 0.0055), (1, 0.0006)], w.steel, "steel" if t == 3 else w.steel)
    hook = [(0, 152), (7, 170), (17, 178), (24, 176), (26, 165), (29, 180), (24, 190), (13, 192), (10, 202), (0, 202)]
    w.plate(both(hook), 0.0125, mirror([[(3, 168), (12, 182), (24, 182)], [(4, 198), (12, 188)]]), rim=1.8, wide=1.3, ground="steel_dark" if t == 2 else None, gold="steel_mid" if t == 2 else None)
    w.jewel(0, 182, 6, 10, 0.0128)
    if t > 2:  # a tongue of gold up the blade
        w.plate(both([(0, 128), (3, 146), (6.5, 160), (4, 176), (0, 180)]), 0.0105, rim=1.2, wide=1)
    shaft = "wood" if t < 4 else "frost"
    w.haft(196, 846, 8.6, shaft, seg=8)
    if t == 2:
        for a, b in ((204, 230), (318, 344), (686, 712), (824, 846)):
            w.haft(a, b, 9.6, "steel_dark")
            w.vines(a + 2, b - 2, 9.8, turns=0.5, wide=1.1)
        for a, b in ((242, 272), (425, 476), (556, 602)):
            w.bound(a, b, 9.6, "leather", 5)
        for y in (202, 232, 242, 272, 319, 343, 408, 424, 477, 553, 604, 620, 687, 711, 825, 845):
            w.ring(y, 11, 2.6)
        for y in (217, 416, 612, 834):
            w.haft(y - 7, y + 7, 9.8, "steel_dark")
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
                w.cone(np.array(d) * w.X(9) + np.array((0, 0, w.Z(y))), d, w.X(3.4), w.X(10), "steel", seg=4)
    elif t == 3:
        for a, b in ((204, 272), (378, 460), (572, 656)):
            w.haft(a, b, 9.8, w.ground)
            w.vines(a + 2, b - 2, 10, turns=1.5, wide=1.2)
        for a, b in ((276, 374), (464, 568), (660, 756)):
            w.plait(a, b, 9.6, "red_leather", "leather", strands=4, turns=3, wide=1.9)
        for y in (202, 232, 274, 376, 406, 430, 462, 570, 602, 624, 658, 758, 825, 844):
            w.ring(y, 11, 2.4)
        for y in (217, 418, 613):
            w.studs(y, 9.8, 4, 6.5)
        w.haft(826, 843, 10, w.ground)
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
            w.cone(np.array(d) * w.X(9) + np.array((0, 0, w.Z(834))), d, w.X(3), w.X(9), "steel", seg=4)
    else:
        w.haft(204, 274, 9.6, w.ground)
        for y in (202, 233, 274, 346, 412, 428, 604, 622, 688, 825, 842):
            w.ring(y, 11, 2.4)
        for y in (218, 420, 613, 834):
            w.haft(y - 7, y + 7, 9.8, w.gold)
            w.studs(y, 9.8, 4, 6.5)
        for y0, y1, r in ((410, 388, 1), (430, 452, 1), (602, 580, 1), (624, 646, 1), (822, 800, 1)):  # leaves of gold off each collar
            w.plate(both([(0, y0), (9.6, y0), (8, (y0 + y1) / 2), (0, y1)]), w.X(9.2), rim=1.2, wide=1)
        w.jewel(0, 252, 4, 11, w.X(9.8))
        w.runes([(0, y) for y in list(range(288, 340, 13)) + list(range(462, 574, 14)) + list(range(700, 794, 14))], (3, 3.4), w.X(8.4), wide=1.1)
        w.runes([(s * 7, y) for s in (1, -1) for y in (110, 122, 134, 146)], (2.2, 2.6), 0.0070, wide=1.0)
    w.turned([(844, 8), (849, 10), (867, 0.4)], "steel" if t < 4 else "crystal", seg=4 if t < 4 else 6, flat=True)
    return w


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, "spear.png", (117, 351, 586, 820.5), unit=938)
