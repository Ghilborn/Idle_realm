"""Plate shield, tiers 1-4, after reference_art/weapons/tiers/plate_shield.png. The face looks to -Y; its back (planks, a grip and an arm strap) is our own."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

S, MID = 0.00288, 325
SHAPE = [(161, 1), (169, 14), (177, 29), (183, 45), (188, 64), (192, 90), (195, 107), (202, 110), (230, 110), (262, 109), (290, 106), (320, 101), (350, 93), (380, 82), (410, 67), (435, 51), (460, 32), (478, 14), (490, 1)]


def curved(v):
    """Bellied toward the front, with a soft ridge down the middle."""
    x = min(1.0, abs(v[0]) / 0.32)
    z = min(1.0, abs(v[2]) / 0.50)
    return np.array([v[0], v[1] - 0.070 * (1 - x * x) - 0.012 * (1 - x) - 0.018 * (1 - z * z), v[2]])


SEAMS = ((262, 90), (376, 62))


def iron(pic, a, xs, zs):
    """The crude shield's face: beaten, rusting plates in place of the planks, with the beast's worn paint (taken clean from tier 2) left on them."""
    from paint import inside, sample, smooth
    X, Z = np.meshgrid(xs, zs)
    U, R = X / S, MID - Z / S
    c = np.array([0, 318.0])
    ring = []
    for y, h in SHAPE + [(y, -h) for y, h in SHAPE[::-1]]:
        p = np.array([h, y])
        d = c - p
        ring.append(tuple(p + d / np.linalg.norm(d) * 12))
    here = inside(ring, U, R)
    rng = np.random.default_rng(11)

    def cloud(size, n=4):
        """Soft noise about 0; size: the biggest blotch, in units."""
        out = np.zeros(U.shape, np.float32)
        for k in range(n):
            s = size / 2 ** k
            g = rng.normal(size=(int(400 / s) + 3, int(300 / s) + 3))
            x, y = (U + 140) / s, (R - 130) / s
            i, j = np.clip(y.astype(int), 0, g.shape[0] - 2), np.clip(x.astype(int), 0, g.shape[1] - 2)
            f, e = np.clip(y - i, 0, 1), np.clip(x - j, 0, 1)
            f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e)
            out += (((g[i, j] * (1 - e) + g[i, j + 1] * e) * (1 - f) + (g[i + 1, j] * (1 - e) + g[i + 1, j + 1] * e) * f) / 2 ** k).astype(np.float32)
        return out
    tone = 0.42 + 0.045 * cloud(60) + 0.045 * cloud(7, 4)
    # hammer marks: shallow bowls, lit on their lower right
    for _ in range(260):
        x, y, r = rng.uniform(-110, 110), rng.uniform(165, 485), rng.uniform(5, 11)
        dx, dy = (U - x) / r, (R - y) / r
        q = dx * dx + dy * dy
        tone += np.where(q < 1, (dx + dy) * 0.045 * (1 - q), 0)
    for _ in range(46):  # scratches
        x, y, t, L = rng.uniform(-95, 95), rng.uniform(175, 460), rng.uniform(-0.5, 1.4), rng.uniform(8, 34)
        dx, dy = U - x, R - y
        along, off = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)
        k = np.clip(1 - np.abs(along) / L, 0, 1)
        tone += k * (0.16 * np.exp(-((off / 0.5) ** 2)) - 0.12 * np.exp(-(((off - 1.1) / 0.7) ** 2)))
    face = np.dstack([tone * 1.0, tone * 0.985, tone * 0.97])
    seam = np.zeros(U.shape)
    low = np.zeros(U.shape)
    for y, _ in SEAMS:  # the lip of the upper plate, and its shadow
        d = R - y - 0.8 * np.sin(U / 13)
        seam += np.exp(-((d / 1.3) ** 2))
        low += np.where(d > 0, np.exp(-d / 9), 0)
        face += (0.13 * np.exp(-(((d + 2.6) / 1.1) ** 2)))[..., None]
    rust = np.clip(smooth(0.45, 1.7, cloud(30, 6) + 1.0 * low + 0.5 * smooth(400, 480, R)), 0, 1)[..., None] * 0.85
    face = face * (1 - rust) + np.array([0.44, 0.235, 0.125]) * (0.35 + tone[..., None] * 1.1 + 0.16 * cloud(9, 4)[..., None]) * rust
    # the paint: what is not blue in the second picture
    was, pic.affine = pic.affine, [[1 / S, 0, 414], [0, -1 / S, MID]]
    b = sample(pic, xs, zs, pic.affine)
    pic.affine = was
    paint = 1 - smooth(0.05, 0.13, b[..., 2] - b[..., 0])
    paint *= 1 - 0.9 * smooth(0.75, 1.25, cloud(16, 5) + 0.3 * low)  # flaked away
    body = smooth(-86, -78, U) * (1 - smooth(82, 90, U)) * smooth(196, 204, R) * (1 - smooth(428, 436, R))
    paint = (paint * body * 0.92)[..., None]
    face = face * (1 - paint) + (b * 0.85 + 0.05) * (0.75 + 0.6 * tone[..., None]) * paint
    face *= (1 - 0.75 * np.clip(seam, 0, 1))[..., None]
    return np.where(here[..., None], np.clip(face, 0, 1), a).astype(np.float32)


def shield(t):
    w = Sheet(f"plate_shield_t{t}", S, MID, seed=t)
    w.warp = curved
    w.faces = (-1,)
    inner = [(y, max(0.6, h - 9)) for y, h in SHAPE if 168 < y < 482]
    w.patch(inner, "beaten_iron" if t == 1 else "royal", 0.004, thick=0.006, cols=13)
    # the back: planks
    w.faces = (1,)
    w.patch([(y, h - 4 if h > 6 else 0.6) for y, h in SHAPE if 162 < y < 488], "back_iron" if t == 1 else "back_wood", 0.010, thick=0.008, cols=13)
    w.fine = True
    for x in () if t == 1 else (-66, -33, 0, 33, 66):
        lim = [y for y, h in SHAPE if h > abs(x) + 8]
        w.patch([(y, x - 0.8, x + 0.8) for y in np.linspace(lim[0], lim[-1], 12)], "ink", 0.0106, thick=0.001, cols=2)
    w.fine = False
    # the rim, standing proud all round
    ol = [(h, y) for y, h in SHAPE] + [(-h, y) for y, h in SHAPE[::-1]]
    out = [(w.X(x), w.Z(y)) for x, y in ol]
    fine_ = []
    for (a, b) in zip(out, out[1:] + out[:1]):
        fine_ += [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)]
    c = np.array([0, w.Z(318)])
    m = "crude_iron" if t == 1 else w.gold
    R = []
    for p in fine_ + fine_[:1]:
        p = np.array(p)
        d = c - p
        q = p + d / np.linalg.norm(d) * w.X(15)
        R.append([(p[0], 0.012, p[1]), (p[0], -0.007, p[1]), ((p[0] * 0.6 + q[0] * 0.4), -0.012, (p[1] * 0.6 + q[1] * 0.4)), (q[0], -0.009, q[1]), (q[0], 0.0, q[1]), (q[0], 0.012, q[1])])
    w.rings(R, m, close=False)
    w.faces = (-1,)
    if t > 2:  # stones set in the rim
        for x, y, a, b in ((0, 181, 8, 15), (0, 468, 8, 14), (93, 211, 8, 9), (-93, 211, 8, 9), (92, 308, 7, 6), (-92, 308, 7, 6)):
            w.kite(w.X(x), w.Z(y), w.X(a), w.X(b), 0.0095, 0.007, w.stone)
    else:
        w.warp = None
        for x, y in ((0, 175), (99, 203), (-99, 203), (99, 290), (-99, 290), (72, 385), (-72, 385), (0, 474)):
            p = curved(np.array([w.X(x), -0.011, w.Z(y)]))
            w.gem(tuple(p), w.X(4.2), m, seg=8)
    if t == 1:  # three plates, riveted one over the other, and a mend
        for y, half in SEAMS:
            for x in np.arange(-half, half + 1, half / 4):
                p = curved(np.array([w.X(x), -0.0045, w.Z(y - 6)]))
                w.gem(tuple(p), w.X(3.1), "crude_iron", seg=7)
        w.warp = curved
        w.patch([(200 + k * 7, 50 + k * 1.2, 82 + k * 0.6) for k in range(5)], "beaten_iron", 0.0075, thick=0.004, cols=5)
        w.warp = None
        for x, y in ((55, 204), (78, 204), (59, 224), (80, 224)):
            w.gem(tuple(curved(np.array([w.X(x), -0.0080, w.Z(y)]))), w.X(2.8), "crude_iron", seg=7)
        w.sharp, w.touch = 3, iron
    # grip and arm strap
    w.warp = None
    for x, z in ((0.060, 0.0), (-0.085, 0.0)):
        base = curved(np.array([x, 0.008, z]))[1]
        w.tube([(x, base, z + 0.090), (x, base + 0.065, z + 0.075), (x, base + 0.090, z), (x, base + 0.065, z - 0.075), (x, base, z - 0.090)], [(0, 0.016), (0.5, 0.018), (1, 0.016)], "strap", n=13, seg=6, squash=0.28)
        for s in (1, -1):
            w.gem((x, base + 0.004, z + s * 0.092), 0.009, "crude_iron" if t == 1 else "steel_mid", tall=1, seg=8)
    return w


run({str(t): (lambda t=t: shield(t)) for t in (1, 2, 3, 4)}, "plate_shield.png", (141, 414, 687, 960.5), unit=1100, skip=("string", "back_iron", "back_wood", "strap", "ink"))
