"""The long general store: fieldstone under slates, broadside to the street, a shop window either side of the door. After the approved store (store_wares.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S j . # s s s s . g f #     S stair  j store shelf   s shelves to the ceiling, the shopkeeper's side   g f grain, flour
  1   S . . . # . . . . . . . #
  2   S . . . # C C C C . . k #     C counter, closed at the inner wall, open at the east   k crates
  3   s . . . . . . . . . . . #     s sacks
  4   c . . b # . . . . . . . #     c crates  b barrels
  5   m . . . # T T . T T . T #     T the tables: produce, cloth, carved wares
  6   . . . . # T T . T T . T #     m chest
  7   . . . . # . . . . . . b #     b baskets
  8   # # # # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 9
OAK = M.oak.tinted(.90, .70, .52)
A, B_ = (.96, 1.0, .92), (1.08, .92, .80)


def shop(S):
    with part('in_furniture'):
        counter_l(S, 5.74, 2.52, 2, 0)
        S.floors[0]['furniture'][-1]['staff'] = [6, 1]
        own(S, 'sn_shelf_jars', 5.40, .80, wear=OAK), own(S, 'sn_shelf_cloth', 6.46, .80, wear=OAK), own(S, 'sn_shelf_ropes', 7.52, .80, wear=OAK), own(S, 'sn_seeds', 8.52, .82, wear=OAK)
        own(S, 'home_produce_table', 6.15, 5.75, 'S', scale=(1.05, 1.04, 1.12)), own(S, 'home_clothes_table', 8.95, 5.75, 'S', scale=(1.05, 1.04, 1.12)), own(S, 'home_wood_table', 11.75, 5.45, 'W', scale=(1.0, 1.04, 1.12))
        own(S, 'home_barrel_grain', 11.05, .75, scale=1.08), own(S, 'home_barrel_flour', 11.95, .78, scale=1.08), own(S, 'fine_crates', 12.0, 2.65, 'W', scale=.88)
        own(S, 'home_basket_fruit', 10.55, 7.95, 20, plan=False, scale=1.1), own(S, 'home_basket_greens', 11.25, 8.05, 60, plan=False, scale=1.1), own(S, 'home_basket_roots', 11.95, 7.85, 0, plan=False, scale=1.05), S.piece('basket', (11, 7), (1, 1), 'N')
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 10.1 if S.north is None else 10.4, 1.95, 30), o.wall_lamp(S, 'x', 4.72, 4.75, 1.95, 28), o.wall_lamp(S, 'x', 4.72, 6.9, 1.95, 28), c.lantern(S, 6.4, 2.05, 2.55, 300, 1.2, group='A', hang=.55)
        place('coins', 6.6, 1.02, 2.62, 0), c.rug(7.5, 7.75, 1.7, 1.0, tint=(.50, .58, .46), edge=(.30, .24, .15)), c.coat(4.78, 1.85, 7.6, (.40, .46, .36))


def store(S):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 3.70, .80, scale=(.78, 1, 1), wear=OAK.tinted(.8, .62, .46)), own(S, 'fine_crates', .98, 5.0, 'E', scale=.92)
        f.barrel(S, (3, 4), at=(3.85, 5.05)), f.barrel(S, at=(3.85, 5.75), s=.92, plan=False), f.sack(S, at=(.72, 3.45), s=1.05, plan=False), f.sack(S, at=(.70, 3.92), s=.9, plan=False), S.piece('sack', (0, 3), (1, 1), 'E')
        f.chest(S, (0, 6), 'E', 0, 0, (.1, .1)), own(S, 'home_barrel_grain', 1.95, 8.0, plan=False), own(S, 'home_parcels', 3.65, 7.85, 'N')
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 4.15, 1.95, 30), o.wall_lamp(S, 'x', F, 7.5, 1.95, 28), fa.litter(2.3, 4.6, 1.2, 1.0, n=10)


def upstairs(S, g):
    fl = g.attic(walls=(('z', 4, 0, 5, 3, B_), ('x', 6, 0, 8, 3, A)), looks=(('z', 6.6, 13, A), ('x', 4.6, 9, B_)))
    with part('up_in_furniture'):
        bed(S, (8, 0), (2, 2), 9.15, 1.22, tint=(.78, .92, .70), by=(1.20, 1.05, 1.24), fl=fl, floor=1)
        for i, x, z, w, kw in (('home_nightstand', 7.72, .62, 'S', {}), ('home_wardrobe', 11.35, .66, 'S', dict(tint=(1.5, 1.42, 1.34), scale=.92)), ('home_washstand', 7.25, 5.6, 'E', dict(scale=.76)), ('home_potted_tree', 7.25, 7.9, 'S', dict(scale=.85))):
            own(S, i, x, z, w, h=fl, floor=1, **kw)
        f.chest(S, (11, 3), 'W', fl, 1, (.1, .1)), f.small_table(S, (9, 5), 'W', fl, 1, off=(.3, .3), out=.80), f.chair(S, (10, 5), 'E', fl, 1, off=(.45, .25))
        bed(S, (0, 5), (1, 2), .95, 6.15, tint=(.62, .72, 1.5), by=(.90, .95, 1.16), fl=fl, floor=1), bed(S, (4, 5), (1, 2), 4.95, 6.15, tint=(1.0, .92, .55), by=(.90, .95, 1.16), fl=fl, floor=1), f.low_table(S, (2, 7), fl, 1, off=(.0, .1), size=(.85, .60)), f.stool(S, (1, 7), fl, 1, (.2, .2))
        linen(S, (3, 0), 3.5, .58, fl, 1), own(S, 'home_desk', 5.05, .82, h=fl, floor=1), f.chair(S, (4, 1), 'N', fl, 1, off=(.40, .15))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((9.4, 3.3, 3.0, 1.3, (.80, .46, .38), (.34, .22, .13)), (3.2, 2.9, 2.6, 1.2, (.66, .74, .48), (.30, .28, .16)), (2.95, 6.3, 1.7, 1.2, (.50, .60, .78), (.24, .26, .34)), (10.0, 5.95, 2.4, 2.0, (.62, .40, .30), (.30, .24, .15))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 7.72, fl + .6, .62, 26), c.candle(S, 5.25, fl + .80, .80, 28), place('books', 4.75, fl + .80, .80, 20), place('flowers', 9.9, fl + .80, 5.8)
        o.wall_lamp(S, 'z', F, 10.45, fl + 1.6, 28), o.wall_lamp(S, 'x', 6.72, 6.7, fl + 1.5, 28), o.wall_lamp(S, 'z', 4.72, 2.45, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 4.25, fl + 1.7, 24)
        for x, z, power in ((9.4, 3.0, 110), (9.8, 6.6, 90), (3.0, 6.6, 95), (3.4, 2.8, 80)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (7, 1, 11, 7), floor=1), S.room('bedroom', (1, 5, 5, 7), floor=1)


def make(plan, preview):
    S = Set('wares_long', W, D, 2, seed=317, storey=2.6, height=7.9, types=['general_store', 'shop'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.4, 1.9, 2.55], [6.6, .8, 4.4]
    g = House(S, W, D, north=9.6, roof='slate', tint=(.82, .82, .84), wall='stone', gable='framed', lime=M.plaster.tinted(1.9, 1.75, 1.45), pitch=1.0, door=(7.5, 'main'), shutter=(.34, .52, .38))
    g.wall('x', 4, 0, 7, 3, tint=(.98, .98, .86))
    g.stair()
    S.room('storeroom', (1, 1, 3, 7)), S.room('shop_floor', (5, 1, 11, 7), public=True)
    g.floor('flags', F, F, 4.46, D - F), g.floor('planks', 4.72, F, W - F, D - F, (.78, .60, .46))
    g.inside(looks=(('z', 0, 4.5, 'plaster', (.96, .90, .78)), ('x', 0, D, 'plaster', (.96, .90, .78))), tint=(.98, .98, .86))
    shop(S), store(S)
    g.light((2.4, 3.6, 120), (7.4, 4.2, 110), (10.6, 4.0, 120), (8.0, 7.6, 110))
    big = dict(low=.88, high=1.12, bars=(4, 3), shutters=False)
    g.front(windows=(('z', D, 5.45, 1.7, 1.0, .0, big), ('z', D, 9.9, 2.1, 1.0, .0, big), ('z', D, 2.2, 1.0, .8, .3), ('x', W, 2.6, 1.0, .9, .2), ('x', W, 6.4, 1.0, .9, .2)), door_wood=(.50, .62, .48))
    TR = building('trader_yard')
    TR.awning(4.40, 6.50, D + .02, D + .98, 2.50, 2.06, (.70, .34, .24), posts=False), TR.awning(8.75, 11.05, D + .02, D + .98, 2.50, 2.06, (.70, .34, .24), posts=False)
    with part('base'):
        flags(4.2, D + .05, 11.4, D + 1.0, -.085, M.mortar.tinted(.80, .68, .54), (.70, .5))
    with part('front_wall'):
        f.crate(S, at=(4.85, D + .42), s=.62, turn=4, plan=False, h=-.06), f.barrel(S, at=(5.65, D + .42), s=.9, plan=False, h=-.06), f.sack(S, at=(9.35, D + .42), s=1.05, plan=False, h=-.06), f.barrel(S, at=(10.1, D + .42), plan=False, h=-.06), f.crate(S, at=(10.85, D + .42), s=.64, turn=6, plan=False, h=-.06)
        h.split_logs(W, 3.9, 9, 5, 'x'), f.barrel(S, at=(.6, D + .42), plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 7.6), (1.4, D + .3))
    sign(S, 'general_store', 8.62, D, .55)
    g.roofs(dormers=((3.0, 'main', D - 1.1), (10.0, 'main', D - 1.1)), chimneys=((5.6, 1.2, 6.5, 2.1),), win=None, side=(1.2, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
