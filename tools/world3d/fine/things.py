"""The street things as finished assets. Units are the game's (a person is 1.65); fronts look to -y; made twice by shapes.py, painted by paint.py."""
import math
import numpy as np
import chest
import grounds
import last
import owned
import signs
import yard
from shapes import at, lathe, low, nail, noise, fbm, plank, put, rnd, sweep, grid

V = lambda *a: np.array(a, float)


def bench():
    """Two thick seat boards on splayed trestle ends, a back of two boards between posts, a stretcher with wedges through the ends."""
    L = .74
    for y, w, a in ((-.155, .165, .62), (.030, .180, .85), ):  # the seat: worn hollow where people sit
        plank((-L, y, .455), (L + rnd(.015), y + rnd(.006), .452), w, .052, bend=(rnd(.006), -.010), tone=rnd(.35), age=a, wear=.9, chips=.12, segs=6, cuts=(rnd(.08), rnd(.08)), split=.22)
    for z, w, y, a in ((.660, .115, .146, .66), (.835, .150, .165, .95)):  # the back
        plank((-L + .02, y, z), (L - .015, y + rnd(.005), z + rnd(.008)), w, .036, up=(0, -1., .22), bend=(.008, rnd(.006)), tone=rnd(.25), age=a, wear=.8, chips=.2, segs=5, cuts=(rnd(.12), rnd(.12)), split=.4)
    for s in (-1, 1):
        x = s * .54
        plank((x, .125, .0), (x + rnd(.004), .232, .935), .078, .066, kind='wood_dark', up=(1, 0, 0), tone=-.18, age=.6, wear=.7, chips=.25, segs=5, split=.3)  # the back post, also a leg
        plank((x, -.255, 0), (x, -.165, .432), .085, .070, kind='wood_dark', up=(1, 0, 0), tone=rnd(.2) - .1, age=.6, wear=.8, chips=.25, segs=3, split=.3)
        plank((x, -.205, .400), (x, .170, .398), .075, .064, kind='wood_dark', up=(0, 0, 1), tone=-.15, age=.5, wear=.6, segs=2, chips=0, split=.1)  # carries the seat
        plank((x, -.225, .135), (x, .135, .150), .060, .050, kind='wood_dark', up=(0, 0, 1), tone=rnd(.3), age=.6, wear=.6, segs=2)
        for y in (-.19, -.12, .0, .065):  # pegs
            nail((x + rnd(.006), y, .479), (0, 0, 1), .017, 'wood_dark')
        for z, y in ((.66, .1265), (.835, .1455)):
            for dz in (-.028, .030):
                nail((x + rnd(.01), y - dz * .22, z + dz), (0, -1, .22), .020)
    plank((-.62, -.045, .142), (.62, -.040, .146), .062, .046, up=(0, 0, 1), tone=.1, age=.55, wear=.8, segs=4, chips=.1, split=.2)  # the stretcher
    for s in (-1, 1):
        plank((s * .585, -.045, .105), (s * .588, -.043, .212), .034, .026, up=(1, 0, 0), tone=.5, age=.1, wear=.4, segs=1, chips=0, split=0)


def crate(cx, cy, z, w, d, h, turn, lid=True, brace='one', tone=0.0, age=.5, handles=False, feet=False, kind='wood'):
    """A shipping crate: corner posts inside, boards nailed on with gaps, a frame round every side and one brace across, iron on its corners."""
    t = math.radians(turn)
    ex, ey = V(math.cos(t), math.sin(t), 0), V(-math.sin(t), math.cos(t), 0)
    at = lambda x, y, k: V(cx, cy, z) + ex * x + ey * y + V(0, 0, k)
    th, bw = .022, .085 * (w / .7) ** .5
    n = max(3, round(h / .15))
    for side in range(4):  # the walls
        u, v, half, out = [(ex, -ey, w / 2, d / 2), (ey, ex, d / 2, w / 2), (-ex, ey, w / 2, d / 2), (-ey, -ex, d / 2, w / 2)][side]
        c = V(cx, cy, z)
        hh = (h - .03) / n
        for i in range(n):
            k = .015 + hh * (i + .5)
            e = [rnd(.004) - .004 * (side % 2) for _ in range(2)]
            plank(c + u * (-half + .008 + e[0]) + v * (out - th / 2 - .020) + V(0, 0, k + rnd(.003)), c + u * (half - .008 + e[1]) + v * (out - th / 2 - .020) + V(0, 0, k + rnd(.003)), hh - .010, th, up=v, tone=tone + rnd(.42), age=age + rnd(.35), wear=.6, chips=.2, kind=kind, segs=2, cuts=(rnd(.05), rnd(.05)), split=.5, bend=(rnd(.003), rnd(.004)))
        f = lambda a, b, wd, tone2=0, ends=(True, True), sg=2: plank(a, b, wd, .026, up=v, tone=tone + tone2 + rnd(.22), age=age * .8 + rnd(.2), wear=.85, chips=.22, kind=kind, segs=sg, ends=ends, split=.45, bend=(0, rnd(.002)))
        o = c + v * (out - .010)
        for s in (-1, 1):  # posts, then rails between them
            f(o + u * s * (half - bw / 2) + V(0, 0, .004), o + u * s * (half - bw / 2) + V(0, 0, h - .004), bw, -.05)
        for k in (bw / 2 + .004, h - bw / 2 - .004):
            f(o + u * (-half + bw + .003) + V(0, 0, k), o + u * (half - bw - .003) + V(0, 0, k), bw, .05)
        if brace == 'upright':
            f(o - v * .004 + V(0, 0, bw + .003), o - v * .004 + V(0, 0, h - bw - .003), bw * .95, .10)
        elif brace and side in (0, 1):
            a, b = V(0, 0, bw + .012), V(0, 0, h - bw - .012)
            q = half - bw - .015
            s = 1 if side == 0 else -1
            f(o - v * .004 + u * -q * s + a, o - v * .004 + u * q * s + b, bw * .95, .10)
            if brace == 'cross':
                f(o - v * .013 + u * q * s + a, o - v * .013 + u * -q * s + b, bw * .95, -.12)
        if handles and side in (0, 1):  # a loop of rope through two holes
            x = np.linspace(-1, 1, 17)
            c1 = o + v * .000 + V(0, 0, h * .62)
            sweep(c1 + np.outer(x * .082, u) + np.outer(.034 * (1 - x ** 4) - .012, v) + np.outer(-.066 * (1 - np.abs(x) ** 2.2), (0, 0, 1)), .0145, 'rope', sides=5, dense=14, strands=3, twist=170, low_every=2, par=(.2, .5, 0, .5))
            for s in (-1, 1):
                k_ = c1 + u * s * .082 - v * .004
                sweep(np.array([k_ + u * .017 * math.cos(y) + V(0, 0, 1) * .020 * math.sin(y) + v * .008 * math.sin(2 * y) for y in np.linspace(0, math.tau, 14, endpoint=False)]), .0125, 'rope', sides=5, dense=12, strands=3, twist=170, low_every=2, closed=True)
        for s in (-1, 1):  # nails, and an iron angle at two corners
            for k in (bw * .45, bw * .85, h - bw * .85, h - bw * .45):
                nail(o + v * .014 + u * s * (half - bw * (.32 if rnd(1) > 0 else .62)) + V(0, 0, k), v, .0105)
            for i in range(n):
                nail(o + v * .014 + u * s * (half - bw * .5) + V(0, 0, .015 + hh * (i + .5)), v, .0075)
    for s in (-1, 1):
        for y in (-1, 1):
            for front, side in ((True, ey * y), (False, ex * s)):
                a = V(cx, cy, z) + (ey * y * (d / 2 + .009) + ex * s * (w / 2 - .021) if front else ex * s * (w / 2 + .009) + ey * y * (d / 2 - .021))
                for k0 in (h - .098, .004) if feet else (h - .098,):
                    plank(a + V(0, 0, k0), a + V(0, 0, k0 + .100), .058, .014, up=side, kind='iron', tone=0, wear=.6, chips=.08, segs=1, split=0, r=.0065)
                    for k in (.026, .076):
                        nail(a + side * .0072 + V(0, 0, k0 + k), side, .0115)
    if lid:
        m = max(4, round(d / .15))
        for i in range(m):
            y = -d / 2 + .004 + (d - .008) * (i + .5) / m
            plank(at(-w / 2 - .003 + rnd(.006), y + rnd(.002), h - .006 + rnd(.003)), at(w / 2 + .003 + rnd(.006), y + rnd(.002), h - .006 + rnd(.003)), (d - .008) / m - .009, .024, tone=tone + rnd(.45), age=min(1, age + .15 + rnd(.3)), wear=.8, chips=.25, kind=kind, segs=3, cuts=(rnd(.06), rnd(.06)), split=.55, bend=(rnd(.006), rnd(.009)))
            for s in (-1, 1):
                for dy in (-.03, .03):
                    nail(at(s * (w / 2 - .055 + rnd(.004)), y + dy, h + .007), (0, 0, 1), .0085)
        for s in (-1, 1):
            plank(at(s * (w / 2 - .055), -d / 2 + .02, h + .016), at(s * (w / 2 - .055), d / 2 - .02, h + .016), .075, .022, tone=tone - .05, age=age, wear=.9, chips=.2, kind=kind, segs=2, split=.45)


