"""The last of the street's things (the sack is one of things.py's three: pieces/street.py): bucket, broom, dry stone wall, ladder, hen house, two statues and the rock of a cave.
Units and helpers as in yard.py; what is modelled round (the statues, the rock) is melted out of simple bodies by melt()."""
import math
import numpy as np
import shapes
from grounds import IRON, hewn, pole
from shapes import at, fbm, grid, lathe, low, nail, noise, normals, plank, put, rnd, sweep, unit
from yard import DARK, rock, wrap

V = lambda *a: np.array(a, float)
STONE_BOX = dict(kind='stone', split=0, chips=.9, wear=1.0, bend=(0, 0))


def lean(deg):
    """The axes of something that leans back against a wall behind it (+y)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([(1, 0, 0), (0, c, s), (0, -s, c)])


def staves(m, r0, r1, z0, z1, thick, ears=(), kind='wood'):
    """A tub's wall: m boards round, those in `ears` stand higher."""
    for i in range(m):
        a = i * math.tau / m
        d = V(math.cos(a), math.sin(a), 0)
        k = 1.20 if i in ears else 1.0
        w = math.tau * r0 / m
        plank(d * r0 + V(0, 0, z0), d * (r0 + (r1 - r0) * k) + V(0, 0, z0 + (z1 - z0) * k + rnd(.002)), w * 1.03, thick, up=d, tone=rnd(.40), age=.30 + rnd(.3), wear=.9, chips=.25, split=.4, segs=1, r=.004, taper=1 + (r1 / r0 - 1) * k, bend=(0, 0), kind=kind)


