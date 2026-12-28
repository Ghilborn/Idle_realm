"""What the rooms of homes and shops still lacked (S3-19): furniture on one tile ('home'), the things of trades on another ('trade'). Each lies in a square of its own, its
front to -y; poses() cuts them apart. What hangs on a wall has its back at y = .5. Everything the owner has a model of is taken from there instead: decor list, owners_in.py."""
import math
import numpy as np
from contextlib import contextmanager
from shapes import *
from shapes import XF
import shapes

V = lambda *a: np.array(a, float)
GRID = 2.6  # between two pieces
RED, YELLOW, GREEN, BLUE, CREAM = (.30, .035, .022, 1), (.50, .27, .045, 1), (.10, .17, .035, 1), (.05, .10, .17, 1), (.62, .55, .42, 1)


@contextmanager
def at(p, m=None):
    XF.append((np.eye(3) if m is None else np.asarray(m, float), np.asarray(p, float)))
    yield
    XF.pop()


def rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array({'x': [(1, 0, 0), (0, c, s), (0, -s, c)], 'y': [(c, 0, -s), (0, 1, 0), (s, 0, c)], 'z': [(c, s, 0), (-s, c, 0), (0, 0, 1)]}[axis], float).T


def P(p, q, w, th, up=(0, -1, 0), kind='oak', **k):
    """A joiner's board: planed, hardly weathered."""
    k = {**dict(tone=rnd(.22), age=.04, wear=.6, chips=.06, split=.08, segs=1, bend=(0, 0)), **k}
    plank(p, q, w, th, up=up, kind=kind, **k)


def T(profile, kind='clay', par=(0, 0, 0, .6), c=(0, 0), segs=9, **k):
    lathe(profile, kind, par, **{**dict(dense=.005, lo_segs=segs, shake=.0008, chips=0, worn=0, seed=rnd(40), center=c), **k})


def top(w, d, z, n=3, kind='oak', th=.045):
    """A table top of n boards along x."""
    for i in range(n):
        y = -d / 2 + d * (i + .5) / n
        P((-w / 2 + rnd(.004), y, z), (w / 2 + rnd(.004), y, z), d / n - .003, th, up=(0, 0, 1), kind=kind, wear=.8, tone=rnd(.3), segs=2)


def panel(x0, x1, z0, z1, y, kind='oak', rail=.062, knob=None):
    """A framed door or drawer front in the plane y."""
    P(((x0 + x1) / 2, y + .010, z0 + .01), ((x0 + x1) / 2, y + .010, z1 - .01), x1 - x0 - .02, .018, kind=kind, tone=-.12)
    for x in (x0 + rail / 2, x1 - rail / 2):
        P((x, y - .006, z0), (x, y - .006, z1), rail, .026, kind=kind, tone=.05)
    for z in (z0 + rail / 2, z1 - rail / 2):
        P((x0 + rail, y - .005, z), (x1 - rail, y - .005, z), rail, .024, kind=kind, tone=.10)
    if knob:
        with at((knob[0], y - .018, knob[1]), rot('x', 90)):
            lathe([(.007, 0), (.008, .012), (.017, .020), (.013, .034), (0, .037)], 'brass', (.20, .115, .035, 1), dense=.003, lo_segs=5, shake=0, chips=0, worn=0, lo_rows=[0, 2, 4])


def legs(w, d, h, r=.055, kind='oak', turned=False):
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            if turned:
                lathe([(.018, 0), (.026, .03), (.017, .06), (.030, h * .45), (.020, h * .62), (.030, h * .72), (.030, h)], kind, (rnd(.2), .05, 0, .6), dense=.005, lo_segs=6, shake=.0005, chips=0, worn=.2, center=(x, y), lo_rows=[0, 3, 4, 6])
            else:
                P((x, y, 0), (x, y, h), r, r, kind=kind)


def pot(c, z, r, h, kind='clay', tone=0.0, lid=False, full=None):
    prof = [(r * .62, z), (r * .98, z + h * .30), (r, z + h * .52), (r * .72, z + h * .80), (r * .60, z + h * .88), (r * .72, z + h)]
    prof += [(r * .55, z + h * 1.0), (0, z + h * 1.02)]
    T(prof, kind, tone if isinstance(tone, tuple) else (tone, 0, 0, .5), c=c, segs=7 if r > .09 else 6, lo_rows=[0, 2, 4, 7])
    if lid:
        T([(r * .74, z + h), (r * .74, z + h * 1.06), (r * .2, z + h * 1.12), (r * .14, z + h * 1.22), (0, z + h * 1.24)], 'linen', (rnd(.2), .5, 0, .5), c=c, segs=7, lo_rows=[0, 1, 2, 4])


def plate(x, y, z, r, par=CREAM, stand=False):
    prof = [(r * .55, 0), (r, .012), (r, .018), (r * .62, .012), (0, .010)]
    with at((x, y, z + (r if stand else 0)), rot('x', 78) if stand else None):
        lathe(prof, 'glaze', par, dense=.004, lo_segs=10, shake=.0004, chips=0, worn=0, seed=rnd(30), lo_rows=[0, 2, 4])


def mound(c, z, r, h, kind, par=(0, 0, 0, .5), rough=.010, lo=8):
    T([(r, z), (r * .80, z + h * .55), (r * .42, z + h * .90), (0, z + h)], kind, par, c=c, segs=lo, shake=rough, dense=.006)


def balls(c, z, r, h, kind, pars, big=.036, n=None, flat=.9):
    """Fruit heaped in a round thing: many balls for the picture, one dome for the light mesh."""
    lv = [[(c[0] + q * math.cos(a), c[1] + q * math.sin(a), z + k) for a in np.arange(9) * math.tau / 9] for q, k in ((r, .0), (r * .72, h * .66))]
    low(np.array(lv[0] + lv[1] + [(c[0], c[1], z + h)]), grid(2, 9, wrap_v=True)[0:0] + [[i, (i + 1) % 9, 9 + (i + 1) % 9, 9 + i] for i in range(9)] + [[9 + i, 9 + (i + 1) % 9, 18] for i in range(9)], True)
    k = n or int(2.6 * (r / big) ** 2 * .62)
    u, w = np.repeat(np.linspace(0, math.pi, 13), 20), np.tile(np.arange(20) * math.tau / 20, 13)
    s = np.stack([np.sin(u) * np.cos(w), np.sin(u) * np.sin(w), np.cos(u)], 1)
    f = grid(13, 20, wrap_v=True)
    f = f if normals(s, f)[130] @ s[130] > 0 else [q[::-1] for q in f]
    for i in range(k):
        q = math.sqrt((i + .5) / k) * (r - big * .55)
        a = i * 2.39996
        zz = z + h * (1 - (q / r) ** 2) * .86 - big * .30
        m = rot('z', rnd(180)) @ rot('x', rnd(60))
        b = big * (1 + rnd(.12))
        v = (s * V(1, 1, flat)) @ m.T * b + V(c[0] + q * math.cos(a), c[1] + q * math.sin(a), zz)
        par = pars[i % len(pars)]
        put(kind, v, f, s * b + rnd(30), par)


