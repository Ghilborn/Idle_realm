"""Dagger, tiers 1-4, after reference_art/weapons/tiers/dagger.png (the owner's second picture, 2026-12-24; the first is dagger_old.png).
Units are the picture's own pixels; x from each dagger's middle line."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S, G = 0.000575, 242


def crude():
    w = Sheet("dagger_t1", S, G, down=True, seed=6)
    w.cut((-108, 98), (112, 712), lambda r: 9 if r > 365 else 15 if r > 300 else 19, lambda x, r: "rust_iron" if r > 352 or abs(x) > 34 and r > 300 else "bone" if r < 186 else "old_wood", step=8, eps=0.7)
    return w


BLADE = {2: [(346, 25), (355, 26), (367, 28), (377, 34), (384, 39), (392, 36), (403, 33), (415, 31), (439, 28.5), (475, 26), (523, 25), (559, 24), (583, 22.5), (607, 20.5), (631, 17.5), (655, 14), (679, 9.5), (700, 4.5), (712, 0.4)],
         3: [(345, 34), (355, 32.5), (367, 33), (376, 38), (384, 46), (392, 43.5), (403, 39.5), (415, 36.5), (439, 33.5), (475, 32), (523, 32), (559, 32.5), (583, 32), (607, 29.5), (631, 26.5), (655, 21.5), (679, 15), (700, 7), (712, 0.4)],
         4: [(348, 36), (355, 34), (367, 34.5), (376, 40), (385, 49), (392, 46.5), (403, 42.5), (415, 38.5), (439, 33.5), (475, 31.5), (523, 31), (559, 31), (583, 30), (607, 28.5), (631, 25.5), (655, 21), (679, 14), (700, 6.5), (713, 0.4)]}
FULLER = {2: (0.34, 592), 3: (0.35, 612), 4: (0.52, 640)}
# the blade beside the gilt tongue: not part of the traced guard
OFF = {2: [(23, 352), (30, 349), (36, 354), (45, 358), (62, 360), (62, 475), (0, 475), (0, 446), (8, 425), (20.5, 384), (17, 365)],
       3: [(22, 357), (33, 351), (37, 349.5), (44, 353), (60, 364), (62, 475), (0, 475), (0, 426), (10.5, 407), (27, 387), (19, 364)],
       4: [(13, 371), (22, 362), (33, 355), (40, 353), (47, 357), (48, 366), (62, 372), (62, 475), (0, 475), (0, 416), (15, 389), (8, 374)]}

# the bodies of the guards and of the last pommel, a little inside the drawn outline (right halves)
GUARD = {2: [(0, 304), (6, 316), (20, 315.5), (34, 327.5), (47, 318.5), (71, 327.5), (83, 317.5), (97, 334), (83, 351), (71, 340), (47, 349), (35, 341), (22, 349), (16, 366), (19, 384), (8, 423), (0, 442)],
         3: [(0, 313), (25, 314), (52, 322), (60, 329), (85, 340), (110.5, 343), (108, 354), (102, 364), (95, 371), (87, 377), (84, 367), (78, 354), (63, 343), (40, 345), (30, 350), (21, 360), (25, 386), (9, 405), (0, 421)],
         4: [(0, 282), (10, 293), (21, 294), (23, 311), (31, 321), (48, 313), (50, 305), (59, 294), (69, 278), (71, 289), (69, 312), (64, 325), (84, 326), (96, 317), (99, 303), (107, 322), (108, 341), (99, 363), (85, 379), (88, 368), (84, 352), (71, 345), (57, 345), (51, 357), (44, 353), (31, 349), (20, 358), (14, 364), (8, 372), (13, 387), (0, 412)]}
POMMEL = {2: [(0, 107), (13, 124), (19, 129), (18.5, 137), (32, 146.5), (21, 160), (17, 169), (17, 177), (0, 177)],
          3: [(0, 106), (12, 109), (20, 116), (24, 126), (28.5, 125), (29, 134), (36, 141), (25, 154), (20, 166), (19, 172), (0, 172)],
          4: [(0, 107), (10, 119), (17, 140), (19, 127), (27, 136), (32, 154), (26, 152), (18, 161), (18, 171), (18, 173), (0, 173)]}


def clean(pic, a, xs, zs):
    """Tier 4: the green light drifting across the picture stays off the steel and the gilt; only the stones and the runes are green."""
    X, Z = np.meshgrid(xs, zs)
    U, R = np.abs(X / S), Z / S + G
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    half = np.interp(R, [y for y, _ in BLADE[4]], [x for _, x in BLADE[4]])
    panel = np.interp(R, [400, 440, 475, 560, 583, 607, 625, 640], [22, 15.5, 15.5, 15.5, 14, 10, 5, 0])
    on = R > 416
    over = np.clip((g - np.maximum(r, b) * 1.02) / 0.05, 0, 1)
    steel = on & (U > panel) & (U < half + 6)
    side = on & (U <= panel) & (U > 8.2)
    rest = (~on) & (U > 24) & (R > 352)
    out = a.copy()
    v = r * 0.98
    for m, col in ((steel | rest, np.dstack([v, v * 1.01, v * 1.05])), (side, np.dstack([r, np.minimum(g, r * 0.80 + 0.02), np.minimum(b, r * 0.60 + 0.03)]))):
        k = (over * m)[..., None]
        out = out * (1 - k) + col * k
    dim = (on & (U <= panel) & (g < 0.42))[..., None]  # the ground between the runes stays dark
    out = np.where(dim, np.dstack([r * 0.9, r * 0.9 + (g - r) * 0.35, r * 0.9 + (b - r) * 0.4]), out)
    n = max(1, int(round(16 * S / abs(zs[1] - zs[0]))))  # the steel is brushed along the blade, which wipes out the last of the smoke and a scratch
    m = (steel & (R > 432) & (R < 622)).astype(np.float32)
    top = np.cumsum(np.vstack([np.zeros((1,) + out.shape[1:]), out * m[..., None]]), 0)
    cnt = np.cumsum(np.vstack([np.zeros((1, m.shape[1])), m]), 0)
    k = np.arange(len(zs))
    lo, hi = np.maximum(k - n, 0), np.minimum(k + n + 1, len(zs))
    mean = (top[hi] - top[lo]) / np.maximum(cnt[hi] - cnt[lo], 1)[..., None]
    out = out + (mean - out) * (m * np.clip((R - 432) / 8, 0, 1) * np.clip((622 - R) / 8, 0, 1))[..., None]
    lit = (np.clip((g - 0.52) / 0.20, 0, 1) * np.clip((g - r - 0.10) / 0.10, 0, 1) * ((U <= 8.2) & (R > 428) & (R < 590)))[..., None]
    out = out * (1 - lit) + np.array([0.50, 1.0, 0.72]) * lit
    return out.astype(np.float32)


def fine(t):
    w = Sheet(f"dagger_t{t}", S, G, down=True, seed=t)
    if t == 4:
        w.stone = "emerald"
        w.touch = clean
    rows, (wide, to) = BLADE[t], FULLER[t]
    y0, y1 = rows[0][0], rows[-1][0]
    at = [(y - y0) / (y1 - y0) for y, _ in rows]
    end = (to - y0) / (y1 - y0)
    w.blade(w.Z(y0), w.Z(y1), [(q, w.X(r)) for q, (_, r) in zip(at, rows)], [(0, 0.0050), (0.7, 0.0042), (1, 0.0007)], w.steel, w.steel, fuller=wide, fuller_to=end, core="steel_mid" if t < 4 else "steel_dark",
            rows=sorted(at + [end - 0.10, end - 0.04, end]))
    # guard with the tongue that lies on the blade
    off = [OFF[t], [(-x, y) for x, y in OFF[t]]]
    if t == 4:  # ink between wing and collar
        gap = [(25.5, 284), (42, 284), (42, 303), (29, 307), (25.5, 303)]
        off += [gap, [(-x, y) for x, y in gap]]
    box = {2: ((-106, 106), (306, 450)), 3: ((-118, 118), (308, 430)), 4: ((-116, 116), (268, 420))}[t]

    def metal(x, r):
        if t == 2:
            return w.gold if abs(x) < 17 or 38 < abs(x) < 57 else "steel"
        return "ebony" if t == 4 and 38 < abs(x) < 86 and r > 322 else w.gold
    w.cut(*box, lambda r: 12 if r < 372 else 11, metal, drop=off, solid=[both(GUARD[t])], step=8, eps=0.45, sides="tblr" if t == 4 else "blr")
    # grip
    grip = {2: (180, 303, 17, 21, "leather"), 3: (183, 298, 20, 23, "night_leather"), 4: (188, 292, 19, 21, "leather")}[t]
    w.turned([(grip[0], grip[2]), ((grip[0] + grip[1]) / 2, (grip[2] + grip[3]) / 2 + 0.6), (grip[1], grip[3])], grip[4], squash=0.88, seg=16)
    if t == 2:
        w.ring(175.5, 18.5, 4.8, squash=0.92)
        w.ring(307, 22.5, 5.5, squash=0.92)
    if t == 3:
        for a, b, r in ((167, 184, 19.5), (296, 313, 23.5)):
            w.turned([(a, r - 1), (a + 1.5, r + 0.6), (a + 4, r + 0.6), (a + 5, r - 1.4), (b - 5, r - 1.4), (b - 4, r + 0.8), (b - 1.5, r + 0.8), (b, r - 1)], w.gold, squash=0.92, seg=16)
    if t == 4:
        w.turned([(288, 21), (292, 24.5), (297, 24.5), (301, 22), (316, 24)], w.gold, squash=0.90, seg=14)
        w.turned([(160, 10), (168, 16), (172, 19.5), (177, 20.5), (182, 19.5), (190, 19)], w.gold, squash=0.90, seg=14)
    # pommel
    w.cut((-50, 50), {2: (98, 177), 3: (98, 172), 4: (98, 173)}[t], {2: 15, 3: 19, 4: lambda r: 13 if r < 165 else 17}[t],
          lambda x, r: ("steel" if abs(x) < 24 and r < 128 else w.gold) if t == 2 else ("sapphire" if r < 126 and abs(x) < 23 else w.gold) if t == 3 else "emerald" if abs(x) < 15 and r < 144 else "ebony" if r < 168 else w.gold, step=7, eps=0.45, sides="tlr", solid=[both(POMMEL[t])], drop=[[(k * x, y) for x, y in [(0, 90)] + POMMEL[t][:-1] + [(60, POMMEL[t][-1][1]), (60, 90)]] for k in (1, -1)])
    if t == 3:
        w.ball(0, 129, 23.3, "sapphire", seg=10, n=7)
    if t == 4:
        w.turned([(105, 0.6), (114, 6.5), (124, 12), (134, 16.5), (141, 17.5), (150, 13), (160, 5)], "emerald", seg=8, flat=True)
    # necks that join guard, grip and pommel
    for a, b, k in {2: [(150, 176, 14), (300, 332, 15)], 3: [(146, 172, 15), (306, 332, 16)], 4: [(296, 330, 15)]}[t]:
        w.turned([(a, k * 0.75), ((a + b) / 2, k), (b, k * 0.75)], w.gold, squash=0.80, seg=12)
    # stones
    J = {2: [(0, 334, 10, 17, 0.0068, 0.0036), (83, 334, 8, 8, 0.0062, 0.0022), (-83, 334, 8, 8, 0.0062, 0.0022), (47, 333.5, 5, 4.5, 0.0064, 0.0016), (-47, 333.5, 5, 4.5, 0.0064, 0.0016), (0, 388, 5, 9, 0.0058, 0.0018), (0, 145, 9, 13, 0.0082, 0.0030)],
         3: [(0, 335.5, 13.5, 18.5, 0.0068, 0.0040), (0, 394, 5.5, 11.5, 0.0060, 0.0018), (0, 144, 5, 12.5, 0.0108, 0.0018)],
         4: [(0, 302, 5.5, 9.5, 0.0112, 0.0020), (0, 389, 7, 12.5, 0.0060, 0.0022), (94.5, 339, 7.5, 9, 0.0052, 0.0022), (-94.5, 339, 7.5, 9, 0.0052, 0.0022), (0, 174, 5, 9.5, 0.0096, 0.0018), (0, 238, 5.5, 10.5, 0.0101, 0.0018)]}[t]
    for x, y, a, b, base, high in J:
        w.jewel(x, y, a, b, base, high, bezel=False)
    if t == 4:  # the great stone, six sided
        c = (0, 341)
        for f, d in ((1.0, 0.0078), (0.72, 0.0104)):
            w.patch([(y, h) for y, h in ((c[1] + (q - c[1]) * f, max(0.3, r * f)) for q, r in ((317.5, 0.3), (328, 15.5), (341, 15.5), (354, 15.5), (365.5, 0.3)))], "emerald", d, thick=0.0030, cols=5)
    return w


run({"1": crude, "2": lambda: fine(2), "3": lambda: fine(3), "4": lambda: fine(4)}, "dagger.png", (200, 514, 830, 1145), unit=1344, glow="green", skip=("string",))
