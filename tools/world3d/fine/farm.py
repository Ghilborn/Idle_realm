"""The owner's six outdoor models made anew as finished assets (28 December: "pretty low quality ... clean them up to our new standard"): hay bale, two
troughs, wood pile, heap of nets, coil of rope. Same names, sizes and ideas as his; units and helpers as in yard.py; fronts look to -y."""
import math
import numpy as np
import firewood
import shapes
from shapes import RNG, at, fbm, grid, lathe, low, nail, noise, normals, plank, put, rnd, sweep, unit
from yard import wrap

V = lambda *a: np.array(a, float)


def blades(at_, way, out, long, wide, kind='hay', bow=.10, tones=(-.6, .6), segs=4):
    """Many straws at once, only in the dense mesh: flat strips with a ridge, from their middles `at_` along `way`, lying on what looks `out`."""
    n = len(at_)
    way = unit(np.asarray(way, float))
    side = unit(np.cross(out, way))
    t = np.linspace(-1, 1, segs + 1)
    L, W = np.broadcast_to(long, n) / 2, np.broadcast_to(wide, n) / 2
    b, b2 = RNG[0].uniform(-bow, bow, n) * L, RNG[0].uniform(-.2, 1, n) * bow * L * .6
    rows = []
    for k in t:
        c = at_ + way * (L * k)[:, None] + side * (b * (1 - k * k))[:, None] + out * (b2 * (1 - k * k))[:, None]
        for s, h in ((-1, 0), (0, .5), (1, 0)):
            rows.append(c + side * (W * s * (1 - .5 * abs(k) ** 3))[:, None] + out * (W * h)[:, None])
    v = np.stack(rows, 1).reshape(-1, 3)
    m = 3 * (segs + 1)
    f = [[i * m + r * 3 + j, i * m + r * 3 + j + 1, i * m + r * 3 + j + 4, i * m + r * 3 + j + 3] for i in range(n) for r in range(segs) for j in (0, 1)]
    par = np.zeros((n * m, 4))
    par[:, 0], par[:, 1], par[:, 3] = np.repeat(RNG[0].uniform(*tones, n), m), .5, .5
    put(kind, v, f, v + np.repeat(RNG[0].uniform(0, 40, (n, 3)), m, 0), par)


def tuft(p, way, n=3, long=.10, spread=.5):
    """A few straws that stick out: in both meshes, for the outline."""
    way = unit(way)
    for _ in range(n):
        d = unit(way + V(rnd(spread), rnd(spread), rnd(spread)))
        t = np.linspace(0, 1, 5)[:, None]
        sweep(p - d * .02 + d * t * long * rnd(.7, 1.3) + V(0, 0, -.25 * long) * t * t, np.linspace(.0042, .0018, 5), 'hay', sides=3, dense=5, low_every=2, par=(rnd(.5), .5, 0, .5), rough=0)