def basket(c, z, r, h, handle=False):
    lathe([(r * .80, z), (r * .97, z + h * .5), (r * 1.04, z + h), (r * .94, z + h), (r * .80, z + h * .55)], 'wicker', (rnd(.25), .1, 0, .5), dense=.004, lo_segs=10, shake=.0006, chips=0, worn=0, center=c, seed=rnd(30),
          wave=lambda a, zz, *s: .0050 * np.sign(np.sin(a * 14)) * np.sin(zz / .0105) if np.size(a) > 1 else np.zeros(np.size(a)), lo_rows=[0, 1, 2, 3])
    x = np.arange(40) * math.tau / 40
    sweep(np.stack([c[0] + r * 1.01 * np.cos(x), c[1] + r * 1.01 * np.sin(x), z + h + 0 * x], 1), .012, 'wicker', dense=8, closed=True, strands=2, twist=60, make_low=False)


def cask_up(c, z, r, h, kind='oak', n=12):
    """A barrel that stands: its staves bend outward, four hoops."""
    for i in range(n):
        a = i * math.tau / n
        d = V(math.cos(a), math.sin(a), 0)
        P(V(c[0], c[1], z) + d * r * .86, V(c[0], c[1], z + h) + d * r * .86, math.tau * r * .885 / n, .020, up=d, kind=kind, segs=2, tone=rnd(.35), age=.15, shape=lambda t: 1 + .13 * np.sin(math.pi * t), curve=lambda t, d=d: d * (r * .14 * np.sin(math.pi * t))[:, None], r=.004)
    for t in (.07, .27, .73, .93):
        q = r * (.86 + .14 * math.sin(math.pi * t)) + .0125
        T([(q - .010, z + h * t - .018), (q, z + h * t - .018), (q, z + h * t + .018), (q - .010, z + h * t + .018)], 'iron', (0, .4, 0, .8), c=c, segs=14, lo_rows=[1, 2])
        shapes.LO.pop()


# ---- the home ---------------------------------------------------------------------------------------------------------------------
def wardrobe():
    w, d, h = .98, .50, 1.80
    for s in (-1, 1):
        for i in range(2):
            P((s * (w / 2 - .015), -d / 4 + i * d / 2, .07), (s * (w / 2 - .015), -d / 4 + i * d / 2, h - .06), d / 2 - .002, .03, up=(s, 0, 0), kind='dark')
        P((s * (w / 2 - .035), -d / 2 - .004, .0), (s * (w / 2 - .035), -d / 2 - .004, h - .05), .07, .035, kind='dark', tone=.15)
    P((-w / 2, 0, .10), (w / 2, 0, .10), d, .03, up=(0, 0, 1), kind='dark')
    P((-w / 2 - .02, -d / 2 - .012, .075), (w / 2 + .02, -d / 2 - .012, .075), .11, .034, kind='dark')
    P((-w / 2 - .035, -.01, h - .035), (w / 2 + .035, -.01, h - .035), d + .07, .050, up=(0, 0, 1), kind='dark', wear=.9)
    P((-w / 2 - .055, -.015, h + .012), (w / 2 + .055, -.015, h + .012), d + .11, .042, up=(0, 0, 1), kind='dark', wear=.9, tone=.12)
    for s in (-1, 1):
        a, b = sorted((s * .004, s * (w / 2 - .073)))
        panel(a, b, .135, h - .075, -d / 2 - .008, 'dark', knob=(s * .040, .92))
        P(((a + .05), -d / 2 - .012, .98), ((b - .05), -d / 2 - .012, .98), .07, .022, kind='dark')
        for z in (.36, h - .30):
            P((s * (w / 2 - .075), -d / 2 - .026, z), (s * (w / 2 - .245), -d / 2 - .026, z), .030, .007, kind='iron', make_low=False)


def hutch():
    """A cupboard of two doors under an open rack: plates on their edge, jugs and pots."""
    w, d, h = .98, .46, .86
    for s in (-1, 1):
        P((s * (w / 2 - .015), 0, 0), (s * (w / 2 - .015), 0, h - .02), d, .03, up=(s, 0, 0))
        P((s * (w / 2 - .03), -d / 2 - .004, 0), (s * (w / 2 - .03), -d / 2 - .004, h - .02), .06, .03)
        P((s * (w / 2 - .02), .13, h), (s * (w / 2 - .02), .13, 1.80), .20, .030, up=(s, 0, 0))
    P((-w / 2, -d / 2 - .002, .06), (w / 2, -d / 2 - .002, .06), .12, .03)
    P((-w / 2 - .02, -.01, h), (w / 2 + .02, -.01, h), d + .05, .042, up=(0, 0, 1), wear=.9, tone=.2, segs=2)
    for s in (-1, 1):
        a, b = sorted((s * .004, s * (w / 2 - .062)))
        panel(a, b, .125, h - .035, -d / 2 - .006, knob=(s * .045, .52))
    for i in range(5):
        x = -w / 2 + .04 + (w - .08) * (i + .5) / 5
        P((x, .222, h), (x, .222, 1.80), (w - .08) / 5 - .003, .014, tone=rnd(.3) - .25)
    for z in (1.22, 1.52):
        P((-w / 2 + .03, .13, z), (w / 2 - .03, .13, z), .18, .024, up=(0, 0, 1))
        P((-w / 2 + .03, .045, z + .022), (w / 2 - .03, .045, z + .022), .022, .012, make_low=False)
    P((-w / 2 - .03, .12, 1.815), (w / 2 + .03, .12, 1.815), .25, .040, up=(0, 0, 1), wear=.9, tone=.1)
    for i, (x, r) in enumerate(((-.33, .115), (-.10, .115), (.13, .115), (.345, .10))):
        plate(x, .165, 1.235, r, (BLUE, CREAM, BLUE, CREAM)[i], True)
    for x, r, k, t in ((-.34, .075, .17, .2), (-.15, .055, .12, -.2), (.03, .080, .15, .0), (.22, .060, .19, .3), (.37, .055, .12, -.1)):
        pot((x, .12), 1.535, r, k, 'clay', t)
    pot((-.30, .02), h + .022, .11, .23, 'clay', -.2, lid=True), pot((-.02, .06), h + .022, .085, .16, 'clay', .25), pot((.30, .0), h + .022, .12, .20, 'copper', 0)
    T([(.10, h + .022), (.15, h + .085), (.142, h + .085), (0, h + .040)], 'glaze', CREAM, c=(.13, -.12), segs=9)


