"""What the hero's boat carries (S5-09), in the wood of the harbour's cog (boats.py): the long oars he stands at, the pins they work between, the staff at the stern that holds
the owner's wall lantern, and the float of a fishing line. Tile 'boat_gear'. An oar has its pivot at nought, the blade along +x; the staff stands on nought, its lantern towards -x."""
import copy
import math
import numpy as np
from shapes import *
import home
import small
from home import V, lay, poses
from small import TAU
from yard import wrap

DARK = dict(kind='wood_dark', age=.35, wear=.8)
IN, OUT = 1.22, 2.30  # of an oar: from the pivot to the hand, and to the end of the blade


def sweep_oar():
    t = np.linspace(0, 1, 90)
    x = -IN + (IN + 1.22) * t
    r = np.interp(x, (-IN, -IN + .02, -IN + .30, -IN + .33, -.9, .1, 1.22), (.017, .021, .020, .027, .036, .038, .027))
    sweep(np.stack([x, .004 * np.sin(x * 2.1), .006 * np.sin(x * 1.3 + 1)], 1), r, 'pole', sides=8, dense=24, low_every=15, par=(.55, .25, 0, 1.0), rough=.0010)
    # the blade: a long leaf, ribbed down its middle, worn pale at the tip
    plank((1.10, 0, 0), (OUT, 0, 0), .205, .026, up=(0, 0, 1), tone=.35, age=.35, wear=1.0, chips=.35, segs=4, split=.5, kind='board', shape=lambda t: np.interp(t, (0, .10, .30, .62, .95, 1), (.22, .34, .72, 1.0, .96, .80)), rows=(.10, .30, .62), bend=(0, .010))
    sweep(np.stack([np.linspace(1.06, 2.08, 30), np.zeros(30), np.full(30, .010)], 1), np.linspace(.026, .010, 30), 'pole', sides=5, dense=14, low_every=14, par=(.2, .3, 0, .9), rough=.0008)
    for z in (2.21,):  # a strip of copper nailed over its end
        plank((z, -.082, .0), (z, .082, .0), .040, .032, up=(0, 0, 1), kind='iron', tone=.1, chips=.05, split=0, segs=1, r=.006, bend=(0, 0))
    wrap((-.13, 0, 0), (.15, 0, 0), .039, 9, .0095, low_every=4)  # bound where it works in the pins
    wrap((-IN + .34, 0, 0), (-IN + .42, 0, 0), .031, 4, .0070, low_every=4)


def oar_pins():
    """A block on the rail with two pins, the oar between them (it lies along x there); stands on nought."""
    plank((0, -.17, .028), (0, .17, .028), .095, .056, up=(0, 0, 1), tone=-.05, segs=1, chips=.4, split=.4, **DARK)
    for s in (-1, 1):
        lathe([(.0, .05), (.021, .05), (.019, .12), (.016, .185), (.022, .195), (.021, .220), (.0, .226)], 'wood_dark', (.15, .3, 0, 1.0), dense=.006, lo_segs=6, center=(0, s * .070), shake=.0006, chips=0, lo_rows=[1, 3, 5])
        nail((.0, s * .135, .057), (0, 0, 1), .012)


