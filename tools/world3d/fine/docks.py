"""The harbour (S5-08), after the owner's picture reference_art/docks: the deck of a pier in pieces of one cell, its posts with weed and barnacles where the water stands, ropes that
sag from post to post, a ladder: tile 'dock'. z = 0 is the top of the deck. The boats are the owner's approved ones."""
import copy
import math
import numpy as np
from shapes import *
import shapes
import home
import small
from home import V, at, rot, lay, poses
from small import sculpt, mixc, soft, TAU

WATER = -.52  # how far the water stands under the deck


def boards(seed):
    x = -.5
    widths = ((.255, .235, .265, .245), (.240, .270, .245, .245))[seed]
    for i, w in enumerate(widths):
        c = x + w / 2
        x += w
        y0, y1 = -.515 - rnd(.018), .515 + rnd(.018)
        plank((c, y0, -.035 + rnd(.006)), (c + rnd(.006), y1, -.035 + rnd(.006)), w - .012, .062, tone=rnd(.55), age=.75 + rnd(.2), wear=1.0, chips=.7, split=.9, segs=2, kind='deck', bend=(rnd(.004), rnd(.006)), cuts=(rnd(.08), rnd(.08)))
        for y in (-.40, .40):
            for k in (-1, 1):
                nail((c + k * w * .26, y + rnd(.02), -.002), (0, 0, 1), .017, 'nail')


def deck_a():
    boards(0)


def deck_b():
    boards(1)


def pier_beam():
    """What carries the boards along the edge, two cells long, with the ends of the cross beams under it."""
    plank((-1.0, 0, -.165), (1.0, 0, -.165), .150, .190, tone=-.1, age=.8, wear=.9, chips=.6, split=.7, segs=3, kind='post')
    for x in (-.62, .05, .70):
        plank((x, -.42, -.300), (x, .13, -.300), .120, .110, tone=rnd(.3) - .1, age=.8, wear=.8, chips=.6, split=.6, segs=1, kind='post')


def pier_post():
    """A square post down into the sea bed: rope burns under its cap, a belt of barnacles and green weed at the water."""
    plank((0, 0, -1.75), (0, 0, .70), .190, .190, up=(0, 1, 0), tone=-.05, age=.8, wear=1.0, chips=.7, split=.9, segs=4, kind='post', rows=(.45, .55))
    plank((0, 0, .690), (0, 0, .745), .250, .250, up=(0, 1, 0), tone=.15, age=.7, wear=1.0, chips=.6, split=.4, segs=1, kind='post')
    plank((0, 0, .745), (0, 0, .800), .190, .190, up=(0, 1, 0), tone=.10, age=.7, wear=1.0, chips=.6, split=.4, segs=1, kind='post', taper=.62)
    a = np.linspace(0, TAU * 3, 70)
    q = np.clip(1.24 * np.stack([np.cos(a), np.sin(a)], 1), -1, 1)
    sweep(np.stack([q[:, 0] * .112, q[:, 1] * .112, .525 + .030 * a / TAU], 1), .0165, 'rope', sides=3, dense=8, strands=3, twist=110, low_every=9)

    def belt(q):
        x, y, z = q.T
        d = np.maximum(np.abs(x), np.abs(y)) - .097
        lumps = np.maximum(0, noise(q * 26)) * .030 + np.maximum(0, noise(q * 11 + 3)) * .020
        far = np.abs(z - WATER + .10 - .05 * noise(np.stack([x * 6, y * 6, 0 * z], 1)))
        return np.maximum(d - lumps * soft(.30 - far, 0, .12) + .010, far - .30) * .7

    def tint(v):
        z = v[:, 2] - WATER
        c = mixc(soft(noise(v * 30), -.2, .4), (.030, .045, .010, 1), (.110, .150, .030, 1))
        shell = soft(noise(v * 34 + 5), .12, .30) * soft(z, -.05, .05)
        return mixc(shell, c, (.62, .57, .48, 1))
    sculpt(belt, (-.17, -.17, WATER - .48), (.17, .17, WATER + .32), 'slick', tint, 120, .0085)


def pier_rope():
    """A mooring rope hung from post to post, two cells apart."""
    t = np.linspace(-1, 1, 90)
    line = np.stack([t * .90, 0 * t, .555 - .235 * (1 - np.abs(t) ** 2.1)], 1)
    sweep(line, .024, 'rope', sides=5, dense=10, strands=3, twist=TAU * 26, low_every=9)


def pier_rail():
    """Two bars from post to post, two cells apart, lashed on: nearer to the land than the ropes."""
    for z, w in ((.560, .100), (.290, .085)):
        plank((-1.02, rnd(.008), z + rnd(.01)), (1.02, rnd(.008), z + rnd(.01)), .052, w, tone=rnd(.4) - .1, age=.8, wear=1.0, chips=.7, split=.8, segs=3, kind='post', bend=(rnd(.010), -.010))
        for x in (-.94, .94):
            a = np.linspace(0, TAU * 2.2, 46)
            sweep(np.stack([x + .014 * (a / TAU - 1.1), .046 * np.cos(a), z + (w * .5 + .020) * np.sin(a)], 1), .011, 'rope', sides=3, dense=7, strands=3, twist=90, low_every=7)


def pier_ladder():
    for s in (-1, 1):
        plank((s * .20, 0, -1.30), (s * .20, .015, .34), .060, .050, up=(0, 1, 0), tone=rnd(.3), age=.8, wear=.9, chips=.5, split=.5, segs=2, kind='post')
    for i in range(6):
        z = -1.12 + i * .24
        plank((-.225, -.012, z), (.225, -.012, z + rnd(.01)), .052, .040, up=(0, 0, 1), tone=rnd(.4) - (.3 if z < WATER else 0), age=.8, wear=1.0, chips=.5, split=.4, segs=1, kind='deck')


DOCK = ['deck_a', 'deck_b', 'pier_beam', 'pier_post', 'pier_rope', 'pier_rail', 'pier_ladder']


def dock():
    home.GRID = 2.8
    lay(DOCK)


home.OTHER.update({n: globals()[n] for n in DOCK})


def things_(old):
    """The boats' own colours."""
    P = copy.deepcopy(old)
    P['deck'] = ('wood', {'fresh': ('#4a3423', '#7d5a3b', '#a8815a'), 'old': ('#564b3f', '#8b7d6b', '#b3a590'), 'moss': .05, 'mud': .35})
    P['post'] = ('wood', {'fresh': ('#33231a', '#5f432d', '#8a6748'), 'old': ('#453b32', '#75685a', '#a09280'), 'moss': .12, 'mud': .5})
    P['rope'] = ('rope', {})
    P['slick'] = small._t(rough=.45, mottle=.45, grain=(24, 24, 24), bump=.0024, dark='#0b0904', rub=.15, soil=.5)
    base = {'floor': False, 'paint': P, 'smooth': 48, 'shade': .35, 'half': True, 'tile': 2048}
    return {'dock': {'make': dock, 'poses': poses(DOCK), 'seed': 201, 'step': .008, 'cage': .020, 'reach': .055, **base}}