# ---- hay ---------------------------------------------------------------------------------------------------------------------
def hay_bale():
    """A pressed bale: straw in flakes from end to end, two cords that cut into it, loose ends all round."""
    a, b, h = .355, .490, .490  # half its width, half its length, its height
    cords = (-.21, .22)

    def body(d, u, w, fine):
        """A place on the side that looks to d: u, w in -1..1."""
        d = V(*d)
        s1 = unit(np.cross((0, 0, 1.), d)) if abs(d[2]) < .5 else V(1, 0, 0)
        s2 = np.cross(d, s1)
        q = d + np.outer(u, s1) + np.outer(w, s2)
        r = .20  # worn corners
        big = np.max(np.abs(q), axis=1)
        inner = np.clip(q, -1 + r, 1 - r)
        q = inner + unit(q - inner) * r * np.minimum(1, np.linalg.norm(q - inner, axis=1) / r)[:, None]
        v = q * (a, b, h / 2)
        y = v[:, 1]
        v = v * (1 + .035 * (1 - (y / b) ** 2))[:, None] ** (1, 0, 1)
        dig = sum(np.exp(-((y - c) / .030) ** 2) for c in cords)
        v = v * (1 - .040 * dig)[:, None] ** (1, 0, 1)
        n = unit(v / (a * a, b * b, h * h / 4))
        v = v + n * (.016 * noise(v * 5 + 3))[:, None]
        if fine:
            flake = np.abs(((y + .012 * noise(v * 9)) / .105) % 1 - .5) * 2
            v = v + n * (.010 * noise(v * (22, 22, 60)) - .012 * np.clip(1 - (1 - flake) / .16, 0, 1) * (abs(d[1]) < .5))[:, None]
        return v + (0, 0, h / 2), n
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        k = 74
        g = np.linspace(-1, 1, k)
        v, n = body(d, np.repeat(g, k), np.tile(g, k), True)
        flip = (np.cross(v[k] - v[0], v[1] - v[0]) @ V(*d)) > 0
        put('hay', v, grid(k, k, flip=flip), v, (-.25, .5, 0, .5))
        g = np.array([-1, -.88, -.36, .36, .88, 1])
        lv, _ = body(d, np.repeat(g, 6), np.tile(g, 6), False)
        if d[2] >= 0:
            low(lv, grid(6, 6, flip=flip), True)
        else:
            continue
        m = int(2600 * (1 if abs(d[1]) < .5 else .75))
        u, w = RNG[0].uniform(-1, 1, m), RNG[0].uniform(-1, 1, m)
        p, n = body(d, u, w, True)
        turn = RNG[0].normal(0, .34 if abs(d[1]) < .5 else 1.4, m)
        base = V(0, 0, 1) if abs(d[0]) > .5 else V(1, 0, 0)
        e1 = unit(base - n * (n @ base)[:, None])
        e2 = np.cross(n, e1)
        way = e1 * np.cos(turn)[:, None] + e2 * np.sin(turn)[:, None]
        way += n * RNG[0].uniform(-.05, .10, m)[:, None]
        blades(p + n * RNG[0].uniform(.000, .010, m)[:, None], way, n, RNG[0].uniform(.05, .15, m), RNG[0].uniform(.0060, .0115, m), tones=(-.8, .8))
    for c in cords:  # the cords: round it, over the straw
        t = np.linspace(0, math.tau, 60, endpoint=False)
        q = np.stack([np.cos(t), 0 * t, np.sin(t)], 1)
        q /= np.max(np.abs(q), axis=1)[:, None]
        q = np.where(np.abs(q) > .9, np.sign(q) * (.93 + .07 * np.sqrt(np.clip(1 - ((np.min(np.where(np.abs(q) > 1e-9, np.abs(q), 1), axis=1)[:, None] - .85) / .15).clip(0, 1) ** 2, 0, 1))), q)
        path = np.stack([q[:, 0] * a * 1.008, c + .006 * np.sin(t * 3), h / 2 + q[:, 2] * h / 2 * 1.008], 1)
        sweep(path, .0125, 'cord', sides=4, dense=12, strands=2, twist=160, closed=True, low_every=4, par=(rnd(.2), .5, 0, .6))
        for s in (-1, 1):  # the knot and its ends
            sweep(V(-a * .3 + s * .012, c, h * 1.004) + np.outer(np.linspace(0, 1, 6), (s * .055, -.045, .004)) + np.outer(np.sin(np.linspace(0, 3, 6)), (0, 0, .012)), .008, 'cord', sides=3, dense=9, low_every=5, strands=2, twist=160)
    for _ in range(26):  # what sticks out
        d = [(1, 0, 0), (0, -1, 0), (0, 0, 1), (-1, 0, 0), (0, 1, 0), (1, 0, 0), (0, -1, 0)][_ % 7]
        e = rnd(1) > 0
        u, w = (V(np.sign(rnd(1)) * rnd(.80, .98)), V(rnd(.9))) if e else (V(rnd(.9)), V(np.sign(rnd(1)) * rnd(.80, .98)))
        p, n = body(d, u, w, False)
        tuft(p[0], n[0] + V(rnd(.6), rnd(.6), rnd(.5)), n=2, long=.075)


