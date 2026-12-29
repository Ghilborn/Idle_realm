"""Wild plants to gather (S4-11): a low bush of wild berries, a troop of chanterelles, an aloe in flower. Modelled about four times life size, one tile, 'wild'."""
import math
import numpy as np
from shapes import *
import shapes
import home
import small
from home import V, at, lay, poses
from small import sculpt, thin, ell, pill, blend, mixc, soft, TAU


def frame_(way, up=(0, 0, 1)):
    """Columns: across, along, out of the face of a leaf that points along `way`."""
    y = unit(V(*way))
    x = np.cross(y, V(*up))
    x = unit(x if np.linalg.norm(x) > .05 else V(1, 0, 0))
    return np.stack([x, y, np.cross(x, y)], 1)


def leaf(p, way, long, wide, tone=0.0, droop=.25, teeth=9, n=26, m=13, turn=0.0, lows=3):
    """A leaf with a folded midrib, veins and a toothed edge, both sides; light: a folded strip."""
    F = frame_(way)
    if turn:
        c, s = math.cos(turn), math.sin(turn)
        F = np.stack([F[:, 0] * c + F[:, 2] * s, F[:, 1], F[:, 2] * c - F[:, 0] * s], 1)
    curl_ = rnd(.10)

    def sheet(n, m, fine):
        t, w = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(-1, 1, m), n)
        half = wide / 2 * np.clip(np.sin(np.pi * np.clip(t * .94 + .03, 0, 1) ** .80), 0, 1) ** .85
        if fine:
            half = half * (1 + .13 * np.abs(((t * teeth) % 1) - .15) * np.abs(w) ** 3)
        y = t * long
        z = -droop * long * t ** 2 + .22 * np.abs(w) * half + curl_ * long * t * w * .5
        if fine:
            vein = np.exp(-(((t * 7 - np.abs(w) * 1.1) % 1 - .5) / .16) ** 2)
            z = z + .030 * long * (1 - vein) * np.abs(w) * (1 - np.abs(w)) - .012 * long * np.exp(-(w / .09) ** 2)
        return V(*p) + (F[:, 0] * (w * half)[:, None] + F[:, 1] * y[:, None] + F[:, 2] * z[:, None]), t, w
    v, t, w = sheet(n, m, True)
    f = grid(n, m)
    N = normals(v, f)
    f = f if (N @ F[:, 2]).mean() > 0 else [q[::-1] for q in f]
    N = normals(v, f)
    a, b, c = (.014, .042, .022, 1), (.052, .125, .056, 1), (.20, .24, .085, 1)
    col = mixc(soft(t * .5 + np.abs(w) * .4 + tone, .0, 1.0), a, b)
    col = col + (V(*c) - col) * (np.clip(np.exp(-(w / .07) ** 2) * .55 + max(0, tone - .25) * np.abs(w) ** 3 * 1.6, 0, 1))[:, None]
    put('leafy', v, f, v, col)
    put('leafy', v - N * .006, [q[::-1] for q in f], v, col * V(.72, .80, .72, 1))
    v, _, _ = sheet(lows, 3, False)
    f = grid(lows, 3)
    N = normals(v, f)
    low(v, f if (N @ F[:, 2]).mean() > 0 else [q[::-1] for q in f], True)


def berry(p, r, ripe):
    """A bramble berry: a heap of drops round a core."""
    n = 26
    k = np.arange(n) + .5
    z, a = 1 - 2 * k / n, k * 2.39996
    s = np.sqrt(1 - z * z)
    c = np.stack([s * np.cos(a), s * np.sin(a), z * 1.12], 1) * r * .74
    col = [(.52, .020, .018, 1), (.085, .006, .030, 1), (.55, .10, .040, 1)][ripe]
    sculpt(lambda q: np.min(np.linalg.norm((q - V(*p))[:, None] - c[None], axis=2), axis=1) - r * .36, V(*p) - r * 1.35, V(*p) + r * 1.35, 'drop', col, 20, r * .085)


