"""A camp of travellers at an oasis (S5-05): a striped tent of woven cloth on poles, a rug with cushions and a tray of tea, their packs and water jars, and the brass lantern
that hangs in the palms. All on the tile 'caravan'. Front = -y."""
import math
import numpy as np
from shapes import *
import home
import small
import wild
import forage
from home import V, at, lay, poses
from small import sculpt, ell, pill, block, blend, mixc, soft, TAU
from forage import ring, GOLD

RED, CREAM, OCHRE, BLUE, BLACK = (.330, .052, .028, 1), (.640, .520, .350, 1), (.520, .270, .055, 1), (.045, .105, .190, 1), (.045, .032, .026, 1)
POLE, ROPE = (.230, .150, .085, 1), (.480, .380, .240, 1)
BRASS, BRASS_D = (.560, .330, .085, 1), (.210, .110, .030, 1)
CLAY_A, CLAY_B = (.420, .175, .080, 1), (.600, .310, .160, 1)


def sheet(fn, n, m, lows, kind, col, thick=.010, both=True):
    """Cloth: fn(u, s) -> points, u and s from 0 to 1; col(u, s, points)."""
    def make(n, m):
        u, s = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(0, 1, m), n)
        return fn(u, s), u, s
    v, u, s = make(n, m)
    f = grid(n, m)
    f = f if normals(v, f)[:, 2].mean() > 0 else [q[::-1] for q in f]
    c = col(u, s, v)
    put(kind, v, f, v, c)
    N = normals(v, f)
    put(kind, v - N * thick, [q[::-1] for q in f], v, c * V(.62, .60, .58, 1))
    v, _, _ = make(*lows)
    f = grid(*lows)
    f = f if normals(v, f)[:, 2].mean() > 0 else [q[::-1] for q in f]
    low(v, f, True)
    if both:
        low(v - normals(v, f) * (thick + .004), [q[::-1] for q in f], True)


def stripes(u, many, seed=0.0):
    """Broad bands of madder red and cream with thin lines of ochre and blue between them."""
    t = (u * many + seed) % 1
    c = mixc((t < .46).astype(float), CREAM, RED)
    for a, b, p in ((.46, .50, OCHRE), (.50, .53, BLACK), (.93, .965, BLUE), (.965, 1.0, OCHRE), (.20, .23, CREAM), (.23, .25, BLACK)):
        c = mixc(((t >= a) & (t < b)).astype(float), c, p)
    return c


CREAM_W, MADDER, UMBER, INDIGO = (.690, .560, .380, 1), (.300, .060, .030, 1), (.110, .062, .034, 1), (.050, .095, .165, 1)
TW, TB, TF = 2.35, 1.45, -1.60  # the great tent: half its width, its back and its front
FRONT = [(-2.25, 1.62), (-.78, 1.72), (.78, 1.72), (2.25, 1.62)]  # the poles in front: place, height


def _woven(a, b, v):
    """Cloth of hair and wool as it comes off the loom: a on the way of its bands (0..1 across them), b along them, in units."""
    c = np.tile(V(*CREAM_W), (len(a), 1))
    thread = soft(noise(np.stack([a * 90, b * 1.4, 0 * a], 1)), -.6, .6)
    c = c * (.80 + .28 * thread)[:, None]
    for q, w, k in ((.055, .055, MADDER), (.945, .055, MADDER), (.5, .040, MADDER), (.300, .012, UMBER), (.325, .006, UMBER), (.700, .012, UMBER), (.675, .006, UMBER), (.125, .008, INDIGO), (.875, .008, INDIGO)):
        c = mixc(soft(w - np.abs(a - q), -.0015, .0015), c, V(*k) * (.85 + .25 * thread)[:, None])
    for q, w in ((.055, .030), (.945, .030), (.5, .022)):  # lozenges in the red bands
        t = np.abs((b * 4.2) % 1 - .5) * 2
        c = mixc(soft(1 - np.abs(a - q) / w - t, -.06, .06), c, OCHRE)
        c = mixc(soft(.45 - np.abs(a - q) / w - t, -.06, .06), c, INDIGO)
    seam = np.abs((a * 7 + .5) % 1 - .5) / 7
    c = c * (1 - .30 * np.exp(-(seam / .0022) ** 2))[:, None]
    sun = soft(noise(v * 2.2), -.4, .6)
    return c * (.86 + .20 * sun)[:, None] * V(1, 1, 1, 0) + V(0, 0, 0, 1)