def apple(x, y, z, r, tilt=0.0, way=0.0, sides=11, rows=(2, 3, 4, 5, 7)):
    a, b = math.radians(tilt), math.radians(way)
    m = np.array([(math.cos(b), -math.sin(b), 0), (math.sin(b), math.cos(b), 0), (0, 0, 1)]) @ np.array([(math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a))])
    with at((x, y, z), m):
        c = rnd(.5)
        lathe([(0, -.70 * r), (.40 * r, -.86 * r), (.80 * r, -.55 * r), (1.0 * r, .02 * r), (.92 * r, .50 * r), (.62 * r, .82 * r), (.30 * r, .84 * r), (.02 * r, .58 * r)], 'apple', (c, 0, 0, .5), dense=.004, lo_segs=sides, chips=0, worn=0, shake=.0012, seed=rnd(40), lo_rows=list(rows))
        sweep(np.array([(0, 0, .56 * r), (.05 * r, 0, .95 * r), (.16 * r, 0, 1.22 * r)]), .0032, 'wood', dense=6, make_low=False, par=(-.5, .4, 0, .3), rough=0)


def crates():
    """A big crate gone grey, a lighter one with rope handles set askew on it, and an open one of apples in straw in front."""
    crate(-.20, .12, 0, .74, .74, .68, 4, tone=.10, age=1.0, brace='cross', feet=True)
    crate(-.16, .14, .716, .54, .50, .44, 19, tone=.10, age=.35, brace=None, handles=True, kind='wood_fresh')
    w, d, h, t = .56, .50, .40, math.radians(-13)
    crate(.50, -.17, 0, w, d, h, -13, tone=.0, age=.45, brace='upright', lid=False, kind='wood_dark')
    c, s = math.cos(t), math.sin(t)
    there = lambda x, y, z: V(.50 + x * c - y * s, -.17 + x * s + y * c, z)
    n = 26  # straw to a hand under the rim, higher in the middle
    g = np.linspace(-1, 1, n)
    X, Y = (q.ravel() for q in np.meshgrid(g, g, indexing='ij'))
    top = lambda X, Y: h - .150 + .035 * (1 - X ** 2) * (1 - Y ** 2)
    v = np.stack([there(x * (w / 2 - .058), y * (d / 2 - .058), z) for x, y, z in zip(X, Y, top(X, Y) + .018 * noise(np.stack([X * 3, Y * 3, X * 0], 1)))])
    put('hay', v, grid(n, n, flip=True), v, (0, .5, 0, .5))
    g = np.linspace(-1, 1, 4)
    X, Y = (q.ravel() for q in np.meshgrid(g, g, indexing='ij'))
    low(np.stack([there(x * (w / 2 - .054), y * (d / 2 - .054), z) for x, y, z in zip(X, Y, top(X, Y))]), grid(4, 4, flip=True), True)
    m = there(0, 0, h - .125)
    for k in range(5):
        straw(m[0], m[1], m[2] - .012 + .006 * k, w * .27, d * .25, 130, .09)
    n = 0
    for z, rows in ((0, [(y, np.linspace(-.200, .200, 5)) for y in (-.165, -.080, .005, .090, .168)]), (.066, [(y, np.linspace(-.150, .150, 4)) for y in (-.120, -.034, .050, .130)]), (.128, [(-.070, (-.09, .0)), (.010, (-.045, .05))])):
        for y, xs in rows:  # laid like shot, a few gone from the corner nearest the buyer
            for x in xs:
                n += 1
                if z == .066 and (x > .1 and y < -.1) or z == 0 and n in (5,):
                    continue
                r = .0415 * rnd(.84, 1.04)
                p = there(x + rnd(.004), y + rnd(.004), h - .104 + z - (.0415 - r))
                seen = z > 0 or max(abs(x) / .200, abs(y) / .165) > .9
                apple(*p, r, rnd(46), rnd(180), 12 if z > 0 else 10 if seen else 6, (2, 3, 4, 5, 6, 7) if seen else (2, 4, 5))
    for k in range(26):  # straw in tufts between them, a little of it over the rim
        a = rnd(math.pi)
        side = k % 4
        over = k % 5 == 0
        x, y = [(rnd(.21), -.200), (.225, rnd(.17)), (rnd(.21), .195), (-.225, rnd(.17))][side]
        out = [(0, -1), (1, 0), (0, 1), (-1, 0)][side]
        q = np.array([there(x + out[0] * (.045 if over else -.02) * t + math.cos(a) * .040 * t, y + out[1] * (.045 if over else -.02) * t + math.sin(a) * .040 * t, h - .040 + (.046 * math.sin(max(0, t) * 2.4) if over else .012 * math.sin(t * 3 + k)) - .03 * max(0, -t)) for t in np.linspace(-1, 1, 6)])
        sweep(q, .0026, 'straw', sides=3, dense=5, low_every=1 if over else 2, par=(rnd(.6), .5, 0, .5), rough=0)


