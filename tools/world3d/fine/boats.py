"""The boats of the harbour (S5-08) in the owner's earlier style (kit v4's cog and rowing boat, tools/blender/docks4.py): warm brown clinker hulls, a high stem, a dark wale and rail, a deck
planked along the boat with its hatch, one mast with a cream square sail of upright cloths, shrouds and stays: tile 'boats'. z = 0 is the keel, the bow looks to +x."""
import copy
import math
import numpy as np
from shapes import *
import shapes
import home
import small
import yard
from home import V, at, rot, lay, poses
from small import TAU

DARK = dict(kind='wood_dark', age=.35, wear=.8)
DECK = .84


def cog():
    """7.4 long, 2.6 wide."""
    K = 2.55
    pos, wide, X, top = yard.boat(K, DECK, m=8, rise=.30, seats=False, sheer='hull', along=True)
    us = np.linspace(-.985, .985, 90)
    for s in (-1, 1):  # the wale, half way up, and a second under the rail
        for t, r in ((.60, .050), (.86, .034)):
            sweep(pos(us, t, .050, s), r, 'wood_dark', sides=5, dense=14, low_every=9, flat=.8, par=(-.05, .4, 0, .8), rough=.0015)
        for u in np.linspace(-.88, .80, 11):  # timberheads that stand up through the rail
            a, b = pos(u, .80, -.075, s), pos(u, 1.0, -.075, s)
            plank(a, b + V(0, 0, .125), .085, .070, up=(1, 0, 0), tone=rnd(.3), segs=1, chips=.4, split=.4, **DARK)
    # the high stem and the stern post
    z = float(top(1.0)) * K
    plank((X + .020, 0, z - .30), (X + .115, 0, z + .46), .150, .130, up=(1, 0, 0), tone=.05, segs=2, chips=.5, split=.6, **DARK)
    plank((X + .100, 0, z + .43), (X + .110, 0, z + .50), .190, .170, up=(1, 0, 0), tone=.15, segs=1, chips=.3, split=.4, **DARK)
    # the mast in its step, banded
    mx, h = .25, 5.35
    t = np.linspace(0, 1, 90)
    sweep(np.stack([mx + 0 * t, 0 * t, DECK - .02 + h * t], 1), .110 - .038 * t, 'wood_dark', sides=8, dense=40, low_every=30, par=(.10, .4, 0, .8), rough=.0025)
    lathe([(.0, DECK), (.215, DECK), (.215, DECK + .06), (.185, DECK + .085), (.160, DECK + .16), (.0, DECK + .16)], 'wood_dark', (0, .4, 0, .8), dense=.012, lo_segs=10, center=(mx, 0), shake=.002)
    for z_ in (1.55, 2.60, 3.65, 4.55):
        q = np.linspace(0, TAU, 30, endpoint=False)
        r = .110 - .038 * z_ / h
        sweep(np.stack([mx + (r + .008) * np.cos(q), (r + .008) * np.sin(q), 0 * q + DECK + z_], 1), .018, 'iron', sides=4, dense=8, closed=True, low_every=5, par=(0, .5, 0, .8))
    head = DECK + h - .20
    plank((mx, 0, head - .10), (mx, 0, head + .10), .235, .235, up=(1, 0, 0), tone=.05, segs=1, chips=.4, split=.4, **DARK)
    # the yard and its sail, braced a third of a quarter round
    turn = math.radians(24)
    ax = V(-math.sin(turn), math.cos(turn), 0)  # along the yard
    fw = V(math.cos(turn), math.sin(turn), 0)  # where the wind blows to
    yz = head - .34
    c0 = V(mx, 0, yz) + fw * .16
    W, H = 1.62, 2.95
    s_ = np.linspace(-1, 1, 70)
    sweep(c0 + ax * (s_ * (W + .16))[:, None] + V(0, 0, 1) * (.05 * s_ ** 2)[:, None], .070 - .026 * s_ ** 2, 'wood_dark', sides=6, dense=26, low_every=23, par=(.15, .35, 0, .8), rough=.002)
    wrap = yard.wrap
    wrap(V(mx, 0, yz) - fw * .10 + V(0, 0, -.06), V(mx, 0, yz) + fw * .24 + V(0, 0, .06), .085, 4, .016, low_every=6)

    cloths = 9

    def canvas(a, b):
        """a: -1..1 along the yard, b: 0 at the yard .. 1 at the foot."""
        belly = .46 * np.sin(np.clip(b, 0, 1) * math.pi * .80) ** .9 * (1 - .55 * np.abs(a) ** 2.4)
        scallop = .055 * np.sin((b * 1.0) * math.pi / 2) * np.abs(np.sin((a + 1) / 2 * cloths * math.pi)) ** 1.5 * .5
        drop = -.055 - b * H + .16 * b ** 3 * np.abs(a) ** 2.2 - .035 * (1 - b) ** 8 * np.abs(np.sin((a + 1) / 2 * cloths * math.pi))
        width = W * (1 - .045 * np.sin(b * math.pi))
        return c0 + ax * (a * width)[:, None] + fw * (belly + scallop + .05)[:, None] + V(0, 0, 1) * drop[:, None]
    na, nb = 260, 230
    A, B = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nb), indexing='ij')
    A, B = A.ravel(), B.ravel()
    k = (A + 1) / 2 * cloths
    P = canvas(A, B)
    f = grid(na, nb)
    n = normals(P, f)
    g = np.stack([B * H, A * W, np.floor(k) * 3.7], 1)
    seam = np.minimum(k % 1, 1 - k % 1) * 2 * W / cloths
    wrinkle = .010 * noise(np.stack([A * W * 2.6, B * H * .8, 0 * A], 1)) + .0035 * noise(np.stack([A * W * 9, B * H * 1.6, 0 * A + 4], 1))
    lift = wrinkle + .007 * np.exp(-(seam / .012) ** 2)
    row = np.exp(-((B - .60) / .006) ** 2) + np.exp(-((B - .78) / .006) ** 2)  # two rows of reef bands
    hem = np.exp(-(np.minimum(np.minimum(B, 1 - B) * H, (1 - np.abs(A)) * W) / .030) ** 2)
    tone = (np.sin(np.floor(k) * 12.9898) * .5) * .30 - .55 * np.exp(-((seam - .016) / .005) ** 2) - .25 * row + .12 * hem - .25 * np.clip(noise(g * (.8, 1.1, 1)) - .25, 0, 1) - .35 * np.clip(B - .9, 0, 1) * 4
    par = np.stack([tone, .4 + 0 * A, 0 * A, .5 + 0 * A], 1)
    P1 = P + n * lift[:, None]
    put('sail', P1, f, g, par)
    put('sail', P + n * (lift - .016)[:, None], [q[::-1] for q in f], g + 3, par)
    la, lb = np.linspace(-1, 1, 10), np.linspace(0, 1, 8)
    A2, B2 = (q.ravel() for q in np.meshgrid(la, lb, indexing='ij'))
    Q = canvas(A2, B2)
    f2 = grid(10, 8)
    n2 = normals(Q, f2)
    low(Q + n2 * .004, f2, True)
    low(Q - n2 * .014, [q[::-1] for q in f2], True)
    for x in np.linspace(-.96, .96, 14):  # robands
        q = np.linspace(0, TAU, 24, endpoint=False)
        o = c0 + ax * (x * W) + V(0, 0, -.015 + .05 * x * x)
        sweep(o + fw * (.082 * np.cos(q))[:, None] + V(0, 0, 1) * (.092 * np.sin(q))[:, None], .0105, 'rope', dense=8, closed=True, low_every=4, make_low=False)
    foot = canvas(np.array([-1., 1.]), np.array([1., 1.]))

    def line(p, q, r=.016, sag=.03, k=2):
        p, q = V(*p), V(*q)
        x = np.linspace(0, 1, 16)[:, None]
        sweep(p + (q - p) * x - V(0, 0, sag) * 4 * x * (1 - x), r, 'rope', sides=3, dense=8, strands=3, twist=90, low_every=5 * k)
    rail = lambda x, s: pos(x / X, 1.0, -.03, s) + V(0, 0, .02)
    line(foot[0], rail(-2.0, -1), sag=.10)
    line(foot[1], rail(-1.6, 1), sag=.10)
    tip = c0 + ax * (W + .1)
    line(V(mx, 0, head + .12), c0 + ax * (W * .92) + V(0, 0, .06), .013)
    line(V(mx, 0, head + .12), c0 - ax * (W * .92) + V(0, 0, .06), .013)
    top_ = V(mx, 0, head + .02)
    line(top_, V(X + .09, 0, z + .34), .020)  # stays, before and behind
    line(top_, V(-X + .06, .0, float(top(-1.0)) * K + .02), .020)
    for s in (-1, 1):  # the shrouds with their blocks
        for x in (-.85, -.55, -.25):
            e = rail(mx + x, s)
            line(top_ + V(0, .05 * s, 0), e + V(0, 0, .16), .017, .0, 3)
            lathe([(.0, -.03), (.040, -.03), (.050, 0), (.040, .03), (.0, .03)], 'wood_dark', (0, .4, 0, .8), dense=.010, lo_segs=5, center=(e[0], e[1]), shake=0) if False else None
            plank(e + V(0, 0, .02), e + V(0, 0, .19), .070, .050, up=(1, 0, 0), tone=.1, segs=1, chips=.2, split=0, **DARK)
    # the hatch behind the mast
    hx = -1.45
    for s in (-1, 1):
        plank((hx - .56, s * .46, DECK + .075), (hx + .56, s * .46, DECK + .075), .075, .150, tone=rnd(.2), segs=1, chips=.4, split=.4, **DARK)
        plank((hx + s * .54, -.49, DECK + .075), (hx + s * .54, .49, DECK + .075), .075, .150, tone=rnd(.2), segs=1, chips=.4, split=.4, **DARK)
    for i in range(5):
        y = (i - 2) * .185
        plank((hx - .55, y, DECK + .165 + rnd(.004)), (hx + .55, y, DECK + .165 + rnd(.004)), .176, .036, tone=rnd(.5), age=.45, wear=.9, chips=.4, segs=1, split=.6, kind='deck')
    q = np.linspace(0, TAU * 1.0, 40, endpoint=False)
    sweep(np.stack([hx + .30 + .055 * np.cos(q), .055 * np.sin(q), 0 * q + DECK + .195], 1), .010, 'iron', sides=4, dense=8, closed=True, low_every=8, par=(0, .5, 0, .8))
    # the tiller and the rudder
    r = float(top(-1.0)) * K
    plank((-X - .085, 0, .10), (-X - .110, 0, r + .10), .300, .060, up=(0, 1, 0), tone=.0, segs=2, split=.6, shape=lambda t: np.interp(t, (0, .45, .62, 1), (1.1, 1.0, .52, .46)), rows=(.45, .62), **DARK)
    sweep(np.stack([-X - .13 + 1.25 * t, 0 * t, r + .08 - .10 * t ** 2], 1), .036 - .012 * t, 'wood_dark', sides=6, dense=18, low_every=30, par=(.2, .3, 0, 1.0))
    # a coil of rope before the mast and one on the stem's knee
    for x, y, r0, turns in ((1.55, -.32, .20, 5), (-2.55, .42, .15, 4)):
        a = np.linspace(0, TAU * turns, 46 * turns)
        k = a / TAU
        rad = r0 - .012 * (k % 2)
        sweep(np.stack([x + rad * np.cos(a), y + rad * np.sin(a), DECK + .022 + .034 * k], 1), .020, 'rope', sides=4, dense=9, strands=3, twist=80, low_every=6)