def heap(rx, ry, z0, high, edge, seed=0.0, n=700):
    """Hay lying in something: a soft mound, blades every way, some over the edge. edge(x, y) -> how far inside (0 at the rim)."""
    def top(x, y, fine):
        k = np.clip(1 - np.maximum(np.abs(x) / rx, np.abs(y) / ry) ** 2.4, 0, 1)
        v = np.stack([x, y, z0 + high * (k ** .7) * (1 + .32 * noise(np.stack([x * 4 + seed, y * 4, 0 * x], 1)))], 1)
        if fine:
            v[:, 2] += .010 * noise(v * 30)
        return v
    g, e = np.linspace(-1, 1, 90), np.linspace(-1, 1, 34)
    v = top(np.repeat(g, 34) * rx, np.tile(e, 90) * ry, True)
    put('hay', v, grid(90, 34, flip=True), v, (-.25, .5, 0, .5))
    g, e = np.linspace(-1, 1, 13), np.linspace(-1, 1, 6)
    low(top(np.repeat(g, 6) * rx, np.tile(e, 13) * ry, False) + (0, 0, .008), grid(13, 6, flip=True), True)
    x, y = RNG[0].uniform(-.97, .97, n) * rx, RNG[0].uniform(-.95, .95, n) * ry
    p = top(x, y, True)
    nn = unit(np.stack([-(top(x + .01, y, False) - p)[:, 2] * 30, -(top(x, y + .01, False) - p)[:, 2] * 30, np.ones(n)], 1) + (0, 0, 1.5))
    t = RNG[0].uniform(0, math.pi, n)
    w = np.stack([np.cos(t), np.sin(t), RNG[0].uniform(-.05, .08, n)], 1)
    w = w - nn * (w * nn).sum(1)[:, None]
    blades(p + nn * RNG[0].uniform(0, .014, n)[:, None], w, nn, RNG[0].uniform(.07, .17, n), RNG[0].uniform(.007, .013, n), bow=.12, tones=(-.8, .8))
    return top


# ---- troughs -----------------------------------------------------------------------------------------------------------------
def strap(points, out, wide=.045, thick=.007, lo=None):
    """A flat iron band along a line of points; `out`: which way it looks at each."""
    p, o = np.asarray(points, float), unit(np.asarray(out, float))
    t = unit(np.gradient(p, axis=0))
    s = np.cross(t, o)

    def ribbon(idx, prof):
        return np.concatenate([[p[i] + s[i] * u * wide / 2 + o[i] * h for u, h in prof] for i in idx])
    prof = [(-1, -.004), (-1, thick * .7), (-.86, thick), (-.4, thick), (0, thick), (.4, thick), (.86, thick), (1, thick * .7), (1, -.004)]
    v = ribbon(range(len(p)), prof)
    v = v + np.repeat(o, len(prof), 0) * (.0010 * noise(v * 45))[:, None]
    f = grid(len(p), len(prof))
    n = np.cross(v[f[4][1]] - v[f[4][0]], v[f[4][3]] - v[f[4][0]]) @ o[0]
    put('iron', v, f if n > 0 else [q[::-1] for q in f], v + rnd(20), (rnd(.2), .5, 0, .8))
    prof = [(-1, -.004), (-1, thick), (1, thick), (1, -.004)]
    f = grid(len(p) if lo is None else len(lo), 4)
    low(ribbon(range(len(p)) if lo is None else lo, prof), f if n > 0 else [q[::-1] for q in f])


def trough_feed():
    with at((0, 0, 0), np.array([(0, -1., 0), (1., 0, 0), (0, 0, 1.)])):  # (it lies along y, as his did)
        manger()