def washstand():
    """Basin and jug, a cloth over the rail, a small mirror on the wall over it."""
    w, d, h = .66, .42, .76
    for x in (-w / 2 + .03, w / 2 - .03):
        for y in (-d / 2 + .03, d / 2 - .03):
            P((x, y, 0), (x, y, h), .046, .046, kind='dark')
    P((-w / 2 - .02, 0, h), (w / 2 + .02, 0, h), d + .04, .034, up=(0, 0, 1), kind='dark', wear=.9)
    P((-w / 2 + .03, 0, .20), (w / 2 - .03, 0, .20), d - .05, .024, up=(0, 0, 1), kind='dark')
    P((-w / 2 + .05, -d / 2 + .02, h - .075), (w / 2 - .05, -d / 2 + .02, h - .075), .10, .022, kind='dark')
    P((-w / 2 - .01, d / 2, h + .065), (w / 2 + .01, d / 2, h + .065), .10, .020, kind='dark')
    z = h + .017
    T([(.075, z), (.13, z + .035), (.195, z + .105), (.205, z + .115), (.190, z + .112), (.120, z + .045)], 'glaze', CREAM, c=(-.03, -.02), segs=14, dense=.004)
    T([(.165, z + .080), (0, z + .080)], 'void', (.20, .26, .28, 1), c=(-.03, -.02), segs=10)
    pot((-.12, 0), .213, .095, .24, 'glaze', CREAM), pot((.14, .02), .213, .075, .13, 'clay', 0)
    x = np.linspace(-1, 1, 12)
    pts = np.stack([np.full(12, w / 2 + .012), np.full(12, 0.0), h - .02 - .36 * np.linspace(0, 1, 12)], 1)
    P(pts[0], pts[-1], .24, .022, up=(1, 0, 0), kind='linen', tone=0, chips=0, split=0, segs=2, r=.009)
    zz = 1.40  # the mirror
    for s in (-1, 1):
        P((s * .175, .475, zz - .25), (s * .175, .475, zz + .25), .050, .034, kind='dark', tone=.2)
        P((-.20, .474, zz + s * .245), (.20, .474, zz + s * .245), .050, .034, kind='dark', tone=.2)
    P((-.11, .474, zz + .285), (.11, .474, zz + .285), .060, .030, kind='dark', tone=.3)
    P((0, .484, zz - .23), (0, .484, zz + .23), .33, .012, kind='void_glass', tone=0, chips=0, split=0)


def nightstand():
    w, d, h = .46, .40, .56
    for x in (-w / 2 + .025, w / 2 - .025):
        for y in (-d / 2 + .025, d / 2 - .025):
            P((x, y, 0), (x, y, h), .044, .044, kind='dark')
    P((-w / 2 - .02, 0, h), (w / 2 + .02, 0, h), d + .04, .032, up=(0, 0, 1), kind='dark', wear=.9)
    panel(-w / 2 + .05, w / 2 - .05, h - .19, h - .03, -d / 2 + .008, 'dark', rail=.035, knob=(0, h - .11))
    for s in (-1, 1):
        P((s * (w / 2 - .02), -d / 2 + .05, h - .11), (s * (w / 2 - .02), d / 2 - .05, h - .11), .17, .02, up=(s, 0, 0), kind='dark')
    P((-w / 2 + .02, 0, .15), (w / 2 - .02, 0, .15), d - .04, .022, up=(0, 0, 1), kind='dark')
    P((-.13, -.02, .185), (.12, .0, .185), .17, .045, up=(0, 0, 1), kind='leather', tone=-.2, chips=0), P((-.10, .0, .228), (.11, -.02, .228), .15, .036, up=(0, 0, 1), kind='cloth_green', tone=0, chips=0)


def armchair():
    """A small wing chair in worn leather: he sits in it, it does not swallow him."""
    k = dict(kind='leather', age=0, chips=0, split=0, wear=.5)
    for x in (-.24, .24):
        lathe([(.016, 0), (.028, .04), (.020, .09), (.032, .20)], 'dark', (0, 0, 0, .6), dense=.005, lo_segs=5, shake=0, chips=0, worn=0, center=(x, -.23), lo_rows=[0, 1, 3])
        P((x, .22, 0), (x, .19, .24), .045, .045, kind='dark')
    P((-.27, -.01, .245), (.27, -.01, .245), .52, .12, up=(0, 0, 1), r=.03, tone=-.2, **k)
    P((-.215, -.045, .355), (.215, -.045, .355), .47, .115, up=(0, 0, 1), r=.045, tone=.15, soft=1, segs=2, **k)  # the cushion
    P((0, .175, .30), (0, .275, 1.02), .46, .095, up=(0, -1, .14), r=.040, tone=.10, segs=3, soft=1, shape=lambda t: 1 - .10 * np.clip((t - .75) * 4, 0, 1) ** 2, **k)
    for s in (-1, 1):
        P((s * .275, -.255, .43), (s * .275, .20, .45), .24, .060, up=(s, 0, 0), r=.024, tone=0, **k)
        P((s * .285, -.270, .565), (s * .280, .19, .580), .090, .070, up=(0, 0, 1), r=.030, tone=.25, segs=2, **k)  # the arm he leans on
        P((s * .248, .13, .60), (s * .235, .185, .985), .17, .050, up=(s, 0, 0), r=.022, tone=.05, shape=lambda t: .65 + .5 * np.sin(math.pi * np.clip(t * .9 + .1, 0, 1)), segs=2, **k)
        for z in np.linspace(.33, .55, 7):
            nail((s * .275, -.262, z), (0, -1, 0), .009, 'brass_nail')
    for x in np.linspace(-.24, .24, 13):
        nail((x, -.272, .20), (0, -1, 0), .009, 'brass_nail')
    for x, z in ((-.10, .62), (.10, .62), (0, .76), (-.11, .88), (.11, .88)):
        nail((x, .145 + (z - .30) * .139 - .010, z), (0, -1, .14), .014, 'leather_dark')