def straw(cx, cy, z, rx, ry, n=90, long=.13):
    """Blades left lying; only in the dense mesh, so they are painted on what is under them."""
    for i in range(n):
        x, y, a = cx + rnd(rx), cy + rnd(ry), rnd(math.pi)
        d = V(math.cos(a), math.sin(a), 0) * rnd(long * .35, long * .6)
        zz = z + rnd(.001, .007)
        t = np.linspace(-1, 1, 6)[:, None]
        sweep(V(x, y, zz) + d * t + V(-d[1], d[0], 0) * .25 * (1 - t ** 2) + V(0, 0, .004) * (1 - t ** 2), .0046, 'straw', dense=5, make_low=False, par=(rnd(.6), .5, 0, .5), rough=0, flat=.6)


def wheel(r, spokes=10):
    """About z, its outer side up: a turned hub with two bands, spokes set in turn a little forward and back, six felloes, an iron tyre."""
    lathe([(.028, .112), (.050, .108), (.056, .085), (.062, .060), (.082, .035), (.088, 0), (.084, -.040), (.070, -.065), (.066, -.10), (.0, -.10)][::-1], 'wood_wheel', (.05, .35, .3, .8), dense=.005, lo_segs=10, shake=.002, chips=.4, seed=rnd(40), lo_rows=[0, 1, 2, 4, 6, 7, 8, 9])
    for z, q in ((.072, .0615), (-.080, .0715)):
        lathe([(q - .004, z - .018), (q + .007, z - .017), (q + .007, z + .017), (q - .004, z + .018)], 'iron', (0, .4, 0, .8), dense=.005, lo_segs=10, shake=.0008, chips=.05, seed=rnd(40))
    lathe([(.026, .108), (.026, .140), (.020, .146), (.0, .147)], 'iron', (0, .4, 0, .9), dense=.004, lo_segs=6, shake=.001, chips=0)
    plank((-.040, .0, .130), (.040, .0, .130), .010, .010, kind='iron', make_low=False, split=0, chips=0)
    for i in range(spokes):
        a = (i + .5) * math.tau / spokes + rnd(.012)
        d = V(math.cos(a), math.sin(a), 0)
        k = .006 * (1 if i % 2 else -1)
        plank(d * .070 + V(0, 0, k), d * (r - .062) + V(0, 0, k * .3), .046, .032, tone=rnd(.35), age=.45 + rnd(.3), wear=.9, chips=.4, taper=.80, segs=1, ends=(False, False), split=.6, r=.010, kind='wood_wheel')
    n = 6
    for i in range(n):
        a0, a1 = i * math.tau / n + .006, (i + 1) * math.tau / n - .006
        p, q = (V(math.cos(a), math.sin(a), 0) * (r - .036) for a in (a0, a1))
        plank(p, q, .070, .056, tone=rnd(.4), age=.5 + rnd(.3), wear=.8, chips=.6, segs=4, bend=(0, 0), split=.5, r=.008, kind='wood_wheel',
              curve=lambda t, p=p, q=q, a0=a0, a1=a1: np.stack([np.cos(a0 + (a1 - a0) * t), np.sin(a0 + (a1 - a0) * t), 0 * t], 1) * (r - .036) - (p + (q - p) * t[:, None]))
        m = (a0 + a1) / 2
        for da in (-.40, .40):
            nail(V(math.cos(m + da), math.sin(m + da), 0) * (r - .038) + V(0, 0, .028), (0, 0, 1), .008, 'wood_wheel')
    lathe([(r - .020, -.034), (r + .010, -.033), (r + .011, .033), (r - .020, .034)], 'tyre', (.1, .5, 0, 1.0), dense=.006, lo_segs=24, shake=.0015, chips=.10, seed=rnd(40))
    for i in range(12):
        a = (i + .3) * math.tau / 12
        nail(V(math.cos(a), math.sin(a), 0) * (r + .008), (math.cos(a), math.sin(a), 0), .008)


