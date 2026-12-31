"""The crafting stations made anew, second half: wood, cloth, paper and glass (stations.py has stone, fire and iron, and the word that asked for them)."""
import math
import numpy as np
from shapes import *
import shapes
import home
from home import V, at, rot, P
import small
from small import sculpt, ell, pill, block, blend, cut, mixc, soft, waxen, BRASS, turned_
import wild, rooms
import stations as st
from stations import dense, quad, box, ring_box, rod, stick, glowing, IRON, STEEL, chain, skull

TAU = math.tau
RED, BLUE, OCHRE, GREEN, CREAM, PLUM = (.30, .030, .024, 1), (.040, .085, .22, 1), (.46, .27, .055, 1), (.055, .125, .055, 1), (.62, .53, .36, 1), (.16, .035, .13, 1)
PAPER, INK = (.66, .55, .35, 1), (.045, .025, .015, 1)
LEAF = dict(chips=0, split=0, make_low=False)


# ---- what several of them need ------------------------------------------------------------------------------------------------------------------
def top_(w, d, z, n=3, kind='oak', th=.055, c=(0, 0), r=.012, ends=False, wear=.9):
    """A table top of n boards: one light slab. ends: a board across each end."""
    x = w / 2 - (.075 if ends else 0)
    for i in range(n):
        y = c[1] - d / 2 + d * (i + .5) / n
        P((c[0] - x + rnd(.003), y, z - th / 2), (c[0] + x + rnd(.003), y, z - th / 2), d / n - .004, th, up=(0, 0, 1), kind=kind, wear=wear, tone=rnd(.3), chips=.15, split=.35, make_low=False)
    if ends:
        for s in (-1, 1):
            P((c[0] + s * (w / 2 - .036), c[1] - d / 2, z - th / 2), (c[0] + s * (w / 2 - .036), c[1] + d / 2, z - th / 2), .072, th + .004, up=(0, 0, 1), kind=kind, wear=wear, chips=.2, make_low=False)
    ring_box((c[0] - w / 2, c[1] - d / 2, z - th), (c[0] + w / 2, c[1] + d / 2, z), r)


def face(kind, v, f, way, col):
    """A sheet that is seen from one side: its faces turned that way."""
    if (normals(v, f) @ V(*way)).mean() < 0:
        f = [q[::-1] for q in f]
    put(kind, v, f, v, col)


def B(p, q, w, th, up=(0, -1, 0), kind='oak', **k):
    """A board whose light body has four sides."""
    P(p, q, w, th, up=up, kind=kind, plain=True, **k)


def open_book(p, turn=0, tilt=0, w=.17, d=.12, cover=(.13, .035, .020, 1), pic=None, tris=44):
    """A thick book lying open, its pages rising from the back, lines of writing, a coloured capital, a ribbon."""
    with at(p, rot('z', turn) @ rot('x', tilt)):
        def book(q):
            x, y, z = q.T
            a = np.abs(x)
            page = np.maximum(np.maximum(a - w, np.abs(y) - d), np.abs(z - .026 - .020 * np.sin(np.clip(a / w, 0, 1) * math.pi * .85)) - .018)
            return np.minimum(page + .0008 * np.sin(z * 900), np.maximum(np.maximum(a - w - .013, np.abs(y) - d - .012), np.abs(z - .005) - .005)) - .001

        def ink(v):
            x, y, z = v.T
            up = z > .028
            line = (np.abs(((y + .3) / .017) % 1 - .5) < .20) & (np.abs(np.abs(x) - w * .52) < w * .33) & (np.abs(y) < d * .76) & (noise(v * V(90, 30, 0)) > -.35)
            c = mixc((z > .012) * 1.0, cover, PAPER)
            c = mixc((line & up) * .85, c, INK)
            c = mixc((up & (np.abs(x + w * .78) < w * .13) & (np.abs(y - d * .60) < d * .20)) * 1.0, c, (.42, .050, .025, 1))
            if pic is not None:
                r = np.hypot(x - w * .52, y - d * .1)
                here = up & (np.abs(x - w * .52) < w * .36) & (np.abs(y - d * .1) < d * .52)
                c = mixc(here * 1.0, c, (.60, .47, .26, 1))
                c = mixc((here & (np.abs(np.sin(r * 130)) > .82) | here & (np.abs(np.sin(3 * np.arctan2(y - d * .1, x - w * .52))) < .10)) * .9, c, pic)
            return mixc((up & (np.abs(x - .012 - .1 * y) < .0045)) * 1.0, c, (.36, .020, .020, 1))
        sculpt(book, (-w - .02, -d - .02, -.01), (w + .02, d + .02, .08), 'paper', ink, tris, .0046)


def shut_book(p, w, d, h, turn, col, tris=0):
    with at(p, rot('z', turn)):
        def f(q):
            x, y, z = q.T
            page = np.maximum(np.maximum(np.abs(x - .004) - w / 2 + .008, np.abs(y) - d / 2 + .008), np.abs(z - h / 2) - h / 2 + .006)
            cover = np.maximum(np.maximum(np.abs(x) - w / 2, np.abs(y) - d / 2), np.minimum(np.abs(np.abs(z - h / 2) - h / 2 + .004) - .004, np.maximum(x + w / 2 - .010, np.abs(z - h / 2) - h / 2)))
            return np.minimum(page + .0006 * np.sin(z * 1100), cover) - .001
        gold = lambda v: mixc(((v[:, 2] > .009) & (v[:, 2] < h - .009) & (v[:, 0] > -w / 2 + .011)) * 1.0, mixc(((np.abs(np.maximum(np.abs(v[:, 0]) - w / 2, np.abs(v[:, 1]) - d / 2) + .020) < .003) | (np.abs(np.hypot(v[:, 0], v[:, 1]) - .025) < .004)) * (v[:, 2] > h - .01) * 1.0, col, (.42, .25, .065, 1)), PAPER)
        with dense():
            sculpt(f, (-w / 2 - .012, -d / 2 - .012, -.01), (w / 2 + .012, d / 2 + .012, h + .012), 'gown', gold, 0, .0045)
        box((-w / 2, -d / 2, 0), (w / 2, d / 2, h), 'u')


def scroll(p, turn, L=.24, r=.020, seal=True, sides=6):
    """A roll of parchment, tied with a red band."""
    with at(p, rot('z', turn) @ rot('y', 90)):
        turned_([(0, -L / 2 + .006), (r * .55, -L / 2 + .004), (r, -L / 2), (r * 1.02, 0), (r, L / 2), (r * .55, L / 2 - .004), (0, L / 2 - .006)], 'paper', PAPER, sides, dense=.0035, center=(-r, 0), lo_rows=[0, 2, 4, 6], wave=lambda a, z, *s: .0022 * np.sin(a * 2 + 1))
        if seal:
            with dense():
                turned_([(r, -.010), (r + .003, -.009), (r + .003, .009), (r, .010)], 'gown', RED, 10, dense=.003, center=(-r, 0))


def sheet(p, w, d, turn, tone=PAPER, draw=None, lift=.006, lows=True):
    """A loose leaf with writing on it, one corner curled."""
    with at(p, rot('z', turn)):
        n, m = int(w / .0042), int(d / .0042)
        X, Y = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-d / 2, d / 2, m), indexing='ij')
        x, y = X.ravel(), Y.ravel()
        z = .003 + lift * noise(np.stack([x * 9, y * 9, 0 * x + rnd(9)], 1)) * 0 + .030 * np.clip((x / w + y / d) - .62, 0, 1) ** 1.4
        v = np.stack([x, y, z], 1)
        line = (np.abs(((y + .3) / .016) % 1 - .5) < .20) & (np.abs(x) < w * .38) & (np.abs(y) < d * .40) & (noise(np.stack([x * 90, y * 30, 0 * x + rnd(30)], 1)) > -.35)
        c = np.tile(np.array(tone, float), (len(v), 1)) if draw is None else draw(v)
        if draw is None:
            c = mixc(line * .8, tone, INK)
        face('paper', v, grid(n, m), (0, 0, 1), c)
        if lows:
            low(np.array([(-w / 2, -d / 2, .004), (w / 2, -d / 2, .004), (w / 2, d / 2, .012), (-w / 2, d / 2, .004)]), [[0, 1, 2, 3]])


def quill(p, way, L=.22, col=(.62, .58, .50, 1), wide=.042, tip=None, lows=True):
    """A goose feather, cut for writing."""
    d = unit(V(*way))
    a = unit(np.cross(d, V(.2, -1, .1))) if abs(d[2]) > .1 else unit(np.cross((0, 0, 1.), d))  # (one that lies curls up, not into the board)
    q = V(*p)
    B(q, q + d * L * .45, .006, .005, kind='bone', make_low=False)
    n, m = 60, 24
    t, w = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(-1, 1, m), n)
    half = wide / 2 * np.sin(np.pi * np.clip(t * .90 + .10, 0, 1)) ** .7 * (1 - .10 * (np.sin(t * 60 + np.sign(w)) > .93))
    b = unit(np.cross(d, a))
    path = lambda t: q + d * (L * (.22 + .78 * t))[:, None] + b * (.10 * L * t ** 2)[:, None]
    v = path(t) + a * (w * half)[:, None] + b * (.006 * np.abs(w) + .0010 * np.sin(t * 160 + np.abs(w) * 9))[:, None]
    f = grid(n, m)
    c = mixc(np.exp(-(w / .10) ** 2), mixc(soft(t, .5, 1.0) * (.5 if tip is None else .9), col, tuple(np.array(col[:3]) * .35) + (1,) if tip is None else tip), (.66, .60, .46, 1))
    face('gown', v, f, b, c), face('gown', v - b * .002, f, -b, c)
    k = np.linspace(0, 1, 4)
    h = wide / 2 * np.array([.35, 1, .9, .12])
    lv = np.concatenate([path(k) - a * h[:, None], path(k) + a * h[:, None]])
    g = [[i, i + 1, i + 5, i + 4] for i in range(3)]
    if lows:
        low(lv, g), low(lv, [e[::-1] for e in g])


def inkwell(x, y, z, col=(.10, .14, .20, 1)):
    turned_([(.026, z), (.034, z + .006), (.036, z + .026), (.022, z + .042), (.024, z + .050), (.016, z + .050), (.014, z + .044), (0, z + .042)], 'glaze', col, 7, center=(x, y), dense=.003, lo_rows=[1, 2, 3, 4, 7])


def flask(p, r, h, col, neck=.35):
    """A round bottle, what is in it, a glint on its shoulder."""
    with at(p):
        turned_([(r * .4, 0), (r * .85, r * .35), (r, r * .9), (r * .8, r * 1.5), (r * neck, r * 2.0), (r * neck * .9, h * .93), (r * neck * 1.4, h), (r * neck * .9, h), (0, h * .96)], 'glass_', col, 7, dense=.004, lo_rows=[0, 2, 3, 4, 6, 8])


def crystal(p, way, L, r, col=(.10, .30, .85, 1), tip=(.62, .84, 1.0, 1), sides=6):
    """A grown crystal: six faces, a slanted point."""
    d = unit(V(*way))
    a = unit(np.cross(d, V(.31, .9, .2)))
    b = np.cross(d, a)
    q = V(*p)
    ang = np.arange(sides) * TAU / sides + rnd(1.0)
    k = [(0, .72), (.12, 1.0), (.68, .90)]
    rows = [q + d * L * h + (a * math.cos(t) + b * math.sin(t)) * r * s * (1 + (.16 if i % 2 else -.05)) for h, s in k for i, t in enumerate(ang)]
    v = np.array(rows + [q + d * L + a * r * .22])
    f = grid(3, sides, wrap_v=True) + [[2 * sides + i, 2 * sides + (i + 1) % sides, 3 * sides] for i in range(sides)]
    low(v, f)
    V_, F_, C_, n = [], [], [], 0  # the same, finer, its colour deepening to the root
    for g in f:
        c = v[g] if len(g) == 4 else v[[g[0], g[1], g[2], g[2]]]
        m = 14
        s, t = np.repeat(np.linspace(0, 1, m), m), np.tile(np.linspace(0, 1, m), m)
        w = (c[0] * ((1 - s) * (1 - t))[:, None] + c[1] * (s * (1 - t))[:, None] + c[2] * (s * t)[:, None] + c[3] * ((1 - s) * t)[:, None])
        e = np.minimum(np.minimum(s, 1 - s), np.minimum(t, 1 - t))
        h = np.clip((w - q) @ d / L, 0, 1)
        col_ = mixc(np.clip(h ** 1.3 + .25 * noise(w * 60) + rnd(.12), 0, 1), col, tip)
        C_.append(mixc(np.clip(1 - e / .05, 0, 1) * .6, col_, (.92, .97, 1, 1)))
        V_.append(w), F_.extend([[n + i for i in x[::-1]] for x in grid(m, m)])
        n += m * m
    put('glaze', np.concatenate(V_), F_, np.concatenate(V_), np.concatenate(C_), False)


