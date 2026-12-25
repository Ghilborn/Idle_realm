#!/usr/bin/env python3
"""Plain faces for the outdoor shapes, sculpted instead of painted (S2-32): stone, plaster, timber.

Every mark is a cut in a real surface, in units: the planes a mason leaves, single chisel dints, the sweeps of a
trowel, the growth rings of a sliced log, its pores and drying splits. Blender lays the surface out as a fine mesh and renders what the
light needs: which way it leans, how open each spot is. The faces themselves are pale and plain; a tint gives each its colour (`tint` below; library.json lists those of kit v3).

  python3 tools/world3d/library_faces.py [stone plaster timber ... all without names] [--out=build/world3d/faces]       about 1 minute
gives NAME_albedo.png and NAME_nrm.png (512 px, both ways without a seam): normal x, y, roughness, openness, as in library.py.
"""
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N, OUT = 1024, 512


class Slab:
    """A square of surface, `span` units wide, that runs on into itself. h = height in units; tone = how much lighter or darker, about 0."""

    def __init__(self, span, seed):
        self.span, self.r = span, np.random.default_rng(seed)
        self.h, self.tone = np.zeros((N, N)), np.zeros((N, N))

    def spot(self, x, y, turn, long, wide):
        """The patch round one stroke -> index, and its own axes: a along (-1..1), b across (-1..1)."""
        px = N / self.span
        c, s = np.cos(turn), np.sin(turn)
        kx, ky = (int(np.ceil((abs(p) + abs(q)) * px)) + 2 for p, q in ((long * c, wide * s), (long * s, wide * c)))
        cx, cy = x * px, y * px
        ix, iy = np.arange(int(cx) - kx, int(cx) + kx + 1), np.arange(int(cy) - ky, int(cy) + ky + 1)
        dx, dy = np.meshgrid((ix - cx) / px, (iy - cy) / px)
        return np.ix_(iy % N, ix % N), (dx * c + dy * s) / long, (dy * c - dx * s) / wide

    def drift(self, waves, seed_step=0, power=1.6, sx=1, sy=1):
        """A slow, seamless swell, about -1..1."""
        r = np.random.default_rng(int(self.r.integers(1 << 30)))
        f = np.fft.fftfreq(N, 1 / N)
        k = np.hypot(f[None] * sx, f[:, None] * sy)
        s = np.fft.fft2(r.standard_normal((N, N))) * np.where((k > 0) & (k < waves * 6), np.maximum(k, waves) ** -power * np.exp(-(k / waves / 2.5) ** 2), 0)
        a = np.fft.ifft2(s).real
        return a / (2.2 * a.std())

    def place(self):
        return self.r.random() * self.span, self.r.random() * self.span


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- the three surfaces ----------------------------------------------------------------------------------------------------
def stone(seed=11):
    """Ashlar as a mason leaves it: planes at their own slant, rows of chisel dints, pores. (Broken corners are shape: they belong to the block, not to its face.)."""
    s = Slab(2.0, seed)
    r = s.r
    s.h[:] = .02
    for _ in range(210):  # broad planes, each struck at its own slant: the lowest cut wins
        x, y = s.place()
        at, a, b = s.spot(x, y, r.uniform(0, 6.28), r.uniform(.17, .32), r.uniform(.12, .22))
        s.h[at] = np.minimum(s.h[at], r.uniform(-.005, .001) + r.normal(0, .0026) * a + r.normal(0, .0026) * b + .024 * np.hypot(a, b) ** 4)
    s.h = soft(s.h, 3.2)  # no sharp ridge stays between them: the point goes over it all
    s.h += .0010 * s.drift(7, power=1.3)
    lean = s.drift(1.5)
    for _ in range(2600):  # the point of the chisel, struck again and again: short shallow dints in rows, a hand's breadth one way, then another
        x, y = s.place()
        turn = .9 + 1.0 * lean[int(y / s.span * N) % N, int(x / s.span * N) % N] + r.normal(0, .10)
        at, a, b = s.spot(x, y, turn, r.uniform(.014, .034), r.uniform(.008, .014))
        s.h[at] -= np.clip(1 - b * b, 0, 1) ** 1.5 * step(-1, -.45, a) * step(1, -.5, a) * r.uniform(.0003, .0012)
    for _ in range(420):  # pores
        x, y = s.place()
        size = .0020 + .0050 * r.random() ** 4
        at, a, b = s.spot(x, y, 0, size, size * r.uniform(.6, 1))
        s.h[at] -= np.clip(1 - a * a - b * b, 0, 1) ** .5 * size * .30
    s.h += s.drift(45, power=.9) * .0008  # the grain of the stone itself
    s.tone += .055 * s.drift(2.5) + .040 * s.drift(90, power=.3)
    return s, dict(colour='#b9babd', wet=.86, dirt=.25, crest=.08, warm=(1.0, .985, .955), deep=1.6, sky=.36)