def desk():
    w, d, h = 1.12, .56, .75
    legs(w - .10, d - .09, h - .02, turned=True)
    top(w, d, h, 2)
    for s in (-1, 1):
        P((s * (w / 2 - .06), -d / 2 + .06, h - .09), (s * (w / 2 - .06), d / 2 - .06, h - .09), .13, .022, up=(s, 0, 0))
    panel(-w / 2 + .09, -.005, h - .155, h - .028, -d / 2 + .036, rail=.030, knob=(-.24, h - .09))
    panel(.005, w / 2 - .09, h - .155, h - .028, -d / 2 + .036, rail=.030, knob=(.24, h - .09))
    P((-w / 2 + .08, d / 2 - .05, h - .09), (w / 2 - .08, d / 2 - .05, h - .09), .13, .02)
    z = h + .026
    for x, y, a, t in ((-.05, -.06, 8, .1), (-.02, -.02, -14, .3)):
        with at((x, y, z + t * .01), rot('z', a)):
            P((-.13, 0, 0), (.13, 0, 0), .21, .006, up=(0, 0, 1), kind='paper', tone=t, chips=0, split=0, r=.002)
            for i in range(7):
                P((-.10, -.075 + i * .022, .0036), (.10 - abs(rnd(.06)), -.075 + i * .022, .0036), .0035, .0012, up=(0, 0, 1), kind='ink', make_low=False, chips=0, split=0)
    P((.27, .06, z + .022), (.46, .02, z + .022), .15, .045, up=(0, 0, 1), kind='cloth_red', chips=0), P((.29, .03, z + .064), (.45, .06, z + .064), .13, .038, up=(0, 0, 1), kind='leather', chips=0)
    T([(.034, z), (.040, z + .03), (.022, z + .05), (.026, z + .058), (0, z + .056)], 'glaze', BLUE, c=(-.34, .10), segs=6)
    P((-.335, .10, z + .05), (-.42, .15, z + .25), .035, .004, up=(0, -1, 0), kind='linen', chips=0, split=0, shape=lambda t: .3 + .9 * np.sin(math.pi * np.clip(t * .85 + .1, 0, 1)))


def coat_hooks():
    y = .485
    P((-.44, y, 1.60), (.44, y, 1.60), .11, .028, kind='dark')
    for x in (-.33, -.11, .11, .33):
        P((x, y - .01, 1.595), (x, y - .10, 1.63), .026, .022, up=(0, 0, 1), kind='pole')
    import yard
    n = 6
    for x, kind, long, wide in ((-.33, 'cloth_green', .92, .15), (-.10, 'cloth_brown', .74, .13)):
        m = np.stack([np.full(n, x), y - .075 - .010 * np.linspace(0, 1, n), 1.62 - long * np.linspace(0, 1, n)], 1)
        yard.drape(m, np.linspace(.055, wide, n) ** 1.0, np.linspace(.045, .055, n), kind, folds=(3.0, .022), rows=4, sides=10, seed=rnd(30))
    with at((.33, y - .085, 1.50), rot('x', 74)):  # a straw hat
        T([(.155, 0), (.150, .012), (.085, .016), (.078, .075), (.045, .095), (0, .097)], 'wicker', (.3, 0, 0, .5), segs=10, lo_rows=[0, 2, 3, 5])


def dining_table():
    w, d, h = 1.76, .84, .75
    top(w, d, h, 4)
    for s in (-1, 1):
        x = s * .62
        P((x, -.36, h - .055), (x, .36, h - .055), .085, .070, up=(0, 0, 1))
        P((x, -.33, .035), (x, .33, .035), .100, .070, up=(0, 0, 1))
        P((x, 0, .07), (x, 0, h - .09), .22, .058, up=(1, 0, 0), shape=lambda t: 1 - .32 * np.sin(math.pi * t), segs=3)
        P((x + s * .045, 0, .285), (x + s * .048, 0, .395), .030, .024, up=(1, 0, 0), kind='pole')
    P((-.70, 0, .34), (.70, 0, .34), .11, .040, segs=2)


def dining_bench():
    w, d, h = 1.46, .30, .45
    top(w, d, h, 2, th=.042)
    for s in (-1, 1):
        P((s * .52, 0, 0), (s * .52, 0, h - .02), .26, .045, up=(1, 0, 0), shape=lambda t: 1.08 - .30 * np.sin(math.pi * t), segs=2)
    P((-.54, 0, .22), (.54, 0, .22), .075, .032, segs=1)


def herb_rail():
    """Bunches of herbs, sausages and garlic on a rail."""
    y = .40
    P((-.68, y, 1.86), (.68, y, 1.86), .030, .030, kind='pole', segs=2, r=.013)
    for s in (-1, 1):
        P((s * .60, .5, 1.86), (s * .60, y - .02, 1.86), .034, .028, up=(0, 0, 1), kind='dark')
    for x, l, k in ((-.58, .40, 'herb'), (-.40, .32, 'herb_grey'), (-.22, .43, 'herb')):
        bush = lambda a, z, *q, l=l: .018 * np.sin(a * 5 + z * 9) * np.clip((1.80 - z) / l, 0, 1)
        lathe([(.0, 1.84 - l), (.052, 1.84 - l * .97), (.082, 1.84 - l * .74), (.050, 1.84 - l * .42), (.016, 1.79), (.026, 1.845), (0, 1.85)], k, (rnd(.3), 0, 0, .5), dense=.005, lo_segs=9, shake=.020, chips=0, worn=0, center=(x, y), seed=rnd(40), lo_rows=[0, 1, 2, 3, 4, 5], wave=bush)
        P((x, y, 1.77), (x, y, 1.805), .036, .036, up=(0, -1, 0), kind='rope', make_low=False, r=.016)
    for x, n in ((.02, 3), (.40, 3)):
        for i in range(n):
            a = np.linspace(0, math.pi, 13)
            X = x + i * .062 + (0 if i % 2 else .004)
            sweep(np.stack([X + .030 * np.cos(a), y - .016 * (i % 2) + 0 * a, 1.86 - (.30 + .05 * (i % 2)) * np.sin(a) ** .8], 1), .0175 + .002 * np.cos(a * 6), 'sausage', sides=5, dense=12, low_every=3, par=(rnd(.3), 0, 0, .5))
    pts = [(.26 + .034 * math.cos(i * 2.4), y + .030 * math.sin(i * 2.4), 1.80 - i * .034) for i in range(11)]
    for i, p in enumerate(pts):  # a string of garlic
        with at(p):
            lathe([(.010, -.026), (.032, -.012), (.030, .008), (.008, .030)], 'garlic', (.66, .60, .52, 1), dense=.004, lo_segs=5, shake=.0008, chips=0, worn=0, seed=rnd(9), lo_rows=[0, 1, 2, 3], wave=lambda a, z, *s: .0022 * np.abs(np.sin(a * 4)) if np.size(a) > 1 else 0 * a)