def _roof():
    """The cloth hung over its poles, as it settles when it is pulled tight: every place lies midway between those about it."""
    n, m = 141, 91
    x, y = np.linspace(-TW, TW, n), np.linspace(TB, TF, m)
    X, Y = np.meshgrid(x, y, indexing='ij')
    Z = np.full((n, m), 1.5)
    fix = np.zeros((n, m), bool)

    def hang(t, pts, sag):
        z = np.interp(t, [p[0] for p in pts], [p[1] for p in pts])
        for (a, _), (b, _) in zip(pts, pts[1:]):
            k = np.clip((t - a) / (b - a), 0, 1)
            z = z - sag * 4 * k * (1 - k) * ((t >= a) & (t <= b))
        return z
    Z[:, -1] = hang(x, [(-TW, 1.56)] + FRONT[0:4] + [(TW, 1.56)], .10)
    Z[:, 0] = hang(x, [(-TW, 1.02), (-1.15, 1.16), (1.15, 1.16), (TW, 1.02)], .05)
    side = np.interp(-y, (-TB, 0, -TF), (1.02, 1.30, 1.56)) - .05 * np.sin((y - TB) / (TF - TB) * math.pi * 2) ** 2
    Z[0], Z[-1] = side, side
    fix[:, -1] = fix[:, 0] = True
    fix[0] = fix[-1] = True
    for px in (-1.18, 1.18):
        k = np.hypot(X - px, Y - .05) < .085
        Z[k], fix[k] = 2.62, True
    j = int(np.argmin(np.abs(y - .05)))
    k = np.abs(x) < 1.12
    Z[k, j], fix[k, j] = 2.62 - .42 * (1 - (x[k] / 1.12) ** 2), True  # the ridge rope between the two high poles
    hx, hy = (x[1] - x[0]) ** -2, (y[1] - y[0]) ** -2
    for _ in range(2600):
        q = Z.copy()
        q[1:-1, 1:-1] = ((Z[2:, 1:-1] + Z[:-2, 1:-1]) * hx + (Z[1:-1, 2:] + Z[1:-1, :-2]) * hy) / (2 * hx + 2 * hy)
        Z = np.where(fix, Z, q)
    return x, y, Z


