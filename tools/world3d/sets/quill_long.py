"""The long house of the scribe: under one roof along the street the stair hall, the writing room and the library, side by side. After the approved scribe (quill_house.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 9
HX = building('quill_house', (("fl = g.attic(walls=(('z', 4, 0, 5, 3, (1.02, .98, .86)), ('x', 5, 0, 8, 3, (.90, .96, 1.0))), looks=(('z', 5.6, 10, (.90, .96, 1.0)), ('x', 4.6, 9, (1.02, .98, .86))), tint=(1.04, .98, .86))", "fl = g.fl"),))


def upstairs(S, g):
    g.fl = fl = g.attic(walls=(('z', 4, 4, 9, 7, (1.02, .98, .86)), ('x', 9, 0, 8, 3, (.90, .96, 1.0)), ('x', 4, 4, 8, None, (1.02, .98, .86))), looks=(('z', 9.6, 14, (.90, .96, 1.0)),), tint=(1.04, .98, .86))
    with k.moved(S, 4, 0):
        HX.upstairs(S, g)
    with part('up_in_furniture'):
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.05), own(S, 'home_potted_tree', .85, 5.3, h=fl, floor=1, scale=.85), f.settle(S, (0, 3), (1, 2), 'E', fl, 1, off=(.25, .0))
    with part('up_in_props'):
        o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), lamp('B', (2.4, fl + 1.9, 3.4), 90, CANDLE, .8, note=False), c.rug(2.5, 3.6, 1.4, 1.8, fl + .015, (.40, .46, .38), (.28, .24, .16))


def make(plan, preview):
    S = Set('quill_long', W, D, 2, seed=523, storey=2.6, height=8.4, types=['scribe'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.0, 1.9, 4.2], [7.0, .8, 4.4]
    g = House(S, W, D, north=2.5, roof='tile', tint=(.92, .74, .64), wall='stone', gable='framed', lime=M.plaster.tinted(1.95, 1.9, 1.7), pitch=.98, shutter=(.34, .46, .40), door=(7.5, 'main'))
    g.wall('x', 9, 0, 8, 4, look='panel', tint=(1.0, .98, .88)), g.wall('x', 4, 0, 8, 1, look='panel', tint=(1.0, .98, .88), flush=True)
    g.stair()
    S.room('entrance', (1, 1, 3, 7)), S.room('scriptorium', (5, 1, 8, 7), public=True), S.room('library', (10, 1, 12, 7), public=True)
    g.floor('flags', F, F, 4.04, D - F, (.92, .84, .74)), g.floor('planks', 4.30, F, 9.46, D - F, (.78, .58, .44)), g.floor('planks', 9.72, F, W - F, D - F, (.70, .52, .40))
    g.inside(tint=(1.02, .98, .86), looks=(('z', 9.7, 14, 'panel', (1.0, .98, .88)),))
    with k.moved(S, 4, 0):
        HX.writing(S, g), HX.library(S, g)
    with part('in_furniture'):
        f.settle(S, (0, 4), (1, 2), 'E', 0, 0, off=(.25, .0)), own(S, 'home_potted_tree', .85, 6.9, scale=.95), HX.pigeonholes(F, 2.6, 3.9, .62, 5, 5), S.piece('shelf', (0, 3), (1, 1), 'E')
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 5.4, 1.95, 26), c.rug(2.4, 4.4, 1.3, 1.9, tint=(.30, .38, .56), edge=(.28, .24, .18))
    g.light((6.6, 7.2, 95), (7.2, 2.2, 85), (11.6, 2.9, 110), (11.6, 6.4, 110), (2.4, 5.0, 110))
    g.front(windows=(('z', D, 1.9, 1.3, 1.0, .1), ('z', D, 5.7, 1.4, 1.0, .1), ('z', D, 11.6, 1.5, 1.0, .1), ('x', W, 2.6, 1.1, .8, .2), ('x', W, 6.2, 1.1, .8, .2)), door_wood=(.40, .52, .46))
    with part('front_wall'):
        o.tub(.7, D + .42, -.06, 1.0), o.tub(3.4, D + .42, -.06, 1.0), o.tub(13.2, D + .42, -.06, 1.0), f.bench(S, (9, D), (2, 1), plan=False)
    greens((W + .28, 1.4), (W + .28, 6.9), (-.2, 9.2))
    sign(S, 'scribe', 8.62, D, .15)
    g.roofs(chimneys=((12.3, .9, 13.2, 1.8),), dormers=((2.4, 'main', 7.6), (11.0, 'main', 7.6)), side=(1.05, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