def plaster(seed=21):
    """Lime plaster: sweeps of the trowel, each laid flat over the last with a low edge, sand that caught under it."""
    s = Slab(3.0, seed)
    r = s.r
    s.h += .007 * s.drift(4.5)
    for _ in range(1170):
        x, y = s.place()
        turn, long, wide, bend = r.normal(.35, .55), r.uniform(.16, .36), r.uniform(.055, .10), r.uniform(-.7, .7)
        at, a, b = s.spot(x, y, turn, long, wide * 2)
        b, lip = 2 * b + bend * (a * a - .4), max(r.uniform(-1.6, 1), 0)
        on = step(1.0, .62, np.abs(b)) * step(1.0, .35, np.abs(a))
        old = s.h[at]
        flat = (old * on).sum() / max(on.sum(), 1) + r.uniform(-.0006, .0010) + .0024 * b * r.uniform(-1, 1)
        s.h[at] = old + (flat - old) * on * .62 + .0009 * lip * np.exp(-((b - .97) / .16) ** 2) * step(1., .1, np.abs(a))  # the low ridge its edge leaves, now and then
        s.tone[at] = s.tone[at] * (1 - .5 * on) + on * r.normal(0, .020)
    for _ in range(1600):  # a grain of sand dragged along: a short groove
        x, y = s.place()
        at, a, b = s.spot(x, y, r.normal(.35, .5), r.uniform(.008, .035), .0022)
        s.h[at] -= np.clip(1 - b * b, 0, 1) * step(1, .2, np.abs(a)) * .0009
    for _ in range(4200):  # grains standing out and pinholes
        x, y = s.place()
        size = r.uniform(.002, .0052)
        at, a, b = s.spot(x, y, 0, size, size)
        s.h[at] += np.clip(1 - a * a - b * b, 0, 1) ** .5 * size * (.30 if r.random() < .75 else -.40)
    s.h += .00030 * s.drift(110, power=.4)
    s.tone += .026 * s.drift(3) + .012 * s.drift(100, power=.3)
    return s, dict(colour='#dcd3c4', wet=.94, dirt=.22, crest=.10, warm=(1.0, .97, .91), deep=1.8, sky=.55)


def timber(seed=31):
    """Oak, sawn along the log and dressed with an adze: x runs along the grain. The rings are those of a log cut by this face."""
    s = Slab(1.6, seed)
    r = s.r
    y, x = np.mgrid[0:N, 0:N] / N * s.span
    way = .030 * s.drift(1.2, sx=1.0, sy=1.0) + .010 * s.drift(4, sx=2.2, sy=.8)  # the trunk was not straight
    knots = [(*s.place(), r.uniform(.022, .040)) for _ in range(3)]
    wrap = lambda d: (d + s.span / 2) % s.span - s.span / 2
    for kx, ky, size in knots:  # the grain goes round a knot
        dx, dy = wrap(x - kx), wrap(y - ky)
        way += np.sign(dy) * size * 1.0 * np.exp(-(dx / (size * 3.6)) ** 2) * np.exp(-np.abs(dy) / (size * 3.0)) * np.minimum(np.abs(dy) / (size * .4), 1) * -1
    across = .42 * np.sin(np.pi * 2 * (y + way) / s.span)  # two faces of the log lie side by side and run into each other
    out = np.hypot(across, .10 + .050 * s.drift(1.1, sx=1.7, sy=6))  # how far each spot was from the heart
    ring = out / .0165 + .30 * s.drift(5, sx=3, sy=1)
    f = ring % 1
    late = step(.35, .93, f) * step(1.0, .95, f)  # hard late wood, a sharp end to every year
    knot = np.zeros((N, N))
    for kx, ky, size in knots:
        d = np.hypot(wrap(x - kx) * .72, wrap(y - ky)) / size * (1 + .10 * s.drift(6))
        m = step(1.05, .92, d)
        late = late * (1 - m) + m * (.5 + .5 * np.sin(d * 17))
        knot = np.maximum(knot, m)
    s.h += .0016 * late + .0016 * knot
    s.tone += -.12 * late - .20 * knot
    adze = np.full((N, N), .01)
    for _ in range(150):  # the adze: shallow scoops across the grain
        px, py = s.place()
        at, a, b = s.spot(px, py, r.normal(0, .08), r.uniform(.10, .17), r.uniform(.09, .15))
        adze[at] = np.minimum(adze[at], -r.uniform(.0005, .0025) + .0060 * (a * a + b * b))
    s.h += adze
    for _ in range(9000):  # pores: oak is full of them, long and thin
        px, py = s.place()
        at, a, b = s.spot(px, py, r.normal(0, .025), r.uniform(.006, .026), r.uniform(.0009, .0017))
        c = np.clip(1 - np.abs(b), 0, 1) * step(1, .5, np.abs(a))
        s.h[at] -= c * .0011
        s.tone[at] -= c * .10
    for _ in range(5):  # splits from drying: they follow the grain and taper out
        px, py = s.place()
        long, wide = r.uniform(.10, .30), r.uniform(.0018, .0036)
        at, a, b = s.spot(px, py, r.normal(0, .015), long, .05)
        line = (.006 * np.sin(a * 3 + px * 9) + .0022 * np.sin(a * 13 + py * 7)) / .05
        c = np.clip(1 - np.abs(b - line) * .05 / (wide * np.sqrt(np.clip(1 - a * a, 0, 1)) + 1e-5), 0, 1)
        s.h[at] -= c ** .7 * .012
        s.tone[at] -= c ** .7 * .55
    s.tone += .07 * s.drift(1.5, sx=.6, sy=2) + .035 * s.drift(26, power=.4, sx=.10, sy=1)
    return s, dict(colour='#8f7760', wet=.80, dirt=.30, crest=.22, warm=(1.0, .93, .85), deep=1.3, sky=.24)


