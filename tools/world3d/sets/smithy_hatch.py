"""The smithy: fieldstone under dark slates, the forge hall open to the east through a wide hatch, a great chimney over the fire.

The owner about the refused one: complete bedroom walls, a better layout, display tables with swords and armour, mannequins in armour, better ends for the inner walls.

      0 1 2 3 4 5 6 7 8 9 0 1
  0   S S j . # c F F b M M #     F forge, looks south  b bellows  M smelter  c coal
  1   S . . . # q . . . M M #     q quenching trough
  2   S . . . # . . A . . g #     A anvil at the forge's corner  g grindstone
  3   . . . . . . . . . . i #     door to the store room, i bars of steel
  4   c b . . # . . C C C C #     C counter: closed at the east wall, open at the west
  5   # # # # # a . . . . . #
  6           # a T T . U U #     T swords on red cloth  U armour on red cloth  a suits of armour on their stands
  7           # a T T . U U #
  8           # . . . . . . #
  9           # # # # D # # #
Upstairs: the smith's bedroom under the gable, the apprentices' at the back, both with whole walls and a door.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hammer, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 12, 10
OAK, DARK = M.oak.tinted(.78, .58, .42), M.fieldstone.tinted(1.12, 1.02, .92)


def forge(S, g):
    with part('in_furniture'):
        place('st_forge', 6.75, 0, .86, 'S', scale=1.12), S.piece('forge', (6, 0), (2, 1), 'S', 'workstation', use=(6, 1), craft='smithing')
        own(S, 'sn_bellows', 8.18, .80, 'S', tag='bellows', scale=.92)
        place('st_smelter', 9.98, 0, 1.18, 'S', scale=.98), S.piece('smelter', (9, 0), (2, 2), 'S', 'workstation', use=(9, 2), craft='smelting')
        own(S, 'sn_anvil', 7.75, 2.45, 'W', use=(6, 2), scale=1.08)
        own(S, 'home_coal_bin', 5.38, .82, 'S', tag='ore_bin'), own(S, 'sn_quench', 5.18, 1.98, 'E', scale=1.05)
        own(S, 'home_grindstone', 11.05, 2.62, 'W', scale=1.05), own(S, 'home_steel_bars', 11.05, 3.50, 'E', scale=1.1)
    with part('in_props'):
        c.hearth_fire(S, 6.75, .92, 1.02, .26, 620, (0, 0, 1))
        lamp('A', (9.98, .75, 2.15), 150, WARM, .25, note=False)
        place('home_tool_wall', 5.22, .50, 2.20, 'E', scale=.8)
        bring('sn_tongs', 5.42, .10, F + .51, 0, 1.0), bring('sn_horseshoes', 8.2, .0, F + .49, 0, 1.0)
        o.wall_lamp(S, 'x', 4.72, 1.25, 1.95, 28), hammer(7.78, .92, 2.40, 40)
        place('fine_bucket', 8.75, 0, 2.05, 30)


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 8.55, 4.55, tint=(.9, .84, .8)), own(S, 'sn_goods_2', 10.55, 4.55, tint=(.9, .84, .8))
        S.floors[0]['furniture'][-1]['staff'] = [9, 3]
        own(S, 'home_t2_sword_table', 6.55, 7.35, 'S', scale=1.02), own(S, 'home_t2_armour_flat', 10.30, 7.30, 'S', scale=1.0)
        own(S, 'home_t2_suit_plate', 4.92, 6.25, 'E', scale=.96), own(S, 'home_suit_plate', 4.92, 7.25, 'E', scale=.96, tint=(1.9, 1.85, 1.8)), own(S, 'home_t2_suit_leather', 4.92, 8.25, 'E', scale=.96)
        own(S, 'fine_chest_shut', 6.62, 9.12, 'N', scale=.95)
    with part('in_props'):
        o.wall_lamp(S, 'x', 4.30, 6.75, 2.12, 30), o.wall_lamp(S, 'x', 4.30, 8.75, 2.0, 28)
        c.lantern(S, 9.55, 2.05, 4.6, 120, 1.2, hang=.55), place('coins', 8.0, 1.02, 4.55, 0)
        c.rug(8.5, 8.35, 1.5, 1.5, tint=(.55, .30, .26), edge=(.24, .20, .16))


def store(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 3.74, .80, scale=(.72, 1, 1), wear=OAK), own(S, 'fine_crates', 1.25, 4.98, 'N', scale=.90)
        f.barrel(S, (2, 4), at=(2.62, 5.05)), f.barrel(S, at=(3.30, 5.08), s=.92, plan=False)
        place('ore_heap', 3.65, 0, 2.05, 0, scale=.62), S.piece('ore_bin', (3, 1), (1, 1), 'W'), f.chest(S, (0, 3), 'E', 0, 0, (.25, .2))
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 3.42, 1.85, 30), c.coat(F + .06, 1.85, 4.75, (.40, .30, .22))


def outside_(S, g):
    with part('base'):
        flags(-.05, 6.05, 3.95, 9.6, -.085, M.mortar.tinted(.62, .57, .52), (.70, .58))
    with part('front_wall'):
        beam((W + .10, .98, .95), (W + .10, .98, 4.55), .36, .09, OAK, sag=0)                       # the sill of the wide hatch, its shutter propped up
        for i in range(12):
            z = 1.10 + i * .30
            beam((W + .06, 2.36, z), (W + .98, 2.72, z), .28, .04, OAK.tinted(.66, .50, .38), sag=0)
        for z in (1.2, 4.3):
            beam((W + .08, 1.62, z), (W + .86, 2.62, z), .05, .05, M.iron, sag=0)
        f.barrel(S, at=(.55, 6.55), plan=False, h=-.06), f.barrel(S, at=(1.25, 6.5), s=.92, plan=False, h=-.06)
        place('mine_cart', 2.35, -.08, 8.55, 25, scale=.88), place('ore_heap', 3.1, -.10, 6.95, 40, scale=.72)
        f.crate(S, at=(5.15, D + .45), s=.62, turn=5, plan=False, h=-.06), f.barrel(S, at=(11.2, D + .45), s=.95, plan=False, h=-.06)
        c.logs_pile(W + .08, -.08, 6.4, 1.6, .75, .42, 'z', .085)
    greens((W + .28, 5.3), (.2, 6.2), (3.8, 9.4))
    sign(S, 'blacksmith', 11.4, D, .10)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 6, 0, 3, 2, (.98, .92, .82)), ('z', 4, 4, 11, 5, (1.02, .88, .74))), looks=(('z', 6.6, 12, (.98, .92, .82)), ('w', 5, 10, (1.02, .88, .74))), tint=(1.0, .92, .80))
    with part('up_in_furniture'):
        bed(S, (7, 5), (2, 2), 8.05, 6.05, tint=(1.1, .55, .42), by=(1.20, 1.05, 1.24), fl=fl, floor=1)
        for i, x, z, w, kw in (('home_nightstand', 6.86, 5.42, 'S', {}), ('home_wardrobe', 9.75, 5.42, 'S', dict(tint=(1.5, 1.42, 1.34), scale=.92)), ('home_washstand', 4.95, 7.35, 'E', dict(scale=.76)), ('home_t2_suit_leather', 4.98, 9.15, 'E', dict(scale=.92))):
            own(S, i, x, z, w, h=fl, floor=1, **kw)
        f.chest(S, (10, 6), 'W', fl, 1, (.25, .1)), f.small_table(S, (6, 8), 'E', fl, 1, off=(-.1, .15), out=.72)
        bed(S, (7, 0), (1, 2), 7.62, 1.30, tint=(.70, .72, .78), by=(.90, .95, 1.16), fl=fl, floor=1), bed(S, (10, 0), (1, 2), 10.75, 1.30, tint=(.78, .66, .50), by=(.90, .95, 1.16), fl=fl, floor=1)
        f.chest(S, (8, 0), 'S', fl, 1, (.6, .30)), f.stool(S, (8, 2), fl, 1, (.05, .1))
        own(S, 'home_desk', 4.86, .82, h=fl, floor=1), f.chair(S, (4, 1), 'N', fl, 1, off=(.22, .15)), linen(S, (3, 0), 3.5, .58, fl, 1)
        f.bookshelf(S, (0, 4), 'E', fl, 1), own(S, 'fine_crates', 2.75, 5.02, 'N', h=fl, floor=1, scale=.72)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((7.6, 7.45, 3.0, 1.6, (.70, .34, .26), (.30, .22, .15)), (3.3, 2.75, 2.6, 1.3, (.52, .50, .46), (.26, .22, .18)), (9.2, 2.95, 2.2, 1.1, (.62, .50, .34), (.28, .22, .15))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((7, 7), (3, 2), (8, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 6.86, fl + .6, 5.42, 26), c.candle(S, 5.0, fl + .80, .80, 28), place('books', 4.45, fl + .80, .80, 20), c.candle(S, 6.4, fl + .78, 8.6, 24)
        hung('home_t2_shield_wall', 'S', 4.70, 8.05, fl + .45, .9)
        o.wall_lamp(S, 'z', F, 5.55, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 10.75, fl + 1.5, 30), o.wall_lamp(S, 'z', F, 9.20, fl + 1.6, 28), o.wall_lamp(S, 'x', 4.3, 6.3, fl + 1.2, 24)
        for x, z, power in ((7.6, 7.4, 110), (3.4, 2.8, 80), (9.0, 2.4, 85)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 5, 10, 8), floor=1), S.room('bedroom', (7, 1, 10, 3), floor=1)


def make(plan, preview):
    S = Set('smithy_hatch', W, D, 2, seed=61, storey=2.6, height=7.8, types=['blacksmith'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [6.75, 1.0, 1.2], [7.6, .8, 4.0]
    g = House(S, W, D, north=2.5, ZB=6, wing=(4, 12), roof='slate', tint=(.80, .78, .80), wall='stone', stone=M.fieldstone.tinted(1.16, 1.05, .92), lime=M.plaster.tinted(.96, .90, .78), gable='stone', pitch=1.16, back=4.75, door=(8.5, 'wing'), shutter=(.52, .24, .20))
    g.wall('x', 4, 0, 5, 3, look='fieldstone', tint=(1.28, 1.12, .92))
    g.stair()
    S.room('storeroom', (1, 1, 3, 4)), S.room('forge', (5, 1, 10, 4)), S.room('shop_floor', (5, 5, 10, 8), public=True)
    g.floor('flags', F, F, W - F, 5.72, (.70, .62, .54)), g.floor('flags', 4.3, 5.72, W - F, D - F, (.80, .70, .60))
    g.inside(look='fieldstone', tint=(1.28, 1.12, .92))
    forge(S, g), shop(S, g), store(S, g)
    g.light((6.4, 7.6, 60), (6.6, 7.2, 130), (9.4, 7.6, 110), (8.8, 2.8, 100), (2.6, 3.0, 120))
    g.front(windows=(('z', D, 6.2, 1.3, 1.0, .1), ('z', D, 10.4, 1.3, 1.0, .1), ('x', W, 7.6, 1.0, .9, .1), ('z', 6, 2.0, 1.0, .7, .3)), door_wood=(.62, .48, .38), open_=(('x', W, .95, 4.55, .96, 2.28),))
    outside_(S, g)
    g.roofs(dormers=((2.0, 'main', 4.9),), chimneys=((6.1, .15, 7.4, 1.35),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