def cart():
    """A two-wheeled hand cart: a bed of boards on two long shafts, slatted sides between stakes, iron on every corner, a coil of rope on a peg."""
    z, half, back, front = .50, .36, -.62, .56
    axis = -.12
    for s in (-1, 1):  # the long shafts carry the bed and end in worn grips
        y = s * .285
        plank((back - .05, y, z - .045), (front + .10, y, z - .045), .070, .085, tone=-.10 + rnd(.1), age=.35, wear=.7, chips=.6, segs=4, split=.6, ends=(True, False), bend=(0, 0))
        plank((front + .08, y, z - .045), (1.36, y * .92, z + .075), .062, .066, tone=.34, age=.25, wear=1.0, chips=.10, segs=4, taper=.74, split=.25, ends=(False, True), bend=(0, -.030), r=.022)
        for x in (back + .06, axis, front - .04):  # straps under the bed
            plank((x, y - .040, z - .046), (x, y + .040, z - .046), .040, .096, kind='iron', chips=.1, split=0, wear=.7, segs=1, r=.004, make_low=False)
    plank((front + .010, -half - .012, z + .004), (front + .010, half + .012, z + .004), .046, .052, up=(1, 0, 0), kind='wood_dark', tone=.1, age=.5, wear=.7, chips=.05, segs=1, split=.15)  # the sill over the ends of the boards
    for s in (-1, 1):  # a band holds each shaft to its beam
        for k in (-1, 1):
            nail((front + .090, s * .285 + k * .020, z + .005), (0, 0, 1), .011)
        nail((front + .090, s * .285 - .042, z - .045), (0, -1, 0), .011)
        plank((front + .055, s * .285, z - .045), (front + .125, s * .285, z - .045), .080, .096, kind='iron', chips=.05, split=0, wear=.8, segs=1, r=.008)
    plank((axis, -half - .060, .41), (axis, half + .060, .41), .085, .085, tone=-.1, age=.4, wear=.6, segs=1, split=.6)  # the axle tree
    for s in (-1, 1):
        plank((axis, s * .285 - .04, .455), (axis, s * .285 + .04, .455), .16, .035, tone=.1, age=.3, segs=1)
        m = np.stack([V(1, 0, 0), V(0, 0, -s), V(0, s, 0)], 1)  # its outer side looks out
        with at((axis, s * (half + .115), .412), m):
            wheel(.402)
    m = 7
    w = (2 * half + .02) / m
    for i in range(m):  # the bed
        y = -half - .01 + w * (i + .5)
        plank((back + rnd(.012), y, z + .012 + rnd(.002)), (front + rnd(.012), y + rnd(.003), z + .012 + rnd(.002)), w - .009, .026, tone=.12 + rnd(.45), age=.95 + rnd(.2), wear=.8, chips=.08, segs=3, split=.35, cuts=(rnd(.06), rnd(.06)), bend=(rnd(.002), rnd(.003)))
        for x in (back + .06, axis, front - .06):
            nail((x + rnd(.006), y + rnd(.02), z + .026), (0, 0, 1), .009)
    for s in (-1, 1):  # the sides: stakes leaning out a little, two slats inside them
        for x in (back + .05, -.04, front - .05):
            plank((x, s * (half + .012), z - .075), (x + rnd(.004), s * (half + .062), z + .335), .055, .040, up=(1, 0, 0), tone=-.1 + rnd(.2), age=.4, wear=.8, chips=.6, segs=1, split=.6)
        for zz, wd in ((.092, .115), (.238, .120)):
            y = s * (half - .012 + (zz + .075) * .122)
            plank((back + .005 + rnd(.012), y, z + zz), (front - .005 + rnd(.012), y + s * rnd(.003), z + zz + rnd(.005)), wd, .024, up=(0, s, -.12), tone=rnd(.5), age=.70 + rnd(.5), wear=.8, chips=.2, segs=3, split=.5, cuts=(rnd(.07), rnd(.07)), bend=(rnd(.004), rnd(.005)))
            for x in (back + .05, -.04, front - .05):
                for dz in (-.028, .028):
                    nail((x + rnd(.008), s * (half - .026 + (zz + .075) * .122), z + zz + dz), (0, -s, .12), .0085)
    for x, dx, hi in ((back, -1, True), (front, 1, False)):  # the ends: a high tailboard, a low front board
        for k, wd in ((.090, .115), (.236, .118)) if hi else ((.080, .110),):
            plank((x + dx * -.020, -half + .004, z + k), (x + dx * -.020 + rnd(.004), half - .004, z + k + rnd(.004)), wd, .024, up=(dx, 0, 0), tone=rnd(.5), age=.70 + rnd(.4), wear=.8, chips=.2, segs=2, split=.5, bend=(rnd(.003), rnd(.004)))
        if hi:
            for y in (-.20, .20):
                plank((x - .010, y, z + .005), (x - .010, y + rnd(.004), z + .30), .060, .022, up=(-1, 0, 0), tone=rnd(.2) - .1, age=.4, wear=.8, segs=1, split=.7)
                for k in (.09, .236):
                    nail((x - .022, y, z + k), (-1, 0, 0), .010)
        for s in (-1, 1):  # iron at the corners
            for k in (.10, .235) if hi else (.09,):
                plank((x + dx * .006, s * (half + .024 + k * .12), z + k), (x + dx * .006 - dx * .13, s * (half + .010 + k * .12) + s * .012, z + k), .042, .007, up=(0, s, 0), kind='iron', chips=.1, split=0, wear=.7, segs=1, r=.002)
    plank((front + .30, -.285, z - .030), (front + .30, .285, z - .030), .050, .050, tone=.12, age=.4, wear=.9, chips=.4, segs=1, split=.5)  # between the shafts
    for y in (-.20, .20):  # two legs it rests on, pinned to the cross-bar, a rung between them
        plank((front + .325, y, .0), (front + .262, y, z - .052), .050, .044, up=(0, 1, 0), tone=-.05, age=.6, wear=.8, chips=.3, segs=1, split=.4)
        for s in (-1, 1):
            plank((front + .272, y + s * .027, z - .110), (front + .292, y + s * .027, z - .008), .040, .008, up=(0, s, 0), kind='iron', chips=.05, split=0, segs=1, r=.002)
            nail((front + .276, y + s * .031, z - .088), (0, s, 0), .010)
    plank((front + .305, -.20, .150), (front + .305, .20, .150), .036, .034, tone=.15, age=.5, wear=.7, chips=.2, segs=1, split=.4)
    t = np.linspace(0, math.tau * 4.1, 184)  # a coil of rope thrown in, its end lying loose
    r = .158 - .014 * (t / math.tau) + .010 * np.sin(t * 1.7)
    coil = np.stack([-.34 + r * np.cos(t), .11 + r * .92 * np.sin(t), z + .041 + .0165 * (t / math.tau) + .005 * np.sin(t * 2.3)], 1)
    x = np.linspace(1, .03, 24)
    tail = coil[0] + np.stack([.26 * x ** 2 - .10 * x ** 4, -.24 * x + .13 * x ** 3, 0 * x], 1)
    sweep(np.concatenate([tail, coil]), .0150, 'rope', sides=5, dense=16, strands=3, twist=115, low_every=2)