def timber_end(seed=41):
    """The sawn end of an oak beam, .5 units wide: the whole rings, the rays, splits that open from the heart. Not for tiling."""
    s = Slab(.5, seed)
    r = s.r
    y, x = np.mgrid[0:N, 0:N] / N * s.span
    dx, dy = x - .235, y - .262
    turn = np.arctan2(dy, dx)
    d = np.hypot(dx, dy) * (1 + .05 * np.sin(2 * turn + 1) + .03 * np.sin(3 * turn)) + .0030 * s.drift(4)
    f = d / .0125 % 1
    late = step(.3, .92, f) * step(1.0, .95, f)
    s.h += .0011 * late + .0012 * s.drift(5)
    s.tone += -.24 * late + .10 * np.sin(turn * 46 + 2 * s.drift(3)) * step(.01, .06, d) * .4 - .10 * step(.16, .02, d)
    for t in (.6, 2.3, 3.5, 5.0):
        long, bend = r.uniform(.08, .19), .05 * s.drift(5)
        off = np.abs((turn - t + np.pi) % (2 * np.pi) - np.pi + bend) * d
        c = step(1, 0, off / (.0032 * np.clip(1 - d / long, 0, 1) ** .6 + 1e-6)) * (d < long)
        s.h -= c * .010
        s.tone -= c * .5
    for _ in range(2600):  # the saw
        px, py = s.place()
        at, a, b = s.spot(px, py, .5 + r.normal(0, .04), r.uniform(.02, .06), .0010)
        s.h[at] -= np.clip(1 - np.abs(b), 0, 1) * step(1, .4, np.abs(a)) * .0005
    return s, dict(colour='#96806a', wet=.82, dirt=.30, crest=.15, warm=(1.0, .93, .85), deep=1.4, sky=.15)


def thatch(seed=51):
    """Straw laid close, stalk over stalk, down the slope (y). The steps between the layers of a roof are shape, not picture."""
    s = Slab(2.0, seed)
    r = s.r
    s.h[:] = -.02
    swell, many = s.drift(5), 21000
    for i in range(many):
        x, y = s.place()
        long, wide = r.uniform(.07, .17), r.uniform(.0040, .0068)
        at, a, b = s.spot(x, y, np.pi / 2 + r.normal(0, .055), long, wide)
        up = -.0140 + .014 * i / many + .0040 * a  # each lies on the ones before it; the cut end stands out a little
        stalk = np.where((np.abs(b) < 1) & (np.abs(a) < 1), up + wide * np.sqrt(np.clip(1 - b * b, 0, 1)), -1)
        on = stalk > s.h[at]
        s.h[at] = np.where(on, stalk, s.h[at])
        s.tone[at] = np.where(on, r.normal(0, .085), s.tone[at])
    s.h += .0050 * swell
    s.tone += .035 * s.drift(2.5)
    return s, dict(colour='#c2aa80', wet=.90, dirt=.42, crest=.10, warm=(1.0, .93, .82), deep=1.0, sky=.10)