# ---- the trades -------------------------------------------------------------------------------------------------------------------
def grindstone():
    r = .30
    for s in (-1, 1):
        P((-.34, s * .17, 0), (-.05, s * .15, .60), .070, .055, kind='dark'), P((.34, s * .17, 0), (.05, s * .15, .60), .070, .055, kind='dark')
        P((-.36, s * .150, .605), (.36, s * .150, .605), .080, .060, up=(0, 0, 1), kind='dark')
        P((-.23, s * .16, .22), (.23, s * .16, .22), .050, .034, kind='dark')
    P((-.29, 0, .30), (.29, 0, .30), .24, .030, up=(0, 0, 1), kind='dark')  # the water trough under the wheel
    with at((0, .055, .665), rot('x', 90)):
        lathe([(.03, 0), (r - .012, 0), (r, .012), (r, .098), (r - .012, .11), (.03, .11)], 'stone', (.1, 0, 0, .8), dense=.005, lo_segs=20, shake=.003, chips=.25, seed=3.0, lo_rows=[0, 2, 3, 5])
        lathe([(.016, -.17), (.016, .24)], 'iron', (0, .4, 0, .8), dense=.005, lo_segs=5, shake=0, chips=0, worn=0)
        lathe([(.05, -.012), (.05, .122)], 'iron', (0, .4, 0, .8), dense=.005, lo_segs=6, shake=0, chips=0, worn=0)
    sweep(np.array([(0, -.175, .665), (.012, -.185, .665), (.10, -.185, .60), (.15, -.186, .56)]), .013, 'iron', sides=4, dense=8, rough=.0005)
    sweep(np.array([(.15, -.175, .56), (.15, -.30, .56)]), .021, 'pole', sides=5, dense=10, rough=.0005)
    P((.36, 0, .58), (.36, 0, .605), .18, .10, up=(1, 0, 0), kind='dark', make_low=False)


def stove():
    """An iron stove on a stone slab, its door open a hand on the fire, the pipe going out through the wall."""
    for i in range(3):
        P((-.52 + .35 * i + .003, -.02, .030), (-.52 + .35 * (i + 1) - .003, -.02, .030), .86, .060, up=(0, 0, 1), kind='slab', chips=.3, tone=rnd(.4), wear=.8)
    w, d, a, b = .60, .50, .22, .80
    for x in (-w / 2 + .05, w / 2 - .05):
        for y in (-d / 2 + .05, d / 2 - .05):
            lathe([(.034, .06), (.018, .10), (.030, .17), (.040, .23)], 'cast', (0, .3, 0, .8), dense=.005, lo_segs=5, shake=0, chips=0, worn=0, center=(x, y), lo_rows=[0, 1, 3])
    k = dict(kind='cast', tone=0, chips=0, split=0, wear=.5)
    P((0, 0, a), (0, 0, b), w, d, up=(0, -1, 0), r=.018, **k)
    P((-w / 2 - .03, 0, a + .015), (w / 2 + .03, 0, a + .015), d + .06, .035, up=(0, 0, 1), **k)
    P((-w / 2 - .04, 0, b + .012), (w / 2 + .04, 0, b + .012), d + .08, .045, up=(0, 0, 1), **k)
    y = -d / 2 - .004
    P((-.155, y - .004, .50), (.155, y - .004, .50), .26, .016, kind='fire', tone=0, chips=0, split=0)
    for s in (-1, 1):
        P((s * .175, y - .014, .345), (s * .175, y - .014, .655), .045, .030, **k)
        P((-.195, y - .014, .50 + s * .145), (.195, y - .014, .50 + s * .145), .045, .030, **k)
    for x in (-.09, -.03, .03, .09):
        P((x, y - .018, .37), (x, y - .018, .63), .014, .014, make_low=False, **k)
    P((-.10, y - .02, .285), (.10, y - .02, .285), .05, .022, **k)
    r = .072
    path = [(0, .09, b), (0, .09, 1.62), (0, .115, 1.74), (0, .19, 1.80), (0, .30, 1.82), (0, .52, 1.82)]
    sweep(np.array(path), r, 'cast', sides=8, dense=30, rough=.0006, par=(0, .3, 0, .8))
    for z in (b + .05, 1.20, 1.56):
        T([(r, z - .022), (r + .012, z - .018), (r + .012, z + .018), (r, z + .022)], 'cast', (0, .3, 0, .8), c=(0, .09), segs=8, lo_rows=[0, 1, 2, 3])
        shapes.LO.pop()
    pot((.13, .02), b + .035, .105, .15, 'copper')
    for i, (x, z, q) in enumerate(((-.40, .115, .055), (-.40, .22, .050), (.41, .115, .055))):  # firewood beside it
        P((x, -.30, z), (x + rnd(.02), .14, z), q * 2, q * 1.8, up=(0, 0, 1), kind='pole', r=q * .7, age=.2, split=.4)


def cask_rack():
    """Two casks on a cradle, a tap in each, a jug under one."""
    for y in (-.24, .24):
        P((-.70, y, .34), (.70, y, .34), .085, .075, up=(0, 0, 1), kind='dark')
        for x in (-.62, 0, .62):
            P((x, y, 0), (x, y, .31), .075, .070, kind='dark')
    for x in (-.62, .62):
        P((x, -.24, .13), (x, .24, .13), .060, .045, up=(1, 0, 0), kind='dark')
    for i, x in enumerate((-.335, .335)):
        with at((x, .40, .655), rot('x', 90)):
            cask_up((0, 0), 0, .305, .80, 'cask')
            for j in range(5):
                u = -.205 + j * .1025
                k = math.sqrt(.255 ** 2 - u * u)
                P((u, -k, .775), (u, k, .775), .100, .018, up=(0, 0, 1), kind='cask', tone=-.1 + rnd(.2))
        P((x, -.39, .50), (x, -.49, .495), .036, .036, up=(0, 0, 1), kind='pole', r=.014), P((x, -.455, .49), (x, -.455, .575), .026, .018, up=(0, -1, 0), kind='pole')
    pot((-.335, -.42), 0, .10, .22, 'clay', .1)


def goods(kind):
    c, z = (0, 0), .0
    basket(c, z, .235, .20)
    if kind == 'grain':
        mound(c, z + .165, .215, .085, 'grain')
    elif kind == 'roots':
        balls(c, z + .165, .215, .10, 'glaze', [(.32, .19, .085, 1), (.26, .15, .07, 1), (.38, .24, .12, 1)], .040, flat=.75)
    elif kind == 'greens':
        balls(c, z + .155, .215, .13, 'herb', [(.1, 0, 0, .5), (.35, 0, 0, .5)], .070, 13)
    else:
        balls(c, z + .165, .215, .11, 'apple', [(.3, 0, 0, .5), (-.1, 0, 0, .5), (.6, 0, 0, .5)], .040)