def nomad_tent():
    """A great tent of woven cloth: two high poles, walls behind and at the sides, open in front, where its valance hangs between four poles and its curtains are tied back."""
    x, y, Z = _roof()

    def at_(px, py):
        a = np.clip((np.asarray(px) + TW) / (2 * TW) * (len(x) - 1), 0, len(x) - 1.001)
        b = np.clip((np.asarray(py) - TB) / (TF - TB) * (len(y) - 1), 0, len(y) - 1.001)
        i, j = a.astype(int), b.astype(int)
        f, g = a - i, b - j
        return (Z[i, j] * (1 - f) + Z[i + 1, j] * f) * (1 - g) + (Z[i, j + 1] * (1 - f) + Z[i + 1, j + 1] * f) * g

    def roof(u, s):
        px, py = -TW + 2 * TW * u, TB + (TF - TB) * s
        z = at_(px, py)
        pull = np.zeros(len(px))
        for q in (-1.18, 1.18):  # creases that run from the high poles
            d = np.hypot(px - q, py - .05)
            pull += np.sin(np.arctan2(py - .05, px - q) * 11 + q) * .018 * np.exp(-((d - .45) / .45) ** 2)
        return np.stack([px, py, z + pull + .006 * noise(np.stack([px * 5, py * 5, z * 0], 1))], 1)
    sheet(roof, 230, 150, (17, 10), 'woven', lambda u, s, v: _woven(u, v[:, 1], v), .014)

    def wall(p, q, out, sd, high):
        """Cloth from the eaves p..q to the sand."""
        p, q, out = V(*p), V(*q), V(*out)

        def fn(u, s):
            o = p + (q - p) * u[:, None]
            top = at_(o[:, 0] * .996, o[:, 1] * .996) + .01
            f = (np.sin(u * high * 31 + sd) * .6 + np.sin(u * high * 53 + sd * 2) * .4) * .045 * soft(s, .02, .5)
            return o * V(1, 1, 0) + out * (.16 * s ** 1.5 + f)[:, None] + V(0, 0, 1) * np.maximum(top * (1 - s), .003 + .02 * np.abs(f))[:, None]

        def col(u, s, v):
            c = _woven(.06 + .88 * u, v[:, 2] * 1.0, v)
            z = v[:, 2]
            c = mixc(soft(.055 - np.abs(z - .62), -.004, .004), c, MADDER)
            c = mixc(soft(.012 - np.abs(np.abs(z - .62) - .080), -.003, .003), c, INDIGO)
            return mixc(.60 * soft(.26 - z + .06 * noise(v * 6), 0, .26), c, (.47, .33, .17, 1))
        sheet(fn, int(110 * high), 60, (int(8 * high) + 1, 4), 'woven', col, .012)
    wall((-TW, TB, 0), (TW, TB, 0), (0, 1, 0), 1.0, 1.7)
    wall((-TW, TB, 0), (-TW, TF + .75, 0), (-1, 0, 0), 2.0, 1.0)
    wall((TW, TB, 0), (TW, TF + .75, 0), (1, 0, 0), 3.0, 1.0)

    def valance(p, q, n):
        p, q = V(*p), V(*q)
        way = unit(q - p)
        out = np.cross(way, V(0, 0, 1))

        def fn(u, s):
            o = p + (q - p) * u[:, None]
            tooth = .150 + .075 * np.abs(np.sin(u * n * math.pi)) ** .7
            return o * V(1, 1, 0) + out * (.012 + .018 * np.sin(u * n * TAU) * s)[:, None] + V(0, 0, 1) * (at_(o[:, 0], o[:, 1]) + .012 - s * tooth)[:, None]

        def col(u, s, v):
            c = np.tile(V(*MADDER), (len(u), 1)) * (.8 + .3 * soft(noise(v * V(60, 60, 60)), -.5, .5))[:, None]
            t = np.abs((u * n * 2) % 1 - .5) * 2
            c = mixc(soft(.75 - np.abs(s - .42) * 3.6 - t, -.05, .05), c, CREAM_W)
            c = mixc(soft(.40 - np.abs(s - .42) * 3.6 - t, -.05, .05), c, INDIGO)
            c = mixc(((s > .90) | (s < .08)).astype(float), c, OCHRE)
            return c
        sheet(fn, n * 14, 22, (n * 2 + 1, 2), 'woven', col, .008)
        for i in range(n + 1):  # a tassel at each point
            o = p + (q - p) * (i / n)
            o = V(o[0], o[1], float(at_(o[0], o[1])) - .135) + out * .014
            sweep(np.stack([o, o + V(rnd(.006), 0, -.045), o + V(rnd(.01), 0, -.130)]), (.009, .017, .009), 'woven', sides=3, dense=8, par=(OCHRE, CREAM_W, INDIGO)[i % 3], rough=.002, make_low=i % 2 == 0)
    valance((TW, TF, 0), (-TW, TF, 0), 16)
    valance((-TW, TF, 0), (-TW, TF + .75, 0), 3)
    valance((TW, TF + .75, 0), (TW, TF, 0), 3)
    pole = lambda a, b, r=.036: sweep(np.stack([V(*a), (V(*a) + V(*b)) / 2 + V(rnd(.02), rnd(.02), 0), V(*b)]), (r, r * .95, r * .85), 'pole', sides=6, dense=14, par=POLE, rough=.003)
    for px in (-1.18, 1.18):
        pole((px, .05, -.02), (px, .05, 2.92), .046)
        lathe_(V(px, .05, 2.90), [(0, 0), (.040, .005), (.070, .050), (.055, .095), (.020, .125), (.012, .200), (.0, .215)], BRASS, 8)
        sweep(np.stack([V(px, .05, 2.60) + V(math.cos(a) * .075, math.sin(a) * .075, 0) for a in np.arange(12) * TAU / 12]), .022, 'woven', sides=4, dense=8, par=MADDER, closed=True)

    def guy(a, b):
        a, b = V(*a), V(*b)
        sweep(np.stack([a, (a + b) / 2 - V(0, 0, .04), b]), (.011, .011, .011), 'rope', sides=3, dense=8, par=ROPE, rough=.001)
        w = unit(V(b[0] - a[0], b[1] - a[1], 0))
        pole(b + w * .05 - V(0, 0, .03), b - w * .02 + V(0, 0, .16), .022)
    for i, (px, h) in enumerate(FRONT):
        pole((px, TF + .03, -.02), (px, TF + .03, h + .10))
        guy((px, TF, h), (px * 1.14, TF - .85, .02))
    for s in (-1, 1):
        guy((s * TW, .10, 1.28), (s * (TW + .95), .16, .02))
        guy((s * TW, TB, 1.02), (s * (TW + .60), TB + .60, .02))
        # a curtain, gathered and tied back to the pole at the end
        o = V(s * 2.16, TF + .12, 0)

        def fall(q, o=o, s=s):
            p = q - o
            z = p[:, 2]
            r = np.interp(z, (0, .10, .70, .82, 1.0, 1.62), (.20, .19, .125, .070, .120, .165))
            a = np.arctan2(p[:, 1], p[:, 0])
            lean = -s * .10 * soft(z, .85, 1.6)
            d = np.hypot((p[:, 0] - lean) / 1.25, p[:, 1])
            return np.maximum(d - r * (1 + .16 * np.sin(a * 7 + z * 1.5) + .06 * np.sin(a * 13)), np.maximum(-z, z - 1.60)) * .7

        def tint(v, o=o):
            z = v[:, 2]
            c = _woven((z / 1.7) % 1, np.arctan2(v[:, 1] - o[1], v[:, 0] - o[0]) * .35, v)
            return mixc(soft(.030 - np.abs(z - .82), -.004, .004), c, OCHRE)
        sculpt(fall, o + V(-.34, -.30, -.02), o + V(.34, .30, 1.64), 'woven', tint, 170, .012)


