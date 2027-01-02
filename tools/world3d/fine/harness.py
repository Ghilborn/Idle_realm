"""What a horse wears between the shafts of a wagon (S4-06), cut to the game's own horse (assets/hero3d/horse/horse.glb, in its own metres: z up, its head towards -y):
a padded collar with its two iron-bound hames, a pad on the back with the girth and the loops that hold the shafts, the breeching round its quarters, a halter.
Tile 'harness'. The lists OF are the outline of its body where each lies, every 15 degrees from the top round (a cut through the model)."""
import copy
import math
import numpy as np
from shapes import *
import home
import shapes
from home import V, lay, poses
from small import TAU

COLLAR = [.262, .250, .222, .190, .180, .182, .186, .190, .196, .206, .218, .226, .230]  # (the mane left out; half of it: its other side is the same)
GIRTH = [.338, .334, .301, .277, .268, .269, .278, .303, .320, .337, .346, .349, .348]
HIPS = [.303, .315, .320, .321, .311, .309, .297]
BREECH = [.389, .440, .440, .405, .342, .294, .270]
BREAST = [.585, .560, .474, .364, .292, .271, .281]
NOSE = [.083, .082, .073, .067, .063, .061, .068, .073, .080, .085, .088, .090, .091]
POLL = [.160, .158, .150, .140, .130, .121, .108]


def round_(half, c, n, up, more, m=72, to=180.0):
    """Points round the body at `more` from its skin, and which way each looks: a closed ring, or from -to to +to degrees from the top."""
    c, n, up = np.array(c, float), unit(np.array(n, float)), np.array(up, float)
    up = unit(up - n * (up @ n))
    side = np.cross(up, n)
    a = np.linspace(-to, to, m, endpoint=to < 180.0)
    r = np.interp(np.abs(a), np.arange(len(half)) * 15.0, half)
    for _ in range(3):
        k = np.pad(r, 2, mode='wrap' if to >= 180.0 else 'edge')
        r = (k[:-4] + 2 * k[1:-3] + 3 * k[2:-2] + 2 * k[3:-1] + k[4:]) / 9
    a = np.radians(a)
    out = side * np.sin(a)[:, None] + up * np.cos(a)[:, None]
    more = np.interp(np.abs(np.degrees(a)), *more) if isinstance(more, tuple) else more
    return c + out * (r + more)[:, None], out


def belt(p, o, wide=.045, thick=.007, kind='leather_dark', every=4, stitched=True, tone=0.0):
    """A strap of leather along points, its edges rounded, sewn along both."""
    p, o = np.asarray(p, float), unit(np.asarray(o, float))
    t = unit(np.gradient(p, axis=0))
    s = np.cross(t, o)
    prof = [(-1, -.003), (-1, thick * .6), (-.93, thick), (-.84, thick * .96), (-.80, thick * .80), (-.76, thick * .96), (-.3, thick * 1.04), (.3, thick * 1.04), (.76, thick * .96), (.80, thick * .80), (.84, thick * .96), (.93, thick), (1, thick * .6), (1, -.003)]

    def ribbon(idx, q):
        return np.concatenate([[p[i] + s[i] * u * wide / 2 + o[i] * h for u, h in q] for i in idx])
    v = ribbon(range(len(p)), prof)
    f = grid(len(p), len(prof))
    n = np.cross(v[f[4][1]] - v[f[4][0]], v[f[4][3]] - v[f[4][0]]) @ o[0]
    along = np.repeat(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]), len(prof))
    put(kind, v + np.repeat(o, len(prof), 0) * (.0008 * noise(v * 60))[:, None], f if n > 0 else [q[::-1] for q in f], np.stack([along, np.tile([q[0] * wide for q in prof], len(p)), np.zeros(len(v))], 1) + rnd(20), (tone + rnd(.15), .5, 0, .8))
    idx = list(range(0, len(p) - 1, every)) + [len(p) - 1]
    f = grid(len(idx), 4)
    low(ribbon(idx, [(-1, -.003), (-1, thick), (1, thick), (1, -.003)]), f if n > 0 else [q[::-1] for q in f])


