"""The long barracks: one block of cut stone with battlements, broadside to the street, the guard room behind the door, the training hall at the west end, the armoury behind the guards. After the approved barracks (barrack_yard.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   S S . w w . . # a a a . w w #     S stair  w weapon racks   a suits of armour
  1   S . . . . . . # . . . . . . #
  2   . . . . . . . # . . t t . . #     t the table of swords
  3   d . . . . . . # . . . . . c #     d straw soldiers  c chest
  4   . . . . . . . # # # # . # # #     the ring is drawn on the floor in lime
  5   . . . . . . . # r . . . . s #     r weapon rack  s shelf
  6   b . . . . d . . . . . T T k #     T the guards' table  b barrel of staves  k crates
  7   . . . . . . . # . . . . . . #
  8   # # # # # # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hung, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402

models_.LESS.update(lantern_wall=.3, bed=.55, chest=.6, chair=.6, stool=.6, home_t2_weapon_rack=.75, home_t2_suit_plate=.8)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 9
BY = building('barrack_yard')
ASH, OAK, STONE = k.ASH.tinted(1.62, 1.44, 1.18), BY.OAK, BY.STONE


def drill(S):
    with part('in_furniture'):
        place('training_dummy', 1.02, 0, 4.05, 'E', scale=.88), S.piece('training_dummy', (0, 3), (1, 1), 'E'), place('training_dummy', 5.25, 0, 7.35, 'N', scale=.88), S.piece('training_dummy', (5, 6), (1, 1), 'N')
        own(S, 'home_t2_weapon_rack', 3.55, .72, tag='weapon_rack'), own(S, 'home_t2_weapon_rack', 5.95, .72, tag='weapon_rack') if S.north is None else own(S, 'home_t2_weapon_rack', 6.75, .72, tag='weapon_rack')
        f.barrel(S, (0, 6), at=(.80, 6.5), s=.9), own(S, 'fine_bench', 7.05, 2.35, 'W', scale=.95, tag='bench')
    with part('in_props'):
        for i in range(5):
            a = math.tau * i / 5
            staff((.80 + .1 * math.cos(a), .4, 6.5 + .1 * math.sin(a)), (.80 + .24 * math.cos(a), 1.75 + .1 * (i % 2), 6.5 + .24 * math.sin(a)), .02)
        hung('home_t2_shield_wall', 'E', F, 5.35, .2), hung('home_t2_axe_wall', 'E', F, 6.35, .5)
        o.wall_lamp(S, 'z', F, 2.62, 2.02, 30), o.wall_lamp(S, 'x', F, 4.15, 2.1, 28), o.wall_lamp(S, 'x', F, 7.2, 2.1, 28), c.lantern(S, 3.9, 2.05, 4.2, 300, 1.25, group='A', hang=.55), fa.litter(3.9, 4.3, 2.2, 1.6, n=30)
        for x0, z0, x1, z1 in ((2.3, 2.9, 5.5, 2.9), (2.3, 5.7, 5.5, 5.7), (2.3, 2.9, 2.3, 5.7), (5.5, 2.9, 5.5, 5.7)):
            beam((x0, .010, z0), (x1, .010, z1), .07, .010, M.canvas.tinted(1.0, .95, .85), sag=0)


def armoury(S):
    with part('in_furniture'):
        for i, x in (('home_t2_suit_plate', 8.35), ('home_t2_suit_leather', 9.35), ('home_t2_suit_plate', 10.35)):
            own(S, i, x, .74, 'S', scale=.95, tint=(1.9, 1.85, 1.8), tag='armour_stand')
        for x in (12.25, 13.45):
            own(S, 'home_t2_weapon_rack', x, .72, 'S', tag='weapon_rack', scale=.95)
        own(S, 'home_t2_sword_table', 10.85, 2.75, 'S', scale=1.0), own(S, 'cr_chest', 13.95, 3.45, 'W', tag='chest')
    with part('in_props'):
        hung('home_t2_spear_wall', 'E', 7.72, 2.75), o.wall_lamp(S, 'z', F, 11.35, 2.15, 30), o.wall_lamp(S, 'x', 7.72, 1.35, 2.0, 28), c.rug(10.85, 2.85, 3.2, 1.7, tint=(.46, .20, .18), edge=(.28, .22, .14))


def guards(S):
    with part('in_furniture'):
        f.table(S, (11, 6), (2, 1)), f.stool(S, (12, 5), 0, 0, (.1, .15)), f.stool(S, (11, 7), 0, 0, (-.05, -.15)), f.chair(S, (10, 6), 'E', 0, 0, off=(.1, 0))
        own(S, 'sn_shelf_ropes', 13.55, 5.22, 'S', wear=OAK, tag='shelf'), own(S, 'fine_crates', 14.0, 6.75, 'W', scale=.75), own(S, 'home_t2_weapon_rack', 8.75, 5.18, 'S', tag='weapon_rack', scale=.95)
    with part('in_props'):
        hung('home_key_board', 'S', 4.72, 10.25, tint=(1.4, 1.3, 1.2)), hung('home_t2_shield_wall', 'E', 7.72, 7.75, .1)
        place('mug_full', 11.6, .80, 6.4, 0), place('mug_empty', 12.4, .80, 6.6, 0), c.candle(S, 12.0, .80, 6.5, 34), place('cards', 12.65, .80, 6.35, 15)
        o.wall_lamp(S, 'z', 4.72, 12.65, 1.95, 28), c.rug(9.5, 7.0, 1.2, 1.3, tint=(.36, .34, .32), edge=(.24, .20, .16))


def yard(S):
    with part('base'):
        flat([(.05, -.085, D + 1.7), (6.6, -.085, D + 1.7), (6.6, -.085, D + .05), (.05, -.085, D + .05)], M.dirt.tinted(1.15, 1.0, .82)), fa.litter(3.4, D + .9, 2.6, .5, h=-.07, n=20)
    with part('front_wall'):
        place('training_dummy', 1.3, -.08, D + .95, 'S', scale=.98), place('training_dummy', 3.1, -.08, D + .95, 'S', scale=.98), place('archery_target', 5.2, -.08, D + .8, 'S', scale=.98)
        f.bench(S, (12, D), (1, 1), plan=False)
    with part('up_front'):
        k.banner(7.45, 4.75, D + .05, .80, 1.8), k.banner(11.55, 4.75, D + .05, .80, 1.8)
    sign(S, 'barracks', 10.95, D, .15)
    greens((W + .4, 2.4), (W + .4, 7.2))


def upstairs(S, g):
    A, B_ = (1.0, .94, .84), (1.04, .92, .78)
    fl = g.attic(walls=(('x', 9, 0, 7, 3, B_), ('z', 4, 0, 8, 1, A)), looks=(('z', 9.6, 15, B_),), tint=A, eaves=False)
    blue, red = (.52, .62, .92), (1.0, .46, .40)
    with part('up_in_furniture'):
        bunk_row(S, fl, ((3, 3.62, red), (5, 5.62, blue), (7, 7.62, red)), (4.62, 6.62))
        for x, t in ((3, blue), (5, red), (7, blue)):                                       # the second room, over the street
            bed(S, (x, 5), (1, 2), x + .62, 5.72, tint=t, by=(.88, .95, 1.16), fl=fl, floor=1)
            S.floors[1]['furniture'][-1]['tag'] = 'bunk'
        f.round_table(S, (4, 3), h=fl, floor=1, chairs='EW', out=.90), own(S, 'home_washstand', 8.85, 7.3, 'W', h=fl, floor=1, scale=.76), own(S, 'home_t2_weapon_rack', .85, 6.45, 'E', h=fl, floor=1, tag='weapon_rack', scale=.9), own(S, 'home_t2_weapon_rack', 8.95, 1.95, 'W', h=fl, floor=1, tag='weapon_rack', scale=.85), f.chest(S, (0, 3), 'E', fl, 1, (.30, .1))
        # the captain's room
        bed(S, (12, 0), (2, 2), 13.45, 1.25, tint=(.86, .30, .28), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 10.45, .66, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.86), own(S, 'home_nightstand', 12.1, .62, h=fl, floor=1)
        own(S, 'home_desk', 12.75, 5.75, 'N', h=fl, floor=1), f.chair(S, (12, 6), 'N', fl, 1, off=(.2, .1)), own(S, 'home_t2_suit_plate', 10.45, 7.6, 'E', h=fl, floor=1, scale=.92), f.chest(S, (13, 3), 'W', fl, 1, (.1, .1)), f.bookshelf(S, (13, 7), 'W', fl, 1)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((4.6, 3.4, 2.8, 1.3, (.56, .26, .22), (.30, .22, .15)), (12.4, 3.4, 2.4, 1.4, (.60, .24, .22), (.32, .24, .13))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        hung('home_t2_shield_wall', 'E', 9.62, 2.4, fl), hung('home_t2_axe_wall', 'E', F - .1, 5.4, fl + .1)
        o.wall_lamp(S, 'z', F, 4.95, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 6.95, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 11.55, fl + 1.65, 28), o.wall_lamp(S, 'z', 4.72, 4.65, fl + 1.5, 28), o.wall_lamp(S, 'z', 4.72, 6.65, fl + 1.5, 28)
        c.candle(S, 12.4, fl + .80, 5.75, 28), place('map', 12.95, fl + .80, 5.75, 0), c.candle(S, 12.1, fl + .6, .62, 24), c.candle(S, 4.5, fl + .82, 3.5, 24)
        for x, z, power in ((4.8, 3.2, 115), (4.8, 6.8, 125), (12.2, 4.0, 120)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('barracks_room', [[x, z] for z in range(1, 4) for x in range(1, 9) if not (x < 2 and z < 3)], floor=1), S.room('barracks_room', (1, 5, 8, 7), floor=1), S.room('bedroom', (10, 1, 13, 7), floor=1)


def make(plan, preview):
    S = Set('barrack_long', W, D, 2, seed=359, storey=2.6, height=7.4, types=['barracks'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.9, 1.9, 4.2], [7.2, .8, 4.2]
    g = Fort(S, W, D, ASH, north=5.5, tops=(5.75, 5.55), door=(9.5, 'main'))
    g.wall('x', 7, 0, 7, 6, look='stone', tint=STONE), g.wall('z', 4, 8, 14, 11, look='stone', tint=STONE)
    g.stair()
    S.room('training_hall', (1, 1, 6, 7)), S.room('armoury_hall', (8, 1, 13, 3)), S.room('guard_room', (8, 5, 13, 7), public=True)
    g.floor('flags', F, F, W - F, 4.72, (.72, .64, .56)), g.floor('flags', F, 4.72, 7.5, D - F, (.72, .64, .56)), g.floor('planks', 7.72, 4.72, W - F, D - F, (.72, .55, .42))
    g.inside(look='stone', tint=STONE, posts=False)
    drill(S), armoury(S), guards(S)
    g.light((3.8, 4.2, 100), (11.0, 2.6, 140), (11.2, 6.6, 130))
    g.outside(slits=(('z', D, 2.2), ('z', D, 5.0), ('z', D, 12.2), ('x', W, 2.4), ('x', W, 6.4)), lancets=(('z', D, 2.2), ('z', D, 5.0), ('z', D, 9.5), ('z', D, 13.2), ('x', W, 2.4), ('x', W, 6.4)),
              piers=(('z', D, .35), ('z', D, 6.9), ('z', D, 14.6), ('x', W, .35), ('x', W, 4.5), ('x', W, 8.6)))
    yard(S)
    g.roofs(chimneys=((3.0, .55, 4.2, 1.35), (12.6, .55, 13.6, 1.35)))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
