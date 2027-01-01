"""The bank with its hall in the middle: the great counter hall in a broad wing towards the street, the vault behind an iron gate at the east end, the guards' stair in a room of its own at the west end. After the approved bank (coin_house.py).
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
HX = building('coin_house', (("fl = g.attic(walls=(('x', 8, 0, 6, 3, (1.0, .92, .80)), ('z', 5, 0, 8, 4, (.92, .98, .88))), looks=(('z', 8.6, 13, (1.0, .92, .80)), ('x', 5.6, 11, (.92, .98, .88))), tint=(1.02, .96, .84))", "fl = g.fl"),))


def upstairs(S, g):
    g.fl = fl = g.attic(walls=(('x', 12, 0, 6, 3, (1.0, .92, .80)), ('z', 5, 4, 12, 8, (.92, .98, .88))), looks=(('z', 12.6, 17, (1.0, .92, .80)), ('w', 5.6, 11, (.92, .98, .88))), tint=(1.02, .96, .84))
    with k.moved(S, 4, 0):
        HX.upstairs(S, g)
    with part('up_in_furniture'):
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.05), own(S, 'home_potted_tree', .85, 5.3, h=fl, floor=1, scale=.85), f.settle(S, (0, 3), (1, 2), 'E', fl, 1, off=(.25, .0))
    with part('up_in_props'):
        o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), lamp('B', (2.4, fl + 1.9, 3.4), 90, CANDLE, .8, note=False), c.rug(2.5, 3.6, 1.4, 1.8, fl + .015, (.40, .46, .38), (.28, .24, .16))


def make(plan, preview):
    S = Set('coin_tee', W, D, 2, seed=503, storey=2.6, height=8.4, types=['bank'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [8.5, 2.4, 7.3], [8.4, .8, 4.8]
    g = House(S, W, D, north=2.5, ZB=7, wing=(4, 13), roof='slate', tint=(.62, .68, .62), wall='stone', stone=M.sandstone.tinted(1.28, 1.24, 1.14), gable='stone', pitch=1.0, shutter=None, door=(8.5, 'wing'))
    g.wall('x', 12, 0, 6, 2, look='stone', tint=(1.3, 1.22, 1.1)), g.wall('x', 4, 0, 6, 3, look='panel', tint=(1.0, .94, .82), flush=True)
    g.stair()
    S.room('vault', (13, 1, 15, 5)), S.room('counting_room', (5, 1, 11, 9), public=True), S.room('guard_room', (1, 1, 3, 5))
    g.floor('planks', F, F, 4.04, 6.72, (.72, .55, .42)), g.floor('marble', 4.30, F, 12.46, 6.72), g.floor('marble', 4.30, 6.82, 13 - F, D - F), g.floor('flags', 12.72, F, W - F, 6.72, (.72, .68, .64))
    g.inside(tint=(1.02, .96, .84), looks=(('w', 6, 11, 'panel', (1.0, .94, .82)), ('z', 12.7, 17, 'stone', (1.3, 1.22, 1.1))))
    with k.moved(S, 4, 0):
        HX.hall(S, g), HX.vault(S, g)
    with part('in_furniture'):
        own(S, 'home_t2_weapon_rack', .72, 4.0, 'E', tag='weapon_rack'), f.chest(S, (3, 5), 'W', 0, 0, (.1, .1)), f.stool(S, (1, 5), 0, 0, (.1, .3))
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 5.4, 1.95, 28)
    g.light((7.6, 2.6, 110), (6.2, 7.6, 100), (10.6, 6.4, 80), (14.6, 3.2, 230), (2.4, 4.0, 90))
    bar = dict(bars=(5, 2)); low = dict(low=1.35, high=.6, bars=(5, 2))
    g.front(windows=(('z', D, 5.6, 1.1, .9, .0, bar), ('z', D, 11.6, .9, .9, .0, bar), ('x', 13, 8.9, 1.0, .9, .0, bar), ('x', W, 2.0, .7, .7, .0, low), ('x', W, 4.9, .7, .7, .0, low), ('z', 7, 15.0, .8, .7, .0, low), ('z', 7, 2.0, .9, .8, .0, bar)), door_wood=(.34, .40, .36), hood=False, door_w=1.2)
    with part('base'):
        flags(13.05, 7.05, W - .05, D - .3, -.085, M.mortar.tinted(.96, .86, .72), (.86, .66)), flags(.05, 7.05, 3.95, D - .3, -.085, M.mortar.tinted(.96, .86, .72), (.86, .66))
    with part('front_wall'):
        for x in (7.35, 9.65):
            place('home_column', x, -.05, D + .55, 'S', (1.5, 1.42, 1.3), scale=(1.0, 1.14, 1.0))
        beam((7.0, 2.50, D + .52), (10.0, 2.50, D + .52), .62, .22, M.mortar.tinted(1.05, .97, .86), sag=0), beam((6.9, 2.66, D + .52), (10.1, 2.66, D + .52), .78, .10, M.mortar.tinted(1.15, 1.06, .94), sag=0)
        place('statue_scholar', 2.0, -.08, 9.1, 'S', scale=.92)
        for x in (.6, 3.4, 13.6, 16.4):
            o.tub(x, 7.62, -.08, 1.0)
        f.bench(S, (14, 7), (2, 1), plan=False), c.lantern(S, 6.72, 1.75, D + .30, 60, 1.2, hang=.35), c.lantern(S, 10.28, 1.75, D + .30, 60, 1.2, hang=.35)
    greens((W + .28, 1.6), (W + .28, 5.4), (.4, 10.6), (16.4, 10.4))
    sign(S, 'bank', 11.3, D, .15)
    g.roofs(chimneys=((13.8, .6, 14.8, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