def fountain():
    """A round basin of twelve blocks on two steps, panels between its pilasters; a vase carries a wide gadrooned bowl, a second bowl and a cone."""
    lathe([(1.70, 0), (2.02, 0), (2.03, .115), (2.00, .145), (1.70, .150)], 'stone', (-.18, 0, 0, .6), dense=.013, lo_segs=36, joints=16, chips=.9, seed=3.1, shake=.006)
    lathe([(1.55, .14), (1.80, .14), (1.805, .245), (1.775, .275), (1.55, .28)], 'stone', (-.05, 0, 0, .6), dense=.013, lo_segs=36, joints=14, chips=.8, seed=8.4, shake=.005)

    def panels(a, z, s):  # pilasters stand out, the field between them lies back under a frame
        k = np.abs(((a / math.tau * 12) + .5) % 1 - .5)
        high = np.clip((z - .345) / .010, 0, 1) * np.clip((.590 - z) / .010, 0, 1)
        field = np.clip((k - .115) / .007, 0, 1)
        inner = np.clip((k - .165) / .007, 0, 1) * np.clip((z - .385) / .009, 0, 1) * np.clip((.550 - z) / .009, 0, 1)
        return -high * (.042 * field - .024 * inner)
    lathe([(1.62, .27), (1.715, .272), (1.722, .310), (1.690, .335), (1.660, .350), (1.655, .585), (1.690, .600), (1.735, .625), (1.760, .660), (1.758, .705), (1.725, .735), (1.60, .742), (1.475, .735), (1.440, .708), (1.436, .668), (1.455, .640), (1.462, .30)],
          'stone', (.04, 0, 0, .7), dense=.0065, lo_segs=36, joints=12, chips=1.0, seed=1.7, shake=.004, wave=panels, lo_rows=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 16])
    lathe([(1.47, .300), (.30, .285)], 'stone', (-.25, 1, 0, .3), dense=.016, lo_segs=24, chips=0, seed=5.5, shake=.010)
    # the vase and its bowls
    lathe([(.0, .28), (.44, .28), (.445, .40), (.405, .44), (.36, .455), (.345, .50), (.30, .54), (.215, .60), (.165, .70), (.170, .78), (.235, .90), (.262, .98), (.235, 1.06), (.165, 1.12), (.150, 1.155), (.195, 1.175), (.200, 1.205), (.150, 1.225)],
          'stone', (.02, .4, 0, .7), dense=.0085, lo_segs=14, chips=.7, seed=11.3, shake=.003, wave=lambda a, z, s: .012 * np.clip((z - .56) / .05, 0, 1) * np.clip((1.10 - z) / .05, 0, 1) * np.abs(np.sin(a * 8)))

    def lobes(a, z, s):
        return .030 * np.clip((z - 1.215) / .05, 0, 1) * np.clip((1.375 - z) / .04, 0, 1) * (np.abs(np.sin(a * 10)) ** .7 - .4)
    lathe([(.12, 1.20), (.24, 1.215), (.44, 1.265), (.62, 1.335), (.725, 1.395), (.765, 1.405), (.785, 1.430), (.782, 1.462), (.752, 1.478), (.705, 1.470), (.660, 1.425), (.50, 1.375), (.12, 1.350)],
          'stone', (.10, .7, 0, .8), dense=.0085, lo_segs=24, chips=.9, seed=14.9, shake=.003, wave=lobes, lo_rows=[0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 12])
    lathe([(.17, 1.34), (.165, 1.40), (.125, 1.44), (.085, 1.50), (.075, 1.58), (.100, 1.66), (.112, 1.70), (.085, 1.745), (.095, 1.765), (.18, 1.790), (.285, 1.840), (.338, 1.885), (.358, 1.905), (.355, 1.930), (.325, 1.938), (.270, 1.905), (.10, 1.880)],
          'stone', (.06, .7, 0, .8), dense=.0065, lo_segs=16, chips=.8, seed=19.2, shake=.0025, wave=lambda a, z, s: .012 * np.clip((z - 1.79) / .03, 0, 1) * np.clip((1.885 - z) / .02, 0, 1) * np.abs(np.sin(a * 7)), lo_rows=[0, 1, 2, 3, 4, 6, 7, 9, 10, 12, 13, 14, 15, 16])

    def scales(a, z, s):  # the cone's scales, each row between those under it
        k = (z - 2.02) / .042
        r = np.floor(k)
        u = np.abs(((a / math.tau * 9 + .5 * (r % 2)) % 1) - .5) * 2
        return .024 * np.clip((z - 2.015) / .02, 0, 1) * np.clip(1 - (u ** 2 + (k - r) ** 2) ** .5, 0, 1) ** .6
    lathe([(.11, 1.87), (.105, 1.92), (.060, 1.955), (.055, 1.975), (.085, 1.995), (.088, 2.010), (.075, 2.02), (.122, 2.060), (.132, 2.10), (.112, 2.155), (.066, 2.205), (.022, 2.232)],
          'stone', (.16, 0, 0, .8), dense=.0042, lo_segs=16, chips=.2, worn=.2, seed=23.0, shake=.0010, wave=scales, lo_rows=[0, 1, 2, 4, 6, 7, 8, 9, 10, 11])
    lathe([(.024, 2.215), (.024, 2.240), (.017, 2.246), (.013, 2.262), (.0, 2.264)], 'iron', (0, .4, 0, .8), dense=.003, lo_segs=8, chips=0, worn=0, shake=.0004)  # the mouth of the pipe
    for k in range(12):  # a spout for every stream: a tongue of stone let into the lip
        a = (k + .5) * math.tau / 12
        d = V(math.cos(a), math.sin(a), 0)
        plank(d * .705 + V(0, 0, 1.468), d * .835 + V(0, 0, 1.462), .092, .040, kind='stone_spout', tone=.05 + rnd(.2), chips=.25, split=0, wear=.6, segs=1, r=.013, ends=(False, True))


