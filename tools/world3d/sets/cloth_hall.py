"""The tailor under one broad roof, its long side to the street: the shop in the west, the weaving room behind and a little store with the laundry before it in the east. After the approved tailor (cloth_gable.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
HX = building('cloth_gable', (("fl = g.attic(walls=(('x', 6, 0, 5, 3, (1.04, .92, .84)), ('z', 4, 0, 6, 4, (1.06, .96, .82))), looks=(('z', 6.6, 11, (1.04, .92, .84)), ('x', 4.6, 9, (1.06, .96, .82))), tint=(1.04, .96, .82))", "fl = g.fl"),))


def upstairs(S, g):
    a, b = (1.04, .92, .84), (1.06, .96, .82)
    g.fl = fl = g.attic(walls=(('x', 6, 0, 8, 3, a), ('z', 4, 0, 6, 4, b)), looks=(('z', 6.6, 11, a), ('x', 4.6, 9, b)), tint=(1.04, .96, .82))
    HX.upstairs(S, g)
    with part('up_in_furniture'):
        f.settle(S, (8, 7), (2, 1), 'N', fl, 1, off=(.0, -.3)), own(S, 'home_basket_grain', 7.3, 5.4, h=fl, floor=1)
    with part('up_in_props'):
        c.rug(8.9, 5.9, 1.8, 1.0, fl + .015, (.42, .50, .70), (.24, .24, .28)), lamp('B', (8.8, fl + 1.9, 5.8), 80, CANDLE, .8, note=False)


def make(plan, preview):
    S = Set('cloth_hall', W, D, 2, seed=541, storey=2.6, height=8.6, types=['tailor'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.6, 1.9, 6.4], [5.2, .8, 4.4]
    g = House(S, W, D, north=2.5, roof='thatch', wall='lime', lime=M.plaster.tinted(2.0, 1.62, 1.30), gable='framed', pitch=.98, door=(3.5, 'main'), shutter=(.40, .54, .46))
    g.wall('x', 6, 0, 8, 4, look='panel', tint=(1.06, .92, .82)), g.wall('z', 5, 6, 10, 8, tint=(1.06, .94, .82))
    g.stair()
    S.room('loom_room', (7, 1, 9, 4)), S.room('storeroom', (7, 6, 9, 7)), S.room('fitting_room', (1, 3, 3, 5), public=True)
    S.room('shop_floor', [[x, z] for z in range(1, 8) for x in range(1, 6) if not (x < 4 and 3 <= z <= 5)], public=True)
    g.floor('planks', F, F, 6.46, D - F, (.92, .72, .54)), g.floor('planks', 6.72, F, W - F, D - F, (.86, .68, .52))
    g.inside(tint=(1.06, .94, .82), looks=(('x', 3.0, 9, 'panel', (1.06, .92, .82)),))
    HX.shop(S, g), HX.loom(S, g)
    with part('in_furniture'):
        own(S, 'sn_shelf_cloth', 7.32, 6.9, 'E', wear=HX.OAK), own(S, 'fine_tub', 9.95, 7.75, scale=1.0), own(S, 'home_basket_grain', 8.9, 8.2)
    with part('in_props'):
        o.wall_lamp(S, 'z', 5.72, 7.45, 1.95, 28)
    g.light((3.4, 3.6, 130), (2.6, 7.2, 100), (8.7, 2.9, 125), (8.6, 7.2, 90))
    g.front(windows=(('z', D, 1.7, 1.3, 1.0, .0), ('z', D, 5.2, 1.7, .8, .0), ('z', D, 8.9, 1.2, .9, .2), ('x', W, 3.0, 1.1, .8, .3), ('x', W, 7.2, 1.0, .8, .3)), door_wood=(.42, .54, .46))
    with part('front_wall'):
        HX.TR.awning(4.15, 6.25, D + .05, D + 1.15, 2.42, 2.02, (.36, .50, .40), posts=False)
        o.tub(.7, D + .42, -.06, 1.0), f.bench(S, (8, D), (2, 1), plan=False)
    greens((W + .28, 1.4), (W + .28, 6.9), (-.2, 9.2))
    sign(S, 'tailor', 6.75, D, .15)
    g.roofs(chimneys=((8.9, .9, 9.8, 1.8),), dormers=((2.6, 'main', D - 1.3), (8.6, 'main', D - 1.3)), win=None, side=(1.2, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