def produce_table():
    """A market table in the shop: six baskets on it, a crate of roots and one of greens below."""
    w, d, h = 1.72, .82, .66
    top(w, d, h, 4)
    legs(w - .16, d - .14, h - .02, .070)
    for y in (-d / 2 + .07, d / 2 - .07):
        P((-w / 2 + .08, y, h - .075), (w / 2 - .08, y, h - .075), .09, .03)
    P((-w / 2 + .08, 0, .15), (w / 2 - .08, 0, .15), d - .16, .026, up=(0, 0, 1), segs=2)
    z = h + .024
    looks = [('apple', [(.5, 0, 0, .5), (.3, 0, 0, .5)], .036), ('grain', 0, 0), ('glaze', [(.42, .20, .030, 1), (.50, .26, .04, 1)], .044), ('glaze', [(.24, .16, .085, 1), (.30, .21, .11, 1)], .038), ('herb', [(.3, 0, 0, .5), (0, 0, 0, .5)], .06), ('apple', [(-.4, 0, 0, .5), (-.2, 0, 0, .5)], .036)]
    for i, (k, pars, big) in enumerate(looks):
        c = (-.56 + .56 * (i % 3) + rnd(.02), (-.20 if i < 3 else .20) + rnd(.015))
        basket(c, z, .175, .115)
        if k == 'grain':
            mound(c, z + .09, .160, .070, 'grain')
        else:
            balls(c, z + .09, .160, .085, k, pars, big)
    for x, k, pars in ((-.42, 'glaze', [(.45, .16, .03, 1), (.38, .13, .025, 1)]), (.40, 'herb', [(.2, 0, 0, .5)])):
        for y in (-.26, .26):
            P((x - .27, y, .28), (x + .27, y, .28), .20, .018, kind='pole', up=(0, -1 if y < 0 else 1, 0))
        for s in (-1, 1):
            P((x + s * .27, -.26, .28), (x + s * .27, .26, .28), .20, .018, kind='pole', up=(s, 0, 0))
        for yy in (-.13, .13):
            balls((x + (.1 if yy > 0 else -.1), yy), .30, .17, .12, k, pars, .042)


def grain_barrel(kind='grain'):
    cask_up((0, 0), 0, .275, .70, 'cask')
    mound((0, 0), .655, .225, .075, kind)


def workbench():
    """The smith's bench: thick top, a vice, tools lying where he left them, a box and a pail under it."""
    w, d, h = 1.74, .70, .80
    top(w, d, h, 3, 'bench', .075)
    legs(w - .22, d - .16, h - .03, .105, 'dark')
    P((-w / 2 + .11, 0, .17), (w / 2 - .11, 0, .17), d - .14, .032, up=(0, 0, 1), kind='dark', segs=2)
    P((-w / 2 + .11, -d / 2 + .09, h - .10), (w / 2 - .11, -d / 2 + .09, h - .10), .12, .045, kind='dark', segs=1)
    z = h + .038
    k = dict(kind='iron', chips=0, split=0, tone=0)
    P((.62, -.38, z - .10), (.62, -.38, z + .09), .16, .055, up=(0, -1, 0), **k), P((.62, -.30, z - .05), (.62, -.30, z + .09), .16, .055, up=(0, -1, 0), **k)  # the vice
    sweep(np.array([(.62, -.46, z), (.62, -.26, z)]), .016, 'iron', sides=5, rough=0), sweep(np.array([(.52, -.455, z), (.72, -.455, z + .01)]), .009, 'iron', sides=4, rough=0)
    tool((-.60, -.12, z), 20, 'hammer'), tool((-.32, -.16, z), -28, 'hammer'), tool((-.05, -.08, z), 65, 'tongs'), tool((.24, -.14, z), 10, 'file'), tool((.33, -.10, z), -8, 'file'), tool((-.18, .20, z), 88, 'blade')
    P((.02, .10, .24), (.52, .10, .24), .36, .16, up=(0, 0, 1), kind='pole'), T([(.13, .19), (.155, .43), (.14, .43), (.12, .25), (0, .25)], 'iron', (0, .4, 0, .8), c=(-.38, .0), segs=10, lo_rows=[0, 1, 2, 4])
    for x in (.64, .72):
        T([(.045, z), (.050, z + .11), (.042, z + .11), (0, z + .02)], 'clay', (rnd(.3), 0, 0, .5), c=(x, .20), segs=6)


def tool(p, turn, what, size=1.0, m=None):
    """A smith's tool lying at p, its head away from him; m: hung on a wall instead."""
    with at(p, rot('z', turn) if m is None else m):
        k = dict(kind='iron', chips=0, split=0, tone=0)
        if what == 'hammer':
            P((0, -.17, .020), (0, .17, .024), .030, .024, up=(0, 0, 1), kind='pole'), P((-.075, .150, .028), (.075, .150, .028), .055, .050, up=(0, 0, 1), **k)
        elif what == 'tongs':
            for s in (-1, 1):
                sweep(np.array([(s * .045, -.24, .012), (s * .025, .02, .012), (-s * .012, .09, .012), (-s * .035, .15, .012), (-s * .008, .22, .012)]), .0095, 'iron', sides=4, dense=8, rough=.0004)
            nail((0, .055, .020), (0, 0, 1), .016, 'iron')
        elif what == 'file':
            P((0, -.14, .016), (0, -.03, .016), .028, .026, up=(0, 0, 1), kind='pole', r=.011), P((0, -.03, .014), (0, .17, .014), .024, .012, up=(0, 0, 1), kind='steel', chips=0, split=0, tone=0)
        elif what == 'shears':
            for s in (-1, 1):
                sweep(np.array([(s * .055, -.19, .012), (s * .060, -.10, .012), (0, .02, .012)]), .010, 'iron', sides=4, dense=8, rough=.0004)
                P((-s * .004, .01, .012 + s * .003), (-s * .022, .17, .012 + s * .003), .035, .008, up=(0, 0, 1), kind='steel', chips=0, split=0, taper=.35)
        elif what == 'shoe':
            a = np.linspace(-2.5, 2.5, 15)
            sweep(np.stack([.062 * np.sin(a), .070 * np.cos(a), .010 + 0 * a], 1), .013, 'iron', sides=4, dense=8, flat=.6, low_every=2, rough=.0004)
        elif what == 'blade':
            P((0, -.02, .014), (0, .50, .014), .050, .010, up=(0, 0, 1), kind='steel', chips=0, split=0, tone=0, segs=2, shape=lambda t: np.clip((1 - t) * 6 + .04, 0, 1))
            P((-.075, -.03, .014), (.075, -.03, .014), .026, .022, up=(0, 0, 1), kind='brass_nail', chips=0, split=0, tone=0), P((0, -.15, .014), (0, -.04, .014), .026, .024, up=(0, 0, 1), kind='leather', chips=0, split=0, r=.011)
            nail((0, -.160, .014), (0, -1, 0), .018, 'brass_nail')
        elif what == 'knife':
            P((0, 0, .012), (0, .27, .012), .040, .008, up=(0, 0, 1), kind='steel', chips=0, split=0, tone=0, segs=2, shape=lambda t: np.clip((1 - t) * 3.2 + .04, 0, 1)), P((0, -.12, .013), (0, 0, .013), .028, .024, up=(0, 0, 1), kind='pole', r=.010)


