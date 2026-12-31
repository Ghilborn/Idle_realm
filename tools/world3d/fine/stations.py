"""The crafting stations made anew (the owner, 30 December 2026: "I want you to do a better version of each, keeping the same in game size and aim to keep the same number of
triangles"). Life size, the front to -y, height 0 on the floor; every one has a tile of its own. This half: stone, fire and iron. The other half: stations_b.py."""
import math
import numpy as np
from contextlib import contextmanager
from shapes import *
from shapes import XF
import shapes
import home
from home import V, at, rot, P
import small
from small import sculpt, ell, pill, block, blend, cut, mixc, soft, waxen, BRASS, turned_

TAU = math.tau
IRON = dict(kind='wrought', chips=0, split=0, tone=0)
STEEL = dict(kind='steel', chips=0, split=0, tone=0)
GLOW, HOT, DIM = (1.0, .42, .07, 1), (1.0, .70, .24, 1), (.62, .11, .015, 1)


@contextmanager
def dense():
    """What is made inside is only for the picture: the light mesh gets nothing."""
    n = len(shapes.LO)
    yield
    del shapes.LO[n:]


def quad(*p, smooth=False):
    low(np.array(p, float), [list(range(len(p)))], smooth)


def box(a, b, skip=''):
    """A light box; skip: sides nobody sees, of 'lrfbtu' (left, right, front, back, top, under)."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    v = V((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
    f = {'u': [3, 2, 1, 0], 't': [4, 5, 6, 7], 'f': [0, 1, 5, 4], 'b': [2, 3, 7, 6], 'l': [3, 0, 4, 7], 'r': [1, 2, 6, 5]}
    low(v, [q for k, q in f.items() if k not in skip])


def ring_box(a, b, r):
    """A light slab whose upper edge is worn round: a (x0, y0, z0), b (x1, y1, z1)."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    rows = [(0, z0), (0, z1 - r), (r, z1)]
    v = np.array([p for d, z in rows for p in ((x0 + d, y0 + d, z), (x1 - d, y0 + d, z), (x1 - d, y1 - d, z), (x0 + d, y1 - d, z))])
    low(v, [[i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j] for i in range(2) for j in range(4)] + [[8, 9, 10, 11], [3, 2, 1, 0]])


def mortar(o, r, u, W, H, trim=(0, 0), hole=None, kind='mortar', deep=.020):
    """What lies between the stones of a wall, a little behind their faces."""
    o, r, u = V(*o), V(*r), V(*u)
    n = np.cross(r, u)
    a, b = max(3, int(W / .014)), max(3, int(H / .014))
    X, Y = np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing='ij')
    X, Y = X.ravel(), Y.ravel() * H
    x = trim[0] * Y / H + X * (W - (trim[0] + trim[1]) * Y / H)
    v = o + x[:, None] * r + Y[:, None] * u - n * deep
    v = v + n * (.010 * noise(v * 22))[:, None]
    f = grid(a, b)
    if hole is not None:
        mid = np.array([[x[q].mean(), Y[q].mean()] for q in f])
        f = [q for q, m in zip(f, mid) if not hole(m[0], m[1], .0)]
    put(kind, v, f, v + rnd(9), (rnd(.2), 0, 0, .3))


