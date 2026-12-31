"""What stands beside the roads of the open country (S4-06): a shrine with a candle for travellers and a milestone. Both on the tile 'wayside'."""
import math
import numpy as np
from shapes import *
import home
import small
import wild
from grounds import hewn
from home import V, at, lay, poses
from small import waxen, TAU
from yard import rock, DARK
from leaf import blade, ring, GOLD


def shrine():
    """A pillar of field stones with a niche under a small roof of shakes; a candle burns in the niche, flowers lie before it."""
    st = dict(planes=4, soft=12, rough=.055, down=-1.35, shares=tuple((d, .80 + .02 * (i % 3)) for i, d in enumerate(((1, .04, .03), (-1, .03, .05), (.03, 1, -.02), (.02, -1, .04), (.03, .02, 1), (0, .03, -1)))))
    plank((0, .01, .10), (0, .01, 1.16), .40, .26, up=(0, 1, 0), kind='stone', tone=-.5, segs=1)  # what holds the stones together
    hewn((0, 0, .055), (.45, .38, .085), sides=(10, 4), turn=.05, tone=-.1, **st)
    hewn((.01, .02, .175), (.33, .27, .075), sides=(10, 4), turn=-.04, tone=.1, **st)
    z = .245
    for c, h in enumerate((.115, .105, .120, .100)):  # courses of two and three stones
        a, b = (.125, .125) if c % 2 else (.085, .165)
        x0 = -(a + b)
        hewn((x0 + a, .01, z + h), (a + .012, .185, h + .010), sides=(8, 4), turn=rnd(.03), tone=rnd(.25), **st)
        hewn((x0 + 2 * a + b, .01, z + h), (b + .012, .185, h + .010), sides=(8, 4), turn=rnd(.03), tone=rnd(.25), **st)
        z += 2 * h - .004
    hewn((0, 0, z + .035), (.31, .245, .048), sides=(10, 3), turn=.02, tone=.15, **st)  # the shelf of the niche
    f = z + .078
    for s in (-1, 1):
        hewn((s * .215, .02, f + .165), (.062, .175, .185), sides=(6, 4), turn=0.0, tone=rnd(.2), **st)
    hewn((0, .150, f + .165), (.20, .050, .185), sides=(6, 4), turn=0.0, tone=-.35, **st)
    hewn((0, .015, f + .375), (.295, .190, .050), sides=(8, 3), turn=.01, tone=.05, **st)
    top = f + .43
    plank((-.30, -.02, top + .02), (.30, -.02, top + .02), .07, .06, up=(0, 0, 1), segs=1, split=.4, **DARK)
    for s in (-1, 1):  # the roof falls to the left and right
        for r in range(2):
            for i in range(4):
                y = -.205 + .137 * i + rnd(.007)
                b = V(s * .020, y, top + .290 + .012 * r) if r else V(s * .165, y, top + .175)
                e = b + unit(V(s * .80, 0, -.60)) * (.255 + rnd(.018))
                plank(b, e, .132, .026, up=(s * .60, 0, .8), tone=rnd(.4), age=.8 + rnd(.2), wear=.8, chips=.7, segs=1, split=.6, kind='shake', cuts=(0, rnd(.16)), bend=(0, 0))
        for y in (-.17, .19):
            plank((0, y, top + .265), (s * .30, y, top + .045), .055, .045, up=(0, 1, 0), segs=1, split=.3, **DARK)
    plank((0, -.285, top + .315), (0, .275, top + .317), .080, .048, up=(0, 0, 1), tone=.05, age=.8, wear=.8, chips=.5, segs=2, split=.5, kind='shake')
    plank((0, -.185, top + .03), (0, -.185, top + .235), .045, .030, up=(0, -1, 0), segs=1, split=.3, **DARK)
    waxen(.02, -.055, f - .005, .038, .155, 5, 60)
    waxen(-.085, -.075, f - .005, .030, .070, 8, 40)
    waxen(.105, -.040, f - .005, .026, .105, 11, 40)
    for x, y, n in ((-.17, -.30, 0), (.12, -.33, 1)):  # flowers laid down before it
        for i in range(7):
            a = -.6 + n * 1.1 + rnd(.35)
            p, w = V(x + rnd(.03), y + rnd(.02), .175 + .006 * i), V(math.cos(a), math.sin(a) * .5, .10 + rnd(.06))
            sweep(np.stack([p, p + w * .10, p + w * .20]), (.005, .004, .004), 'cane', sides=3, dense=5, par=(.10, .15, .04, 1), rough=.0005, low_every=2)
            tip = p + w * .21
            col = ((.62, .50, .10, 1), (.70, .66, .60, 1), (.40, .16, .42, 1))[(i + n) % 3]
            for k in range(5):
                e = ring(k * TAU / 5 + rnd(.2)) + V(0, 0, .35)
                blade(tip, e, .042, .036, lambda t: np.sin(np.pi * np.clip(t * .8 + .15, 0, 1)) ** .7, (col, col, col), kind='petal', droop=.1, vein=(1, 0, .01), n=7, m=5, lows=(2, 2), tone=rnd(.2))
    for k in range(9):
        a = k * TAU / 9 + rnd(.2)
        rock((math.cos(a) * .47, math.sin(a) * .40, -.01), .070 + rnd(.025), flat=.70, sides=5)
    turf(.50, .43, 34)


