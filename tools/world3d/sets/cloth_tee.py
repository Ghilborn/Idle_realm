"""The tailor with the shop in the middle: the tables of clothes in a broad gable towards the street, the weaving room at the east end, the stair and the cloth store at the west end. After the approved tailor (cloth_gable.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 9
HX = building('cloth_gable', (("fl = g.attic(walls=(('x', 6, 0, 5, 3, (1.04, .92, .84)), ('z', 4, 0, 6, 4, (1.06, .96, .82))), looks=(('z', 6.6, 11, (1.04, .92, .84)), ('x', 4.6, 9, (1.06, .96, .82))), tint=(1.04, .96, .82))", "fl = g.fl"),))


def upstairs(S, g):
    g.fl = fl = g.attic(walls=(('x', 10, 0, 5, 3, (1.04, .92, .84)), ('z', 4, 4, 10, 8, (1.06, .96, .82))), looks=(('z', 10.6, 15, (1.04, .92, .84)), ('w', 4.6, 9, (1.06, .96, .82))), tint=(1.04, .96, .82))
    with k.moved(S, 4, 0):
        HX.upstairs(S, g)
    with part('up_in_furniture'):
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.05), own(S, 'home_potted_tree', .85, 5.3, h=fl, floor=1, scale=.85), f.settle(S, (0, 3), (1, 2), 'E', fl, 1, off=(.25, .0))
    with part('up_in_props'):
        o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), lamp('B', (2.4, fl + 1.9, 3.4), 90, CANDLE, .8, note=False), c.rug(2.5, 3.6, 1.4, 1.8, fl + .015, (.40, .46, .38), (.28, .24, .16))


def make(plan, preview):
    S = Set('cloth_tee', W, D, 2, seed=521, storey=2.6, height=8.4, types=['tailor'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.6, 1.9, 6.4], [7.4, .8, 4.2]
    g = House(S, W, D, north=2.5, ZB=6, wing=(4, 11), roof='slate', tint=(.98, .74, .80), wall='stone', stone=M.fieldstone.tinted(1.36, 1.26, 1.18), gable='framed', lime=M.plaster.tinted(2.0, 1.30, 1.22), pitch=1.14, shutter=(.62, .34, .42), door=(7.5, 'wing'))
    g.wall('x', 10, 0, 5, 4, look='panel', tint=(1.06, .92, .82)), g.wall('x', 4, 0, 5, 2, look='panel', tint=(1.06, .92, .82), flush=True)
    g.stair()
    S.room('loom_room', (11, 1, 13, 4)), S.room('storeroom', (1, 1, 3, 4)), S.room('fitting_room', (5, 3, 7, 5), public=True)
    S.room('shop_floor', [[x, z] for z in range(1, 8) for x in range(5, 10) if not (x < 8 and 3 <= z <= 5)], public=True)
    g.floor('planks', F, F, 4.04, 5.72, (.80, .62, .48)), g.floor('planks', 4.30, F, 10.46, D - F, (.92, .72, .54)), g.floor('planks', 10.72, F, W - F, 5.72, (.86, .68, .52))
    g.inside(tint=(1.06, .94, .82), looks=(('w', 5, 9, 'panel', (1.06, .92, .82)),))
    with k.moved(S, 4, 0):
        HX.shop(S, g), HX.loom(S, g)
    with part('in_furniture'):
        own(S, 'sn_shelf_cloth', .92, 4.4, 'E', wear=HX.OAK), f.chest(S, (3, 4), 'W', 0, 0, (.1, .1)), own(S, 'home_basket_grain', 2.6, 5.2)
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 5.4, 1.95, 26), c.rug(2.4, 4.4, 1.3, 1.9, tint=(.62, .30, .40), edge=(.28, .24, .18))
    g.light((7.4, 3.6, 130), (6.6, 7.2, 100), (12.7, 2.9, 125), (2.4, 3.4, 90))
    g.front(windows=(('z', D, 5.7, 1.3, 1.0, .0), ('z', D, 9.2, 1.7, .8, .0), ('x', W, 3.0, 1.1, .8, .3), ('x', 11, 7.4, 1.0, .9, .1), ('z', 6, 13.0, 1.3, .9, .3), ('z', 6, 2.0, 1.2, .9, .3)), door_wood=(.62, .38, .44))
    with part('base'):
        flags(11.05, 6.05, W - .05, 8.6, -.085, M.mortar.tinted(.86, .74, .62), (.66, .54)), flags(.05, 6.05, 3.95, 8.6, -.085, M.mortar.tinted(.86, .74, .62), (.66, .54))
    with part('front_wall'):
        HX.TR.awning(8.15, 10.25, D + .05, D + 1.15, 2.42, 2.02, (.72, .26, .30), posts=False)
        o.tub(11.7, 6.62, -.08, 1.0), o.tub(14.35, 6.62, -.08, 1.0), o.tub(.6, 6.62, -.08, 1.0), f.bench(S, (12, 6), (2, 1), plan=False)
        place('fine_laundry', 13.1, -.08, 8.05, 0, scale=.92)
    greens((W + .28, 1.4), (W + .28, 4.9), (11.3, 8.7), (.3, 8.8))
    sign(S, 'tailor', 10.62, D, .15)
    g.roofs(dormers=((1.9, 'main', 4.9),), chimneys=((12.9, .9, 13.8, 1.8),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