def bucket():
    """A well bucket: staves under two iron hoops, an iron bail with a turned grip lying over to the front, a little water."""
    m, r0, r1, h = 14, .118, .156, .300
    staves(m, r0, r1, .006, h, .018, ears=(0, m // 2))
    for z in (.050, .222):
        r = r0 + (r1 - r0) * z / h + .0150
        lathe([(r - .008, z - .015), (r + .003, z - .015), (r + .006, z + .015), (r - .008, z + .015)], 'iron', (0, .4, 0, .9), dense=.0045, lo_segs=24, shake=.0008, chips=.06, seed=rnd(40))
        nail((.02, -r - .004, z), (0, -1, 0), .009, 'iron')
    lathe([(.0, .030), (.115, .030)][::-1], 'wood', (-.3, .6, 0, .3), dense=.006, lo_segs=10, shake=.002, chips=0, worn=0)
    lathe([(.141, .215), (.0, .215)], 'water', (.006, .030, .044, .10), dense=.006, lo_segs=14, shake=.0012, chips=0, worn=0)
    for s in (-1, 1):  # the eyes of the bail
        a = np.arange(14) * math.tau / 14
        sweep(np.stack([0 * a + s * .172, .017 * np.cos(a), .322 + .017 * np.sin(a)], 1), .0058, 'iron', sides=4, dense=8, closed=True, low_every=3, par=(0, .4, 0, .9), rough=.0004)
        nail((s * .164, 0, .296), (s, 0, .1), .012, 'iron')
    t = np.linspace(0, math.pi, 25)
    lie = math.radians(27)
    b = lambda t, r: np.stack([r * np.cos(t), -r * np.sin(t) * math.sin(lie), .322 + r * np.sin(t) * math.cos(lie)], -1)
    sweep(b(t, .172), .0056, 'iron', sides=4, dense=10, low_every=3, par=(0, .4, 0, .9), rough=.0005)
    g = np.linspace(math.pi / 2 - .34, math.pi / 2 + .34, 9)
    sweep(b(g, .172), .0150 + .003 * np.sin(np.linspace(0, math.pi, 9)), 'pole', sides=6, dense=16, low_every=4, par=(.1, .4, 0, .9), rough=.0008)


def broom():
    """A besom: birch twigs bound three times to an ash stick, leaning on the wall behind it."""
    with at((.0, .060, -.022), lean(14.5)):
        plank((.004, 0, .30), (-.006, .0, 1.47), .032, .032, r=.0145, up=(0, -1, .01), kind='pole', tone=.15, age=.6, wear=.9, chips=.1, split=.3, segs=3, bend=(.026, .012))

        def lay(a, k, z):  # where a twig is at a height: tight under the binding, bent out to the foot, a little to one side
            t = np.clip((.45 - z) / .45, -.3, 1)
            r = k * (.026 + .016 * np.clip(t, 0, 1) + .102 * np.clip(t, 0, 1) ** 1.6)
            return np.stack([r * np.cos(a) * 1.15 + .035 * np.clip(t, 0, 1) ** 2, r * np.sin(a) * .72, z], -1)
        for i in range(150):
            k = math.sqrt((i + .5) / 150)
            a = i * 2.39996 + rnd(.1)
            z = np.linspace(rnd(.505, .575), max(-.004, rnd(.040) + .030 * (1 - k)), 11)
            q = lay(a + .25 * np.sin(z * 5 + i), k, z) + .0045 * np.stack([noise(np.stack([z * 9, 0 * z + i, 0 * z], 1)), noise(np.stack([z * 9, 0 * z + i, 0 * z + 9], 1)), 0 * z], 1)
            sweep(q, np.linspace(.0052, .0022, 11), 'twig', dense=6, make_low=False, par=(rnd(.6), .4, 0, .6), rough=.0004)
            if k > .5:  # side shoots
                j = 6 + i % 3
                e = q[j] + V(math.cos(a) * .020, math.sin(a) * .012, -.055)
                sweep(np.linspace(q[j], e, 4), np.linspace(.0026, .0014, 4), 'twig', dense=5, make_low=False, par=(rnd(.6), .4, 0, .6), rough=0)
        for i in range(9):  # loose ends that break its outline
            a = i * math.tau / 9 + rnd(.3)
            z = np.linspace(.20, rnd(-.01, .05), 6)
            q = lay(a, 1.04, z) + np.outer(np.linspace(0, 1, 6) ** 1.5 * rnd(.018, .040), (math.cos(a), .7 * math.sin(a), 0))
            sweep(q, np.linspace(.0060, .0030, 6), 'twig', sides=3, dense=6, low_every=2, par=(rnd(.5), .4, 0, .6), rough=0)
        n, zs = 9, (.575, .50, .43, .30, .16, .015)
        ang = np.arange(n) * math.tau / n
        v = np.concatenate([lay(ang, .8 if z > .55 else 1.03, np.full(n, z)) for z in zs])
        low(v, grid(len(zs), n, wrap_v=True, flip=True) + [list(range(n)), [(len(zs) - 1) * n + i for i in range(n)][::-1]], True)
        for z, turns in ((.475, 4), (.425, 4), (.360, 3)):
            t = np.linspace(0, math.tau * turns, 14 * turns)
            zz = z - .0078 * t / math.tau
            c = lay(t, 1.0, zz) * (1.10, 1.14, 1)
            sweep(c, .0048, 'rope', sides=4, dense=8, make_low=False, strands=2, twist=300, par=(.2, .5, 0, .5), rough=0)
            v = np.concatenate([lay(ang, 1.0, np.full(n, y)) * (1.25, 1.36, 1) for y in (z + .004, z - .0078 * turns - .003)])
            low(v, grid(2, n, wrap_v=True, flip=True), True)


def block(c, size, blunt=.42, m=26, turn=0.0):
    """The corners of an angular stone: the hull of points thrown on a box-like egg. blunt: how near a box it is (smaller: nearer)."""
    rng = shapes.RNG[0]
    d = unit(rng.normal(size=(m, 3)))
    d = np.sign(d) * np.abs(d) ** blunt
    d = np.concatenate([np.clip(d, -1, 1) * rng.uniform(.90, 1.03, (m, 1)), [(x * rng.uniform(.72, .97), y * rng.uniform(.72, .97), z * rng.uniform(.72, .97)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]]) * V(*size)
    a, b = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(c[0] + x * a - z * b, c[1] + y, c[2] + x * b + z * a) for x, y, z in d]


def wall_low():
    """A dry stone wall of one cell, knee high: field stones laid as they came, long flat ones on top. Its ends meet the next one's."""
    def push(v, n, fine):
        if fine:
            d = n * (.0065 * fbm(v * 9 + own, 3) + .0022 * noise(v * 45) - .008 * np.clip(1 - np.abs(noise(v * (4, 4, 9) + own)) / .05, 0, 1))[:, None]
            d[np.abs(v[:, 0]) > .497] = 0
            return d
        d = n * (.010 * noise(v * 7 + own))[:, None]
        d[:, 0] = np.clip(v[:, 0] + d[:, 0], -.5, .5) - v[:, 0]
        return d

    def stone(c, size, turn, tris, m=26):
        t = rnd(.62)
        melt('stone', [block(c, size, turn=turn, m=m)], .0070, tris, lambda v, n: np.stack([t + .12 * n[:, 2], 0 * v[:, 0], 0 * v[:, 0], np.full(len(v), .9)], 1), soft=2, push=push, keep=lambda c, n: (n[:, 2] > -.75) & (c[:, 2] > -.01))
    z = -.02
    for j, (h, cuts, d) in enumerate(((.205, (-.5, -.19, .17, .5), .198), (.150, (-.5, -.33, -.03, .24, .5), .186), (.155, (-.5, -.12, .10, .36, .5), .174), (.062, (-.5, -.31, -.05, .13, .36, .5), .204))):
        for a, b in zip(cuts, cuts[1:]):
            own = rnd(40)
            a_, b_ = a - (.05 if a < -.49 else 0), b + (.05 if b > .49 else 0)
            stone(((a_ + b_) / 2, rnd(.012), z + h / 2 + rnd(.006)), ((b_ - a_) / 2 + .004, d + rnd(.020), h / 2 * (1.06 if j < 3 else 1.0) + rnd(.007)), rnd(5) if j < 3 else rnd(2), 46)
        z += h
    for i in range(14):  # small ones pinned between them, on both sides
        own = rnd(40)
        stone((-.44 + .88 * i / 13 + rnd(.02), (-1, 1, -1)[i % 3] * .162, (.182, .335, .186, .484)[i % 4] + rnd(.010)), (.046 + rnd(.016), .034, .025 + rnd(.007)), rnd(14), 18, 14)
    for s in (-1, 1):  # the dark behind their joints
        q = np.array([(-.5, s * .125, .0), (.5, s * .125, .0), (.5, s * .125, .50), (-.5, s * .125, .50)])[::s * -1]
        n, m = 90, 50
        a, b = np.repeat(np.linspace(0, 1, n), m)[:, None], np.tile(np.linspace(0, 1, m), n)[:, None]
        g = q[0] * (1 - a) * (1 - b) + q[1] * a * (1 - b) + q[2] * a * b + q[3] * (1 - a) * b
        put('earth', g, grid(n, m), g, (-.4, 0, 0, .3))
        low(q, [[0, 1, 2, 3]])


def ladder():
    """A field ladder of split ash: two rails that draw together to the top, nine round rungs wedged through them, a rope at the third."""
    foot, top = (.232, .0, .0), (.186, .640, 2.36)
    for s in (-1, 1):
        plank((s * foot[0], 0, 0), (s * top[0], top[1], top[2]), .054, .074, up=(0, -1, .27), kind='pole', tone=.10 + rnd(.15), age=.75, wear=.95, chips=.30, split=.5, segs=4, r=.020, taper=.86, bend=(s * .008, .010))
    for i in range(9):
        t = (i + .75) / 9.15
        x, y, z = foot[0] + (top[0] - foot[0]) * t + .032, top[1] * t, top[2] * t
        worn = i < 5
        plank((-x - rnd(.006), y, z), (x + rnd(.006), y + rnd(.003), z + rnd(.007)), .035, .035, r=.0165, up=(0, -1, .2), kind='rung', tone=(.45 if worn else .15) + rnd(.2), age=.5 + rnd(.2), wear=1.0, chips=.15, split=.35, segs=2, bend=(rnd(.002), -.004 if worn else 0))
        for s in (-1, 1):
            nail((s * (x - .032), y - .034, z + .006), (0, -1, .27), .0075, 'nail')
    for i, s in ((2, 1), (5, -1), (7, 1), (0, -1)):  # joints somebody has lashed
        t = (i + .75) / 9.15
        x = s * (foot[0] + (top[0] - foot[0]) * t)
        wrap((x - .024, top[1] * t, top[2] * t), (x + .026, top[1] * t, top[2] * t + .002), .043, 4, thick=.0115)


def arch(x, z, w, h, n=9):
    """The outline of a little round-headed door, from its left foot over the top."""
    a = np.linspace(math.pi, 0, n)
    return np.concatenate([[(x - w / 2, z)], np.stack([x + w / 2 * np.cos(a), z + h - w / 2 + w / 2 * np.sin(a)], 1), [(x + w / 2, z)]])


def coop():
    """A hen house on four legs: lapped boards, a round-headed hole with its hatch drawn up on a cord, a lattice for air, a nest box, a ramp, shakes on the roof."""
    X, Y, Z0, Z1 = .45, .29, .42, .98
    for x in (-X, X):
        for y in (-Y, Y):
            plank((x * 1.03, y * 1.06, 0), (x, y, Z1 + .01), .072, .072, up=(0, -1, 0), segs=2, split=.5, r=.010, **DARK)
    for s in (-1, 1):
        plank((-X - .05, s * Y, Z0 - .02), (X + .05, s * Y, Z0 - .02), .080, .050, up=(0, s, 0), segs=1, split=.4, **DARK)
        plank((s * X, -Y, Z0 - .02), (s * X, Y, Z0 - .02), .080, .050, up=(s, 0, 0), segs=1, split=.4, **DARK)
        n = 5
        for i in range(n):  # lapped boards, each over the one below it
            z = Z0 + .035 + i * .112
            if s < 0:  # in front they leave the hole open
                for a, b in ((-X + .02, -.295), (.015, X - .02)) if i < 4 else ((-X + .02, X - .02),):
                    plank((a + rnd(.003), s * (Y + .006), z + .03), (b + rnd(.003), s * (Y + .006), z + .03 + rnd(.002)), .125, .018, up=(0, s, -.12), tone=rnd(.5), age=.75 + rnd(.3), wear=.7, chips=.2, segs=1, split=.7, kind='board', bend=(rnd(.002), 0))
            else:
                plank((-X + .02, s * (Y + .006), z + .03), (X - .02, s * (Y + .006), z + .03), .125, .018, up=(0, s, -.12), tone=rnd(.5), age=.75 + rnd(.3), wear=.7, chips=.2, segs=1, split=.7, kind='board')
            plank((s * (X + .006), -Y + .02, z + .03), (s * (X + .006), Y - .02, z + .03 + rnd(.002)), .125, .018, up=(s, 0, -.12), tone=rnd(.5), age=.75 + rnd(.3), wear=.7, chips=.2, segs=1, split=.7, kind='board', bend=(rnd(.002), 0))
        for i in range(3):  # the gable
            z = Z1 + .035 + i * .100
            k = (Y + .02) * (1 - (z - Z1 + .02) / .37)
            plank((s * (X + .006), -k, z), (s * (X + .006), k, z), .112, .018, up=(s, 0, -.12), tone=rnd(.5), age=.75 + rnd(.3), wear=.7, chips=.2, segs=1, split=.7, kind='board')
    for s in (-1, 1):  # the dark behind the gable's boards
        v = np.array([(s * (X - .004), -Y, Z1 - .02), (s * (X - .004), Y, Z1 - .02), (s * (X - .004), 0, Z1 + .365)])[::s]
        put('board', v, [[0, 1, 2]], v, (-.9, .6, 0, .3))
        low(v, [[0, 1, 2]])
    # the hole
    d = arch(-.14, Z0 + .015, .250, .335, 13)
    v = np.stack([d[:, 0], 0 * d[:, 0] - Y - .004, d[:, 1]], 1)
    f = [[i, i + 1, len(d) - 2 - i, len(d) - 1 - i] for i in range(len(d) // 2 - 1)]
    f = [q[::-1] for q in f] if np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]])[1] > 0 else f
    put('hole', v, f, v, (.010, .008, .006, .5))
    low(np.array([(-.29, -Y - .003, Z0), (.01, -Y - .003, Z0), (.01, -Y - .003, Z0 + .45), (-.29, -Y - .003, Z0 + .45)]), [[0, 1, 2, 3]])
    for s in (-1, 1):  # its frame, in which the hatch runs
        plank((-.14 + s * .152, -Y - .022, Z0 - .01), (-.14 + s * .152, -Y - .022, Z1 + .02), .050, .030, up=(0, -1, 0), tone=.2, age=.5, wear=.8, chips=.2, segs=1, split=.4, kind='board', bend=(0, 0))
    plank((-.275, -Y - .020, Z0 + .435), (-.005, -Y - .020, Z0 + .438), .200, .016, up=(0, -1, 0), tone=.35, age=.35, wear=.9, chips=.3, segs=1, split=.6, kind='board')
    plank((-.250, -Y - .032, Z0 + .435), (-.030, -Y - .032, Z0 + .437), .034, .014, up=(0, -1, 0), tone=.05, age=.4, wear=.8, chips=.2, segs=1, split=.2, kind='board')
    c = np.linspace(0, 1, 9)
    sweep(np.stack([-.14 + .001 * c, 0 * c - Y - .036, Z0 + .455 + .135 * c], 1), .0048, 'rope', sides=4, dense=8, strands=3, twist=300, low_every=4)
    # the lattice
    v = np.array([(.09, -Y - .020, Z0 + .20), (.36, -Y - .020, Z0 + .20), (.36, -Y - .020, Z0 + .42), (.09, -Y - .020, Z0 + .42)])
    put('hole', v, [[0, 1, 2, 3]], v, (.012, .010, .007, .5))
    for i in range(-4, 9):
        for way in (1, -1):
            a = np.array((.09 + i * .045, Z0 + .20 if way > 0 else Z0 + .42))
            b = a + np.array((.22, .22 * way))
            for e, k in ((.09, 0), (.36, 0)):
                if (a[0] - e) * (b[0] - e) < 0:
                    t = (e - a[0]) / (b[0] - a[0])
                    m = a + (b - a) * t
                    a, b = (m, b) if e < .2 else (a, m)
            if min(a[0], b[0]) >= .0899 and max(a[0], b[0]) <= .3601:
                plank((a[0], -Y - .023 - .004 * way, a[1]), (b[0], -Y - .023 - .004 * way, b[1]), .013, .005, up=(0, -1, 0), tone=rnd(.4), age=.5, wear=.8, chips=.1, make_low=False, split=.2, kind='board')
    for z in (Z0 + .19, Z0 + .43):
        plank((.065, -Y - .030, z), (.385, -Y - .030, z), .034, .022, up=(0, -1, 0), tone=.1, age=.5, wear=.8, chips=.2, segs=1, split=.3, kind='board', bend=(0, 0))
    for x in (.078, .372):
        plank((x, -Y - .030, Z0 + .19), (x, -Y - .030, Z0 + .43), .034, .022, up=(0, -1, 0), tone=.1, age=.5, wear=.8, chips=.2, segs=1, split=.3, kind='board', bend=(0, 0))
    # the ramp
    a, b = V(-.14, -Y - .035, Z0 + .005), V(-.14, -.98, .025)
    n = unit(np.cross(b - a, V(1, 0, 0)))
    n = n if n[2] > 0 else -n
    for s in (-1, 1):
        plank(a + V(s * .058, 0, 0), b + V(s * .058 + rnd(.004), rnd(.01), 0), .110, .022, up=n, tone=rnd(.3) + .1, age=.7, wear=.9, chips=.4, segs=2, split=.7, kind='board')
    for i in range(6):
        p = a + (b - a) * (i + .7) / 6.4 + n * .019
        plank(p - V(.112, 0, 0), p + V(.112 + rnd(.006), rnd(.006), 0), .028, .020, up=n, tone=rnd(.3), age=.4, wear=.9, chips=.2, segs=1, split=.2, bend=(0, 0), **{k: v for k, v in DARK.items() if k == 'kind'})
        for s in (-.075, .075):
            nail(p + V(s, 0, 0) + n * .010, n, .0065)
    # the nest box on its side
    for s in (-1, 1):
        plank((X + .02, s * .185, .575), (X + .235, s * .185, .575), .230, .020, up=(0, s, 0), tone=rnd(.4), age=.7, wear=.7, chips=.2, segs=1, split=.5, kind='board')
    for z in (.515, .625):
        plank((X + .235, -.190, z), (X + .235, .190, z), .112, .020, up=(1, 0, 0), tone=rnd(.4), age=.7, wear=.7, chips=.2, segs=1, split=.6, kind='board')
    for i in range(3):
        y = -.140 + .140 * i
        plank((X + .000, y, .775), (X + .290, y + rnd(.004), .688 + rnd(.004)), .136, .020, up=(.3, 0, 1), tone=rnd(.3), age=.95, wear=.8, chips=.4, segs=1, split=.6, kind='shake')
    # the roof
    rise, run = .345, .44
    for s in (-1, 1):
        sl = unit(V(0, s * run, -rise))
        up = unit(V(0, s * rise, run))
        ridge = V(0, 0, Z1 + .395)
        for x in (-X - .085, X + .085):
            plank(V(x, 0, 0) + ridge + up * -.012, V(x, 0, 0) + ridge + sl * .575 + up * -.012, .085, .022, up=(np.sign(x), 0, 0), segs=1, split=.4, **DARK)
        for r in range(4):
            for i in range(8):
                x = -X - .075 + .150 * i + rnd(.006) + (.035 if r % 2 else 0) * (1 if i < 7 else -.6)
                e = V(x, 0, 0) + ridge + sl * (.600 - .150 * r + rnd(.012)) + up * (.030 + .003 * r)
                plank(e, e - sl * .215 - up * .021, .142 + rnd(.012), .022, up=up, tone=rnd(.50), age=.85 + rnd(.20), wear=.8, chips=.55, segs=1, split=.6, kind='shake', cuts=(rnd(.16), 0), bend=(rnd(.004), rnd(.004)))
    for s in (-1, 1):
        plank((-X - .12, s * .045, Z1 + .425), (X + .12, s * .045 + rnd(.004), Z1 + .428), .115, .022, up=(0, s * .62, .78), tone=.1, age=.9, wear=.8, chips=.4, segs=2, split=.6, kind='shake')
    from things import straw
    straw(-.14, -Y - .07, Z0 + .030, .10, .035, 46, .14)
    straw(-.14, -.70, .185, .07, .05, 8, .12)


def ball(x, y, z, r, ry=None, rz=None, n=9):
    out = []
    for k in range(n):
        a = -math.pi / 2 + k * math.pi / (n - 1)
        m = 16 if 0 < k < n - 1 else 1
        out += [(x + r * math.cos(a) * math.cos(b), y + (ry or r) * math.cos(a) * math.sin(b), z + (rz or r) * math.sin(a)) for b in np.arange(m) * math.tau / m]
    return out


def limb(p, q, r, s=None):
    return ball(*p, r) + ball(*q, s or r)


def oval(x, y, z, rx, ry, n=28):
    return [(x + rx * math.cos(k * math.tau / n), y + ry * math.sin(k * math.tau / n), z) for k in range(n)]


def robe(rows, fold, n=220, k=60):
    """A closed skirt or sleeve: rows of (z, half width, half depth, x, y) from below; fold(angle, 0..1 from below) -> how far its cloth stands out."""
    rows = np.array(rows, float)
    t = np.linspace(0, 1, k)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=1))])
    z, rx, ry, cx, cy = (np.interp(t * way[-1], way, rows[:, i]) for i in range(5))
    a = np.arange(n) * math.tau / n
    T, A = np.repeat(np.arange(k), n), np.tile(a, k)
    f = fold(A, t[T])
    v = np.stack([cx[T] + np.cos(A) * (rx[T] + f), cy[T] + np.sin(A) * (ry[T] + f), z[T]], 1)
    return v, grid(k, n, wrap_v=True) + [list(range(n))[::-1], [(k - 1) * n + i for i in range(n)]]