def slate(seed=61):
    """The split face of one slate: thin leaves that broke off unevenly, a faint grain down the slope (y)."""
    s = Slab(1.6, seed)
    leaf = s.drift(2.2, power=1.9) + .16 * s.drift(9, power=1.2)
    for level, deep in ((-.75, .0016), (-.05, .0012), (.55, .0018)):
        s.h += deep * step(level - .05, level + .07, leaf)
    s.h += .0007 * s.drift(26, power=.7, sx=1.0, sy=.22).T + .0016 * s.drift(5) + .00035 * s.drift(80, power=.4)
    for _ in range(260):  # small scales gone
        x, y = s.place()
        at, a, b = s.spot(x, y, np.pi / 2 + s.r.normal(0, .3), s.r.uniform(.006, .022), s.r.uniform(.003, .008))
        s.h[at] -= .0008 * step(1, .7, a * a + b * b)
    s.tone += .040 * s.drift(2.5) + .030 * s.drift(24, power=.5, sx=1.0, sy=.25).T + .015 * s.drift(80, power=.3)
    return s, dict(colour='#a9adb6', wet=.66, dirt=.25, crest=.12, warm=(1.0, .99, .97), deep=1.7, sky=.30)


def bark(seed=71):
    """Oak bark up the trunk (y): long plates, split from each other by deep clefts, scaly on top."""
    s = Slab(1.5, seed)
    r = s.r
    y, x = np.mgrid[0:N, 0:N] / N * s.span
    wx, wy = .030 * s.drift(5) + .012 * s.drift(14), .05 * s.drift(4)
    near, second = np.full((N, N), 9.), np.full((N, N), 9.)
    who = np.zeros((N, N), int)
    wrap = lambda d: (d + s.span / 2) % s.span - s.span / 2
    for k in range(90):  # the plates: each spot belongs to the nearest middle, measured five times as long as wide
        px, py = s.place()
        d = np.hypot(wrap(x + wx - px), wrap(y + wy - py) / 4.2)
        closer = d < near
        second = np.where(closer, near, np.minimum(second, d))
        who = np.where(closer, k, who)
        near = np.where(closer, d, near)
    gap = second - near
    body = step(.002, .020, gap)
    s.h += .026 * body ** .8 + .006 * r.random(90)[who] * body
    for _ in range(1500):  # scales, one over the other
        px, py = s.place()
        at, a, b = s.spot(px, py, np.pi / 2 + r.normal(0, .25), r.uniform(.020, .060), r.uniform(.010, .022))
        s.h[at] += .0026 * (a * .5 + .5) * step(1, .75, np.maximum(np.abs(a), np.abs(b)) + .15 * np.sin(5 * a + px * 9)) * body[at]
    s.h += (.0018 * s.drift(30, power=.7, sx=1.0, sy=.30).T + .0007 * s.drift(70, power=.5)) * body
    s.tone += .10 * (r.random(90)[who] - .5) + .04 * s.drift(3) - .08 * (1 - body)
    return s, dict(colour='#8d8073', wet=.90, dirt=.30, crest=.18, warm=(1.0, .93, .86), deep=1.0, sky=.20)


def earth(seed=81):
    """Trodden earth: a soft uneven bed, crumbs, clods half sunk in it, a few small stones of the same dust."""
    s = Slab(3.0, seed)
    r = s.r
    s.h += .016 * s.drift(4) + .006 * s.drift(12, power=1.2)
    bed = s.h.copy()
    for size, n, high in ((.030, 260, .55), (.016, 1100, .6), (.0075, 7000, .7)):
        for _ in range(n):
            px, py = s.place()
            z = size * r.uniform(.6, 1.35)
            at, a, b = s.spot(px, py, r.uniform(0, 6.28), z, z * r.uniform(.6, .95))
            d = a * a + b * b + .16 * np.sin(3 * np.arctan2(b, a) + px * 40)
            lump = np.where(d < 1, bed[at] + z * high * np.sqrt(np.clip(1 - d, 0, 1)) - z * .22, -9)
            on = lump > s.h[at]
            s.h[at] = np.where(on, lump, s.h[at])
            s.tone[at] = np.where(on, r.normal(.015, .045), s.tone[at])
    s.h = soft(s.h, 1.0) + .0010 * s.drift(110, power=.4)
    s.tone += .050 * s.drift(3) + .030 * s.drift(12) + .030 * s.drift(100, power=.3)
    return s, dict(colour='#9c8a74', wet=.95, dirt=.40, crest=.08, warm=(1.0, .95, .88), deep=1.0, sky=.08)