def cook_fire():
    """Three poles over the fire with a black kettle on a chain."""
    top = V(0, 0, 1.32)
    for i in range(3):
        a = i * TAU / 3 + .4
        f = V(math.cos(a) * .62, math.sin(a) * .62, -.02)
        sweep(np.stack([f, (f + top) / 2 + V(rnd(.015), rnd(.015), 0), top + V(math.cos(a), math.sin(a), 0) * -.10 + V(0, 0, .13)]), (.030, .028, .022), 'pole', sides=5, dense=12, par=POLE, rough=.003)
    t = np.linspace(0, TAU * 3, 40)
    sweep(np.stack([.052 * np.cos(t), .052 * np.sin(t), 1.29 + .022 * t / TAU], 1), .011, 'rope', sides=3, dense=8, par=ROPE, low_every=5)
    sweep(np.stack([V(0, 0, 1.30), V(.004, 0, 1.0), V(0, 0, .82)]), (.009, .009, .009), 'brass', sides=3, dense=6, par=(.05, .045, .04, 1))
    iron = (.052, .046, .042, 1)
    lathe_(V(0, 0, .42), [(0, 0), (.09, .004), (.17, .050), (.205, .125), (.190, .205), (.150, .245), (.165, .262), (.150, .262), (.135, .235), (0, .225)], lambda v: mixc(soft(noise(v * 14), -.2, .6), iron, (.120, .085, .060, 1)), 14)
    a = np.linspace(0, math.pi, 16)
    sweep(np.stack([.160 * np.cos(a), 0 * a, .67 + .16 * np.sin(a)], 1), .010, 'brass', sides=3, dense=6, par=iron, low_every=3)


