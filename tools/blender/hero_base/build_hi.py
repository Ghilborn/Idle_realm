"""Bald base bodies at 292 voxels, posed (weight on the left leg, chest turned and leaning).
Shapes are authored in units (112 to the crown) and voxelised straight to the grid."""
import math
import os

os.environ.setdefault("HERO_S", str(292 / 112))
import numpy as np  # noqa: E402
import build as B  # noqa: E402
from build import PARTS, SKIN, CLOTH, S, X, Y, Z, lin  # noqa: E402

XS, YS, ZS = X[:, 0, 0], Y[0, :, 0], Z[0, 0, :]
I3 = np.eye(3)


def rot(yaw=0, pitch=0, roll=0):
    """Degrees. yaw about z, pitch about x (+ leans forward), roll about y (+ tips to its left)."""
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    ry = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    return rz @ rx @ ry


class Frame:
    def __init__(self, r=I3, pivot=(0, 0, 0), move=(0, 0, 0)):
        self.r, self.p, self.m = r, np.array(pivot, float), np.array(move, float)

    def __call__(self, q):
        return self.r @ (np.array(q, float) - self.p) + self.p + self.m

    def inv(self, x, y, z):
        d = [v - a - b for v, a, b in zip((x, y, z), self.p, self.m)]
        return [sum(self.r[j, i] * d[j] for j in range(3)) + self.p[i] for i in range(3)]


W = Frame()


class Body:
    """One smooth-blended field with a part label, built primitive by primitive in small boxes."""

    def __init__(self):
        self.d = np.full(X.shape, 6, np.float32)
        self.best = np.full(X.shape, 6, np.float32)
        self.lab = np.zeros(X.shape, np.uint8)
        self.f, self.part, self.k = W, 0, 1.0

    def at(self, frame, part):
        self.f, self.part = frame, PARTS.index(part)
        return self

    def region(self, c, rad):
        c = self.f(c)
        sl = []
        for v, a in zip((XS, YS, ZS), c):
            i0, i1 = np.searchsorted(v, (a - rad, a + rad))
            sl.append(slice(max(i0, 0), max(i1, 1)))
        sl = tuple(sl)
        return sl, self.f.inv(X[sl], Y[sl], Z[sl])

    def put(self, sl, d, k, cut):
        d = d.astype(np.float32)
        o = self.d[sl]
        if cut:                                                   # smooth subtraction
            h = np.clip(.5 - .5 * (o + d) / k, 0, 1)
            self.d[sl] = o + (-d - o) * h + k * h * (1 - h)
            return
        self.d[sl] = B.smin(o, d, k) if k > .02 else np.minimum(o, d)
        b = d < self.best[sl]
        self.best[sl] = np.where(b, d, self.best[sl])
        self.lab[sl] = np.where(b, self.part, self.lab[sl])

    def ell(self, c, r, k=1.0, cut=False, e=2.0):
        sl, (x, y, z) = self.region(c, max(r) * 1.1 + 2.5)
        q = [np.abs(v - a) / b for v, a, b in zip((x, y, z), c, r)]
        n = (q[0] ** e + q[1] ** e + q[2] ** e) ** (1 / e)
        # close to a true distance, so thin shapes blend properly
        g = np.sqrt(sum((v / b) ** 2 for v, b in zip(q, r))) + 1e-4
        d = np.where(n < 1, (n - 1) * min(r), np.minimum((n - 1) * n / g, (n - 1) * max(r)))
        self.put(sl, d, k, cut)

    def mus(self, a, b, r0, rm, r1, k=1.0, mid=.45, cut=False, sy=1.0):
        """A spindle from a to b: end radii r0, r1 and rm at `mid`."""
        a, b = np.array(a, float), np.array(b, float)
        sl, (x, y, z) = self.region((a + b) / 2, np.linalg.norm(b - a) / 2 + max(r0, rm, r1) * max(sy, 1) + 2.5)
        v = b - a
        p = [x - a[0], y - a[1], z - a[2]]
        t = np.clip(sum(q * w for q, w in zip(p, v)) / (v @ v), 0, 1)
        u = np.where(t < mid, t / mid, (1 - t) / (1 - mid))
        u = u * u * (3 - 2 * u)
        r = np.where(t < mid, r0, r1) * (1 - u) + rm * u
        d = np.sqrt((p[0] - t * v[0]) ** 2 + ((p[1] - t * v[1]) / sy) ** 2 + (p[2] - t * v[2]) ** 2) - r
        self.put(sl, d, k, cut)

    def cap(self, a, b, r0, r1=None, k=1.0, cut=False):
        r1 = r0 if r1 is None else r1
        self.mus(a, b, r0, (r0 + r1) / 2, r1, k, .5, cut)