def melt(kind, parts, voxel, tris, tone, soft=2, push=None, at_=(0, 0, 0), keep=None, crisp=()):
    """One skin over all the parts (lists of points of a convex body, or closed meshes (points, faces)). push(points, normals) -> how far the skin is
    moved; crisp: parts left out of the smoothing are not possible here, so fine edges come as things of their own. keep(middles, normals) -> which of
    the light faces are ever seen."""
    import bmesh
    import bpy
    bm = bmesh.new()
    for p in parts:
        if isinstance(p, tuple):
            vs = [bm.verts.new(q) for q in p[0]]
            for f in p[1]:
                bm.faces.new([vs[i] for i in f])
            continue
        vs = [bm.verts.new(q) for q in p]
        got = bmesh.ops.convex_hull(bm, input=vs)
        bmesh.ops.delete(bm, geom=[g for g in set(got['geom_interior'] + got['geom_unused']) if isinstance(g, bmesh.types.BMVert)], context='VERTS')
    me = bpy.data.meshes.new('melt')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('melt', me)
    bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', voxel * (1.6 if shapes.STEP[0] > .0075 else 1)
    if soft:
        s = o.modifiers.new('s', 'SMOOTH')
        s.factor, s.iterations = .5, soft

    def read():
        q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        v = np.empty(len(q.vertices) * 3)
        q.vertices.foreach_get('co', v)
        return q, v.reshape(-1, 3), [list(p.vertices) for p in q.polygons]
    q, v, f = read()
    n = normals(v, f)
    big = push(v, n, False) if push else 0 * v
    fine = push(v, n, True) if push else 0 * v
    put(kind, v + big + fine + V(*at_), f, v + 3.7, tone(v, n) if callable(tone) else tone)
    o.modifiers.clear()
    q.vertices.foreach_set('co', (v + big).ravel())
    o.data = q
    d = o.modifiers.new('d', 'DECIMATE')
    d.ratio = min(1.0, tris * (1.5 if keep else 1.0) / (2 * len(f)))
    _, v, f = read()
    if keep:
        c = np.array([v[g].mean(0) for g in f])
        a = np.array([np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]) for g in f])
        ok = keep(c, unit(a))
        f = [g for g, k in zip(f, ok) if k]
        use = sorted({i for g in f for i in g})
        at__ = {i: k for k, i in enumerate(use)}
        v, f = v[use], [[at__[i] for i in g] for g in f]
    low(v + V(*at_), f, True)
    bpy.data.objects.remove(o)