def wild_berries():
    """An arching bramble: five canes with leaves in threes, clusters of red and black berries among them, a dead cane, leaf litter at its foot."""
    g = np.random.default_rng(5)
    spots = []
    for i in range(11):
        a = i * TAU / 11 + rnd(.16)
        e = V(math.cos(a), math.sin(a), 0)
        far, high = ((.62 + rnd(.05), .46 + rnd(.06)), (.44 + rnd(.05), .62 + rnd(.06)), (.22 + rnd(.05), .72 + rnd(.06)))[i % 3]
        t = np.linspace(0, 1, 15)[:, None]
        cane = e * .07 + e * (far * t ** 1.25) + V(0, 0, 1) * (high * 1.9 * t * (1 - .50 * t))
        cane += V(-e[1], e[0], 0) * (.05 * np.sin(t * 4 + i))
        sweep(cane, np.linspace(.020, .009, 15), 'cane', sides=3, dense=8, low_every=5, par=(.13, .055, .030, 1), rough=.002)
        for j, tt in enumerate((.34, .50, .64, .78, .90, 1.0)):
            p = np.array([np.interp(tt, t[:, 0], cane[:, d]) for d in range(3)])
            spots.append((p, e, tt))
            side = -1 if j % 2 else 1
            for q, big in ((0, 1.0), (.95, .80), (-.95, .80)):
                b = a + side * .85 * (tt < 1) + q + rnd(.18)
                way = V(math.cos(b), math.sin(b), .16 + rnd(.22))
                leaf(p + V(0, 0, .015), way, (.215 + rnd(.03)) * big, .170 * big, tone=rnd(.30), droop=.28 + rnd(.12), turn=rnd(.35))
    for i in range(16):  # (the crown closes over the canes)
        a = i * 2.4
        r = .04 + .022 * i
        leaf(V(r * math.cos(a), r * math.sin(a), .74 - .55 * r), V(math.cos(a + .3), math.sin(a + .3), .30 - r * .5), .23, .18, tone=.10 + rnd(.2), droop=.25, turn=rnd(.3))
    for i, (p, e, tt) in enumerate(spots):
        if tt == .90 or (tt == .64 and i % 2):
            for k in range(3):
                c = rnd(math.pi)
                b = p + e * (.07 + .02 * k) + V(math.cos(c) * .055, math.sin(c) * .055, .075 + .020 * k)
                berry(b, .047 + rnd(.006), (0, 1, 0, 1, 1, 2)[g.integers(6)])
    for i in range(7):
        a = i * TAU / 7 + .4
        leaf(V(.30 * math.cos(a), .30 * math.sin(a), .020), V(math.cos(a), math.sin(a), .04), .22, .17, tone=.55 + rnd(.15), droop=.02, turn=rnd(.2))