def buckle(p, t, o, wide):
    """A frame of brass on a strap that runs along t and looks along o."""
    p, t, o = np.array(p, float), unit(np.array(t, float)), unit(np.array(o, float))
    s = np.cross(t, o)
    a = np.linspace(0, TAU, 24, endpoint=False)
    q = lambda a, e: np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e
    c = p + o * .010 + s * (q(a, .5) * wide * .66)[:, None] + t * (q(a - math.pi / 2, .5) * wide * .48)[:, None]
    sweep(c, .0052, 'brass_nail', sides=4, dense=8, closed=True, low_every=4, par=(.1, .5, 0, .9), rough=.0003)
    sweep(np.stack([p + o * .012 - t * wide * .48, p + o * .014 + t * wide * .46]), .0035, 'brass_nail', sides=3, dense=6, par=(.1, .5, 0, .9), rough=.0002, make_low=False)


def eye(p, n, r=.030, thick=.0065, kind='iron'):
    p, n = np.array(p, float), unit(np.array(n, float))
    u = unit(np.cross(n, (0.13, .2, 1.0)))
    w = np.cross(n, u)
    a = np.linspace(0, TAU, 22, endpoint=False)
    sweep(p + u * (np.cos(a) * r)[:, None] + w * (np.sin(a) * r)[:, None], thick, kind, sides=4, dense=8, closed=True, low_every=4, par=(0, .5, 0, .9), rough=.0003)


C, CN = (0, -.84, 1.40), (0, -1, .42)


def collar():
    """Straw under leather: thick at the shoulders, thin at the top, with the hames in the groove before it and a strap over their heads."""
    thick = ((0, 40, 110, 150, 180), (.030, .046, .060, .058, .050))
    p, o = round_(COLLAR, C, CN, (0, 0, 1), ((0, 40, 110, 150, 180), (.022, .034, .046, .046, .038)), m=76)
    a = np.abs(np.linspace(-180, 180, 76, endpoint=False))
    sweep(p, np.interp(a, *thick), 'leather', sides=8, dense=26, closed=True, low_every=4, par=(-.1, .5, 0, .8), rough=.0030)
    p2, o = round_(COLLAR, np.array(C) + unit(np.array(CN, float)) * .046, CN, (0, 0, 1), ((0, 40, 110, 150, 180), (.030, .046, .062, .060, .048)), m=76)
    sweep(p2, np.interp(a, *thick) * .55, 'leather_dark', sides=6, dense=16, closed=True, low_every=4, par=(.1, .5, 0, .8), rough=.0015)
    for s in (-1, 1):  # the hames: two bent timbers, their ends standing up over the neck, shod with iron
        h, o = round_(COLLAR, np.array(C) + unit(np.array(CN, float)) * .060, CN, (0, 0, 1), ((0, 14, 40, 110, 150, 180), (.130, .100, .076, .098, .094, .070)), m=181)
        b = np.linspace(-180, 180, 181, endpoint=False)
        k = (b * s > 9) & (b * s < 168)
        q = h[k][:: 1 if s > 0 else -1]
        q[0] += (s * .012, .010, .050)
        sweep(q, np.interp(np.linspace(0, 1, len(q)), (0, .05, .2, .8, 1), (.013, .018, .021, .021, .013)), 'wood_dark', sides=6, dense=12, low_every=9, par=(.3, .4, 0, .9), rough=.0010)
        eye(q[0] + np.array((0, 0, .012)), (s * .2, 1, 0), .012, .010, 'brass_nail')
        i = int(len(q) * .58)  # where the traces pull
        eye(q[i] + np.array((s * .030, .014, 0)), (0, .3, 1), .034, .0075)
        i = int(len(q) * .30)  # the reins run through these
        eye(q[i] + np.array((s * .024, -.006, .012)), (0, 1, .2), .023, .0050, 'brass_nail')
    b = np.linspace(-150, 150, 2)
    t, o = round_(COLLAR, np.array(C) + unit(np.array(CN, float)) * .066, CN, (0, 0, 1), .108, m=14, to=16)
    belt(t, o, .030, .006)


