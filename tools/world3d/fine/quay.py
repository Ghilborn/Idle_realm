"""Where the harbour's pier meets the land (S5-08): the ramp its boards come down on, a gate of two posts with a carved board, and the quay of cut stone along a street at the water:
tile 'quay'. The pier runs along x, out to sea at +x. z = 0 is the top of the deck for the ramp and the gate (the ground lies GROUND under it), the ground for the quay."""
import copy
import math
import numpy as np
from shapes import *
import shapes
import home
import small
from home import V, at, rot, lay, poses
from small import sculpt, block, mixc, soft, TAU

GROUND = -.36


def pier_ramp():
    """One cell wide, one and a half long: the last two boards of the deck, four that go down, a row of flags at their foot."""
    for x in (.375, .125):
        plank((x, -.515 - rnd(.018), -.035), (x, .515 + rnd(.018), -.035), .238, .062, tone=rnd(.55), age=.8, wear=1.0, chips=.7, split=.9, segs=2, kind='deck')
        for y in (-.40, .40):
            for k in (-1, 1):
                nail((x + k * .062, y + rnd(.02), -.002), (0, 0, 1), .017, 'nail')
    a = math.atan2(-GROUND - .045, 1.0)
    u, n = V(-math.cos(a), 0, -math.sin(a)), V(-math.sin(a), 0, math.cos(a))
    L = 1.03
    for i in range(4):
        c = u * (L * (i + .5) / 4) - n * .035
        plank(c - V(0, .515 + rnd(.02), 0), c + V(0, .515 + rnd(.02), 0), L / 4 - .012, .062, up=n, tone=rnd(.55), age=.9, wear=1.0, chips=.8, split=.9, segs=2, kind='deck')
        for y in (-.40, .40):
            for k in (-1, 1):
                nail(c + V(0, y, 0) + u * k * .062 + n * .032, n, .017, 'nail')
        if i < 4:  # a batten for the foot
            e = u * (L * (i + .5) / 4) + n * .008
            plank(e - V(0, .40, 0), e + V(0, .40, 0), .045, .022, up=n, tone=.2, age=.7, wear=1.0, chips=.5, split=.3, segs=1, kind='post')
    for s in (-1, 1):  # what carries it, seen at the sides
        plank(V(.50, s * .47, -.150), V(0, s * .47, -.150), .085, .165, tone=-.1, age=.8, wear=.8, chips=.5, split=.6, segs=1, kind='post')
        plank(V(.02, s * .47, -.150), u * (L - .10) + V(0, s * .47, -.055), .085, .165, up=n, tone=-.1, age=.8, wear=.8, chips=.5, split=.6, segs=1, kind='post')
    y = -.50
    for i, w in enumerate((.36, .29, .35)):
        lo = y + w / 2
        y += w
        c = V(-1.155 + rnd(.012), lo, GROUND - .045)
        s0 = rnd(30)
        sculpt(lambda q, c=c, w=w, s0=s0: block(q, c, (.140, w / 2 - .008, .075), .024) + .010 * noise(q * 9 + s0) + .004 * noise(q * 30), c - V(.18, w / 2 + .03, .11), c + V(.18, w / 2 + .03, .11), 'quay', (rnd(.5), 0, 0, .8), 40, .008)


def gate_post():
    """3.34 high over the deck, down into the ground, shod with iron, a brace on its inner side (+y)."""
    plank((0, 0, -.62), (0, 0, 3.06), .225, .225, up=(0, 1, 0), tone=-.05, age=.7, wear=1.0, chips=.7, split=.9, segs=5, kind='post')
    plank((0, 0, 3.05), (0, 0, 3.12), .300, .300, up=(0, 1, 0), tone=.10, age=.7, wear=1.0, chips=.6, split=.4, segs=1, kind='post')
    plank((0, 0, 3.12), (0, 0, 3.2), .225, .225, up=(0, 1, 0), tone=.05, age=.7, wear=1.0, chips=.6, split=.4, segs=1, kind='post', taper=.50)
    for z, h in ((-.30, .20), (2.06, .07)):
        plank((0, 0, z), (0, 0, z + h), .250, .250, up=(0, 1, 0), tone=0, kind='iron', chips=.1, split=0, segs=1, r=.008, bend=(0, 0))
        for k in range(4):
            c, s = math.cos(k * TAU / 4), math.sin(k * TAU / 4)
            for e in (-.07, .07):
                nail((c * .126 - s * e, s * .126 + c * e, z + h / 2), (c, s, 0), .018, 'iron')
    plank((0, .09, 2.24), (0, .60, 2.8), .110, .095, up=(1, 0, 0), tone=.1, age=.7, wear=.9, chips=.6, split=.6, segs=2, kind='post', bend=(0, -.03))
    a = np.linspace(0, TAU * 4, 90)
    q = np.clip(1.24 * np.stack([np.cos(a), np.sin(a)], 1), -1, 1)
    sweep(np.stack([q[:, 0] * .132, q[:, 1] * .132, 2.8 + .034 * a / TAU], 1), .0175, 'rope', sides=3, dense=8, strands=3, twist=110, low_every=9)


def gate_beam():
    """From post to post, three and a half cells apart: it is drawn as long as the pier is wide."""
    plank((0, -2.05, 2.9), (0, 2.05, 2.9), .185, .215, up=(0, 0, 1), tone=.0, age=.7, wear=1.0, chips=.7, split=.8, segs=5, kind='post', bend=(0, .015))