def seats():
    """Two big cushions and a low stool with a woven seat, to sit by the fire."""
    for (px, py, a, c, d) in ((-.34, .02, .30, MADDER, OCHRE), (.36, -.06, -.35, INDIGO, CREAM_W)):
        o = V(px, py, .115)
        R = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])

        def pad(q, o=o, R=R):
            p = (q - o) @ R.T
            r = (np.abs(p[:, 0] / .30) ** 3.6 + np.abs(p[:, 1] / .30) ** 3.6) ** (1 / 3.6)
            h = .118 * np.clip(1 - r ** 2.8, 0, 1) ** .45 - .030 * np.exp(-(np.hypot(p[:, 0], p[:, 1]) / .07) ** 2)
            return np.maximum(np.abs(p[:, 2]) - h - .004 * noise(q * 16), (r - 1) * .2) * .6

        def tint(v, o=o, R=R, c=c, d=d):
            p = (v - o) @ R.T
            q = np.maximum(np.abs(p[:, 0]), np.abs(p[:, 1]))
            k = np.tile(V(*c), (len(v), 1)) * (.8 + .3 * soft(noise(v * 60), -.5, .5))[:, None]
            k = mixc(soft(.014 - np.abs(q - .215), -.003, .003), k, d)
            e = np.abs(p[:, 0]) + np.abs(p[:, 1])
            k = mixc(soft(.016 - np.abs(e - .15), -.003, .003), k, d)
            return mixc(soft(.05 - e, -.003, .003), k, d)
        sculpt(pad, o - .36, o + .36, 'woven', tint, 110, .009)
        for k in (-1, 1):
            for j in (-1, 1):
                p = o + V(k * .275, j * .275, 0) @ R
                sweep(np.stack([p, p + V(k * .03, j * .03, -.02), p + V(k * .06, j * .06, -.08)]), (.012, .017, .010), 'woven', sides=3, dense=6, par=d, make_low=False)