def drawer(x0, x1, z0, z1, y, kind='oak', pull=True):
    with dense():
        home.panel(x0, x1, z0, z1, y, kind, rail=.026)
        if pull:
            c = V((x0 + x1) / 2, y - .020, (z0 + z1) / 2)
            t = np.linspace(math.pi, TAU, 9)
            sweep(np.stack([c[0] + .030 * np.cos(t), c[1] - .010 - .004 * np.sin(t) * -1, c[2] + .006 + .020 * np.sin(t)], 1), .0045, 'brass', dense=7, par=BRASS)
            for s in (-1, 1):
                nail(c + V(.030 * s, .004, .006), (0, -1, 0), .008, 'brass_nail')


def trestle(w, d, h, r=.085, kind='oak', shelf=None, rail=True, turned=False, x_in=.09, y_in=.075, apron=.11, n=3):
    """Legs, aprons, a board near the floor."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - x_in), sy * (d / 2 - y_in)
            if turned:
                P((x, y, h * .74), (x, y, h), r, r, kind=kind, plain=True), P((x, y, 0), (x, y, .11), r * 1.05, r * 1.05, kind=kind, plain=True)
                turned_([(r * .30, .11), (r * .46, .13), (r * .30, .16), (r * .56, .26), (r * .50, .40), (r * .28, h * .66), (r * .46, h * .70), (r * .40, h * .74)], kind, (rnd(.2), .05, 0, .6), 7, dense=.005, center=(x, y), lo_rows=[0, 3, 5, 6, 7])
            else:
                P((x, y, 0), (x, y, h), r, r, kind=kind, plain=True)
    if rail:
        for s in (-1, 1):
            B((-w / 2 + x_in, s * (d / 2 - y_in + .010), h - apron / 2), (w / 2 - x_in, s * (d / 2 - y_in + .010), h - apron / 2), apron, .030, kind=kind)
            B((s * (w / 2 - x_in + .010), -d / 2 + y_in, h - apron / 2), (s * (w / 2 - x_in + .010), d / 2 - y_in, h - apron / 2), apron, .030, up=(s, 0, 0), kind=kind)
    if shelf:
        top_(w - 2 * x_in + .03, d - 2 * y_in + .03, shelf, n, kind, .034, wear=.7, r=.004)


def crate(p, w, d, h, turn=0, kind='pole', full=None):
    with at(p, rot('z', turn)):
        with dense():
            for s in (-1, 1):
                for i in range(2):
                    z = h * (i + .5) / 2
                    P((-w / 2, s * (d / 2 - .008), z), (w / 2, s * (d / 2 - .008), z), h / 2 - .004, .016, up=(0, s, 0), kind=kind, tone=rnd(.3)), P((s * (w / 2 - .008), -d / 2 + .01, z), (s * (w / 2 - .008), d / 2 - .01, z), h / 2 - .004, .016, up=(s, 0, 0), kind=kind, tone=rnd(.3))
        box((-w / 2, -d / 2, 0), (w / 2, d / 2, h), 'tu')
        quad((-w / 2, -d / 2, h - .02), (w / 2, -d / 2, h - .02), (w / 2, d / 2, h - .02), (-w / 2, d / 2, h - .02))
        if full:
            full(w, d, h - .02)


def yarn(p, r, col, tris=36, k=0):
    """A ball of wool."""
    o = V(*p)
    wind = lambda q: np.sin((q - o) @ (rot('z', k * 50) @ rot('x', 35 + 40 * np.sin(k))) @ V(0, 0, 1) * 330) * .0018
    two = lambda q: np.sin((q - o) @ (rot('z', k * 80 + 60) @ rot('x', 80)) @ V(0, 0, 1) * 330) * .0018
    sculpt(lambda q: np.linalg.norm(q - o, axis=1) - r - np.where(noise((q - o) * 9 + k) > 0, wind(q), two(q)), o - r * 1.2, o + r * 1.2, 'gown', lambda v: mixc(soft(noise(v * 60), -.4, .5), tuple(np.array(col[:3]) * .7) + (1,), col), tris, max(.0035, r / 16))


def skein(p, col, L=.30, w=.045, tris=22):
    """A hank of dyed wool on a peg."""
    o = V(*p)

    def f(q):
        x, y, z = (q - o).T
        r = np.hypot(x, y * 1.5)
        body = pill(q, o - V(0, 0, .02), o - V(0, 0, L), w * .55, w)
        waist = np.maximum(r - w * .55, np.abs(z + .055) - .010)
        return np.minimum(body + .0045 * np.sin(np.arctan2(y, x) * 11 + z * 30), waist)
    sculpt(f, o - V(w * 1.6, w * 1.6, L + w * 1.5), o + V(w * 1.6, w * 1.6, .04), 'gown', lambda v: mixc(soft(noise(v * V(60, 60, 12)), -.4, .5), tuple(np.array(col[:3]) * .6) + (1,), col), tris, .0055)


# ---- cloth --------------------------------------------------------------------------------------------------------------------------------------
def weave(v, w, z0, z1):
    """The pattern of the cloth on the loom: diamonds in rows between two borders."""
    x, z = v[:, 0] / w, (v[:, 2] - z0) / (z1 - z0)
    q = np.abs(((x * 2.5) % 1) - .5) + np.abs(((z * 2.0) % 1) - .5) * 1.0
    c = mixc((q < .36) * 1.0, RED, OCHRE)
    c = mixc((q < .25) * 1.0, c, BLUE)
    c = mixc((q < .11) * 1.0, c, CREAM)
    c = mixc((np.abs(q - .46) < .035) * 1.0, c, CREAM)
    side = np.abs(x)
    c = mixc((side > .86) * 1.0, c, BLUE)
    c = mixc(((side > .86) & (np.abs(((z * 11) % 1) - .5) < .25)) * 1.0, c, OCHRE)
    c = mixc((np.abs(side - .855) < .014) * 1.0, c, CREAM)
    return c


def loom():
    """A tapestry loom: two carved posts on long feet, a crest between them, the warp wound on its beam, half a red cloth of diamonds woven, skeins of dyed wool on pegs, two baskets of balls."""
    X = .80
    for s in (-1, 1):
        P((s * X, 0, .06), (s * X, 0, 1.50), .115, .100, kind='dark', segs=1)
        P((s * X, -.50, .055), (s * X, .50, .055), .130, .110, up=(0, 0, 1), kind='dark', segs=2, shape=lambda t: .72 + .30 * np.sin(math.pi * t))
        for k in (-1, 1):  # a curled brace
            B((s * X, k * .36, .10), (s * X, k * .045, .46), .075, .060, up=(1, 0, 0), kind='dark', curve=lambda t, k=k: np.stack([0 * t, -k * .035 * np.sin(math.pi * t), 0 * t], 1))
        with dense():  # carved: a twist of leaves up the front
            for i in range(9):
                z = .28 + i * .125
                with at((s * X, -.054, z)):
                    for k in (-1, 1):
                        sculpt(lambda q: ell(q, (k * .018, 0, 0), (.022, .008, .042), rot('y', k * 28)), (-.05, -.015, -.06), (.05, .015, .06), 'gilt', (.30, .155, .045, 1), 0, .0045)
        turned_([(.052, 1.50), (.068, 1.512), (.040, 1.530), (.052, 1.560), (.030, 1.590), (0, 1.60)], 'dark', (0, .05, 0, .6), 8, center=(s * X, 0), dense=.004, lo_rows=[0, 1, 2, 3, 5])

    def crest(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        up = 1.465 + .060 * np.cos(np.clip(x / .74, 0, 1) * math.pi * 1.5) ** 2 + .030 * np.exp(-(x / .10) ** 2)
        d = np.maximum(np.maximum(z - up, 1.375 - z), np.maximum(x - .76, np.abs(y) - .030))
        vine = np.abs(z - 1.425 - .022 * np.sin(x * 30)) - .008
        return np.maximum(d, -np.maximum(vine, .022 - np.abs(y))) - .003
    sculpt(crest, (-.80, -.05, 1.35), (.80, .05, 1.58), 'dark', (.1, .05, 0, .6), 70, .0070)
    turned = lambda z, r, kind, par, y=0.0, x=.755, n=9: _roll(x, y, z, r, kind, par, n)
    turned(1.27, .052, 'pole', (0, .05, 0, .6)), turned(.34, .060, 'gown', RED)
    with dense():
        for x in np.linspace(-.60, .60, 120):  # the warp round its beam
            with at((x, 0, 1.27), rot('y', 90)):
                turned_([(.053, -.0045), (.058, 0), (.053, .0045)], 'linen', (rnd(.3), .1, 0, .5), 8, dense=.006)
    W, z0, z1, zt = .60, .36, .84, 1.27
    n, m = 300, 118
    A_, Z = np.meshgrid(np.linspace(-W, W, n), np.linspace(z0, z1, m), indexing='ij')
    v = np.stack([A_.ravel(), -.055 - .010 * np.sin(A_.ravel() * 5), Z.ravel()], 1)
    v[:, 1] += .0018 * np.sin(v[:, 2] * 700) + .0012 * np.sin(v[:, 0] * 520)
    face('gown', v, grid(n, m), (0, -1, 0), mixc(soft(noise(v * 40), -.2, .8) * .4, weave(v, W, z0, z1), (.05, .02, .02, 1)))
    n, m = 720, 50
    A_, Z = np.meshgrid(np.linspace(-W, W, n), np.linspace(z1, zt, m), indexing='ij')
    a, z = A_.ravel(), Z.ravel()
    th = np.sin(a * TAU / .0125)
    v = np.stack([a, -.055 + .006 * (th < -.2) * 1.0 - .004 * th, z], 1)
    face('gown', v, grid(n, m), (0, -1, 0), mixc(soft(th, -.75, .35), (.11, .075, .045, 1), (.60, .52, .37, 1)))
    quad((-W, -.062, z0), (W, -.062, z0), (W, -.062, z1), (-W, -.062, z1)), quad((-W, -.060, z1), (W, -.060, z1), (W, -.060, zt), (-W, -.060, zt)), quad((W, -.05, z0), (-W, -.05, z0), (-W, -.05, zt), (W, -.05, zt))
    v2 = v * V(1, 0, 1) - V(0, .046, 0)
    face('gown', v2, grid(n, m), (0, 1, 0), mixc(soft(th, -.75, .35), (.11, .075, .045, 1), (.50, .43, .30, 1)))
    B((-.74, -.095, 1.05), (.74, -.095, 1.05), .040, .034, kind='pole', r=.014), B((-.70, -.092, .885), (.70, -.092, .885), .050, .022, kind='pole')  # heddle and beater
    with dense():
        for x in np.linspace(-.58, .58, 60):
            rod([(x, -.095, 1.05), (x, -.062, 1.045), (x, -.060, 1.00)], .0022, 'twine', dense=5)
    for x, y, a, c in ((-.18, -.13, 6, BLUE), (.26, -.125, -5, OCHRE)):  # shuttles
        with at((x, y, .915), rot('z', a)):
            sculpt(lambda q: cut(ell(q, (0, 0, 0), (.105, .022, .017)), block(q, (0, 0, .014), (.055, .011, .016), .004), .003), (-.12, -.03, -.025), (.12, .03, .025), 'maple', (rnd(.2), .05, 0, .6), 22, .0040)
            with dense():
                sculpt(lambda q: ell(q, (0, 0, .004), (.050, .010, .010)), (-.06, -.02, -.02), (.06, .02, .02), 'gown', c, 0, .0035)
    for s, cs in ((-1, (OCHRE, RED, GREEN)), (1, (BLUE, PLUM, OCHRE))):
        for i, c in enumerate(cs):
            y = -.075 if i == 1 else (-.0 if i == 0 else .0)
            x = s * (X + .062) if i != 1 else s * X
            z = 1.36 - i * .10 if i != 2 else 1.02
            B((x, y, z + .015), (x + (s * .075 if i != 1 else 0), y - (.075 if i == 1 else 0), z + .030), .018, .018, up=(0, 0, 1), kind='pole', make_low=False)
            skein((x + (s * .050 if i != 1 else 0), y - (.050 if i == 1 else 0), z), c, .30 - .02 * i, .044)
    for x, y, r, cs in ((-.88, -.44, .175, (RED, OCHRE, CREAM, BLUE)), (.86, -.43, .185, (PLUM, GREEN, OCHRE, RED))):
        home.basket((x, y), 0, r, .20)
        for i, c in enumerate(cs):
            a = i * TAU / 3
            yarn((x + (r * .48 * math.cos(a) if i < 3 else 0), y + (r * .48 * math.sin(a) if i < 3 else 0), .185 if i < 3 else .265), r * .46, c, 30, i)


def _roll(x, y, z, r, kind, par, n=9):
    with at((0, y, z), rot('y', 90)):
        turned_([(0, -x), (r * .45, -x), (r * .45, -x + .10), (r, -x + .11), (r, x - .11), (r * .45, x - .10), (r * .45, x), (0, x)], kind, par, n, dense=.006, lo_rows=[2, 3, 4, 5])


def spinning():
    """A flax wheel: a sloping bench on three turned legs, the great wheel with twelve turned spokes, its band to the flyer, wool on the distaff, a treadle, a basket of fleece."""
    tilt = lambda x: .47 + (.10 * -x)
    P((-.52, 0, tilt(-.52)), (.50, 0, tilt(.50)), .19, .050, up=(0, 0, 1), kind='dark', wear=.9, segs=2, shape=lambda t: .86 + .16 * np.cos(t * TAU * 1.0) ** 2)
    k = dict(dense=.0045, lo_rows=[0, 2, 4, 5, 7])
    leg = lambda L: [(.014, 0), (.022, .02), (.016, .05), (.024, L * .30), (.028, L * .45), (.017, L * .62), (.026, L * .70), (.019, L)]
    for p, q in (((-.46, .0, tilt(-.4)), (-.52, .0, 0)), ((.34, -.06, tilt(.3)), (.46, -.27, 0)), ((.34, .06, tilt(.3)), (.46, .27, 0))):
        p, q = V(*p), V(*q)
        L = float(np.linalg.norm(p - q))
        d = (p - q) / L
        a = unit(np.cross((0, 1., .01), d))
        with at(q, np.stack([a, np.cross(d, a), d], 1)):
            turned_(leg(L), 'dark', (rnd(.2), .05, 0, .6), 6, **k)
    c, R = V(.235, 0, .80), .315
    with at(c, rot('x', 90)):  # the wheel, its axle along y
        turned_([(R - .062, -.028), (R - .012, -.033), (R, -.020), (R - .008, 0), (R, .020), (R - .012, .033), (R - .062, .028), (R - .066, 0), (R - .062, -.028)], 'dark', (.1, .05, 0, .7), 20, dense=.0055, lo_rows=[0, 2, 5, 6, 8], wave=lambda a, z, *s: -.0025 * (np.abs(((a / TAU * 4) % 1) - .5) > .492) if np.size(a) > 1 else np.zeros(np.size(a)))
        turned_([(0, -.055), (.018, -.054), (.030, -.040), (.044, -.020), (.044, .020), (.030, .040), (.018, .054), (0, .055)], 'dark', (.2, .05, 0, .7), 8, dense=.004, lo_rows=[0, 2, 3, 4, 5, 7])
        for i in range(12):
            a = i * TAU / 12
            d = V(math.cos(a), math.sin(a), 0)
            with at(d * .040, np.stack([V(0, 0, 1), np.cross(d, V(0, 0, 1)), d], 1)):
                turned_([(.008, 0), (.013, .03), (.008, .05), (.014, .11), (.009, .16), (.013, .18), (.008, .225)], 'dark', (rnd(.3), .05, 0, .6), 3, dense=.0045, lo_rows=[0, 3, 6])
    for s in (-1, 1):  # its uprights
        B((.235, s * .078, tilt(.23)), (.235, s * .068, .865), .042, .034, up=(0, s, 0), kind='dark', shape=lambda t: 1 - .22 * np.sin(math.pi * t))
        B((.40, s * .075, tilt(.4)), (.26, s * .072, .66), .024, .022, up=(0, s, 0), kind='dark')
    rod([(.235, -.105, .80), (.235, .105, .80)], .011, sides=4)
    rod([(.235, -.100, .80), (.285, -.112, .775), (.29, -.120, .755)], .008, sides=3)
    # the mother-of-all: a cross bar, two maidens, the flyer with its bobbin
    mx, mz = -.33, .80
    turned_([(.020, tilt(mx)), (.028, tilt(mx) + .03), (.017, tilt(mx) + .07), (.024, mz - .10), (.018, mz - .06)], 'dark', (.1, .05, 0, .6), 6, dense=.004, center=(mx, 0), lo_rows=[0, 1, 2, 4])
    with at((mx, 0, mz - .055), rot('x', 90)):
        turned_([(.012, -.155), (.024, -.13), (.018, -.09), (.026, 0), (.018, .09), (.024, .13), (.012, .155)], 'dark', (.1, .05, 0, .6), 6, dense=.004, lo_rows=[0, 1, 3, 5, 6])
    for s in (-1, 1):
        turned_([(.012, mz - .05), (.020, mz - .03), (.012, mz + .0), (.018, mz + .06), (.010, mz + .085), (0, mz + .10)], 'dark', (.1, .05, 0, .6), 5, dense=.004, center=(mx, s * .125), lo_rows=[0, 1, 3, 5])
    with at((mx, 0, mz + .030), rot('x', 90)):
        turned_([(.012, -.115), (.034, -.095), (.036, -.088), (.016, -.082), (.030, -.05), (.036, 0), (.030, .05), (.016, .070), (.036, .076), (.034, .085), (.010, .11)], 'gown', (.58, .47, .30, 1), 7, dense=.0035, wave=lambda a, z, *s: .0016 * np.sin(z * 900 + a) * (np.abs(z) < .06), lo_rows=[0, 1, 4, 6, 8, 10])
    for s in (-1, 1):
        rod([(mx, -.10, mz + .030), (mx + s * .050, -.085, mz + .03 + s * .012), (mx + s * .055, .06, mz + .03 + s * .012)], .0065, 'dark', sides=3)
    with dense():
        for s in (-1, 1):  # the band
            a = math.radians(90 + 8 * s)
            rod([c + V(math.cos(a) * R, -.004 * s, s * math.sin(a) * R * .99), V(mx + .01, .080, mz + .03 + s * .034)], .0040, 'twine')
    for s in (-1, 1):
        a = V(.235, 0, .80 + s * R * .985)
        b = V(mx, .080, mz + .03 + s * .034)
        rod([a, b], .0040, 'twine', sides=3, make_high=True)
    # the distaff and its cloud of wool
    x = -.47
    turned_([(.015, tilt(x)), (.020, .60), (.012, .66), (.012, 1.24), (.018, 1.25), (0, 1.27)], 'dark', (.1, .05, 0, .6), 5, dense=.0045, center=(x, .03), lo_rows=[0, 2, 3, 5])
    sculpt(lambda q: ell(q, (x, .03, 1.045), (.072, .068, .165)) + .012 * noise(q * V(20, 20, 9)) + .006 * noise(q * V(60, 60, 20)) - .010 * np.exp(-((np.abs(q[:, 2] - 1.04 - .4 * (q[:, 0] - x)) - .055) / .008) ** 2) * -1, (x - .10, -.07, .86), (x + .10, .13, 1.23), 'gown',
           lambda v: mixc((np.abs(np.abs(v[:, 2] - 1.04 - .4 * (v[:, 0] - x)) - .055) < .008) * 1.0, mixc(soft(noise(v * V(50, 50, 14)), -.5, .5), (.46, .39, .28, 1), (.74, .67, .53, 1)), (.36, .035, .035, 1)), 60, .0055)
    rod([(x + .04, .0, .93), (-.41, -.05, .87), (mx, -.105, mz + .03)], .0035, 'twine', sides=3)
    B((-.34, 0, .055), (.40, 0, .055), .055, .030, up=(0, 0, 1), kind='dark')  # treadle and rod
    B((.02, -.17, .075), (.05, .13, .050), .17, .022, up=(0, 0, 1), kind='pole', wear=1.0)
    rod([(.10, .08, .07), (.20, .115, .45), (.285, .118, .76)], .007, 'pole_', sides=3)
    home.basket((-.12, .20), 0, .125, .15)
    sculpt(lambda q: ell(q, (-.12, .20, .145), (.110, .110, .060)) + .012 * noise(q * 22) + .005 * noise(q * 70), (-.26, .06, .08), (.02, .34, .23), 'gown', lambda v: mixc(soft(noise(v * 45), -.5, .5), (.44, .37, .27, 1), (.72, .65, .52, 1)), 26, .0055)


HIDE = [(-.10, 1.50), (-.17, 1.38), (-.44, 1.44), (-.51, 1.31), (-.37, 1.13), (-.35, .86), (-.39, .62), (-.53, .46), (-.44, .34), (-.21, .42), (-.07, .32), (.02, .22), (.09, .33), (.20, .41), (.44, .34), (.52, .46), (.38, .63), (.36, .88), (.38, 1.13), (.52, 1.28), (.44, 1.42), (.17, 1.38), (.09, 1.51)]


def tanning_rack():
    """A deer's hide laced into a frame of poles, scraped pale in the middle, its hair left at the rim; a tub of oak bark, a stack of finished leather, the curved knife."""
    lean = lambda z: -.10 - .16 * z
    Q = lambda u, z, d=0.0: V(u, -(lean(z) + d + .30), z)  # d: towards the one who works
    for s in (-1, 1):
        stick(Q(s * .69, 0), Q(s * .66, 1.76), .044, 'pole', segs=1, chips=.2), stick(V(s * .61, .42, 0), Q(s * .61, 1.44, -.05), .034, 'pole')
    for z in (.15, 1.65):
        stick(Q(-.76, z, .05), Q(.76, z, .05), .038, 'pole')
    with dense():
        for s in (-1, 1):
            for z in (.15, 1.65):
                for k in range(5):
                    a = np.linspace(0, TAU, 14)
                    o = Q(s * .675, z + (k - 2) * .013, .022)
                    e = V(math.cos(.7), 0, math.sin(.7) * (1 if k % 2 else -1))
                    f = np.cross(e, V(0, 1, 0))
                    sweep(np.stack([o + e * (k - 2) * .007 + f * .062 * math.cos(t) + V(0, .072 * math.sin(t), 0) for t in a]), .0085, 'rope', strands=3, twist=60)
    h = np.array(HIDE)
    inside = lambda u, z: _poly(np.stack([u, z], 1), h)
    n, m = 190, 230
    U, Z = np.meshgrid(np.linspace(-.56, .56, n), np.linspace(.19, 1.54, m), indexing='ij')
    u, z = U.ravel(), Z.ravel()
    ragged = .012 * noise(np.stack([u * 30, z * 30, 0 * u], 1)) + .02 * noise(np.stack([u * 9, z * 9, 0 * u + 4], 1))
    d = inside(u, z) + ragged
    bul = .050 * np.clip(1 - (u / .5) ** 2, 0, 1) * np.clip(1 - ((z - .88) / .7) ** 2, 0, 1)
    pull = .010 * np.sin(np.arctan2(z - .88, u) * 11) * np.clip(1 + d / .16, 0, 1)
    v = np.stack([Q(a, b, .045 + c + e) for a, b, c, e in zip(u, z, bul, pull)]) + V(0, -1, 0) * (.003 * noise(np.stack([u * 26, z * 26, 0 * u], 1)))[:, None]
    f = [q for q in grid(n, m) if d[q].max() < 0]
    rim = soft(d + .05 * noise(np.stack([u * 14, z * 14, 0 * u + 9], 1)), -.115, -.020)
    spine = np.exp(-(u / .035) ** 2) * (.5 + .5 * noise(np.stack([u * 0, z * 9, 0 * u], 1)))
    vein = np.abs(noise(np.stack([u * 7, z * 7, 0 * u + 20], 1)))
    col = mixc(soft(noise(np.stack([u * 5, z * 5, 0 * u + 2], 1)), -.4, .5), (.40, .215, .105, 1), (.60, .385, .215, 1))
    col = mixc(np.clip(1 - vein / .025, 0, 1) * .35, col, (.36, .11, .06, 1))
    col = mixc(spine * .5, col, (.30, .13, .06, 1))
    col = mixc(rim, col, (.095, .042, .018, 1))
    N = V(0, -1, -.16)
    f = f if (normals(v, f) @ N).mean() > 0 else [q[::-1] for q in f]
    put('hidey', v, f, v, col), put('hidey', v + V(0, .012, 0), [q[::-1] for q in f], v, mixc(rim * .3 + .3, col, (.12, .055, .024, 1)))
    k = len(h)
    lows = np.array([Q(a, b, .045 + .050 * max(0, 1 - (a / .5) ** 2) * max(0, 1 - ((b - .88) / .7) ** 2)) for a, b in h * V(1.012, 1.0)[None][:, :2]])
    mid = [(-.17, 1.18), (-.20, .88), (-.19, .60), (0, .48), (.19, .60), (.20, .88), (.17, 1.18), (0, 1.30)]
    c2 = np.array([Q(a, b, .045 + .050 * max(0, 1 - (a / .5) ** 2) * max(0, 1 - ((b - .88) / .7) ** 2)) for a, b in mid] + [Q(0, .88, .095)])
    fs = _fan(h, np.array(mid + [(0, .88)]))
    vv = np.concatenate([lows, c2])
    low(vv, fs, True), low(vv + V(0, .012, 0), [q[::-1] for q in fs], True)
    for i in list(range(0, k, 2)):  # laced to the poles
        a, b = h[i] * V(.95, 1.0)[:2]
        e = (math.copysign(.67, a), b + .05 * (1 if b > .9 else -1)) if abs(a) > .3 else (a * 1.6, 1.65 if b > .9 else .15)
        rod([Q(a, b, .055), Q(*e, .070)], .0075, 'twine', sides=3)
    c = (.42, -.40)
    home.cask_up(c, 0, .175, .26, 'pole', 11)
    st.heap((c[0], c[1], .20), .150, .050, 'bark', 70, .026, sides=8)
    P((c[0] + .02, c[1], .22), (c[0] + .11, c[1] + .06, .62), .030, .030, up=(0, -1, 0), kind='pole', r=.013, plain=True)
    for i in range(6):  # tanned and folded
        with at((-.40, -.36, .012 + i * .021), rot('z', rnd(9))):
            B((-.15, 0, 0), (.15, 0, 0), .24 - .01 * (i % 2), .019, up=(0, 0, 1), kind='hide_', tone=rnd(.6), chips=0, split=0, r=.008, make_low=False)
    box((-.555, -.485, 0), (-.245, -.235, .128), 'u')
    t = np.linspace(-1, 1, 11)
    with at((-.39, -.37, .135), rot('z', 24)):
        rod(np.stack([.115 * t, -.040 * t ** 2, 0 * t + .008], 1), .009, 'steel', sides=4, flat=.35, low_every=2)
        for s in (-1, 1):
            B((s * .115, -.040, .010), (s * .165, -.085, .012), .024, .022, up=(0, 0, 1), kind='pole', r=.009, make_low=False)