def log(seed=91):
    """A peeled log, x along the trunk: long fibres that ripple a little, scoops of the drawknife, knots, drying splits, a rag of bark here and there."""
    s = Slab(1.6, seed)
    r = s.r
    y, x = np.mgrid[0:N, 0:N] / N * s.span
    wrap = lambda d: (d + s.span / 2) % s.span - s.span / 2
    way = .016 * s.drift(1.6) + .004 * s.drift(6, sx=2.4, sy=.8)
    knots = [(*s.place(), r.uniform(.020, .034)) for _ in range(5)]
    knot = np.zeros((N, N))
    for kx, ky, size in knots:
        dx, dy = wrap(x - kx), wrap(y - ky)
        way += -np.sign(dy) * size * .9 * np.exp(-(dx / (size * 3.4)) ** 2) * np.exp(-np.abs(dy) / (size * 2.6)) * np.minimum(np.abs(dy) / (size * .4), 1)
        d = np.hypot(dx * .8, dy) / size * (1 + .10 * s.drift(6))
        knot = np.maximum(knot, step(1.10, .85, d))
        s.h += .0060 * np.exp(-(d / 1.5) ** 2) - .0040 * step(.55, .25, d)  # it stands out, its heart has shrunk
        s.tone += -.16 * step(1.25, .95, d) * step(.55, .95, d) - .10 * knot * (.5 + .5 * np.sin(d * 15))
    at_y = ((y + way) / s.span * N).astype(int) % N
    line = np.random.default_rng(seed + 1).standard_normal(N)  # the fibres: one height for each line along the trunk
    f = np.abs(np.fft.fftfreq(N, 1 / N))
    fibre = lambda lo, hi: (lambda a: a / a.std())(np.fft.ifft(np.fft.fft(line) * ((f > lo) & (f < hi)) / np.maximum(f, 1) ** .5).real)
    fine, broad = fibre(60, 300)[at_y], fibre(10, 50)[at_y]
    worn = .5 + .5 * np.clip(s.drift(5, sx=.35, sy=1.4), -1, 1)
    s.h += (.0007 * fine + .0010 * broad) * (.35 + .65 * worn) * (1 - knot)
    s.tone += (.045 * broad + .040 * fine) * (.4 + .6 * worn) * (1 - knot)
    scoop = np.full((N, N), .01)
    for _ in range(120):  # the drawknife: long flat pulls
        px, py = s.place()
        at, a, b = s.spot(px, py, r.normal(0, .05), r.uniform(.20, .38), r.uniform(.045, .080))
        scoop[at] = np.minimum(scoop[at], -r.uniform(.0003, .0022) + .0042 * (a * a + b * b))
    s.h += scoop
    for _ in range(7):  # splits from drying, long and tapering
        px, py = s.place()
        long, wide = r.uniform(.14, .42), r.uniform(.0022, .0046)
        at, a, b = s.spot(px, py, r.normal(0, .02), long, .05)
        run = (.007 * np.sin(a * 3 + px * 9) + .0024 * np.sin(a * 12 + py * 7)) / .05
        c = np.clip(1 - np.abs(b - run) * .05 / (wide * np.sqrt(np.clip(1 - a * a, 0, 1)) + 1e-5), 0, 1)
        s.h[at] -= c ** .7 * .014
        s.tone[at] -= c ** .7 * .50
    rag = step(1.15, 1.30, s.drift(4, sx=.45, sy=1.5) + .25 * s.drift(18, sx=.5, sy=1.4))  # the inner bark that the knife missed
    s.h += .0030 * rag * (1 + .25 * s.drift(30))
    s.tone += -.17 * rag + .055 * s.drift(1.8, sx=.5, sy=2)
    return s, dict(colour='#a5815f', wet=.82, dirt=.30, crest=.18, warm=(1.0, .92, .83), deep=1.4, sky=.22)