def tea_rug():
    """A woven rug with a border and a medallion, three cushions, a low brass tray with a pot and glasses."""
    A, B = 1.02, .70

    def lie(u, s):
        x, y = (u * 2 - 1) * A, (s * 2 - 1) * B
        return np.stack([x, y, .012 + .006 * noise(np.stack([x * 4, y * 4, 0 * x], 1)) + .030 * np.exp(-((x - .93 - .2 * y) / .06) ** 2)], 1)

    def col(u, s, v):
        x, y = np.abs(u * 2 - 1) * A, np.abs(s * 2 - 1) * B
        e = np.minimum(A - x, B - y)  # how far from the rim
        c = np.tile(V(*RED), (len(u), 1))
        d = x / .52 + y / .40
        c = mixc((np.abs(d % .5 - .25) < .10).astype(float) * (d < 1.55), c, OCHRE)
        c = mixc((d < 1.0).astype(float), c, BLUE)
        c = mixc((d < .72).astype(float), c, RED)
        c = mixc((d < .40).astype(float), c, CREAM)
        c = mixc((d < .18).astype(float), c, RED)
        t = np.where(A - x < B - y, y, x) * 9.5
        c = mixc((e < .17).astype(float), c, BLUE)
        c = mixc(((e < .15) & (e > .055) & (np.abs(t % 1 - .5) < .5 - np.abs(e - .102) * 9)).astype(float), c, CREAM)
        c = mixc((e < .040).astype(float), c, OCHRE)
        c = mixc((e < .022).astype(float), c, RED)
        return c * (V(1, 1, 1, 1) * (.85 + .25 * soft(noise(v * V(40, 160, 1)), -.5, .5))[:, None])
    sheet(lie, 190, 130, (7, 4), 'woven', col, .006, both=False)
    for i in range(40):
        for k in (-1, 1):
            p = V(k * (A - .004), -B + .02 + i * (2 * B - .04) / 39, .014)
            sweep(np.stack([p, p + V(k * .055, rnd(.012), -.006)]), (.006, .003), 'woven', sides=3, dense=4, par=CREAM, make_low=i % 4 == 0)
    for (x, y, a, c, d, tall) in ((-.62, .28, .35, OCHRE, RED, .0), (-.28, .43, -.10, BLUE, CREAM, .0), (.60, .30, .9, RED, OCHRE, .0)):
        o = V(x, y, .105 + tall)
        R = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])

        def pad(q, o=o, R=R):
            p = (q - o) @ R.T
            r = (np.abs(p[:, 0] / .235) ** 3.2 + np.abs(p[:, 1] / .165) ** 3.2) ** (1 / 3.2)
            h = .092 * np.clip(1 - r ** 2.6, 0, 1) ** .55
            return np.maximum(np.abs(p[:, 2]) - h - .004 * noise(q * 16), (r - 1) * .16) * .6

        def tint(v, o=o, R=R, c=c, d=d):
            p = (v - o) @ R.T
            t = (np.abs(p[:, 0]) * 11) % 1
            k = mixc((t < .30).astype(float), V(*c), V(*d))
            return mixc((np.abs(np.abs(p[:, 0]) - .13) < .012).astype(float), k, CREAM)
        sculpt(pad, o - .30, o + .30, 'woven', tint, 90, .008)
        for k in (-1, 1):
            for j in (-1, 1):
                p = o + V(k * .215, j * .150, 0) @ R
                sweep(np.stack([p, p + V(k * .03, j * .03, -.02), p + V(k * .055, j * .055, -.075)]), (.010, .014, .008), 'woven', sides=3, dense=6, par=d, make_low=False)
    t = V(.10, -.08, 0)
    turned = [(.0, .055), (.27, .058), (.285, .080), (.292, .082), (.285, .066), (.10, .050), (.09, .012), (.0, .012)]
    lathe_(t, turned, BRASS, 16)
    pot = t + V(-.06, .05, .062)
    lathe_(pot, [(0, .0), (.055, .0), (.082, .035), (.086, .065), (.060, .110), (.036, .128), (.040, .134), (.030, .150), (.010, .172), (.010, .184), (.0, .190)], BRASS, 12)
    sweep(np.stack([pot + V(.070, 0, .040), pot + V(.125, 0, .075), pot + V(.150, 0, .135)]), (.018, .011, .008), 'brass', sides=4, dense=8, par=BRASS)
    sweep(np.stack([pot + V(-.070, 0, .100), pot + V(-.125, 0, .105), pot + V(-.130, 0, .050), pot + V(-.078, 0, .035)]), (.008, .009, .009, .008), 'brass', sides=3, dense=8, par=BRASS_D)
    for i, (x, y) in enumerate(((.12, .02), (.09, -.10), (-.03, -.14))):
        lathe_(t + V(x, y, .058), [(0, .0), (.020, .0), (.021, .016), (.027, .055), (.024, .055), (.019, .020), (0, .018)], ((.10, .26, .20, 1), (.34, .10, .05, 1), (.08, .16, .30, 1))[i], 7)


def lathe_(o, rz, par, sides, kind='brass'):
    """Turned on a wheel: a line of (radius, height) round an upright line through o."""
    def spin(rz, n):
        a = np.arange(n + 1) * TAU / n
        v = np.concatenate([np.stack([V(*o)[0] + r * np.cos(a), V(*o)[1] + r * np.sin(a), np.full(n + 1, V(*o)[2] + z)], 1) for r, z in rz])
        f = grid(len(rz), n + 1)
        return v, f
    fine = []
    for (r0, z0), (r1, z1) in zip(rz[:-1], rz[1:]):
        k = max(1, int(math.hypot(r1 - r0, z1 - z0) / .012))
        fine += [(r0 + (r1 - r0) * j / k, z0 + (z1 - z0) * j / k) for j in range(k)]
    v, f = spin(fine + [rz[-1]], 48)
    mid = v - V(*o) - V(0, 0, np.mean([z for _, z in rz]))
    f = f if (normals(v, f) * mid).sum(1).mean() > 0 else [q[::-1] for q in f]
    put(kind, v, f, v, par if np.ndim(par) == 1 or isinstance(par, tuple) else par(v))
    v, f = spin(rz, sides)
    mid = v - V(*o) - V(0, 0, np.mean([z for _, z in rz]))
    f = f if (normals(v, f) * mid).sum(1).mean() > 0 else [q[::-1] for q in f]
    low(v, f, True)