def build(f=False):
    b = Body()
    g = .88 if f else 1.14                                        # limb girth
    # ---------------------------------------------------------------- pose
    hipf = Frame(rot(yaw=-5, roll=-5), (0, 0, 55), (1.6, 0, 0))
    chest = Frame(rot(yaw=7, pitch=4, roll=-4.5), (0, 0, 64), (1.5, -.2, 0))
    neck_at = chest((0, .8, 92))
    headf = Frame(rot(), (0, 0, 0), np.round((neck_at - np.array((0, .8, 92)) + (0, -.7, -.3)) * S) / S)
    # ---------------------------------------------------------------- torso
    b.at(chest, "torso")
    if f:
        b.ell((0, .3, 79), (8.0, 4.7, 11), 2.5, e=2.4)
        b.ell((0, .2, 86), (8.4, 3.5, 4.6), 2.5, e=2.4)
        b.ell((0, 0, 66), (6.0, 3.9, 8), 3)
        for s in (-1, 1):
            b.mus((s * 1.4, -3.3, 88.2), (s * 9.2, -.6, 89.2), .6, .7, .7, .8)            # collar bone
            b.mus((s * .8, 1.4, 95), (s * 8.6, 1.0, 88.8), 1.6, 1.7, 1.5, 2)              # trapezius
            b.mus((s * 7.2, 2.4, 84), (s * 5.0, 2.2, 68), 1.6, 2.4, 1.0, 1.5)             # lat
            b.ell((s * 4.0, -4.3, 80.2), (3.7, 3.6, 3.7), .8)                              # bust
            b.mus((s * 2.6, 3.6, 84), (s * 1.6, 2.4, 62), 1.2, 1.5, 1.4, 1.2)             # back, either side of the spine
            b.mus((s * 5.6, -1.2, 72), (s * 6.2, -1.2, 60), 1.0, 1.5, 1.4, 1.2)           # oblique
            for z in (75.2, 71.6, 68):
                b.ell((s * 1.75, -3.1, z), (1.65, 1.2, 1.7), .9, e=2.4)
            b.ell((s * 1.8, -3.0, 62.8), (1.9, 1.5, 3.4), .6)
    else:
        b.ell((0, .5, 79.5), (10.0, 5.6, 12), 2.5, e=2.5)
        b.ell((0, .4, 86.2), (10.6, 4.3, 5.0), 2.5, e=2.5)
        b.ell((0, 0, 65), (7.1, 4.3, 8), 3)
        for s in (-1, 1):
            b.mus((s * 1.5, -4.0, 88.6), (s * 11.4, -.8, 89.6), .7, .9, .8, .8)
            b.mus((s * .8, 1.6, 96), (s * 11, 1.0, 89), 2.3, 2.6, 1.8, 2)
            b.mus((s * 9.4, 2.6, 85), (s * 6.0, 2.6, 66), 2.2, 3.5, 1.2, 1.5)
            b.ell((s * 4.7, -4.2, 83.2), (4.7, 2.5, 4.2), .6, e=2.5)                       # pec
            b.mus((s * 6.5, -3.8, 84.2), (s * 12.0, -.6, 86), 2.5, 2.4, 1.6, 1)            # pec into the shoulder
            b.mus((s * 3.0, 4.6, 86), (s * 1.9, 3.0, 62), 1.6, 2.0, 1.8, 1.2)
            b.ell((s * 5.6, 4.6, 83.4), (3.6, 1.8, 4.0), 1.0)                              # shoulder blade
            b.mus((s * 7.0, -1.6, 73), (s * 7.2, -1.4, 60.5), 1.2, 2.0, 1.9, 1.0)          # oblique
            for i, (x, y, z) in enumerate(((8.3, -2.8, 77.4), (7.9, -3.2, 74.6), (7.3, -3.4, 71.8))):   # serratus
                b.mus((s * (x + .9), y + 2.0, z + 1.2), (s * (x - 1.1), y - .4, z - .3), .7, 1.05, .5, .35)
            for z, h in ((75.4, 1.65), (71.6, 1.75), (67.7, 1.8)):
                b.ell((s * 2.15, -4.2, z), (2.05, 1.45, h), .4, e=2.8)
            b.ell((s * 2.1, -3.7, 62.4), (2.1, 1.6, 3.4), .6, e=2.4)
    # ---------------------------------------------------------------- hips
    b.at(hipf, "hips")
    if f:
        b.ell((0, .2, 56.4), (8.9, 4.8, 6.6), 2.5, e=2.3)
        for s in (-1, 1):
            b.ell((s * 4.0, 3.3, 54.4), (4.3, 3.9, 4.6), 1.2)
            b.ell((s * 6.2, 0, 53), (2.9, 3.8, 5), 2)
    else:
        b.ell((0, .2, 57), (7.8, 4.6, 6.4), 2.5, e=2.4)
        b.ell((0, -3.2, 52), (2.2, 2.1, 2.6), 1.4)
        for s in (-1, 1):
            b.ell((s * 3.8, 3.2, 54.6), (3.9, 3.6, 4.6), 1.2)
    # ---------------------------------------------------------------- legs
    legs = {}
    for s, side, kn, an, yaw in ((1, "l", (7.2, 1.0, 30.4), (8.0, 4.4, 5.4), 26), (-1, "r", (-8.6, -4.6, 30.8), (-10.4, -3.8, 5.4), -14)):
        q = .9 if f else 1
        hp = hipf((s * 4.7, .2, 54))
        kn, an = np.array(kn) * (q, 1, 1) + ((.4, 0, 0)), np.array(an) * (q, 1, 1) + ((.4, 0, 0))
        legs[side] = (kn, an, yaw)
        out = np.array((s, 0, 0.0))
        fwd = np.array((math.sin(math.radians(yaw * .6)), -math.cos(math.radians(yaw * .6)), 0))
        b.at(W, "thigh_" + side)
        b.mus(hp, kn + (0, .4, 1), 4.4 * (1.06 if f else 1.04), 5.0, 2.6 * g, 2.0, .28)
        # quads: outer, middle, inner teardrop; hamstrings
        b.mus(hp + fwd * 1.8 + out * 2.0 + (0, 0, -3), kn + fwd * .9 + out * 1.9 + (0, 0, 3.0), 1.6, 3.1 * g, 1.3 * g, .8, .5)
        b.mus(hp + fwd * 2.6 + (0, 0, -3), kn + fwd * 1.6 + (0, 0, 3.4), 1.6, 2.9 * g, 1.2 * g, .7, .45)
        b.mus(hp + fwd * 1.4 - out * 1.4 + (0, 0, -8), kn + fwd * 1.2 - out * 1.7 + (0, 0, 2.4), 1.4, 2.6 * g, 1.7 * g, .8, .68)
        b.mus(hp - fwd * 2.4 + (0, 0, -4), kn - fwd * 1.2 + (0, 0, 0), 2.2, 3.4 * g, 1.6 * g, 1.2, .45)
        b.ell(kn + fwd * 2.2 + (0, 0, .4), (1.75 * g, 1.3, 2.0 * g), .7, e=2.6)                              # kneecap
        b.ell(kn + fwd * 1.5 + (0, 0, -2.6), (1.4 * g, 1.2, 1.3), .8)
        b.at(W, "shin_" + side)
        b.mus(kn, an, 2.8 * g, 2.9 * g, 1.75 * g, 1.2, .3)
        top, low = kn * .86 + an * .14, kn * .42 + an * .58
        b.mus(top - fwd * 1.4 + out * 1.4, low - fwd * 1.3 + out * .9, 1.2, 2.7 * g, 1.0, .7, .4)            # calf heads
        b.mus(top - fwd * 1.4 - out * 1.5, low - fwd * 1.3 - out * .9 + (0, 0, -1.5), 1.2, 2.8 * g, 1.0, .7, .42)
        b.mus(top + fwd * 1.3 + out * .7, kn * .2 + an * .8 + fwd * .9, 1.1, 1.75 * g, .9, .8, .35)          # shin
        b.mus(low - fwd * 1.2, an - fwd * 1.7 + (0, 0, -2), 1.0, .9, .85, .8)                                # tendon
        b.ell(an - out * 1.5 + (0, 0, .5), (.9, 1.0, 1.0), .7)
        b.ell(an + out * 1.5 + (0, 0, -.2), (.9, 1.0, 1.0), .7)
        # foot, in its own turned frame: heel at the ankle, toes along -y
        ff = Frame(rot(yaw=yaw), (0, 0, 0), (an[0], an[1], 0))
        b.at(ff, "foot_" + side)
        h = .88 if f else 1.0
        b.ell((0, 1.3 * h, 2.1), (2.0 * h, 2.5 * h, 2.3), 1.0)
        b.mus((0, 0, 4.2), (-s * .3, -6.4 * h, 1.7), 2.2 * h, 1.9 * h, 1.35 * h, 1.2)
        b.mus((s * .7, .4, 2.0), (s * 1.5 * h, -6.0 * h, 1.15), 1.6 * h, 1.4 * h, 1.1 * h, 1.2)
        b.ell((-s * 1.1 * h, -6.7 * h, 1.35), (1.45 * h, 1.7 * h, 1.3), .9)
        for i, (x, l, r) in enumerate(((-1.95, 3.5, .95), (-.35, 3.5, .62), (.95, 3.1, .58), (2.1, 2.5, .54), (3.1, 1.9, .5))):
            x *= s * h
            a = (x * .86, -7.0 * h + i * .42, 1.15)
            t = (x, -7.6 * h - l * h + i * .25, r * .9)
            b.cap(a, t, r * h * .85, r * h, .05)
    # ---------------------------------------------------------------- arms
    hands = {}
    for s, side, el, wr in ((1, "l", (4.2, 2.2, -17.0), (2.2, -4.4, -15.0)), (-1, "r", (-3.6, 1.4, -17.2), (-2.6, -3.4, -15.2))):
        sh = chest((s * (10.0 if f else 12.6), .6, 86.4))
        q = .94 if f else 1
        el = sh + np.array(el) * q
        wr = el + np.array(wr) * q
        out = np.array((s, 0, 0.0))
        fwd = np.array((0, -1, 0.0))
        b.at(W, "uarm_" + side)
        b.mus(sh, el, 2.6 * g, 2.4 * g, 1.9 * g, 1.0, .4)
        b.mus(sh + out * .6 + (0, 0, 2.0), sh * .55 + el * .45 + out * .5, 2.5 * g, 3.3 * g, .9, 1.8, .3)           # side deltoid
        b.mus(sh + fwd * 1.8 - out * .6 + (0, 0, 1.6), sh * .6 + el * .4 + fwd * .6, 2.0 * g, 2.5 * g, .8, 1.4, .34)   # front deltoid
        b.mus(sh - fwd * 1.9 + (0, 0, 1.4), sh * .62 + el * .38 - fwd * .4, 2.0 * g, 2.4 * g, .8, 1.4, .34)            # rear deltoid
        b.mus(sh * .72 + el * .28 + fwd * 1.1, el + fwd * .9 + (0, 0, 1.0), 1.3, 2.6 * g, 1.2, 1.1, .5)              # biceps
        b.mus(sh * .74 + el * .26 - fwd * 1.2 + out * .4, el - fwd * 1.2 + (0, 0, 2.2), 1.3, 2.6 * g, 1.2, 1.1, .42)  # triceps
        b.ell(el - fwd * 1.4 + (0, 0, -.2), (1.1, 1.0, 1.3), .6)
        b.at(W, "farm_" + side)
        b.mus(el, wr, 2.1 * g, 2.3 * g, 1.45 * g, 1.0, .25)
        b.mus(el + out * 1.0 + fwd * .4 + (0, 0, 2.2), el * .35 + wr * .65 + out * .5 + fwd * .4, 1.0, 2.2 * g, .9, .6, .42)
        b.mus(el - out * .9 + (0, 0, .2), el * .35 + wr * .65 - out * .4, 1.2, 2.1 * g, .9, .6, .35)
        # hand frame: wrist at the origin, fingers down, knuckles outward, thumb forward
        hf = Frame(rot(yaw=s * 12, pitch=-9), (0, 0, 0), wr)
        hands[side] = hf
        b.at(hf, "hand_" + side)
        h = .86 if f else 1.0
        b.cap((0, 0, .6), (0, -.2, -1.6), 1.45 * g, 1.6 * h, .8)
        b.ell((s * .1, -.2, -3.7 * h), (1.25 * h, 2.5 * h, 2.9 * h), .8, e=2.6)
        for i in range(4):
            y = (-1.95 + i * 1.28) * h
            l = (.94, 1.06, 1.0, .82)[i] * h
            r = (.72, .76, .72, .62)[i] * h
            c = .35 + i * .22                                     # the little finger curls most
            p0 = np.array((s * .25, y, -5.9 * h))
            p1 = p0 + np.array((s * .05, -.15, -2.5)) * l
            p2 = p1 + np.array((-s * (1.0 + c * .5), -.25, -1.75 + c * .35)) * l
            p3 = p2 + np.array((-s * 1.25, .0, -.45 + c * .9)) * l
            b.ell(p0 + (s * .25, 0, .3), (.8 * h, .72 * h, .8 * h), .3)
            b.cap(p0, p1, r, r, .12)
            b.cap(p1, p2, r, r * .95, .12)
            b.cap(p2, p3, r * .95, r * .82, .12)
        t0 = np.array((-s * .5, -1.6, -2.0)) * h
        t1 = t0 + np.array((-s * .5, -1.9, -1.7)) * h
        t2 = t1 + np.array((-s * .5, -.7, -2.0)) * h
        t3 = t2 + np.array((-s * .5, .25, -1.5)) * h
        b.cap(t0, t1, 1.25 * h, .95 * h, .5)
        b.cap(t1, t2, .92 * h, .82 * h, .2)
        b.cap(t2, t3, .82 * h, .68 * h, .2)
    # ---------------------------------------------------------------- neck and head
    b.at(W, "head")
    top = headf((0, .6, 99))
    base = chest((0, 1.0, 88.5))
    nr = 2.75 if f else 3.5
    b.mus(base, top, nr * 1.15, nr, nr, 1.6)
    for s in (-1, 1):
        b.mus(headf((s * 4.6, 1.4, 101)), chest((s * 1.2, -3.2, 89)), .7, .75 if f else 1.3, .6, 1.8 if f else 1.1)
    b.mus(headf((0, -2.2, 97)), chest((0, -2.9, 89.5)), .8, .7 if f else 1.2, .7, 1.8 if f else 1.1)
    b.at(headf, "head")
    face(b, f)
    m = B.Model(f)
    m.d, m.sec = b.d, (chest, hipf, headf, legs, hands)
    solid = b.d <= 0
    solid[:, :, 0] |= solid[:, :, 1]
    m.mat[solid] = SKIN
    m.part[solid] = b.lab[solid]
    m.tone[solid] = 5.0
    underwear(m, b, f, chest, hipf)
    paint(m, b, f, chest, headf, hipf)
    shade(m)
    return m


