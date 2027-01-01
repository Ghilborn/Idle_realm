"""The bank under one great roof, its long side to the street: the counter hall on the left, the vault behind its iron gate, the clerk's office in the corner by the street. After the approved bank (coin_house.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 11
HX = building('coin_house', (("fl = g.attic(walls=(('x', 8, 0, 6, 3, (1.0, .92, .80)), ('z', 5, 0, 8, 4, (.92, .98, .88))), looks=(('z', 8.6, 13, (1.0, .92, .80)), ('x', 5.6, 11, (.92, .98, .88))), tint=(1.02, .96, .84))", "fl = g.fl"), ("own(S, 'fine_bench', 7.85, 8.35, 'W', scale=.98, tint=(.8, .72, .68))", "own(S, 'fine_bench', 7.0, 9.72, 'N', scale=.98, tint=(.8, .72, .68))"), ("own(S, 'home_potted_tree', 7.75, 9.75, scale=1.1)", "own(S, 'home_potted_tree', 7.95, 7.05, scale=1.1)"), ("S.room('guard_room', (9, 1, 11, 5), floor=1)", "S.room('guard_room', (9, 1, 11, 9), floor=1)")))
STONE = M.fieldstone.tinted(1.22, 1.16, 1.08)


def office(S, g):
    """The clerk's own room by the street."""
    with part('in_furniture'):
        own(S, 'home_desk', 11.0, 9.0, 'S', scale=.95), f.chair(S, (10, 7), 'S', 0, 0, off=(.3, .45)), own(S, 'home_sideboard', 11.4, 7.22, 'S', scale=.9)
        own(S, 'home_potted_tree', 12.1, 9.8, scale=.95)
    with part('in_props'):
        c.candle(S, 11.4, .80, 8.95, 26), place('books', 10.7, .80, 8.97, 12), place('coins', 11.05, .80, 9.1), o.wall_lamp(S, 'z', 6.72, 10.2, 2.05, 28), c.rug(10.8, 8.7, 2.0, 1.5, tint=(.36, .40, .52), edge=(.26, .24, .20))


def upstairs(S, g):
    a, b = (1.0, .92, .80), (.92, .98, .88)
    g.fl = fl = g.attic(walls=(('x', 8, 0, 10, 3, a), ('z', 5, 0, 8, 4, b)), looks=(('z', 8.6, 13, a), ('x', 5.6, 11, b)), tint=(1.02, .96, .84))
    HX.upstairs(S, g)
    with part('up_in_furniture'):
        f.settle(S, (9, 7), (1, 2), 'E', fl, 1, off=(.1, .0)), f.chest(S, (11, 7), 'W', fl, 1, (.1, .1)), own(S, 'home_potted_tree', 11.9, 9.3, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        c.rug(10.9, 7.9, 1.5, 1.8, fl + .015, (.36, .36, .52), (.24, .24, .28)), o.wall_lamp(S, 'x', 8.72, 7.2, fl + 1.5, 28), lamp('B', (10.6, fl + 1.9, 7.6), 85, CANDLE, .8, note=False)


def make(plan, preview):
    S = Set('coin_hall', W, D, 2, seed=571, storey=2.6, height=8.9, types=['bank'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.5, 2.4, 7.3], [6.4, .8, 5.0]
    g = House(S, W, D, north=2.5, roof='tile', tint=(.86, .74, .62), wall='stone', stone=STONE, gable='stone', pitch=.92, door=(4.5, 'main'), shutter=None)
    g.wall('x', 8, 0, 6, 2, look='stone', tint=(1.3, 1.22, 1.1)), g.wall('z', 6, 8, 12, None, look='stone', tint=(1.3, 1.22, 1.1)), g.wall('x', 8, 6, 10, 8, look='panel', tint=(1.0, .94, .82))
    g.stair()
    S.room('vault', (9, 1, 11, 5)), S.room('counting_room', (1, 1, 7, 9), public=True), S.room('office', (9, 7, 11, 9))
    g.floor('marble', F, F, 8.46, D - F), g.floor('flags', 8.72, F, W - F, 6.46, (.72, .68, .64)), g.floor('planks', 8.72, 6.46, W - F, D - F, (.80, .62, .48))
    g.inside(tint=(1.02, .96, .84), looks=(('x', 3.0, 11, 'panel', (1.0, .94, .82)), ('z', 8.7, 13, 'stone', (1.3, 1.22, 1.1))))
    HX.hall(S, g), HX.vault(S, g), office(S, g)
    g.light((3.6, 2.6, 110), (2.2, 7.6, 100), (6.6, 6.4, 80), (10.6, 3.2, 230), (10.8, 8.6, 95))
    bar = dict(bars=(5, 2)); low = dict(low=1.35, high=.6, bars=(5, 2))
    g.front(windows=(('z', D, 1.6, 1.1, .9, .0, bar), ('z', D, 7.6, .9, .9, .0, bar), ('z', D, 10.9, 1.1, .9, .0, bar), ('x', W, 2.0, .7, .7, .0, low), ('x', W, 4.9, .7, .7, .0, low), ('x', W, 8.7, .9, .9, .0, bar)), door_wood=(.42, .30, .26), hood=False, door_w=1.2)
    with part('front_wall'):
        for x in (3.35, 5.65):
            place('home_column', x, -.05, D + .55, 'S', (1.5, 1.42, 1.3), scale=(1.0, 1.02, 1.0))
        beam((3.0, 2.22, D + .52), (6.0, 2.22, D + .52), .62, .20, M.mortar.tinted(1.05, .97, .86), sag=0), beam((2.9, 2.36, D + .52), (6.1, 2.36, D + .52), .78, .10, M.mortar.tinted(1.15, 1.06, .94), sag=0)
        o.tub(2.6, D + .5, -.08, 1.0), o.tub(9.4, D + .5, -.08, 1.0), o.tub(12.4, D + .5, -.08, 1.0)
        c.lantern(S, 2.72, 1.75, D + .30, 60, 1.2, hang=.35), c.lantern(S, 6.28, 1.75, D + .30, 60, 1.2, hang=.35)
    greens((W + .28, 1.6), (W + .28, 6.8), (-.2, D + .3))
    sign(S, 'bank', 8.6, D, .15)
    g.roofs(dormers=((2.6, 'main', D - 1.4), (10.2, 'main', D - 1.4)), chimneys=((9.8, .6, 10.8, 1.5),), win=None, side=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