def squared(profile, kind, tone=0.0, chips=.8, wave=None, seed=0.0):
    """A square plinth with mouldings: profile [(half its width, height)] from below."""
    prof = np.array(profile, float)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    s = np.unique(np.concatenate([np.linspace(0, way[-1], int(way[-1] / shapes.STEP[0])), way]))
    R, Z = np.interp(s, way, prof[:, 0]), np.interp(s, way, prof[:, 1])
    m = int(2 * prof[:, 0].max() / shapes.STEP[0])
    t = np.linspace(-1, 1, m)
    for k in range(4):
        a = k * math.pi / 2
        d, e = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        T, I = np.tile(t, len(s)), np.repeat(np.arange(len(s)), m)
        worn = np.clip(1 - (1 - np.abs(T)) * R[I] / .012, 0, 1) ** 2 * .006
        v = np.outer(R[I] - worn, d) + np.outer(T * (R[I] - worn), e) + np.outer(Z[I], (0, 0, 1))
        f = grid(len(s), m, wrap_v=False)
        n = normals(v, f)
        if n[len(n) // 2] @ d < 0:
            f = [q[::-1] for q in f]
            n = -n
        near = np.clip(1 - (1 - np.abs(T)) * R[I] / .05, 0, 1)
        edge = np.max([np.exp(-((s[I] - w) / .02) ** 2) for w in way[1:-1]], axis=0)
        g = v + seed
        x = .003 * fbm(g * 6, 3) - .0012 * noise(g * 60) - .05 * chips * np.clip(noise(g * 8 + 3) + .3 * noise(g * 21) - .30, 0, 1) * np.maximum(near, edge * .7)
        if wave is not None:
            x = x + wave(k, T * R[I], v[:, 2])
        put(kind, v + n * x[:, None], f, g, np.stack([np.full(len(v), tone), 0 * T, 0 * T, .7 + .6 * np.maximum(near, edge)], 1))
        q = np.concatenate([[d * r - e * r + V(0, 0, z), d * r + e * r + V(0, 0, z)] for r, z in prof])
        low(q, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(prof) - 1)])


UP = 1.10  # where a statue's feet stand


def pedestal(words):
    """Two steps, a die with a sunk panel and worn letters, a cornice."""
    def panel(k, x, z):
        if k != 3:  # (only the side to the viewer has words)
            inn = np.clip((.300 - np.abs(x)) / .008, 0, 1) * np.clip((z - .42) / .008, 0, 1) * np.clip((.86 - z) / .008, 0, 1)
            return -.012 * inn
        inn = np.clip((.300 - np.abs(x)) / .008, 0, 1) * np.clip((z - .42) / .008, 0, 1) * np.clip((.86 - z) / .008, 0, 1)
        line = np.zeros(len(x))
        for j, (long, dice) in enumerate(words):
            zz = .700 - .150 * j
            u, w = (x + long) / .066, (z - zz) / .092  # letters: upright strokes, bars and bows
            c = np.floor(u)
            f = u - c
            kinds = np.floor((np.sin(c * 12.9898 + dice) * 43758.5453) % 5)
            on = (np.abs(x) < long) & (w > 0) & (w < 1) & ((np.sin(c * 7.77 + dice * 3) * 999 % 1) > .12)
            up = np.abs(f - .22) < .10
            bar = (np.abs(w - np.where(kinds % 2 == 0, .5, .92)) < .10) & (f > .15) & (f < .80)
            two = (np.abs(f - .74) < .10) & (kinds >= 2)
            foot_ = (np.abs(w - .08) < .10) & (f > .15) & (f < .80) & (kinds == 1)
            line = np.maximum(line, (on & (up | bar | two | foot_)).astype(float) )
        return -.012 * inn - .016 * line * inn
    squared([(.65, 0), (.655, .10), (.635, .130), (.53, .135)], 'stone', tone=-.25, seed=3.0)
    squared([(.53, .12), (.535, .225), (.515, .250), (.42, .255)], 'stone', tone=-.05, seed=9.0)
    squared([(.440, .245), (.445, .275), (.415, .300), (.392, .320), (.385, .345), (.380, .930), (.395, .945), (.440, .975), (.470, .990), (.475, 1.050), (.455, 1.075), (.0, 1.085)], 'stone', tone=.10, wave=panel, seed=5.0)