def jar(o, h, r, seed):
    """A water jar of red clay with a painted band."""
    def tint(v):
        z = (v[:, 2] - o[2]) / h
        c = mixc(soft(noise(v * 11 + seed), -.5, .5), CLAY_A, CLAY_B)
        t = np.arctan2(v[:, 1] - o[1], v[:, 0] - o[0]) / TAU * 14
        c = mixc(((np.abs(z - .60) < .055) & (np.abs(t % 1 - .5) * .22 > np.abs(z - .60))).astype(float), c, CREAM)
        return mixc((np.abs(np.abs(z - .60) - .070) < .010).astype(float), c, BLACK)
    lathe_(o, [(0, 0), (r * .50, 0), (r * .92, h * .28), (r, h * .50), (r * .82, h * .70), (r * .42, h * .84), (r * .38, h * .92), (r * .52, h), (r * .40, h * .98), (r * .30, h * .86), (0, h * .80)], tint, 11, 'clay')


def packs():
    """What a camel has carried: two woven saddle bags, a rolled blanket, a crate's worth of goods under cloth, three water jars."""
    for i, (x, y, a, w, h, sd) in enumerate(((-.36, .06, .20, .30, .40, .11), (.12, .26, -.25, .27, .36, .53))):
        o = V(x, y, 0)
        R = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])

        def bag(q, o=o, R=R, w=w, h=h):
            p = (q - o) @ R.T
            z = p[:, 2] / h
            fat = 1 + .16 * np.sin(np.clip(z, 0, 1) * math.pi) - .22 * soft(z, .72, 1.05)
            r = (np.abs(p[:, 0] / (w * fat)) ** 4 + np.abs(p[:, 1] / (.17 * fat)) ** 3) ** (1 / 3.5)
            top = h * (1 + .06 * np.sin(p[:, 0] * 12)) - p[:, 2]
            return np.maximum(np.maximum((r - 1) * .15, -top), -p[:, 2] - .01) * .75 + .006 * noise(q * 13) + .003 * np.sin(p[:, 2] * 90) * 0

        def tint(v, o=o, R=R, h=h, sd=sd):
            p = (v - o) @ R.T
            c = stripes(p[:, 2] / h * .999, 2, sd)
            k = np.abs((p[:, 0] * 9) % 1 - .5)
            z = (p[:, 2] / h * 2 + sd) % 1
            return mixc(((z > .55) & (z < .90) & (k * .5 > np.abs(z - .725) * 1.4)).astype(float), c, BLUE)
        sculpt(bag, o + V(-.46, -.34, -.03), o + V(.46, .34, h + .08), 'woven', tint, 150, .0095)
        for k in range(9):
            p = o + V(-w * .85 + k * w * .21, -.185, .05) @ R
            sweep(np.stack([p, p + V(0, -.012, -.055)]), (.010, .013), 'woven', sides=3, dense=5, par=(RED, OCHRE, BLUE)[k % 3], make_low=False)
    c0, c1 = V(-.20, -.30, .105), V(.34, -.40, .105)  # the rolled blanket
    w = unit(c1 - c0)

    def roll(q):
        p = q - c0
        s = p @ w
        r = np.linalg.norm(p - s[:, None] * w, axis=1)
        tie = np.minimum(np.abs(s - .12), np.abs(s - .43))
        return np.maximum(r - .100 + .016 * np.exp(-(tie / .022) ** 2) - .004 * noise(q * 20), np.abs(s - .275) - .275) * .85

    def tint(v):
        p = v - c0
        s = p @ w
        r = np.linalg.norm(p - s[:, None] * w, axis=1)
        a = np.arctan2(p[:, 2], p @ np.cross(w, V(0, 0, 1)))
        c = stripes(s * 1.0, 3.4, .1)
        end = (np.abs(s - .275) > .262).astype(float)
        return mixc(end * ((r / .1 * 4 + a / TAU) % 1 < .3), c, BLACK)
    sculpt(roll, np.minimum(c0, c1) - .13, np.maximum(c0, c1) + .13, 'woven', tint, 90, .008)
    for s in (.12, .43):
        p = c0 + w * s
        x = np.cross(w, V(0, 0, 1))
        t = np.arange(12) * TAU / 12
        sweep(p + np.outer(np.cos(t), x) * .092 + np.outer(np.sin(t), V(0, 0, 1)) * .092, .008, 'rope', sides=3, dense=6, par=ROPE, closed=True, make_low=False)
    jar(V(.58, .10, 0), .58, .175, 1.0)
    jar(V(.66, -.24, 0), .42, .135, 4.0)
    jar(V(.42, -.10, 0), .34, .110, 7.0)