def adobe(seed=101):
    """Clay plaster laid on by hand and whitewashed: soft hollows, the sweep of a palm with its finger lines, chopped straw, a few hair cracks."""
    s = Slab(3.0, seed)
    r = s.r
    s.h += .016 * s.drift(3.2) + .005 * s.drift(9)
    for _ in range(620):  # the palm: one wide, soft push, thinning out at its end
        x, y = s.place()
        turn, long, wide, bend = r.normal(.25, .75), r.uniform(.16, .34), r.uniform(.09, .15), r.uniform(-.5, .5)
        at, a, b = s.spot(x, y, turn, long, wide * 1.6)
        b = 1.6 * b + bend * (a * a - .4)
        on = step(1., .45, np.abs(b)) * step(1., .30, np.abs(a))
        old = s.h[at]
        flat = (old * on).sum() / max(on.sum(), 1) + .0032 * b * r.uniform(-1, 1)
        s.h[at] = old + (flat - old) * on * .55 + .0016 * np.exp(-((a - .82) / .16) ** 2) * step(1., .5, np.abs(b))
        if r.random() < .34:  # its fingers
            s.h[at] += .0007 * np.cos(b * 13) * on
        s.tone[at] = s.tone[at] * (1 - .5 * on) + on * r.normal(0, .014)
    s.h = soft(s.h, 3.4)
    for _ in range(620):  # chopped straw, half in the wall
        x, y = s.place()
        at, a, b = s.spot(x, y, r.uniform(0, 3.14), r.uniform(.010, .034), .0026)
        up = np.clip(1 - b * b, 0, 1) ** .5 * step(1, .85, np.abs(a))
        s.h[at] += up * (.0016 if r.random() < .7 else -.0016)
        s.tone[at] -= up * .035
    for _ in range(9):  # hair cracks
        x, y = s.place()
        turn = r.uniform(0, 6.28)
        for _ in range(int(r.uniform(9, 22))):
            at, a, b = s.spot(x, y, turn, .024, .0042)
            c = np.clip(1 - np.abs(b) * 2.0, 0, 1) * step(1, .8, np.abs(a))
            s.h[at] = np.minimum(s.h[at], s.h[at] - c * .0020)
            s.tone[at] -= c * .09
            x, y, turn = x + .036 * np.cos(turn), y + .036 * np.sin(turn), turn + r.normal(0, .38)
    s.h += .00035 * s.drift(60, power=.7) + .00028 * s.drift(130, power=.4)
    s.tone += .030 * s.drift(2.5) + .016 * s.drift(14) + .012 * s.drift(110, power=.3)
    return s, dict(colour='#ddd5c7', wet=.96, dirt=.24, crest=.06, warm=(1.0, .96, .89), deep=1.5, sky=.42)


def castle(seed=111):
    """The rough face of a castle block, split and pitched off with a hammer: big slanting breaks, shells struck from their edges, the marks of a pick."""
    s = Slab(2.0, seed)
    r = s.r
    s.h[:] = .03
    for _ in range(95):  # the breaks
        x, y = s.place()
        at, a, b = s.spot(x, y, r.uniform(0, 6.28), r.uniform(.24, .46), r.uniform(.17, .32))
        s.h[at] = np.minimum(s.h[at], r.uniform(-.010, .003) + r.normal(0, .0060) * a + r.normal(0, .0060) * b + .030 * np.hypot(a, b) ** 4)
    for _ in range(230):  # shells: hollow, with a sharp upper end where the hammer hit
        x, y = s.place()
        at, a, b = s.spot(x, y, r.uniform(0, 6.28), r.uniform(.04, .11), r.uniform(.03, .08))
        d = np.hypot(a, b)
        cut = np.clip(1 - d * d, 0, 1) * (.35 + .65 * step(-1, .6, a)) * r.uniform(.0020, .0062)
        s.h[at] -= cut * (1 + .10 * np.sin(d * 26))
    s.h = soft(s.h, 1.7)
    s.h += .0022 * s.drift(9, power=1.2)
    for _ in range(420):  # the pick: single holes, each with a short tail
        x, y = s.place()
        at, a, b = s.spot(x, y, .9 + r.normal(0, .5), r.uniform(.012, .030), r.uniform(.006, .010))
        s.h[at] -= np.clip(1 - b * b, 0, 1) * step(-1, -.5, a) * step(1, -.4, a) * r.uniform(.0014, .0038)
    for _ in range(700):  # pores
        x, y = s.place()
        size = .0022 + .0060 * r.random() ** 4
        at, a, b = s.spot(x, y, 0, size, size * r.uniform(.6, 1))
        s.h[at] -= np.clip(1 - a * a - b * b, 0, 1) ** .5 * size * .35
    s.h += .0011 * s.drift(40, power=.9)
    s.tone += .075 * s.drift(2.2) + .045 * s.drift(80, power=.3)
    return s, dict(colour='#b0afad', wet=.90, dirt=.30, crest=.13, warm=(1.0, .98, .95), deep=1.5, sky=.34)


