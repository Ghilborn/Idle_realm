"""The corner general store: white lime and timbers under clay tiles, the shop in a wing at the east end, goods under an awning in the angle. After the approved store (store_wares.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S j . # s s s s . g f #     S stair  j store shelf   s shelves to the ceiling   g f grain, flour
  1   S . . . # . . . . . . . #
  2   S . . . # C C C C . . . #     C counter, closed at the inner wall, open at the east
  3   s . . . . . . . . . . k #     s sacks  k crates
  4   c . b . # . . . . . . . #     c crates  b barrels
  5   # # # # # . T . T . T . #     T three tables in one row: produce, cloth, carved wares
  6    awning  # . T . T . T . #
  7             h . . . . . . #     h chest
  8             b . . . . . g #     b barrels  g baskets
  9             # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 13, 10, 6, 5
OAK = M.oak.tinted(.90, .70, .52)
A, B_ = (.96, 1.0, .92), (1.08, .92, .80)


def shop(S):
    with part('in_furniture'):
        counter_l(S, 6.32, 2.52, 2, 0)
        S.floors[0]['furniture'][-1]['staff'] = [6, 1]
        own(S, 'sn_shelf_jars', 5.98, .80, wear=OAK), own(S, 'sn_shelf_cloth', 7.04, .80, wear=OAK), own(S, 'sn_shelf_ropes', 8.10, .80, wear=OAK), own(S, 'sn_seeds', 9.10, .82, wear=OAK)
        own(S, 'home_produce_table', 7.05, 6.0, 'E', scale=(1.12, 1.04, 1.18)), own(S, 'home_clothes_table', 9.05, 6.0, 'E', scale=(1.12, 1.04, 1.18)), own(S, 'home_wood_table', 11.05, 6.0, 'E', scale=(1.02, 1.04, 1.18))
        S.north is not None or own(S, 'home_barrel_grain', 11.05, .75, scale=1.08), own(S, 'home_barrel_flour', 11.95, .78, scale=1.08), own(S, 'fine_crates', 12.0, 3.35, 'W', scale=.86)
        f.chest(S, (5, 7), 'E', 0, 0, (.35, .1)), f.barrel(S, (5, 8), at=(5.75, 8.75)), f.barrel(S, at=(6.45, 9.0), s=.9, plan=False)
        own(S, 'home_basket_fruit', 10.55, 8.95, 20, plan=False, scale=1.1), own(S, 'home_basket_greens', 11.25, 9.05, 60, plan=False, scale=1.1), own(S, 'home_basket_roots', 11.95, 8.85, 0, plan=False, scale=1.05), S.piece('basket', (11, 8), (1, 1), 'N')
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 10.1 if S.north is None else 11.5, 1.95, 30), o.wall_lamp(S, 'x', XA + F, 4.6, 1.95, 28), o.wall_lamp(S, 'x', XA + F, 6.6, 1.95, 28), c.lantern(S, 7.0, 2.05, 2.55, 300, 1.2, group='A', hang=.55)
        place('coins', 7.18, 1.02, 2.62, 0), c.rug(8.5, 8.75, 1.7, 1.2, tint=(.50, .58, .46), edge=(.30, .24, .15)), c.coat(XA + F + .06, 1.85, 8.3, (.40, .46, .36))


def store(S):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 3.70, .80, scale=(.78, 1, 1), wear=OAK.tinted(.8, .62, .46)), own(S, 'fine_crates', 1.05, 4.92, 'N', scale=.86)
        f.barrel(S, (2, 4), at=(2.45, 5.05)), f.barrel(S, at=(3.12, 5.12), s=.92, plan=False), f.sack(S, at=(.72, 3.45), s=1.05, plan=False), f.sack(S, at=(.70, 3.92), s=.9, plan=False), S.piece('sack', (0, 3), (1, 1), 'E')
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 4.4, 1.95, 30)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 4, 0, 3, 2, A), ('z', 3, 4, 12, None, A), ('z', 5, 5, 12, 8, B_)), looks=(('z', 4.6, 13, A), ('w', 5.6, 10, B_)))
    with part('up_in_furniture'):
        bed(S, (7, 0), (2, 2), 8.35, 1.22, tint=(.78, .92, .70), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 6.95, .62, h=fl, floor=1), own(S, 'home_wardrobe', 5.65, .64, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.88), own(S, 'home_washstand', 11.6, .64, h=fl, floor=1, scale=.76), f.chest(S, (10, 0), 'S', fl, 1, (.0, .1))
        bed(S, (6, 6), (1, 2), 6.55, 7.15, tint=(.62, .72, 1.5), by=(.90, .95, 1.16), fl=fl, floor=1), bed(S, (10, 6), (1, 2), 11.05, 7.15, tint=(1.0, .92, .55), by=(.90, .95, 1.16), fl=fl, floor=1), f.low_table(S, (8, 8), fl, 1, off=(.1, .0), size=(.85, .60)), f.stool(S, (7, 8), fl, 1, (.1, .1)), f.chest(S, (11, 8), 'W', fl, 1, (.1, .1))
        linen(S, (3, 0), 3.5, .58, fl, 1), own(S, 'home_desk', .78, 4.75, 'E', h=fl, floor=1), f.stool(S, (1, 4), fl, 1, (.25, .2)), own(S, 'home_parcels', 3.3, 5.0, 'N', h=fl, floor=1)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((8.4, 2.65, 2.6, .8, (.80, .46, .38), (.34, .22, .13)), (8.75, 7.2, 1.7, 1.3, (.50, .60, .78), (.24, .26, .34)), (2.5, 3.4, 1.9, 1.3, (.66, .74, .48), (.30, .28, .16)), (8.2, 4.95, 4.6, .8, (.62, .40, .30), (.30, .24, .15))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 6.95, fl + .6, .62, 26), c.candle(S, .78, fl + .80, 5.05, 28), place('books', .78, fl + .80, 4.45, 90), c.candle(S, 8.65, fl + .46, 8.5, 22)
        o.wall_lamp(S, 'z', F, 9.75, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 10.2, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 3.6, fl + 1.6, 28), o.wall_lamp(S, 'z', 3.72, 6.4, fl + 1.5, 26), o.wall_lamp(S, 'z', 3.72, 10.4, fl + 1.5, 26)
        for x, z, power in ((8.2, 2.3, 105), (8.7, 7.6, 110), (2.6, 3.4, 90)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 1, 11, 2), floor=1), S.room('bedroom', (6, 6, 11, 8), floor=1)


def make(plan, preview):
    S = Set('wares_corner', W, D, 2, seed=331, storey=2.6, height=7.8, types=['general_store', 'shop'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.4, 1.9, 2.55], [6.6, .8, 4.6]
    g = House(S, W, D, north=10.14, ZB=ZB, wing=(XA, W), roof='tile', tint=(1.0, .86, .76), wall='lime', lime=M.plaster.tinted(2.0, 1.9, 1.65), gable='framed', pitch=1.12, wpitch=1.02, door=(8.5, 'wing'), shutter=(.34, .44, .60))
    g.wall('x', XA, 0, 5, 3, tint=(.98, .98, .86), flush=True)
    g.stair()
    S.room('storeroom', (1, 1, 4, 4)), S.room('shop_floor', (6, 1, 11, 8), public=True)
    g.floor('flags', F, F, XA + .04, ZB - F), g.floor('planks', XA + F, F, W - F, ZB - F, (.78, .60, .46)), g.floor('planks', XA + F, ZB - F, W - F, D - F, (.78, .60, .46))
    g.inside(looks=(('z', 0, 4.5, 'plaster', (.96, .90, .78)), ('x', 0, 6, 'plaster', (.96, .90, .78))), tint=(.98, .98, .86))
    shop(S), store(S)
    g.light((2.4, 3.4, 110), (7.4, 4.0, 100), (10.4, 3.6, 110), (8.8, 8.4, 130))
    big = dict(low=.88, high=1.12, bars=(4, 3), shutters=False)
    g.front(windows=(('z', D, 6.55, 1.6, 1.0, .0, big), ('z', D, 10.7, 1.9, 1.0, .0, big), ('z', ZB, 2.2, 1.0, .7, .3), ('x', W, 2.4, 1.0, .8, .2), ('x', W, 6.6, 1.1, .9, .1)), door_wood=(.42, .52, .66))
    TR = building('trader_yard')
    TR.awning(5.55, 7.55, D + .02, D + .98, 2.50, 2.06, (.30, .42, .62), posts=False), TR.awning(9.6, 11.8, D + .02, D + .98, 2.50, 2.06, (.30, .42, .62), posts=False)
    with part('base'):
        flags(-.05, ZB + .05, XA - .05, D - .2, -.085, M.mortar.tinted(.80, .68, .54), (.70, .58))
    with part('front_wall'):
        f.barrel(S, at=(.55, ZB + .55), plan=False, h=-.06), f.barrel(S, at=(1.2, ZB + .5), s=.92, plan=False, h=-.06), f.crate(S, at=(3.45, ZB + .55), s=.78, turn=3, plan=False, h=-.06), f.crate(S, at=(3.42, ZB + .52), s=.56, turn=-14, h=.68, plan=False), place('barrow', 2.2, -.08, 8.2, 60, scale=.95)
        f.crate(S, at=(6.0, D + .42), s=.62, turn=4, plan=False, h=-.06), f.sack(S, at=(6.8, D + .42), s=1.0, plan=False, h=-.06), f.barrel(S, at=(10.35, D + .42), plan=False, h=-.06), f.crate(S, at=(11.2, D + .42), s=.64, turn=6, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 8.2), (4.4, 9.4))
    sign(S, 'general_store', 7.62, D, .55)
    g.roofs(dormers=((2.3, 'main', 4.9),), chimneys=((4.2, 1.2, 5.1, 2.1),), win=(1.4, 1.1), side=(1.0, .9))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
