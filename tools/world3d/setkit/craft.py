"""Trade stations put into a set WITH their cells, their craft and the cell in front of them (the owner, 30 December 2026: ovens in taverns, castles, manors and the
terrace villa; a tanning rack and a cutting table for the tailor). The stations themselves are modelled in tools/world3d/fine/stations.py and stations_b.py
and lie in models_light/all.blend as st_<name>: place('st_oven', ...) or bring.own(S, 'st_anvil', ...) puts one down by itself."""
import math
import numpy as np
from . import core as core_
from .build import beam, flat, turned
from .core import M, PARTS, R, WARM, lamp, part
from .models import FACING, place

OAK = M.oak.tinted(.86, .66, .50)


def _same_dice(fn):
    """A station added to a finished building leaves the chance of everything drawn after it as it was."""
    import functools

    @functools.wraps(fn)
    def same(*a, **k):
        was = R.getstate()
        R.seed(fn.__name__)
        out = fn(*a, **k)
        R.setstate(was)
        return out
    return same


def mark(S, craft, of, tag=None, use=None, floor=0, way=None):
    """A piece that stands there already (the last one with the tag `of`) becomes a working station: its craft, and the cell one works from."""
    e = next(e for e in reversed(S.floors[floor]['furniture']) if e['tag'] == of)
    (x, z), (w, d) = e['cell'], e['size']
    a, b = {'S': (0, 1), 'N': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[way or e['facing']]
    use = use or ((x + w // 2) if not a else x + w if a > 0 else x - 1, (z + d // 2) if not b else z + d if b > 0 else z - 1)
    e.update(tag=tag or of, role='workstation', craft=craft, use=list(use))


def at_(draw, x, h, z, way='S', scale=1.0):
    """What draw() makes round the origin, carried to (x, h, z), its front looking `way`."""
    was, told = {n: len(p.v) for n, p in PARTS.items()}, len(core_.THINGS)
    core_._last[0] = None                                   # (a thing of its own for set_fit.py)
    draw()
    T = turned(FACING.get(way, way)).T
    for n, p in PARTS.items():
        for q in range(was.get(n, 0), len(p.v)):
            p.v[q] = np.asarray(p.v[q], float) * scale @ T + np.array((x, h, z))
            if q in p.nor:
                p.nor[q] = np.asarray(p.nor[q], float) @ T
    core_._last[0] = None
    seen = [t for t in core_.THINGS[told:]]
    if seen:                                                 # what it is made of counts as one thing, where it stands now
        lo, hi = np.min([t[5] for t in seen], 0), np.max([t[6] for t in seen], 0)
        q = np.array([(a, b, d) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for d in (lo[2], hi[2])]) * scale @ T + np.array((x, h, z))
        told_ = seen[0]
        told_[1], told_[2], told_[5], told_[6] = 'station', getattr(draw, 'what', draw.__name__), q.min(0), q.max(0)
        core_.WHERE[told] = sum(core_.WHERE[told:], [])
        del core_.THINGS[told + 1:], core_.WHERE[told + 1:]
    return lambda a, b, d: tuple(np.array((a, b, d), float) * scale @ T + np.array((x, h, z)))


# ---- the bread oven: 1.80 wide (its peel stands .15 further out on the right), 1.30 deep, its dome 1.55 high ------------------------
def oven(flue=0.0):
    """The oven of fine/stations.py, its fire painted in its mouth. flue: how high its hood goes (0: none)."""
    place('st_oven', 0, 0, 0)
    if flue:
        back, lime = -.66, M.plaster.tinted(1.55, 1.40, 1.18)
        flat([(-.42, 1.44, -.02), (.42, 1.44, -.02), (.28, flue, -.22), (-.28, flue, -.22)], lime.tinted(.82, .80, .76))
        beam((-.47, 1.50, .0), (.47, 1.50, .0), .16, .10, OAK.tinted(.78, .74, .70), sag=0)
        for s in (1, -1):
            b = [(s * .42, 1.44, -.02), (s * .42, 1.44, back), (s * .28, flue, back), (s * .28, flue, -.22)]
            flat(b[::s], lime.tinted(.78, .75, .70))


@_same_dice
def station_oven(S, x, z, way='S', h=0.0, floor=0, scale=1.0, flue=0.0, cell=None, size=None, use=None, power=1.0, group='A'):
    """The oven with its cells, its fire and its light."""
    with part('in_furniture'):
        draw = lambda: oven((flue - h) / scale if flue else 0.0)
        draw.what = 'oven'
        go = at_(draw, x, h, z, way, scale)
    way_ = np.array(go(0, 0, 1)) - np.array(go(0, 0, 0))
    way_ = tuple(way_ / np.linalg.norm(way_))
    lamp(group, go(0, 1.06, .62), 20 * power, WARM, .10, always=True)
    lamp(group, go(0, 1.10, .66), 150 * power, WARM, .5, 'AREA', to=(way_[0], .10, way_[2]), note=False)
    lamp(group, go(0, 1.5, 1.7), 70 * power, WARM, .6, note=False)
    S.fx('embers', go(0, .92, .52))
    _cells(S, 'oven', x, z, (1.72 * scale, 1.36 * scale), way, floor, cell, size, use, 'baking')
    return go


# ---- the hand mill, the tanner's rack, the tailor's table ------------------------------------------------------------------------
@_same_dice
def station_quern(S, x, z, way='S', h=0.0, floor=0, scale=1.0, cell=None, use=None):
    with part('in_furniture'):
        place('st_quern', x, h, z, way, scale=scale)
    _cells(S, 'quern', x, z, (.7 * scale, .66 * scale), way, floor, cell, None, use, 'baking')


@_same_dice
def station_tanning(S, x, z, way='S', h=0.0, floor=0, scale=1.0, cell=None, size=None, use=None):
    with part('in_furniture'):
        place('st_tanning_rack', x, h, z, way, scale=scale)
    _cells(S, 'tanning_rack', x, z, (1.5 * scale, .95 * scale), way, floor, cell, size, use, 'tailoring')


@_same_dice
def station_cutting(S, x, z, way='S', h=0.0, floor=0, scale=1.0, cell=None, size=None, use=None):
    with part('in_furniture'):
        place('st_cutting_table', x, h, z, way, scale=scale)
    _cells(S, 'cutting_table', x, z, (1.84 * scale, .86 * scale), way, floor, cell, size, use, 'tailoring')


# ---- the cells ------------------------------------------------------------------------------------------------------------------
def _cells(S, tag, x, z, wd, way, floor, cell, size, use, craft):
    w, d = wd if way in 'NS' else wd[::-1]
    span = lambda m, s: (int(np.floor(m - s / 2 + .34)), int(np.floor(m + s / 2 - .34))) if s > .9 else (int(np.floor(m)),) * 2
    (x0, x1), (z0, z1) = span(x, w), span(z, d)
    if cell:
        (x0, z0), (a, b) = cell, size or (1, 1)
        x1, z1 = x0 + a - 1, z0 + b - 1
    a, b = {'S': (0, 1), 'N': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[way]
    use = use or ((x0 + x1) // 2 if not a else x1 + 1 if a > 0 else x0 - 1, (z0 + z1) // 2 if not b else z1 + 1 if b > 0 else z0 - 1)
    S.piece(tag, (x0, z0), (x1 - x0 + 1, z1 - z0 + 1), way, 'workstation', use, None, craft, floor, (x, z))


@_same_dice
def seat(S, cell, way, h=0.0, floor=0, off=(0, 0)):
    """The chair in front of a loom or a spinning wheel (the owner, 30 December: every one of them, for the hero or the townsfolk to sit on). way: where it looks."""
    from .furniture import chair
    chair(S, cell, way, h, floor, off)