def face(b, f):
    n = .95 if f else 1.0
    b.ell((0, 1.0, 105.0), (6.45 * n, 7.5, 7.2), 1.0, e=2.2)
    b.ell((0, -2.6, 101.6), (5.7 * n, 4.0, 5.6), 1.8, e=2.4)
    if f:
        b.mus((0, -4.6, 97.6), (0, -2.5, 99.5), 1.7, 2.8, 3.6, 1.8)
        for s in (-1, 1):
            b.mus((s * 4.4, .6, 100.6), (s * 1.2, -4.8, 97.2), 1.3, 1.5, 1.1, 1.6)
    else:
        b.ell((0, -5.0, 96.9), (2.1, 1.5, 1.5), 1.2, e=2.6)
        for s in (-1, 1):
            b.mus((s * 4.9, .6, 100.2), (s * 1.6, -4.9, 96.6), 1.5, 1.5, 1.2, 1.2)
    for s in (-1, 1):
        b.ell((s * 4.0 * n, -4.6, 101.9), (1.8, 1.5, 1.2), 1.2)                           # cheekbone
        b.ell((s * 2.75 * n, -7.0, 103.9), (1.95, 1.1, 1.15), .5, cut=True)               # socket
        b.ell((s * 2.7 * n, -4.95, 103.85), (1.75, 1.5, 1.3), .12)                        # eyeball
        if not f:
            b.mus((s * 1.0, -6.35, 105.3), (s * 5.0, -5.0, 106.0), .55, .75, .4, .7)      # brow
            b.mus((s * .9, -6.0, 105.5), (s * 4.4, -5.0, 105.0), .3, .55, .3, .25)
        else:
            b.mus((s * .9, -5.9, 105.2), (s * 4.4, -5.1, 105.1), .3, .5, .35, .3)
        ear = (s * 6.5 * n, 1.0, 103.4)                                                   # ear: a rim around a hollow
        b.ell(ear, (.9, 1.5, 2.2), .5)
        b.ell((ear[0] + s * .65, ear[1] - .2, ear[2] + .25), (.55, .75, 1.2), .25, cut=True)
        b.ell((s * .78, -6.85, 101.1), (.62, .7, .55), .4)                                # nostril wing
        b.ell((s * .5, -7.2, 100.55), (.28, .4, .28), .1, cut=True)
    b.mus((0, -6.0, 105.4), (0, -7.45, 101.5), .5, .58 if f else .7, .75 if f else .85, .6, .5)      # nose
    b.ell((0, -7.5, 101.3), (.72, .75, .62), .4)
    b.mus((-1.7, -5.75, 98.75), (1.7, -5.75, 98.75), .3, .62, .3, .3, .5, sy=1.1)                    # lips
    b.mus((-1.4, -5.7, 97.95), (1.4, -5.7, 97.95), .3, .7 if f else .6, .3, .3, .5)
    b.cap((-1.7, -6.5, 256 / S), (1.7, -6.5, 256 / S), .16, .16, .12, cut=True)