def manger():
    """A manger: two boards to a side, sloping out, thick ends, on two crossed trestles with pegs, straps round it, full of hay."""
    L, z0, z1, w0, w1 = .74, .30, .665, .125, .275  # half its length; foot and rim: height and half width
    lean_ = unit(V(0, w1 - w0, z1 - z0))
    for s in (-1, 1):
        for i, (k0, k1) in enumerate(((0, .49), (.51, 1.0))):
            k = (k0 + k1) / 2
            y, z = w0 + (w1 - w0) * k, z0 + (z1 - z0) * k
            wide = math.hypot(w1 - w0, z1 - z0) * (k1 - k0)
            plank((-L + rnd(.012), s * y, z + rnd(.002)), (L + rnd(.012), s * y, z), wide, .032, up=(0, s * lean_[2], -lean_[1]), tone=rnd(.35), age=.35 + rnd(.25), wear=1.0, chips=.35, segs=4, split=.45, bend=(rnd(.004), .004), cuts=(rnd(.03), rnd(.03)))
        plank((-L - .012, s * (w1 + .012), z1 + .012), (L + .012, s * (w1 + .012), z1 + .010), .062, .030, tone=.25 + rnd(.15), age=.55, wear=1.2, chips=.5, segs=4, split=.5, bend=(rnd(.004), -.004))  # a rail that beasts have rubbed smooth
    plank((-L, 0, z0 - .002), (L, 0, z0 - .002), w0 * 2 + .02, .032, tone=-.2, age=.5, wear=.7, segs=2, chips=.2)
    for s in (-1, 1):  # the ends: three boards, cut to the slope
        for i in range(3):
            k0, k1 = i / 3 + .008, (i + 1) / 3 - .008
            k = (k0 + k1) / 2
            half = w0 + (w1 - w0) * k + .004
            plank((s * (L - .055), -half, z0 + (z1 - z0) * k), (s * (L - .055), half, z0 + (z1 - z0) * k), (z1 - z0) * (k1 - k0), .036, up=(1, 0, 0), tone=rnd(.3), age=.45, wear=.8, chips=.3, segs=1, split=.4)
    for x in (-.50, .50):  # the trestles: two legs crossed under it, a bar between them
        for s in (-1, 1):
            plank((x + s * .034, s * .335, 0), (x + s * .034, -s * .205, .485), .085, .062, up=(1, 0, 0), kind='wood_dark', tone=rnd(.2), age=.6, wear=.9, chips=.45, segs=2, split=.6, r=.012)
        nail((x + .068, 0, .30), (1, 0, 0), .024, 'wood_dark')
        for s in (-1, 1):  # the strap over side and foot
            n = 5
            k = np.linspace(-.02, 1.03, n)
            strap(np.stack([np.full(n, x + .0), s * (w0 + (w1 - w0) * k + .019), z0 + (z1 - z0) * k], 1), np.tile((0, s * lean_[2], -lean_[1]), (n, 1)), .042, .007, lo=(0, n - 1))
            for q in (.22, .72):
                nail((x, s * (w0 + (w1 - w0) * q + .026), z0 + (z1 - z0) * q), (0, s * lean_[2], -lean_[1]), .010)
    plank((-.50, 0, .175), (.50, 0, .178), .070, .046, kind='wood_dark', tone=.1, age=.6, wear=.8, chips=.3, segs=3, split=.4)
    heap(L - .075, .235, z1 - .075, .150, None, 3.0, n=1500)
    for _ in range(18):  # hanging over the rim
        s = -1 if _ % 3 else 1
        p = V(rnd(.62), s * .245, z1 + .012)
        for j in range(3):
            q = p + V(rnd(.04), 0, 0)
            t = np.linspace(0, 1, 7)[:, None]
            sweep(q + V(rnd(.05), s * rnd(.055, .095), 0) * t + V(0, 0, 1) * (.055 * np.sin(t * 2.6) - rnd(.05, .14) * t ** 2), np.linspace(.0050, .0022, 7), 'hay', sides=3, dense=5, low_every=3, make_low=j == 0, par=(rnd(.6), .5, 0, .5), rough=0)