def wall(o, r, u, W, H, row=.15, long=(.18, .34), thick=.09, kind='stone', trim=(0, 0), hole=None, proud=0.0, joint=.011, chips=.5, tone=.5, wear=.8, ends=(0, 0), soot=None, stick=.016):
    """Courses of real stones on a face: o its lower left corner seen from the front. trim: how much narrower its top is on the left and right; hole(x, y, margin): no stone
    there; proud: this share of the stones stands out and has a light body of its own; ends: the corner stones of every second row are left to the other wall."""
    o, r, u = V(*o), V(*r) / np.linalg.norm(r), V(*u) / np.linalg.norm(u)
    n = np.cross(r, u)
    k = max(1, round(H / row))
    for i in range(k):
        y = (i + .5) * H / k
        x0, x1 = trim[0] * y / H, W - trim[1] * y / H
        x0, x1 = x0 + (ends[0] if i % 2 else 0), x1 - (ends[1] if i % 2 else 0)
        x, many = x0, []
        while x < x1 - 1e-4:
            l = rnd(*long)
            if x1 - x - l < long[0] * .7:
                l = x1 - x if x1 - x < long[1] * 1.25 else (x1 - x) / 2
            many.append((x, x + l))
            x += l
        for a, b in many:
            if hole is not None and hole((a + b) / 2, y, .0):
                continue
            out = rnd(.005) + (stick if rnd(0, 1) < proud else 0)
            if hole is not None:  # cut to the hole's edge
                g = np.linspace(a, b, 15)
                ok = [q for q in g if not hole(q, y, .006)]
                if len(ok) < 4:
                    continue
                a, b = min(ok), max(ok)
            t = rnd(tone) - (soot(o + r * (a + b) / 2 + u * y) if soot else 0)
            mid = o + u * y + n * (out - thick / 2)
            with dense():
                P(mid + r * (a + joint / 2), mid + r * (b - joint / 2), H / k - joint, thick, up=n, kind=kind, chips=chips, split=0, wear=wear, r=min(.020, H / k * .16), tone=t, bend=(0, 0))
            if out > stick * .7:
                e = .010
                q = [o + r * s + u * (y + q_ * (H / k - joint) / 2) + n * d for d, e_ in ((-.004, 0), (out, e)) for s, q_ in ((a + e_, -1 + e_ * 8), (b - e_, -1 + e_ * 8), (b - e_, 1 - e_ * 8), (a + e_, 1 - e_ * 8))]
                low(np.array(q), [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    mortar(o, r, u, W, H, trim, hole)


def arch(c, w, spring, rise):
    """hole(x, y, m) of an opening with a round head: c its middle, w half its width."""
    return lambda x, y, m=0.0: abs(x - c) < w + m if y < spring else ((x - c) / (w + m)) ** 2 + ((y - spring) / (rise + m)) ** 2 < 1


def curve_of(c, w, base, spring, rise, n=8):
    return [(c - w, base)] + [(c - w * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(c + w, base)]


def voussoirs(c, y, w, spring, rise, deep, n=9, high=.13, kind='brick', y1=None, tone=.45, out=.012, lows=True):
    """The wedge stones round the head of an opening in the plane y, looking to -y."""
    p = lambda a, k: V(c - math.cos(a) * (w + k), y, spring + math.sin(a) * (rise + k))
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        m = (a + b) / 2
        wide = np.linalg.norm(p(b, high / 2) - p(a, high / 2)) - .009
        d = V(0, deep / 2 - out, 0)
        with dense():
            P(p(m, .002) + d, p(m, high) + d, wide, deep, up=(0, -1, 0), kind=kind, chips=.4, split=0, r=.012, tone=rnd(tone), taper=1.12)
    if lows:
        k = [math.pi * i / n for i in range(n + 1)]
        v = [p(a, q) - V(0, o_, 0) for q, o_ in ((0, out), (high, out), (high, -.004)) for a in k]
        m = n + 1
        low(np.array(v), [[j * m + i, j * m + m + i, j * m + m + i + 1, j * m + i + 1] for j in range(2) for i in range(n)])


def heap(c, r, h, kind='fire', n=70, big=.040, par=None, sides=10, z=0.0, square=None):
    """A mound of coals, ore or logs' ends: many lumps for the picture, one dome for the light mesh. square: (half width, half depth) instead of round."""
    high = (lambda x, y: h * max(0, 1 - (x / r) ** 2 - (y / r) ** 2) ** .7) if square is None else (lambda x, y: h * max(0, 1 - (x / square[0]) ** 4) ** .6 * max(0, 1 - (y / square[1]) ** 4) ** .6)
    for i in range(n):
        q, a = math.sqrt((i + .5) / n), i * 2.39996
        x, y = (q * r * .97 * math.cos(a), q * r * .97 * math.sin(a)) if square is None else (rnd(square[0] * .95), rnd(square[1] * .95))
        home.lump(c[0] + x, c[1] + y, c[2] + high(x, y) - big * .35, big * (1 + rnd(.3)), kind)
    if square is None:
        v = [(c[0] + r * s * math.cos(a), c[1] + r * s * math.sin(a), c[2] + k * h) for s, k in ((1, .0), (.72, .72)) for a in np.arange(sides) * TAU / sides] + [(c[0], c[1], c[2] + h * 1.05)]
        low(np.array(v), [[i, (i + 1) % sides, sides + (i + 1) % sides, sides + i] for i in range(sides)] + [[sides + i, sides + (i + 1) % sides, 2 * sides] for i in range(sides)], True)
    else:
        a, b = square
        X, Y = np.meshgrid(np.linspace(-a, a, 6), np.linspace(-b, b, 5), indexing='ij')
        v = np.stack([c[0] + X.ravel(), c[1] + Y.ravel(), [c[2] + high(x, y) + .008 for x, y in zip(X.ravel(), Y.ravel())]], 1)
        low(v, grid(6, 5), True)


def glowing(p, q, w, h, col, up=(0, 0, 1)):
    """Iron or metal so hot that it shines."""
    n = len(shapes.HI.get('flame', []))
    P(p, q, w, h, up=up, kind='flame', chips=0, split=0)
    for x in shapes.HI['flame'][n:]:
        x[3][:] = col


def rod(pts, r=.012, kind='wrought', sides=4, **k):
    sweep(np.array(pts, float), r, kind, sides=sides, dense=k.pop('dense', 9), rough=.0004, par=k.pop('par', (0, .4, 0, .8)), **k)


def stick(p, q, r=.03, kind='pole', **k):
    """A round pole or branch."""
    P(p, q, r * 2, r * 2, plain=True, up=(0, 0, 1) if abs(p[2] - q[2]) < .5 * math.dist(p, q) else (0, -1, 0), r=r * .88, kind=kind, **{**dict(split=.35, chips=0, wear=.5, age=.15, tone=rnd(.3)), **k})


def flames(c, r, h, n=7, kind='flame', lows=True):
    """Tongues of fire, painted: yellow at the foot, red at the tip."""
    for i in range(n):
        a, s = i * 2.4 + rnd(.4), math.sqrt((i + .3) / n)
        x, y, hh = c[0] + r * s * math.cos(a), c[1] + r * s * math.sin(a), h * (1.05 - .55 * s) * (1 + rnd(.18))
        w = r * (.34 + rnd(.05))
        lean = V(rnd(.25), rnd(.10), 0) * hh
        o = V(x, y, c[2])

        def tongue(q, o=o, w=w, hh=hh, lean=lean):
            p = q - o
            t = np.clip(p[:, 2] / hh, 0, 1)
            m = p - lean * (t ** 2)[:, None] - np.stack([.10 * hh * np.sin(t * 6 + o[0] * 20) * t, 0 * t, 0 * t], 1)
            return np.maximum(np.hypot(m[:, 0], m[:, 1]) - w * (np.sin(np.pi * np.clip(t * .80 + .22, 0, 1)) ** 1.2) - .001, np.maximum(-p[:, 2], p[:, 2] - hh)) * .7
        k = lambda v, o=o, hh=hh: mixc(soft((v[:, 2] - o[2]) / hh + .10 * noise(v * 22), .15, .95), (1.0, .72, .22, 1), (.95, .17, .015, 1))
        sculpt(tongue, o - V(w * 2 + .02, w * 2 + .02, .01), o + V(w * 2 + .02, w * 2 + .02, hh + .02) + np.maximum(lean, 0) * 1.2, kind, k, 14 if lows else 0, max(.0045, h / 60))


# ---- the smithy --------------------------------------------------------------------------------------------------------------------------------
def forge():
    """A stone hearth at the height of his hands, wood stored under an arch, coals in an iron pan, a brick hood with an iron band that carries his tools, the chimney."""
    B, T0 = .50, .70
    hole = arch(.56, .25, .24, .20)
    wall((-.80, -.46, 0), (1, 0, 0), (0, 0, 1), 1.60, T0, .14, (.17, .36), hole=hole, proud=.24, kind='stone')
    wall((.80, -.46, 0), (0, 1, 0), (0, 0, 1), .96, T0, .14, (.17, .36), proud=.24, kind='stone')
    wall((-.80, B, 0), (0, -1, 0), (0, 0, 1), .96, T0, .14, (.17, .36), proud=.12, kind='stone')
    c = curve_of(-.24, .25, 0, .24, .20, 7)
    quad(*[V(x, -.46, z) for x, z in [(-.80, 0), *c[:5], (-.24, T0), (-.80, T0)]]), quad(*[V(x, -.46, z) for x, z in [*c[4:], (.80, 0), (.80, T0), (-.24, T0)]])
    quad((.80, -.46, 0), (.80, B, 0), (.80, B, T0), (.80, -.46, T0)), quad((-.80, B, 0), (-.80, -.46, 0), (-.80, -.46, T0), (-.80, B, T0))
    voussoirs(-.24, -.46, .25, .24, .20, .10, 9, .105)
    low(np.array([(x, y, z) for y in (-.46, -.02) for x, z in c]), [[i, len(c) + i, len(c) + i + 1, i + 1] for i in range(len(c) - 1)], True)
    with dense():  # the store under it, black inside
        P((-.24, -.03, 0), (-.24, -.03, .46), .52, .04, up=(0, -1, 0), kind='soot', chips=0, split=0)
        for s in (-1, 1):
            P((-.24 + s * .262, -.24, 0), (-.24 + s * .262, -.24, .30), .44, .02, up=(1, 0, 0), kind='soot', chips=0, split=0)
        voussoirs(-.24, -.36, .262, .24, .212, .70, 9, .02, 'soot')
    quad((-.49, -.05, 0), (.01, -.05, 0), (.01, -.05, .45), (-.49, -.05, .45))
    for i, (x, z) in enumerate(((-.40, .06), (-.27, .055), (-.13, .06), (-.04, .05), (-.33, .165), (-.20, .16), (-.09, .15), (-.26, .26))):
        P((x, -.43 + rnd(.03), z), (x + rnd(.015), -.10, z), .112, .104, up=(0, 0, 1), kind='pole', plain=True, r=.045, split=.8, age=.1, tone=rnd(.4), chips=.3)
    # the hearth's edge of dressed slabs, and the pan of coals in it
    for i in range(4):
        P((-.83 + i * .415 + .004, -.355, T0 + .045), (-.83 + (i + 1) * .415 - .004, -.355, T0 + .045), .31, .10, up=(0, 0, 1), kind='slab', chips=.55, wear=.9, tone=rnd(.4), make_low=False)
    for s in (-1, 1):
        for i in range(2):
            P((s * .675, -.195 + i * .35, T0 + .045), (s * .675, .148 + i * .35, T0 + .045), .31, .10, up=(0, 0, 1), kind='slab', chips=.5, wear=.9, tone=rnd(.4), make_low=False)
    ring_box((-.83, -.51, T0 - .005), (.83, B, T0 + .095), .020)
    z = T0 + .095
    for a, b in (((-.46, -.24, z), (.46, -.24, z)), ((-.46, .22, z), (.46, .22, z)), ((-.46, -.24, z), (-.46, .22, z)), ((.46, -.24, z), (.46, .22, z))):
        P(a, b, .045, .050, up=(0, 0, 1), **IRON)
    heap((0, -.01, z - .02), 0, .125, 'fire', 170, .042, square=(.44, .22))
    # cheeks, back, the arch and the hood it carries
    Z, H0, y0 = z, 1.24, -.30
    for s in (-1, 1):
        wall((s * .76, y0 if s > 0 else B, Z), (0, s, 0), (0, 0, 1), B - y0, H0 - Z, .11, (.15, .28), kind='brick', proud=.14, soot=lambda p: .3 * (p[1] < 0))
        a, b = (V(s * .76, y0, Z), V(s * .76, B, Z))
        a, b = (a, b) if s > 0 else (b, a)
        quad(a, b, b + V(0, 0, H0 - Z), a + V(0, 0, H0 - Z))
        i0, i1 = V(s * .52, y0, Z), V(s * .52, .24, Z)
        i0, i1 = (i1, i0) if s > 0 else (i0, i1)
        quad(i0, i1, i1 + V(0, 0, .24), i0 + V(0, 0, .24))
        with dense():
            wall(i0, i1 - i0, (0, 0, 1), .54, .42, .10, (.14, .26), kind='brick_soot')
    hole2 = arch(.76, .52, .13, .235)
    wall((-.76, y0, Z), (1, 0, 0), (0, 0, 1), 1.52, H0 - Z, .11, (.12, .22), kind='brick', hole=hole2, soot=lambda p: .5 * max(0, 1 - abs(p[0]) / .6))
    c = curve_of(0, .52, Z, Z + .13, .235, 8)
    quad(*[V(x, y0, q) for x, q in [(-.76, Z), *c[:6], (0, H0), (-.76, H0)]]), quad(*[V(x, y0, q) for x, q in [*c[5:], (.76, Z), (.76, H0), (0, H0)]])
    voussoirs(0, y0, .52, Z + .13, .235, .12, 13, .105, 'brick', tone=.5)
    low(np.array([(x, y, q) for y in (y0, .24) for x, q in c]), [[i, len(c) + i, len(c) + i + 1, i + 1] for i in range(1, len(c) - 2)], True)
    with dense():
        voussoirs(0, y0 + .02, .528, Z + .13, .243, .52, 13, .03, 'brick_soot')
        wall((-.56, .24, Z), (1, 0, 0), (0, 0, 1), 1.12, .42, .10, (.14, .26), kind='brick_soot')
    quad((-.54, .235, Z), (.54, .235, Z), (.54, .235, Z + .40), (-.54, .235, Z + .40))
    x0, x1, H1, yt = .80, .31, 1.70, -.02
    P((-x0 - .02, y0 - .015, H0 + .03), (x0 + .02, y0 - .015, H0 + .03), .075, .030, up=(0, -1, 0), **IRON)
    for s in (-1, 1):
        P((s * (x0 + .010), y0 - .02, H0 + .03), (s * (x0 + .010), B, H0 + .03), .075, .026, up=(s, 0, 0), **IRON)
        for y in (-.2, .05, .3):
            nail((s * (x0 + .025), y, H0 + .03), (s, 0, 0), .016, 'iron')
    for x in np.linspace(-.72, .72, 7):
        nail((x, y0 - .031, H0 + .03), (0, -1, 0), .016, 'iron')
    h = H1 - H0 - .06
    up_ = V(0, yt - y0, h)
    L = np.linalg.norm(up_)
    sooty = lambda p: .35 * max(0, 1 - (p[2] - H0) / .5)
    wall((-x0, y0, H0 + .06), (1, 0, 0), up_ / L, 2 * x0, L, .105, (.15, .27), kind='brick', trim=(x0 - x1, x0 - x1), proud=.16, soot=sooty)
    quad((-x0, y0, H0 + .06), (x0, y0, H0 + .06), (x1, yt, H1), (-x1, yt, H1))
    for s in (-1, 1):
        u2 = V(-s * (x0 - x1), 0, h)
        l2 = np.linalg.norm(u2)
        o = V(s * x0, y0 if s > 0 else B, H0 + .06)
        wall(o, (0, s, 0), u2 / l2, B - y0, l2, .105, (.15, .27), kind='brick', trim=(yt - y0, 0) if s > 0 else (0, yt - y0), proud=.12, soot=sooty)
        q = [o, o + V(0, s * (B - y0), 0), V(s * x1, B if s > 0 else yt, H1), V(s * x1, yt if s > 0 else B, H1)]
        quad(*q)
    quad((x0, B, H0), (-x0, B, H0), (-x1, B, H1), (x1, B, H1)), quad((x1, B, H1), (-x1, B, H1), (-x1, B, 2.1), (x1, B, 2.1)), quad((.8, B, 0), (-.8, B, 0), (-.8, B, H0), (.8, B, H0))
    for o, r, w in (((-x1, yt, H1), (1, 0, 0), 2 * x1), ((x1, yt, H1), (0, 1, 0), B - yt), ((-x1, B, H1), (0, -1, 0), B - yt)):
        wall(o, r, (0, 0, 1), w, .40, .10, (.15, .26), kind='brick', proud=.14)
        o, r = V(*o), V(*r)
        quad(o, o + r * w, o + r * w + V(0, 0, .40), o + V(0, 0, .40))
    for a, b, g in (((-x1 - .05, yt, 2.13), (x1 + .05, yt, 2.13), .11), ((-x1 - .05, B - .05, 2.13), (x1 + .05, B - .05, 2.13), .10), ((x1, yt + .05, 2.135), (x1, B - .1, 2.135), .11), ((-x1, yt + .05, 2.135), (-x1, B - .1, 2.135), .11)):
        P(a, b, g, .135, up=(0, 0, 1), kind='slab', chips=.6, wear=.9, tone=rnd(.3))
    quad((-.3, .0, 2.10), (.3, .0, 2.10), (.3, .5, 2.10), (-.3, .5, 2.10))
    with dense():
        P((-.3, .24, 2.08), (.3, .24, 2.08), .5, .03, up=(0, 0, 1), kind='soot', chips=0, split=0)
    # his tools on the hood's band, and what lies in the fire
    for x, what in ((-.56, 'tongs'), (-.40, 'hammer'), (.42, 'tongs'), (.58, 'hammer')):
        rod([(x, y0 - .02, H0 + .02), (x, y0 - .055, H0 + .005), (x, y0 - .062, H0 + .035)], .007, sides=3)
        with at((x, y0 - .045, H0 - .20 if what == 'tongs' else H0 - .14), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)):
            if what == 'tongs':
                for s in (-1, 1):
                    rod([(s * .035, .22, .012), (s * .018, -.02, .012), (-s * .012, -.09, .012), (-s * .036, -.15, .012), (-s * .008, -.21, .012)], .0095)
            else:
                P((0, .17, .018), (0, -.16, .018), .028, .022, up=(0, 0, 1), kind='pole'), P((-.075, .145, .02), (.075, .145, .02), .052, .046, up=(0, 0, 1), **IRON)
    P((.10, -.62, Z + .085), (.02, -.24, Z + .105), .040, .014, up=(0, 0, 1), **STEEL)
    glowing((.02, -.24, Z + .105), (-.03, .02, Z + .115), .042, .015, (1.0, .33, .04, 1))


def anvil():
    """The anvil on its block of oak: a London pattern, its face bright from work, the horn, the hardy hole; two hoops, a hammer and a horseshoe left on it."""
    log(.275, .0, .49)
    for z in (.10, .40):
        turned_([(.262, z - .026), (.299 if z < .2 else .288, z - .026), (.297 if z < .2 else .287, z + .026), (.262, z + .026)], 'iron', (0, .5, 0, .8), 12, lo_rows=[1, 2, 3], dense=.006)
        nail(((.298 if z < .2 else .287) * math.cos(-.9), (.298 if z < .2 else .287) * math.sin(-.9), z), (math.cos(-.9), math.sin(-.9), 0), .017, 'iron')
    m = V(0, 0, .49)

    def body(q):
        x, y, z = (q - m).T
        ay = np.abs(y)
        foot = block(q, m + V(-.02, 0, .030), (.165, .125, .032), .012)
        foot = np.maximum(foot, -(np.hypot(x + .02, z + .010) - .055))
        waist = np.maximum(np.maximum(np.abs(x + .02) - (.075 + .9 * np.clip(np.abs(z - .125) - .02, 0, 1) ** 1.35 * 2.2), ay - (.052 + 1.6 * np.clip(np.abs(z - .125) - .02, 0, 1) ** 1.4)), np.abs(z - .125) - .085) * .75
        top = block(q, m + V(-.075, 0, .255), (.185, .068, .062), .008)
        heel = np.maximum(block(q, m + V(-.20, 0, .262), (.085, .068, .055), .008), -(z - .200 + (x + .12) * .0 - .35 * np.clip(-x - .13, 0, 1)) * .9)
        step_ = block(q, m + V(.14, 0, .240), (.045, .060, .050), .008)
        t = np.clip((x - .16) / .29, 0, 1)
        r = .060 * (1 - t ** 1.7) + .004
        horn = np.maximum(np.hypot(y, z - .238 - .050 * t ** 1.5) - r, np.maximum(.13 - x, x - .452)) * .85
        d = blend(blend(foot, waist, k=.035), np.minimum(np.minimum(top, heel), step_), k=.030)
        d = blend(d, horn, k=.018)
        d = np.maximum(d, -block(q, m + V(-.215, 0, .32), (.014, .014, .04), .002))
        return np.maximum(d, -(np.hypot(x + .165, y - .030) - .008)) + .0016 * noise(q * 45) + .0014 * noise(q * 14)
    face = lambda v: mixc(soft(v[:, 2] - m[2] + .003 * noise(v * 20), .308, .315) * (v[:, 0] < .17), mixc(soft(noise(v * 8) + .4 * noise(v * 30), -.4, .5), (.050, .053, .060, 1), (.105, .108, .118, 1)), (.30, .31, .33, 1))
    sculpt(body, m + V(-.31, -.16, -.01), m + V(.47, .16, .34), 'forged', face, 140, .0052)
    with at(m + V(-.06, .005, .318), rot('z', 62)):
        P((0, -.20, .024), (0, .10, .024), .028, .022, up=(0, 0, 1), kind='pole', plain=True), P((-.072, .095, .026), (.072, .095, .026), .050, .046, up=(0, 0, 1), plain=True, **IRON)


def log(r, z0, z1, c=(0, 0), sides=12, lows=True, top=True):
    """A block of a trunk with its bark, the rings on its cut face."""
    k0 = rnd(40)
    h = z1 - z0
    n, m = max(8, int(h / .006)), int(TAU * r / .006)
    Z, A_ = np.repeat(np.linspace(z0, z1, n), m), np.tile(np.arange(m) * TAU / m, n)
    lob = lambda a, z: r * (1 + .035 * np.sin(a * 3 + k0) + .02 * np.sin(a * 5 + 2 * k0) + .05 * np.clip(1 - (z - z0) / (h * .5), 0, 1) ** 2 * (1 + .6 * np.sin(a * 4 + 1)))
    plate_ = noise(np.stack([A_ * r * 26, 0 * A_ + k0, Z * 7 + 1.5 * noise(np.stack([A_ * 4, Z * 5, 0 * Z], 1))], 1))
    ridge = np.clip(np.abs(plate_) * 3.2, 0, 1)
    seam = np.minimum(A_, TAU - A_) * r
    R = lob(A_, Z) - .014 * (1 - ridge) * np.clip(seam / .03, .3, 1)
    v = np.stack([c[0] + R * np.cos(A_), c[1] + R * np.sin(A_), Z], 1)
    g = np.stack([Z + k0, R * np.cos(A_), R * np.sin(A_)], 1)
    put('trunk', v, grid(n, m, wrap_v=True), g, np.stack([0 * Z + rnd(.2), 0 * Z + .2, 0 * Z, .55 + .45 * ridge], 1))
    if top:
        K = int(r / .006)
        S, A2 = np.repeat(np.linspace(1, .02, K), m), np.tile(np.arange(m) * TAU / m, K)
        R2 = np.tile(R[-m:], K) * S
        cr = np.min([np.abs(((A2 - a + math.pi) % TAU) - math.pi) * R2 + .02 * np.clip(.35 - S, 0, 1) for a in (.6, 2.3, 4.4)], axis=0)
        hz = -.012 * np.clip(1 - cr / .006, 0, 1) - .0016 * np.sin(R2 * 420) - .02 * np.clip(S - .93, 0, 1)
        v = np.stack([c[0] + R2 * np.cos(A2), c[1] + R2 * np.sin(A2), z1 + hz], 1)
        put('trunk', v, grid(K, m, wrap_v=True), np.stack([0 * S + k0, R2 * np.cos(A2), R2 * np.sin(A2)], 1), np.stack([0 * S, 0 * S + .35, 0 * S + 1, np.clip((S - .93) * 12, 0, .5)], 1))
    if lows:
        rows = [z0, z0 + h * .35, z1 - .012, z1]
        a = np.arange(sides) * TAU / sides
        lv = np.concatenate([np.stack([c[0] + (lob(a, z) - .005 - .012 * (z == z1)) * np.cos(a), c[1] + (lob(a, z) - .005 - .012 * (z == z1)) * np.sin(a), 0 * a + z], 1) for z in rows])
        low(lv, grid(4, sides, wrap_v=True) + ([[3 * sides + i for i in range(sides)]] if top else []), True)


def rings(prof, courses, blocks, kind, c=(0, 0), segs=16, hole=None, joint=.010, tone=.45, chips=.45):
    """Masonry in the round: prof(z) its radius, courses the heights between them; every course so many blocks. For the picture only."""
    for i, (z0, z1) in enumerate(zip(courses, courses[1:])):
        a0 = (i % 2) * math.pi / blocks + rnd(.05)
        for k in range(blocks):
            a, b = a0 + k * TAU / blocks, a0 + (k + 1) * TAU / blocks
            m, zm = (a + b) / 2, (z0 + z1) / 2
            r = prof(zm)
            x, y = c[0] + r * math.cos(m), c[1] + r * math.sin(m)
            if hole is not None and hole(x, y, zm):
                continue
            n = V(math.cos(m), math.sin(m), (prof(z0) - prof(z1)) / (z1 - z0))
            n /= np.linalg.norm(n)
            t = V(-math.sin(m), math.cos(m), 0)
            L = 2 * r * math.sin((b - a) / 2) - joint
            q = V(x, y, zm) + n * (rnd(.005) - .045)
            out = r * (1 - math.cos((b - a) / 2))
            with dense():
                P(q - t * L / 2, q + t * L / 2, z1 - z0 - joint, .09, up=n, kind=kind, chips=chips, split=0, r=.016, tone=rnd(tone), curve=lambda s, n=n, out=out: n * (out * (4 * s * (1 - s) - .5))[:, None])


def smelter():
    """A round furnace of fire bricks on a stone foot, hooped with iron: the crucible hangs in its fire, metal runs out of the mouth into three moulds; tongs and rake lean on it."""
    R = lambda z: .80 - .16 * soft(np.array([z]), .10, 1.18)[0]
    D = .20  # how much higher the crown lies than the hearth it was drawn for
    C = (0, .06)
    mouth = lambda x, y, z: y < 0 and abs(x - 0) < .20 and z < .16 + .20 * math.sqrt(max(0, 1 - (x / .20) ** 2))
    rings(lambda z: .83, [0, .13], 11, 'stone', C, hole=mouth)
    rings(R, list(np.linspace(.13, 1.05, 9)), 17, 'brick', C, hole=mouth)
    turned_([(.80, 0), (.80, .13), (.77, .13), (R(.4) - .022, .4), (R(.7) - .022, .7), (R(1.06) - .022, 1.06)], 'mortar', (0, 0, 0, .3), 18, dense=.012, center=C)
    shapes.LO.pop()
    n = 20
    a = np.arange(n) * TAU / n - math.pi / 2
    rows = [(.835, 0), (.835, .125), (.795, .135), (R(.6) + .002, .60), (R(1.06) + .002, 1.06)]
    v = np.array([(C[0] + r * math.cos(q), C[1] + r * math.sin(q), z) for r, z in rows for q in a])
    f = [q for i, q in enumerate(grid(5, n, wrap_v=True)) if not (i % n in (0, n - 1) and i // n < 2)]
    low(v, f)
    XF.append((np.eye(3), V(0, 0, D)))
    for k in range(13):  # the crown of dressed blocks
        q0, q1 = k * TAU / 13 + .012, (k + 1) * TAU / 13 - .012
        p, q = [V(C[0] + .555 * math.cos(q_), C[1] + .555 * math.sin(q_), .915) for q_ in (q0, q1)]
        P(p, q, .21, .125, up=(0, 0, 1), kind='slab', chips=.6, wear=.9, tone=rnd(.45), make_low=False, curve=lambda s, m=(q0 + q1) / 2: V(math.cos(m), math.sin(m), 0) * (.030 * (4 * s * (1 - s) - .4))[:, None])
    turned_([(.655, .858), (.668, .875), (.665, .965), (.645, .978), (.470, .978), (.452, .965), (.440, .80), (.0, .80)], 'soot', (.02, .015, .012, 1), 20, dense=.012, center=C, shake=.0)
    shapes.HI['soot'].pop()
    with dense():
        turned_([(.455, .97), (.445, .78), (0, .78)], 'soot', (.030, .018, .012, 1), 20, dense=.010, center=C)
    XF.pop()
    for z in (.20, 1.00):
        r = R(z) + .020
        turned_([(r - .02, z - .030), (r + .012, z - .028), (r + .010, z + .028), (r - .02, z + .030)], 'iron', (0, .5, 0, .8), 20, dense=.008, center=C, lo_rows=[1, 2, 3])
        for k in range(10):
            q = k * TAU / 10 + .2
            nail((C[0] + (r + .013) * math.cos(q), C[1] + (r + .013) * math.sin(q), z), (math.cos(q), math.sin(q), 0), .015, 'iron')
    heap((C[0], C[1], .80 + D), .445, .10, 'fire', 90, .050, sides=12)
    # the crucible: thick iron, a lip to pour from, two arms that lie on the crown
    with at((C[0], C[1], .80 + D), np.diag((1.14, 1.14, 1.30))):
        lip = lambda q, z, *s: .050 * np.clip(np.cos(q + math.pi / 2), 0, 1) ** 9 * np.clip((z - .36) / .10, 0, 1)
        turned_([(.12, .06), (.215, .10), (.262, .20), (.275, .32), (.262, .40), (.290, .445), (.300, .475), (.292, .500), (.255, .500), (.238, .47), (.232, .42), (0, .42)], 'cast', (0, .3, 0, .8), 16, dense=.007, wave=lip, lo_rows=[0, 1, 2, 3, 4, 6, 7, 8, 10, 11])

        def melt(v):
            r = np.hypot(v[:, 0], v[:, 1])
            k = soft(noise(v * V(9, 9, 0) + 3) + .5 * noise(v * V(22, 22, 0)), .05, .30)
            return mixc(np.clip(k * .85 + .25 + soft(r, .14, .235) * .6, 0, 1), (1.0, .22, .010, 1), (.34, .022, .002, 1))
        K, m = 40, 60
        S, A2 = np.repeat(np.linspace(1, .01, K), m) * .240, np.tile(np.arange(m) * TAU / m, K)
        v = np.stack([S * np.cos(A2), S * np.sin(A2), .435 + 0 * S], 1)
        put('flame', v, grid(K, m, wrap_v=True), v, melt(v))
        for s in (-1, 1):
            P((s * .27, 0, .325), (s * .60, 0, .225), .075, .060, up=(0, 0, 1), **IRON)
            t = np.linspace(0, math.pi, 9)
            rod(np.stack([s * (.285 + .115 * np.sin(t)), 0 * t, .30 + .20 * (1 - np.cos(t)) / 2], 1), .017, 'iron', sides=5, low_every=2)
        turned_([(.268, .355), (.286, .358), (.286, .390), (.268, .393)], 'iron', (0, .4, 0, .8), 16, dense=.006, lo_rows=[1, 2])
        shapes.LO.pop()
    # the mouth: an arch of slabs, the glow in it, the channel and the moulds
    with at((0, C[1], 0)):
        voussoirs(0, -.80, .20, .16, .20, .16, 7, .11, 'slab')
        for s in (-1, 1):
            P((s * .255, -.75, 0), (s * .255, -.75, .165), .11, .20, up=(0, -1, 0), kind='slab', chips=.5, tone=rnd(.4))
        c = curve_of(0, .20, 0, .16, .20, 7)
        low(np.array([(x, y, z) for y in (-.81, -.46) for x, z in c]), [[i, len(c) + i, len(c) + i + 1, i + 1] for i in range(len(c) - 1)], True)
        with dense():
            voussoirs(0, -.72, .205, .16, .205, .30, 7, .02, 'brick_soot')
            for s in (-1, 1):
                P((s * .215, -.62, 0), (s * .215, -.62, .17), .34, .03, up=(1, 0, 0), kind='brick_soot', chips=0, split=0)
        heap((0, -.55, .0), 0, .17, 'fire', 45, .040, square=(.20, .13))
        quad((-.2, -.47, 0), (.2, -.47, 0), (.2, -.47, .34), (-.2, -.47, .34))
        P((0, -.58, .045), (0, -.93, .022), .13, .045, up=(0, 0, 1), kind='slab', chips=.3, taper=.9)
        with dense():
            glowing((0, -.60, .066), (0, -.925, .044), .052, .012, (1.0, .42, .06, 1))
    # leaning tools: rake, tongs, a poker; an ore basket's lumps at the foot
    for q, l, w in ((-.62, 1.30, 'rake'), (-.44, 1.22, 'poker'), (-.27, 1.27, 'tongs')):
        d, t = V(math.cos(q), math.sin(q), 0), V(-math.sin(q), math.cos(q), 0)
        p0, p1 = V(*C, 0) + d * .92, V(*C, l) + d * .69
        if w == 'tongs':
            for s in (-1, 1):
                rod([p0 + t * s * .012, p0 + (p1 - p0) * .18 + t * s * .040, p0 + (p1 - p0) * .32 - t * s * .008, p1 - t * s * .045], .013)
        else:
            stick(p0 + (p1 - p0) * .42, p1, .019, 'pole', split=0)
            rod([p0 + (p1 - p0) * .02, p0 + (p1 - p0) * .44], .012)
            if w == 'rake':
                P(p0 - t * .075 + V(0, 0, .03), p0 + t * .075 + V(0, 0, .03), .055, .016, up=d, **IRON)
    for x, y, r in ((-.70, -.52, .075), (-.58, -.63, .055), (-.76, -.38, .05), (-.63, -.50, .045)):
        with dense():
            home.lump(x, y, r * .75, r, 'ore')
        v = np.array([(x + r * .95 * math.cos(q) * k, y + r * .95 * math.sin(q) * k, z * r) for k, z in ((.9, 0), (1, .8), (.55, 1.55)) for q in np.arange(5) * TAU / 5])
        low(v, grid(3, 5, wrap_v=True) + [[10, 11, 12, 13, 14]], True)


def bellows():
    """The great bellows on their trestle: two boards of oak, folds of hide nailed to them, the lever over it with a cow's horn, an iron snout to the fire."""
    # the snout looks to +x and down a little, as before
    x0, x1 = -.42, .42
    wide = lambda t: .30 * np.sin(np.clip(.28 + t * .86, 0, 1) * math.pi) ** .55 + .055
    for s, tilt in ((-1, -.02), (1, .30)):  # lower board, raised upper board
        p, q = V(x1, 0, .66), V(x0, 0, .66 + tilt)
        P(p, q, .60, .038, up=(0, 0, 1), kind='bench', wear=.8, segs=3, plain=True, shape=lambda t: .30 + .74 * np.sin(np.clip(t * 1.05 + .06, 0, 1) * math.pi * .62) ** .9 - .10 * np.clip(t - .86, 0, 1) * 7, tone=s * .1)
        for k in (.42, .74):
            c = p + (q - p) * k + V(0, 0, .024 * s)
            w = .25 if k < .5 else .275
            P(c - V(0, w, 0), c + V(0, w, 0), .070, .022, up=(0, 0, 1), kind='dark', make_low=False)
            for y in (-.2, 0, .2):
                nail(c + V(0, y, .013 * s), (0, 0, s), .012, 'iron')

    def hide(t, a):  # t up, a round the outline from one side of the snout to the other
        k = np.abs(a)
        along = 1 - (1 - np.clip(k, 0, 1)) ** 1.0
        X = x1 + (x0 - x1) * along
        w = (.30 + .74 * np.sin(np.clip(along * 1.05 + .06, 0, 1) * math.pi * .62) ** .9) * .30
        Y = np.sign(a) * w * np.clip((1.0 - k) / .06, 0, 1) ** .5
        zt = .66 + .30 * along
        zb = .66 - .02 * along
        f = np.abs(np.sin(t * math.pi * 3)) * (.055 * np.clip(along * 1.6, 0, 1))
        n = np.stack([-np.clip((k - .90) / .1, 0, 1), np.sign(a) * 1.0, 0 * a], 1)
        return np.stack([X, Y, zb + (zt - zb) * t], 1) + n * (f + .004)[:, None]
    small.cloth(hide, 'hide_', 60, 220, 5, 11, -1, 1, (0, .2, 0, .5), out=lambda p: p - V(.05, 0, .70), thick=.006)
    with at((.40, 0, .665), rot('y', 100)):
        turned_([(.085, -.03), (.092, .02), (.070, .07), (.048, .15), (.036, .235), (.042, .245), (.040, .26), (.018, .26)], 'iron', (0, .4, 0, .8), 7, lo_rows=[0, 1, 3, 4, 6, 7])
    for x, w in ((-.34, .33), (.30, .20)):  # the trestle
        for s in (-1, 1):
            P((x + .02 * s, s * (w + .035), 0), (x, s * w, .62), .062, .055, kind='dark', plain=True)
        P((x, -w - .02, .60), (x, w + .02, .60), .070, .060, up=(0, 0, 1), kind='dark', plain=True)
        P((x, -w - .01, .20), (x, w + .01, .20), .045, .040, up=(0, 0, 1), kind='dark', plain=True)
    P((-.36, 0, .20), (.32, 0, .20), .055, .040, up=(0, 0, 1), kind='dark', plain=True)
    for s in (-1, 1):  # the gallows and the lever
        P((-.02, s * .37, 0), (-.02, s * .33, 1.40), .060, .055, kind='dark', plain=True)
    P((-.02, -.40, 1.40), (-.02, .40, 1.40), .080, .075, up=(0, 0, 1), kind='dark', plain=True)
    P((-.50, .02, 1.36), (.56, .02, 1.48), .062, .052, up=(0, 0, 1), kind='pole', taper=.75, plain=True)
    rod([(-.02, .02, 1.36), (-.02, .02, 1.46)], .018, sides=4)
    sweep(np.array([(-.44, .02, 1.37), (-.435, .015, 1.18), (-.43, .005, .99)]), .013, 'rope', sides=4, strands=3, twist=60)
    sweep(np.array([(.52, .02, 1.47), (.53, .02, 1.30), (.52, .03, 1.10)]), .011, 'rope', sides=4, strands=3, twist=60)
    P((.52, -.05, 1.09), (.52, .11, 1.09), .030, .030, up=(0, 0, 1), kind='horn', r=.013, chips=0, split=0, plain=True)


def quench():
    """A trough hollowed from staves, hooped, black water with a skin of scale; tongs stand in it, a cloth over its rim."""
    w, d, h = .90, .52, .52
    for s in (-1, 1):
        for i in range(3):
            z = .07 + (h - .07) * (i + .5) / 3
            P((-w / 2, s * (d / 2 - .02 + .012 * (z - .3)), z), (w / 2, s * (d / 2 - .02 + .012 * (z - .3)), z), (h - .07) / 3 - .004, .040, up=(0, s, 0), kind='bench', age=.3, split=.5, make_low=False)
            P((s * (w / 2 - .03), -d / 2 + .03, z), (s * (w / 2 - .03), d / 2 - .03, z), (h - .07) / 3 - .004, .040, up=(s, 0, 0), kind='bench', age=.3, split=.5, make_low=False)
    a, b = V(-w / 2, -d / 2, .07), V(w / 2, d / 2, h)
    box(a, b, 'tu')
    i = .042
    quad((a[0], a[1], h), (b[0], a[1], h), (b[0] - i, a[1] + i, h), (a[0] + i, a[1] + i, h)), quad((b[0], a[1], h), (b[0], b[1], h), (b[0] - i, b[1] - i, h), (b[0] - i, a[1] + i, h))
    quad((b[0], b[1], h), (a[0], b[1], h), (a[0] + i, b[1] - i, h), (b[0] - i, b[1] - i, h)), quad((a[0], b[1], h), (a[0], a[1], h), (a[0] + i, a[1] + i, h), (a[0] + i, b[1] - i, h))
    zw = h - .075
    quad((a[0] + i, b[1] - i, h), (a[0] + i, b[1] - i, zw), (b[0] - i, b[1] - i, zw), (b[0] - i, b[1] - i, h)), quad((a[0] + i, a[1] + i, h), (a[0] + i, a[1] + i, zw), (a[0] + i, b[1] - i, zw), (a[0] + i, b[1] - i, h))
    quad((a[0] + i, a[1] + i, zw), (b[0] - i, a[1] + i, zw), (b[0] - i, b[1] - i, zw), (a[0] + i, b[1] - i, zw))
    n, m = 120, 70
    X, Y = np.meshgrid(np.linspace(a[0] + .02, b[0] - .02, n), np.linspace(a[1] + .02, b[1] - .02, m), indexing='ij')
    q = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel() + zw], 1)
    r = np.hypot(q[:, 0] - .16, q[:, 1] - .02)
    q[:, 2] += .003 * np.sin(r * 70) * np.exp(-r * 5) + .001 * noise(q * 14)
    col = mixc(soft(noise(q * 7) + .4 * noise(q * 25), .05, .40), (.012, .018, .022, 1), (.075, .085, .085, 1))
    put('wet', q, [g[::-1] for g in grid(n, m)], q, mixc(soft(np.sin(r * 70) * np.exp(-r * 5), .15, .5), col, (.16, .19, .20, 1)))
    for x in (-.29, .29):
        for s in (-1, 1):
            P((x, s * (d / 2 + .003), .03), (x, s * (d / 2 + .003), h + .006), .050, .014, up=(0, s, 0), make_low=s < 0, **IRON)
            for z in (.13, .28, .43):
                nail((x, s * (d / 2 + .011), z), (0, s, 0), .011, 'iron')
        P((x, -d / 2 - .035, .035), (x, d / 2 + .035, .035), .085, .070, up=(0, 0, 1), kind='dark')
    for s in (-1, 1):
        rod([(.16 + s * .030, .02, zw - .05), (.20 - s * .012, .05, zw + .10), (.25 - s * .045, .16, .84)], .0125)
    small.cloth(lambda t, k: np.stack([-.17 + .10 * k + .012 * np.sin(t * 9 + k * 3), -d / 2 - .012 - .012 * np.sin(k * 5 + 2) * t + .10 * np.clip(.14 - t, 0, 1) / .14 * 1.0, h + .012 - .26 * np.clip(t - .14, 0, 1)], 1), 'rag', 60, 40, 5, 4, -1, 1, (0, .3, 0, .5), out=lambda p: np.tile((0, -1., .4), (len(p), 1)), thick=.005)


# ---- the kitchen -------------------------------------------------------------------------------------------------------------------------------
def fire_ring(r=.40, n=11, embers=.24, logs=True, high=.11, c=(0, 0)):
    """Field stones round a fire: every stone a body of its own; in it ash, embers and burning wood."""
    for i in range(n):
        a = i * TAU / n + rnd(.05)
        s = V(.095 + rnd(.012), .070 + rnd(.010), high * .60 + rnd(.012))
        o = V(c[0] + r * math.cos(a), c[1] + r * math.sin(a), s[2] * .72)
        m = rot('z', math.degrees(a) + 90 + rnd(8))
        k = rnd(30)
        sculpt(lambda q: (lambda p: (np.sum((np.abs(p) / s) ** 3.2, 1) ** (1 / 3.2) - 1) * .06 + .013 * noise(p * 13 + k) + .004 * noise(p * 40 + k))((q - o) @ m), o - .13, o + .13, 'stone', (rnd(.5), 0, 0, .7), 26, .0070)
    heap((c[0], c[1], .012), r - .05, .055, 'fire', 60, .036, sides=9)
    if logs:
        for i in range(5):
            a = i * TAU / 5 + .5
            d = V(math.cos(a), math.sin(a), 0)
            stick(V(*c, .055) + d * (r - .09), V(*c, .15) + d * .03, .034, 'charred', segs=1, split=.6)


def pot_(c, r, h, kind='cast', legs=True, full=None, segs=16, rim=.022):
    """A cast iron pot with a belly, three ribs, two ears and a bail."""
    x, y, z = c
    with at((x, y, z)):
        prof = [(r * .30, 0), (r * .70, h * .07), (r * .96, h * .28), (r, h * .46), (r * .90, h * .70), (r * .80, h * .86), (r * .86, h * .95), (r * .90, h), (r * .84, h * 1.01), (r * .74, h * .90), (r * .78, h * .78), (0, h * .78)]
        rib = lambda a, zz, *s: .007 * (np.exp(-((zz - h * .56) / .008) ** 2) + np.exp(-((zz - h * .36) / .008) ** 2))
        turned_(prof, kind, (0, .3, 0, .8), segs, dense=.006, wave=rib, lo_rows=[0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11])
        if legs:
            for i in range(3):
                a = i * TAU / 3 + .5
                P((r * .62 * math.cos(a), r * .62 * math.sin(a), h * .12), (r * .74 * math.cos(a), r * .74 * math.sin(a), -.075), .036, .030, up=(math.cos(a), math.sin(a), 0), kind=kind, chips=0, split=0, tone=0)
        for s in (-1, 1):
            t = np.linspace(-1.9, 1.9, 9)
            rod(np.stack([s * (r * .88 + .034 * np.cos(t)), 0 * t, h * .90 + .036 * np.sin(t)], 1), .009, kind, sides=4, low_every=2)


def stew(c, r, z):
    """Broth with fat eyes, roots and meat in it."""
    x, y = c
    turned_([(r, z), (r * .6, z + .006), (0, z + .008)], 'food', (.20, .070, .016, 1), 14, center=c, shake=.004, lo_rows=[0, 2])
    for i in range(18):
        a, s = i * 2.4, r * .86 * math.sqrt((i + .4) / 18)
        k = [(.52, .15, .018, 1), (.42, .28, .09, 1), (.12, .045, .022, 1), (.10, .17, .035, 1)][i % 4]
        o = V(x + s * math.cos(a), y + s * math.sin(a), z + .008)
        with dense():
            sculpt(lambda q: ell(q, o, (.026, .020, .016), rot('z', i * 40)) + .004 * noise(q * 40), o - .034, o + .034, 'food', k, 6, .004)


def chain(p, q, s=.055):
    p, q = V(*p), V(*q)
    n = max(2, int(np.linalg.norm(q - p) / (s * .74)))
    a = np.arange(12) * TAU / 12
    for i in range(n):
        o = np.stack([np.cos(a) * s * .30, 0 * a, np.sin(a) * s * .52], 1)
        sweep((o[:, [1, 0, 2]] if i % 2 else o) + p + (q - p) * (i + .5) / n, s * .115, 'iron', closed=True, make_low=False, dense=7, rough=.0003, par=(0, .4, 0, .8))
    rod([p, q], s * .17, make_high=False, sides=4)


def cooking_pot():
    """Three wrought legs with a ring at their head, a chain, the round pot over burning logs in a ring of stones; stew in it, the ladle's handle over the rim."""
    fire_ring(.40, 11, high=.105)
    top = V(0, 0, 1.24)
    for i in range(3):
        a = i * TAU / 3 - math.pi / 2 + .35
        d = V(math.cos(a), math.sin(a), 0)
        foot = V(.515 * d[0], .565 * d[1], 0)
        t = np.linspace(0, 1, 7)
        pts = foot + (top - foot) * t[:, None] + d * (.035 * np.sin(t * math.pi))[:, None]
        rod(pts, np.linspace(.020, .016, 7), sides=5, low_every=3)
        turned_([(.012, 0), (.040, .004), (.030, .020), (.014, .032)], 'iron', (0, .5, 0, .8), 6, center=tuple(foot[:2]), lo_rows=[1, 2, 3])
        k = pts[-1]
        q = np.linspace(0, 1.6 * math.pi, 9)
        rod(np.stack([k[0] + d[0] * (.012 + .030 * np.sin(q)), k[1] + d[1] * (.012 + .030 * np.sin(q)), k[2] + .032 * (1 - np.cos(q))], 1), .011, sides=4, low_every=2)
    q = np.arange(16) * TAU / 16
    sweep(np.stack([.045 * np.cos(q), .045 * np.sin(q), 0 * q + 1.215], 1), .012, 'iron', closed=True, sides=4, dense=8, low_every=2, par=(0, .4, 0, .8))
    chain((0, 0, 1.21), (0, 0, .94))
    pot_((0, 0, .30), .335, .40)
    q = np.linspace(0, math.pi, 13)
    rod(np.stack([.315 * np.cos(q), 0 * q, .665 + .275 * np.sin(q) ** .9], 1), .010, sides=4, low_every=2)
    stew((0, 0), .268, .615)
    rod([(.05, .02, .60), (.10, .03, .72), (.215, .055, .86), (.250, .062, .885), (.262, .065, .865)], .0095, 'pole_', sides=4)


def swirl(c, r, z, a=(.16, .42, .03, 1), b=(.030, .11, .015, 1), d=(.26, .05, .34, 1), kind='glaze'):
    """A brew that turns: bright veins wound to its middle, bubbles at the rim."""
    K, m = 70, 110
    S, A2 = np.repeat(np.linspace(1, .01, K), m), np.tile(np.arange(m) * TAU / m, K)
    q = np.stack([c[0] + r * S * np.cos(A2), c[1] + r * S * np.sin(A2), 0 * S + z], 1)
    w = np.sin(2 * A2 + 7 * np.log(S + .12) + 1.8 * noise(q * 8))
    g = np.sin(2 * A2 + 7 * np.log(S + .12) + 2.0 + 1.5 * noise(q * 9 + 4))
    col = mixc(soft(w, -.1, .9), b, a)
    col = mixc(soft(g, .55, .98) * .8, col, d)
    col = mixc(soft(w, .90, 1.0) * .6, col, (.62, .85, .25, 1))
    q[:, 2] += .006 * w - .020 * (1 - S) ** 2
    put(kind, q, grid(K, m, wrap_v=True), q, col)
    n = 14
    v = [(c[0] + r * s * math.cos(q_), c[1] + r * s * math.sin(q_), z - (0 if s > .5 else .016)) for s in (1.0, .4) for q_ in np.arange(n) * TAU / n]
    low(np.array(v), grid(2, n, wrap_v=True) + [[n + i for i in range(n)]], True)
    for i in range(16):
        q_, s, k = i * 2.4 + rnd(.3), r * (.55 + .38 * abs(rnd(1.0))), .010 + abs(rnd(.018))
        o = V(c[0] + s * math.cos(q_), c[1] + s * math.sin(q_), z)
        with dense():
            sculpt(lambda p: ell(p, o, (k, k, k * .75)), o - k * 1.5, o + k * 1.5, kind, mixc(np.array([.35]), a, (.75, .95, .45, 1))[0], 6, .003)


def cauldron():
    """A witch's cauldron on a beam between two forked posts, green brew turning in it, herbs, a skull and a bunch of feathers on the beam, a rune stone among the fire's stones."""
    fire_ring(.36, 10, high=.10)
    for s in (-1, 1):
        P((0, s * .715, 0), (.0, s * .66, 1.26), .130, .115, up=(0, s, 0), kind='twisted', r=.050, segs=2, taper=.85, split=.6, curve=lambda t, s=s: np.stack([.040 * np.sin(t * 5 + s), .020 * np.sin(t * 7), 0 * t], 1))
        for k in (-1, 1):  # the fork
            P((.012 * k + .040 * math.sin(5 + s), s * .662, 1.20), (.105 * k, s * .690, 1.44), .066, .060, up=(0, s, 0), kind='twisted', r=.026, taper=.55, split=.5, plain=True)
        for k in (-1, 1):  # roots of iron: braces to the floor
            P((k * .27, s * .765, .015), (.02 * k, s * .70, .40), .045, .040, up=(0, s, 0), kind='twisted', r=.016, plain=True)
        sweep(np.array([(.062 * math.cos(q), s * .665 + .060 * math.sin(q), 1.20 + .010 * q) for q in np.linspace(0, 4 * TAU / 1, 40)]) * V(1, 1, 1), .010, 'rope', make_low=False, strands=0)
    P((0, -.79, 1.315), (.0, .79, 1.315), .098, .092, up=(0, 0, 1), kind='twisted', r=.040, segs=2, bend=(.0, -.020), split=.6)
    chain((0, -.18, 1.28), (0, -.355, .90), .055), chain((0, .18, 1.28), (0, .355, .90), .055)
    with at((0, 0, .36), rot('z', 90)):
        pot_((0, 0, 0), .435, .47, segs=16)
        for i in range(8):  # signs cast into its side
            a = i * TAU / 8 + .2
            o = V(.443 * math.cos(a), .443 * math.sin(a), .205)
            d = V(math.cos(a), math.sin(a), 0)
            t = V(-math.sin(a), math.cos(a), 0)
            q = np.arange(14) * TAU / 14
            sweep(np.stack([o + t * .036 * math.cos(k) + V(0, 0, .036 * math.sin(k)) for k in q]), .0055, 'iron', closed=True, make_low=False, dense=6)
            for u in ((-.03, -.02, .03, -.02), (.03, -.02, 0, .034), (0, .034, -.03, -.02)):
                rod([o + t * u[0] + V(0, 0, u[1]), o + t * u[2] + V(0, 0, u[3])], .0045, make_low=False)
    swirl((0, 0), .355, .765)
    P((-.10, -.12, .74), (-.36, -.34, 1.06), .036, .030, up=(0, 0, 1), kind='pole', r=.014)
    for y, l in ((-.52, .26), (.46, .30)):  # bundles of herbs
        for i in range(6):
            import wild
            wild.leaf((rnd(.012), y + rnd(.02), 1.25), (rnd(.35), rnd(.35), -1), l * (1 + rnd(.12)), .125, rnd(.4), .1, 4, 16, 7, rnd(.9), 2)
        sweep(np.array([(0, y, 1.36), (.0, y, 1.29), (0, y, 1.22)]), .017, 'rope', sides=4, strands=3, twist=80)
    skull((.0, .62, 1.40), .110, 55)


def skull(p, r, deg=0, m=None):
    """A man's skull, its face to -y before it is turned."""
    m = rot('z', deg) if m is None else m
    o = V(*p)
    s = r

    def f(q):
        x = (q - o) @ m / s
        a = np.stack([np.abs(x[:, 0]), x[:, 1], x[:, 2]], 1)
        d = blend(ell(x, (0, .18, .30), (.72, .86, .70)), block(x, (0, -.42, -.22), (.34, .28, .30), .14), k=.25)
        d = blend(d, ell(a, (.46, -.36, -.02), (.20, .24, .13)), k=.12)
        d = cut(d, ell(a, (.27, -.72, .10), (.185, .24, .17)), .05)
        d = cut(d, ell(a * V(1.8, 1, 1), (0, -.76, -.17), (.13, .16, .13)), .03)
        teeth = np.maximum(np.abs(x[:, 2] + .42) - .012, -(-x[:, 1] - .56))
        return np.maximum(d, -teeth + .0 * d) * s
    sculpt(f, o - r * 1.25, o + r * 1.35, 'bone', lambda v: mixc(soft(noise(v * 30), .0, .5) * .6, (.56, .47, .32, 1), (.30, .20, .10, 1)), 90, r / 19)


def oven():
    """A bread oven: a dome of baked clay with a brick mouth on a fieldstone base, its wood in a niche, an iron door leaning by, loaves on the slab, the baker's peel."""
    X, Y0, Y1, H = .86, -.62, .62, .74
    hole = arch(X - .24, .33, .30, .18)
    wall((-X, Y0, 0), (1, 0, 0), (0, 0, 1), 2 * X, H, .145, (.17, .36), hole=hole, proud=.30)
    wall((X, Y0, 0), (0, 1, 0), (0, 0, 1), Y1 - Y0, H, .145, (.17, .36), proud=.30), wall((-X, Y1, 0), (0, -1, 0), (0, 0, 1), Y1 - Y0, H, .145, (.17, .36), proud=.25)
    c = curve_of(-.24, .33, 0, .30, .18, 6)
    quad(*[V(x, Y0, z) for x, z in [(-X, 0), *c[:5], (-.24, H), (-X, H)]]), quad(*[V(x, Y0, z) for x, z in [*c[4:], (X, 0), (X, H), (-.24, H)]])
    quad((X, Y0, 0), (X, Y1, 0), (X, Y1, H), (X, Y0, H)), quad((-X, Y1, 0), (-X, Y0, 0), (-X, Y0, H), (-X, Y1, H)), quad((X, Y1, 0), (-X, Y1, 0), (-X, Y1, H), (X, Y1, H))
    voussoirs(-.24, Y0, .33, .30, .18, .10, 9, .10, 'stone', lows=False)
    low(np.array([(x, y, z) for y in (Y0, -.20) for x, z in c]), [[i, len(c) + i, len(c) + i + 1, i + 1] for i in range(len(c) - 1)], True)
    quad((-.57, -.21, 0), (.09, -.21, 0), (.09, -.21, .48), (-.57, -.21, .48))
    with dense():
        P((-.24, -.18, 0), (-.24, -.18, .52), .70, .04, up=(0, -1, 0), kind='soot', chips=0, split=0)
        for s in (-1, 1):
            P((-.24 + s * .345, -.40, 0), (-.24 + s * .345, -.40, .32), .42, .02, up=(1, 0, 0), kind='soot', chips=0, split=0)
        voussoirs(-.24, Y0 + .10, .342, .30, .192, .50, 9, .02, 'soot')
    k = 0
    for z, xs in ((.062, (-.49, -.365, -.24, -.115, .01)), (.172, (-.43, -.305, -.18, -.055)), (.282, (-.36, -.24, -.12))):
        for x in xs:
            k += 1
            P((x + rnd(.01), Y0 + .05 + rnd(.03), z), (x + rnd(.01), -.24, z), .118, .108, up=(0, 0, 1), kind='pole', r=(.050, .026)[k % 2], split=.8, age=.1, tone=rnd(.4), chips=.3)
    # the slab
    for i, (a, b) in enumerate(((-.90, -.34), (-.34, .30), (.30, .90))):
        P((a + .004, -.47, H + .045), (b - .004, -.47, H + .045), .36, .10, up=(0, 0, 1), kind='slab', chips=.55, wear=.9, tone=rnd(.4), make_low=False)
        P((a + .004, .16, H + .043), (b - .004, .16, H + .043), .92, .09, up=(0, 0, 1), kind='slab', chips=.3, tone=rnd(.4), make_low=False)
    ring_box((-.90, -.655, H - .005), (.90, .635, H + .095), .020)
    # the dome: clay smoothed by hand, cracked by heat, blackened over the mouth
    o, z0 = V(0, .085, H + .09), H + .09
    cracks = lambda q: np.abs(noise(q * 5.2 + 3)) + .10 * np.abs(noise(q * 17))

    def dome(q):
        p = (q - o) / V(.735, .565, .72)
        d = (np.linalg.norm(p * V(1, 1, 1), axis=1) - 1) * .56
        d = d + .010 * noise(q * 6) + .0045 * noise(q * V(16, 16, 30)) + .010 * np.clip(1 - cracks(q) / .034, 0, 1) * 1.3
        return np.maximum(d, z0 - q[:, 2])

    def clay(v):
        c_ = mixc(soft(noise(v * 6) + .4 * noise(v * 21), -.4, .6), (.34, .20, .095, 1), (.56, .38, .20, 1))
        c_ = mixc(np.clip(1 - cracks(v) / .024, 0, 1) * .8, c_, (.10, .050, .025, 1))
        low_ = soft(v[:, 2] - z0 + .06 * noise(v * 8), .0, .14)
        c_ = mixc((1 - low_) * .45, c_, (.20, .11, .055, 1))
        s = np.clip(1 - np.hypot(v[:, 0] / .26, (v[:, 2] - z0 - .46) / .22), 0, 1) * (v[:, 1] < -.05)
        return mixc(np.clip(s * 1.5 + .3 * noise(v * 10) * (s > 0), 0, .92), c_, (.035, .024, .018, 1))
    sculpt(dome, (-.80, -.55, z0 - .01), (.80, .68, z0 + .77), 'clay_', clay, 0, .0105)
    n, rows = 14, [(1.0, 0), (.965, .27), (.84, .55), (.60, .80), (.30, .955)]
    v = [(o[0] + .735 * r * math.cos(a), o[1] + .565 * r * math.sin(a), z0 + .72 * z) for r, z in rows for a in np.arange(n) * TAU / n] + [(o[0], o[1], z0 + .72)]
    low(np.array(v), grid(5, n, wrap_v=True) + [[4 * n + i, 4 * n + (i + 1) % n, 5 * n] for i in range(n)], True)
    y, w, sp, rise = -.585, .275, z0 + .11, .27  # its mouth
    voussoirs(0, y, w, sp, rise, .30, 11, .125, 'brick', out=.0)
    for s in (-1, 1):
        for i in range(2):
            P((s * (w + .063) - .062, y + .15, z0 + .026 + i * .05), (s * (w + .063) + .062, y + .15, z0 + .026 + i * .05), .30, .046, up=(0, 0, 1), kind='brick', chips=.4, split=0, tone=rnd(.4), r=.010, make_low=False)
        x = sorted((s * w, s * (w + .125)))
        box((x[0], y, z0), (x[1], y + .30, sp), 'bu')
    c = curve_of(0, w, z0, sp, rise, 9)
    m = len(c)
    out = [(p_[0] * (w + .125) / w, sp + (p_[1] - sp) * (rise + .125) / rise) for p_ in c[1:-1]]
    low(np.array([(x, y_, z) for y_ in (y + .004, y + .30) for x, z in out]), [[i + 1, len(out) + i + 1, len(out) + i, i] for i in range(len(out) - 1)][::1], True)
    low(np.array([(x, y_, z) for y_ in (y, y + .12) for x, z in c]), [[i, m + i, m + i + 1, i + 1] for i in range(m - 1)], True)
    with dense():
        voussoirs(0, y + .04, w + .006, sp, rise + .006, .075, 11, .02, 'brick_soot')
    quad(*[V(x, y + .115, z) for x, z in c[::-1]])
    K = 90
    X_, Z_ = np.meshgrid(np.linspace(-.30, .30, K), np.linspace(z0 - .01, z0 + .40, K), indexing='ij')
    q = np.stack([X_.ravel(), 0 * X_.ravel() + y + .120, Z_.ravel()], 1)
    far = np.hypot(q[:, 0] / .24, (q[:, 2] - z0 - .05) / .26) + .22 * noise(q * 9)
    far_ = mixc(soft(far, .1, .7), (1.0, .55, .12, 1), (.50, .075, .010, 1))
    f = grid(K, K)
    put('flame', q, f if normals(q, f)[0][1] < 0 else [g[::-1] for g in f], q, mixc(soft(far, .65, 1.15), far_, (.030, .012, .007, 1)))
    # door, loaves, peel
    with at((.60, -.55, z0), rot('z', -10) @ rot('x', -14)):
        with dense():
            P((-.0, .0, .0), (0, 0, .34), .40, .014, up=(0, -1, 0), shape=lambda t: np.sqrt(np.clip(1 - np.clip((t - .42) / .60, 0, 1) ** 2, .02, 1)), **IRON)
            for z in (.07, .22):
                P((-.17, -.012, z), (.17, -.012, z), .028, .012, up=(0, -1, 0), **IRON)
        g = [(.20 * a_, 0, z_) for a_, z_ in ((-1, 0), (1, 0), (1, .15), (.80, .27), (.42, .34), (-.42, .34), (-.80, .27), (-1, .15))]
        low(np.array([V(*p_) - V(0, .008, 0) for p_ in g] + [V(*p_) + V(0, .008, 0) for p_ in g]), [list(range(8)), list(range(8, 16))[::-1]] + [[i, i + 8, (i + 1) % 8 + 8, (i + 1) % 8] for i in range(8)])
        rod([(-.05, -.02, .15), (-.05, -.055, .15), (.05, -.055, .15), (.05, -.02, .15)], .009, sides=4)
    for x, y_, a, col in ((-.68, -.52, 20, 1.0), (-.50, -.55, -30, .85), (-.60, -.46, 80, 1.15)):
        o2 = V(x, y_, z0 + .045 + (.055 if a == 80 else 0))
        m2 = rot('z', a)
        slash = lambda q: np.min([np.abs((q[:, 0] - k_) * .9 + q[:, 1] * .4) for k_ in (-.055, 0, .055)], axis=0)
        sculpt(lambda q: (lambda p_: ell(p_, (0, 0, 0), (.125, .062, .052)) + .008 * np.exp(-(slash(p_) / .008) ** 2) * (p_[:, 2] > 0) + .002 * noise(p_ * 40))((q - o2) @ m2), o2 - .15, o2 + .15, 'crust',
               lambda v: (lambda p_: mixc(np.exp(-(slash(p_) / .010) ** 2) * (p_[:, 2] > .01), mixc(soft(p_[:, 2] + .012 * noise(v * 40), -.03, .05), np.array((.42, .20, .055, 1)) * (col, col, col, 1), np.array((.24, .075, .016, 1)) * (col, col, col, 1)), (.62, .42, .19, 1)))((v - o2) @ m2), 40, .0060)
    P((.93, -.52, .0), (1.0, .28, 1.68), .036, .032, up=(1, 0, 0), kind='pole', r=.014, split=0, segs=2)
    P((1.0, .275, 1.665), (1.035, .46, 2.04), .25, .020, up=(1, 0, 0), kind='pale_wood', split=.1, shape=lambda t: np.clip(.50 + t * 5, 0, 1) - .35 * np.clip((t - .88) * 6, 0, 1), segs=3)


def quern():
    """Two millstones in a tray of oak on four splayed legs: the runner dressed with furrows, a peg to turn it, grain in its eye, flour run out round it, a scoop."""
    for s in (-1, 1):
        for t in (-1, 1):
            P((s * .275, t * .255, 0), (s * .235, t * .215, .53), .072, .066, up=(0, t, 0), kind='oak', plain=True)
        P((s * .262, -.25, .17), (s * .262, .25, .17), .050, .036, up=(s, 0, 0), kind='oak', plain=True)
    P((-.26, 0, .17), (.26, 0, .17), .055, .036, up=(0, 0, 1), kind='oak', plain=True)
    for i in range(4):
        P((-.315, -.225 + i * .15, .545), (.315, -.225 + i * .15, .545), .146, .042, up=(0, 0, 1), kind='oak', make_low=False, tone=rnd(.3))
    quad((-.31, -.30, .566), (.31, -.30, .566), (.31, .30, .566), (-.31, .30, .566)), quad((-.31, .3, .524), (.31, .3, .524), (.31, -.3, .524), (-.31, -.3, .524))
    for s in (-1, 1):
        P((-.340, s * .300, .580), (.340, s * .300, .580), .110, .030, up=(0, s, 0), kind='oak', plain=True), P((s * .325, -.285, .580), (s * .325, .285, .580), .110, .030, up=(s, 0, 0), kind='oak', plain=True)
    n, m = 40, 100
    S, A2 = np.repeat(np.linspace(0, 1, n), m), np.tile(np.arange(m) * TAU / m, n)
    r = .215 + S * (.060 + .012 * np.sin(A2 * 5) + .010 * np.sin(A2 * 3 + 1))
    q = np.stack([r * np.cos(A2), r * np.sin(A2), .606 - .040 * S ** 1.4 + .004 * noise(np.stack([A2 * 5, S * 6, 0 * S], 1))], 1)
    put('flour', q, [g[::-1] for g in grid(n, m, wrap_v=True)], q, (0, 0, 0, .3))
    a = np.arange(12) * TAU / 12
    low(np.concatenate([np.stack([r_ * np.cos(a), r_ * np.sin(a), 0 * a + z], 1) for r_, z in ((.278, .567), (.215, .608))]), grid(2, 12, wrap_v=True), True)
    turned_([(.222, .566), (.240, .575), (.242, .655), (.232, .668), (.1, .672)], 'stone', (-.3, 0, 0, .8), 12, dense=.006, shake=.004, chips=.35, worn=.6, lo_rows=[0, 2, 3])
    furrow = lambda q_, z, *s: np.zeros(np.size(q_))
    turned_([(.225, .676), (.238, .684), (.240, .765), (.222, .790), (.120, .802), (.070, .800), (.058, .785), (.050, .73), (0, .73)], 'stone', (.25, 0, 0, .8), 12, dense=.0055, shake=.004, chips=.35, worn=.7, wave=furrow, lo_rows=[0, 2, 3, 5, 6, 8])
    v, f, g, p, s = shapes.HI['stone'][-1]
    r_, an = np.hypot(v[:, 0], v[:, 1]), np.arctan2(v[:, 1], v[:, 0])
    cut_ = np.min([np.abs(np.sin(an - k * TAU / 9) * r_ - .040) + 9 * (np.cos(an - k * TAU / 9) < 0) for k in range(9)], axis=0)
    v[:, 2] -= .009 * np.clip(1 - cut_ / .008, 0, 1) * (v[:, 2] > .78) * (r_ > .075) * (r_ < .225)
    with dense():
        for i in range(60):
            k, w = i * 2.4, .046 * math.sqrt((i + .5) / 60)
            o = V(w * math.cos(k), w * math.sin(k), .775 + .012 * (1 - w / .05) + rnd(.004))
            sculpt(lambda q_: ell(q_, o, (.0095, .005, .0045), rot('z', i * 50)), o - .013, o + .013, 'crust', (.50, .30, .10, 1), 0, .0022)
    P((.165, .0, .78), (.172, .0, 1.02), .036, .036, up=(0, -1, 0), kind='oak', r=.016, shape=lambda t: 1.15 - .35 * np.sin(t * math.pi))
    with at((-.21, -.215, .570), rot('z', 35)):  # the scoop
        sculpt(lambda q_: np.maximum(cut(ell(q_, (0, 0, .030), (.080, .050, .034)), ell(q_, (.016, 0, .042), (.078, .042, .034)), .004), q_[:, 2] - .045), (-.09, -.06, -.01), (.09, .06, .07), 'maple', (rnd(.1), .05, 0, .6), 34, .0040)
        P((-.070, 0, .032), (-.17, 0, .040), .020, .016, up=(0, 0, 1), kind='maple', r=.007)


_w = home._w
_t = small._t
_s = lambda *t, **k: ('stone', {'moss': -3, 'tones': t, **k})
import rooms
PAINT = {**rooms.PAINT, 'stone': _s('#574f43', '#898071', '#b5ab98'), 'slab': _s('#605c55', '#918b81', '#bdb7aa'), 'brick': _s('#4c291c', '#804b36', '#ab765a'), 'brick_soot': _s('#1a100c', '#3a231a', '#59382a'), 'mortar': _s('#2b2620', '#4b443a', '#6d6455'),
         'fire': ('embers', {}), 'soot': _t(rough=.95, mottle=.5), 'flame': ('void', {'rough': .8}), 'wet': ('void', {'rough': .12}), 'wrought': ('iron', {'rust': .06, 'tones': ('#151516', '#2c2c2e', '#4d4c4b'), 'bright': .22}), 'forged': _t(rough=.36, mottle=.45, grain=(30, 30, 30), bump=.0012, dark='#0a0a0c', rub=.55, soil=.6), 'steel_dark': ('iron', {'rust': .04, 'tones': ('#35383c', '#5c6166', '#9aa0a5'), 'bright': .75}), 'trunk': ('log', {}), 'charred': _w('#120d0a', '#2a1f18', '#4c3a2c'),
         'twisted': _w('#1c130d', '#3f2c1e', '#69503a'), 'hide_': ('leather', {'tones': ('#2c150b', '#5c3119', '#8a5433')}), 'upright': ('oak', {}), 'horn': _t(rough=.35, mottle=.5, grain=(8, 60, 60)), 'rag': ('cloth', {'tones': ('#5f5442', '#94866b', '#c0b293'), 'stained': .8, 'soil': .6}), 'pole_': _w('#4d3a28', '#8a6c4d', '#b89a74'),
         'clay_': _t(rough=.88, mottle=.40, grain=(30, 30, 30), bump=.0022, dark='#2a160b', rub=.12), 'pale_wood': _w('#6d4c2c', '#a97f50', '#d3ab78'), 'flour': ('cloth', {'tones': ('#b9b09c', '#ddd6c4', '#f3eee0'), 'stained': 0, 'soil': .2})}
_all = {'half': True, 'tile': 1024, 'step': .0072, 'cage': .024, 'reach': .060, 'shade': .22, 'smooth': 42, 'angle': 55, 'floor': True, 'unseen': True, 'paint': PAINT}
ONE = {'soot': (.012, .009, .007, 1), 'horn': (.30, .21, .11, 1)}


def whole(f):
    def make():
        f()
        for q in shapes.HI.get('upright', []):  # wood whose grain runs up: the paint draws it along x
            q[2][:] = q[2][:, [2, 0, 1]]
        for k, c in ONE.items():
            for x in range(len(shapes.HI.get(k, []))):
                v, q, g, _, s = shapes.HI[k][x]
                shapes.HI[k][x] = (v, q, g, np.tile(np.array(c, float), (len(v), 1)), s)
    return make


THINGS = {'new_' + f.__name__: {'make': whole(f), 'seed': 200 + i, **_all, **k} for i, (f, k) in enumerate(((forge, {}), (anvil, {'step': .005}), (smelter, {}), (bellows, {'step': .0055}), (quench, {'step': .005}), (cooking_pot, {'step': .005, 'smooth': 62}), (cauldron, {'step': .0055, 'smooth': 62}), (oven, {}), (quern, {'step': .0048})))}