def local(fr, sel):
    i, j, k = sel
    return fr.inv(X[i, j, k], Y[i, j, k], Z[i, j, k])


def underwear(m, b, f, chest, hipf):
    lx, ly, lz = hipf.inv(X, Y, Z)
    arm = np.isin(b.lab, B.ARMS)
    top, bot = (59.6, 47.5) if f else (60.4, 45.2)
    ang = np.arctan2(ly, lx)
    ruf = np.sin(ang * 19 + lx) * .25 + np.sin(ang * 7) * .2
    hem = bot + ruf * .8 + np.abs(lx) * .1 - .4
    zone = (lz < top) & (lz > hem) & ~arm & (lz > 40)
    thick = .55 + .16 * np.sin(lz * 2.1 + ang * 5 + np.sin(ang * 3) * 2) * np.clip((top - 2 - lz) / 6, 0, 1)
    thick = np.where(lz > top - 1.9, .75, thick)                 # waistband
    thick = np.where(lz < hem + .9, 1.05, thick)                 # hem
    c = zone & (b.d < thick)
    t = 3.5 + thick * 0 + np.sin(lz * 2.1 + ang * 5 + np.sin(ang * 3) * 2) * .35
    t = np.where(lz > top - 1.9, 4.6, t)
    t = np.where((lz > top - 2.5) & (lz <= top - 1.9), 1.6, t)
    t = np.where(lz < hem + .9, 4.4, t)
    t = np.where((np.abs(lx) < .3) & (ly < 0) & (lz < top - 2), 1.8, t)
    fold = np.abs(np.abs(lx) - 2.2 - (lz - bot - 2) * .55)
    t = np.where((fold < .35) & (ly < 0) & (lz < top - 2.5) & (lz > hem + 1), t - 1.2, t)
    m.mat[c] = CLOTH
    m.part[c] = np.where(b.lab[c] > 0, b.lab[c], PARTS.index("hips"))
    m.tone[c] = t[c].astype(np.float32)
    if not f:
        return
    x, y, z = chest.inv(X, Y, Z)
    ax = np.abs(x)
    cup = (B.ell((4.0, -4.3, 80.2), (4.7, 4.6, 4.6), x=ax, y=y, z=z) <= 0) & (z < 78.9 + np.maximum(ax - .6, 0) * .85) & (y < -.5) & (z < 83.6)
    edge = cup & (z > 78.9 + np.maximum(ax - .6, 0) * .85 - .55)
    band = (z > 75.3) & (z < 77.0) & ~arm
    strap_f = (np.abs(ax - (4.9 + (z - 83) * .06)) < .55) & (y < 1.5) & (z > 82.5)
    strap_b = (np.abs(ax - 5.0) < .55) & (y >= 0) & (z > 76)
    near = b.d < .5
    c = ((cup & (b.d < .5)) | (band & (b.d < .6)) | ((strap_f | strap_b) & near & (z < 92))) & ~arm
    c &= b.d > -2
    c &= b.lab != PARTS.index("head")
    t = np.where(edge | strap_f | strap_b, 4.8, 3.9)
    t = np.where(band, 3.2, t)
    t = np.where((ax < .5), 2.4, t)
    m.mat[c], m.part[c], m.tone[c] = CLOTH, PARTS.index("torso"), t[c]