def trough_water():
    """Half a great cask on two cradles: staves, three hoops, boarded ends with a grip cut in, water with a green rim."""
    L, R, zc = .72, .335, .455  # half its length, its radius, the height of its rim
    m = 11
    a = np.linspace(math.radians(184), math.radians(356), m)
    for i, t in enumerate(a):
        d = V(0, math.cos(t), math.sin(t))
        r = R - .016
        bulge = lambda u, d=d: np.outer(.030 * np.sin(math.pi * u), d)
        up_ = rnd(.010) if i in (0, m - 1) else 0
        plank((-L + rnd(.008), 0, zc + up_) + d * r, (L + rnd(.008), 0, zc + up_) + d * r, math.pi * R * (172 / 180) / m * 1.07, .034, up=d, curve=bulge, tone=rnd(.42), age=.40 + rnd(.3), wear=.9, chips=.30 if i in (0, m - 1) else .1, segs=4, split=.4, r=.006, bend=(0, 0))
    for x, k in ((-.585, .24), (.0, 1.0), (.585, .24)):  # hoops
        n = 19
        t = np.linspace(math.radians(182), math.radians(358), n)
        o = np.stack([0 * t, np.cos(t), np.sin(t)], 1)
        rr = R + .030 * math.sin(math.pi * (x + L) / (2 * L)) + .002
        strap(V(x, 0, zc) + o * rr, o, .048, .008, lo=range(0, n, 3))
        for j in (1, -2):
            nail(V(x, 0, zc) + o[j] * (rr + .008), o[j], .011)
    for s in (-1, 1):  # the ends: four upright boards let in between the staves
        x = s * (L - .070)
        for i in range(4):
            y0, y1 = -.292 + .584 * i / 4 + .003, -.292 + .584 * (i + 1) / 4 - .003
            y = (y0 + y1) / 2
            foot = zc - math.sqrt(max((R - .030) ** 2 - y * y, .01)) + .004
            high = zc + (.055 if i in (1, 2) else .012) + rnd(.004)
            plank((x, y, foot), (x, y, high), y1 - y0, .036, up=(1, 0, 0), tone=rnd(.3), age=.5, wear=.9, chips=.35, segs=1, split=.4)
    for x in (-.46, .46):  # the cradles: a block hollowed for the cask, wedges
        plank((x, -.300, .058), (x, .300, .058), .120, .116, kind='wood_dark', tone=rnd(.2), age=.6, wear=.9, chips=.5, segs=2, split=.7, r=.014)
        for s in (-1, 1):
            plank((x - .050, s * .235, .150), (x + .050, s * .235, .150), .085, .080, up=(0, -s * .55, .83), kind='wood_dark', tone=rnd(.2), age=.6, wear=.8, chips=.4, segs=1, split=.3)
    zw = zc - .075  # the water
    hw = math.sqrt(R * R - .075 ** 2) - .030
    gx, gy = np.linspace(-L + .09, L - .09, 110), np.linspace(-hw, hw, 44)
    v = np.stack([np.repeat(gx, 44), np.tile(gy, 110), np.full(110 * 44, zw)], 1)
    v[:, 2] += .0030 * noise(v * (7, 7, 1)) + .0012 * noise(v * (19, 19, 1))
    e = np.clip(np.minimum(hw - np.abs(v[:, 1]), L - .09 - np.abs(v[:, 0])) / .05, 0, 1)
    e = np.clip(e + .5 * noise(v * (14, 14, 1)), 0, 1)[:, None]
    par = np.concatenate([(.060, .075, .022) * (1 - e) + (.026, .052, .054) * e, np.full((len(v), 1), .1)], 1)
    put('water', v, grid(110, 44, flip=True), v, par)
    low(np.array([(-L + .08, -hw - .02, zw), (L - .08, -hw - .02, zw), (L - .08, hw + .02, zw), (-L + .08, hw + .02, zw)]), [[0, 1, 2, 3]])