def veins(v, n):
    """Lighter where rain runs off, darker low down."""
    return np.stack([.10 + .30 * np.clip(n[:, 2], -.5, 1) + .15 * noise(v * 3), 0 * v[:, 0], 0 * v[:, 0], np.full(len(v), .8)], 1)


def weathered(v, n, fine):
    return n * (.0016 * fbm(v * 24, 3) - .004 * np.clip(noise(v * 17 + 4) - .28, 0, 1))[:, None] if fine else 0 * v


def flat_shape(outline, y, thick, tone=0.0, kind='marble', tilt=None, relief=None, step=None):
    """A thing cut from a slab seen from the front: outline [(x, z)], convex or nearly; relief(x, z) -> how far its face stands out."""
    o = np.array(outline, float)
    mid = o.mean(0)
    k = 36
    m = len(o)
    zs = np.linspace(0, 1, k)
    v = np.concatenate([mid + (o - mid) * max(z, .003) for z in zs])
    front = np.stack([v[:, 0], np.full(len(v), y), v[:, 1]], 1)
    if relief is not None:
        front[:, 1] -= relief(v[:, 0], v[:, 1])
    side = np.concatenate([np.stack([o[:, 0], np.full(m, y + t), o[:, 1]], 1) for t in (0, thick / 2, thick)])
    if relief is not None:
        side[:m, 1] -= relief(o[:, 0], o[:, 1])
    T = (lambda q: q) if tilt is None else tilt
    f = grid(k, m, wrap_v=True)
    a = T(front)
    c = np.cross(a[f[len(f) // 2][1]] - a[f[len(f) // 2][0]], a[f[len(f) // 2][2]] - a[f[len(f) // 2][0]])
    f = f if c[1] < 0 else [q[::-1] for q in f]
    n = normals(a, f)
    put(kind, a + weathered(a, n, True), f, a + 2.2, veins(a, n) + V(tone, 0, 0, 0))
    b = T(side)
    g = grid(3, m, wrap_v=True)
    c = np.cross(b[g[0][1]] - b[g[0][0]], b[g[0][2]] - b[g[0][0]])
    out = T(np.array([[*(o[0] + (o[0] - mid))[:1], y, (o[0] + (o[0] - mid))[1]]]))[0] - b[0]
    g = g if c @ out > 0 else [q[::-1] for q in g]
    put(kind, b, g, b + 2.2, (tone, 0, 0, .9))
    s = step or max(1, m // 12)
    lo = list(range(0, m, s))
    r = T(np.array([(o[i][0], y - (relief(o[i:i + 1, 0], o[i:i + 1, 1])[0] if relief is not None else 0), o[i][1]) for i in lo] + [(o[i][0], y + thick, o[i][1]) for i in lo]
                   + [(mid[0], y - (relief(mid[None, 0], mid[None, 1])[0] if relief is not None else 0), mid[1])]))
    q = len(lo)
    F = [[i, (i + 1) % q, 2 * q] for i in range(q)] + [[(i + 1) % q, i, q + i, q + (i + 1) % q] for i in range(q)]
    c = np.cross(r[F[0][1]] - r[F[0][0]], r[F[0][2]] - r[F[0][0]])
    low(r, F if c[1] < 0 else [w[::-1] for w in F], True)


def statue_knight():
    """A knight of old, his hands on the pommel of his sword: great helm, surcoat over plate, a cloak behind him, a shield at his side."""
    B = []
    for s in (-1, 1):
        B += [limb((s * .135, .015, .055), (s * .165, -.160, .034), .062, .040), limb((s * .165, -.150, .034), (s * .172, -.205, .026), .038, .022),
              limb((s * .135, .010, .080), (s * .138, .012, .260), .058, .076), limb((s * .138, .012, .260), (s * .134, .0, .450), .076, .064),
              ball(s * .134, -.022, .475, .074, .070, .080), oval(s * .134, -.02, .468, .098, .085) + oval(s * .134, -.02, .484, .098, .085), limb((s * .134, 0, .500), (s * .120, .0, .80), .078, .100)]
        # the arm: two lames under a round shoulder piece, elbow with its fan, a flaring cuff
        B += [ball(s * .262, .0, 1.345, .118, .116, .092), limb((s * .285, -.005, 1.290), (s * .300, -.012, 1.240), .092, .078), limb((s * .300, -.015, 1.250), (s * .312, -.030, 1.190), .080, .068),
              limb((s * .296, -.015, 1.20), (s * .335, -.060, 1.035), .060, .055), ball(s * .338, -.060, 1.030, .068, .070, .066), oval(s * .350, -.050, 1.020, .080, .060) + oval(s * .350, -.050, 1.036, .080, .060),
              limb((s * .335, -.075, 1.020), (s * .150, -.238, 1.000), .058, .050), limb((s * .205, -.195, 1.006), (s * .150, -.240, 1.000), .068, .054)]
    for k in range(4):  # the hands, one over the other, finger by finger
        for s in (-1, 1):
            z = 1.012 - .024 * k + (.012 if s > 0 else 0)
            B.append(limb((s * .078, -.268, z), (s * -.012, -.322 - .004 * k, z - .006), .0165, .0145))
    for s in (-1, 1):
        B.append(ball(s * .092, -.262, .978, .050, .036, .052))
    folds = lambda a, t: (.026 * np.sin(a * 9 + 1.2 * np.sin(a * 2)) + .012 * np.sin(a * 16 + 1)) * np.clip(1.08 - t * 1.15, 0, 1) ** .8 - .05 * np.exp(-((((a + math.pi / 2 + math.pi) % math.tau) - math.pi) / .11) ** 2) * np.clip(1 - t * 1.6, 0, 1)
    B.append(robe([(.400, .262, .205, 0, 0), (.420, .268, .212, 0, 0), (.620, .240, .185, 0, 0), (.820, .205, .155, 0, 0), (.915, .184, .138, 0, 0)], folds))
    B.append(robe([(.880, .186, .140, 0, 0), (.960, .192, .145, 0, -.004), (1.120, .226, .164, 0, -.012), (1.240, .240, .160, 0, -.008), (1.340, .220, .134, 0, 0), (1.410, .130, .104, 0, 0), (1.450, .100, .096, 0, 0)],
                  lambda a, t: .006 * np.sin(a * 11 + 2) * np.clip(1 - t * 2, 0, 1)))
    B += [oval(0, -.002, .895, .206, .158) + oval(0, -.002, .938, .206, .158), oval(0, 0, 1.395, .150, .128) + oval(0, 0, 1.440, .128, .120)]
    # the helm: flat on top, a little wider at the brow
    B += [oval(0, -.020, 1.440, .116, .128) + oval(0, -.022, 1.600, .124, .138) + oval(0, -.018, 1.700, .108, .118) + oval(0, -.016, 1.716, .092, .100)]
    a = np.linspace(math.radians(18), math.radians(162), 90)  # the cloak
    k = 60
    t = np.linspace(0, 1, k)
    rows = []
    for u in t:
        z = 1.395 - 1.345 * u
        w = .235 + .150 * u + .03 * np.sin(u * 3)
        f = (.030 * np.sin(a * 11 + .8 * math.sin(3 * u)) + .012 * np.sin(a * 19 + 2)) * (.25 + u)
        rows.append(np.stack([np.cos(a) * (w + f), .020 + np.sin(a) * (.125 + .135 * u + f), np.full(len(a), z + .012 * math.sin(u * 9))], 1))
    o = np.stack(rows)
    i = o - np.stack([np.cos(a) * .030, np.sin(a) * .030, 0 * a], 1)
    n = len(a)
    f = grid(k, n)
    N = k * n
    F = f + [[N + j for j in q[::-1]] for q in f]
    F += [[x + 1, x, N + x, N + x + 1] for x in range(n - 1)] + [[(k - 1) * n + x, (k - 1) * n + x + 1, N + (k - 1) * n + x + 1, N + (k - 1) * n + x] for x in range(n - 1)]
    F += [[x * n, (x + 1) * n, N + (x + 1) * n, N + x * n] for x in range(k - 1)] + [[(x + 1) * n - 1 + n, (x + 1) * n - 1, N + (x + 1) * n - 1, N + (x + 1) * n - 1 + n] for x in range(k - 1)]
    B.append((np.concatenate([o.reshape(-1, 3), i.reshape(-1, 3)]), F))
    
    def push(v, n, fine):  # a keel down the breastplate, the edge of the plate under it, a step round the neck
        d = weathered(v, n, fine)
        if fine:
            x, y, z = v.T
            on = (y < 0) * (np.abs(x) < .20) * np.clip((z - .96) / .02, 0, 1) * np.clip((1.36 - z) / .02, 0, 1)
            line = lambda q, w: np.clip(1 - np.abs(q) / w, 0, 1)
            d = d + n * (.010 * on * line(x, .020) - .010 * on * line(z - 1.075 - 1.2 * x * x, .007) + .006 * on * line(z - 1.090 - 1.2 * x * x, .010) - .009 * on * line(z - 1.325 + 1.6 * x * x, .007))[:, None]
        return d
    melt('marble', B, .0070, 1600, veins, soft=2, push=push, at_=(0, 0, UP))
    with at((0, 0, UP)):
        m = dict(kind='marble', split=0, chips=.25, wear=1.0, bend=(0, 0), segs=1)
        plank((0, -.305, .012), (0, -.305, .800), .084, .026, up=(0, -1, 0), tone=.15, r=.010, shape=lambda t: .30 + .70 * np.clip(t / .10, 0, 1), rows=(.10,), carve=lambda s, a: (np.abs(a) < .010) & (s > .16) & (s < .74), **m)
        plank((-.165, -.305, .822), (.165, -.305, .822), .044, .040, up=(0, -1, 0), tone=.05, shape=lambda t: .85 + .5 * np.abs(2 * t - 1) ** 3, **m)
        sweep(np.stack([np.zeros(5), np.full(5, -.305), np.linspace(.83, 1.00, 5)], 1), .019, 'marble', sides=6, dense=14, low_every=4, par=(.0, 0, 0, .7))
        lathe([(.0, 1.010), (.030, 1.016), (.044, 1.040), (.044, 1.056), (.030, 1.080), (.0, 1.086)], 'marble', (.1, 0, 0, .8), dense=.005, lo_segs=8, center=(0, -.305), chips=.1, shake=.001)
        for y, z, r in ((0, 1.452, (.126, .138)), (0, 1.690, (.118, .128))):  # rims of the helm
            c = np.arange(44) * math.tau / 44
            sweep(np.stack([r[0] * np.cos(c), -.020 + r[1] * np.sin(c), np.full(44, z)], 1), .0085, 'marble', sides=4, dense=9, closed=True, make_low=False, par=(.1, 0, 0, .9))
        c = np.radians(np.linspace(-166, -14, 24))  # the brow band, its cross and the slits
        sweep(np.stack([.128 * np.cos(c), -.022 + .142 * np.sin(c), np.full(24, 1.622)], 1), .0085, 'marble', sides=4, dense=9, make_low=False, par=(.2, 0, 0, .9))
        sweep(np.stack([.128 * np.cos(c), -.022 + .142 * np.sin(c), np.full(24, 1.588)], 1), .0085, 'marble', sides=4, dense=9, make_low=False, par=(.2, 0, 0, .9))
        sweep(np.stack([np.zeros(8), np.linspace(-.158, -.166, 8), np.linspace(1.455, 1.690, 8)], 1), .0115, 'marble', sides=4, dense=9, make_low=False, par=(.2, 0, 0, .9))
        def ring_(c, u, w, k, thick=.0095):  # the rolled edge of a plate
            t = np.arange(30) * math.tau / 30
            sweep(V(*c) + np.outer(np.cos(t) * k, u) + np.outer(np.sin(t) * k, w), thick, 'marble', sides=4, dense=9, closed=True, make_low=False, par=(.3, 0, 0, .9))
        for s in (-1, 1):
            for p, q, rr in (((.296, -.010, 1.252), (.302, -.016, 1.228), .096), ((.306, -.024, 1.206), (.314, -.034, 1.180), .080), ((.330, -.060, 1.070), (.334, -.062, 1.055), .066), ((.330, -.082, 1.019), (.300, -.105, 1.016), .066),
                             ((.215, -.186, 1.006), (.200, -.198, 1.006), .072), ((.134, .0, .428), (.134, 0, .440), .076), ((.134, 0, .505), (.134, 0, .520), .080), ((.136, .010, .105), (.136, .010, .120), .066)):
                p, q = V(p[0] * s, p[1], p[2]), V(q[0] * s, q[1], q[2])
                d = unit(q - p)
                u = unit(np.cross(d, V(.3, 1, .2)))
                ring_(p, u, np.cross(d, u), rr)
        for s in (-1, 1):
            c = np.radians(np.linspace(-90 + s * 7, -90 + s * 58, 14))
            q = np.stack([.1275 * np.cos(c), -.022 + .1415 * np.sin(c)], 1)
            v = np.concatenate([np.column_stack([q * 1.012, np.full(14, z)]) for z in (1.594, 1.616)])
            g = grid(2, 14)
            g = g if np.cross(v[g[0][1]] - v[g[0][0]], v[g[0][2]] - v[g[0][0]])[1] < 0 else [w[::-1] for w in g]
            put('void', v, g, v, (.004, .004, .004, .9))
            for i in range(9):  # and its breaths
                a = math.radians(-90 + s * (16 + 13 * (i % 3)))
                p = V(.1262 * math.cos(a), -.022 + .1395 * math.sin(a), 1.555 - .026 * (i // 3))
                nail(p, (math.cos(a), math.sin(a), 0), .0050, 'hole')
        c = np.linspace(0, math.tau, 60)
        sweep(np.stack([.2075 * np.cos(c), -.002 + .160 * np.sin(c), np.full(60, .917)], 1), .0105, 'marble', sides=4, dense=9, make_low=False, flat=1.6, par=(.1, 0, 0, .9))
        plank((-.030, -.168, .917), (.030, -.168, .917), .050, .014, up=(0, -1, 0), tone=.2, make_low=False, **{**m, 'segs': 1})
        sweep(np.array([(.022, -.170, .905), (.028, -.176, .82), (.024, -.186, .74), (.030, -.196, .66)]), .012, 'marble', sides=4, dense=9, make_low=False, flat=.5, par=(.1, 0, 0, .9))
        # the shield leans on his leg
        u = np.linspace(0, 1, 15)
        half = np.stack([.185 * np.clip(1 - np.clip((u - .28) / .72, 0, 1) ** 2.1, 0, 1), .745 - .745 * u], 1)
        top = np.stack([np.linspace(-.185, .185, 9)[1:-1], .745 + .030 * np.cos(np.linspace(-1.5, 1.5, 9)[1:-1])], 1)
        edge = np.concatenate([half * (-1, 1), half[::-1][1:], top[::-1]])

        def crest(x, z):
            w = .185 * np.clip(1 - np.clip(((.745 - z) / .745 - .28) / .72, 0, 1) ** 2.1, .0, 1)
            rim = np.clip(1 - np.abs(w - np.abs(x) - .012) / .012, 0, 1) * .010
            bow = .050 * np.clip(1 - (x / .19) ** 2, 0, 1)
            cross = np.clip((.026 - np.abs(x)) / .006, 0, 1) * (np.abs(x) < w - .03) + np.clip((.026 - np.abs(z - .50)) / .006, 0, 1) * (np.abs(x) < w - .035)
            boss = .022 * np.clip(1 - np.hypot(x, z - .50) / .055, 0, 1) ** .5
            return bow + rim + .012 * np.clip(cross, 0, 1) * (z > .06) + boss
        with at((.345, -.235, .010), np.array([(math.cos(.30), -math.sin(.30), 0), (math.sin(.30), math.cos(.30), 0), (0, 0, 1)]) @ lean(9)):
            flat_shape(edge, 0, .030, relief=crest, step=3)


def statue_scholar():
    """A scholar of old reading: a hooded gown in deep folds, a long beard, a great book open on his arm."""
    fold = lambda a, t: (.034 * np.sin(a * 8 + 1.4 * np.sin(a * 2 + 1)) + .016 * np.sin(a * 17 + 3 * t)) * np.clip(1.10 - t * .95, 0, 1) ** 1.1
    B = [robe([(.0, .300, .262, 0, .02), (.030, .305, .268, 0, .02), (.300, .262, .222, 0, .02), (.620, .222, .180, 0, .015), (.900, .196, .156, 0, .01), (1.120, .214, .156, 0, .01), (1.280, .222, .140, 0, .01), (1.370, .180, .118, 0, .015), (1.440, .110, .100, 0, .01)], fold, 260, 90)]
    for s in (-1, 1):
        B += [ball(s * .215, .01, 1.310, .092, .090, .082), limb((s * .228, .0, 1.290), (s * .300, -.055, 1.060), .080, .076), limb((s * .300, -.060, 1.050), (s * .150, -.250, 1.060), .074, .064)]
        # the wide sleeve hangs from the forearm
        q = lambda t: V(s * (.300 - .155 * t), -.060 - .190 * t, 1.050 + .010 * t)
        for i in range(6):
            t = i / 5
            p = q(t)
            B.append(limb(p, p + V(s * .010, .010, -.105 - .160 * math.sin(math.pi * min(1, t * .75 + .28)) + .02 * (i % 2)), .052, .022 + .010 * (i % 2)))
        B += [ball(s * .120, -.285, 1.052, .042, .046, .026)] + [limb((s * (.150 - .030 * i), -.300, 1.045), (s * (.146 - .030 * i), -.372, 1.074 + .004 * i), .0135, .0115) for i in range(4)] + [limb((s * .160, -.275, 1.075), (s * .115, -.320, 1.112), .0145, .012)]
        B.append(limb((s * .105, -.175, .035), (s * .118, -.262, .026), .050, .036))
    # head, face, beard
    B += [ball(0, -.045, 1.572, .088, .104, .120), limb((-.052, -.132, 1.606), (.052, -.132, 1.606), .0175), limb((0, -.142, 1.600), (0, -.176, 1.546), .0120, .0200), ball(-.020, -.152, 1.544, .013), ball(.020, -.152, 1.544, .013)]
    for s in (-1, 1):
        B += [ball(s * .046, -.116, 1.548, .029, .026, .022), limb((s * .008, -.158, 1.526), (s * .066, -.122, 1.494), .0155, .010), limb((s * .085, -.075, 1.56), (s * .068, -.100, 1.45), .022, .030)]
    B += [ball(0, -.118, 1.455, .066, .050, .052) + ball(0, -.180, 1.350, .058, .034, .050) + ball(.006, -.192, 1.235, .026, .020, .020), limb((0, -.150, 1.500), (0, -.185, 1.40), .030, .034)]
    # the hood stands open round the face, in three deep folds, and lies in more of them on the shoulders
    a = np.linspace(math.radians(-58), math.radians(238), 26)
    for r, y, w in ((.130, -.094, .023), (.139, -.040, .044), (.128, .040, .062)):
        ring = [(math.cos(b) * (r + .006 * math.sin(b * 3)), y + .022 * math.sin(b), 1.575 + math.sin(b) * (r + .030)) for b in a]
        B += [limb(p, q, w) for p, q in zip(ring, ring[1:])]
    B += [ball(0, .055, 1.590, .122, .095, .146), limb((0, .10, 1.60), (0, .165, 1.43), .072, .045)]
    for s in (-1, 1):
        B.append(limb((s * .112, -.060, 1.460), (s * .048, -.128, 1.392), .032, .028))
    c = np.arange(29) * math.tau / 28
    for i, w in ((0, .030), (1, .044)):
        r = .146 + .046 * i
        ring = [(math.cos(b) * r * 1.12, .005 + math.sin(b) * r * .82 - .012 * i * (math.sin(b) < 0), 1.432 - .058 * i + .016 * math.sin(b * 2 + i * 2)) for b in c]
        B += [limb(p, q, w) for p, q in zip(ring, ring[1:])]

    def push(v, n, fine):
        d = weathered(v, n, fine)
        x, y, z = v.T
        if not fine:
            eyes = sum(np.exp(-(((x - s * .036) / .017) ** 2 + ((z - 1.578) / .011) ** 2)) for s in (-1, 1)) * (y < -.09)
            return d + np.outer(eyes * .019, (0, 1, 0))
        here = np.clip((1.475 - z) / .03, 0, 1) * np.clip((z - 1.20) / .02, 0, 1) * np.clip((.082 - np.abs(x)) / .015, 0, 1) * np.clip((-.115 - y) / .02, 0, 1)
        lock = np.sin(x * 210 * (1 + 1.1 * np.clip((1.47 - z) / .27, 0, 1)) + 1.6 * np.sin(z * 30 + x * 20))
        lid = sum(np.exp(-(((x - s * .036) / .015) ** 2 + ((z - 1.571 + .8 * (np.abs(x) - .036) ** 2 * 20) / .0035) ** 2)) for s in (-1, 1)) * (y < -.09)
        return d + n * (.0085 * here * lock - .005 * lid)[:, None]
    melt('marble', B, .0070, 1900, veins, soft=2, push=push, at_=(0, 0, UP))
    with at((0, 0, UP)):
        m = dict(kind='marble', split=0, chips=.2, wear=1.0, bend=(0, 0), segs=1)
        for s in (-1, 1):  # the book
            up = unit(V(s * -.24, -.52, .80))
            a, b = V(s * .008, -.440, 1.094), V(s * .008, -.262, 1.212)
            side = unit(np.cross(up, b - a)) * s
            side = side if side[0] * s > 0 else -side
            plank(a + side * .100 - up * .020, b + side * .100 - up * .020, .212, .016, up=up, tone=.0, r=.005, **m)
            plank(a + side * .094 + up * .004, b + side * .094 + up * .004, .180, .030, up=up, tone=.35, r=.007, carve=lambda t, x: (np.abs((t / .0145) % 1 - .5) < .20) & (np.abs(x) < .066) & (t > .025) & (t < .185) & (np.sin(np.floor(t / .0145) * 5.1 + x * 160) > -.75), **m)
        for x, top in ((-.052, .30), (.050, .24)):  # the ends of his girdle
            t = np.linspace(0, 1, 14)
            sweep(np.stack([x + .012 * np.sin(t * 5), -.158 - .070 * t - .012 * np.sin(t * 7), .905 - (.905 - top - .22) * t], 1), .0125, 'marble', sides=4, dense=10, strands=2, twist=120, low_every=4, par=(.1, 0, 0, .9))
        c = np.arange(60) * math.tau / 60
        sweep(np.stack([.206 * np.cos(c), .010 + .166 * np.sin(c), .905 + .006 * np.sin(c * 2)], 1), .0135, 'marble', sides=4, dense=10, make_low=False, closed=True, par=(.1, 0, 0, .9))


def statues():
    """Both on one tile, the same pedestal under them: poses() parts them."""
    pedestal(((.200, 1.3), (.266, 4.1)))
    with at((-3, 0, 0)):
        statue_knight()
    with at((3, 0, 0)):
        statue_scholar()


def poses(lo):
    import bmesh
    import bpy
    out = {}
    for name, x in (('statue_knight', -3), ('statue_scholar', 3)):
        o = lo.copy()
        o.data = lo.data.copy()
        o.name = o.data.name = name
        bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x * -x > 1.5 * 3], context='VERTS')
        for v in bm.verts:
            if abs(v.co.x) > 1.5:
                v.co.x -= x
        bm.normal_update()
        bm.to_mesh(o.data)
        bm.free()
        out[name] = o
    return out


def cliff(wide, high):
    """Broken rock round a dark opening of that half width and height, bedded in leaning layers, its mouth to the viewer. Only what the camera can see is kept."""
    rng = shapes.RNG[0]

    def boulder(x, y, z, r, k=(1, 1, 1), m=15):  # an angular block: the hull of a few points on an egg
        d = unit(rng.normal(size=(m, 3)))
        d = np.sign(d) * np.abs(d) ** .75
        tip = d * V(*k) * r * rng.uniform(.86, 1.08, (m, 1))
        c, s = math.cos(.20), math.sin(.20)
        return [(x + p[0] * c - p[2] * s, y + p[1], z + p[0] * s + p[2] * c) for p in tip]
    B = [boulder(-wide - .62, .55, .62, .92, (.88, 1.0, 1.15), 20), boulder(wide + .92, .72, .72, 1.06, (.90, 1.0, 1.10), 20),  # the two great masses beside it, the slab across them, the one on top
         boulder(-.05, .60, high + .34, 1.30, (1.38, .78, .46), 24), boulder(wide + .62, .80, 1.50, .80, (1, .9, .85), 20), boulder(-wide - .50, .80, 1.42, .72, (1, .9, .85), 20), boulder(.35, 1.15, high + .92, 1.0, (1.15, .80, .70), 20), boulder(-.75, 1.25, high + .28, .85, (1, .8, .8), 18),
         boulder(0, 1.85, 1.0, 1.60, (1.40, .50, 1.05), 28), boulder(-1.2, 1.75, .55, .95, (1, .6, .95), 20), boulder(1.45, 1.75, .55, 1.0, (1, .6, .95), 20)]
    for x, y, z, r in ((-wide - .30, .02, .26, .36), (-wide - .24, .10, .98, .33), (wide + .26, .04, .30, .40), (wide + .34, .12, 1.08, .36), (-wide - 1.25, .35, .30, .46), (wide + 1.40, .30, .34, .50), (wide + 1.22, .55, 1.25, .44), (-wide - 1.05, .75, 1.18, .42),
                       (-.55, .20, high + .12, .30), (.62, .16, high + .20, .34), (.10, .55, high + 1.10, .40), (-wide - 1.45, 1.25, .30, .50), (wide + 1.75, 1.20, .32, .52)):
        B.append(boulder(x + rnd(.03), y, z, r * 1.08, (1.1, 1, .85), 14))
    for i in range(26):  # what has come down lies at its foot
        s = (-1, 1)[i % 2]
        x = s * (wide + rnd(-.18, 1.55))
        k = rnd(.05, .15) * (1.5 if i % 7 == 0 else 1)
        B.append(boulder(x, -.30 - .28 * abs(rnd(1)) + .20 * max(0, abs(x) - wide - .8), k * .45, k, (1.15, 1, .8), 11))

    def push(v, n, fine):
        bed = v @ unit(V(-.20, .10, 1.0))
        if not fine:
            return n * (.036 * fbm(v * 1.8 + 5, 2))[:, None]
        q = bed / .115 + 1.5 * noise(v * 1.3 + 9)
        g = np.abs(q - np.round(q))
        some = np.clip(noise(v * 1.9 + 30) * 2.2 + .35, 0, 1)
        crack = np.abs(noise(v * (2.0, 2.0, 1.7) + 60))
        d = .020 * fbm(v * 6, 4) - .030 * np.clip(1 - g / .10, 0, 1) * some - .030 * np.clip(1 - crack / .028, 0, 1) * some + .010 * (np.floor(q) % 2) * some
        return n * d[:, None]

    def tone(v, n):
        deep = np.clip((v[:, 1] - .20) / .85, 0, 1) * (np.abs(v[:, 0]) < wide + .25) * (v[:, 2] < high + .25)
        bed = np.floor((v @ unit(V(-.20, .10, 1.0))) / .115 + 1.5 * noise(v * 1.3 + 9))
        return np.stack([.18 * np.sin(bed * 2.4) + .15 * noise(v * 1.1) - 5.0 * deep, 0 * bed, 0 * bed, np.full(len(v), .7)], 1)
    melt('cliff', B, .018, 2500, tone, soft=1, push=push, keep=lambda c, n: (c[:, 2] > .0) & ((c[:, 1] < 1.6) | (n[:, 1] < .60) | (n[:, 2] > .3)))
    # the way in: a round tunnel that runs back and down into the dark, its floor trodden earth
    def tunnel(n, m):
        t, u = np.repeat(np.linspace(0, 1, m), n), np.tile(np.linspace(0, 1, n), m)
        c = np.radians(-20 + 220 * u)
        k = 1 - .45 * t ** 2
        return np.stack([np.cos(c) * (wide + .16) * k, .42 + 1.25 * t, .62 + np.sin(c) * (high - .50) * k - .25 * t ** 2], 1), t
    v, t = tunnel(60, 40)
    v = v + .05 * np.stack([noise(v * 3), 0 * t, noise(v * 3 + 9)], 1) * (1 - t)[:, None]
    f = grid(40, 60)
    f = f if normals(v, f)[30 + 60 * 5][2] < 0 else [q[::-1] for q in f]
    dark = np.outer(np.clip(1 - t * 2.6, 0, 1) ** 2, (.040, .034, .028))
    put('void', v, f, v, np.concatenate([dark, 0 * dark[:, :1] + 1], 1))
    v, _ = tunnel(9, 4)
    f = grid(4, 9)
    low(v, f if normals(v, f)[4 + 9][2] < 0 else [q[::-1] for q in f], True)
    end = v[-9:]
    low(end, [[0, i, i + 1] for i in range(1, 8)] if np.cross(end[1] - end[0], end[2] - end[0])[1] < 0 else [[0, i + 1, i] for i in range(1, 8)])
    v, _ = tunnel(60, 40)
    end = v[-60:]
    put('void', end, [[0, i, i + 1] for i in range(1, 59)] if np.cross(end[20] - end[0], end[40] - end[0])[1] < 0 else [[0, i + 1, i] for i in range(1, 59)], end, (0, 0, 0, 1))
    x, y = np.tile(np.linspace(-1, 1, 60), 50), np.repeat(np.linspace(0, 1, 50), 60)
    v = np.stack([x * (wide + .30), .10 + 1.6 * y + .10 * noise(np.stack([x * 3, y, 0 * x], 1)) * (1 - y), .020 + 0 * x], 1)
    g = grid(50, 60)
    put('void', v, g if normals(v, g)[900][2] > 0 else [h[::-1] for h in g], v, np.concatenate([np.outer(np.clip(1 - y * 1.7, 0, 1) ** 1.6 * (1 + .9 * fbm(v * 9, 3)), (.075, .055, .038)), 0 * v[:, :1] + 1], 1))
    q = v.reshape(50, 60, 3)[[0, 25, 49]][:, [0, 12, 24, 36, 48, 59]].reshape(-1, 3)
    f = grid(3, 6)
    low(q, f if normals(q, f)[7][2] > 0 else [g[::-1] for g in f])


def cave_rock():
    cliff(.86, 1.62)