def cap(p, r, h, lean, seed, wavy=.12):
    """One chanterelle: a trumpet with ridges that run down its stalk, a wavy rolled edge and a dimple."""
    F = frame_((lean[0], lean[1], 1), (0, 1, .01))
    M = np.stack([F[:, 0], np.cross(F[:, 1], F[:, 0]), F[:, 1]], 1)

    def trumpet(q, fine=True):
        o = (q - V(*p)) @ M
        a, d, z = np.arctan2(o[:, 1], o[:, 0]), np.hypot(o[:, 0], o[:, 1]), o[:, 2] / h
        wave_ = np.sin(a * 3 + seed) * .6 + np.sin(a * 5 + seed * 2.3) * .4
        top = 1 + wavy * wave_ * (d / r) ** 2 - .30 * np.exp(-(d / (r * .45)) ** 2) - .16 * np.clip(d / r - .78, 0, 1) ** 1.2 * 3
        zz = np.clip(z, 0, 1)
        out = r * (.20 + .06 * (1 - zz) ** 3 + .80 * zz ** 3.0) * (1 + .10 * wave_ * zz ** 2)
        gill = np.abs(np.sin(a * 13 + np.sin(zz * 5) * .5)) ** .6
        out = out - fine * r * .050 * (1 - gill) * soft(zz, .22, .55)
        return np.maximum(np.maximum((d - out) * .52, (z - top) * h * .75), -o[:, 2])

    def colour(v):
        o = (v - V(*p)) @ M
        d, z = np.hypot(o[:, 0], o[:, 1]) / r, o[:, 2] / h
        c = mixc(soft(z, .05, .75), (.66, .43, .16, 1), (.72, .310, .028, 1))
        c = c + (V(.50, .165, .010, 1) - c) * (np.exp(-(d / .4) ** 2) * (z > .6) * .7)[:, None]
        return c + (V(.80, .47, .11, 1) - c) * (soft(d, .82, 1.05) * .6)[:, None]
    e = r * 1.35
    sculpt(trumpet, (p[0] - e - abs(lean[0]) * h, p[1] - e - abs(lean[1]) * h, -.01), (p[0] + e + abs(lean[0]) * h, p[1] + e + abs(lean[1]) * h, p[2] + h * 1.35), 'mushroom', colour, int(56 + 190 * r), .0075)


def chanterelle():
    """A troop of eight, big and small, among fallen leaves."""
    for i, (x, y, r, h, lx, ly) in enumerate(((-.12, .10, .30, .56, -.10, .05), (.28, -.02, .25, .46, .20, -.05), (-.10, -.30, .21, .34, -.10, -.22), (-.46, -.08, .17, .28, -.25, 0), (.24, .38, .19, .36, .12, .20), (.13, -.44, .11, .17, .1, -.2), (.52, -.27, .13, .22, .25, -.1), (-.36, .42, .12, .20, -.1, .2))):
        cap((x, y, 0), r, h, (lx, ly), i * 1.7 + .4)
    for x, y, a, tone in ((-.62, -.40, 2.6, .6), (.55, .22, .4, .7), (.02, .62, 1.9, .55), (.30, -.66, -1.2, .65)):
        leaf(V(x, y, .020), V(math.cos(a), math.sin(a), .10), .26, .19, tone=tone, droop=.10, turn=rnd(.3))