# ---- wood --------------------------------------------------------------------------------------------------------------------
def wood_pile():
    """The small pile by a house: split logs between two stakes at each end, highest in the middle, three pieces before it."""
    half = .56
    for y in (-.12, .13):
        plank((-half - .05, y, .028), (half + .05, y, .028), .060, .054, tone=-.2, age=.8, wear=.7, chips=.2, segs=1, split=.4)
    for s in (-1, 1):
        for y in (-.13, .14):
            plank((s * (half + .032), y, 0), (s * (half + .045) + rnd(.01), y + rnd(.01), .50 + rnd(.04)), .058, .054, up=(1, 0, 0), kind='wood_dark', tone=rnd(.2), age=.7, wear=.8, chips=.4, segs=1, split=.6, r=.018)
    n = 34
    kinds = [('round', 'quarter', 'half', 'quarter', 'half', 'round')[int(RNG[0].integers(6))] for _ in range(n)]
    rs = np.array([rnd(.045, .058) if k == 'round' else rnd(.054, .070) for k in kinds])
    x = firewood.settle(rs, half)
    keep = [i for i in range(n) if x[i, 1] < .20 + .26 * math.cos(min(1, abs(x[i, 0]) / half) * 1.35)]
    for c, i in enumerate(sorted(keep, key=lambda i: x[i, 1])):
        free = x[i, 1] > .30
        if free and kinds[i] == 'quarter':
            kinds[i] = 'half'
        turn = math.radians(rnd(180) if not free or kinds[i] == 'round' else rnd(30))
        a, b = math.radians(rnd(2.5)), math.radians(rnd(3.0) * (2 if free else 1))
        Ry = np.array([(math.cos(turn), 0, math.sin(turn)), (0, 1, 0), (-math.sin(turn), 0, math.cos(turn))])
        Rx = np.array([(1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))])
        Rz = np.array([(math.cos(b), -math.sin(b), 0), (math.sin(b), math.cos(b), 0), (0, 0, 1)])
        pick = rnd(0, 1)
        with at((x[i, 0], .01 + rnd(.030), .052 + x[i, 1]), Rz @ Rx @ Ry):
            firewood.log(kinds[i], rs[i] * 1.03, rnd(.40, .48), tone=rnd(.6), age=rnd(-.1, 1.3), stuff='birch' if pick > .88 else 'red' if pick > .64 else 'log')
    for x_, y_, z_, turn, roll, kind, r, stuff in ((-.36, -.42, .048, 80, 0, 'round', .046, 'log'), (.12, -.47, .042, 68, 10, 'half', .058, 'red'), (.47, -.40, .040, 104, -8, 'half', .055, 'log')):
        a, b = math.radians(roll), math.radians(turn)
        Ry = np.array([(math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a))])
        Rz = np.array([(math.cos(b), -math.sin(b), 0), (math.sin(b), math.cos(b), 0), (0, 0, 1)])
        with at((x_, y_, z_), Rz @ Ry):
            firewood.log(kind, r, rnd(.34, .40), tone=rnd(.3), age=rnd(.1, .7), stuff=stuff, peeled=2.0)


# ---- rope and nets -----------------------------------------------------------------------------------------------------------
def coil(c, r0, layers, turns, thick, kind='rope', sides=5, seg=14, end=None, lay=3, seed=0.0):
    """Rope thrown down turn on turn: layers of rings, each a little out of round and shifted, one line from first to last."""
    n = 30
    pts = []
    for j in range(layers):
        for i in range(turns):
            k = i if j % 2 == 0 else turns - 1 - i
            t = np.arange(n) / n * math.tau
            r = r0 - (k + .5 * (j % 2)) * thick * 1.92
            ox, oy, q = rnd(thick * .55), rnd(thick * .55), rnd(3)
            f = np.arange(n) / n
            r = r * (1 + .035 * np.sin(2 * t + q) + .02 * np.sin(3 * t + q * 2))
            z = c[2] + thick * (.95 + j * 1.62) + thick * .35 * np.sin(t * 2 + q) + thick * .12
            pts.append(np.stack([c[0] + ox + r * np.cos(t), c[1] + oy + r * np.sin(t), np.maximum(z, c[2] + thick * .9)], 1))
    path = np.concatenate(pts)
    for _ in range(3):
        path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    if end is not None:
        path = np.concatenate([path, end(path[-1])])
        for _ in range(4):
            path[-26:-1] = (path[-27:-2] + 2 * path[-26:-1] + np.concatenate([path[-25:-1], path[-1:]])) / 4
    sweep(path, thick, kind, sides=sides, dense=18, strands=lay, twist=2.2 / thick * .55, low_every=3, par=(rnd(.15), .5, 0, .5))
    return path