def sacks():
    """Three full sacks tied with twine, one laid down, one leaning on the tall one, and an open one of corn in front."""
    from sewn import sack
    sack((-.215, .20), turn=12, lean=-4, high=.56, girth=(.190, .158), kind='cloth_dark', tone=-.05, seed=1.3, bend=.012, flop=(-.5, .3))
    sack((.185, .23), turn=-28, lean=9, high=.47, girth=(.182, .150), tone=.18, seed=4.1, bend=-.02, flop=(.05, .0), ruff=1.0, pleat=.55, patch=(4.35, .20))
    sack((.265, -.195), turn=24, high=.385, girth=(.176, .158), kind='cloth_red', tone=.10, seed=7.7, tied=False, sides=32)
    sack((.03, -.075), turn=-66, lean=87, high=.52, girth=(.200, .140), kind='cloth_blue', tone=.0, seed=9.2, bend=.02, squash=.90, flop=(.2, .5))


def log_stack():
    import firewood
    firewood.stack()


THINGS = {
    'log_stack': {'make': log_stack, 'light': .88, 'tile': 1024, 'step': .006, 'seed': 12, 'paint': {'red': ('log', {'bark': ('#33251d', '#614a3b', '#96796a'), 'cut': ('#74432a', '#a8714e', '#d3a37a')}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'birch': ('log', {'bark': ('#6f675c', '#b3aa9b', '#d8d0c2'), 'cut': ('#9a7448', '#cfaa72', '#ead2a2'), 'dashes': True}), 'wood': ('wood', {'moss': .1, 'mud': .45})}, 'cage': .013, 'reach': .030, 'smooth': 42, 'angle': 50, 'shade': .0},
    'cart': {'make': cart, 'tile': 1024, 'step': .006, 'seed': 8, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .1, 'mud': .8}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'wood_wheel': ('wood', {'fresh': ('#3a2a1e', '#6d4f37', '#9c7a58'), 'moss': 0, 'mud': .25}), 'tyre': ('iron', {'rust': .08, 'tones': ('#232324', '#3b3b3d', '#626163')})}, 'cage': .010, 'reach': .030, 'shade': .22},
    'fountain': {'make': fountain, 'tile': 1024, 'seed': 5, 'paint': {'stone': ('stone', {'water': .56, 'moss': .32, 'wet': ((1.405, 1.462), (1.895, 1.925))}), 'stone_spout': ('stone', {'moss': .3})}, 'cage': .030, 'reach': .075, 'smooth': 50, 'angle': 66, 'shade': .28},
    'sacks': {'make': sacks, 'tile': 1024, 'seed': 3, 'paint': {'grain': ('corn', {}), 'twine': ('rope', {'pale': True}), 'cloth_dark': ('cloth', {'tones': ('#58483a', '#846e55', '#b39d80')}), 'cloth_red': ('cloth', {'stripe': '#8a3524', 'wide': .525}), 'cloth_blue': ('cloth', {'stripe': '#35507a', 'wide': .534, 'tones': ('#7d7564', '#b0a78f', '#d9d2be')})}, 'cage': .026, 'reach': .060, 'smooth': 180, 'angle': 80, 'shade': .22},
    'bench': {'make': bench, 'tile': 1024, 'step': .005, 'seed': 4, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .1, 'mud': .8}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'wood': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475')})}, 'shade': .28},
    'crates': {'make': crates, 'tile': 1024, 'step': .006, 'seed': 6, 'paint': {'hay': ('straw', {}), 'straw': ('straw', {}), 'wood': ('wood', {'fresh': ('#543a26', '#8c6746', '#bb9468'), 'moss': .2, 'mud': .9}), 'wood_fresh': ('wood', {'fresh': ('#5a412a', '#97744d', '#c9a473'), 'moss': 0, 'mud': 0}), 'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .1, 'mud': .8}), 'iron': ('iron', {'rust': .34, 'tones': ('#1f1f20', '#38383a', '#5b5a59'), 'bright': .55}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22})}, 'cage': .010, 'reach': .030, 'shade': .24},
    'chest': {'build': chest.build, 'poses': chest.poses, 'tris': (1900, 1200), 'tile': 1024, 'step': .006, 'seed': 9, 'paint': {'wood_in': ('wood', {'fresh': ('#2c1d13', '#573a25', '#7c583a'), 'moss': 0, 'mud': 0}), 'plate': ('iron', {'rust': .10, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22})}, 'cage': .010, 'reach': .028, 'smooth': 40, 'angle': 60, 'shade': .15},
    # the first six of the rest (yard.py); 'half': baked at twice its size of 512
    'hitching_post': {'make': yard.hitching_post, 'half': True, 'tile': 1024, 'step': .006, 'seed': 21, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55})}, 'cage': .010, 'reach': .030, 'shade': .22},
    'signpost': {'make': yard.signpost, 'half': True, 'tile': 1024, 'step': .006, 'seed': 22, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55})}, 'cage': .010, 'reach': .030, 'shade': .22},
    'laundry': {'make': yard.laundry, 'half': True, 'tile': 1024, 'step': .006, 'seed': 23, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55}), 'linen': ('cloth', {'tones': ('#a79f8d', '#d6cfbf', '#f0ebdf'), 'stained': .0, 'soil': .22, 'stripe': '#41597a', 'wide': .62}), 'towel': ('cloth', {'tones': ('#a79f8d', '#d6cfbf', '#f0ebdf'), 'stained': .0, 'soil': .22, 'stripe': '#8a3524', 'wide': .16}), 'madder': ('cloth', {'tones': ('#5e2a20', '#94473a', '#bb7362'), 'stained': .10, 'soil': .40}), 'woad': ('cloth', {'tones': ('#2c3a4c', '#4e647c', '#8093a6'), 'stained': .10, 'soil': .40}), 'wicker': ('wood', {'fresh': ('#4a3520', '#8a673e', '#b8935e'), 'moss': 0, 'mud': .2})}, 'cage': .020, 'reach': .046, 'smooth': 60, 'angle': 70, 'shade': .25},
    'barrow': {'make': yard.barrow, 'half': True, 'tile': 1024, 'step': .006, 'seed': 24, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55}), 'wood_wheel': ('wood', {'fresh': ('#3a2a1e', '#6d4f37', '#9c7a58'), 'moss': 0, 'mud': .25}), 'tyre': ('iron', {'rust': .05, 'tones': ('#17181b', '#2b2d32', '#4d5058')}), 'soil': ('stone', {'tones': ('#2e2218', '#4d3a29', '#715a42'), 'moss': -3}), 'clod': ('stone', {'tones': ('#4a4640', '#6f6a60', '#96907f'), 'moss': -3})}, 'cage': .008, 'reach': .024, 'shade': .22},
    'gallows': {'make': yard.gallows, 'tile': 1024, 'step': .009, 'seed': 25, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55})}, 'cage': .010, 'reach': .032, 'shade': .20},
    'row_boat': {'make': yard.row_boat, 'half': True, 'tile': 1024, 'step': .007, 'seed': 26, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55}), 'hull': ('wood', {'fresh': ('#2f2318', '#5c452f', '#85684a'), 'old': ('#46413a', '#7a7165', '#a39a8a'), 'moss': 0, 'mud': 0}), 'sheer': ('wood', {'fresh': ('#284650', '#45707b', '#7b9ca1'), 'old': ('#3f5a60', '#6d888c', '#9db0ae'), 'moss': 0, 'mud': 0})}, 'cage': .012, 'reach': .036, 'smooth': 50, 'shade': .40},
    'fishing_boat': {'make': yard.fishing_boat, 'tile': 1024, 'step': .010, 'seed': 27, 'floor': False, 'paint': {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': 1.1}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'pole': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#b89a74'), 'old': ('#5a5044', '#8f8371', '#b8ad9b'), 'moss': 0, 'mud': 0}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': .75, 'mud': 0}), 'board': ('wood', {'fresh': ('#4a3a2b', '#7d6750', '#ab9475'), 'moss': .15, 'mud': 0}), 'stone': ('stone', {'moss': .18}), 'iron': ('iron', {'rust': .10, 'tones': ('#17181b', '#2b2d32', '#4d5058'), 'bright': .55}), 'hull': ('wood', {'fresh': ('#2f2318', '#5c452f', '#85684a'), 'old': ('#46413a', '#7a7165', '#a39a8a'), 'moss': 0, 'mud': 0}), 'sheer': ('wood', {'fresh': ('#284650', '#45707b', '#7b9ca1'), 'old': ('#3f5a60', '#6d888c', '#9db0ae'), 'moss': 0, 'mud': 0}), 'sail': ('cloth', {'tones': ('#8a7e68', '#bdb096', '#e2d9c3'), 'stained': .12, 'soil': .30})}, 'cage': .020, 'reach': .056, 'smooth': 50, 'shade': .40},
    # the 35 shop signs on one tile (signs.py), baked at twice its size
    'signs': {'build': signs.build, 'poses': signs.poses, 'laid': True, 'light': .88, 'floor': False, 'half': True, 'tile': 2048, 'seed': 31, 'paint': {'field': ('enamel', {'worn': 1.0}), 'enamel': ('enamel', {}), 'metal': ('enamel', {'metal': True}), 'wood': ('wood', {'fresh': ('#26130a', '#4d2b18', '#744627'), 'old': ('#30231a', '#523f30', '#75614e'), 'moss': 0, 'mud': 0}), 'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'iron': ('iron', {'rust': .10, 'tones': ('#0e0f11', '#1c1d21', '#36383e'), 'bright': .35})}, 'cage': .014, 'reach': .110, 'shade': .30},
}
_yard = {**THINGS['hitching_post']['paint'], 'rope': ('rope', {}), 'coal': ('coal', {}), 'hole': ('enamel', {}), 'net': ('rope', {'pale': True}), 'pole': ('wood', {'fresh': ('#3b2a1c', '#745738', '#a3815a'), 'old': ('#4a4036', '#7f7262', '#aba08e'), 'moss': .3, 'mud': 1.2}), 'shake': ('wood', {'fresh': ('#3d3226', '#6d5a45', '#97836a'), 'moss': 1.1, 'mud': 0}), 'cork': ('wood', {'fresh': ('#5a2f20', '#94523a', '#c08360'), 'old': ('#6d4a3a', '#9a7460', '#b99c88'), 'moss': 0, 'mud': 0}),
         'ore': ('ore', {}), 'earth': ('stone', {'tones': ('#1f1710', '#3b2d20', '#5d4a36'), 'moss': 0})}
for _i, _seed, _more in (('brazier', 41, {}), ('standing_stone', 42, {'step': .008, 'cage': .050, 'reach': .130}), ('net_rack', 43, {'cage': .013, 'reach': .038}), ('ore_heap', 44, {'step': .007, 'cage': .030, 'reach': .090}), ('tub', 45, {}), ('outhouse', 46, {'step': .008, 'cage': .018, 'reach': .050})):
    THINGS[_i] = {'make': getattr(grounds, _i), 'half': True, 'tile': 1024, 'step': .006, 'seed': _seed, 'paint': {**_yard, **({'stone': ('stone', {'moss': 1.35, 'tones': ('#403f3b', '#74716a', '#aca89c')})} if _i == 'standing_stone' else {})}, 'cage': .010, 'reach': .030, 'shade': .22, **_more}
# the last dozen (last.py); the small two are baked at twice their size of 256
_last = {**_yard, 'cloth': ('cloth', {'tones': ('#75654b', '#a99574', '#d2c5a6')}), 'twine': ('rope', {'pale': True}), 'void': ('void', {}), 'water': ('void', {'rough': .10}), 'straw': ('straw', {}),
         'twig': ('wood', {'fresh': ('#2c1c13', '#5b3f2c', '#8b6a4c'), 'old': ('#40332a', '#6c5a4a', '#95836f'), 'moss': 0, 'mud': .5}),
         'wood_dark': ('wood', {'fresh': ('#2a1c14', '#5f422c', '#93694a'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .25, 'mud': 1.6}), 'rung': ('wood', {'fresh': ('#4d3a28', '#8a6c4d', '#bb9d76'), 'moss': 0, 'mud': 0}),
         'marble': ('stone', {'tones': ('#77736a', '#a5a095', '#cdc8bb'), 'moss': .22}), 'cliff': ('stone', {'tones': ('#4c4740', '#7b756b', '#aaa396'), 'moss': 1.0})}
for _i, _seed, _more in (('bucket', 52, {'tile': 512, 'step': .005, 'cage': .007, 'reach': .022}), ('broom', 53, {'tile': 512, 'step': .005, 'cage': .016, 'reach': .045}),
                         ('wall_low', 55, {'step': .006, 'cage': .018, 'reach': .046, 'smooth': 55, 'paint': {**_last, 'stone': ('stone', {'moss': .55, 'tones': ('#57534b', '#878276', '#b5ae9f')})}}),
                         ('ladder', 56, {}), ('coop', 57, {'step': .007, 'cage': .012, 'reach': .034}), ('statues', 59, {'tile': 2048, 'poses': last.poses, 'step': .0055, 'cage': .020, 'reach': .050, 'smooth': 70, 'paint': {**_last, 'stone': ('stone', {'tones': ('#6b675e', '#979286', '#bfb9ab'), 'moss': .45})}}),
                         ('cave_rock', 61, {'step': .007, 'half': False, 'cage': .075, 'reach': .190, 'smooth': 60})):
    THINGS[_i] = {'make': getattr(last, _i), 'half': True, 'tile': 1024, 'step': .006, 'seed': _seed, 'paint': _last, 'cage': .010, 'reach': .030, 'shade': .22, **_more}
# the owner's own, made light with more care than model_in.py takes (owned.py)
for _i, _more in (('dirt_pile', {'src': 'Mine/Dirt Pile.glb', 'long': 1.8, 'skin': .012, 'tris': 2600, 'rim': .6, 'calm': .42, 'light': .85}), ('mine_cart', {'src': 'Mines/Mine Cart.glb', 'long': 1.5, 'skin': .008, 'tris': 5000, 'calm': .30, 'light': .88}),
                  ('rock_pile_a', {'src': 'Mine/Rock Pile.glb', 'long': 1.6, 'skin': .009, 'tris': 2200, 'tile': 512, 'crumb': .035, 'calm': .25}), ('rock_pile_b', {'src': 'Mine/Rock Pile 2.glb', 'long': 1.6, 'skin': .010, 'tris': 2400, 'tile': 512, 'cut': .14, 'calm': .25}),
                  ('mine_beam', {'src': 'Mine/Wooden Mine Support Beam.glb', 'height': 2.6, 'skin': .012, 'tris': 1500, 'tile': 512, 'mend': 'close_beam', 'calm': .30, 'light': .85, 'paint': {'core': ('wood', {'fresh': ('#33251a', '#59432f', '#7d6245'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .1, 'mud': .4})}})):
    THINGS[_i] = {'build': owned.build, 'name': _i, 'tile': 1024, 'seed': 1, 'paint': {}, 'cage': .015, 'reach': .045, 'angle': 60, 'smooth': 50, 'shade': .10, **_more}
import home
import small
import tomb
import castle
import hall
import wild
import wreck
import rooms
import arms
import deep, trades, lodging, arms2, clothes
THINGS['wreck'] = wreck.things_(THINGS['fishing_boat']['paint'])
THINGS.update(wild.THINGS)
import forage
THINGS.update(forage.THINGS)  # the other wild plants to gather (forage.py)
import woods
THINGS.update(woods.THINGS)  # what lies on the floor of a wood (woods.py)
import wayside
THINGS.update(wayside.THINGS)  # what stands beside the roads (wayside.py)
import strand
THINGS.update(strand.THINGS)  # what lies at the water (strand.py)
import caravan
THINGS.update(caravan.THINGS)  # a camp at an oasis (caravan.py)
import ruins
THINGS.update(ruins.THINGS)  # what the desert has half swallowed (ruins.py)
import ruins_more
THINGS.update(ruins_more.THINGS)  # the other four ruins (ruins_more.py)
import docks
THINGS.update(docks.things_(THINGS["fishing_boat"]["paint"]))  # the harbour (docks.py)
import boats
THINGS.update(boats.things_(THINGS["fishing_boat"]["paint"]))  # its boats (boats.py)
import boat_gear
THINGS.update(boat_gear.things_(THINGS["boats"]["paint"]))  # what the hero's boat carries (boat_gear.py)
import harness
THINGS.update(harness.things_(THINGS["boats"]["paint"]))  # what a horse wears before a wagon (harness.py)
import quay
THINGS.update(quay.things_(THINGS["dock"]["paint"]))  # where it meets the land (quay.py)
for _i, _src in (('shell_a', 'Shell'), ('shell_b', 'Shell2'), ('starfish', 'Starfish')):  # the owner's own, one unit long
    THINGS[_i] = {'build': owned.build, 'name': _i, 'tile': 512, 'seed': 1, 'paint': {}, 'cage': .06, 'reach': .16, 'angle': 60, 'smooth': 50, 'shade': .10, 'src': 'Beach/%s.glb' % _src, 'long': 1.0, 'skin': .010, 'tris': 380, 'crumb': .04, 'thick': 1.2}  # (their spikes: rays from further off)
THINGS.update(lodging.THINGS)
THINGS.update(hall.THINGS)
THINGS.update(deep.THINGS)  # the gate, the gibbet, the burnt oasis (deep.py)
THINGS.update(trades.THINGS)  # display tables, cells, stage (trades.py)
THINGS.update(arms2.THINGS)  # weapons and armour of the second tier on show (arms2.py)
THINGS.update(clothes.THINGS)  # clothes and armour laid out flat, from the outfits (clothes.py)
import stations, stations_b  # (they need home and small, which are loaded by now)
THINGS.update(stations.THINGS)  # the crafting stations made anew (stations.py)
THINGS.update(arms.THINGS)  # the hero's own weapons and suits on show (arms.py)
THINGS.update(rooms.THINGS)  # furniture many buildings share (rooms.py)
THINGS.update(tomb.THINGS)
THINGS.update(castle.THINGS)
THINGS.update(small.THINGS)  # the loose things on tables, bars, shelves and floors (small.py)
THINGS.update(home.THINGS)  # furniture and trade things for the rooms (home.py)
import farm
THINGS.update(farm.THINGS)  # the owner's six outdoor models made anew (farm.py)
import mill
THINGS.update(mill.THINGS)  # the windmill made anew (mill.py)
import scarecrow
THINGS.update(scarecrow.THINGS)