def paint(m, b, f, chest, headf, hipf):
    """Face colours and a little flush, on the visible front surface only."""
    skin = m.mat == SKIN
    first = np.zeros_like(skin)
    occ = m.mat > 0
    j = occ.argmax(1)
    has = occ.any(1)
    ii, kk = np.nonzero(has)
    first[ii, j[ii, kk], kk] = True
    for d in (1, 2):                                             # the step risers just behind belong to the same feature
        first |= np.roll(first, 1, 1)
    sel = np.nonzero(first & skin & (m.part == 1))
    x, y, z = local(headf, sel)
    ax = np.abs(x)
    n = .95 if f else 1.0
    col = np.full((len(x), 3), -1.0)

    def set_(mask, h):
        col[mask & (y < -3)] = lin(h)
    ex, ez = ax - 2.7 * n, z - 103.85
    # lips, nostrils
    set_((ax < 1.5) & (np.abs(z - 98.75) < .36 - ax * .1), "#b96e53" if f else "#c07a58")
    set_((ax < 1.3) & (np.abs(z - 98.0) < .42 - ax * .12), "#c67c62" if f else "#c8855f")
    set_((ax < (1.5 if f else 1.9)) & (np.abs(z - 256 / S) < .2), "#73392c")
    # brows: low in the middle, rising and thinning outwards
    bz = 105.6 + (ax - 1.0) * (.14 if f else .16) - np.maximum(ax - 4.2, 0) * .4
    set_((ax > 1.1) & (ax < 5.3) & (np.abs(z - bz) < (.34 if f else .44) * np.clip((5.6 - ax) / 2, .35, 1)), "#4a2a1d" if f else "#38201a")
    # eyes
    open_h = (1.1 if f else .95) * np.sqrt(np.clip(1 - (ex / 1.75) ** 2, 0, 1))
    eye = (np.abs(ex) < 1.75) & (ez < open_h) & (ez > -open_h * .85)
    set_((np.abs(ex) < 2.0) & (ez > -1.25) & (ez < 1.5), "#c27a55")
    set_(eye, "#e3e6ea")
    ir = np.sqrt((ex + .12) ** 2 + (ez * .95) ** 2)
    set_(eye & (ir < .98), "#14376c")
    set_(eye & (ir < .80), "#1f66bb")
    set_(eye & (ir < .80) & (ez < -.15), "#4fa5ee")
    set_(eye & (ir < .38), "#0d1c38")
    set_(eye & (np.abs(x - np.sign(x) * 2.7 * n + .5) < .2) & (np.abs(ez - .4) < .2), "#ffffff")
    lash = (np.abs(ex) < (2.15 if f else 1.9)) & (ez >= open_h) & (ez < open_h + (.5 if f else .36))
    set_(lash & (open_h > .05) | ((ex > 1.5) & (ex < (2.1 if f else 1.8)) & (np.abs(ez - .28) < .26)), "#21110c" if f else "#341d16")
    m.over[sel] = np.where(col >= 0, col, m.over[sel])
    # shading by place (ramp steps), all over the chest and belly
    sel = np.nonzero(skin & np.isin(m.part, [2, 3]))
    x, y, z = local(chest, sel)
    ax = np.abs(x)
    fr = y < -1
    t = np.zeros(len(x))
    t -= 1.5 * (fr & ((x * x + (z - 64.6) ** 2 * .6) < .40))                              # navel
    t -= .7 * np.exp(-(x / .45) ** 2) * (fr & (z < 88))
    t -= .7 * np.exp(-(x / .5) ** 2) * (y > 1)
    if not f:
        nip = fr & ((ax - 6.2) ** 2 + (z - 81.0) ** 2 < .75)
        t -= 1.5 * nip
        t -= 1.1 * np.exp(-((z - 79.1 + (ax - 4.5) ** 2 * -.03) / .45) ** 2) * (fr & (ax < 9) & (ax > .4))
    for zc in (73.5, 69.7, 65.9):
        t -= .8 * np.exp(-((z - zc) / .35) ** 2) * (fr & (ax < 4))
    t -= .8 * np.exp(-((ax - (3.6 if f else 4.35)) / .4) ** 2) * (fr & (z < 77) & (z > 60))
    m.tone[sel] += (t * (.65 if f else 1)).astype(np.float32)