def rope_bundle():
    """A mooring rope laid down in a coil: two layers of turns, one thrown loosely across, its end with a whipped tip running out to the front."""
    th = .0270
    out = lambda p: np.stack([np.linspace(p[0], .10, 16) + .02 * np.sin(np.linspace(0, 6, 16)), np.linspace(p[1], -.405, 16), np.maximum(th, p[2] + (np.linspace(0, 1, 16) ** 1.4) * (th - p[2]) + .035 * np.sin(np.linspace(0, math.pi, 16)))], 1)
    path = coil((0, .03, 0), .325, 4, 3, th, sides=5, end=out)
    t = np.linspace(0, math.tau, 40, endpoint=False)  # a loose turn that slid off the top
    sweep(np.stack([.035 + .335 * np.cos(t), .02 + .300 * np.sin(t), .165 + .045 * np.sin(t + .6) + .02 * np.sin(2 * t)], 1), th * .98, 'rope', sides=5, dense=18, strands=3, twist=45, closed=True, low_every=3, par=(.2, .5, 0, .5))
    e, d = path[-1], unit(path[-1] - path[-4])
    wrap(tuple(e - d * .060), tuple(e - d * .012), th * .80, 6, thick=.0048, kind='twine', low_every=8)
    for a in (.7, 3.6):  # two lashings that keep it together
        p = V(math.cos(a), math.sin(a), 0)
        t = np.linspace(0, math.tau, 22, endpoint=False)
        for s in (-.014, .012):
            sweep(V(0, .03, .098) + p * .270 + np.outer(np.cos(t) * .100, p) + np.outer(np.sin(t) * .108, (0, 0, 1)) + V(-p[1], p[0], 0) * s, .0085, 'twine', sides=3, dense=10, strands=2, twist=160, closed=True, low_every=3, par=(.1, .5, 0, .5))


def net_pile():
    """A fishing net thrown on a heap: folds of mesh over a dark core, corks and lead rings on its line, a coil of rope and a bound bundle on top."""
    def rim(a):
        return .555 * (1 + .11 * np.sin(2 * a + .6) + .08 * np.sin(3 * a + 2) + .06 * np.sin(5 * a + 1) + .03 * np.sin(8 * a))

    def height(x, y):
        """Heaps of net over one another: lumps, with creases that wander between them."""
        t = np.clip(np.hypot(x, y) / rim(np.arctan2(y, x)), 0, 1)
        q = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
        w = noise(q * 2.4 + 7).reshape(x.shape)
        crease = np.abs(noise(q * (4.6, 4.6, 1) + 21 + .8 * np.repeat(w.reshape(-1, 1), 3, 1)).reshape(x.shape))
        lumps = sum(h * np.exp(-((x - a) ** 2 + (y - b) ** 2) / r) for a, b, h, r in ((.16, .10, .155, .032), (-.20, .16, .120, .026), (-.10, -.18, .085, .022), (.27, -.16, .070, .018)))
        return .012 + (.115 * (1 - t ** 3) + lumps + .125 * (np.clip(crease * 2.6, 0, 1) - .6) * np.clip((1 - t) * 3.2, 0, 1)) * np.clip((1 - t) * 6, 0, 1) ** .6

    def hill(a, t, lift=0.0):
        r = rim(a) * t
        x, y = np.cos(a) * r, np.sin(a) * r
        return np.stack([x, y, height(x, y) + lift], -1)
    A, T = np.repeat(np.arange(200) * math.tau / 200, 60), np.tile(np.linspace(.001, 1.0, 60), 200)
    v = hill(A, T, -.012)
    put('net_dark', v, grid(200, 60, wrap_u=True), v, (-.9, .5, 0, .3))
    A, T = np.repeat(np.arange(26) * math.tau / 26, 9), np.tile(np.array([.001, .15, .30, .45, .60, .74, .87, .96, 1.03]), 26)
    low(hill(A, T, .002), grid(26, 9, wrap_u=True), True)
    for layer, (turn, gap, lift) in enumerate(((.55, .040, .004), (1.15, .047, .011))):  # two thicknesses of net, each of cords that cross
        for way in (0, 1):
            d = V(math.cos(turn + way * 1.25), math.sin(turn + way * 1.25))
            for k in np.arange(-.72, .72, gap):
                e = np.linspace(-.72, .72, 190)
                x, y = d[0] * e - d[1] * k, d[1] * e + d[0] * k
                q = np.stack([x, y, 0 * x], 1)
                x, y = x + .055 * noise(q * 4 + 3 + layer * 9), y + .055 * noise(q * 4 + 50 + layer * 9)  # bunched here, stretched there
                ok = np.hypot(x, y) < rim(np.arctan2(y, x)) * .99
                for run in np.split(np.arange(len(e)), np.flatnonzero(np.diff(ok.astype(int))) + 1):
                    if ok[run[0]] and len(run) > 6:
                        sweep(np.stack([x[run], y[run], height(x[run], y[run]) + lift], 1), .0046, 'net', dense=6, make_low=False, par=(rnd(.6) - .5 * layer, .5, 0, .5), rough=.0005)
    line = np.linspace(0, math.tau, 90, endpoint=False)  # the line that all hangs on, slack round the foot and once over the heap
    p = hill(line, 0 * line + .985, .012)
    sweep(p, .0125, 'rope', sides=4, dense=14, strands=3, twist=130, closed=True, low_every=4)
    s = np.linspace(0, 1, 60)
    p2 = hill(3.7 + 2.9 * s, .92 - .62 * np.sin(s * math.pi) ** 1.2, .020)
    sweep(p2, .0125, 'rope', sides=4, dense=14, strands=3, twist=130, low_every=4)
    for i in range(13):  # corks and leads by turns
        k = int(i * 90 / 13)
        q, d = p[k], unit(p[(k + 1) % 90] - p[k])
        u = unit(np.cross(d, (0, 0, 1)))
        M = np.stack([u, np.cross(d, u), d], 1)
        big = i % 3 != 2
        with at(tuple(q + V(0, 0, .010)), M):
            if big:
                lathe([(.0, -.043), (.028, -.041), (.037, -.028), (.039, 0), (.037, .028), (.028, .041), (.0, .043)], 'cork', (rnd(.5), .3, 0, .6), dense=.005, lo_segs=7, lo_rows=[0, 2, 4, 6], shake=.002, chips=.1, seed=rnd(40))
            else:
                lathe([(.0, -.026), (.024, -.025), (.027, 0), (.024, .025), (.0, .026)], 'iron', (.3, .1, 0, .8), dense=.005, lo_segs=6, lo_rows=[0, 1, 3, 4], shake=.0015, chips=.1, seed=rnd(40))
    for k in (14, 27, 41):
        q, d = p2[k], unit(p2[k + 1] - p2[k])
        u = unit(np.cross(d, (0, 0, 1)))
        with at(tuple(q + V(0, 0, .012)), np.stack([u, np.cross(d, u), d], 1)):
            lathe([(.0, -.043), (.028, -.041), (.037, -.028), (.039, 0), (.037, .028), (.028, .041), (.0, .043)], 'cork', (rnd(.5), .3, 0, .6), dense=.005, lo_segs=7, lo_rows=[0, 2, 4, 6], shake=.002, chips=.1, seed=rnd(40))
    with at((-.17, .02, .205), np.array([(1, 0, 0), (0, .95, .30), (0, -.30, .95)])):
        coil((0, 0, 0), .135, 2, 2, .0150, sides=4)


