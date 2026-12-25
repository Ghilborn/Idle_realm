"""What street.py and street_things.py build with: the old kit's colours, its sculpted faces, turned things, rings; LOW[0] = the second level."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit'), os.path.join(HERE, '..')]
import numpy as np
import old_kit as old
from kit4_solid import Solid, box
from setkit.core import R, add, glow

LOW = [False]
WOOD, STONE = old.K_WOOD, old.K_STONE
# the old kit's own colours (kit3_props.py: PAL)
PAL = {'wood': '#5f3f29', 'woodd': '#3b2618', 'plank': '#684630', 'barrel': '#6a4630', 'iron': '#26231f', 'rope': '#9a8558', 'stone': '#8e877b',
       'stoned': '#6f695f', 'stonel': '#a8a092', 'slate': '#363f4d', 'water': '#3f6f86',
       'sack': '#a08a62', 'linen': '#d8d0bc', 'red': '#8f3a30', 'blue': '#4a6285', 'earth': '#33261a', 'coal': '#1c1a19', 'moss': '#5b6338', 'rust': '#7a4a34', 'spray': '#a9c4cf', 'grey': '#75675a', 'greyd': '#51453b', 'ember': '#e2622a'}


def c(name, tone=0.0):
    return old.wall3d.srgb_lin(PAL[name], tone)


def dice(spread=.12):
    return R.uniform(-spread, spread)


def surface(name, tone=0.0):
    return old.surface(c(name, tone), WOOD if name in ('wood', 'woodd', 'plank', 'barrel', 'grey', 'greyd') else STONE if name[:5] == 'stone' or name in ('moss', 'rust') else 0)


CALM = [old.CALM[1], old.CALM[2]]
SPAN = {old.LAYERS[n]['layer']: old.LAYERS[n]['span'] for n, _ in old.FACES.values()}


def lay(mat, points, o):
    """(along the grain, across it) in units -> the place in the material's picture, or its calm spot."""
    sp = SPAN.get(mat['layer'])
    return [(u / sp + o, v / sp + o * 1.7) if sp else CALM for u, v in points]


def turned(profile, x, y, mats, seg=15, inside=False, smooth=False, wave=None):
    """A turned thing with a flat side to each stave. profile: (radius, height); mats(row, side) -> material. wave: (share, turn), pushes the round out of round."""
    a = [(k + .5) * math.tau / seg for k in range(seg)]
    w = lambda t: 1 + wave[0] * math.sin(3 * t + wave[1]) if wave else 1
    v = [(x + r * w(t) * math.cos(t), z, -(y + r * w(t) * math.sin(t))) for r, z in profile for t in a]
    f, m, uv = [], [], []
    far = [0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        far.append(far[-1] + math.hypot(r1 - r0, z1 - z0))
    o = [R.random() for _ in range(seg)]
    for i in range(len(profile) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            q = [i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k]
            f.append(q[::-1] if inside else q)
            m.append(mats(i, k))
            w0, w1 = (profile[i + n][0] * math.pi / seg for n in (0, 1))
            p = [(far[i], -w0), (far[i], w0), (far[i + 1], w1), (far[i + 1], -w1)]
            uv += lay(m[-1], p[::-1] if inside else p, o[k])
    add(v, f, uv, m, smooth)


def disc(r, z, x, y, mat, seg=15):
    a = [(k + .5) * math.tau / seg for k in range(seg)]
    add([(x + r * math.cos(t), z, -(y + r * math.sin(t))) for t in a], [list(range(seg))], [CALM] * seg, mat)


def sector(r0, r1, a0, a1, z0, z1, rgb, bev=.012, n=2):
    """One stone of a ring."""
    out = [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(a0, a1, n + 1)]
    back = [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(a1, a0, n + 1)]
    return Solid((0, 0, (z0 + z1) / 2), np.eye(3), out + back, (z1 - z0) / 2, rgb, STONE, R.random() * 9, bev=bev)




def chip(bev):
    """The chipped edge of a piece of this size, none on the second level."""
    return 0.0 if LOW[0] else bev


def solids(items, near=.004):
    old.solids(items, near=near, bevel=.0055)


def ring(at, r, thick, mat, axis='y', seg=8):
    """An iron ring or a turn of rope, standing across `axis`."""
    seg, m = (5, 3) if LOW[0] else (seg, 4)
    v, f = [], []
    for i in range(seg):
        a = i * math.tau / seg
        for k in range(m):
            b = k * math.tau / m
            q = r + thick * math.cos(b)
            u, w, d = q * math.cos(a), q * math.sin(a), thick * math.sin(b)
            x, y, z = (u, d, w) if axis == 'y' else (d, u, w)
            v.append((at[0] + x, at[2] + z, -(at[1] + y)))
            f.append([i * m + k, i * m + (k + 1) % m, (i + 1) % seg * m + (k + 1) % m, (i + 1) % seg * m + k][::1 if axis == 'y' else -1])
    add(v, f, [CALM] * (4 * len(f)), mat, True)


PANE = glow('B', shown=(.24, .215, .19))  # glass outdoors: grey by day, amber while the lamps burn (set_lit.gdshader)


def ember(x, y, z, r):
    """A glowing coal: painted light, as in the owner's fire; the game adds its shine by night (things.json: lamps)."""
    v = [(x + r, z, -y), (x, z, -(y + r)), (x - r, z, -y), (x, z, -(y - r)), (x, z + r * .8, -y)]
    add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], [CALM] * 12, [surface('ember', t) for t in (.1, .35, -.2, .2)])


def rough(at, size, col, tone=0.0):
    """A broken stone: a slab with an uneven outline, tipped any way."""
    n = 4 if LOW[0] else 5
    t = R.uniform(0, 6.28)
    out = [(size * R.uniform(.42, .60) * math.cos(t + k * math.tau / n), size * R.uniform(.36, .52) * math.sin(t + k * math.tau / n)) for k in range(n)]
    a, b, d = R.uniform(-.5, .5), R.uniform(-.5, .5), R.uniform(0, 6.28)
    up = np.array((math.sin(a), math.sin(b), 1.0))
    up /= np.linalg.norm(up)
    u = np.cross((math.cos(d), math.sin(d), 0), up)
    u /= np.linalg.norm(u)
    return Solid(at, np.stack([u, np.cross(up, u), up]), out, size * R.uniform(.26, .40), c(col, dice(.14) + tone), STONE, R.random() * 9, bev=chip(size * .16))