def hang(x, z, what, down=False):
    m = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    if down:
        m = m @ rot('z', 180)
    tool((x, .462, z), 0, what, m=m)


def tool_wall():
    for z in (1.72, 1.28):
        P((-.72, .485, z), (.72, .485, z), .075, .028, kind='dark', segs=2)
    for x, w in ((-.62, 'tongs'), (-.44, 'hammer'), (-.26, 'tongs'), (-.08, 'hammer'), (.10, 'shears'), (.30, 'tongs'), (.48, 'hammer'), (.63, 'file')):
        hang(x, 1.60, w), nail((x, .468, 1.725), (0, -1, 0), .012, 'iron')
    for x, w in ((-.60, 'shoe'), (-.42, 'shoe'), (-.24, 'file'), (-.12, 'file'), (.02, 'file'), (.20, 'shoe'), (.42, 'knife'), (.60, 'shoe')):
        hang(x, 1.18, w)


def blade_wall():
    P((-.46, .485, 1.62), (.46, .485, 1.62), .080, .028, kind='dark'), P((-.46, .485, 1.10), (.46, .485, 1.10), .060, .028, kind='dark')
    for x, w in ((-.36, 'blade'), (-.18, 'blade'), (0, 'blade'), (.18, 'knife'), (.34, 'blade')):
        hang(x, 1.55 if w == 'blade' else 1.50, w, True)


def spear_wall():
    for z in (.62, 1.38):
        P((-.46, .478, z), (.46, .478, z), .075, .045, kind='dark')
    for i, x in enumerate((-.36, -.18, 0, .18, .36)):
        h = 1.74 + rnd(.04)
        sweep(np.array([(x, .42, .02), (x + rnd(.01), .425, h)]), .0145, 'pole', sides=5, dense=10, rough=.0006)
        if i == 2:
            P((x, .425, h - .20), (x, .425, h + .08), .16, .012, kind='steel', chips=0, split=0, segs=3, shape=lambda t: .30 + .70 * np.sin(math.pi * np.clip(t * 1.1, 0, 1)))
        P((x, .425, h - .02), (x, .425, h + .20), .062, .014, kind='steel', chips=0, split=0, tone=0, segs=3, shape=lambda t: np.clip(np.minimum(.45 + 2.4 * t, (1 - t) * 1.6 + .03), 0, 1))


def bin_(heap):
    w, d, h = .94, .72, .42
    for s in (-1, 1):
        for i in range(3):
            z = .02 + (h - .04) * (i + .5) / 3
            P((-w / 2, s * d / 2, z), (w / 2, s * d / 2, z), (h - .04) / 3 - .004, .026, up=(0, s, 0), kind='bench', age=.3, split=.4)
            P((s * w / 2, -d / 2 + .02, z), (s * w / 2, d / 2 - .02, z), (h - .04) / 3 - .004, .026, up=(s, 0, 0), kind='bench', age=.3, split=.4)
        for y in (-1, 1):
            P((s * (w / 2 - .02), y * (d / 2 + .012), 0), (s * (w / 2 - .02), y * (d / 2 + .012), h + .02), .070, .032, up=(0, y, 0), kind='dark')
            for z in (.08, .20, .33):
                nail((s * (w / 2 - .02), y * (d / 2 + .029), z), (0, y, 0), .010, 'iron')
    n = 7
    X, Y = np.meshgrid(np.linspace(-w / 2 + .02, w / 2 - .02, n), np.linspace(-d / 2 + .02, d / 2 - .02, n - 2), indexing='ij')
    high = lambda x, y: h - .10 + .17 * np.clip(1 - (x / w * 1.9) ** 2, 0, 1) * np.clip(1 - (y / d * 1.9) ** 2, 0, 1)
    v = np.stack([X, Y, high(X, Y) + .018], -1).reshape(-1, 3)
    low(v, [q[::-1] for q in grid(n, n - 2)], True)
    for i in range(150):
        x, y = rnd(w / 2 - .05), rnd(d / 2 - .05)
        lump(x, y, high(x, y) - .014, .036 + abs(rnd(.022)), heap)


def lump(x, y, z, r, kind):
    u, w = np.repeat(np.linspace(0, math.pi, 9), 12), np.tile(np.arange(12) * math.tau / 12, 9)
    s = np.stack([np.sin(u) * np.cos(w), np.sin(u) * np.sin(w), np.cos(u)], 1)
    f = grid(9, 12, wrap_v=True)
    f = f if normals(s, f)[54] @ s[54] > 0 else [q[::-1] for q in f]
    far = np.ones(len(s))
    for _ in range(8):  # flat breaks
        n = unit(V(rnd(1), rnd(1), rnd(1)))
        far = np.minimum(far, .74 / np.maximum(s @ n, 1e-3))
    put(kind, s * (np.clip(far, .5, 1) * r)[:, None] + V(x, y, z), f, s * r + rnd(40), (rnd(.6), 0, 0, .5), False)


def steel_bars():
    for y in (-.13, .13):
        P((y * 2.2, -.24, .028), (y * 2.2, .24, .028), .070, .052, up=(0, 0, 1), kind='dark')
    n = 0
    for z, m in ((.073, 7), (.108, 6), (.143, 5), (.178, 3)):
        for i in range(m):
            y = (i - (m - 1) / 2) * .062 + rnd(.004)
            P((-.44 + rnd(.05), y, z), (.44 + rnd(.05), y + rnd(.012), z), .052, .033, up=(0, 0, 1), kind='iron' if (i + m) % 3 else 'steel', chips=0, split=0, tone=rnd(.3), r=.006)


def parcels():
    """Boxes and a bundle tied with string, on the floor or on a shelf."""
    for x, y, z, w, d, h, a, k in ((-.17, .02, 0, .36, .30, .26, 6, 'pole'), (.20, .05, 0, .32, .28, .22, -9, 'paper'), (-.12, .03, .26, .30, .24, .17, -14, 'paper'), (.17, -.22, 0, .22, .18, .15, 24, 'paper')):
        with at((x, y, z), rot('z', a)):
            P((-w / 2, 0, h / 2), (w / 2, 0, h / 2), d, h, up=(0, 0, 1), kind=k, chips=0, split=0, r=.010, tone=rnd(.3))
            for p, q in (((-w / 2 - .003, 0), (w / 2 + .003, 0)), ((.02, -d / 2 - .003), (.02, d / 2 + .003))):
                l = np.array([(p[0], p[1], 0), (p[0], p[1], h + .003), (q[0], q[1], h + .003), (q[0], q[1], 0)])
                sweep(l, .0055, 'twine', dense=8, strands=2, twist=100, make_low=False)