_wood = {'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .25, 'mud': 1.0}), 'wood': ('wood', {'moss': .25, 'mud': .8})}
_paint = {**_wood, 'hay': ('straw', {'tones': ('#75633a', '#b7a066', '#ece0b4'), 'dark': .55}), 'cord': ('rope', {}), 'rope': ('rope', {}), 'twine': ('rope', {'pale': True}), 'net': ('rope', {'pale': True}), 'net_dark': ('straw', {'tones': ('#2a2219', '#3d3225', '#524533')}),
          'cork': ('wood', {'fresh': ('#4f3422', '#8a6241', '#b98f66'), 'old': ('#6d4a3a', '#9a7460', '#b99c88'), 'moss': 0, 'mud': 0}), 'nail': ('iron', {'rust': .3}), 'water': ('void', {'rough': .10}),
          'red': ('log', {'bark': ('#33251d', '#614a3b', '#96796a'), 'cut': ('#74432a', '#a8714e', '#d3a37a')}), 'birch': ('log', {'bark': ('#6f675c', '#b3aa9b', '#d8d0c2'), 'cut': ('#9a7448', '#cfaa72', '#ead2a2'), 'dashes': True})}
THINGS = {i: {'make': globals()[i], 'half': True, 'tile': 1024, 'step': .006, 'seed': seed, 'paint': _paint, 'cage': .014, 'reach': .040, 'shade': .15, **more}
          for i, seed, more in (('hay_bale', 71, {'cage': .022, 'reach': .055}), ('trough_feed', 72, {'cage': .018, 'reach': .046}), ('trough_water', 73, {'cage': .012, 'reach': .034}), ('wood_pile', 74, {'light': .88}),
                                ('net_pile', 75, {'cage': .034, 'reach': .090}), ('rope_bundle', 76, {}))}
