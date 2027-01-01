"""The rangers' guild under one great thatched roof, its long side to the street: range and arrow store in front, workshop and the captain's office behind. After the approved guild (arrow_lodge.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402

f, c, o = furniture, clutter, outside
F = .30
W, D = 17, 13
AL = building('arrow_lodge', (("'home_t2_bow_table', 11.55, 8.6", "'home_t2_bow_table', 10.75, 10.3"), ("f.settle(S, (8, 9), (1, 2), 'W', fl, 1, off=(.1, .0))", "f.settle(S, (7, 9), (1, 2), 'W', fl, 1, off=(.1, .0))")))
models_.LESS.update(lantern_wall=.3, fine_crates=.18, bed=.45, chest=.5, chair=.5, bookshelf=.6, home_t2_bow_table=.7, home_t2_weapon_rack=.75, home_wood_table=.6, stool=.6)  # (seen small)


def arrows(S, g):
    """The store: sheaves of arrows, staves, straw for the targets."""
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 14.4, 7.24, tag='shelf'), own(S, 'home_desk', 15.9, 7.50, 'S', scale=1.05), f.barrel(S, (15, 10), at=(16.2, 10.4)), f.barrel(S, (15, 11), at=(16.15, 11.2), s=.9)
        own(S, 'out_hay_bale', 14.4, 11.3, 'S', scale=.75), own(S, 'fine_crates', 16.1, 9.3, 'W', scale=.8)
    with part('in_props'):
        AL.BG.arrows(16.2, .42, 10.4, 11, .10, .62), AL.BG.arrows(16.15, .38, 11.2, 9, .09, .60), fa.litter(14.9, 9.8, 1.0, .8, n=16), o.wall_lamp(S, 'z', 6.72, 15.0, 2.05, 28), o.wall_lamp(S, 'x', 13.72, 11.2, 1.95, 26)


def upstairs(S, g):
    a, b = (1.0, .92, .76), (.94, .96, .78)
    fl = g.attic(walls=(('x', 11, 0, 12, 3, a), ('z', 5, 0, 11, 8, b), ('z', 5, 11, 16, 13, a)), looks=(('z', 11.6, 17, a), ('x', 5.6, 13, b)), tint=(1.0, .94, .80))
    AL.bunks(S, fl), AL.captain(S, fl, 1), AL.landing(S, fl)
    with part('up_in_furniture'):
        own(S, 'fine_crates', 15.9, 6.6, h=fl, floor=1, scale=.8), f.barrel(S, (12, 6), h=fl, floor=1, at=(12.4, 6.5)), own(S, 'home_wood_table', 14.6, 8.7, 'S', h=fl, floor=1, tag='table'), f.stool(S, (14, 7), fl, 1, (.1, .1)), f.chest(S, (12, 8), 'E', fl, 1, (.1, .1))
    with part('up_in_props'):
        o.wall_lamp(S, 'z', 5.72, 14.9, fl + 1.5, 28), lamp('B', (14.4, fl + 1.9, 8.2), 105, CANDLE, .8, note=False), AL.BG.staff((14.0, fl + .84, 8.6), (15.3, fl + .84, 8.75), .022, AL.BG.YEW)
    S.room('bunk_room', (1, 6, 10, 11), floor=1), S.room('bedroom', (12, 1, 15, 4), floor=1), S.room('storeroom', (12, 6, 15, 11), floor=1)


def make(plan, preview):
    S = Set('archer_hall', W, D, 2, seed=569, storey=2.6, height=9.2, types=['rangers_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [5.2, 2.0, 9.4], [8.3, .8, 6.0]
    g = House(S, W, D, north=5.5, roof='thatch', wall='stone', stone=M.fieldstone.tinted(1.14, 1.10, 1.0), gable='boards', pitch=.86, door=(10.5, 'main'), shutter=(.30, .44, .28))
    g.wall('x', 12, 0, 6, 3, tint=(1.0, .92, .78)), g.wall('z', 6, 0, 16, 9, look='panel', tint=(1.0, .82, .64)), g.wall('x', 13, 6, 12, 9, tint=(1.0, .92, .78))
    g.stair()
    S.room('office', (13, 1, 15, 5)), S.room('workshop', (1, 1, 11, 5)), S.room('archery_range', (1, 7, 12, 11), public=True), S.room('storeroom', (14, 7, 15, 11))
    g.floor('planks', F, F, W - F, D - F, (.90, .70, .52))
    g.inside(look='panel', tint=(1.0, .82, .64), looks=(('z', 12.7, 17, 'plaster', (1.0, .92, .78)),))
    AL.archery(S, g), AL.workshop(S, g), AL.office(S, g), arrows(S, g)
    g.light((3.0, 3.0, 120), (6.8, 3.0, 170), (2.6, 9.4, 100), (14.6, 3.4, 130), (15.0, 9.8, 100))
    g.front(windows=(('z', D, 2.2, 1.3, .9, .0), ('z', D, 5.6, 1.3, .9, .0), ('z', D, 14.6, 1.3, .9, .0), ('x', W, 2.1, .9, .8, .0), ('x', W, 4.9, .9, .8, .0), ('x', W, 9.4, 1.0, .8, .0)), door_wood=(.40, .44, .26), hood=False, door_w=1.2)
    with part('front_wall'):
        place('archery_target', 3.9, -.08, D + .35, 'S', scale=.92), o.tub(8.2, D + .45, -.08, 1.0), f.bench(S, (6, D), (1, 1), plan=False), f.barrel(S, at=(12.9, D + .5), plan=False, h=-.06)
        for x in (9.35, 11.65):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    greens((W + .3, 1.8), (W + .3, 7.4), (W + .3, 11.6), (.4, D + .3))
    sign(S, 'rangers_guild', 12.4, D, .15)
    g.roofs(dormers=((4.0, 'main', D - 1.6), (8.4, 'main', D - 1.6), (12.8, 'main', D - 1.6)), chimneys=((13.2, .6, 14.2, 1.5),), win=None, side=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
