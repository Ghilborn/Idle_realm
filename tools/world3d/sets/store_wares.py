"""The general store: a white timbered house under brown shingles, its broad shop gable to the street with two show windows under a green awning.

The owner about the refused one: goods along the walls, three larger display tables in one row that face the same way, a counter with only one end open.

      0 1 2 3 4 5 6 7 8 9 0 1
  0   S S j . # r . s s s s #     S stair  j store shelf   r ropes   s shelves to the ceiling, the shopkeeper's side
  1   S . . . # . . . . . . #
  2   S . . . # . . C C C C #     C counter, closed at the wall, open at the west
  3   . . . . . . . . . . . #
  4   c c b . # b . T . T . T     T the three tables: produce, cloth, carved wares
  5   # # # # # b . T . T . T
  6           # . . . . . . #
  7           # k . . . . g #     k crates and sacks   g grain
  8           # # # D # # # #
Upstairs: the landing with the shop's books, the parents under the gable, the children at the back.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside

W, D = 12, 9
OAK = M.oak.tinted(.90, .70, .52)


def shop(S, g):
    with part('in_furniture'):
        counter_l(S, 8.72, 2.52, 2, 0)
        S.floors[0]['furniture'][-1]['staff'] = [8, 1]
        own(S, 'sn_seeds', 7.62, .82, wear=OAK), own(S, 'sn_shelf_jars', 8.72, .80, wear=OAK), own(S, 'sn_shelf_cloth', 9.78, .80, wear=OAK), bring('sn_shelf_ropes', 10.84, 0, .80, 0, (1, .96, 1), wear=OAK), S.piece('shelf', (10, 0), (1, 1))
        # three tables in one row, all the same way round
        own(S, 'home_produce_table', 6.55, 5.35, 'E', scale=(1.18, 1.04, 1.22)), own(S, 'home_clothes_table', 8.55, 5.35, 'E', scale=(1.18, 1.04, 1.22)), own(S, 'home_wood_table', 10.55, 5.35, 'E', scale=(1.06, 1.04, 1.22))
        # along the walls
        own(S, 'fine_chest_shut', 5.35, 1.02, 'E'), own(S, 'home_barrel_flour', 5.12, 2.10, 'E', scale=1.05, plan=False), own(S, 'home_barrel_grain', 5.12, 2.75, 'E', scale=1.05)
        f.barrel(S, (4, 6), at=(4.72, 6.30)), f.barrel(S, at=(4.70, 6.95), s=.9, plan=False)
        own(S, 'fine_crates', 5.12, 8.02, 'N', scale=.95)
        own(S, 'fine_sacks', 9.62, 8.02, 'N', scale=.95), own(S, 'home_basket_fruit', 10.52, 8.22, 20, plan=False, scale=1.1), own(S, 'home_basket_greens', 11.02, 8.05, 60, plan=False, scale=1.1), own(S, 'home_basket_roots', 11.12, 7.42, 0, plan=False, scale=1.05)
        S.piece('basket', (10, 7), (1, 1), 'N')
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 7.0, 1.95, 30), o.wall_lamp(S, 'x', 4.72, 3.98 - .1, 1.85, 28), o.wall_lamp(S, 'x', 4.30, 7.05, 1.9, 28)
        c.lantern(S, 8.72, 2.05, 2.55, 300, 1.2, group='A', hang=.55)
        S.north is None and place('home_herb_rail', 6.0, .42, F + .52, 'S')
        place('coins', 8.2, 1.02, 2.62, 0)
        c.rug(7.6, 7.05, 1.5, 1.3, tint=(.50, .58, .46), edge=(.30, .24, .15))


def store(S, g):
    """Behind the shop: the store room, with the stair to the rooms above."""
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 3.74, .80, scale=(.72, 1, 1), wear=OAK.tinted(.8, .62, .46))
        own(S, 'fine_crates', 1.35, 4.98, 'N', scale=.92)
        f.barrel(S, (2, 4), at=(2.42, 5.05)), f.barrel(S, at=(3.05, 5.12), s=.92, plan=False)
        f.sack(S, at=(.72, 3.75), s=1.05, plan=False), f.sack(S, at=(.70, 4.22), s=.9, plan=False), S.piece('sack', (0, 3), (1, 1), 'E')
        f.chest(S, (3, 4), 'W', 0, 0, (.28, -.05))
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 3.62, 1.85, 30), c.coat(F + .06, 1.85, 4.55, (.40, .46, .36))


def outside_(S, g):
    TR = building('trader_yard')
    TR.awning(4.35, 6.85, D + .02, D + .98, 2.62, 2.16, (.30, .52, .34), posts=False), TR.awning(8.15, 11.75, D + .02, D + .98, 2.62, 2.16, (.30, .52, .34), posts=False)
    with part('base'):
        flags(-.05, 6.05, 3.95, 8.7, -.085, M.mortar.tinted(.80, .68, .54), (.70, .58))
        flags(4.0, D + .05, 11.9, D + 1.0, -.085, M.mortar.tinted(.80, .68, .54), (.70, .5))
    with part('front_wall'):
        f.crate(S, at=(4.75, D + .42), s=.62, turn=4, plan=False, h=-.06), f.crate(S, at=(5.55, D + .44), s=.56, turn=-8, plan=False, h=-.06), f.barrel(S, at=(6.35, D + .42), s=.9, plan=False, h=-.06)
        f.sack(S, at=(9.0, D + .42), s=1.05, plan=False, h=-.06), f.sack(S, at=(9.45, D + .52), s=.9, plan=False, h=-.06), f.barrel(S, at=(10.35, D + .42), plan=False, h=-.06), f.crate(S, at=(11.2, D + .42), s=.64, turn=6, plan=False, h=-.06)
        # the corner beside the shop: barrels, crates, a bench
        f.barrel(S, at=(.55, 6.55), plan=False, h=-.06), f.barrel(S, at=(1.2, 6.5), s=.92, plan=False, h=-.06), f.crate(S, at=(3.45, 6.55), s=.78, turn=3, plan=False, h=-.06), f.crate(S, at=(3.42, 6.52), s=.56, turn=-14, h=.68, plan=False), f.crate(S, at=(3.5, 7.35), s=.60, turn=12, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 6.2), (.2, 6.3), (3.7, 8.5))

    sign(S, 'general_store', 11.55, D, .55)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 6, 0, 3, 2, (.96, 1.0, .92)), ('z', 4, 4, 11, 5, (1.08, .92, .80))), looks=(('z', 6.6, 12, (.96, 1.0, .92)), ('w', 5, 9, (1.08, .92, .80))))
    with part('up_in_furniture'):
        # the parents under the gable
        bed(S, (7, 5), (2, 2), 8.05, 6.05, tint=(.78, .92, .70), by=(1.20, 1.05, 1.24), fl=fl, floor=1)
        for i, x, z, w, kw in (('home_nightstand', 6.86, 5.42, 'S', {}), ('home_wardrobe', 9.75, 5.42, 'S', dict(tint=(1.5, 1.42, 1.34), scale=.92)), ('home_armchair', 9.62, 7.95, 'W', {}), ('home_washstand', 4.92, 7.35, 'E', dict(scale=.76))):
            own(S, i, x, z, w, h=fl, floor=1, **kw)
        f.chest(S, (10, 6), 'W', fl, 1, (.25, .1)), own(S, 'home_potted_tree', 5.05, 8.35, h=fl, floor=1, scale=.85)
        # the children at the back
        bed(S, (7, 0), (1, 2), 7.62, 1.30, tint=(.62, .72, 1.5), by=(.90, .95, 1.16), fl=fl, floor=1), bed(S, (10, 0), (1, 2), 10.75, 1.30, tint=(1.0, .92, .55), by=(.90, .95, 1.16), fl=fl, floor=1)
        own(S, 'home_nightstand', 9.18, .62, h=fl, floor=1)
        f.low_table(S, (9, 2), fl, 1, off=(-.1, .1), size=(.60, .85)), f.stool(S, (8, 2), fl, 1, (.05, .1))
        # the landing: the shop's books
        own(S, 'home_desk', 4.86, .82, h=fl, floor=1), f.chair(S, (4, 1), 'N', fl, 1, off=(.22, .15))
        linen(S, (3, 0), 3.5, .58, fl, 1)
        own(S, 'home_parcels', 5.92, 1.02, 'W', h=fl, floor=1), f.bookshelf(S, (0, 4), 'E', fl, 1)
        f.crate(S, (2, 4), at=(2.62, 4.72), h=fl, s=.62, floor=1), own(S, 'home_basket_grain', 3.42, 4.85, h=fl, floor=1, plan=False)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((7.6, 7.35, 3.2, 1.6, (.80, .46, .38), (.34, .22, .13)), (3.3, 2.75, 2.6, 1.3, (.66, .74, .48), (.30, .28, .16)), (9.2, 2.95, 2.2, 1.1, (.50, .60, .78), (.24, .26, .34))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((7, 7), (3, 2), (8, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 6.86, fl + .6, 5.42, 26), c.candle(S, 9.18, fl + .6, .62, 26), c.candle(S, 5.0, fl + .80, .80, 28), place('books', 4.45, fl + .80, .80, 20)
        o.wall_lamp(S, 'z', F, 5.55, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 10.75, fl + 1.5, 30), o.wall_lamp(S, 'z', F, 8.55, fl + 1.6, 26), o.wall_lamp(S, 'x', 4.3, 6.3, fl + 1.2, 24)
        c.picture('z', 4.74, 8.05, fl + 1.52, .72, .46, M.canvas.tinted(1.2, 1.05, .8))
        for x, z, power in ((7.6, 7.2, 110), (3.4, 2.8, 80), (9.0, 2.4, 85)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 5, 10, 7), floor=1), S.room('bedroom', (7, 1, 10, 3), floor=1)


F = .30


def make(plan, preview):
    S = Set('store_wares', W, D, 2, seed=51, storey=2.6, height=7.4, types=['general_store', 'shop'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [8.72, 1.9, 2.55], [6.4, .8, 4.6]
    g = House(S, W, D, north=6.5, ZB=6, wing=(4, 12), roof='shingle', tint=(1.05, .84, .66), wall='lime', lime=M.plaster.tinted(1.10, 1.04, .92), gable='framed', pitch=1.16, back=4.75, door=(7.5, 'wing'), shutter=(.34, .52, .38))
    g.wall('x', 4, 0, 5, 3, tint=(.98, .98, .86))
    g.stair()
    S.room('storeroom', (1, 1, 3, 4)), S.room('shop_floor', (5, 1, 10, 7), public=True)
    g.floor('planks', 4.72, F, W - F, 5.72, (.78, .60, .46)), g.floor('planks', 4.3, 5.72, W - F, D - F, (.78, .60, .46)), g.floor('flags', F, F, 4.46, 5.72)
    g.inside(looks=(('z', 0, 4.5, 'plaster', (.96, .90, .78)), ('x', 0, 6, 'plaster', (.96, .90, .78))), tint=(.98, .98, .86))
    shop(S, g), store(S, g)
    g.light((7.6, 6.9, 150), (9.2, 1.2, 90), (6.0, 3.4, 80), (2.6, 3.0, 120))
    g.front(windows=(('z', D, 5.55, 1.7, 1.0, .0, dict(low=.88, high=1.12, bars=(4, 3), shutters=False)), ('z', D, 9.95, 2.3, 1.0, .0, dict(low=.88, high=1.12, bars=(5, 3), shutters=False)), ('x', W, 3.0, 1.0, .8, .2), ('x', W, 6.6, 1.0, .9, .1), ('z', 6, 2.0, 1.0, .7, .3)), door_wood=(.50, .62, .48))
    outside_(S, g)
    g.roofs(dormers=((2.0, 'main', 4.9),), chimneys=((4.2, 1.2, 5.1, 2.1),), win=(1.5, 1.15))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