def rowboat():
    yard.row_boat()


def wide_():
    home.GRID = 9.0
    lay(BOATS)


BOATS = ['cog', 'rowboat']
home.OTHER.update({n: globals()[n] for n in BOATS})


def things_(old):
    P = copy.deepcopy(old)
    warm = {'fresh': ('#49301f', '#7a5133', '#a3754c'), 'old': ('#5a3c27', '#86603f', '#ac8662'), 'moss': 0, 'mud': 0}
    P['hull'] = P['sheer'] = ('wood', warm)
    P['wood'] = P['board'] = ('wood', {**warm, 'fresh': ('#56331d', '#8d5931', '#b67d4c')})
    P['deck'] = ('wood', {'fresh': ('#5a3821', '#94613a', '#bb8656'), 'old': ('#64472f', '#927050', '#b79775'), 'moss': 0, 'mud': .1})
    P['wood_dark'] = P['pole'] = ('wood', {'fresh': ('#2c190f', '#4f301d', '#74492d'), 'old': ('#3a281b', '#614833', '#836750'), 'moss': 0, 'mud': 0})
    P['sail'] = ('cloth', {'tones': ('#a2937a', '#d6c9ae', '#f3ead6'), 'stained': .10, 'soil': .15})
    P['rope'] = ('rope', {})
    return {'boats': {'make': wide_, 'poses': poses(BOATS), 'seed': 233, 'step': .010, 'cage': .022, 'reach': .058, 'floor': False, 'paint': P, 'smooth': 48, 'shade': .35, 'half': True, 'tile': 2048}}