HOME = ('wardrobe', 'hutch', 'washstand', 'nightstand', 'armchair', 'desk', 'coat_hooks', 'dining_table', 'dining_bench', 'herb_rail')
TRADE = ('grindstone', 'stove', 'cask_rack', 'basket_fruit', 'basket_grain', 'basket_roots', 'basket_greens', 'produce_table', 'barrel_grain', 'barrel_flour', 'workbench', 'tool_wall', 'blade_wall', 'spear_wall', 'coal_bin', 'steel_bars', 'parcels')
OTHER = {'basket_fruit': lambda: goods('fruit'), 'basket_grain': lambda: goods('grain'), 'basket_roots': lambda: goods('roots'), 'basket_greens': lambda: goods('greens'), 'barrel_grain': grain_barrel, 'barrel_flour': lambda: grain_barrel('flour'), 'coal_bin': lambda: bin_('black_coal')}
SPAN = {}


def lay(names):
    n = math.ceil(math.sqrt(len(names)))
    for k, i in enumerate(names):
        with at(((k % n - (n - 1) / 2) * GRID, (k // n - (n - 1) / 2) * GRID, 0)):
            a = len(shapes.LO)
            (OTHER.get(i) or globals()[i])()
            SPAN[i] = (((k % n - (n - 1) / 2) * GRID, (k // n - (n - 1) / 2) * GRID), sum(len(q) - 2 for _, f, _ in shapes.LO[a:] for q in f))
            print('  ', i, SPAN[i][1], 'triangles', flush=True)


def poses(names):
    def cut(lo):
        import bpy
        me = lo.data
        v = np.array([p.co for p in me.vertices])
        uv = np.empty(len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        nrm = np.array([c.vector for c in me.corner_normals])
        first = v[[p.vertices[0] for p in me.polygons]]
        out = {}
        for i in names:
            c = np.array(SPAN[i][0])
            polys = [p for p, q in zip(me.polygons, first) if (np.abs(q[:2] - c) < GRID / 2).all()]
            use = sorted({j for p in polys for j in p.vertices})
            back = {j: n for n, j in enumerate(use)}
            d = bpy.data.meshes.new(i)
            d.from_pydata((v[use] - (*c, 0)).tolist(), [], [[back[j] for j in p.vertices] for p in polys])
            d.uv_layers.new(name='UVMap')
            loops = [l for p in polys for l in p.loop_indices]
            d.uv_layers[0].data.foreach_set('uv', uv[loops].astype(np.float32).ravel())
            d.polygons.foreach_set('use_smooth', [True] * len(polys))
            d.normals_split_custom_set(nrm[loops].tolist())
            d.materials.append(me.materials[0])
            out[i] = o = bpy.data.objects.new(i, d)
            bpy.context.scene.collection.objects.link(o)
        return out
    return cut


_w = lambda *f, **k: ('wood', {'fresh': f, 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': 0, 'mud': 0, **k})
PAINT = {'oak': _w('#3a2415', '#6e4a2c', '#9a7148'), 'dark': _w('#27160d', '#4f311d', '#7b5434'), 'pole': _w('#4d3a28', '#8a6c4d', '#b89a74'), 'bench': _w('#38281b', '#6b5138', '#987a57'), 'cask': _w('#35200f', '#6b4425', '#976840'),
         'wicker': _w('#4a3520', '#8a673e', '#b8935e'), 'brass': ('enamel', {'metal': True}), 'brass_nail': ('iron', {'rust': 0, 'tones': ('#4d3714', '#8d6a2a', '#caa355'), 'bright': .5}),
         'iron': ('iron', {'rust': .10, 'tones': ('#1f1f20', '#3b3b3c', '#62615f'), 'bright': .5}), 'steel': ('iron', {'rust': 0, 'tones': ('#55585c', '#8a8e92', '#c0c3c5'), 'bright': .5}), 'cast': ('iron', {'rust': .05, 'tones': ('#161617', '#2a2a2c', '#47474a'), 'bright': .35}),
         'nail': ('iron', {'rust': 0, 'tones': ('#1f1e1e', '#373534', '#5a5754'), 'bright': .22}), 'clay': ('stone', {'tones': ('#5a2f1c', '#96563a', '#bf8360'), 'moss': -3}), 'copper': ('iron', {'rust': 0, 'tones': ('#4d2412', '#8e4a28', '#c97f52'), 'bright': .4}),
         'glaze': ('enamel', {'worn': .0}), 'garlic': ('enamel', {'worn': 0}), 'linen': ('cloth', {'tones': ('#a79f8d', '#d6cfbf', '#f0ebdf'), 'stained': 0, 'soil': .22}), 'paper': ('cloth', {'tones': ('#8d7549', '#bda476', '#dcc79c'), 'stained': .2, 'soil': .3}), 'ink': ('void', {}), 'void': ('void', {'rough': .1}), 'void_glass': ('iron', {'rust': 0, 'tones': ('#6b7880', '#95a4aa', '#c3ced1'), 'bright': 0}),
         'leather': ('leather', {}), 'leather_dark': ('leather', {'tones': ('#1c0d07', '#31190e', '#4a2a19')}), 'cloth_green': ('cloth', {'tones': ('#26301c', '#46552f', '#6b7a49'), 'stained': .1, 'soil': .4}), 'cloth_brown': ('cloth', {'tones': ('#3a261a', '#664631', '#8f6a4d'), 'stained': .1, 'soil': .4}), 'cloth_red': ('cloth', {'tones': ('#4a1611', '#83291f', '#ab4e3c'), 'stained': .1, 'soil': .4}),
         'herb': ('greens', {'tones': ('#262e15', '#4a5827', '#76813f')}), 'herb_grey': ('greens', {'tones': ('#3f4129', '#75754d', '#a5a077')}), 'sausage': ('leather', {'tones': ('#3f0f0a', '#742016', '#9d4030')}), 'rope': ('rope', {}), 'twine': ('rope', {'pale': True}),
         'stone': ('stone', {'moss': -3, 'tones': ('#66625a', '#959086', '#bdb8ab')}), 'slab': ('stone', {'moss': -3, 'tones': ('#4f4c46', '#7a766d', '#a39e92')}), 'fire': ('coal', {}), 'black_coal': ('black_coal', {}), 'grain': ('corn', {}), 'flour': ('cloth', {'tones': ('#b9b09c', '#ddd6c4', '#f3eee0'), 'stained': 0, 'soil': .2}), 'apple': ('apple', {})}
_all = {'half': True, 'tile': 2048, 'step': .007, 'cage': .012, 'reach': .034, 'shade': .22, 'smooth': 42, 'angle': 55, 'floor': True, 'paint': PAINT}
THINGS = {'home': {'make': lambda: lay(HOME), 'poses': poses(HOME), 'seed': 61, **_all}, 'trade': {'make': lambda: lay(TRADE), 'poses': poses(TRADE), 'seed': 62, **_all}}
