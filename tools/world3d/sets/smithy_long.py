"""The long smithy: fieldstone under red tiles, one house along the street. The store with the stair in the west, the forge hall open to the street through a wide hatch, the shop with swords and armour in a room of its own in the east. After the approved smithy (smithy_hatch.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   S S j . # c F F b M M # . C C #     F forge  b bellows  M smelter  c coal   C counter
  1   S . . . # q . . . M M # . . . #     q quenching trough
  2   S . . . # . . A . . g # . . . #     A anvil  g grindstone
  3   k . . . . . . . . . i . a . . #     i bars of steel   a suits of armour
  4   c b . . # . . . . . . # a T T #     T swords on red cloth
  5   . . . . # . U U . . . # a T T #     U armour on a table, by the hatch
  6   . . . . # . U U . . . # . . . #
  7   # # # # # h h h h h h # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 8
SM = building('smithy_hatch')
UP = building('farmhouse_long', (("own(S, 'st_loom', 12.1, 4.95, 'S', h=fl, floor=1, scale=.92), craft.seat(S, (11, 6), 'N', fl, 1, (.55, -.12))", "own(S, 'home_t2_suit_plate', 11.0, 5.2, 'E', h=fl, floor=1, scale=.92)"), ("S.room('weaving_room'", "S.room('storeroom'"),
                                 ("((11.1, 5.4, (.80, .30, .22)), (11.3, 5.75, (.92, .86, .70)), (13.4, 5.2, (.36, .44, .60)))", "()"), ("tint=(.75, .95, .62), by", "tint=(1.05, .52, .40), by")))
TINT = (1.28, 1.12, .92)


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 13.95, 2.35, tint=(.9, .84, .8))
        S.floors[0]['furniture'][-1]['staff'] = [13, 1]
        own(S, 'home_t2_sword_table', 14.25, 5.0, 'W', scale=1.0)
        own(S, 'home_t2_suit_plate', 12.32, 4.35, 'E', scale=.96), own(S, 'home_suit_plate', 5.32, 4.9, 'E', scale=.96, tint=(1.9, 1.85, 1.8))
        own(S, 'sn_shelf_ropes', 14.1, .80, wear=SM.OAK, tag='shelf')
    with part('in_props'):
        o.wall_lamp(S, 'x', 11.72, 1.9, 2.0, 28), o.wall_lamp(S, 'x', 11.72, 3.85, 2.12, 30), o.wall_lamp(S, 'z', F, 13.0, 2.0, 28), c.lantern(S, 13.4, 2.05, 4.0, 130, 1.2, hang=.55), place('coins', 13.5, 1.02, 2.4, 0)
        c.rug(13.4, 6.4, 1.3, .9, tint=(.55, .30, .26), edge=(.24, .20, .16))


def make(plan, preview):
    S = Set('smithy_long', W, D, 2, seed=463, storey=2.6, height=8.0, types=['blacksmith'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.75, 1.0, 1.2], [8.0, .8, 4.0]
    g = House(S, W, D, north=2.5, roof='tile', tint=(.92, .72, .62), wall='stone', stone=M.fieldstone.tinted(1.16, 1.05, .92), gable='stone', pitch=1.02, door=(13.5, 'main'), shutter=(.52, .24, .20))
    g.wall('x', 4, 0, 7, 3, look='fieldstone', tint=TINT), g.wall('x', 11, 0, 7, 5, look='fieldstone', tint=TINT)
    g.stair()
    S.room('storeroom', (1, 1, 3, 6)), S.room('forge', (5, 1, 10, 6)), S.room('shop_floor', (12, 1, 14, 6), public=True)
    g.floor('flags', F, F, 11.46, D - F, (.70, .62, .54)), g.floor('planks', 11.72, F, W - F, D - F, (.72, .55, .42))
    g.inside(look='fieldstone', tint=TINT)
    SM.forge(S, g), SM.store(S, g), shop(S, g)
    with part('in_furniture'):
        own(S, 'home_t2_armour_flat', 7.0, 5.55, 'S', scale=1.0), own(S, 'fine_crates', 1.2, 6.55, 'N', scale=.86)
    with part('in_props'):
        o.wall_lamp(S, 'x', 4.72, 6.2, 1.95, 28), c.lantern(S, 8.6, 2.05, 5.2, 120, 1.2, hang=.55), o.wall_lamp(S, 'x', F, 5.9, 1.95, 26)
    g.light((8.2, 5.8, 120), (8.8, 2.8, 100), (2.6, 3.4, 110), (13.4, 3.8, 90))
    g.front(windows=(('z', D, 2.0, 1.1, .9, .1), ('z', D, 15.0, .8, .9, .1), ('x', W, 2.4, 1.0, .9, .1), ('x', W, 5.6, 1.0, .9, .1)), door_wood=(.62, .48, .38), open_=(('z', D, 5.6, 10.6, .96, 2.28),))
    with part('front_wall'):
        beam((5.6, .98, D + .10), (10.6, .98, D + .10), .36, .09, SM.OAK, sag=0)                   # the sill of the wide hatch, its shutter propped up
        for i in range(17):
            x = 5.72 + i * .30
            beam((x, 2.36, D + .06), (x, 2.72, D + .98), .28, .04, SM.OAK.tinted(.66, .50, .38), sag=0, up=(0, 1, 0))
        for x in (5.9, 10.3):
            beam((x, 1.62, D + .08), (x, 2.62, D + .86), .05, .05, M.iron, sag=0)
        f.barrel(S, at=(3.6, D + .45), plan=False, h=-.06), f.barrel(S, at=(4.3, D + .5), s=.92, plan=False, h=-.06), place('ore_heap', .9, -.10, D + .7, 40, scale=.72)
        c.logs_pile(W + .08, -.08, 4.0, 1.6, .75, .42, 'z', .085)
    greens((W + .28, 1.4), (W + .28, 7.3))
    sign(S, 'blacksmith', 12.35, D, .10)
    g.roofs(dormers=((2.6, 'main', D - 1.1), (12.6, 'main', D - 1.1)), chimneys=((6.1, .15, 7.4, 1.35),), win=None, side=(1.1, 1.0))
    UP.upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