def palm_lantern():
    """A pierced brass lantern on a chain, 0.55 high; its foot at nought, hung from the top."""
    def ribs(v):
        a = np.arctan2(v[:, 1], v[:, 0]) / TAU * 8
        z = v[:, 2]
        glass = ((np.abs(a % 1 - .5) < .34) & (z > .085) & (z < .235)).astype(float)
        return mixc(glass, mixc(soft(noise(v * 30), -.4, .4), BRASS_D, BRASS), (1.0, .52, .13, 1))
    lathe_(V(0, 0, 0), [(0, 0), (.030, .012), (.055, .045), (.105, .075), (.128, .150), (.112, .240), (.128, .250), (.090, .305), (.040, .345), (.028, .365), (.012, .378), (0, .380)], ribs, 10)
    t = np.arange(10) * TAU / 10
    for i in range(5):
        c = V(0, 0, .395 + i * .034)
        x = V(1, 0, 0) if i % 2 else V(0, 1, 0)
        sweep(c + np.outer(np.cos(t), x) * .013 + np.outer(np.sin(t), V(0, 0, 1)) * .022, .0045, 'brass', sides=3, dense=5, par=BRASS_D, closed=True, make_low=False)
    sweep(np.stack([V(0, 0, .37), V(0, 0, .56)]), (.007, .007), 'brass', sides=3, dense=4, par=BRASS_D)


CARAVAN = ['nomad_tent', 'tea_rug', 'packs', 'palm_lantern', 'cook_fire', 'seats']
home.OTHER.update({n: globals()[n] for n in CARAVAN})
_t = small._t
PAINT = {**forage.PAINT, 'woven': _t(rough=.92, mottle=.28, grain=(150, 150, 150), bump=.0022, dark='#1a100a', rub=.12, soil=.45), 'pole': _t(rough=.80, mottle=.45, grain=(60, 60, 12), bump=.003, dark='#1c110a', rub=.3, soil=.5),
         'rope': _t(rough=.90, mottle=.4, grain=(80, 80, 80), bump=.002, dark='#2a1d10', soil=.4), 'brass': _t(rough=.30, mottle=.30, grain=(40, 40, 40), bump=.0008, dark='#2a1606', rub=.40, soil=.5),
         'clay': _t(rough=.78, mottle=.35, grain=(36, 36, 36), bump=.0018, dark='#2c0f06', rub=.25, soil=.45)}


def wide():
    home.GRID = 8.0  # (the tent's ropes reach far)
    lay(CARAVAN)


THINGS = {'caravan': {'make': wide, 'poses': poses(CARAVAN), 'seed': 171, **{**wild._all, 'paint': PAINT, 'tile': 2048, 'half': True}}}