# The colours of kit v3 (docs/art/style_v3_palette.json), a little cooler and darker, for the sun of the 3D view is warm: lit, they are the old ones.
COLOURS = {'stone': {'castle': '#7f8084', 'common': '#807b75', 'step': '#97928a', 'pale': '#aea99e'},
           'plaster': {'common': '#c0ad8d', 'farm': '#c9c2b2', 'slum': '#928979'},
           'timber': {'board': '#6f5843', 'door': '#5c4634', 'beam': '#41352c'}}
COLOURS['timber_end'] = COLOURS['timber']
COLOURS.update({'thatch': {'farm': '#706756', 'dark': '#4d463d'}, 'slate': {'common': '#363c47', 'wealthy': '#2b313c', 'fresh': '#4a515e'},
                'bark': {'oak': '#564f48', 'pole': '#6b5a49'}, 'earth': {'town': '#686056', 'dry': '#82796c'},
                'log': {'common': '#654c3a', 'dark': '#4f3d31'}, 'adobe': {'white': '#c9c1b2', 'sand': '#b79f80', 'dust': '#a08d74'}, 'castle': {'common': '#75736f', 'dark': '#5c5b59', 'pale': '#949089'}})


def linear(colour):
    c = np.array([int(colour[k:k + 2], 16) for k in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def tint(name, colour, looks={'stone': '#b9babd', 'plaster': '#dcd3c4', 'timber': '#8f7760', 'timber_end': '#96806a', 'thatch': '#c2aa80', 'slate': '#a9adb6', 'bark': '#8d8073', 'earth': '#9c8a74', 'log': '#a5815f', 'adobe': '#ddd5c7', 'castle': '#b0afad'}):
    return [round(float(v), 3) for v in linear(colour) / linear(looks[name])]


SPAN = {'stone': 2.0, 'plaster': 3.0, 'timber': 1.6, 'timber_end': .5, 'thatch': 2.0, 'slate': 1.6, 'bark': 1.5, 'earth': 3.0, 'log': 1.6, 'adobe': 3.0, 'castle': 2.0}  # how many units one picture covers
FACES = {'stone': stone, 'plaster': plaster, 'timber': timber, 'timber_end': timber_end, 'thatch': thatch, 'slate': slate, 'bark': bark, 'earth': earth,
         'log': log, 'adobe': adobe, 'castle': castle}


# ---- Blender: the mesh and its light ------------------------------------------------------------------------------------------
def inside_blender(job):
    import bpy
    h, span, deep, png = np.load(job['h']), job['span'], job['deep'], job['out']
    pad = N // 10
    big = np.pad(h, pad, mode='wrap') * deep  # some of the surface goes on past the edge, or the edge would lie in the open
    m = big.shape[0]
    step_ = span / N
    yy, xx = np.mgrid[0:m, 0:m]
    co = np.stack([(xx - pad + .5) * step_, (m - 1 - yy - pad + .5) * step_, big], -1).reshape(-1, 3).astype(np.float32)
    i = (yy[:-1, :-1] * m + xx[:-1, :-1]).ravel()
    quads = np.stack([i, i + m, i + m + 1, i + 1], -1).astype(np.int32)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new('face')
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(quads.size); me.loops.foreach_set('vertex_index', quads.ravel())
    me.polygons.add(len(quads)); me.polygons.foreach_set('loop_start', np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(quads), bool))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new('face', me)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.type, cam.data.ortho_scale = 'ORTHO', span
    cam.location = (span / 2, span / 2, 2)
    sc.collection.objects.link(cam)
    sc.camera = cam
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = 'CYCLES', OUT, OUT, False
    r.threads_mode, r.threads = 'FIXED', job['threads']
    sc.cycles.use_denoising, sc.cycles.pixel_filter_type = False, 'BOX'
    sc.view_settings.view_transform = 'Raw'
    r.image_settings.file_format, r.image_settings.color_depth = 'PNG', '16'
    mat = bpy.data.materials.new('m')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    end, glow = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeEmission')
    nt.links.new(glow.outputs[0], end.inputs[0])
    geo, mul = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY_ADD'
    mul.inputs[1].default_value = mul.inputs[2].default_value = (.5, .5, .5)
    nt.links.new(geo.outputs['Normal'], mul.inputs[0])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples, ao.inputs['Distance'].default_value = 6, .09
    me.materials.append(mat)
    for what, sock, n in (('normal', mul.outputs[0], 8), ('open', ao.outputs['AO'], 16)):
        nt.links.new(sock, glow.inputs[0])
        sc.cycles.samples, r.filepath = n, '%s_%s.png' % (png, what)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath)
        im.colorspace_settings.name = 'Non-Color'
        a = np.empty(OUT * OUT * 4, np.float32)
        im.pixels.foreach_get(a)
        np.save(r.filepath[:-3] + 'npy', a.reshape(OUT, OUT, 4)[::-1, :, :3])


