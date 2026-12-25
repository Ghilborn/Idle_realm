"""Mace, tiers 1-4, after reference_art/weapons/tiers/mace.png."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S, G = 0.000758, 934


def ball(w, y, r, mat, seg=14):
    w.turned([(y + r * math.cos(a), max(0.5, r * math.sin(a))) for a in np.linspace(0, math.pi, 9)], mat, seg=seg)


def spikes(w, y, r, reach, base, mat, seg=4):
    """Eight round the rim, five on the front and the back."""
    out = []
    for q in range(8):
        a = q * TAU / 8
        out.append((math.cos(a), 0, math.sin(a)))
    for s in (1, -1):
        out += [(0, s, 0)] + [(0.62 * math.cos(a), s * 0.78, 0.62 * math.sin(a)) for a in (0, TAU / 4, TAU / 2, TAU * 0.75)]
    for d in out:
        if d[2] < -0.95:  # (the haft is there)
            continue
        d = np.array(d) / np.linalg.norm(d)
        w.cone(np.array((0, 0, w.Z(y))) + d * w.X(r * 0.93), d, w.X(base), w.X(reach - r * 0.93), mat, seg=seg)


def crude():
    w = Sheet("mace_t1", S * 1.07, G, seed=8)
    ball(w, 308, 77, "rust_iron", 11)
    for k in range(20):  # bent nails all round
        t = math.acos(1 - 2 * (k + 0.5) / 20)
        a = k * 2.39996
        d = np.array((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
        if d[2] < -0.8:
            continue
        side = np.cross(d, (0.3, 0.5, 0.8))
        p = np.array((0, 0, w.Z(308)))
        L = 1.60 + 0.25 * w.rng.random()
        w.tube([tuple(p + d * w.X(70)), tuple(p + d * w.X(77 * 1.28) + side * w.X(7)), tuple(p + d * w.X(77 * L) - side * w.X(5))], [(0, w.X(10)), (0.5, w.X(6.5)), (1, w.X(0.6))], "crude_iron", n=4, seg=5, flat=True)
    w.stick([(0, 372, 27), (2, 460, 25), (4, 560, 22), (6, 640, 23), (0, 720, 25), (0, 860, 24), (2, 960, 25), (8, 1046, 22)], knots=[(20, 596, 24, -30, 12), (-14, 700, -14, -18, 11)])
    w.cross(404, 468, 29, 0.0205, thick=4.5)
    w.rope(400, 410, 30, 1.2, thick=4.5)
    w.rope(462, 474, 30, 1.2, thick=4.5)
    w.tail(-28, 470, 44, -1)
    w.rags(940, 780, 27, 4.6, squash=1.0)
    return w


def fine(t):
    w = Sheet(f"mace_t{t}", S, G, seed=t)
    if t == 3:  # eight curved flanges
        w.turned([(204, 16), (230, 32), (290, 40), (350, 38), (372, 34)], "steel_mid", seg=12)
        prof = [(206, 26), (226, 50), (246, 64), (262, 70), (276, 82), (290, 101), (304, 82), (318, 72), (344, 64), (358, 52), (372, 38)]
        for q in range(8):
            a = q * TAU / 8
            c, s = math.cos(a), math.sin(a)
            R = []
            for y, r in prof:
                h, z = w.X(4.2), w.Z(y)
                R.append([(c * x - s * v, s * x + c * v, z) for x, v in ((w.X(12), -h), (w.X(r * 0.82), -h), (w.X(r), -0.0004), (w.X(r), 0.0004), (w.X(r * 0.82), h), (w.X(12), h))])
            w.rings(R, "damascus")
        w.ring(203, 20, 7)
        w.turned([(200, 13), (192, 10), (186, 17), (176, 15), (146, 0.5)], "steel", seg=4, flat=True)
    else:
        ball(w, 288, 70, w.steel)
        spikes(w, 288, 70, 112 if t == 2 else 134, 19, "spike" if t == 4 else w.steel)
        if t == 2:
            w.turned([(222, 20), (160, 0.5)], w.steel, seg=4, flat=True)
        else:
            w.turned([(222, 22), (146, 0.5)], w.steel, seg=4, flat=True)
            w.fine = True  # a net of gold over the ball
            for q in range(4):
                a = np.linspace(0, TAU, 40)
                t0 = q * TAU / 8
                r = w.X(71)
                w.tube(np.c_[r * np.sin(a) * math.cos(t0), r * np.sin(a) * math.sin(t0), w.Z(288) + r * np.cos(a)], [(0, w.X(3)), (0.5, w.X(3)), (1, w.X(3))], w.gold, n=40, seg=5)
            for e in (-0.42, 0, 0.42):
                a = np.linspace(0, TAU, 40)
                r = w.X(71) * math.cos(e)
                w.tube(np.c_[r * np.cos(a), r * np.sin(a), np.full(40, w.Z(288) + w.X(71) * math.sin(e))], [(0, w.X(3)), (0.5, w.X(3)), (1, w.X(3))], w.gold, n=40, seg=5)
            w.fine = False
            w.runes([(s * x, y) for s in (1, -1) for x, y in ((29, 262), (29, 314), (47, 288))], (7, 8), w.X(62), wide=3.2)
            for s in (1, -1):
                w.gem((0, s * w.X(80), w.Z(288)), w.X(13), "star", tall=1.4, seg=4)
    # collar under the head
    w.haft(335, 370, 22, "steel_mid")
    w.turned([(366, 30), (374, 30), (378, 26), (424, 26), (428, 31), (440, 31), (444, 24)], w.gold if t > 2 else "bronze")
    if t == 2:
        w.studs(402, 25, 5, 5, mat="steel")
        for y in (372, 432):
            w.ring(y, 29, 5, "steel_mid")
    else:
        w.studs(402, 27, 10, 18)
        w.ring(454, 31, 6)
        for y0, y1, tip in ((460, 540, 1), (640, 708, -1)):
            a, b = (y0, y1) if tip > 0 else (y1, y0)
            w.plate(both([(0, a), (23, a), (19, a + (b - a) * 0.4), (0, b)]), w.X(23), mirror([[(14, a + (b - a) * 0.1), (0, a + (b - a) * 0.75)]]))
            w.jewel(0, a + (b - a) * 0.38, 7, 15, w.X(24))
    # haft
    w.haft(440, 720, 19.5 if t == 2 else 21, "steel_dark" if t == 2 else w.steel, seg=8)
    if t == 2:
        w.strokes([[(w.X(x), w.Z(452)), (w.X(x), w.Z(656))] for x in (-9, 0, 9)], w.X(18.5), w.X(3), "steel")
    if t == 4:
        w.runes([(0, 556 + k * 21) for k in range(5)], (7, 8), w.X(20.5), wide=2.8)
    w.turned([(664, 26), (670, 28), (676, 25), (716, 25), (722, 29), (736, 29), (740, 22)] if t == 2 else [(712, 26), (720, 32), (736, 32), (744, 24)], "bronze" if t == 2 else w.gold)
    if t == 2:
        w.studs(698, 24, 5, 5, mat="steel")
        w.bound(738, 988, 20.5, "red_leather", 7)
        w.turned([(986, 24), (994, 28), (1000, 25), (1036, 25), (1042, 28), (1050, 22), (1080, 0.5)], "bronze")
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
            w.cone(np.array(d) * w.X(23) + np.array((0, 0, w.Z(1018))), d, w.X(9), w.X(21), "steel", seg=4)
    else:
        if t == 3:
            w.plait(742, 968, 23, "red_leather", "leather", strands=4, turns=1.7, wide=4.8)
        else:
            w.haft(742, 968, 22.5, "blue_steel", seg=12)
            w.vines(744, 966, 23, turns=1.0, wide=2.8)
            for y in (762, 806, 855, 904, 950):
                w.jewel(0, y, 6 if y != 855 else 9, 9 if y != 855 else 16, w.X(22.5))
        w.turned([(966, 26), (972, 29), (982, 26), (1000, 29), (1028, 39), (1042, 34)], w.gold)
        w.turned([(1040, 34), (1058, 22), (1066, 8)], "crystal" if t == 4 else "steel_mid", seg=8, flat=True)
        w.turned([(1060, 12), (1072, 1)], w.gold)
        w.studs(1012, 32, 9, 20)
    return w


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, "mace.png", (248, 750, 1250, 1750), skip=("string", "spike"))