def turf(rx, ry, n):
    """Grass that nobody cuts at the foot of a stone."""
    for i in range(n):
        a = i * GOLD
        p = V(math.cos(a) * (rx + rnd(.04)), math.sin(a) * (ry + rnd(.04)), 0)
        blade(p, ring(a + rnd(.8)) * .5 + V(0, 0, 1), .17 + rnd(.06), .030, lambda t: np.clip(1 - t, 0, 1) ** .6, ((.050, .105, .018, 1), (.095, .190, .034, 1), (.13, .22, .05, 1)), droop=.35, vein=(1, 0, .01), n=8, m=5, lows=(3, 2), tone=rnd(.3), both=True)


def milestone():
    """A squat round-topped stone, leaning a little, with a crown and three strokes cut into it and lichen on its shoulder."""
    def carved(q):
        out = np.zeros_like(q)
        front = q[:, 1] < -.02
        x, z = q[:, 0], q[:, 2]
        d = np.full(len(q), 9.0)
        for k in (-1, 0, 1):
            d = np.minimum(d, np.maximum(np.abs(x - k * .062) - .012, np.abs(z + .10) - .085))
        zig = .205 - .060 * np.abs(((x / .058 + 1.0) % 2) - 1.0)
        d = np.minimum(d, np.maximum(np.abs(z - zig - .02) - .012, np.abs(x) - .115))
        d = np.minimum(d, np.maximum(np.abs(z - .105) - .010, np.abs(x) - .115))
        out[:, 1] += np.where(front, .022 * np.clip(.5 - d / .010, 0, 1), 0)
        return out
    hewn((0, 0, .36), (.225, .135, .47), tone=.10, planes=5, sides=(14, 10), soft=10, turn=.0, rough=.06, cut=carved, down=-1.2, seed=(3, 8, 1),
         shares=(((0, -1, .03), .80), ((0, 1, .05), .85), ((1, 0, .06), .85), ((-1, 0, .02), .87)))
    for k in range(7):
        a = k * TAU / 7 + rnd(.2)
        rock((math.cos(a) * .235, math.sin(a) * .165, -.01), .060 + rnd(.022), flat=.70, sides=5)
    turf(.27, .20, 26)


WAYSIDE = ['shrine', 'milestone']
home.OTHER.update({n: globals()[n] for n in WAYSIDE})
PAINT = {**wild.PAINT, 'wood_dark': ('wood', {'fresh': ('#2e2119', '#59422f', '#836548'), 'old': ('#3a332c', '#665b4e', '#8f8474'), 'moss': .35, 'mud': .3}), 'stone': ('stone', {'moss': .9}), 'rock': small._t(rough=.88, mottle=.55, grain=(40, 40, 40), bump=.005, dark='#0f0d0c', rub=.35, soil=.8),
         'shake': ('wood', {'fresh': ('#48301f', '#7d583a', '#a88058'), 'old': ('#4a3f35', '#7b6b5a', '#a8967f'), 'moss': .5, 'mud': 0, 'dark': 2.0})}
THINGS = {'wayside': {'make': lambda: lay(WAYSIDE), 'poses': poses(WAYSIDE), 'seed': 151, **{**wild._all, 'paint': PAINT, 'tile': 2048, 'half': True}}}