# ---- colour, and the two pictures ----------------------------------------------------------------------------------------------
def soft(a, k):
    f = np.fft.fftfreq(a.shape[0])
    g = np.exp(-2 * (np.pi * k * f) ** 2)
    return np.fft.ifft2(np.fft.fft2(a) * g[None] * g[:, None]).real


def make(name, out, threads):
    from PIL import Image
    s, look = FACES[name]()
    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, name)
    np.save(base + '_h.npy', s.h)
    job = dict(h=base + '_h.npy', span=s.span, deep=look['deep'], out=base, threads=threads)
    p = subprocess.run([os.environ['BLENDER'], '-b', '--factory-startup', '--python-exit-code', '3', '--python', os.path.abspath(__file__), '--', '--job=' + json.dumps(job)],
                       capture_output=True, text=True)
    if p.returncode or not os.path.exists(base + '_open.npy'):
        sys.exit(p.stdout[-2500:] + p.stderr[-1500:])
    nrm, free = np.load(base + '_normal.npy').astype(float), np.load(base + '_open.npy')[:, :, 0].astype(float)
    small = lambda a: a.reshape(OUT, N // OUT, OUT, N // OUT).mean((1, 3))
    h, tone = small(s.h), small(s.tone)
    free = np.clip(free / np.percentile(free, 97), 0, 1)
    crest = np.clip((h - soft(h, 5)) / (3 * (h - soft(h, 5)).std()), -1, 1)  # what stands out is rubbed light, what lies deep holds dust
    sky = np.clip((nrm[:, :, 1] - .5) * 2, -.5, .5) * look['sky']  # a wall's bumps catch the sky from above: most walls stand in the shade, and lamps have no side
    f = 1 + tone + sky + look['crest'] * np.clip(crest, 0, 1) - look['dirt'] * (1 - free)
    rgb = np.array([int(look['colour'][k:k + 2], 16) for k in (1, 3, 5)]) / 255
    dust = np.clip((1 - free) * 1.6, 0, 1)[:, :, None]
    c = rgb * f[:, :, None] * (1 - dust + dust * np.array(look['warm']))
    c = np.clip(c * (rgb.mean() / c.mean()), 0, 1)
    rough = np.clip(look['wet'] + .10 * (1 - free) - .06 * np.clip(crest, 0, 1), 0, 1)
    pack = np.dstack([nrm[:, :, 0], nrm[:, :, 1], rough, .30 + .70 * free])
    to = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(to(c)).save(base + '_albedo.png')
    Image.fromarray(to(pack), 'RGBA').save(base + '_nrm.png')
    lean = np.hypot(nrm[:, :, 0] - .5, nrm[:, :, 1] - .5) * 2
    edge = max(np.abs(c[:, 0] - c[:, -1]).mean() / np.abs(np.diff(c, axis=1)).mean(), np.abs(c[0] - c[-1]).mean() / np.abs(np.diff(c, axis=0)).mean())
    print('%s: leans %.2f on average, openness %.2f, tone spread %.3f, seam %.2f (1 = like anywhere else)' % (name, lean.mean(), free.mean(), c.mean(2).std() / c.mean(), edge))
    return name


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    jobs = [a[6:] for a in args if a.startswith('--job=')]
    if jobs:
        inside_blender(json.loads(jobs[0]))
    else:
        out = next((a[6:] for a in args if a.startswith('--out=')), os.path.join(ROOT, 'build/world3d/faces'))
        names = [a for a in args if not a.startswith('--')] or list(FACES)
        kids = [os.fork() or (make(n, out, max(1, 4 // len(names))), sys.stdout.flush(), os._exit(0)) for n in names]
        sys.exit(any([os.waitpid(k, 0)[1] for k in kids]))