def aloe():
    """A rosette of thick leaves with thorned edges, red at the tips, a flower stalk with hanging bells."""
    n = 21
    for i in range(n):
        a = i * 2.39996
        k = i / (n - 1)  # 0 outside, 1 the heart
        L, lift = .78 - .26 * k + rnd(.03), math.radians(20 + 58 * k)
        e, x = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        wide, sway = .098 - .030 * k, rnd(.09)

        def mid(t):
            b = lift + .60 * (t - .15)
            return e * (.05 + L * t * np.cos(b))[:, None] + V(0, 0, 1) * (.02 + .05 * k + L * t * np.sin(b))[:, None] + x * (sway * t ** 2)[:, None]

        def body(nt, na, fine):
            t, c = np.repeat(np.linspace(0, 1, nt), na), np.tile(np.arange(na) * TAU / na, nt)
            m = mid(t)
            d = unit(mid(t + .01) - m)
            up = np.cross(np.broadcast_to(x, d.shape), d)
            up = up * np.where(up[:, 2:3] < 0, -1, 1)
            r = wide * np.clip(1 - t, 0, 1) ** .62 * (.80 + .35 * np.sin(np.pi * np.clip(t * 1.5 + .2, 0, 1)))
            u, z = np.cos(c), np.sin(c)
            flat = np.where(z > 0, .10 - .20 * (1 - u * u), .52)  # (hollow above, round below)
            v = m + x * (u * r)[:, None] + up * ((np.where(z > 0, .06 - .26 * (1 - u * u) * (1 - t), z * .55)) * r)[:, None]
            if fine:
                th = (np.abs(((t * 15) % 1) - .5) < .17) * (np.abs(u) > .97) * (t < .95)
                v = v + (x * np.sign(u)[:, None] + d * .5) * (th * .020)[:, None]
            return v, t, u, z
        v, t, u, z = body(74, 28, True)
        f = grid(74, 28, wrap_v=True)
        N = normals(v, f)
        f = f if (N * (v - mid(t))).sum() > 0 else [q[::-1] for q in f]
        spot = np.clip(noise(v * (42, 42, 42)) * 3 - 1.1, 0, 1) * (t < .75)
        c = mixc(soft(t + .12 * noise(v * 9), .0, .95), (.115, .200, .095, 1), (.165, .235, .080, 1))
        c = c + (V(.40, .46, .30, 1) - c) * (spot * .55)[:, None]
        c = c + (V(.42, .105, .035, 1) - c) * np.clip(soft(t, .80, 1.0) * .8 + (np.abs(u) > .95) * .45, 0, 1)[:, None]
        put('juicy', v, f, v, c)
        v, t, _, _ = body(5, 4, False)
        f = grid(5, 4, wrap_v=True)
        f = f if (normals(v, f) * (v - mid(t))).sum() > 0 else [q[::-1] for q in f]
        low(v, f, True)
    t = np.linspace(0, 1, 16)[:, None]
    stalk = V(0, 0, .12) + V(.10, -.05, 1.22) * t + V(.05, .03, 0) * np.sin(t * 3)
    sweep(stalk, np.linspace(.024, .013, 16), 'cane', sides=4, dense=10, low_every=4, par=(.20, .16, .060, 1), rough=.001)
    for i in range(30):
        k = i / 29
        a, h = i * 2.39996, .60 + .40 * k
        p = np.array([np.interp(h, t[:, 0], stalk[:, d]) for d in range(3)])
        e = V(math.cos(a), math.sin(a), 0)
        long, r = .150 - .085 * k, .027 - .012 * k
        q0, q1 = p + e * .030, p + e * (.050 + long * .55) + V(0, 0, (-.80 + 1.5 * k ** 3) * long)

        def paint_(v, q0=q0, q1=q1, k=k):
            s = np.clip((v - q0) @ (q1 - q0) / ((q1 - q0) @ (q1 - q0)), 0, 1)
            return mixc(soft(s, .3, 1), (.62, .110, .018, 1), (.72, .36, .050, 1) if k < .75 else (.45, .20, .05, 1))
        sculpt(lambda q, q0=q0, q1=q1: pill(q, q0, q1, r * .75, r) + .0015 * np.sin(q[:, 0] * 260), np.minimum(q0, q1) - .05, np.maximum(q0, q1) + .05, 'petal', paint_, 10, .0055)


WILD = ['wild_berries', 'chanterelle', 'aloe']
home.OTHER.update({n: globals()[n] for n in WILD})
_t = small._t
PAINT = {**small.PAINT, 'leafy': _t(rough=.62, mottle=.30, grain=(50, 50, 50), bump=.0010, dark='#0c1206', soil=.35), 'drop': _t(rough=.20, mottle=.25, bump=.0003, soil=.5), 'cane': _t(rough=.8, mottle=.5, grain=(30, 30, 8), bump=.002),
         'mushroom': _t(rough=.55, mottle=.30, grain=(20, 20, 60), bump=.0012, dark='#4a2006', soil=.7), 'mossy': _t(rough=.95, mottle=.8, grain=(70, 70, 70), bump=.006, dark='#0e1206'), 'juicy': _t(rough=.42, mottle=.22, bump=.0008, dark='#10180c', soil=.55)}
_all = {**small._all, 'tile': 1536, 'paint': PAINT, 'reach': .055, 'cage': .024, 'shade': .30, 'step': .009, 'floor': False}
THINGS = {'wild': {'make': lambda: lay(WILD), 'poses': poses(WILD), 'seed': 101, **_all}}