def _poly(p, h):
    """How far inside (below 0) a point of the plane lies from an outline."""
    d, wn = np.full(len(p), 9.0), np.zeros(len(p), bool)
    for a, b in zip(h, np.roll(h, -1, 0)):
        e = b - a
        t = np.clip((p - a) @ e / (e @ e), 0, 1)
        d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * e, axis=1))
        c = (a[1] > p[:, 1]) != (b[1] > p[:, 1])
        x = (b[0] - a[0]) * (p[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0]
        wn ^= c & (p[:, 0] < x)
    return np.where(wn, -d, d)


def _fan(h, mid):
    """Triangles between an outline and some points inside it (the last is the middle), facing the viewer."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    pts = [Vector(p) for p in np.concatenate([h, mid])]
    k = len(h)
    v, _, f, *_ = delaunay_2d_cdt(pts, [(i, (i + 1) % k) for i in range(k)], [], 1, 1e-6)
    assert len(v) == len(pts)
    out = []
    for q in f:
        a, b, c = [pts[i] for i in q[:3]]
        out.append(list(q) if (b - a).cross(c - a) > 0 else list(q)[::-1])
    return out


def cutting_table():
    """The tailor's table: blue wool unrolled from its bolt and hanging over the front in folds, the pattern chalked on it, shears, a pincushion, reels, a tape, bolts and a basket of scraps on the board below."""
    w, d, h = 1.84, .82, .86
    trestle(w, d, h - .05, .085, 'oak', shelf=.26, turned=True, apron=.10)
    top_(w, d, h, 4, 'oak', .050)
    x0, x1, yb, yf = -.62, .74, .36, -d / 2
    n, m = 270, 190
    A_, T = np.meshgrid(np.linspace(x0, x1, n), np.linspace(0, 1, m), indexing='ij')
    fold_ = lambda x: np.sin(x * 13 + .8) + .5 * np.sin(x * 29 + 2)

    def lie(x, t):
        L = (yb - yf) + .27 + .035 * np.sin(x * 7 + 1)
        s = t * L
        flat_ = yb - yf
        y = np.where(s < flat_, yb - s, yf - .034 - (.012 + .020 * np.clip((s - flat_) / .2, 0, 1)) * (1.2 + fold_(x) * np.clip((s - flat_) / .16, 0, 1)))
        z = np.where(s < flat_, h + .007 + .006 * np.clip(np.sin(x * 8 + s * 5), -.4, 1) * np.clip((flat_ - s) / .1, 0, 1), h + .004 - (s - flat_))
        return np.stack([x, y, z], 1)
    x, t = A_.ravel(), T.ravel()
    v = lie(x, t)
    f = grid(n, m)
    f = f if (normals(v, f)[:, 2]).mean() > 0 else [q[::-1] for q in f]
    blue, pale = (.030, .062, .155, 1), (.062, .115, .25, 1)
    wool = mixc(soft(noise(v * 30) + .4 * np.sin(x * 420) * np.sin(t * 640), -.6, .7), blue, pale)
    wool = mixc((np.abs(t - .962) < .010) * 1.0, wool, (.50, .34, .12, 1))
    wool = mixc((np.abs(t - .935) < .004) * 1.0, wool, (.50, .34, .12, 1))
    s = t * ((yb - yf) + .27)
    X_, Y_ = x - .10, yb - s + .02
    a = np.abs(X_)
    body = np.maximum(a - .165 - .08 * np.clip(-Y_ - .05, 0, 1) * 2, np.abs(Y_) - .27)
    arm = np.maximum(np.abs(Y_ - .175 + .40 * (a - .15)) - .070, np.maximum(a - .40, .10 - a))
    neck = .075 - np.hypot(X_, Y_ - .27)
    tunic = np.maximum(blend(body, arm, k=.05), neck)
    chalk = (np.abs(tunic) < .0055) * (noise(v * 70) > -.35)
    chalk = chalk + (np.abs(tunic + .022) < .003) * (np.sin((x + s) * 260) > .1)
    wool = mixc(np.clip(chalk, 0, 1) * .92, wool, (.80, .77, .70, 1))
    put('gown', v, f, v, wool), put('gown', v - V(0, -.006, .004), [q[::-1] for q in f], v, (.020, .040, .10, 1))
    xs, ts = np.linspace(x0, x1, 23), [0, .735, .775, 1.0]
    lv = np.concatenate([lie(xs, np.full(23, q)) for q in ts])
    low(lv, [q if normals(lv, grid(4, 23))[22 + 11] @ V(0, -.5, 1) > 0 else q[::-1] for q in grid(4, 23)], True)
    with at((-.735, 0, h + .082), rot('x', 90)):  # the bolt it comes from
        turned_([(0, -.42), (.022, -.42), (.022, -.375), (.030, -.374), (.078, -.372), (.081, 0), (.078, .372), (.030, .374), (.022, .375), (.022, .42), (0, .42)], 'gown', pale, 10, dense=.005, lo_rows=[1, 2, 4, 6, 8, 9], wave=lambda a, z, *q: .0025 * np.sin(a * 2 + z * 3) + .0012 * np.sin(z * 260))
    B((-.70, -.02, h + .010), (-.60, -.02, h + .008), .74, .006, up=(0, 0, 1), kind='sack', make_low=False) if False else None
    sheet((.52, .16, h + .012), .26, .34, 12, (.60, .50, .32, 1), draw=lambda v: mixc((np.abs(np.hypot((v[:, 0] + .10) * 1.0, v[:, 1] + .12) - .19) < .0035) * 1.0 + (np.abs(np.abs(v[:, 0]) - .10) < .002) * (np.sin(v[:, 1] * 300) > 0) * 1.0, (.62, .52, .33, 1), INK))
    with at((.50, -.22, h + .012), rot('z', -62)):
        for k in (-1, 1):
            B((0, .0, .006 + k * .003), (k * .022, .235, .006 + k * .003), .034, .006, up=(0, 0, 1), **{**STEEL, 'taper': .28})
            a = np.arange(13) * TAU / 12
            rod(np.concatenate([[(0, .02, .008), (-k * .020, -.05, .008)], np.stack([-k * .034 + .024 * np.cos(a + 1.2), -.098 + .040 * np.sin(a + 1.2), 0 * a + .008], 1)]), .0060, sides=3, low_every=3)
        nail((0, .012, .012), (0, 0, 1), .008, 'brass_nail')
    for i, c in enumerate((RED, OCHRE, GREEN, CREAM)):
        turned_([(.030, h), (.030, h + .010), (.017, h + .012), (.025, h + .034), (.017, h + .056), (.030, h + .058), (.030, h + .068), (0, h + .068)], 'gown', c, 6, center=(.835, -.27 + i * .085), dense=.003, wave=lambda a, z, *q: .001 * np.sin(z * 1500), lo_rows=[0, 3, 6, 7])
    with dense():
        turned_([(.032, h + .0), (.050, h + .022), (.044, h + .045), (0, h + .055)], 'gown', RED, 10, center=(.845, .12), dense=.0035, wave=lambda a, z, *q: -.004 * np.exp(-(np.sin(a * 3) / .16) ** 2))
    turned_([(.034, h), (.050, h + .024), (.030, h + .052), (0, h + .055)], 'gown', RED, 8, center=(.845, .12), dense=.004)
    shapes.HI['gown'].pop()
    with dense():
        for i in range(9):
            a = i * 2.4
            p = V(.845 + .026 * math.cos(a), .12 + .026 * math.sin(a), h + .042)
            rod([p, p + V(.012 * math.cos(a), .012 * math.sin(a), .035)], .0018, 'steel'), nail(p + V(.012 * math.cos(a), .012 * math.sin(a), .035), (0, 0, 1), .005, 'brass_nail')
    t = np.linspace(0, 1, 60)
    p = np.stack([-.50 + .62 * t, -.30 + .045 * np.sin(t * 9), h + .017 + .004 * np.sin(t * 30)], 1)
    T_, W_ = np.repeat(np.arange(60), 9), np.tile(np.linspace(-1, 1, 9), 60)
    v = p[T_] + V(0, 1, 0) * (W_ * .010)[:, None]
    put('gown', v, [q[::-1] for q in grid(60, 9)] if normals(v, grid(60, 9))[200][2] < 0 else grid(60, 9), v, mixc((np.abs((T_ / 60 * 24) % 1 - .5) > .42) * (W_ > 0) * 1.0, (.62, .46, .14, 1), INK))
    for i, c in enumerate((RED, OCHRE, GREEN, PLUM, CREAM)):
        x = -.62 + i * .175
        with at((x, .0, .262 + .072), rot('x', 90)):
            turned_([(0, -.29 - .02 * (i % 2)), (.030, -.29 - .02 * (i % 2)), (.068, -.285 - .02 * (i % 2)), (.070, 0), (.068, .28), (0, .285)], 'gown', c, 7, dense=.0055, lo_rows=[0, 2, 4, 5], wave=lambda a, z, *q: .003 * np.sin(a * 2 + 1) + .001 * np.sin(z * 260), center=(0, 0))
        with dense():
            for r in (.018, .034, .050):
                a = np.linspace(0, TAU, 24)
                sweep(np.stack([x + r * np.cos(a), 0 * a - .306, .334 + r * np.sin(a)], 1), .0022, 'soot')
    home.basket((.50, 0), .262, .15, .15)
    for i, c in enumerate((BLUE, OCHRE, RED, CREAM)):
        a = i * TAU / 4
        yarn((.50 + .062 * math.cos(a), .062 * math.sin(a), .415), .062, c, 18, i)


# ---- wood ---------------------------------------------------------------------------------------------------------------------------------------
def shavings(c, r, n, z=0.0, kind='pale_wood', size=.020):
    """Curls from the plane."""
    with dense():
        for i in range(n):
            a, q = i * 2.4 + rnd(.5), r * math.sqrt((i + .4) / n)
            o = V(c[0] + q * math.cos(a), c[1] + q * math.sin(a) * .8, z + size * .5)
            t = np.linspace(0, 1, 26)
            s = size * (1 + rnd(.5))
            w = rot('z', rnd(180))
            path = np.stack([s * (1 - .35 * t) * np.cos(t * 9), .030 * t - .015, s * .5 * (1 - .35 * t) * np.sin(t * 9)], 1) @ w.T + o
            n_ = np.repeat(path, 5, 0) + np.tile(np.linspace(-.007, .007, 5), 26)[:, None] * (w @ V(0, 1, 0))
            g = grid(26, 5)
            put(kind, n_, g, n_ * V(1, 8, 8) + rnd(20), (.4, 0, 0, .5)), put(kind, n_ + V(0, 0, -.0008), [q[::-1] for q in g], n_, (.1, 0, 0, .5))


def saw(p, m):
    with at(p, m):
        B((.0, 0, 0), (.40, 0, .0), .095, .005, up=(0, -1, 0), **{**STEEL, 'taper': .45})
        sculpt(lambda q: cut(ell(q, (-.050, 0, .0), (.062, .013, .062)), ell(q, (-.045, 0, 0), (.026, .03, .032)), .008), (-.13, -.02, -.08), (.03, .02, .08), 'maple', (.2, .05, 0, .6), 30, .0045)


def plane(p, turn, L=.24):
    with at(p, rot('z', turn)):
        B((-L / 2, 0, .030), (L / 2, 0, .030), .062, .060, up=(0, 0, 1), kind='maple')
        B((.015, 0, .040), (-.030, 0, .125), .044, .006, up=(1, 0, .5), **STEEL), B((-.004, 0, .050), (-.030, 0, .105), .040, .020, up=(1, 0, .5), kind='dark', make_low=False)
        sculpt(lambda q: blend(pill(q, (-L * .36, 0, .06), (-L * .40, 0, .12), .013), pill(q, (-L * .40, 0, .12), (-L * .30, 0, .135), .011), k=.01), (-.15, -.03, .04), (-.04, .03, .16), 'maple', (.1, .05, 0, .6), 18, .004)


def chisel(p, turn, L=.20):
    with at(p, rot('z', turn)):
        B((0, 0, .011), (0, L * .52, .011), .018, .005, up=(0, 0, 1), **STEEL), B((0, -L * .48, .013), (0, 0, .013), .024, .022, up=(0, 0, 1), kind='maple', r=.009, shape=lambda t: .9 + .25 * np.sin(t * math.pi))


def workbench():
    """A joiner's bench: a thick maple top with a tool well, a wooden vice with its screw, bench dogs, planes, chisels, a mallet, a try square and a chair leg half carved, saws on the end, planks and a shaving horse's worth of curls below."""
    w, d, h = 1.74, .70, .84
    k = 'bench'
    for sx in (-1, 1):
        for sy in (-1, 1):
            P((sx * (w / 2 - .15), sy * (d / 2 - .08), 0), (sx * (w / 2 - .15), sy * (d / 2 - .08), h - .08), .110, .105, kind='dark')
        B((sx * (w / 2 - .15), -d / 2 + .02, .055), (sx * (w / 2 - .15), d / 2 - .02, .055), .12, .10, up=(0, 0, 1), kind='dark')
        B((sx * (w / 2 - .15), -d / 2 + .06, .60), (sx * (w / 2 - .15), d / 2 - .06, .60), .10, .05, up=(1, 0, 0), kind='dark')
    for sy in (-1, 1):
        B((-w / 2 + .12, sy * (d / 2 - .085), .235), (w / 2 - .12, sy * (d / 2 - .085), .235), .12, .045, kind='dark')
    top_(w - .3, d - .20, .305, 4, 'dark', .030, r=.004)
    top_(w, d * .68, h, 2, k, .095, c=(0, -d * .16), ends=True, r=.014)  # the top, and the well behind it
    B((-w / 2, d / 2 - .015, h - .040), (w / 2, d / 2 - .015, h - .040), .095, .030, up=(0, 1, 0), kind=k)
    top_(w - .02, d * .30, h - .062, 1, k, .026, c=(0, d * .32), r=.002)
    z = h + .001
    for x in (-.55, -.28, -.01, .26):
        with dense():
            P((x, -.29, h - .01), (x, -.29, h + .003), .026, .026, up=(0, -1, 0), kind='soot', chips=0, split=0)
    for x in (-.55, .26):
        B((x, -.29, h - .02), (x, -.29, h + .050), .024, .024, kind='maple')
    x = .60  # the vice
    P((x - .17, -d / 2 - .075, h - .075), (x + .17, -d / 2 - .075, h - .075), .165, .070, kind=k, wear=1.0)
    with at((x, -d / 2 - .10, h - .085), rot('x', 90)):
        turned_([(.022, -.06), (.022, .015), (.036, .020), (.040, .050), (.030, .068), (0, .070)], 'maple', (0, .05, 0, .6), 8, dense=.004, lo_rows=[1, 2, 3, 5])
    rod([(x - .13, -d / 2 - .150, h - .13), (x + .13, -d / 2 - .150, h - .04)], .012, 'pole_', sides=4)
    plane((-.18, -.12, z), 14, .30), plane((.36, .02, z), 72, .20)
    for i in range(4):
        chisel((-.62 + i * .062, -.02 + .01 * i, z), 6 - 5 * i)
    with at((-.34, .06, z), rot('z', 40)):  # mallet
        P((-.075, .10, .050), (.075, .10, .050), .095, .090, up=(0, 0, 1), kind='maple', wear=1.0), B((0, -.22, .045), (0, .10, .050), .032, .028, up=(0, 0, 1), kind='maple', r=.012)
    with at((.05, -.24, z), rot('z', -78)):  # square
        B((0, 0, .012), (0, .15, .012), .034, .022, up=(0, 0, 1), kind='dark'), B((0, .135, .012), (.22, .135, .012), .030, .004, up=(0, 0, 1), **STEEL)
    with at((.10, -.06, z + .032), rot('z', 90) @ rot('x', -90)):  # a turned leg, half done
        turned_([(.014, -.26), (.026, -.23), (.016, -.20), (.030, -.10), (.034, .0), (.022, .06), (.032, .08), (.032, .24), (0, .24)], 'pale_wood', (.2, 0, 0, .6), 7, dense=.004, lo_rows=[0, 1, 2, 4, 5, 6, 7, 8])
    shavings((.10, -.05), .34, 34, h), shavings((.0, -.42), .16, 26, .0, size=.024), shavings((-.42, -.05), .22, 14, h)
    yw = h - .060
    turned_([(.050, yw), (.056, yw + .10), (.048, yw + .10), (.044, yw + .02), (0, yw + .02)], 'clay', (.1, 0, 0, .5), 8, center=(-.66, .225), dense=.004, lo_rows=[0, 1, 2, 4])
    for i in range(4):
        a = i * 1.7
        rod([(-.66 + .016 * math.cos(a), .225 + .016 * math.sin(a), yw + .03), (-.66 + .050 * math.cos(a), .225 + .040 * math.sin(a), yw + .21)], .008, 'pole_', sides=3)
    c = [(.54 + .052 * (1 - .10 * (i // 26)) * math.cos(i * TAU / 26), .225 + .052 * (1 - .1 * (i // 26)) * math.sin(i * TAU / 26), yw + .012 + .013 * (i // 26)) for i in range(26 * 4)]
    sweep(np.array(c), .0075, 'rope', strands=3, twist=80, make_low=False)
    turned_([(.066, yw), (.064, yw + .058), (.030, yw + .058), (.026, yw + .01)], 'rope', (0, .5, 0, .5), 9, center=(.54, .225), dense=.02)
    shapes.HI['rope'].pop()
    m = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], float)
    for y, k_ in ((-.10, 0), (.13, 1)):  # saws hang on the end
        saw((w / 2 + .012, y, .70), np.stack([V(0, 0, -1), V(1, 0, 0), V(0, 1, 0)], 1))
    for i, (y, q) in enumerate(((-.17, .305), (.02, .305), (.18, .305), (-.08, .345), (.12, .345))):
        B((-.62 + rnd(.04), y, q + .020), (.52 + rnd(.06), y + rnd(.02), q + .020), .17, .034, up=(0, 0, 1), kind=('plank_a', 'plank_b')[i % 2], tone=rnd(.4))


HUES = [(.62, .020, .016, 1), (.80, .17, .012, 1), (.82, .50, .030, 1), (.085, .40, .045, 1), (.012, .38, .42, 1), (.020, .095, .60, 1), (.25, .035, .48, 1), (.62, .030, .26, 1)]  # scarlet, orange, yellow, green, turquoise, blue, violet, rose


def feather(p, way, L, i, wide=.060, **k):
    """A dyed feather, its tip in the next colour or nearly black."""
    c = HUES[i % 8]
    quill(p, way, L, c, wide, tip=[None, HUES[(i + 1) % 8], None, HUES[(i + 4) % 8]][(i * 3 + int(L * 1000)) % 4], **k)


def fletcher():
    """The bowyer's and fletcher's bench: a recurve bow half shaped in its clamps, a rack of finished arrows, bowls of feathers in every colour, a glue pot on a small brazier, shafts in a bundle, four drawers, bows' staves and a quiver below."""
    w, d, h = 1.88, .84, .80
    for sx in (-1, 1):
        for sy in (-1, 1):
            P((sx * (w / 2 - .08), sy * (d / 2 - .07), 0), (sx * (w / 2 - .08), sy * (d / 2 - .07), h - .05), .100, .095, kind='dark')
        B((sx * (w / 2 - .08), -d / 2 + .09, .19), (sx * (w / 2 - .08), d / 2 - .09, .19), .09, .045, up=(sx, 0, 0), kind='dark')
    top_(w, d, h, 4, 'dark', .070, ends=True, r=.014)
    top_(w - .14, d - .10, .235, 3, 'dark', .034, r=.004)
    for s in (-1, 1):
        B((-w / 2 + .10, s * (d / 2 - .06), h - .115), (w / 2 - .10, s * (d / 2 - .06), h - .115), .09, .030, kind='dark')
    x0, x1 = -w / 2 + .135, -.36  # a chest of drawers on the left
    box((x0, -d / 2 + .055, .235), (x1, d / 2 - .08, h - .07), 'tub')
    with dense():
        P((x1 - .012, 0, .235), (x1 - .012, 0, h - .07), d - .16, .024, up=(1, 0, 0), kind='dark')
    for i in range(3):
        z0 = .245 + i * .160
        drawer(x0, x1, z0, z0 + .150, -d / 2 + .070, 'oak')
    z = h
    # the bow in its clamps
    yb = -.02
    for x in (-.02, .56):
        B((x, yb, z + .045), (x, yb, z + .235), .085, .055, up=(1, 0, 0), kind='oak'), B((x, yb - .13, z + .022), (x, yb + .13, z + .022), .080, .044, up=(0, 0, 1), kind='oak')
        with dense():
            P((x - .034, yb, z + .19), (x + .034, yb, z + .19), .050, .05, up=(0, 0, 1), kind='hide_', chips=0, split=0)
    t = np.linspace(0, 1, 25)
    bow = np.stack([-.40 + 1.34 * t, 0 * t + yb, z + .215 + .085 * np.sin(t * math.pi) ** 1.0 - .075 * (np.abs(t - .5) * 2) ** 4 * -1.0 - .04], 1)
    sweep(bow, .009 + .013 * np.sin(np.clip(t * .94 + .03, 0, 1) * math.pi) ** .5, 'maple', sides=5, dense=12, flat=1.5, low_every=3, par=(.2, .05, 0, .6))
    with at((.27, yb, z + .262), rot('y', 90)):
        turned_([(.022, -.07), (.026, -.065), (.026, .065), (.022, .07)], 'hide_', (.2, 0, 0, .5), 7, dense=.0035, wave=lambda a, zz, *s: .0018 * np.sin(zz * 420 + a), lo_rows=[0, 1, 2, 3])
    rod([bow[0] + V(.01, 0, -.0), V(.27, yb - .004, z + .165), bow[-1] - V(.01, 0, 0)], .0028, 'twine', sides=3)
    # arrows in a rack at the back
    for x in (-.80, -.24):
        B((x, .30, z + .0), (x, .30, z + .22), .16, .028, up=(1, 0, 0), kind='oak')
    B((-.82, .30, z + .015), (-.22, .30, z + .015), .15, .026, up=(0, 0, 1), kind='oak', make_low=False)
    for i in range(9):
        a = (-.765 + i * .061, .30 + .032 * (i % 2))
        lean = rnd(.012)
        c = HUES[(0, 2, 4, 1, 5, 3, 7, 2, 6)[i]]
        rod([(a[0], a[1], z + .02), (a[0] + lean, a[1], z + .275)], .0068, 'pale_wood', sides=3)
        o = V(a[0] + lean, a[1], z + .19)
        for q in (0, TAU / 3, 2 * TAU / 3):
            e = V(math.cos(q + .5), math.sin(q + .5), 0)
            n = 14
            T, W_ = np.repeat(np.linspace(0, 1, n), 5), np.tile(np.linspace(0, 1, 5), n)
            v = o + V(0, 0, 1) * (T * .095)[:, None] + e * (.005 + W_ * .034 * np.sin(np.clip(T * .75 + .2, 0, 1) * math.pi) ** .8)[:, None]
            g = grid(n, 5)
            face('gown', v, g, np.cross(V(0, 0, 1), e), c), face('gown', v + .0006 * np.cross(e, V(0, 0, 1)), g, np.cross(e, V(0, 0, 1)), c)
            if q < 4:
                lv = V(*o) + np.array([(0, 0, 0), (0, 0, .095)]) @ np.eye(3)
                a4 = np.array([lv[0], lv[1], lv[1] + e * .028, lv[0] + e * .038])
                low(a4, [[0, 1, 2, 3]]), low(a4, [[3, 2, 1, 0]])
    # feathers: two bowls heaped with them, warm and cold, tall plumes in a jar, a tray sorted by colour
    for x, y, r_, hs in ((.10, .275, 1.0, (0, 1, 2, 7)), (.46, .265, 1.08, (4, 5, 3, 6))):
        turned_([(.06 * r_, z), (.075 * r_, z + .010), (.115 * r_, z + .055), (.122 * r_, z + .072), (.112 * r_, z + .072), (.070 * r_, z + .040), (0, z + .040)], 'maple', (rnd(.2), .05, 0, .6), 10, center=(x, y), dense=.0045, lo_rows=[1, 2, 3, 4, 6])
        for i in range(11):
            a = i * 2.4
            q = .25 if i > 7 else .95
            feather((x + .030 * math.cos(a), y + .030 * math.sin(a), z + .042), (math.cos(a) * q, math.sin(a) * q, .62 + rnd(.18)), .165 + rnd(.02), hs[i % 4], .062)
    c = (.80, .29)
    turned_([(.050, z), (.066, z + .018), (.070, z + .060), (.050, z + .100), (.056, z + .118), (.046, z + .118), (0, z + .095)], 'glaze', (.035, .13, .16, 1), 9, center=c, dense=.004, lo_rows=[0, 1, 2, 3, 4, 5, 6])
    for i in range(8):
        a = i * 2.4 + .4
        feather((c[0] + .018 * math.cos(a), c[1] + .018 * math.sin(a), z + .085), (math.cos(a) * .42, math.sin(a) * .42, 1), .225 - .012 * (i % 3), (4, 0, 2, 5, 7, 3, 1, 6)[i], .066)
    x0, x1, y0, y1 = -.86, -.44, -.150, .130
    with dense():
        for i in range(7):
            x = x0 + (x1 - x0) * i / 6
            P((x, y0, z + .025), (x, y1, z + .025), .046, .010, up=(1, 0, 0), kind='oak')
        for y in (y0, y1):
            P((x0 - .005, y, z + .027), (x1 + .005, y, z + .027), .052, .012, up=(0, 1, 0), kind='oak')
        for i in range(6):
            for j in range(9):
                x = x0 + (x1 - x0) * (i + .5) / 6
                feather((x + rnd(.010), y0 + .015 + rnd(.012), z + .010 + .0035 * j), (rnd(.10), 1, .02), .235, i, .046, lows=False)
    e = .007
    box((x0 - e, y0 - e, z), (x1 + e, y1 + e, z + .052), 'tu')
    quad((x0, y0, z + .040), (x1, y0, z + .040), (x1, y1, z + .040), (x0, y1, z + .040))
    for p, q in (((x0 - e, y0 - e), (x1 + e, y0 + e)), ((x0 - e, y1 - e), (x1 + e, y1 + e)), ((x0 - e, y0), (x0 + e, y1)), ((x1 - e, y0), (x1 + e, y1))):
        quad((p[0], p[1], z + .052), (q[0], p[1], z + .052), (q[0], q[1], z + .052), (p[0], q[1], z + .052))
    # glue pot over coals
    c = (.76, -.14)
    turned_([(.055, z), (.060, z + .012), (.034, z + .022), (.036, z + .040), (.072, z + .062), (.076, z + .078), (.064, z + .078), (0, z + .066)], 'wrought', (0, .4, 0, .8), 9, center=c, dense=.004, lo_rows=[1, 2, 4, 5, 7])
    turned_([(.040, z + .085), (.054, z + .100), (.052, z + .135), (.058, z + .142), (.048, z + .142), (0, z + .125)], 'copper', (0, .1, 0, .8), 9, center=c, dense=.0035, lo_rows=[0, 1, 2, 3, 5])
    B((c[0], c[1], z + .12), (c[0] + .05, c[1] + .06, z + .26), .014, .012, kind='pole', r=.005)
    # shafts, a knife, shavings, a half made arrow
    for i in range(16):
        with dense():
            y = -.315 + .0125 * (i % 6) + rnd(.002)
            rod([(-.86 + rnd(.02), y, z + .007 + .011 * (i // 6)), (-.24 + rnd(.02), y + rnd(.01), z + .007 + .011 * (i // 6))], .0055, 'pale_wood')
    box((-.86, -.325, z), (-.25, -.243, z + .028), 'u')
    for x in (-.74, -.38):
        with dense():
            P((x - .012, -.284, z + .016), (x + .012, -.284, z + .016), .094, .040, up=(0, 0, 1), kind='twine', chips=0, split=0)
    with at((.10, -.28, z), rot('z', -68)):
        B((0, 0, .010), (0, .15, .010), .026, .005, up=(0, 0, 1), **{**STEEL, 'shape': lambda t: np.clip((1 - t) * 3 + .05, 0, 1)}), B((0, -.11, .011), (0, 0, .011), .022, .020, up=(0, 0, 1), kind='horned', r=.008)
    with dense():  # finished arrows in a row, and feathers dropped on the board: painted
        for i in range(6):
            y = -.365 + i * .031
            p, q = V(.24 + rnd(.012), y, z + .008), V(.70 + rnd(.012), y + rnd(.006), z + .008)
            rod([p, q], .0052, 'pale_wood')
            P(q, q + V(.045, 0, 0), .020, .006, up=(0, 0, 1), **{**STEEL, 'shape': lambda t: np.clip((1 - t) * 1.2, .05, 1)})
            for k in (-1, 1):
                X, Y = np.repeat(np.linspace(0, 1, 16), 6), np.tile(np.linspace(0, 1, 6), 16)
                v = np.stack([p[0] + .012 + .095 * X, p[1] + k * (.004 + .013 * Y * np.sin(np.clip(X * .8 + .2, 0, 1) * math.pi) ** .6), 0 * X + z + .012], 1)
                face('gown', v, grid(16, 6), (0, 0, 1), HUES[(2, 0, 4, 1, 5, 7)[i]])
        for i, (x, y, a) in enumerate(((.12, -.13, 20), (-.36, .05, 65), (-.30, -.10, -30), (.16, .10, 160), (.44, -.13, 10), (-.12, .13, 100), (.62, .08, -20), (-.20, -.22, 200), (.88, .02, 80), (-.88, .20, 10), (.30, .06, -50))):
            feather((x, y, z + .006), (math.cos(math.radians(a)), math.sin(math.radians(a)), .02), .16 + rnd(.02), i * 3, .054, lows=False)
    shavings((.02, -.20), .20, 18, z, size=.015)
    # below: staves, a quiver, a coil of string
    home.basket((.62, -.16), .235, .165, .17)
    for i in range(9):
        a = i * 2.4
        feather((.62 + .05 * math.cos(a), -.16 + .05 * math.sin(a), .36), (math.cos(a) * .55, math.sin(a) * .55, .9), .17, i, .058)
    for i, y in enumerate((-.02, .07, .16, .24)):
        B((-.30, y, .262 + .03 * (i % 2)), (.80, y + rnd(.03), .262 + .03 * (i % 2)), .046, .034, up=(0, 0, 1), kind=('plank_a', 'maple')[i % 2], bend=(rnd(.03), 0), tone=rnd(.4))
    with at((.10, -.25, .300), rot('z', 4) @ rot('y', 96)):
        turned_([(.036, -.24), (.044, -.23), (.058, .20), (.064, .21), (.062, .24), (.050, .24), (0, .20)], 'hide_', (.1, 0, 0, .5), 8, dense=.005, lo_rows=[1, 2, 4, 6])


# ---- glass and paper ----------------------------------------------------------------------------------------------------------------------------
def alchemist():
    """The alchemist's bench: a copper still over its flame, the coil to a green flask, a rack of phials, a skull with a candle, an open book of signs, mortar, scales of brass, roots and herbs drying on a rail, jars and a chest below."""
    w, d, h = 1.88, .84, .84
    trestle(w, d, h - .05, .095, 'dark', shelf=.24, apron=.10)
    top_(w, d, h, 3, 'dark', .058, ends=True, r=.014)
    z = h
    with at((-.60, .12, z)):  # the still
        for i in range(3):
            a = i * TAU / 3 + .4
            B((.135 * math.cos(a), .135 * math.sin(a), 0), (.10 * math.cos(a), .10 * math.sin(a), .14), .018, .012, **IRON)
        turned_([(.108, .128), (.115, .140), (.100, .145)], 'wrought', (0, .3, 0, .8), 9, lo_rows=[0, 1, 2])
        turned_([(.02, .115), (.100, .138), (.135, .205), (.118, .285), (.055, .335), (.048, .360), (.082, .395), (.088, .440), (.045, .485), (.016, .500), (.020, .520), (0, .530)], 'brass', (.42, .150, .070, 1), 10, dense=.004, lo_rows=[0, 1, 2, 3, 4, 6, 7, 8, 11])
        t = np.linspace(0, 1, 9)
        sweep(np.stack([.07 + .24 * t, -.02 * t, .45 + .06 * np.sin(t * math.pi) - .13 * t ** 2], 1), .026 - .014 * t, 'brass', sides=5, dense=12, low_every=2, par=(.42, .150, .070, 1))
        with dense():
            P((0, 0, 0), (0, 0, .05), .08, .08, kind='wrought', chips=0, split=0)
        st.heap((0, 0, .035), .062, .030, 'fire', 14, .020, sides=6)
    with at((-.27, .10, z)):  # the worm in its glass
        t = np.linspace(0, 1, 90)
        a = t * TAU * 4
        sweep(np.stack([.034 * np.cos(a), .034 * np.sin(a), .33 - .19 * t], 1), .0065, 'brass', dense=7, make_low=False, par=(.42, .150, .070, 1))
        turned_([(.042, .13), (.046, .14), (.046, .325), (.042, .335)], 'brass', (.42, .150, .070, 1), 8, dense=.02, lo_rows=[0, 1, 2, 3])
        shapes.HI['brass'].pop()
        with dense():  # the glass round the worm
            turned_([(.029, .13), (.029, .335), (0, .336)], 'glass_', (.10, .22, .17, 1), 10, dense=.006)
    flask((-.27, .10, z), .068, .135, (.045, .34, .090, 1), neck=.42)
    B((-.34, .30, z + .012), (.10, .30, z + .012), .10, .024, up=(0, 0, 1), kind='oak'), B((-.34, .30, z + .115), (.10, .30, z + .115), .075, .014, up=(0, 0, 1), kind='oak')
    for x in (-.33, .09):
        B((x, .30, z), (x, .30, z + .18), .09, .020, up=(1, 0, 0), kind='oak')
    for i, c in enumerate(((.34, .04, .05), (.42, .28, .04), (.08, .13, .42), (.28, .06, .34), (.10, .34, .10))):
        with at((-.275 + .078 * i, .30, z + .024)):
            turned_([(.015, 0), (.022, .010), (.022, .140), (.027, .148), (.017, .148)], 'glass_', (*c, 1), 5, dense=.004, lo_rows=[1, 2, 3])
            turned_([(.018, .138), (.019, .170), (0, .172)], 'cork', (.36, .22, .11, 1), 5, dense=.004)
    skull((.255, .235, z + .075), .088, -12)
    waxen(.255, .262, z + .130, .024, .085, 5, 20)
    open_book((-.13, -.20, z), 10, 0, .185, .13, (.055, .085, .050, 1), (.10, .22, .07, 1), 44)
    with at((.27, -.17, z)):  # the mortar
        turned_([(.064, 0), (.070, .014), (.048, .030), (.084, .085), (.102, .138), (.108, .145), (.092, .145), (.064, .075), (0, .060)], 'stone', (.3, 0, 0, .8), 8, dense=.004, shake=.0015, lo_rows=[0, 1, 2, 3, 5, 6, 8])
        P((.005, .0, .07), (.105, .055, .255), .032, .032, up=(0, -1, 0), kind='maple', shape=lambda t: 1.25 - .55 * t, plain=True, r=.014)
    with at((.60, .20, z)):  # the scales
        turned_([(.075, 0), (.079, .012), (.024, .028), (.013, .05), (.012, .38), (.022, .395), (0, .415)], 'brass', BRASS, 8, dense=.004, lo_rows=[0, 1, 2, 3, 4, 6])
        t = np.linspace(-1, 1, 15)
        sweep(np.stack([.19 * t, 0 * t, .365 + .020 * np.cos(t * 3) - .014 * t], 1), .0095, 'brass', sides=4, dense=8, low_every=7, par=BRASS)
        for s in (-1, 1):
            zz = .345 - .014 * s
            for a in (0, TAU / 3, 2 * TAU / 3):
                rod([(s * .19, 0, zz), (s * .19 + .070 * math.cos(a), .070 * math.sin(a), zz - .205)], .0032, 'brass', sides=3, par=BRASS)
            with at((s * .19, 0, zz - .232)):
                turned_([(.02, 0), (.058, .010), (.080, .030), (.070, .028), (0, .010)], 'brass', BRASS, 8, dense=.0035, lo_rows=[0, 1, 2, 4])
    for x, y, r, hh, c in ((.80, -.02, .046, .23, (.36, .045, .055, 1)), (.72, -.22, .058, .17, (.36, .24, .035, 1)), (.545, -.265, .040, .20, (.07, .12, .40, 1)), (-.83, -.12, .055, .24, (.22, .05, .28, 1))):
        flask((x, y, z), r, hh, c)
        with dense():
            turned_([(r * .30, z + hh - .004), (r * .32, z + hh + .022), (0, z + hh + .024)], 'cork', (.36, .22, .11, 1), 6, dense=.004, center=(x, y))
    for x, y, a in ((-.52, -.27, 24), (.44, -.30, -20)):
        with at((x, y, z + .020), rot('z', a)):
            for i in range(4):
                wild.leaf((rnd(.02), rnd(.012), rnd(.010)), (1, rnd(.4), .10 + rnd(.12)), .16, .062, rnd(.3), .1, 3, 14, 7, rnd(.8), 2)
            sweep(np.array([(-.11, 0, 0), (0, 0, .004), (.05, 0, .004)]), .012, 'cane', sides=3, dense=8, par=(.15, .13, .05, 1))
    zb = .241
    for i, (x, r, hh, c) in enumerate(((-.70, .085, .20, (.30, .17, .085, 1)), (-.49, .072, .26, (.10, .16, .15, 1)), (-.30, .090, .16, (.42, .33, .20, 1)), (.02, .078, .24, (.24, .075, .050, 1)))):
        turned_([(r * .8, zb), (r, zb + .02), (r, zb + hh * .70), (r * .72, zb + hh * .86), (r * .80, zb + hh * .92), (r * .74, zb + hh), (0, zb + hh * 1.02)], 'glaze', c, 7, dense=.005, lo_rows=[1, 2, 3, 6], center=(x, -.05 + rnd(.05)))
        with dense():
            turned_([(r * .78, zb + hh * .90), (r * .80, zb + hh * .96), (r * .5, zb + hh * 1.04), (0, zb + hh * 1.06)], 'linen', (rnd(.3), .4, 0, .5), 8, dense=.004, center=(x, -.05))
    crate((.50, -.02, zb), .46, .40, .22, 4, 'oak', lambda a, b, c: [shut_book((-.10, .0, c - .05), .16, .24, .10, 8, (.20, .030, .022, 1)), shut_book((.10, .02, c - .05), .15, .22, .085, -6, (.040, .070, .12, 1))])


def rune_ring(v, c, R):
    """Where the lines of a summoning circle run, 0 to 1: rings, a seven pointed star, signs between them."""
    x, y = v[:, 0] - c[0], v[:, 1] - c[1]
    r, a = np.hypot(x, y) / R, np.arctan2(y, x)
    d = np.minimum.reduce([np.abs(r - .97), np.abs(r - .76), np.abs(r - .30)]) * R - .0022
    for k in range(7):
        p, q = [V(math.cos(t), math.sin(t)) * .76 * R for t in (TAU * k / 7 + .2, TAU * (k + 3) / 7 + .2)]
        e = q - p
        s = np.clip(((x - p[0]) * e[0] + (y - p[1]) * e[1]) / (e @ e), 0, 1)
        d = np.minimum(d, np.hypot(x - p[0] - s * e[0], y - p[1] - s * e[1]) - .0017)
    k = np.floor(a / TAU * 18)
    u, w = ((a / TAU * 18) % 1 - .5) * TAU / 18 * R * .87, (r - .865) * R
    g = np.random.default_rng(5).uniform(-1, 1, (40, 4))[(k.astype(int)) % 40]
    for i in range(2):
        d = np.minimum(d, np.maximum(np.abs(u * g[:, i] + w * g[:, i + 1] * 1.2) - .0022, np.maximum(np.abs(u) - .012, np.abs(w) - .026)))
    return np.clip(1 - np.maximum(d, 0) / .0022, 0, 1), np.clip(1 - np.maximum(d, 0) / .020, 0, 1)


def enchanter():
    """The enchanter's table: dark oak carved with arches, midnight cloth with a circle of runes that shines, a blue crystal held by four claws of silver, clusters of amethyst, a tome, scrolls, a tall three-armed candlestick."""
    w, d, h = 1.88, .94, .84
    k = 'dark'
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - .10), sy * (d / 2 - .09)
            P((x, y, 0), (x, y, h - .05), .115, .115, kind=k), B((x, y, 0), (x, y, .13), .150, .150, kind=k)
            with dense():
                P((x, y, .13), (x, y, .15), .135, .135, kind=k), P((x, y - .0, h - .21), (x, y, h - .19), .135, .135, kind=k)

    def arches(q):
        x, y, z = q.T
        u = np.abs(((x + .84) / .28) % 1 - .5) * .28
        gap = np.maximum(np.hypot(u + .035, z - .60) - .150, z - .74)
        d_ = np.maximum(np.maximum(np.abs(x) - w / 2 + .15, np.abs(y) - .018), np.maximum(z - .79, .60 - z))
        tre = np.hypot(np.abs(u - .14), z - .735) - .016
        return np.maximum(d_, -np.maximum(np.minimum(gap, tre), .009 - np.abs(y))) - .002  # carved in, not through
    for s in (-1, 1):
        with dense():
            sculpt(lambda q: arches(q - V(0, s * (d / 2 - .075), 0)), (-w / 2 + .13, s * (d / 2 - .075) - .03, .58), (w / 2 - .13, s * (d / 2 - .075) + .03, .81), k, (.05, .05, 0, .6), 0, .0060)
        yy = s * (d / 2 - .056)
        g = [(-w / 2 + .15, h - .05), (w / 2 - .15, h - .05), (w / 2 - .15, .62), (-w / 2 + .15, .62)]
        for t in (1, -1):
            quad(*[V(x, yy - .0 if t == s else yy - s * .04, z) for x, z in (g[::-1] if t < 0 else g)][::1])
        B((s * (w / 2 - .080), -d / 2 + .14, .70), (s * (w / 2 - .080), d / 2 - .14, .70), .18, .030, up=(s, 0, 0), kind=k)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B((sx * (w / 2 - .15), sy * (d / 2 - .072), .42), (sx * (w / 2 - .33), sy * (d / 2 - .072), .625), .050, .036, up=(0, sy, 0), kind=k, curve=lambda t, sx=sx: np.stack([sx * .045 * np.sin(math.pi * t), 0 * t, .0 * t], 1))
    top_(w - .20, d - .18, .20, 3, k, .040, r=.004)
    top_(w, d, h, 3, k, .062, ends=True, r=.016)
    z = h
    n, m = 330, 190  # the cloth, its circle and its border
    X, Y = np.meshgrid(np.linspace(-.72, .72, n), np.linspace(-.405, .405, m), indexing='ij')
    v = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel() + z + .006], 1)
    v[:, 2] += .0014 * np.sin(v[:, 0] * 480) * np.sin(v[:, 1] * 480) + .002 * noise(v * 9)
    line, halo = rune_ring(v, (.02, -.04), .345)
    c = mixc(soft(noise(v * 6) + .3 * noise(v * 40), -.4, .6), (.012, .020, .060, 1), (.028, .050, .125, 1))
    star = noise(v * V(46, 46, 0)) > .56
    c = mixc(star * .7, c, (.42, .50, .66, 1))
    e = np.maximum(np.abs(v[:, 0]) - .72, np.abs(v[:, 1]) - .405)
    c = mixc(((np.abs(e + .022) < .0065) | (np.abs(e + .040) < .0025)) * 1.0, c, (.46, .28, .070, 1))
    c = mixc(halo * .55, c, (.035, .20, .55, 1))
    c = mixc(line, c, (.42, .86, 1.0, 1))
    face('gown', v, grid(n, m), (0, 0, 1), c)
    low(np.array([(-.72, -.405, z + .006), (.72, -.405, z + .006), (.72, .405, z + .006), (-.72, .405, z + .006)]), [[0, 1, 2, 3]])
    o = V(.02, -.04, z)  # the crystal in its claws
    turned_([(.085, z + .006), (.092, z + .014), (.070, z + .028), (.046, z + .040), (.040, z + .055), (0, z + .055)], 'pewter', (.36, .37, .40, 1), 10, center=tuple(o[:2]), dense=.004, lo_rows=[0, 1, 3, 4, 5])
    for i in range(4):
        a = i * TAU / 4 + .5
        e = V(math.cos(a), math.sin(a), 0)
        sweep(np.array([o + e * r + V(0, 0, q) for r, q in ((.040, .045), (.082, .075), (.088, .125), (.064, .165), (.050, .172))]), [.011, .010, .009, .007, .003], 'pewter', sides=4, dense=8, par=(.36, .37, .40, 1), low_every=1)
    crystal(o + V(0, 0, .050), (.05, .02, 1), .345, .066)
    for x, y, s, a in ((-.77, .28, 1.0, .3), (.79, -.24, .85, 2.0)):  # amethysts on their rock
        q0 = V(x, y, z)
        sculpt(lambda q: ell(q, q0, (.095 * s, .080 * s, .040 * s)) + .012 * noise(q * 24 + a), q0 - V(.12, .11, .01), q0 + V(.12, .11, .07), 'stone', (-.5, 0, 0, .7), 26, .0065)
        for i in range(6):
            t = i * TAU / 5 + a
            lean = .55 if i < 5 else .05
            crystal(q0 + V(.045 * s * math.cos(t) * (i < 5), .040 * s * math.sin(t) * (i < 5), .018), (lean * math.cos(t), lean * math.sin(t), 1), (.115 + rnd(.03) + (.07 if i == 5 else 0)) * s, .022 * s + (.006 if i == 5 else 0), (.13, .025, .26, 1), (.66, .42, .92, 1), 5)
    open_book((-.47, -.13, z + .008), 8, 0, .185, .135, (.10, .020, .12, 1), (.09, .16, .46, 1), 50)
    scroll((-.42, .22, z + .008), 14, .30, .022), scroll((-.38, .275, z + .008), 4, .28, .020), scroll((-.40, .245, z + .046), 24, .27, .020)
    with at((.50, .26, z)):  # the candlestick
        turned_([(.082, 0), (.088, .012), (.060, .028), (.026, .050), (.016, .075), (.026, .105), (.013, .130), (.013, .300), (.026, .320), (.016, .345), (.013, .42), (.036, .440), (.040, .452), (0, .450)], 'pewter', (.33, .33, .36, 1), 8, dense=.004, lo_rows=[0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13])
        for s in (-1, 1):
            t = np.linspace(0, 1, 9)
            sweep(np.stack([s * .175 * np.sin(t * math.pi / 2), 0 * t, .33 - .075 * np.sin(t * math.pi) + .07 * t ** 2], 1), .0095, 'pewter', sides=4, dense=8, low_every=2, par=(.33, .33, .36, 1))
            with at((s * .175, 0, .395)):
                turned_([(.012, 0), (.036, .014), (.040, .026), (0, .024)], 'pewter', (.33, .33, .36, 1), 7, dense=.004)
            waxen(s * .175, 0, .418, .021, .13 + .03 * s, 11 + s, 22)
        waxen(0, 0, .448, .022, .16, 14, 24)
        for x, q in ((-.175, .418 + .10), (.175, .418 + .16), (0, .448 + .16)):
            tip(x, 0, q + .016)
    turned_([(.045, z + .006), (.060, z + .016), (.105, z + .060), (.112, z + .078), (.102, z + .078), (.060, z + .030), (0, z + .026)], 'brass', BRASS, 10, center=(.62, -.22), dense=.0045, lo_rows=[1, 2, 3, 4, 6])
    for i in range(6):
        a = i * 2.4
        r = .062 * math.sqrt(i / 6)
        with dense():
            q0 = V(.62 + r * math.cos(a), -.22 + r * math.sin(a), z + .050)
            sculpt(lambda q: ell(q, q0, (.024, .020, .016), rot('z', i * 50)), q0 - .03, q0 + .03, 'glaze', ((.45, .03, .05, 1), (.05, .30, .16, 1), (.55, .36, .06, 1))[i % 3], 0, .0035)
    turned_([(.09, z + .040), (0, z + .068)], 'glaze', RED, 8, center=(.62, -.22), dense=.02)
    shapes.HI['glaze'].pop()
    quill((.36, -.30, z + .012), (.5, .35, .75), .24, (.10, .13, .30, 1), .052), inkwell(.35, -.30, z, (.10, .05, .16, 1))
    zb = .201
    for i, (x, bw, bh, col) in enumerate(((-.66, .24, .075, (.18, .025, .022, 1)), (-.66, .22, .060, (.035, .070, .13, 1)), (-.65, .23, .070, (.12, .070, .030, 1)))):
        shut_book((x, -.05, zb + (0, .075, .135)[i]), bw, .30, bh, (6, -10, 14)[i], col)
    crate((-.10, .0, zb), .42, .36, .20, -4, k, lambda a, b, c: [crystal((x, y, c - .03), (rnd(.7), rnd(.5), .8), .12, .024, (.05, .16, .50, 1), (.55, .80, 1.0, 1), 5) for x, y in ((-.12, .05), (.0, -.05), (.11, .06))])
    for i, (x, q) in enumerate(((.40, .035), (.50, .035), (.60, .035), (.45, .100), (.55, .100))):
        with at((x, -.02, zb + q), rot('x', 90)):
            turned_([(0, -.20), (.022, -.202), (.034, -.21), (.034, .20), (0, .20)], 'paper', PAPER, 6, dense=.0045, lo_rows=[0, 2, 3])


def tip(x, y, z, s=1.0):
    """A candle's flame, painted."""
    o = V(x, y, z)
    sculpt(lambda q: np.hypot(q[:, 0] - x, q[:, 1] - y) - .0088 * s * np.sin(np.pi * np.clip((q[:, 2] - z) / (.045 * s) * .8 + .2, 0, 1)) ** 1.3, o - V(.014, .014, .002) * s, o + V(.014, .014, .046) * s, 'flame', lambda v: mixc(soft((v[:, 2] - z) / (.045 * s), .2, .9), (1.0, .62, .16, 1), (1.0, .88, .50, 1)), 10, .0026)


def scribe():
    """The scribe's desk: a sloping top with green leather let into it, carved cheeks, an illuminated page under his hand, ink, quills in a stand, sealing wax, a rack of scrolls and books above, a candle, boxes and ledgers below."""
    w, d, h = 1.78, .96, .80
    k = 'dark'
    yb = .20  # the slope ends here; behind it a level shelf
    slope = lambda y: h + (y + d / 2) * .235
    zt = slope(yb)
    F = lambda x, y, up=0.0: V(x, y, slope(y) + up)
    for s in (-1, 1):  # carved cheeks
        def cheek(q, s=s):
            x, y, z = q.T
            t = np.clip(z / h, 0, 1)
            half = d / 2 - .045 - .070 * np.sin(np.clip(t * 1.05, 0, 1) * math.pi) ** 1.5
            d_ = np.maximum(np.maximum(np.abs(y) - half, z - np.where(y < yb, slope(y), zt) + .035), np.abs(x - s * (w / 2 - .075)) - .032)
            foot_ = np.maximum(np.hypot(y * .9, z + .06) - .20, 0 * z - 1)
            pan = np.maximum(np.maximum(np.abs(y + .02) - half + .085, np.abs(z - .44) - .22), .021 - np.abs(x - s * (w / 2 - .075)))
            return np.maximum(np.maximum(d_, -foot_), -pan) - .003
        sculpt(cheek, (s * (w / 2 - .075) - .05, -d / 2, -.01), (s * (w / 2 - .075) + .05, d / 2, zt + .02), 'upright', (.05, .05, 0, .6), 84, .0085)
        with dense():
            for i in range(3):
                nail((s * (w / 2 - .040), -.18 + .16 * i, .70), (s, 0, 0), .014, 'brass_nail')
    P((-w / 2 + .10, .30, .42), (w / 2 - .10, .30, .42), .62, .030, up=(0, -1, 0), kind=k, plain=True)
    top_(w - .20, .60, .16, 2, k, .036, c=(0, .06), r=.004)
    # the slope
    a, b = F(0, -d / 2 - .01), F(0, yb)
    u = unit(b - a)
    N = np.cross(V(1, 0, 0), u)
    L = float(np.linalg.norm(b - a))
    with at(a, np.stack([V(1, 0, 0), u, N], 1)):
        with dense():
            for x0, x1, y0, y1 in ((-w / 2, w / 2, 0, .075), (-w / 2, w / 2, L - .06, L), (-w / 2, -w / 2 + .085, .075, L - .06), (w / 2 - .085, w / 2, .075, L - .06)):
                if x1 - x0 > y1 - y0:
                    P((x0, (y0 + y1) / 2, -.022), (x1, (y0 + y1) / 2, -.022), y1 - y0 - .002, .046, up=(0, 0, 1), kind=k, wear=1.0)
                else:
                    P(((x0 + x1) / 2, y0, -.022), ((x0 + x1) / 2, y1, -.022), x1 - x0 - .002, .046, up=(0, 0, 1), kind=k, wear=1.0)
            n, m = 330, 125
            X, Y = np.meshgrid(np.linspace(-w / 2 + .083, w / 2 - .083, n), np.linspace(.073, L - .058, m), indexing='ij')
            v = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel() - .003], 1)
            v[:, 2] += .0010 * noise(v * 120)
            e = np.minimum(np.minimum(v[:, 0] + w / 2 - .083, w / 2 - .083 - v[:, 0]), np.minimum(v[:, 1] - .073, L - .058 - v[:, 1]))
            c = mixc(soft(noise(v * 7) + .5 * noise(v * 30), -.4, .6), (.022, .052, .022, 1), (.050, .100, .042, 1))
            c = mixc(((np.abs(e - .018) < .0030) | (np.abs(e - .030) < .0014)) * 1.0, c, (.46, .28, .075, 1))
            c = mixc(soft(noise(v * V(16, 16, 0) + 5), .32, .40) * .6, c, (.020, .016, .014, 1))
            face('gown', v, grid(n, m), (0, 0, 1), c)
        ring_box((-w / 2, 0, -.045), (w / 2, L, 0), .010)
        B((-w / 2 + .02, .010, .012), (w / 2 - .02, .010, .012), .028, .024, up=(0, 0, 1), kind=k)
        # on it
        open_book((-.12, .305, .0), 0, 0, .215, .165, (.17, .035, .020, 1), (.05, .12, .36, 1), 54)
        sheet((.36, .27, .002), .23, .31, -9), sheet((.40, .31, .009), .21, .28, 12, draw=lambda v: mixc((np.abs(((v[:, 1] + .3) / .019) % 1 - .5) < .18) * (np.abs(v[:, 0]) < .075) * (np.abs(v[:, 1]) < .105) * (noise(v * V(90, 30, 0)) > -.35) * 1.0, (.70, .60, .40, 1), INK))
        sheet((-.56, .28, .002), .22, .30, 14)
        quill((.31, .19, .020), (.55, .45, .22), .25, (.64, .60, .52, 1), .050)
        with at((-.55, .22, .008), rot('z', 40)):
            B((0, -.09, .008), (0, .09, .008), .020, .013, up=(0, 0, 1), kind='bone', r=.005), B((0, .085, .009), (0, .16, .008), .020, .004, up=(0, 0, 1), **{**STEEL, 'shape': lambda t: np.clip((1 - t) * 3 + .05, 0, 1)})
    P((-w / 2 - .012, (yb + d / 2) / 2 + .002, zt + .012), (w / 2 + .012, (yb + d / 2) / 2 + .002, zt + .012), d / 2 - yb + .012, .040, up=(0, 0, 1), kind=k, wear=1.0, plain=True, r=.010)
    z = zt + .033
    # the shelf behind: pigeonholes with scrolls, books, candle, ink and wax
    y0, y1, hh = .285, .465, .33
    xs = [-.80, -.615, -.43, -.245, -.06]
    for x in xs:
        B((x, (y0 + y1) / 2, z), (x, (y0 + y1) / 2, z + hh), y1 - y0, .018, up=(1, 0, 0), kind=k)
    B((xs[0] - .02, (y0 + y1) / 2 - .006, z + hh + .010), (xs[-1] + .02, (y0 + y1) / 2 - .006, z + hh + .010), y1 - y0 + .03, .026, up=(0, 0, 1), kind=k, wear=1.0), B((xs[0], (y0 + y1) / 2, z + hh / 2), (xs[-1], (y0 + y1) / 2, z + hh / 2), y1 - y0 - .004, .014, up=(0, 0, 1), kind=k)
    quad((xs[0], y1 - .004, z), (xs[-1], y1 - .004, z), (xs[-1], y1 - .004, z + hh), (xs[0], y1 - .004, z + hh)), quad((xs[-1], y1, z), (xs[0], y1, z), (xs[0], y1, z + hh), (xs[-1], y1, z + hh))
    with dense():
        P((xs[0], y1 - .002, z + hh / 2), (xs[-1], y1 - .002, z + hh / 2), hh, .010, kind=k, tone=-1.0)
    g = np.random.default_rng(3)
    for i in range(4):
        for j in range(2):
            for e, (dx, dz) in enumerate(((-.042, .026), (.030, .028), (-.008, .078))):
                if g.uniform() < .18:
                    continue
                r = .025 + g.uniform(-.004, .004)
                cx, cz, out = (xs[i] + xs[i + 1]) / 2 + dx, z + .008 + j * (hh / 2 + .006) + dz, g.uniform(.0, .035)
                with at((cx, y0 - out, cz), rot('x', 90)):
                    turned_([(0, -.16), (r, -.16), (r, -.006), (r * .75, 0), (r * .5, -.010), (r * .35, -.004), (0, -.012)], 'paper', tuple(np.array(PAPER[:3]) * g.uniform(.75, 1.1)) + (1,), 5, dense=.0040, lo_rows=[1, 2, 6])
    x = .03
    for i, (t, q) in enumerate(((.055, .25), (.045, .22), (.065, .27), (.050, .235), (.045, .25))):
        rooms.tome((x, .375, z), None, t, q, .16, i)
        x += t + .003
    with at((x + .012, .375, z), rot('y', 12)):
        rooms.tome((0, 0, 0), None, .045, .23, .155, 2)
    rooms.candle(.50, .36, z, .17, 21), tip(.50, .36, z + .140 + .26 * .16 * 3.4 + .012)
    turned_([(.034, z), (.040, z + .010), (.036, z + .085), (.040, z + .092), (.030, z + .092), (0, z + .07)], 'pewter', (.30, .30, .29, 1), 7, center=(.66, .37), dense=.004, lo_rows=[0, 1, 2, 3, 5])
    for i, c in enumerate(((.64, .60, .52, 1), (.16, .12, .09, 1), (.40, .035, .025, 1))):
        quill((.66 + .010 * (i - 1), .37, z + .05), ((i - 1) * .34 + .05, .10, 1), .25, c, .050)
    inkwell(.79, .33, z), inkwell(.80, .42, z, (.22, .035, .030, 1))
    with dense():
        P((.60, .285, z + .009), (.71, .275, z + .009), .016, .016, up=(0, 0, 1), kind='waxred', chips=0, split=0), P((.57, .30, z + .009), (.64, .295, z + .009), .014, .014, up=(0, 0, 1), kind='waxred', chips=0, split=0)
    zb = .161
    crate((-.50, .02, zb), .42, .40, .24, 5, 'oak', lambda a, b, c: [scroll((-.05, y, c - .035), 4 * i, .30, .030, False, 5) for i, y in enumerate((-.12, -.04, .05, .13))])
    for i, (bw, bh, col) in enumerate(((.30, .085, (.17, .030, .024, 1)), (.27, .070, (.045, .080, .050, 1)), (.29, .075, (.16, .085, .032, 1)))):
        shut_book((.10, .0, zb + (0, .085, .155)[i]), bw, .34, bh, (4, -8, 10)[i], col)
    x = .42
    for i, (t, q) in enumerate(((.07, .32), (.06, .29), (.075, .34), (.06, .30))):
        rooms.tome((x, .02, zb), None, t, q, .28, i + 1)
        x += t + .003


_w, _t = home._w, small._t
PAINT = {**st.PAINT, 'hidey': _t(rough=.62, mottle=.40, grain=(40, 40, 40), bump=.0014, dark='#1a0b04', rub=.12), 'bark': _w('#2a1a10', '#5a3a22', '#865c38'), 'dark': _w('#2b190f', '#573723', '#83593a'), 'horned': _w('#6d5a3c', '#b59c70', '#dcc9a0')}
st.ONE['waxred'] = (.36, .018, .018, 1)
PAINT['upright'] = PAINT['dark']
PAINT['waxred'] = PAINT['wax']
PAINT['sack'] = ('cloth', {})
_all = {**st._all, 'paint': PAINT, 'step': .0055, 'cage': .018, 'reach': .046}
st.THINGS.update({'new_' + f.__name__: {'make': st.whole(f), 'seed': 230 + i, **_all, **k} for i, (f, k) in enumerate(((loom, {}), (spinning, {'step': .0045}), (tanning_rack, {}), (cutting_table, {'cage': .030, 'reach': .080}), (workbench, {}), (fletcher, {}), (alchemist, {}), (enchanter, {}), (scribe, {})))})
