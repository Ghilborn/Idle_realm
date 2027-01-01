"""The corner barracks: cut stone with battlements, the guards' wing at the west end, the yard with its straw soldiers in the angle on the east side. After the approved barracks (barrack_yard.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S . b w t t # a a a . w #     S stair  b bench  w weapon racks  t archery target   a suits of armour
  1   S . . . . . . # . . . . . #
  2   . . . . . . . # . . . . . #
  3   . . . . . . . . . . t t . #     t the table of swords
  4   d . . . . . . # . . . . c #     d straw soldiers  c chest
  5   . . . . . d b # . . . . . #     b barrel of staves
  6   # . # # # # # # # # # # # #
  7   . . . . s #                     s shelf
  8   . . T T . #      the yard       T the guards' table
  9   r . . . k #                     r weapon rack  k crates
 10   # # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402

RAIL = M.oak.tinted(.86, .62, .44)  # (the yard's fence in the library's oak: one part less outside)
models_.LESS.update(lantern_wall=.3, bed=.55, chest=.6, chair=.6, stool=.6, home_t2_weapon_rack=.75, home_t2_suit_plate=.8)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30

W, D = 14, 11
BY = building('barrack_yard')
ASH, OAK, STONE = k.ASH.tinted(1.28, 1.32, 1.40), BY.OAK, BY.STONE


def yard(S):
    with part('base'):
        flat([(6.05, -.085, D - .2), (W - .05, -.085, D - .2), (W - .05, -.085, 7.05), (6.05, -.085, 7.05)], M.dirt.tinted(1.15, 1.0, .82)), fa.litter(10, 9, 3.4, 1.5, h=-.07, n=26)
    with part('front_wall'):
        place('training_dummy', 8.1, -.08, 8.0, 'S', scale=.98), place('training_dummy', 10.3, -.08, 8.0, 'S', scale=.98), place('archery_target', 12.6, -.08, 7.85, 'S', scale=.98)
        for i in range(7):                                                                 # the fence towards the street, open in the middle
            if i != 3:
                bring('home_ring_rail', 6.72 + i * 1.12, -.08, D - .28, 0, (1.02, .82, 1), wear=RAIL)
        for z in (8.1, 9.2, 10.2):
            bring('home_ring_rail', W - .16, -.08, z, 90, (1.0, .82, 1), wear=RAIL)
    with part('up_front'):
        k.banner(1.05, 4.75, D + .05, .80, 1.8), k.banner(4.95, 4.75, D + .05, .80, 1.8)
    sign(S, 'barracks', 4.45, D, .15)
    greens((W + .4, 2.4), (W + .4, 5.6))


def upstairs(S, g):
    A, B_ = (1.0, .94, .84), (1.04, .92, .78)
    fl = g.attic(walls=(('x', 7, 0, 6, 3, A), ('z', 6, 0, 5, 3, B_)), looks=(('z', 7.6, 14, A), ('x', 6.6, 11, B_)), tint=A, eaves=False)
    blue, red = (.52, .62, .92), (1.0, .46, .40)
    with part('up_in_furniture'):
        bunk_row(S, fl, ((3, 3.62, red), (5, 5.62, red), (8, 8.62, blue), (10, 10.62, blue), (12, 12.72, blue)), (4.62, 9.62, 11.66))
        bed(S, (0, 4), (2, 1), 1.30, 4.72, 'E', tint=red, by=(.88, .95, 1.16), fl=fl, floor=1), S.floors[1]['furniture'][-1].update(tag='bunk')
        f.small_table(S, (4, 4), 'W', fl, 1, off=(-.1, .1), out=.72), own(S, 'home_t2_weapon_rack', 6.95, 5.15, 'W', h=fl, floor=1, tag='weapon_rack', scale=.9), f.chest(S, (0, 3), 'E', fl, 1, (.30, .1))
        own(S, 'home_washstand', 12.95, 3.4, 'W', h=fl, floor=1, scale=.76), f.round_table(S, (10, 4), h=fl, floor=1, chairs='EW', out=.90), own(S, 'home_t2_weapon_rack', 8.25, 5.6, 'E', h=fl, floor=1, tag='weapon_rack', scale=.9)
        # the captain's room, over the guards
        bed(S, (0, 7), (2, 2), 1.45, 7.98, tint=(.86, .30, .28), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 4.75, 7.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_nightstand', 2.65, 7.42, h=fl, floor=1, scale=.9)
        own(S, 'home_desk', .92, 9.75, 'E', h=fl, floor=1, scale=.95), f.stool(S, (1, 9), fl, 1, (.35, .2)), own(S, 'home_t2_suit_plate', 4.95, 9.45, 'W', h=fl, floor=1, scale=.92)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((4.2, 3.2, 2.6, 1.1, (.56, .26, .22), (.30, .22, .15)), (10.5, 3.2, 3.2, .9, (.30, .36, .54), (.24, .24, .28)), (3.2, 9.0, 1.7, 1.3, (.60, .24, .22), (.32, .24, .13))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        hung('home_t2_shield_wall', 'S', 6.62, 1.45, fl + .30), hung('home_t2_axe_wall', 'E', F - .1, 6.0, fl + .1), hung('home_t2_blade_wall', 'E', 7.62, 2.4, fl + .1)
        o.wall_lamp(S, 'z', F, 4.62, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 9.62, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 11.66, fl + 1.65, 28), o.wall_lamp(S, 'z', 6.72, 3.25, fl + 1.6, 26), o.wall_lamp(S, 'x', F, 3.5, fl + 1.65, 26)
        c.candle(S, .92, fl + .80, 10.05, 28), place('map', .92, fl + .80, 9.6, 90), c.candle(S, 4.4, fl + .78, 4.6, 24)
        for x, z, power in ((4.2, 3.4, 115), (10.6, 3.2, 125), (3.2, 8.8, 110)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('barracks_room', [[x, z] for z in range(1, 6) for x in range(1, 7) if not (x < 2 and z < 3)], floor=1), S.room('barracks_room', (8, 1, 12, 5), floor=1), S.room('bedroom', (1, 7, 4, 9), floor=1)


def make(plan, preview):
    S = Set('barrack_corner', W, D, 2, seed=367, storey=2.6, height=7.4, types=['barracks'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.6, 1.9, 3.6], [6.6, .8, 4.6]
    g = Fort(S, W, D, ASH, north=6.5, tops=(6.0, 5.55), ZB=7, wing=(0, 6), door=(3.5, 'wing'))
    g.wall('x', 7, 0, 6, 3, look='stone', tint=STONE), g.wall('z', 6, 0, 5, 1, look='stone', tint=STONE)
    g.stair()
    S.room('training_hall', (1, 1, 6, 5)), S.room('armoury_hall', (8, 1, 12, 5)), S.room('guard_room', (1, 7, 4, 9), public=True)
    g.floor('flags', F, F, W - F, 6.72, (.72, .64, .56)), g.floor('planks', F, 6.72, 6 - F, D - F, (.72, .55, .42))
    g.inside(look='stone', tint=STONE, posts=False)
    BY.drill(S, g), BY.armoury(S, g)
    with k.moved(S, -8, 0):
        BY.guards(S, g)
    g.light((3.8, 3.4, 90), (10.6, 3.2, 150), (3.0, 8.4, 140))
    g.outside(slits=(('z', 11, 1.5), ('z', 7, 8.2), ('z', 7, 11.6), ('x', 14, 2.0), ('x', 14, 5.0), ('x', 6, 8.8)), lancets=(('z', 11, 3.5), ('z', 7, 8.2), ('z', 7, 11.6), ('x', 14, 2.0), ('x', 14, 5.0), ('x', 6, 8.8)),
              piers=(('z', 11, .35), ('z', 11, 5.6), ('x', 14, .35), ('x', 14, 6.6), ('x', 6, 10.6), ('z', 7, 13.6)))
    yard(S)
    g.roofs(chimneys=((3.0, .55, 4.2, 1.35), (12.2, .55, 13.2, 1.35)))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
