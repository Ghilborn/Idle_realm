"""The sword's tiers 1 (crude), 2 (quality), 3 (masterwork) and 4 (divine), after reference_art/weapons/tiers/sword.png. Heights are read off the picture (measure.py): Z(row), X(distance from the middle line).

    blender -b --factory-startup --python tools/blender/weapon_tiers/sword.py -- <out dir> <1|2|3|4>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *  # noqa: E402,F403

K = 0.00101  # metres to a step of the picture
GRIP = 303  # the row where the hand closes


def Z(row):
    return (row - GRIP) * K


def X(d):
    return d * K


def P(*pts):
    return [(X(x), Z(y)) for x, y in pts]


def along(rows, y0, y1, k=K):
    return [((y - y0) / (y1 - y0), w * k) for y, w in rows]


def crude():
    w = Weapon("sword_t1", seed=4)
    y0, y1 = 400, 1057
    w.blade(Z(y0), Z(y1), along([(400, 35), (520, 34), (600, 32), (760, 31), (900, 29), (958, 26), (1000, 19), (1040, 9), (1057, 1)], y0, y1),
            [(0, 0.0072), (0.8, 0.0060), (1, 0.0015)], "rust_iron", "rust_iron", fuller=0.24, fuller_to=0.42, nicks=0.012, n=90,
            cuts=[((y - y0) / 657, s, d, h) for y, s, d, h in ((548, -1, 0.34, 0.030), (590, 1, 0.30, 0.036), (775, -1, 0.36, 0.030),
                                                               (850, 1, 0.34, 0.032), (935, -1, 0.26, 0.028))])
    # guard: a hammered bar, its ends drooping toward the blade
    w.tube([(X(-131), 0, Z(434)), (X(-90), 0, Z(414)), (X(-35), 0, Z(405)), (X(35), 0, Z(405)), (X(90), 0, Z(413)), (X(131), 0, Z(432))],
           [(0, X(17)), (0.10, X(18)), (0.3, X(14)), (0.5, X(16)), (0.7, X(14)), (0.9, X(18)), (1, X(16))], "stone", seg=6, n=16, squash=0.80)
    # grip: split wood, flaring to a knapped stone
    w.lathe([(Z(394), X(23)), (Z(330), X(22)), (Z(250), X(21)), (Z(215), X(24)), (Z(196), X(31)), (Z(188), X(32))], "old_wood", seg=9, squash=0.82, flat=True)
    w.lathe([(Z(202), X(28)), (Z(190), X(36)), (Z(176), X(33)), (Z(162), X(20)), (Z(158), X(12))], "stone", seg=7, squash=0.80, flat=True)
    w.wrap(Z(384), Z(238), X(24.5), "cloth", 4.6, thick=0.0022, wide=0.62, wobble=0.0007, squash=0.84)
    w.tube([(X(20), -0.004, Z(268)), (X(26), -0.006, Z(282)), (X(28), -0.006, Z(298)), (X(26), -0.005, Z(314))], [(0, X(8)), (0.6, X(7)), (1, X(2))], "cloth", n=10, seg=5, squash=0.35)
    # lashing: a cross over the guard front and back, turns round the blade, loose ends
    for s in (1, -1):
        d = s * 0.0165
        w.cord([(X(-33), s * 0.004, Z(388)), (X(-14), d, Z(402)), (X(14), d, Z(428)), (X(37), s * 0.004, Z(446))], X(4.2))
        w.cord([(X(33), s * 0.004, Z(388)), (X(14), d * 1.12, Z(402)), (X(-14), d * 1.12, Z(428)), (X(-37), s * 0.004, Z(446))], X(4.2))
        w.cord([(X(-38), 0, Z(446)), (X(-15), s * 0.0105, Z(457)), (X(15), s * 0.0105, Z(462)), (X(38), 0, Z(472))], X(4.2))
        w.cord([(X(38), 0, Z(446)), (X(15), s * 0.0120, Z(452)), (X(-15), s * 0.0110, Z(464)), (X(-38), 0, Z(462))], X(4.0))
    for s in (1, -1):
        for k in range(3):
            a = np.linspace(0, TAU, 13)
            x = X(s * (56 + 8 * k))
            w.cord([(x, 0.0150 * math.cos(q), Z(410) + X(20) * math.sin(q)) for q in a], X(4.0), n=18)
        w.cord([(X(s * 62), -0.012, Z(424)), (X(s * 70), -0.0155, Z(430)), (X(s * 80), -0.0150, Z(428)), (X(s * 88), -0.0145, Z(436 + 6 * s))], X(3.6), n=12)
    return w


BLADE = [(420, 34), (446, 36), (460, 41), (470, 48), (478, 53), (486, 50), (500, 46.5), (530, 41), (560, 38), (600, 36.5), (700, 34.5), (780, 33), (860, 32), (900, 31),
         (940, 30), (978, 26), (1018, 19.5), (1058, 9), (1081, 0.5)]
PLATE = [(0, 432), (40, 432), (33, 446), (25, 462), (21, 482), (23, 500), (17, 524), (14, 545), (20, 563), (13, 584), (7, 606), (0, 642)]


def fine_blade(w, mat, edge):
    y0, y1 = 420, 1081
    t = [(y - y0) / (y1 - y0) for y, _ in BLADE] + [0.735, 0.765, 0.79]
    rows = sorted(t + [(a + b) / 2 for a, b in zip(sorted(t), sorted(t)[1:])])
    w.blade(Z(y0), Z(y1), along(BLADE, y0, y1), [(0, 0.0074), (0.7, 0.0064), (1, 0.0010)], mat, edge, fuller=0.32, fuller_to=0.79, core="steel_mid", rows=rows)


def plate_lines():
    out = []
    for s in (1, -1):
        out += [P((s * 27, 440), (s * 17, 458), (s * 13, 478), (s * 15, 500), (s * 9, 524), (s * 6, 545), (s * 11, 563), (s * 5, 586), (0, 618))]
        out += [scroll(X(s * 21), Z(452), X(5.5), a0=1.0, hand=s), scroll(X(s * 13.5), Z(515), X(4.0), a0=2.0, hand=-s)]
    return out


def arm_lines(end):
    out = []
    for s in (1, -1):
        out += [P(*[(s * x, 411 + 4.5 * math.sin(x / 7.0)) for x in range(36, end, 4)])]
        out += [scroll(X(s * x), Z(411 + v), X(5.2), a0=0.8 + x, hand=s * (1 if v > 0 else -1)) for x, v in ((46, -5), (62, 5), (78, -5)) if x < end]
    return out


def collar(w, y, r, gold, half=6):
    w.lathe([(Z(y - half), X(r - 3)), (Z(y - half + 2), X(r)), (Z(y + half - 2), X(r)), (Z(y + half), X(r - 3))], gold, squash=0.88)


def quality():
    w = Weapon("sword_t2", seed=2)
    fine_blade(w, "steel", "steel")
    # over the blade: an open strap of gold, steel showing through it
    strap = [(0, 432), (38, 432), (30, 448), (22, 466), (17, 488), (22, 510), (10, 532), (8, 548), (16, 565), (8, 588), (0, 640)]
    w.engraved(P(*both(strap)), 0.0096, [scroll(X(s * 17), Z(456), X(6), a0=1.0, hand=s) for s in (1, -1)], rim=0.0040, gold="brass", ground="bronze")
    arm = [(0, 374), (10, 392), (30, 400), (48, 396), (56, 404), (90, 404), (106, 386), (132, 409), (106, 434), (90, 416), (58, 418), (48, 430), (36, 424), (20, 446), (0, 456)]
    w.engraved(P(*both(arm)), 0.0108, [P((s * 30, 411), (s * 88, 410)) for s in (1, -1)], rim=0.0032, gold="brass", ground="bronze")
    w.kite(0, Z(409), X(15), X(22), 0.0114, 0.0055, "sapphire", bezel="brass")
    for s in (1, -1):
        w.kite(X(s * 107), Z(410), X(11), X(12), 0.0114, 0.0038, "sapphire", bezel="brass")
    w.kite(0, Z(501), X(10), X(20), 0.0102, 0.0045, "sapphire", bezel="brass")
    w.kite(0, Z(566), X(8), X(16), 0.0102, 0.0030, "steel_dark", bezel="brass")
    w.lathe([(Z(222), X(16)), (Z(300), X(19)), (Z(380), X(21))], "red_leather", seg=18, squash=0.86)
    w.wrap(Z(290), Z(230), X(18), "red_leather", 3.2, thick=0.0018, wide=0.94, squash=0.86)
    w.wrap(Z(370), Z(304), X(21), "red_leather", 3.2, thick=0.0018, wide=0.94, squash=0.86)
    for y, r in ((222, 22), (297, 24), (377, 27)):
        collar(w, y, r, "brass")
    crown = [(0, 142), (8, 158), (13, 166), (27, 163), (26, 178), (40, 191), (27, 202), (18, 214), (16, 222), (0, 222)]
    w.engraved(P(*both(crown)), 0.0120, [P((s * 8, 164), (s * 20, 176), (s * 26, 190)) for s in (1, -1)], gold="brass", ground="steel")
    w.lathe([(Z(209), X(1)), (Z(204), X(10)), (Z(193), X(16)), (Z(182), X(10)), (Z(177), X(1))], "sapphire", seg=12, squash=1.12)
    return w


def master():
    w = Weapon("sword_t3", seed=2)
    fine_blade(w, "damascus", "steel")
    w.engraved(P(*both(PLATE)), 0.0098, plate_lines())
    # guard: arms swelling to pointed fans
    arm = [(0, 378), (16, 392), (30, 398), (60, 402), (90, 398), (110, 389), (124, 383), (134, 409), (122, 437), (108, 430), (90, 423), (60, 421), (36, 432), (18, 446), (0, 456)]
    w.engraved(P(*both(arm)), 0.0112, arm_lines(104))
    w.kite(0, Z(410), X(15), X(21), 0.0118, 0.0055, "sapphire", bezel="gold")
    for s in (1, -1):
        w.kite(X(s * 115), Z(410), X(8), X(9), 0.0118, 0.0035, "sapphire", bezel="gold")
    for y, a, b in ((487, 11, 18), (561, 9, 14), (597, 5.5, 9)):
        w.kite(0, Z(y), X(a), X(b), 0.0104, 0.0045, "sapphire", bezel="gold")
    # grip: plaited gold
    w.lathe([(Z(222), X(18)), (Z(300), X(21)), (Z(380), X(23))], "gold_dark", seg=18, squash=0.86)
    w.fine = True
    for y0, y1, r in ((228, 292, 20.5), (302, 372, 23)):
        for q in range(4):
            for hand in (1, -1):
                a = np.linspace(0, TAU * 1.1, 26) * hand + q * TAU / 4
                z = np.linspace(Z(y0), Z(y1), 26)
                rr = X(r) + 0.0007 * np.cos(np.linspace(0, TAU * 4.4, 26) + (0 if hand > 0 else math.pi))
                w.tube(np.c_[rr * np.cos(a), rr * 0.86 * np.sin(a), z], [(0, 0.0024), (0.5, 0.0024), (1, 0.0024)], "gold", n=26, seg=5)
    w.fine = False
    for y, r in ((222, 23), (297, 25.5), (377, 28)):
        collar(w, y, r, "gold")
    # pommel: a fan with a stone in its face and one on its crown
    fan = [(0, 143), (17, 147), (30, 158), (39, 172), (42, 188), (30, 199), (20, 212), (17, 222), (0, 222)]
    w.engraved(P(*both(fan)), 0.0135, [scroll(X(s * 25), Z(180), X(8), a0=1.2, hand=s) for s in (1, -1)] + [scroll(X(s * 13), Z(207), X(5), a0=4, hand=-s) for s in (1, -1)]
               + [P((s * 6, 150), (s * 20, 160), (s * 31, 178)) for s in (1, -1)])
    w.kite(0, Z(181), X(11), X(18), 0.0142, 0.0050, "sapphire", bezel="gold")
    w.lathe([(Z(150), X(12)), (Z(142), X(11)), (Z(137), X(6)), (Z(135), X(0.5))], "sapphire", seg=12)
    return w


GLYPHS = [[[(-1, -1), (-1, 1), (1, 0.2)], [(-1, 0), (1, -1)]], [[(-1, 1), (0, 0), (1, 1)], [(0, 0), (0, -1)]], [[(-1, -1), (-1, 1), (1, 1), (1, -1)]], [[(-1, 0.6), (1, 0.6)], [(0, 1), (0, -1), (1, -1)]],
          [[(-1, -1), (0, 1), (1, -1)], [(-0.6, -0.2), (0.6, -0.2)]], [[(1, 1), (-1, 0.3), (1, -0.3), (-1, -1)]], [[(-1, 1), (1, -1)], [(1, 1), (-1, -1)]]]


def divine():
    w = Weapon("sword_t4", seed=3)
    fine_blade(w, "godsteel", "godsteel")
    G = {"gold": "godgold", "ground": "godgold_dark"}
    w.engraved(P(*both(PLATE)), 0.0098, plate_lines(), **G)
    # guard: slim cusped arms ending in lozenges
    arm = [(0, 368), (12, 388), (28, 398), (44, 402), (56, 396), (62, 402), (86, 404), (111, 382), (138, 409), (111, 437), (86, 416), (62, 419), (56, 427), (44, 421), (32, 430), (16, 446), (0, 456)]
    w.engraved(P(*both(arm)), 0.0112, arm_lines(84), rim=0.0026, **G)
    w.kite(0, Z(409), X(19), X(27), 0.0118, 0.0065, "star", bezel="godgold")
    for s in (1, -1):
        w.kite(X(s * 112), Z(409), X(14), X(14), 0.0118, 0.0045, "star", bezel="godgold")
    for y, a, b in ((448, 6, 10), (501, 11, 17), (567, 9, 17)):
        w.kite(0, Z(y), X(a), X(b), 0.0104, 0.0050, "star", bezel="godgold")
    # runes down both sides of the blade
    for s in (1, -1):
        for k in range(16):
            y = 600 + k * 20.5
            r = GLYPHS[(k * 3 + (s > 0) * 2) % 7]
            x = s * (22 if y < 860 else 20.5)
            w.strokes([[(X(x + 4.4 * a), Z(y - 6.8 * b)) for a, b in ln] for ln in r], 0.0052, 0.0019, "rune", thick=0.0030)
    # grip: dark leather under gold vines, a stone at the middle
    w.lathe([(Z(222), X(18)), (Z(300), X(21)), (Z(380), X(23))], "night_leather", seg=18, squash=0.86)
    w.fine = True
    for y0, y1, r in ((228, 292, 19.5), (302, 372, 22)):
        for hand in (1, -1):
            for q in (0, 1):
                a = np.linspace(0, TAU * 0.75, 20) * hand + q * math.pi - math.pi / 2
                w.tube(np.c_[X(r) * np.cos(a), X(r) * 0.86 * np.sin(a), np.linspace(Z(y0), Z(y1), 20)], [(0, 0.0021), (0.5, 0.0021), (1, 0.0021)], "godgold", n=20, seg=5)
    w.fine = False
    for y, r in ((222, 23), (297, 25.5), (377, 28)):
        collar(w, y, r, "godgold")
    w.kite(0, Z(297), X(8), X(17), 0.0205, 0.0050, "star", bezel="godgold")
    # pommel: a crown of points round a star
    crown = [(0, 134), (9, 154), (14, 160), (31, 164), (28, 176), (40, 187), (26, 203), (19, 214), (17, 222), (0, 222)]
    w.engraved(P(*both(crown)), 0.0125, [P((s * 9, 158), (s * 21, 172), (s * 27, 187)) for s in (1, -1)] + [P((s * 4, 218), (s * 12, 206), (s * 20, 200)) for s in (1, -1)], **G)
    w.kite(0, Z(183), X(14), X(21), 0.0132, 0.0060, "star", bezel="godgold")
    return w


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    from paint import Picture
    w = {"1": crude, "2": quality, "3": master, "4": divine}[a[1]]()
    t = int(a[1])
    w.picture = Picture("sword.png", (248.5, 749.5, 1250, 1749.5)[t - 1], 2000, K, lambda z: z / K + GRIP, glow="blue" if t == 4 else None, gain=0.88 if t == 4 else 1.0)
    w.finish(a[0])