def gate_sign():
    """A board on two irons under the beam, an anchor carved and gilded on it, towards the land (-x) and towards the sea."""
    for s in (-1, 1):
        plank((0, s * .40, 2.46), (0, s * .40, 2.82), .030, .022, up=(1, 0, 0), kind='iron', chips=.1, split=0, segs=1, r=.006, bend=(0, 0))
    for i in range(3):
        plank((0, -.60, 2.1 + i * .155), (0, .60, 2.1 + i * .155), .050, .150, tone=rnd(.4), age=.45, wear=.9, chips=.6, split=.6, segs=1, kind='board')
    for s in (-1, 1):
        plank((0, s * .615, 2), (0, s * .615, 2.5), .075, .055, up=(1, 0, 0), tone=-.1, age=.5, wear=.9, chips=.5, split=.4, segs=1, kind='post')
    c = 2.24
    for x in (-.034, .034):
        k = dict(sides=4, dense=12, low_every=6, par=(.1, .3, 0, .8), rough=.001)
        t = np.linspace(0, 1, 20)
        sweep(np.stack([0 * t + x, 0 * t, c - .150 + .27 * t], 1), .018, 'gilt', **k)
        a = np.linspace(math.radians(205), math.radians(335), 24)
        sweep(np.stack([0 * a + x, .150 * np.cos(a), c - .000 + .150 * np.sin(a)], 1), .018, 'gilt', **k)
        sweep(np.stack([0 * t + x, -.085 + .17 * t, 0 * t + c + .085], 1), .014, 'gilt', **k)
        a = np.linspace(0, TAU, 20, endpoint=False)
        sweep(np.stack([0 * a + x, .030 * np.cos(a), c + .142 + .030 * np.sin(a)], 1), .010, 'gilt', closed=True, **k)
        for s in (-1, 1):
            plank((x, s * .108, c - .075), (x, s * .172, c - .030), .060, .026, up=(1, 0, 0), kind='gilt', chips=.1, split=0, segs=1, r=.008, taper=.4, bend=(0, 0))


def _wall(cuts, seed, ring=False):
    """One cell of quay along x, the water at -y. cuts: where its coping stones part."""
    def stones(xs, y0, y1, z0, z1, tone, n, mossy=0.0):
        for a, b in zip(xs, xs[1:]):
            c = V((a + b) / 2, (y0 + y1) / 2 + rnd(.008), (z0 + z1) / 2 + rnd(.006))
            h = V((b - a) / 2 - .006, (y1 - y0) / 2, (z1 - z0) / 2)
            s0 = rnd(50)
            sculpt(lambda q: block(q, c, h, .030) + .016 * noise(q * 5 + s0) + .008 * noise(q * 13 + s0) + .0035 * noise(q * 34), c - h - .04, c + h + .04, 'quay', (tone + rnd(.35), 0, 0, .8), n, .0115)
    stones(cuts, -.19, .19, -.17, .060, .30, 60)
    stones([-.5, -.12, .30, .5], -.150, .10, -.42, -.175, -.10, 26)
    stones([-.5, .10, .5], -.165, .10, -.72, -.425, -.35, 24)
    if ring:
        plank((.20, -.21, -.04), (.20, -.21, .02), .070, .030, up=(0, 1, 0), kind='iron', chips=.1, split=0, segs=1, r=.006, bend=(0, 0))
        a = np.linspace(0, TAU, 30, endpoint=False)
        sweep(np.stack([.20 + .075 * np.cos(a), -.235 - .02 * np.cos(a), -.10 + .075 * np.sin(a)], 1), .014, 'iron', sides=5, dense=9, closed=True, low_every=4, par=(0, .5, 0, .8))


def quay_a():
    _wall([-.5, .06, .5], 1)


def quay_b():
    _wall([-.5, -.10, .5], 2, True)


def quay_corner():
    """The round-shouldered stone where two sides of the quay meet, and at its ends."""
    s0 = 17.
    sculpt(lambda q: block(q, V(0, 0, -.30), (.215, .215, .385), .060) + .018 * noise(q * 5 + s0) + .008 * noise(q * 14 + s0) + .0035 * noise(q * 34), (-.28, -.28, -.74), (.28, .28, .16), 'quay', (.15, 0, 0, .8), 90, .0115)


QUAY = ['pier_ramp', 'gate_post', 'gate_beam', 'gate_sign', 'quay_a', 'quay_b', 'quay_corner']


def wide_():
    home.GRID = 4.4
    lay(QUAY)


home.OTHER.update({n: globals()[n] for n in QUAY})


def things_(dock):
    P = copy.deepcopy(dock)
    P['quay'] = ('stone', {'tones': ('#6b655a', '#9b9384', '#c4bba8'), 'moss': .35})
    P['gilt'] = ('iron', {'rust': 0, 'tones': ('#5d4317', '#a37b2c', '#dcb45e'), 'bright': .6})
    P['board'] = ('wood', {'fresh': ('#2a3b40', '#3f5a61', '#6f8c90'), 'old': ('#34474a', '#56706f', '#839995'), 'moss': 0, 'mud': 0})
    return {'quay': {'make': wide_, 'poses': poses(QUAY), 'seed': 241, 'step': .008, 'cage': .022, 'reach': .058, 'floor': False, 'paint': P, 'smooth': 48, 'shade': .35, 'half': True, 'tile': 2048}}
