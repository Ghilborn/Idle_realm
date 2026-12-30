"""Mage staff, tiers 1-4, after reference_art/weapons/tiers/mage_staff.png, at its full 2.03 m."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S = 0.00165


def drawn(pts, x0, y0, k, left):
    """Points read off the picture (TRACE) -> (x, row)."""
    return [((x - left) / k + x0, y0 + y / k) for x, y in pts]


def staff(t, top, end):
    m = {1: 300, 2: 296, 3: 270, 4: 324}[t]  # the head and all that hangs from it stays above this row; below it the shaft repeats
    return Long(f"mage_staff_t{t}", S, [(top, 0.767), (m, 0.767 - (m - top) * S), (end - 60, -1.261 + 60 * S), (end, -1.261)], seed=t)


def drop(w, x, y, L, mat, chain=None):
    """A stone hung on a chain."""
    w.cord([(w.X(x), 0, w.Z(y - 26)), (w.X(x), 0, w.Z(y + 2))], w.X(2.0), chain or w.gold, n=4)
    w.gem((w.X(x), 0, w.Z(y + L * 0.4)), w.X(6), mat, tall=L / 12, seg=4)


def crude():
    w = staff(1, 105, 780)

    def touch(pic, a, xs, zs):
        """Below the stone, bits of the picture's grey ground among the wood take the wood's colour."""
        tone = a.mean(axis=2, keepdims=True)
        grey = np.clip((0.16 - (a[..., :1] - a[..., 2:])) / 0.08, 0, 1) * np.clip((tone - 0.25) / 0.1, 0, 1)
        grey = grey * (np.asarray(zs)[:, None, None] < w.Z(222))
        wood = np.array([1.22, 0.95, 0.76]) * (0.22 + 0.38 * tone)
        return (a * (1 - grey) + wood * grey).astype(np.float32)
    w.touch = touch
    w.cut((-70, 70), (92, 792), lambda r: 27 if r < 235 else 15, lambda x, r: "frost" if -24 < x < 22 and r < 163 else "old_wood", step=9, grey=2, shut=[(-1, 218)], drop=[[(-45, 299), (-18, 299), (-17, 318), (-15, 336), (-45, 336)]],
          must=[[(-23, 165), (-26, 180), (-24, 194), (-18, 207), (-8, 213), (0, 213), (8, 210), (14, 205), (20, 194), (23, 180), (23, 165)]],
          solid=[drawn([(455, 200), (490, 215), (478, 380), (455, 470), (410, 570), (330, 700), (310, 640), (385, 500), (390, 400), (385, 290), (410, 255), (430, 250)], -46, 97.7, 5.43, 0)])
    return w


def quality():
    w = staff(2, 90, 786)
    base = drawn([(660, 400), (720, 330), (735, 385), (770, 415), (808, 360), (845, 415), (885, 385), (890, 335), (905, 355), (950, 420), (1000, 455), (930, 490), (880, 500), (850, 560), (845, 640), (770, 640), (755, 560),
                  (730, 500), (670, 480), (590, 460)], -70.3, 84.5, 3.76, 540)
    antler = drawn([(715, 22), (742, 90), (742, 148), (700, 180), (680, 230), (690, 270), (652, 330), (690, 400), (650, 410), (612, 350), (585, 290), (602, 250), (595, 185), (640, 190), (662, 120), (700, 110), (718, 70)], -70.3, 84.5, 3.76, 540)
    w.cut((-75, 75), (76, 800), lambda r: 30 if r < 230 else 16, lambda x, r: "sapphire" if abs(x) < 29 and 136 < r < 192 else "vine", step=9, grey=2, drop=[[(-50, 230), (-27, 230), (-27, 290), (-50, 290)]], solid=[oval(0, 168, 30), base, antler, [(2 * (808 - 540) / 3.76 - 140.6 - x, y) for x, y in antler]], ink=0.28, gap=2, shut=[(40, 150), (-40, 150)])
    w.ball(0, 168, 29, "sapphire", seg=14, n=9)
    w.cord([(w.X(-39), 0, w.Z(y)) for y in (226, 231, 236)], w.X(1.8), "steel_mid", n=4)
    w.gem((w.X(-39), 0, w.Z(253)), w.X(8), "blue_drop", tall=2.4, seg=4)
    w.cord([(w.X(41), 0, w.Z(y)) for y in (208, 216, 224)], w.X(1.8), "steel_mid", n=4)  # the right stone, whose chain is as grey as the ground
    w.gem((w.X(41), 0, w.Z(238)), w.X(5), "sapphire", tall=3.0, seg=4)
    return w


def master():
    w = staff(3, 80, 788)
    w.haft(246, 744, 12.5, "wood", seg=10)
    # the stone fills the hollow between the boughs: its drawing is spread to the greater width
    A, B, m = 34, 51, 161
    w.gem((0, 0, w.Z(m)), w.X(A), "sapphire", tall=B / A, deep=0.80, seg=6)
    shape = w.P((0, m - B), (A * 0.8, m - B * 0.45), (A, m), (A * 0.8, m + B * 0.45), (0, m + B), (-A * 0.8, m + B * 0.45), (-A, m), (-A * 0.8, m - B * 0.45))

    def touch(pic, a, xs, zs):
        from paint import inside, sample
        X, Z = np.meshgrid(xs, zs)
        return np.where(inside(shape, X, Z)[..., None], sample(pic, xs * 0.70, w.Z(m) + (zs - w.Z(m)) * 0.86), a)
    w.touch = touch
    w.gem((0, 0, w.Z(94)), w.X(8), "sapphire", tall=1.75, seg=4)
    w.cord([(0, 0, w.Z(114)), (0, 0, w.Z(104))], w.X(2), w.gold, n=4)
    for s in (1, -1):  # golden boughs round the stone
        w.bough([(s * 8, 244), (s * 36, 214), (s * 50, 178), (s * 40, 138), (s * 24, 118), (s * 25, 94)], 8, 1.2, "fine_gold", n=16)
        for a, b in (((s * 48, 170), (s * 60, 150)), ((s * 45, 152), (s * 48, 126)), ((s * 34, 212), (s * 56, 200)), ((s * 26, 116), (s * 38, 104))):
            w.bough([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 4), b], 4.4, 0.8, "fine_gold", n=5, seg=5)
        w.gem((w.X(s * 57), 0, w.Z(162)), w.X(7), "sapphire", tall=1.9, seg=4)
        drop(w, s * 41, 238, 36 if s < 0 else 26, "sapphire", "fine_gold")
    w.plate(both([(0, 176), (12, 200), (24, 214), (16, 236), (12, 252), (0, 252)]), w.X(15), mirror([[(4, 200), (14, 214), (6, 232)]]), rim=2.2, wide=1.8)
    w.jewel(0, 236, 8, 13, w.X(15.5))
    for y in (258, 410, 534, 732):
        w.ring(y, 17, 6, "gold" if y in (258, 732) else "steel_mid")
    w.haft(262, 404, 13, "wood")
    w.helix(264, 396, 12.5, 3.0, "gold", 2.0)
    w.helix(264, 330, 12.5, 2.4, "gold", 1.0, 3.1)
    w.jewel(0, 274, 6, 9, w.X(14.5))
    w.plait(416, 528, 14, "red_leather", "leather", strands=4, turns=2.5, wide=3)
    w.helix(650, 728, 12.5, 2.4, "gold", 1.2)
    w.turned([(738, 14), (744, 19), (754, 18), (788, 0.6)], "gold", seg=4, flat=True)
    w.jewel(0, 754, 5, 8, w.X(13.5))
    return w


def demonic():
    w = staff(4, 73, 796)
    w.cut((-95, 95), (58, 808), lambda r: 26 if r < 262 else 16, lambda x, r: "ember" if abs(x) < 21 and 136 < r < 180 else "char", step=9, solid=[oval(0, 158, 23)], shut=[(-17, 275), (13, 271)])
    w.ball(0, 158, 23, "ember", seg=14, n=9)
    return w


run({"1": crude, "2": quality, "3": master, "4": demonic}, "mage_staff.png", skip=("string", "blue_drop", "fine_gold"), middles=(147, 415, 684, 950), unit=1100, glow="red")
