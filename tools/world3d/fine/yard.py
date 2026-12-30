"""The first six of the other street things (the owner, 2026-12-26: "Remake"): horse post, signpost, washing line, wheelbarrow, gallows and boats.
Units are the game's, fronts look to -y, made twice by shapes.py like everything here."""
import math
import numpy as np
from shapes import at, fbm, grid, lathe, low, nail, noise, normals, plank, put, rnd, sweep, unit

V = lambda *a: np.array(a, float)
DARK = dict(kind='wood_dark', age=.6, wear=.8, chips=.3)


def rock(p, r, flat=.62, kind='stone', tone=0.0, sides=6):
    """A stone, half in the ground."""
    s0 = V(rnd(50), rnd(50), rnd(50))
    k = V(1 + rnd(.2), 1 + rnd(.2), flat)
    c, s = math.cos(a := rnd(3)), math.sin(a)

    def skin(nu, nv):
        a = np.repeat(np.arange(nu) * math.tau / nu, nv)
        b = np.tile(np.linspace(-.35, math.pi / 2 - .02, nv), nu)
        d = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], 1)
        d /= (np.abs(d) ** 3).sum(1)[:, None] ** (1 / 3)  # (blunt, as a fieldstone is)
        q = d * r * k * (1 + .34 * fbm(d * 1.1 + s0, 3))[:, None]
        return np.stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c, q[:, 2]], 1) + p
    n = max(14, int(r * 6.3 / .009))
    v = skin(n, n // 2)
    put(kind, v, grid(n, n // 2, wrap_u=True, flip=True), v * 1.0 + s0, (tone + rnd(.4), 0, 0, .7))
    v = skin(sides, 4)
    low(v, grid(sides, 4, wrap_u=True, flip=True), True)


def band(x, y, z, hw, hd, high=.042, thick=.006, nails=True):
    """A flat iron band round a square post (half as wide as hw, hd), its corners rounded with it."""
    def way(n, r=.016):
        q = np.arange(n) * math.tau / n + math.pi / n
        c, s = np.cos(q), np.sin(q)
        k = 1 / np.maximum(np.abs(c), np.abs(s))
        box = np.stack([c * k, s * k], 1)
        rnd_ = np.stack([c, s], 1) * 1.16
        m = np.clip((np.linalg.norm(box, axis=1) - 1.20) / .214, 0, 1)[:, None]
        return box * (1 - m) + np.minimum(np.abs(box), np.abs(rnd_) * 1.10) * np.sign(box) * m

    def skin(n, prof):
        q = way(n)
        return np.concatenate([np.stack([x + q[:, 0] * (hw + o), y + q[:, 1] * (hd + o), np.full(n, z + h)], 1) for o, h in prof])
    h = high / 2
    prof = [(-.004, -h), (thick * .8, -h), (thick, -h + .004), (thick, h - .004), (thick * .8, h), (-.004, h)]
    v = skin(96, prof)
    v[:, 2] += .0012 * noise(v * 30 + 5)
    put('iron', v, grid(6, 96, wrap_v=True), v * 1.0 + rnd(20), (rnd(.2), .5, 0, .8))
    low(skin(12, [(-.004, -h), (thick, -h), (thick, h), (-.004, h)]), grid(4, 12, wrap_v=True))
    for d, o in (((0, -1), hd), ((1, 0), hw)) if nails else ():
        for k in (-.5, .5):
            nail((x + d[0] * (hw + thick) + (k * hw if d[0] == 0 else 0), y + d[1] * (hd + thick) + (k * hd if d[1] == 0 else 0), z), (*d, 0), .009)


def ring(p, r, thick, n, kind='iron', tilt=.25):
    """An iron ring hanging from its staple on a face that looks to n."""
    n = unit(n)
    side = unit(np.cross((0, 0, 1), n))
    nail(p, n, thick * 2.4, 'iron')
    t = np.linspace(0, math.tau, 40, endpoint=False)
    down = unit(V(0, 0, -1) + n * tilt)
    c = V(*p) + n * thick * 1.6 + down * (r * .86)
    sweep(c + r * np.cos(t)[:, None] * side + r * np.sin(t)[:, None] * down, thick, kind, sides=4, dense=10, closed=True, low_every=3, rough=.0006, par=(0, .4, 0, .9))
    q = np.linspace(0, math.pi, 9)
    w = thick * 2.2
    sweep(V(*p) - n * thick + np.cos(q)[:, None] * V(0, 0, 1) * w + np.sin(q)[:, None] ** .6 * n * thick * 3.6, thick * .95, kind, sides=4, dense=10, low_every=2, rough=.0006, par=(0, .4, 0, .9))
    plank(V(*p) - V(0, 0, thick * 4.4), V(*p) + V(0, 0, thick * 4.4), thick * 5.0, .012, up=n, kind=kind, chips=.05, split=0, segs=1, r=.003, bend=(0, 0))


def wrap(p, q, r, turns, thick=.012, kind='rope', sides=4, loose=.10, low_every=3):
    """Rope wound round a round timber from p to q."""
    p, q = V(*p), V(*q)
    d = unit(q - p)
    a = unit(np.cross(d, (0.2, .3, 1.) if abs(d[2]) < .8 else (1., .2, 0)))
    b = np.cross(d, a)
    t = np.linspace(0, 1, int(turns * 18) + 1)
    w = t * turns * math.tau
    rr = r + thick * .8 + thick * loose * np.sin(w * 1.7)
    path = p + (q - p) * (t + .006 * np.sin(w * .9))[:, None] + (np.cos(w) * rr)[:, None] * a + (np.sin(w) * rr)[:, None] * b
    sweep(path, thick, kind, sides=sides, dense=12, strands=3, twist=110, low_every=low_every, par=(rnd(.3), .5, 0, .5))
    return path


# ---- the horse post ----------------------------------------------------------------------------------------------------------
def hitching_post():
    """A peeled pole, polished by reins, lies in the forked heads of two stout posts; struts, iron rings, a rope left tied to it."""
    for s in (-1, 1):
        x = s * .50
        plank((x, 0, -.02), (x + rnd(.014), rnd(.010), .985), .150, .140, up=(0, -1, 0), tone=.12 * s, segs=5, split=1.0, bend=(.014 * s, rnd(.010)), taper=.94, **{**DARK, 'chips': .95, 'wear': 1.3})
        for y in (-1, 1):  # the cheeks that hold the pole
            plank((x, y * .066, .82), (x + rnd(.004), y * .070, 1.06), .135, .036, up=(0, y, 0), tone=.10 + rnd(.2), segs=1, split=.5, kind='wood', age=.6, wear=1.0, chips=.5)
            nail((x + rnd(.01), y * .086, .855), (0, y, 0), .013)
        plank((x - s * .035, 0, .40), (x - s * .285, 0, .835), .062, .060, up=(0, -1, 0), tone=rnd(.25), segs=1, split=.4, **DARK)
        band(x, 0, .30, .075, .070)
        for k in range(6):  # packed in with stones
            a = k * math.tau / 6 + rnd(.3)
            rock((x + math.cos(a) * .135, math.sin(a) * .130, -.012), .052 + rnd(.012), sides=5)
    t = np.linspace(-1, 1, 60)
    path = np.stack([t * .74, .006 * np.sin(t * 5), .905 - .018 * (1 - t ** 2) + .006 * np.sin(t * 7)], 1)
    sweep(path, .056 + .004 * np.sin(t * 9) + .004 * np.sin(t * 23) - .009 * np.exp(-(t / .42) ** 2), 'pole', sides=8, dense=40, low_every=8, par=(.15, .35, 0, 1.0), rough=.0028)
    for x in (-.24, .17):
        ring((x, -.052, .886), .062, .0120, (0, -1, .1))
    path = wrap((.265, 0, .888), (.345, 0, .889), .053, 3.2, .0115)
    e = path[-1]
    u = np.linspace(0, 1, 22)[1:]
    sweep(np.concatenate([path[-3:], e + np.stack([.035 * u + .05 * u ** 2, -.055 * np.sin(u * 2.2), -.36 * u ** 1.25], 1)]), .0115, 'rope', sides=4, dense=12, strands=3, twist=110, low_every=4)


# ---- the signpost --------------------------------------------------------------------------------------------------------------
def pointer(z, turn, long, w, tone, age, lift=.0):
    """A board sawn to a point, a cut arrow in it, nailed flat to the post."""
    a = math.radians(turn)
    d, n = V(math.cos(a), math.sin(a), lift), V(math.sin(a), -math.cos(a), 0)
    p, L, tip = V(0, 0, z) - d * .22 + n * .095, long + .22, w * .62

    def arrow(s, b):
        s = s - L * .5
        b = np.abs(b)
        shaft = np.clip((.014 - b) / .004, 0, 1) * (np.abs(s) < .15)
        head = np.clip((.015 - np.abs(b - (.150 - s) * .72)) / .005, 0, 1) * (s < .152) * (s > .085)
        return np.maximum(shaft, head) * (1.0 + .2 * noise(np.stack([s * 60, b * 60, 0 * s], 1)))
    plank(p, p + d * L, w, .034, up=n, tone=tone, age=age, wear=.9, chips=.32, segs=3, split=.8, kind='board', bend=(rnd(.006), rnd(.006)), cuts=(rnd(.12), 0),
          shape=lambda t: np.clip((1 - t) * L / tip, .03, 1), rows=(1 - tip / L,), carve=arrow)
    for k in (-.028, .028):
        for x in (-.030, .034):
            nail(V(0, 0, z + k) + d * x + n * .113, n, .0165)


def signpost():
    """A tall post set in stones, three boards pointing their ways, a cap of shakes against the rain."""
    plank((0, 0, -.02), (.012, .006, 2.36), .150, .150, up=(0, -1, 0), tone=-.05, segs=5, split=.8, bend=(.010, .006), **{**DARK, 'chips': .5})
    pointer(2.00, 6, .78, .215, .20, .55, .02)
    pointer(1.70, 187, .70, .190, .02, .85, -.03)
    pointer(1.41, 84, .64, .195, .28, .40)
    for s in (-1, 1):  # the cap
        for r in range(2):
            for i in range(4):
                y = -.215 + .143 * i + rnd(.007)
                b = V(s * .030, y, 2.545 + .010 * r) if r else V(s * .135, y, 2.450)
                e = b + unit(V(s * .80, 0, -.56)) * (.225 + rnd(.018))
                plank(b, e, .138, .027, up=(s * .56, 0, .8), tone=rnd(.4), age=.8 + rnd(.2), wear=.8, chips=.7, segs=1, split=.6, kind='shake', cuts=(0, rnd(.16)), bend=(0, 0))
        plank((0, s * .145, 2.345), (0, s * .145, 2.535), .11, .040, up=(0, s, 0), segs=1, split=.3, **DARK)
        plank((-.20, s * .150, 2.405), (.20, s * .150, 2.405), .060, .036, up=(0, s, 0), segs=1, split=.3, **DARK)
    plank((0, -.285, 2.572), (0, .285, 2.574), .090, .052, up=(0, 0, 1), tone=.05, age=.8, wear=.8, chips=.5, segs=2, split=.5, kind='shake')
    for z in (2.21, 1.19):
        band(.006 * z / 1.2, .003 * z / 1.2, z, .076, .076)
    for k in range(7):
        a = k * math.tau / 7 + rnd(.2)
        rock((math.cos(a) * .165, math.sin(a) * .160, -.01), .085 + rnd(.020), flat=.75)
    for k in range(4):
        a = k * math.tau / 4 + .6 + rnd(.3)
        rock((math.cos(a) * .118, math.sin(a) * .115, .055), .062 + rnd(.012), flat=.8, sides=5)


# ---- the washing line -----------------------------------------------------------------------------------------------------------
def drape(mid, wide, deep, kind, tone=0.0, folds=(3.0, .03), seed=0.0, rows=5, sides=14, tall=None, pins=0, grain=(0, 0), dense=.010, belly=0.0):
    """Cloth that hangs: a flat tube down the points mid (n, 3), its half width and depth along the way, waves that grow downwards."""
    mid = np.asarray(mid, float)
    n0 = len(mid)
    wide, deep = np.broadcast_to(np.asarray(wide, float), n0), np.broadcast_to(np.asarray(deep, float), n0)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
    ph = [rnd(3) for _ in range(4)]
    side = V(1, 0, 0)

    def skin(nt, na):
        t = np.repeat(np.linspace(0, 1, nt), na)
        a = np.tile(np.arange(na) * math.tau / na, nt)
        at_ = lambda y: np.interp(t * (n0 - 1), np.arange(n0), y)
        u = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8
        w, d = at_(wide), at_(deep)
        s = at_(way)
        grow = np.clip(s / max(way[-1], .3), 0, 1) ** .8
        wave = folds[1] * grow * (np.sin(u * folds[0] * math.pi + ph[0] + 1.1 * np.sin(s * 2.5 + ph[1])) + .45 * np.sin(u * folds[0] * 5.3 + ph[2] + s * 2))
        wave = wave * (1 - .5 * np.abs(u) ** 6)
        x = at_(mid[:, 0]) + u * w * (1 - .06 * grow * np.cos(u * 4 + ph[3]))
        y = at_(mid[:, 1]) + np.sin(a) * d + wave - belly * np.sin(np.clip(s / way[-1], 0, 1) * 2.4) * (1 - .4 * u ** 2)
        z = at_(mid[:, 2])
        if pins:  # it sinks between the pegs
            z = z - .030 * np.abs(np.sin((u + 1) / 2 * math.pi * pins)) * np.exp(-s / .10)
        z = z + .014 * grow * np.sin(u * 5 + ph[2])
        q = np.stack([x, y, z], 1)
        return q, np.stack([u * w + grain[0], s + grain[1], 0 * s], 1), a
    nt, na = max(8, int(way[-1] / dense)), max(24, int(wide.max() * 2.1 / dense) * 2)
    v, g, a = skin(nt, na)
    f = grid(nt, na, wrap_v=True, flip=True)
    nn = normals(v, f)
    crease = .0045 * fbm(np.stack([g[:, 0] * 9 + seed, g[:, 1] * 4, np.sin(a)], 1), 3)
    hem = .0035 * (np.exp(-((way[-1] - g[:, 1] + grain[1]) / .012) ** 2))
    v = v + nn * (crease + hem)[:, None]
    put(kind, v, f, g, (tone, .5, 0, .5))
    for k in (0, nt - 1):  # closed above and below
        o = v[k * na:(k + 1) * na]
        h = na // 2
        q = np.concatenate([o[:h + 1], o[[0, *range(na - 1, h - 1, -1)]]])
        put(kind, q, grid(2, h + 1, flip=k == 0), np.concatenate([g[k * na:k * na + h + 1]] * 2), (tone - .05, .5, 0, .5))
    v, _, _ = skin(rows + 1, sides)
    f = grid(rows + 1, sides, wrap_v=True, flip=True)
    f += [list(range(sides)), [rows * sides + i for i in range(sides)][::-1]]
    low(v, f, True)


def bundle(p, r, kind):
    """Wet cloth rolled into a lump: soft folds that run round it."""
    s0 = V(rnd(50), rnd(50), rnd(50))
    way = rnd(3)

    def skin(nu, nv, fine):
        a, b = np.repeat(np.arange(nu) * math.tau / nu, nv), np.tile(np.linspace(-.5, math.pi / 2 - .02, nv), nu)
        d = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], 1)
        u = d @ V(math.cos(way), math.sin(way), .3)
        k = 1 + .10 * noise(d * 1.5 + s0) + .060 * np.sin(u * 9 + 3 * noise(d * 1.8 + s0)) * fine
        return d * V(1, 1, .72) * r * k[:, None] + p, d
    v, d = skin(56, 30, 1.0)
    put(kind, v, grid(56, 30, wrap_u=True, flip=True), np.stack([d[:, 0] * r, d[:, 1] * r, 0 * d[:, 2]], 1) + 3, (rnd(.1), .5, 0, .5))
    v, _ = skin(9, 5, .4)
    low(v, grid(9, 5, wrap_u=True, flip=True), True)


def peg(p):
    x, y, z = p
    for s in (-1, 1):
        plank((x, y + s * .012, z + .035), (x + rnd(.003), y + s * .017, z - .060), .017, .012, up=(0, s, 0), kind='board', tone=.5, age=.1, wear=.5, chips=0, split=0, segs=1, bend=(0, 0), make_low=s < 0)


def laundry():
    """A line between two old posts, a wash of linen on it drying in the wind, the basket waiting under it."""
    for s in (-1, 1):
        x = s * 1.20
        plank((x, 0, -.02), (x + s * .025, 0, 1.97), .098, .092, up=(0, -1, 0), tone=rnd(.2), segs=4, split=.8, bend=(.010 * s, .008), **{**DARK, 'chips': .5})
        plank((x + s * .022, -.215, 1.885), (x + s * .022, .215, 1.895), .064, .050, up=(0, 0, 1), tone=.15, age=.6, wear=.8, chips=.4, segs=1, split=.5, kind='wood')
        for k in (-1, 1):
            plank((x + s * .020, k * .030, 1.62), (x + s * .022, k * .170, 1.868), .036, .032, up=(1, 0, 0), segs=1, split=.3, **DARK)
        for k in range(5):
            a = k * math.tau / 5 + rnd(.3)
            rock((x + math.cos(a) * .10, math.sin(a) * .10, -.012), .050 + rnd(.012), sides=5)
        wrap((x - s * .005, 0, 1.79), (x, 0, 1.845), .062, 2.6, .0085, low_every=4)
    sag = lambda x: 1.835 - .085 * (1 - (np.asarray(x) / 1.2) ** 2)
    x = np.linspace(-1.17, 1.17, 40)
    sweep(np.stack([x, 0 * x, sag(x)], 1), .0085, 'rope', sides=3, dense=10, strands=3, twist=110, low_every=5)
    down = lambda x0, h, n=9, dy=0.0, dx=0.0: np.stack([x0 + dx * (t := np.linspace(0, 1, n)) ** 1.4, dy * t ** 1.5, sag(x0) + .016 - h * t], 1)
    # a sheet, folded over the line
    drape(down(-.70, .98), .365, np.interp(np.linspace(0, 1, 9), (0, .1, 1), (.011, .020, .026)), 'linen', .15, (3.1, .066), 1.0, rows=8, sides=36, pins=3, belly=.16)
    # a shirt by its shoulders
    drape(down(.02, .60), np.interp(np.linspace(0, 1, 9), (0, .12, .3, 1), (.155, .185, .165, .205)), np.interp(np.linspace(0, 1, 9), (0, .3, 1), (.018, .045, .055)), 'madder', .05, (2.4, .030), 4.0, rows=6, sides=24, belly=.09, pins=1)
    for s in (-1, 1):
        t = np.linspace(0, 1, 8)
        m = np.stack([.02 + s * (.135 + .145 * t ** .8), -.05 * t, sag(.02) - .020 - .50 * t ** 1.1], 1)
        drape(m, .058 - .008 * t, .028, 'madder', -.05, (1.2, .012), 7.0 + s, rows=4, sides=8)
    # breeches by the waist
    drape(down(.545, .24), np.interp(np.linspace(0, 1, 9), (0, .3, 1), (.150, .165, .180)), np.interp(np.linspace(0, 1, 9), (0, .3, 1), (.010, .026, .038)), 'woad', .0, (2.3, .016), 9.0, rows=4, sides=18, pins=1)
    for s in (-1, 1):
        t = np.linspace(0, 1, 8)
        m = np.stack([.545 + s * (.082 + .020 * t), -.045 * t * (1.3 if s > 0 else .8), sag(.545) - .195 - .52 * t], 1)
        drape(m, np.interp(t, (0, .6, 1), (.092, .084, .066)), .040, 'woad', .04 * s, (1.6, .022), 11.0 + s, rows=5, sides=12)
    # a towel
    drape(down(.925, .50), .120, .016, 'towel', -.02, (1.7, .034), 14.0, rows=4, sides=14, pins=1, belly=.04)
    for x in (-1.03, -.82, -.58, -.37, -.10, .14, .40, .69, .82, 1.03):
        peg((x, 0, float(sag(x))))
    with at((-.66, -.46, 0), 20):  # the basket
        weave = lambda a, z, s: .0085 * np.sin(a * 17 + math.pi * np.floor(z / .021)) * np.abs(np.sin(z / .021 * math.pi)) ** .5 * (z > .012) * (z < .245)
        lathe([(.02, .0), (.165, .0), (.178, .02), (.210, .13), (.222, .235), (.232, .250), (.232, .268), (.214, .272), (.205, .245), (.190, .15), (.02, .13)], 'wicker', (0, .4, 0, .6), dense=.0045, lo_segs=14, chips=0, worn=.4, shake=.002, wave=weave, lo_rows=[1, 3, 5, 7, 9, 10])
        for x, y, zz, r, k in ((-.075, .035, .215, .118, 'linen'), (.080, -.045, .220, .110, 'linen'), (.045, .095, .225, .095, 'woad'), (-.06, -.09, .215, .090, 'madder')):
            bundle((x, y, zz), r, k)


# ---- the wheelbarrow -----------------------------------------------------------------------------------------------------------
def barrow():
    """Two ash shafts from the grips to the axle, a tray of boards leaning out, legs with iron shoes, a spoked wheel with its tyre, a spade in it."""
    from things import wheel
    z = .36
    axle, nose = V(.66, 0, .215), .36
    for s in (-1, 1):
        p, q = V(-.98, s * .315, .50), V(.70, s * .085, .215)
        plank(p + (q - p) * .20, q, .056, .062, tone=rnd(.15), age=.35, wear=.8, chips=.4, segs=4, split=.5, bend=(0, -.012), kind='wood')
        plank(p, p + (q - p) * .215, .048, .050, tone=.30, age=.2, wear=1.0, chips=.05, segs=2, split=.2, taper=1.12, r=.021, bend=(0, .004), kind='wood')
        d = unit(q - p)
        plank(q - d * .050, q + d * .008, .061, .067, kind='iron', chips=.05, split=0, segs=1, r=.006, bend=(0, 0))  # the axle's shoe
        nail(q - d * .03 + V(0, s * .034, 0), (0, s, 0), .014, 'iron')
        plank((-.36, s * .238, .40), (-.45, s * .275, .0), .056, .046, up=(0, s, 0), tone=-.05, segs=1, split=.4, **DARK)  # a leg
        plank((-.432, s * .268, .075), (-.452, s * .276, -.002), .066, .056, up=(0, s, 0), kind='iron', chips=.05, split=0, segs=1, r=.005, bend=(0, 0))
        plank((-.40, s * .262, .22), (-.16, s * .205, .37), .032, .012, up=(0, s, 0), kind='iron', chips=.05, split=0, segs=1, r=.003, bend=(0, 0))
        for i, (h, w) in enumerate(((.078, .126), (.198, .108))):  # a side of two boards, leaning out
            y = s * (.232 + .20 * h)
            plank((-.40, y + s * .010, z + h + .040), (.40, y - s * .040, z + h + .018), w, .023, up=(0, s, -.22), tone=rnd(.35), age=.55 + rnd(.3), wear=.8, chips=.3, segs=2, split=.5, cuts=(rnd(.08), rnd(.08)), bend=(0, rnd(.004)))
        for x in (-.30, .27):
            y = s * (.256 - .018 * (x > 0))
            plank((x, y - s * .006, z - .02), (x + rnd(.004), y + s * .050, z + .275), .046, .026, up=(0, s, -.2), tone=-.1 + rnd(.2), segs=1, split=.4, **DARK)
            for h in (.07, .13, .215):
                nail((x + rnd(.006), y + s * (.020 + h * .19), z + h + .01), (0, s, -.2), .0095)
    n = 4
    for i in range(n):  # the floor
        y = -.250 + .500 * (i + .5) / n
        plank((-.41 + rnd(.01), y, z + .030), (.385 + rnd(.01), y * .92, z + .005), .121, .024, tone=rnd(.4), age=.8 + rnd(.2), wear=.8, chips=.2, segs=2, split=.4, bend=(0, rnd(.003)))
    for x, h, w in ((-.415, .150, .16), (nose + .035, .130, .22), ):  # the ends: a low one behind, a high slanting one before
        plank((x, -.262 if x < 0 else -.236, z + h), (x + rnd(.004), .262 if x < 0 else .236, z + h), w, .024, up=(1 if x > 0 else -1, 0, -.25 if x > 0 else 0), tone=rnd(.3), age=.6, wear=.8, chips=.3, segs=2, split=.5)
    plank((-.40, -.262, .150), (-.40, .262, .150), .034, .028, tone=.1, age=.5, wear=.7, chips=.2, segs=1, split=.3)  # between the legs
    m = np.stack([V(1, 0, 0), V(0, 0, 1), V(0, -1, 0)], 1) * .52
    with at(axle, m):
        wheel(.402, 8)
    sweep(np.stack([np.full(8, axle[0]), np.linspace(-.115, .115, 8), np.full(8, axle[2])], 1), .015, 'iron', sides=5, dense=10, low_every=7)
    for x, dx in ((-.415, 1), (nose + .035, -1)):  # iron round its corners
        for s in (-1, 1):
            y = s * (.231 if x < 0 else .190)
            for h in (.085, .205):
                yy = y + s * (.012 + .20 * h - (.0 if x < 0 else .012))
                plank((x - dx * .016, yy + s * .016, z + h + (.04 if x < 0 else .02)), (x + dx * .135, yy + s * .010, z + h + (.036 if x < 0 else .022)), .036, .010, up=(0, s, -.2), kind='iron', chips=.05, split=0, segs=1, r=.003, bend=(0, 0))
                nail((x + dx * .10, yy + s * .017, z + h + .03), (0, s, -.2), .010)
                plank((x - dx * .016, yy + s * .014, z + h + (.04 if x < 0 else .02)), (x - dx * .018, yy - s * .120, z + h + (.04 if x < 0 else .02)), .036, .010, up=(-dx, 0, 0), kind='iron', chips=.05, split=0, segs=1, r=.003, bend=(0, 0))
    sweep(axle + np.stack([.052 * np.cos(q := np.linspace(0, math.tau, 24, endpoint=False)), 0 * q - .062, .052 * np.sin(q)], 1), .010, 'iron', sides=4, dense=8, closed=True, low_every=4, flat=1.6, rough=.0005, par=(0, .4, 0, .9))

    def heap(X, Y):  # a load of earth tipped to the front
        f = np.clip((X + .30) / .30, 0, 1)
        edge = np.clip((1 - np.abs(Y) ** 3), 0, 1) * np.clip((1 - X) / .25, 0, 1) ** .5
        return .045 + .185 * f * f * (3 - 2 * f) * (.45 + .55 * edge)
    for n, dense in ((60, True), (8, False)):
        g = np.linspace(-1, 1, n)
        X, Y = (q.ravel() for q in np.meshgrid(g, g, indexing='ij'))
        q = np.stack([-.02 + X * .365, Y * (.236 + .02 * (1 - X) / 2 + .10 * heap(X, Y)), z + heap(X, Y)], 1)
        if dense:
            q[:, 2] += .030 * fbm(q * 9 + 3, 4) + .010 * np.abs(noise(q * 45))
            put('soil', q, grid(n, n, flip=True), q * 1.0, (0, 0, 0, .5))
        else:
            q[:, 2] += .030 * fbm(q * 9 + 3, 4)
            low(q, grid(n, n, flip=True), True)
    for x, y, r in ((.18, .07, .055), (.05, -.12, .045), (.26, -.09, .04), (-.06, .13, .035)):
        rock((x, y, z + float(heap(np.array(x / .365), np.array(y / .24))) + .004), r, flat=.8, kind='clod', sides=6)
    # a spade stuck in it
    a, b = V(-.60, .10, z + .470), V(.02, -.02, z + .185)
    d = unit(b - a)
    t = np.linspace(0, 1, 20)[:, None]
    sweep(a + (b - a) * t, .0175, 'pole', sides=6, dense=16, low_every=19, par=(.2, .2, 0, 1.0), rough=.0008)
    plank(a - V(0, .060, .01), a + V(0, .060, -.01), .032, .030, kind='wood', tone=.2, age=.2, wear=1.0, chips=0, split=0, segs=1, r=.011)
    plank(b - d * .10, b + d * .16, .185, .014, up=(.45, 0, 1), kind='iron', chips=.05, split=0, segs=2, r=.004, bend=(0, -.012), shape=lambda t: np.interp(t, (0, .30, .42, 1), (.24, .30, 1, .9)), rows=(.30, .42))


# ---- the gallows ---------------------------------------------------------------------------------------------------------------
def gallows():
    """A scaffold of old oak: a floor of grey boards with its trap, steps, a post with two struts and an arm. The rope is only coiled on it."""
    H, W = .78, .90
    for x in (-1, 1):
        for y in (-1, 1):
            plank((x * .83, y * .83, -.02), (x * .83 + rnd(.008), y * .83, H - .075), .140, .135, up=(0, -1, 0), tone=rnd(.2) - .1, segs=2, split=.6, **DARK)
            rock((x * .83 + rnd(.02), y * .83 + rnd(.02), -.03), .125, flat=.62, sides=7)
    for s in (-1, 1):
        plank((-W, s * .83, H - .085), (W, s * .83, H - .085), .075, .120, tone=rnd(.2), age=.6, wear=.7, chips=.3, segs=2, split=.6, kind='wood_dark')
        plank((s * .83, -W, H - .095), (s * .83, W, H - .095), .075, .105, tone=rnd(.2), age=.6, wear=.7, chips=.3, segs=2, split=.6, kind='wood_dark')
        plank((s * .845, -.76, .13), (s * .845, .76, .56), .070, .042, up=(s, 0, 0), tone=.1, age=.6, wear=.7, chips=.3, segs=1, split=.5)
        if s > 0:
            plank((-.76, s * .845, .56), (.76, s * .845, .13), .070, .042, up=(0, s, 0), tone=.0, age=.6, wear=.7, chips=.3, segs=1, split=.5)
        else:
            plank((-.76, s * .845, .13), (-.05, s * .845, .56), .070, .042, up=(0, s, 0), tone=.0, age=.6, wear=.7, chips=.3, segs=1, split=.5)
    n, x0 = 9, -.93  # the floor, its ends uneven; the trap is a square cut into it
    w = 2 * .93 / n
    trap = (.06, .62, -.10, .58)
    for i in range(n):
        x = x0 + w * (i + .5)
        K = dict(tone=rnd(.42), age=.95 + rnd(.15), wear=.85, chips=.28, split=.7, cuts=(rnd(.07), rnd(.07)))
        if trap[0] - .02 < x < trap[1] + .02:
            plank((x, -.955 + rnd(.014), H - .008), (x + rnd(.002), trap[2] - .014, H - .008), w - .011, .046, segs=1, bend=(0, rnd(.002)), **K)
            plank((x, trap[2] + .014, H - .016), (x, trap[3] - .014, H - .016), w - .011, .046, segs=1, bend=(0, rnd(.002)), **{**K, 'tone': K['tone'] + .12, 'cuts': (0, 0)})
            plank((x, trap[3] + .014, H - .008), (x + rnd(.002), .955 + rnd(.014), H - .008), w - .011, .046, segs=1, bend=(0, rnd(.002)), **K)
            ys = (-.83, .83, trap[2] - .05, trap[3] + .05)
        else:
            plank((x, -.955 + rnd(.014), H - .008), (x + rnd(.004), .955 + rnd(.014), H - .008), w - .011, .046, segs=3, bend=(rnd(.002), rnd(.004)), **K)
            ys = (-.83, .83, 0)
        for y in ys:
            for k in (-.045, .045):
                nail((x + k + rnd(.006), y + rnd(.008), H + .015), (0, 0, 1), .0115)
    for x in (trap[0] + .14, trap[1] - .14):  # its hinges
        plank((x, trap[3] + .085, H + .018), (x, trap[2] + .16, H + .014), .068, .016, up=(0, 0, 1), kind='iron', chips=.05, split=0, segs=1, r=.003, bend=(0, 0), shape=lambda t: np.interp(t, (0, .8, 1), (1, .75, .3)), rows=(.8,))
        for y in (trap[3] + .035, trap[3] - .06, trap[3] - .2, trap[3] - .34):
            nail((x, y, H + .026), (0, 0, 1), .0130)
    plank((trap[0] - .02, trap[2] - .06, H - .075), (trap[0] - .02, trap[3] + .06, H - .075), .06, .08, segs=1, split=.3, **DARK)
    plank((trap[1] + .02, trap[2] - .06, H - .075), (trap[1] + .02, trap[3] + .06, H - .075), .06, .08, segs=1, split=.3, **DARK)
    plank((-.10, .62, H + .010), (-.10, .82, H + .010), .13, .022, kind='iron', chips=.05, split=0, segs=1, r=.004, bend=(0, 0))  # the lever that draws the bolt
    plank((-.10, .72, H), (-.19, .72, H + .66), .046, .040, up=(0, -1, 0), tone=.1, age=.5, wear=1.0, chips=.2, segs=2, split=.3, kind='wood', taper=.8)
    band(-.115, .72, H + .115, .026, .024, .05, .007, nails=False)
    # the steps before it
    for i in range(3):
        z, y = .585 - .195 * i, -1.045 - .225 * i
        for k in (-1, 1):
            plank((-.72, y + k * .058, z), (-.02, y + k * .058 + rnd(.004), z + rnd(.004)), .110, .040, tone=rnd(.35), age=.95, wear=1.0, chips=.35, segs=2, split=.5, cuts=(rnd(.06), rnd(.06)))
    for x in (-.665, -.075):
        plank((x, -.915, .700), (x, -1.640, .070), .150, .048, up=(1, 0, 0), tone=-.05, segs=2, split=.5, **DARK)
    # post, arm and struts
    px, py = -.50, .24
    plank((px, py, H - .30), (px + .010, py, 3.06), .170, .165, up=(0, -1, 0), tone=-.05, segs=4, split=.8, bend=(.008, .006), **{**DARK, 'chips': .4})
    plank((px - .20, py, 2.985), (.74, py, 3.010), .150, .150, up=(0, 0, 1), tone=.05, segs=4, split=.7, bend=(0, .010), **{**DARK, 'chips': .4})
    plank((px + .070, py, 2.36), (px + .565, py, 2.925), .088, .092, up=(0, -1, 0), tone=.15, age=.6, wear=.8, chips=.3, segs=1, split=.6)
    for s in (-1, 1):
        plank((px, py + s * .070, 1.30), (px, py + s * .50, H + .012), .085, .080, up=(1, 0, 0), tone=.1, age=.65, wear=.8, chips=.3, segs=1, split=.6)
        nail((px + .046, py + s * .13, 1.222), (1, 0, 0), .016, 'wood_dark')
    for z in (2.42, 2.985):
        for x in (px, px + .02):
            nail((x + .02, py - .088, z + (x - px) * 3), (0, -1, 0), .017, 'wood_dark')
    band(px, py, H + .075, .086, .084, .06, .008)
    path = wrap((.40, py, 2.998), (.590, py, 3.001), .090, 4.3, .0215, sides=6)
    # a hank of the rest hung over the arm
    t = np.linspace(0, math.tau * 3.2, 80)
    r = .135 + .012 * np.sin(t * .7)
    hank = np.stack([.285 + .026 * np.sin(t * .37) + .022 * t / 6, py + r * .86 * np.sin(t), 2.900 + r * 1.55 * np.cos(t)], 1)
    sweep(hank, .0205, 'rope', sides=6, dense=14, strands=3, twist=80, low_every=3)


# ---- the boats -----------------------------------------------------------------------------------------------------------------
def boat(K=1.0, deck=0.0, m=5, rise=.17, seats=True, sheer='sheer', along=False):
    """A clinker hull 2.9 K long, bow to +x: lapped strakes with their rivets, frames, a worn rail, thwarts. -> its shape (point, width)"""
    X = 1.45 * K
    half = lambda u: .52 * np.where(u > 0, np.clip(1 - np.abs(u) ** 2.1, 0, 1) ** .72, 1 - .42 * np.abs(u) ** 2.2)
    keel = lambda u: .06 + .30 * np.clip(u - .35, 0, 1) ** 1.6 + .10 * np.clip(-u - .55, 0, 1) ** 1.5
    top = lambda u: .50 + rise * np.abs(u) ** 2.4
    th = .020 + .006 * K

    def pos(u, t, off=0.0, s=1):
        u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float))
        f = lambda t: (half(u) * np.sin(np.clip(t, 0, 1.2) * math.pi / 2) ** .62 * K, (keel(u) + (top(u) - keel(u)) * t ** 1.25) * K)
        w, z = f(np.clip(t, .004, 1))
        w1, z1 = f(np.clip(t + .01, .004, 1.01))
        d = np.stack([w1 - w, z1 - z], -1)
        d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9
        return np.stack([u * X, s * np.maximum(w + d[..., 1] * off, .004), z - d[..., 0] * off], -1)

    def wide(x, h):
        """How wide it is inside at x, h high."""
        t = np.linspace(.02, 1, 60)
        q = pos(np.full(60, x / X), t, -th)
        return float(np.interp(h, q[:, 2], q[:, 1]))
    us = np.sin(np.linspace(-.9, math.pi / 2, max(80, int(2 * X / .013))))
    us = (us - us[0]) / (1 - us[0]) * 2 - 1
    n = len(us)
    for s in (-1, 1):
        for j in range(m):
            t0, t1 = j / m, min(1, (j + 1.20) / m)
            k = max(6, int((t1 - t0) * .8 * K / .010))
            v = np.linspace(0, 1, k)
            lap = .032 * K ** .5
            tt = np.concatenate([t0 + (t1 - t0) * v, t0 + (t1 - t0) * v[::-1]])
            oo = np.concatenate([lap * (1 - v), lap * (1 - v[::-1]) - th])
            U, T, O = np.repeat(us, 2 * k), np.tile(tt, n), np.tile(oo, n)
            s0 = V(rnd(40), rnd(40), rnd(40))
            g = np.stack([U * X, T * .8 * K + j * 3, O], 1) + s0
            O = O - .0035 * np.clip(noise(g * (3, 9, 9)), 0, 1) - .0012 * noise(g * (9, 60, 60))
            edge = np.minimum(np.tile(np.concatenate([v, v[::-1]]), n), 1) < .06
            O = O - edge * .008 * np.clip(noise(g * (11, 3, 3)) - .05, 0, 1)
            P = pos(U, T, O, s)
            f = grid(n, 2 * k, wrap_v=True, flip=s < 0)
            joint = rnd(-.6, .5)  # each strake is of two lengths
            tone = np.where(U > joint, rnd(.5), rnd(.5)) + .10
            seam = np.exp(-((U - joint) * X / .004) ** 2)
            put('hull' if j < m - 1 else sheer, P, f, g, np.stack([tone - .8 * seam, np.full(len(U), .15 if j == m - 1 else .5), 0 * U, np.full(len(U), .7)], 1))
            for u in np.arange(-.96, .90, .085 / K ** .5):  # rivets along the lap
                q = pos(u, t0 + (t1 - t0) * .10, lap * .92, s)
                e = pos(u, t0 + (t1 - t0) * .10, lap * .92 + .01, s)
                nail(q, e - q, .0070 * K ** .3, 'nail')
        ul = us[np.linspace(0, n - 1, 13).astype(int)]
        tl = np.array([q for j in range(m) for q in (j / m, (j + 1) / m)])  # each strake stands out over the one under it
        ol = np.array([q for j in range(m) for q in (lap, lap * .17)])
        v = pos(np.repeat(ul, len(tl)), np.tile(tl, len(ul)), np.tile(ol, len(ul)), s)
        low(v, grid(len(ul), len(tl), flip=s < 0))
        tl = (0, .2, .45, .7, 1)
        low(pos(np.repeat(ul, len(tl)), np.tile(tl, len(ul)), -th, s), grid(len(ul), len(tl), flip=s > 0), True)
        path = pos(us, 1.0, -th * .3, s) + (0, 0, .006)
        sweep(path[::2], .030 * K ** .6, 'wood_dark', sides=6, dense=14, low_every=max(1, n // 2 // 12), flat=.72, par=(.1, .5, 0, 1.0), rough=.0015)
        for u in np.linspace(-.82, .74, 7 if K > 1.5 else 6):  # frames
            if deck:
                tb = float(np.interp(deck, pos(np.full(50, u), np.linspace(.02, 1, 50))[:, 2], np.linspace(.02, 1, 50)))
            else:
                tb = .06
            t = np.linspace(tb, .985, 16)
            q = pos(np.full(16, u), t, -th - .012 * K ** .5, s)
            sweep(q, .019 * K ** .7, 'wood_dark', sides=4, dense=10, low_every=5 if deck else 4, par=(rnd(.3), .5, 0, .7), rough=.001)
    # stem, transom, keel
    z0, z1 = keel(1) * K, top(1) * K
    plank((X * .56, 0, float(keel(.56)) * K - .018 * K), (X + .010, 0, z0 - .012 * K), .05 * K ** .7, .075 * K, tone=-.05, segs=2, split=.3, bend=(0, -.02 * K), **DARK)
    plank((X + .006, 0, z0 - .045 * K), (X + .020 * K, 0, z1 + .075 * K), .050 * K ** .7, .085 * K ** .7, up=(1, 0, 0), tone=.0, segs=3, split=.5, **DARK)
    plank((-X * .98, 0, keel(-.9) * K - .045 * K), (X * .62, 0, .045 * K), .05 * K ** .7, .075 * K, tone=-.1, segs=2, split=.3, **DARK)
    a = np.linspace(-1, 1, 60)
    r = np.linspace(.0, 1, 40)
    w = pos(np.full(40, -1.0), r)[:, 1]
    z = pos(np.full(40, -1.0), r)[:, 2]
    for off, fl in ((-.026 * K ** .5, True), (.006, False)):
        q = np.array([(-X + off - .004 * np.exp(-(((zz / (.115 * K)) % 1 - .5) / .03) ** 2) * (1 if off > 0 else -1), y * ww * 1.01, zz) for ww, zz in zip(w, z) for y in a])
        put(sheer, q, grid(40, 60, flip=fl), q[:, [1, 2, 0]] + 7, (.05, .5, 0, .6))
        i = np.linspace(0, 39, 6).astype(int)
        o = [(-X + off, -w[j] * 1.01, z[j]) for j in i[::-1]] + [(-X + off, w[j] * 1.01, z[j]) for j in i[1:]]
        low(np.array(o), [list(range(len(o)))[::1 if off > 0 else -1]])
    plank((-X - .012, -w[-1] * 1.02, z[-1] + .004), (-X - .012, w[-1] * 1.02, z[-1] + .004), .070 * K ** .6, .034, up=(0, 0, 1), tone=.1, age=.5, wear=1.0, chips=.3, segs=2, split=.4, kind='wood_dark')
    if deck:  # boards across, on the frames (or along the boat)
        xs = np.linspace(-X + .02, X * .90, int(2 * X / .19))
        if along:
            e = np.array([wide(x, deck) for x in np.linspace(-X + .02, X * .96, 160)])
            b = float(e.max()) / 7
            for i in range(-7, 7):
                y = (i + .5) * b
                on = np.linspace(-X + .02, X * .96, 160)[e > abs(y) + b * .25]
                if len(on) < 6:
                    continue
                cut = on[0] + (on[-1] - on[0]) * (.34 + .32 * ((i * .618) % 1))
                for p, q in ((on[0], cut - .003), (cut + .003, on[-1])):
                    plank((p, y, deck - .012 + rnd(.003)), (q, y, deck - .012 + rnd(.003)), b - .010, .024, tone=rnd(.45), age=.55, wear=.8, chips=.15, segs=1, split=.6, make_low=False, bend=(0, 0), kind='deck')
                    for x in np.arange(p + .05, q, .78):
                        for k in (-1, 1):
                            nail((x, y + k * b * .25, deck + .001), (0, 0, 1), .012, 'nail')
        else:
            for p, q in zip(xs, xs[1:]):
                y = min(wide(p, deck), wide(q, deck)) - .004
                if y > .05:
                    plank(((p + q) / 2, -y, deck - .012), ((p + q) / 2, y, deck - .012), q - p - .008, .024, tone=rnd(.4) - .1, age=.8, wear=.7, chips=.1, segs=1, split=.4, make_low=False, bend=(0, 0))
        xl = np.linspace(xs[0], xs[-1], 8)
        e = [(x, wide(x, deck) - .003, deck) for x in xl]
        low(np.array([(x, -y, z) for x, y, z in e] + e), [[i, i + 1, i + 9, i + 8] for i in range(7)])
    else:
        for i in range(5):
            y = (i - 2) * .118 * K
            e = (.56, .78, .86, .78, .56)[i]
            plank((-X * e, y, (.172 if i in (0, 4) else .132) * K), (X * e * .72, y * .74, (.176 if i in (0, 4) else .142) * K), .110 * K, .020, tone=.25 + rnd(.3), age=.9, wear=.8, chips=.2, segs=3, split=.4)
    for x, h, k in ((-.66, .355, 1), (.06, .35, 1), (.72, .385, 1)) if seats else ():  # thwarts, each on its knees
        y = min(wide((x - .09) * K, h * K), wide((x + .09) * K, h * K))
        for d in (-1, 1):
            plank((x * K + d * .052 * K, -y, h * K), (x * K + d * .052 * K, y, h * K + rnd(.004)), .098 * K, .032 * K ** .6, tone=rnd(.35) + .1, age=.6, wear=1.0, chips=.25, segs=2, split=.5, bend=(0, -.004))
    return pos, wide, X, top


def oar(p, q, up=(0, 0, 1)):
    p, q = V(*p), V(*q)
    t = np.linspace(0, 1, 40)[:, None]
    L = np.linalg.norm(q - p)
    a = p + (q - p) * .72
    sweep(p + (a - p) * t, np.interp(t[:, 0], (0, .08, .1, 1), (.015, .016, .021, .017)), 'pole', sides=6, dense=16, low_every=13, par=(.3, .25, 0, .9), rough=.0008)
    plank(a - (q - p) * .04, q, .118, .016, up=up, tone=.35, age=.3, wear=.7, chips=.3, segs=3, split=.4, kind='board', shape=lambda t: np.interp(t, (0, .16, .4, 1), (.32, .55, 1, .92)), rows=(.16, .4), bend=(0, 0))
    e = p + (q - p) * .27
    d = (q - p) / L
    wrap(e, e + d * .13, .020, 5, .007, low_every=4)


def row_boat():
    pos, wide, X, top = boat(1.0)
    oar((-1.12, -.17, .420), (1.00, -.10, .455))
    oar((-1.05, .15, .420), (1.06, .10, .458))
    for s in (-1, 1):  # tholes
        for x in (-.30, -.20):
            y = float(pos(x / X, 1.0)[1])
            plank((x, s * (y - .008), .505), (x, s * (y - .008), .605), .022, .020, kind='wood', tone=.2, age=.3, chips=0, split=0, segs=1, r=.008)
    ring((X + .022, 0, .60), .045, .008, (1, 0, 0))
    t = np.linspace(0, math.tau * 2.6, 70)  # its painter coiled in the bow
    c = np.stack([.98 + .085 * np.cos(t), .085 * .75 * np.sin(t), .44 + .012 * t / 3], 1)
    sweep(c, .011, 'rope', sides=4, dense=12, strands=3, twist=110, low_every=5)


def fishing_boat():
    """A boat of two men, 5.8 long: a mast with its lugsail furled on the yard, stays, a rudder; the net in it is the owner's."""
    K = 2.0
    pos, wide, X, top = boat(K, .46)
    mx = .55
    t = np.linspace(0, 1, 60)
    sweep(np.stack([mx + .03 * t ** 2, 0 * t, .40 + 3.50 * t], 1), .078 - .034 * t, 'pole', sides=8, dense=36, low_every=20, par=(.05, .4, 0, .8), rough=.0022)
    lathe([(.0, .455), (.150, .455), (.150, .505), (.128, .520), (.0, .520)], 'wood_dark', (0, .5, 0, .8), dense=.010, lo_segs=8, center=(mx, 0), shake=.002)
    for z in (2.62, 3.72):
        q = np.linspace(0, math.tau, 30, endpoint=False)
        r = .078 - .034 * (z - .4) / 3.5
        sweep(np.stack([mx + .02 + (r + .006) * np.cos(q), (r + .006) * np.sin(q), 0 * q + z], 1), .012, 'iron', sides=4, dense=8, closed=True, low_every=5, par=(0, .5, 0, .8))
    a, b = V(1.05, -.10, 2.50), V(-2.15, -.10, 3.02)  # the yard with the sail
    yard = a + (b - a) * t[:, None]
    sweep(yard, .046 - .012 * np.abs(2 * t - 1) ** 2, 'pole', sides=6, dense=24, low_every=20, par=(.15, .35, 0, .8), rough=.0015)
    tt = np.linspace(.05, .97, 170)
    c = a + (b - a) * tt[:, None] + V(0, 0, -.150)
    ties = np.linspace(.08, .94, 9)
    pinch = 1 - .34 * np.exp(-((tt[:, None] - ties) / .016) ** 2).sum(1)
    r0 = (.180 - .070 * tt + .012 * np.sin(tt * 21)) * pinch * np.sqrt(np.clip(1 - np.abs(2 * (tt - .05) / .92 - 1) ** 14, .003, 1))
    na = 72

    def sail(idx, m):
        A = np.tile(np.arange(m) * math.tau / m, len(idx))
        T, R = np.repeat(tt[idx], m), np.repeat(r0[idx], m)
        d = unit(b - a)
        s = unit(np.cross(d, (0, 0, 1)))
        n = np.cross(s, d)
        R = R * (1 + (.085 * np.cos(3 * A + 5 * T) + .050 * np.sin(6 * A - 6 * T + 1.2 * np.sin(T * 12))) * (1 if m > 20 else .5))
        return np.repeat(c[idx], m, 0) + (np.cos(A) * R * .92)[:, None] * s + (np.sin(A) * R * 1.12)[:, None] * n, np.stack([T * 3.2, A * .11, 0 * A], 1)
    v, g = sail(np.arange(len(tt)), na)
    put('sail', v, grid(len(tt), na, wrap_v=True, flip=True), g, (.05, .5, 0, .5))
    idx = np.linspace(0, len(tt) - 1, 12).astype(int)
    v, _ = sail(idx, 9)
    low(v, grid(12, 9, wrap_v=True, flip=True) + [list(range(9)), [11 * 9 + i for i in range(9)][::-1]], True)
    for u in ties:  # tied up
        j = int(np.argmin(np.abs(tt - u)))
        q = np.linspace(0, math.tau, 28, endpoint=False)
        o = c[j] + V(0, 0, .050)
        w, h = r0[j] * 1.10, r0[j] * 1.16 + .055
        sweep(o + np.stack([0 * q + .006 * np.sin(q * 2), w * np.cos(q), h * np.sin(q)], 1), .0095, 'rope', dense=10, closed=True, low_every=4, make_low=False)
        x = np.linspace(0, 1, 9)
        sweep(o + np.stack([.02 * x, -w - .02 * np.sin(x * 2), -.01 - .11 * x], 1), .008, 'rope', sides=3, dense=8, low_every=8)
    wrap((mx + .02, 0, 2.52), (mx + .02, 0, 2.66), .066, 4, .013, low_every=4)
    head = V(mx + .028, 0, 3.80)
    for q, r in ((V(X - .02, 0, 1.36), .0125), (V(-X + .25, .0, 1.33) + V(0, .70, -.08), .0115), (V(-X + .25, .0, 1.33) + V(0, -.70, -.08), .0115), (V(mx - .25, .99, 1.02), .0115), (V(mx - .25, -.99, 1.02), .0115)):
        x = np.linspace(0, 1, 14)[:, None]
        sweep(head + (q - head) * x - V(0, 0, .06) * 4 * x * (1 - x), r, 'rope', sides=3, dense=8, strands=3, twist=100, low_every=5)
    # the rudder and its tiller
    plank((-X - .075, 0, .10), (-X - .110, 0, 1.42), .235, .045, up=(0, 1, 0), tone=.0, segs=2, split=.6, shape=lambda t: np.interp(t, (0, .45, .62, 1), (1.1, 1.0, .52, .46)), rows=(.45, .62), **DARK)
    sweep(np.stack([-X - .115 + 1.0 * t, 0 * t, 1.400 + .10 * np.sin(t * 2.6)], 1), .026 - .006 * t, 'pole', sides=6, dense=18, low_every=20, par=(.2, .3, 0, 1.0))
    for z in (.62, 1.02):
        plank((-X - .19, 0, z), (-X + .01, 0, z), .055, .062, kind='iron', chips=.05, split=0, segs=1, r=.006, bend=(0, 0))
    for s in (-1, 1):  # the oars along the thwarts
        oar((-2.05, s * .33, .775), (1.10, s * .26, .800))
    ring((X + .040, 0, 1.16), .065, .011, (1, 0, 0))