def back_pad():
    """On the back behind the withers: a stuffed pad, a strap over it and down under the belly, a loop on each side for the shaft."""
    c = (0, -.36, 1.2)
    p, o = round_(GIRTH, c, (0, 1, 0), (0, 0, 1), .020, m=40, to=62)
    belt(p, o, .155, .020, 'leather', every=4)
    p, o = round_(GIRTH, c, (0, 1, 0), (0, 0, 1), .034, m=30, to=70)
    belt(p, o, .060, .008, every=3)
    p, o = round_(GIRTH, c, (0, 1, 0), (0, 0, 1), .012, m=96)
    p, o = np.concatenate([p, p[:1]]), np.concatenate([o, o[:1]])
    belt(p, o, .062, .008, every=5)
    for s in (-1, 1):
        q = np.array((s * .335, -.36, 1.055))  # the loop, hanging from the pad at the flank: its shaft runs along y
        a = np.linspace(.3, TAU + .3, 30)
        belt(q + np.stack([np.cos(a) * .052, 0 * a, np.sin(a) * .062], 1), np.stack([np.cos(a), 0 * a, np.sin(a)], 1), .050, .009, every=4)
        p, o = round_(GIRTH, c, (0, 1, 0), (0, 0, 1), .030, m=90, to=92)
        k = slice(0, 24) if s < 0 else slice(66, 90)
        belt(p[k], o[k], .042, .008, every=4)
        m = 12 if s < 0 else 78
        buckle(p[m] + o[m] * .006, p[m + 1] - p[m], o[m], .046)
        j = 34 if s < 0 else 56
        eye(p[j] + o[j] * .022, (0, 1, 0), .020, .0045, 'brass_nail')
    eye((0, -.37, 1.2 + .338 + .058), (1, 0, 0), .020, .0050, 'brass_nail')


def breeching():
    """Round the quarters, so that the horse can hold the wagon back: a broad strap, held up by two that lie over the croup."""
    c = (0, .30, 1.14)
    p, o = round_(BREECH, c, (0, 0, 1), (0, 1, 0), .012, m=70, to=90)
    ends = []
    for s in (-1, 1):  # on to the loops of the pad
        e = p[0] if p[0][0] * s > 0 else p[-1]
        ends.append(np.stack([np.linspace(e[0], s * .345, 14), np.linspace(e[1], -.33, 14), np.linspace(1.14, 1.06, 14) - .012 * np.sin(np.linspace(0, math.pi, 14))], 1)[1:])
    if p[0][0] > 0:
        whole = np.concatenate([ends[1][::-1], p, ends[0]])
    else:
        whole = np.concatenate([ends[0][::-1], p, ends[1]])
    n = len(ends[0])
    out = np.concatenate([np.tile(o[0], (n, 1)), o, np.tile(o[-1], (n, 1))])
    belt(whole, out, .062, .010, every=4)
    for y, to in ((.34, 96), (.56, 88)):
        p, o = round_(HIPS, (0, y, 1.27 if y < .5 else 1.25), (0, 1, 0), (0, 0, 1), .012, m=50, to=to)
        belt(p, o, .034, .007, every=4)
        for i, j in ((7, 8), (42, 43)):
            buckle(p[i] + o[i] * .004, p[j] - p[i], o[i], .036)
    q = np.stack([0 * np.linspace(0, 1, 20), np.linspace(-.30, .56, 20), np.interp(np.linspace(-.30, .56, 20), (-.30, -.1, .1, .34, .56), (1.566, 1.552, 1.572, 1.592, 1.572))], 1)
    belt(q, np.tile((0, 0, 1.0), (20, 1)), .034, .007, every=3)


