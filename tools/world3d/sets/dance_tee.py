"""The brothel with its hall in the middle: stage, bar and gambling tables in a broad wing towards the street, the counting room at the east end, the stair behind a door at the west end. After the approved one (dance_hall.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 17, 11
HX = building('dance_hall', (("fl = g.attic(walls=(('x', 7, 0, 2, 2, b), ('x', 7, 2, 6, 4, a), ('z', 3, 7, 12, None, a), ('z', 5, 0, 7, 4, a)), looks=(('z', 7.6, 13, b), ('x', 5.6, 11, a)), tint=(1.04, .92, .80))", "fl = g.fl"),))


def upstairs(S, g):
    g.fl = fl = g.attic(walls=(('x', 11, 0, 2, 2, (.84, .88, 1.0)), ('x', 11, 2, 6, 4, (1.12, .80, .74)), ('z', 3, 11, 16, None, (1.12, .80, .74)), ('z', 5, 4, 11, 8, (1.12, .80, .74))), looks=(('z', 11.6, 17, (.84, .88, 1.0)), ('w', 5.6, 11, (1.12, .80, .74))), tint=(1.04, .92, .80))
    with k.moved(S, 4, 0):
        HX.upstairs(S, g)
    with part('up_in_furniture'):
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.05), own(S, 'home_potted_tree', .85, 5.3, h=fl, floor=1, scale=.85), f.settle(S, (0, 3), (1, 2), 'E', fl, 1, off=(.25, .0))
    with part('up_in_props'):
        o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), lamp('B', (2.4, fl + 1.9, 3.4), 90, CANDLE, .8, note=False), c.rug(2.5, 3.6, 1.4, 1.8, fl + .015, (.40, .46, .38), (.28, .24, .16))


def make(plan, preview):
    S = Set('dance_tee', W, D, 2, seed=509, storey=2.6, height=8.4, types=['brothel'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.45, 2.0, 4.95], [8.4, .8, 4.8]
    g = House(S, W, D, north=2.5, ZB=7, wing=(4, 12), roof='tile', tint=(.82, .52, .50), wall='stone', gable='framed', lime=M.plaster.tinted(1.80, 1.05, .98), pitch=1.04, shutter=(.52, .20, .24), door=(7.5, 'wing'))
    g.wall('x', 13, 0, 6, 4, look='panel', tint=(.74, .46, .46)), g.wall('x', 4, 0, 6, 2, look='panel', tint=(.74, .46, .46), flush=True)
    g.stair()
    S.room('counting_room', (14, 1, 15, 5)), S.room('parlour', (5, 1, 10, 9), public=True), S.room('entrance', (1, 1, 3, 5))
    g.floor('planks', F, F, 13.46, 6.72, (.62, .42, .35)), g.floor('planks', 4.30, 6.82, 11.72, D - F, (.62, .42, .35)), g.floor('planks', 13.72, F, W - F, 6.72, (.58, .46, .38))
    g.inside(tint=(.56, .30, .40), looks=(('w', 6, 11, 'panel', (.74, .46, .46)), ('z', 13.7, 17, 'plaster', (.86, .74, .62))))
    with k.moved(S, 4, 0):
        HX.hall(S, g), HX.den(S, g)
    with part('in_furniture'):
        HX.couch(S, None, None, .82, 4.6, 'E', tint=(.40, .12, .22)), own(S, 'home_potted_tree', 3.4, 5.4, scale=.95)
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 5.4, 1.95, 24), c.rug(2.4, 4.4, 1.3, 1.9, tint=(.34, .10, .16), edge=HX.GOLD)
    g.light((7.4, 2.6, 70), (7.4, 8.4, 75), (10.6, 6.6, 60), (15.2, 3.2, 100), (2.4, 3.8, 80))
    g.front(windows=(('z', D, 5.35, 1.1, 1.0, .2), ('z', D, 10.2, 1.5, 1.0, .2), ('x', 12, 9.0, 1.0, .9, .2), ('z', 7, 14.6, 1.3, .9, .2), ('z', 7, 2.0, 1.1, .9, .2), ('x', W, 2.2, 1.0, .8, .3), ('x', W, 4.9, 1.0, .8, .3)), door_wood=(.56, .22, .22))
    with k.moved(S, 4, 0), part('front_wall'):
        for x in (2.35, 4.65):
            y = 1.72
            lathe([(0, 0), (.10, .02), (.19, .16), (.19, .30), (.10, .44), (0, .46)], (x, y, D + .42), M.cloth.tinted(1.2, .26, .20), 9), beam((x, y + .52, D), (x, y + .52, D + .48), .05, .05, M.iron, sag=0)
            lamp('B', (x, y + .1, D + .55), 55, (1.0, .30, .18), .16, note=False)
        building('trader_yard').awning(5.3, 7.5, D + .05, D + 1.1, 2.42, 2.02, (.66, .18, .22), posts=False)
    with part('base'):
        flags(12.05, 7.05, W - .05, D - .4, -.085, M.mortar.tinted(.82, .68, .60), (.72, .56)), flags(.05, 7.05, 3.95, D - .4, -.085, M.mortar.tinted(.82, .68, .60), (.72, .56))
    with part('front_wall'):
        for x in (.6, 3.4, 12.6, 16.3):
            o.tub(x, 7.65, -.08, 1.05)
        f.bench(S, (14, 7), (2, 1), plan=False), f.barrel(S, at=(1.4, 8.0), plan=False, h=-.06)
    greens((W + .28, 1.6), (W + .28, 5.4), (.4, 10.4), (12.4, 10.3))
    sign(S, 'brothel', 11.35, D, .15)
    g.roofs(dormers=((14.6, 'main', 5.7), (1.9, 'main', 5.7)), chimneys=((11.95, .6, 12.95, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
