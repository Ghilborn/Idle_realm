"""For the halls of a castle: a column as high as the room, the crypt's sculpted pillar with longer drums, and the same one with a banner before it.
Life size, the front to -y. On one tile, 'castle_a'."""
import math
import numpy as np
from shapes import *
import home
from home import V, at, rot, lay, poses
import small
from small import sculpt, ell, mixc, soft
import tomb

TALLER = .62  # by so much more than the crypt's


def column():
    def low(q):
        z = q[:, 2]
        out = np.array(q, copy=True)
        out[:, 2] = np.where(z < .30, z, np.where(z < 1.15 + TALLER, .30 + (z - .30) * (.85 / (.85 + TALLER)), z - TALLER))
        return out
    was = tomb.sculpt

    def tall(f, lo, hi, kind, par, n, step):
        if kind != 'carved':
            return was(f, lo, hi, kind, par, n, step)
        was(lambda q: f(low(q)), lo, (hi[0], hi[1], hi[2] + TALLER), kind, lambda v: par(low(v)), 1500, .0080)
    tomb.sculpt = tall
    try:
        tomb.pillar()
    finally:
        tomb.sculpt = was


def column_banner():
    """Red cloth with a gold border and a gold sun, on a rod under the leaves; its end cut to a point."""
    column()
    top, foot, wide = 1.755, .78, .185

    def folds(x, z):
        t = np.clip((top - z) / (top - foot), 0, 1)
        return -.232 + (.006 + .016 * t) * np.sin(x * 34 + .9 * np.sin(z * 3)) + .010 * np.sin(x * 15 + 1) * t - .02 * t * (1 - t)

    def cloth_(q):
        x, y, z = q.T
        end = foot + .16 * np.abs(x) / wide
        d = np.maximum(np.maximum(np.abs(x) - wide, z - top), end - z)
        return np.maximum(d, np.abs(y - folds(x, z)) - .0065) * .8

    def col(v):
        x, _, z = v.T
        red = mixc(soft(noise(v * 7) + .4 * noise(v * 30), -.3, .5), (.17, .008, .012, 1), (.33, .020, .020, 1))
        edge = z - (foot + .16 * np.abs(x) / wide)
        rim = np.minimum(wide - np.abs(x), edge * .75)
        gold = ((rim > .014) & (rim < .030)) | (rim < .005)
        r, a = np.hypot(x, z - 1.36), np.arctan2(z - 1.36, x)
        sun = (r < .040) | ((r > .050) & (r < .070 + .034 * np.abs(np.cos(a * 6)) ** .7))
        bars = np.abs(np.abs(z - 1.36) - .185) < .007
        return mixc(((gold | sun | bars) & (z < top - .01)) * 1.0, red, (.50, .30, .085, 1))
    sculpt(cloth_, (-.21, -.30, .75), (.21, -.17, 1.78), 'gown', col, 330, .0055)

    def rod(q):
        x, y, z = q.T
        bar = np.maximum(np.hypot(y + .232, z - 1.762) - .0125, np.abs(x) - .225)
        knob = np.min([ell(q, (s * .235, -.232, 1.762), (.024, .022, .022)) for s in (-1, 1)], axis=0)
        arm = np.min([np.maximum(np.hypot(x - s * .10, z - 1.762) - .010, np.abs(y + .18) - .055) for s in (-1, 1)], axis=0)
        return np.min([bar, knob, arm], axis=0)
    sculpt(rod, (-.27, -.27, 1.72), (.27, -.11, 1.80), 'gilt', (.30, .165, .050, 1), 150, .0050)


CASTLE = ['column', 'column_banner']
home.OTHER.update({n: globals()[n] for n in CASTLE})
import hall
_all = {**tomb._all, 'tile': 1024, 'paint': {**hall.PAINT, **tomb._paint(), 'carved': ('stone', {'moss': -3, 'tones': ('#45464a', '#7b7c7e', '#a9a8a4')}), 'slate': ('stone', {'moss': -3, 'tones': ('#3a3b3e', '#66676a', '#8f8f8e')})}}
THINGS = {'castle_a': {'make': lambda: lay(CASTLE), 'poses': poses(CASTLE), 'seed': 83, **_all}}