def blur(a, r):
    for ax in range(3):
        c = np.cumsum(np.pad(a, [(r + 1, r) if q == ax else (0, 0) for q in range(3)]), axis=ax, dtype=np.float32)
        n = a.shape[ax]
        a = (np.take(c, range(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, range(0, n), ax)) / (2 * r + 1)
    return a


def shade(m):
    """Muscle shading from curvature at two sizes, then blocky colour variation."""
    occ = m.mat > 0
    o = occ.astype(np.float32)
    o[:, :, :3] = np.maximum(o[:, :, :3], 0)
    fine, wide = blur(o, 3), blur(o, 7)
    sk = m.mat == SKIN
    cav = np.clip((fine - .56) / .16, -1, 1.6) * .95 + np.clip((wide - .48) / .2, -1, 1.5) * .7
    t = m.tone - cav * np.where(sk, 1.45, .8)
    t = t + np.where(sk, B.noise(1, 4, 4, 3) * .34 + B.noise(2, 9, 9, 6) * .30 + B.noise(4, 2, 2, 2) * .12, B.noise(3, 3, 3, 4) * .3)
    m.rgb = np.zeros(X.shape + (3,), np.float32)
    for mat, ramp in ((SKIN, B.SKIN_R), (CLOTH, B.CLOTH_R)):
        r = np.array([lin(h) for h in ramp])
        k = m.mat == mat
        i = np.clip(np.round(t[k] * 2.5) / 2.5, 0, len(ramp) - 1)
        lo = np.floor(i).astype(int)
        hi = np.minimum(lo + 1, len(ramp) - 1)
        m.rgb[k] = r[lo] + (r[hi] - r[lo]) * (i - lo)[:, None]
    ov = (m.over[..., 0] >= 0) & sk
    m.rgb[ov] = m.over[ov]