def stern_staff():
    """1.86 high, curved a little forward at its head, banded; an iron foot holds it to the rail."""
    t = np.linspace(0, 1, 70)
    c = np.stack([.085 * np.sin(t * 2.6) - .05 * t ** 3, 0 * t, -.42 + 2.26 * t], 1)
    sweep(c, np.interp(t, (0, .2, .9, 1), (.050, .052, .038, .036)), 'wood_dark', sides=7, dense=26, low_every=11, par=(.10, .4, 0, .9), rough=.0018)
    q = np.linspace(0, TAU, 26, endpoint=False)
    for z, k in ((-.30, .056), (-.02, .057), (1.36, .046), (1.70, .043)):
        x = float(np.interp(z, c[:, 2], c[:, 0]))
        sweep(np.stack([x + k * np.cos(q), k * np.sin(q), 0 * q + z], 1), .0125, 'iron', sides=4, dense=8, closed=True, low_every=5, par=(0, .5, 0, .8))
    # the crook of iron over the lantern, its end curled
    a = np.linspace(0, 1, 46)
    x0 = float(np.interp(1.72, c[:, 2], c[:, 0]))
    hook = np.stack([x0 - .30 * np.sin(a * math.pi * .62) / math.sin(math.pi * .5), 0 * a, 1.72 + .145 * np.sin(a * math.pi) ** .9 - .02 * a], 1)
    sweep(hook, np.linspace(.014, .010, 46), 'iron', sides=5, dense=10, low_every=6, par=(0, .5, 0, .9))
    e = hook[-1]
    b = np.linspace(0, TAU * .8, 20)
    sweep(np.stack([e[0] + .030 - .030 * np.cos(b), 0 * b, e[2] - .030 * np.sin(b)], 1), .009, 'iron', sides=4, dense=8, low_every=5, par=(0, .5, 0, .9))
    for s in (-1, 1):  # the strap that is nailed to the stern
        plank((-.045, s * .01, -.16), (-.045, s * .16, -.17), .060, .016, up=(1, 0, 0), kind='iron', tone=0, chips=.05, split=0, segs=1, r=.005, bend=(0, 0))


def float_():
    """A cork float, red over white, with its quill; its waterline at nought. Four times as large as it is used, so that it gets its share of the picture."""
    K = 4
    lathe([(r * K, z * K) for r, z in ((.0, -.052), (.012, -.050), (.030, -.030), (.040, -.004))], 'cork_white', (.62, .55, .42, 1), dense=.008, lo_segs=8, shake=.0004, chips=0, lo_rows=[0, 2, 3])
    lathe([(r * K, z * K) for r, z in ((.040, -.004), (.040, .004), (.032, .030), (.014, .050), (.0, .054))], 'cork_red', (.48, .035, .018, 1), dense=.008, lo_segs=8, shake=.0004, chips=0, lo_rows=[0, 2, 4])
    sweep(np.stack([np.zeros(9), np.zeros(9), np.linspace(.045, .135, 9)], 1) * K, np.linspace(.0055, .0035, 9) * K, 'cork_white', sides=4, dense=8, low_every=8, par=(.62, .55, .42, 1), rough=.0002)


def stern_rim():
    """Two bent timbers where the cog's strakes end at its flat stern, which nobody saw at the pier: the seam lay open there. Nought is the keel under the stern."""
    K = 2.55  # (boats.cog, yard.boat at u = -1)
    t = np.linspace(.02, 1.0, 70)
    w = .3016 * np.sin(t * math.pi / 2) ** .62 * K
    z = (.0902 + (.80 - .0902) * t ** 1.25) * K
    for s in (-1, 1):
        sweep(np.stack([0 * t - .004, s * (w + .012), z], 1), np.interp(t, (0, .9, 1), (.050, .060, .066)), 'wood_dark', sides=6, dense=18, low_every=8, par=(.15, .4, 0, .9), rough=.0015)


GEAR = ['sweep_oar', 'oar_pins', 'stern_staff', 'line_float', 'stern_rim']
home.OTHER.update({'stern_rim': stern_rim, 'sweep_oar': sweep_oar, 'oar_pins': oar_pins, 'stern_staff': stern_staff, 'line_float': float_})


def make():
    home.GRID = 5.0
    lay(GEAR)


def things_(old):
    P = copy.deepcopy(old)
    P['cork_red'] = small._t(rough=.45, mottle=.25, grain=(40, 40, 40), bump=.0006, dark='#8c1c12', rub=.25, soil=.1)
    P['cork_white'] = small._t(rough=.5, mottle=.25, grain=(40, 40, 40), bump=.0006, dark='#cfc5ae', rub=.2, soil=.15)
    return {'boat_gear': {'make': make, 'poses': poses(GEAR), 'seed': 251, 'step': .006, 'cage': .014, 'reach': .040, 'floor': False, 'paint': P, 'smooth': 48, 'shade': .35, 'half': True, 'tile': 2048}}