def halter():
    """A band round the nose and one behind the ears, two cheek straps between, a ring under the chin for the rope."""
    nose, n_out = round_(NOSE, (0, -1.50, 1.60), (0, -.75, -.66), (0, -.66, .75), .008, m=44)
    nose, n_out = np.concatenate([nose, nose[:1]]), np.concatenate([n_out, n_out[:1]])
    belt(nose, n_out, .026, .006, every=4)
    poll, p_out = round_(POLL, (0, -1.27, 1.79), (0, -.5, -.86), (0, -.86, .5), .008, m=44, to=0.1)
    for s in (-1, 1):
        a = np.array((s * .071, -1.487, 1.598))
        b = np.array((s * .118, -1.30, 1.72))
        m = np.array((s * .112, -1.385, 1.655))
        t = np.linspace(0, 1, 16)[:, None]
        belt((1 - t) ** 2 * a + 2 * t * (1 - t) * m + t ** 2 * b, np.tile((s, -.15, .05), (16, 1)), .024, .006, every=3)
        # from there up behind the ear and over
        t = np.linspace(0, 1, 18)
        q = np.stack([s * np.interp(t, (0, .35, .7, 1), (.118, .116, .082, .0)), np.interp(t, (0, .35, .7, 1), (-1.30, -1.235, -1.195, -1.180)), np.interp(t, (0, .35, .7, 1), (1.72, 1.80, 1.882, 1.905))], 1)
        for _ in range(3):
            q[1:-1] = (q[:-2] + q[1:-1] * 2 + q[2:]) / 4
        belt(q, np.stack([s * np.cos(t * 1.5), .35 + 0 * t, np.sin(t * 1.5)], 1), .024, .006, every=3)
        buckle(b + np.array((s * .008, 0, .01)), (0, .5, .8), (s, 0, 0), .026)
        g = np.stack([s * np.interp(t, (0, .6, 1), (.118, .070, 0)), np.interp(t, (0, .6, 1), (-1.30, -1.245, -1.235)), np.interp(t, (0, .6, 1), (1.70, 1.585, 1.560))], 1)
        belt(g, np.stack([s * np.cos(t * 1.5), .2 + 0 * t, -np.sin(t * 1.5)], 1), .022, .006, every=3)
    eye((0, -1.445, 1.520), (1, 0, 0), .020, .0045)


def trace():
    """One of the two straps by which it pulls: 1 long along -y from nought, sagging a little; the game draws it out between collar and wagon."""
    t = np.linspace(0, 1, 40)
    p = np.stack([0 * t, -t, -.020 * np.sin(t * math.pi)], 1)
    belt(p, np.tile((1.0, 0, 0), (40, 1)), .040, .012, every=8)
    belt(p[::-1] + np.array((-.004, 0, 0)), np.tile((-1.0, 0, 0), (40, 1)), .040, .008, every=8)


SET = ['collar', 'back_pad', 'breeching', 'halter', 'trace']
home.OTHER.update({'trace': trace, 'collar': collar, 'back_pad': back_pad, 'breeching': breeching, 'halter': halter})


def make():
    home.GRID = 4.0
    lay(SET)


def things_(old):
    return {'harness': {'make': make, 'poses': poses(SET), 'seed': 263, 'step': .006, 'cage': .014, 'reach': .040, 'floor': False, 'paint': {**copy.deepcopy(old), **{k: home.PAINT[k] for k in ('brass_nail', 'iron')}, 'leather': ('leather', {'tones': ('#22110a', '#432415', '#653a22')}), 'leather_dark': ('leather', {'tones': ('#170b06', '#2b170d', '#452716')})}, 'smooth': 48, 'shade': .35, 'half': True, 'tile': 2048}}
