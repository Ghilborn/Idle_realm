"""The barracks: the castles' cut stone, battlements and flat roof, two floors. In the angle the drill yard with its dummies. Guard room, armoury and drill hall below; two dormitories and the captain's room above.

The owner about the refused one: it's all beds; a training area, rooms of their own for the beds, more weapons on the walls.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S b b w w . # a a a h h #    w spears, swords   a suits of armour   h blades
  1   S . . . . . . # . . . . . #
  2   S . . . . . . # . . . . . #
  3   . . . . . . . . . . T T . #    T table of swords
  4   d . . . . d . # . . . . c #    d dummies along the wall
  5   . . . . . . . # . . . . . #
  6   # # # # # # # # # . # # # #
  7                 # . . . . . #    k keys  T the guards' table
  8     drill yard  # . T T . r #
  9                 # . . . . r #    r rack
 10                 # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import bed, Fort, greens, hung, sign, staff  # noqa: E402
from setkit.bring import bring, own  # noqa: E402
from setkit import models as models_  # noqa: E402

RAIL = M.oak.tinted(.86, .62, .44)  # (the yard's fence in the library's oak: one part less outside)
models_.LESS.update(lantern_wall=.3, bed=.55, chest=.6, chair=.6, stool=.6, home_t2_weapon_rack=.75, home_t2_suit_plate=.8)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 11
ASH = k.ASH.tinted(1.50, 1.40, 1.26)
OAK, STONE = M.oak.tinted(.78, .58, .44), (1.36, 1.24, 1.08)


def drill(S, g):
    with part('in_furniture'):
        place('training_dummy', 1.02, 0, 4.55, 'E', scale=.88), S.piece('training_dummy', (0, 4), (1, 1), 'E'), S.north or (place('archery_target', 6.2, 0, .98, 'S', scale=.92), S.piece('target', (5, 0), (2, 1), 'S'))
        own(S, 'fine_bench', 3.35, .72, 'S', scale=1.0), own(S, 'home_t2_weapon_rack', 4.55, .72, tag='weapon_rack')
        place('training_dummy', 5.12, 0, 5.25, 'S', scale=.88), S.piece('training_dummy', (5, 5), (1, 1), 'N'), f.barrel(S, (6, 5), at=(6.38, 5.4), s=.9)
    with part('in_props'):
        for i in range(5):
            a = math.tau * i / 5
            staff((6.38 + .1 * math.cos(a), .4, 5.4 + .1 * math.sin(a)), (6.38 + .24 * math.cos(a), 1.75 + .1 * (i % 2), 5.4 + .24 * math.sin(a)), .02)
        hung('home_t2_shield_wall', 'E', F, 3.35, .2), hung('home_t2_axe_wall', 'E', F, 5.45, .2), hung('home_axe_wall', 'S', F, 3.35, .15)
        o.wall_lamp(S, 'z', F, 2.45, 2.02, 30), o.wall_lamp(S, 'z', F, 5.15, 2.05, 28), o.wall_lamp(S, 'x', F, 4.0, 2.1, 26)
        c.lantern(S, 3.6, 2.05, 3.6, 300, 1.25, group='A', hang=.55), fa.litter(3.4, 3.4, 2.6, 1.6, n=30)
        for x0, z0, x1, z1 in ((1.9, 2.55, 5.1, 2.55), (1.9, 4.55, 5.1, 4.55), (1.9, 2.55, 1.9, 4.55), (5.1, 2.55, 5.1, 4.55)):   # the ring, drawn on the floor in lime
            beam((x0, .010, z0), (x1, .010, z1), .07, .010, M.canvas.tinted(1.0, .95, .85), sag=0)


def armoury(S, g):
    with part('in_furniture'):
        for i, x in (('home_t2_suit_plate', 8.35), ('home_t2_suit_plate', 9.35), ('home_t2_suit_leather', 10.35)):
            own(S, i, x, .74, 'S', scale=.95, tint=(1.9, 1.85, 1.8), tag='armour_stand')
        own(S, 'home_t2_weapon_rack', 11.75, .72, 'S', tag='weapon_rack'), own(S, 'home_t2_sword_table', 11.15, 3.45, 'S', scale=1.0), own(S, 'cr_chest', 12.95, 4.85, 'W', tag='chest')
    with part('in_props'):
        hung('home_t2_spear_wall', 'E', 7.72, 2.05), hung('home_t2_blade_wall', 'E', 7.72, 5.25, .15), hung('home_t2_shield_wall', 'S', F, 12.85, .2)
        o.wall_lamp(S, 'z', F, 10.88, 2.15, 30), o.wall_lamp(S, 'x', 7.72, 1.05, 2.0, 28), c.rug(10.9, 4.85, 2.4, 1.0, tint=(.46, .20, .18), edge=(.28, .22, .14))


def guards(S, g):
    with part('in_furniture'):
        f.table(S, (10, 8), (2, 1)), f.stool(S, (10, 7), 0, 0), f.stool(S, (10, 9), 0, 0, (-.05, -.05)), f.chair(S, (9, 8), 'E', 0, 0, off=(.1, 0))
        own(S, 'sn_shelf_ropes', 12.55, 7.42, 'S', wear=OAK, tag='shelf'), own(S, 'fine_crates', 12.85, 9.1, 'W', scale=.75), own(S, 'home_t2_weapon_rack', 8.72, 9.05, 'E', tag='weapon_rack')
    with part('in_props'):
        hung('home_key_board', 'S', 6.72, 11.0, tint=(1.4, 1.3, 1.2)), hung('home_coat_hooks', 'E', 8.30, 7.72)
        place('mug_full', 10.6, .80, 8.4, 0), place('mug_empty', 11.4, .80, 8.6, 0), c.candle(S, 11.0, .80, 8.5, 34), place('cards', 11.65, .80, 8.35, 15)
        o.wall_lamp(S, 'z', 6.72, 8.75, 1.95, 28), o.wall_lamp(S, 'x', 8.30, 9.65, 1.95, 28)


def yard(S, g):
    with part('base'):
        flat([(.05, -.085, D - .2), (7.95, -.085, D - .2), (7.95, -.085, 7.05), (.05, -.085, 7.05)], M.dirt.tinted(1.15, 1.0, .82))
        fa.litter(4, 9, 3.4, 1.5, h=-.07, n=26)
    with part('front_wall'):
        place('training_dummy', 2.1, -.08, 8.0, 'S', scale=.98), place('training_dummy', 4.5, -.08, 8.0, 'S', scale=.98), place('archery_target', 6.75, -.08, 7.85, 'S', scale=.98)
        for i in range(6):                                                                 # the fence towards the street, open in the middle
            if i != 3:
                bring('home_ring_rail', .78 + i * 1.12, -.08, D - .28, 0, (1.02, .82, 1), wear=RAIL)
        for z in (8.1, 9.2, 10.2):
            bring('home_ring_rail', .16, -.08, z, 90, (1.0, .82, 1), wear=RAIL)
        f.bench(S, (0, 7), (1, 1), plan=False)
    with part('up_front'):
        k.banner(9.05, 4.75, D + .05, .80, 1.8), k.banner(12.9, 4.75, D + .05, .80, 1.8)
    sign(S, 'barracks', 12.45, D, .15)
    greens((W + .4, 2.4), (W + .4, 7.6))


def upstairs(S, g):
    fl = g.attic(walls=(('x', 7, 0, 6, 3, (1.0, .94, .84)), ('z', 6, 8, 13, 9, (1.04, .92, .78))), looks=(('z', 7.6, 14, (1.0, .94, .84)), ('w', 6, 11, (1.04, .92, .78))), tint=(1.0, .94, .84), eaves=False, high=2.3)
    blue, red = (.52, .62, .92), (1.0, .46, .40)
    with part('up_in_furniture'):
        for cell, x, tint in (((3, 0), 3.62, red), ((5, 0), 5.72, red), ((8, 0), 8.55, blue), ((10, 0), 10.55, blue), ((12, 0), 12.72, blue)):   # each bunk with a board wall beside it and a locker
            bed(S, cell, (1, 2), x, 1.30, tint=tint, by=(.88, .95, 1.16), fl=fl, floor=1)
        for x in (4.68, 9.55, 11.62):
            for i in range(5):
                beam((x, fl, F + .22 + i * .38), (x, fl + 1.50, F + .22 + i * .38), .05, .36, OAK, sag=0, up=(0, 0, 1))
            beam((x, fl + 1.52, F), (x, fl + 1.52, 2.15), .10, .08, OAK.tinted(.8, .8, .8), sag=0)
        bed(S, (0, 4), (2, 1), 1.30, 4.72, 'E', tint=red, by=(.88, .95, 1.16), fl=fl, floor=1)
        f.chest(S, (4, 0), 'S', fl, 1, (.12, .25)), f.chest(S, (9, 0), 'S', fl, 1, (.05, .30)), f.chest(S, (11, 0), 'S', fl, 1, (.12, .30)), f.chest(S, (0, 3), 'E', fl, 1, (.30, .1))
        f.small_table(S, (4, 5), 'W', fl, 1, off=(-.1, -.1), out=.72), own(S, 'home_t2_weapon_rack', 7.95 - 1.4, 5.35, 'W', h=fl, floor=1, tag='weapon_rack', plan=False, scale=.9)
        S.piece('weapon_rack', (6, 5), (1, 1), 'W', floor=1), own(S, 'home_washstand', 12.75, 3.4, 'W', h=fl, floor=1, scale=.76), f.stool(S, (9, 4), fl, 1), own(S, 'home_t2_weapon_rack', 12.2, 5.30, 'N', h=fl, floor=1, tag='weapon_rack', scale=.9)
        # the captain's room
        bed(S, (11, 7), (2, 2), 12.45, 8.05, tint=(.86, .30, .28), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 10.85, 7.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.86, plan=False), S.piece('wardrobe', (10, 7), (1, 1), 'S', floor=1)
        own(S, 'home_desk', 8.75, 8.35, 'E', h=fl, floor=1), f.chair(S, (9, 8), 'W', fl, 1, off=(.2, -.15)), own(S, 'home_t2_suit_plate', 9.0, 9.75, 'E', h=fl, floor=1, scale=.92), f.chest(S, (12, 9), 'W', fl, 1, (.1, .1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.6, 3.35, 2.8, 1.2, (.56, .26, .22), (.30, .22, .15)), (10.4, 3.4, 3.2, 1.2, (.30, .36, .54), (.24, .24, .28)), (10.6, 9.4, 2.2, 1.2, (.60, .24, .22), (.32, .24, .13))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((3, 3), (9, 3), (10, 9)):
            S.piece('carpet', cell, (2, 1), floor=1)
        hung('home_t2_shield_wall', 'S', 6.70, 12.45, fl + .40), hung('home_t2_axe_wall', 'E', F - .1, 6.0, fl + .1), hung('home_t2_blade_wall', 'E', 7.62, 5.2, fl + .1), hung('home_t2_shield_wall', 'S', 6.62, 10.75, fl)
        o.wall_lamp(S, 'z', F, 4.95, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 9.75, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 11.85, fl + 1.65, 28), o.wall_lamp(S, 'z', 6.72, 8.75, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 3.5, fl + 1.65, 26)
        c.candle(S, 8.8, fl + .80, 8.7, 28), place('books', 8.75, fl + .80, 8.1, 95), place('map', 8.75, fl + .80, 8.4, 90), c.candle(S, 4.4, fl + .78, 5.4, 24)
        for x, z, power in ((3.8, 3.0, 110), (10.5, 3.2, 125), (10.6, 8.6, 105)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('barracks_room', [[x, z] for z in range(1, 6) for x in range(1, 7) if not (x < 2 and z < 3)], floor=1), S.room('barracks_room', (8, 1, 12, 5), floor=1), S.room('bedroom', (9, 7, 12, 9), floor=1)


def make(plan, preview):
    S = Set('barrack_yard', W, D, 2, seed=101, storey=2.6, height=7.4, types=['barracks'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [3.6, 1.9, 3.6], [6.6, .8, 4.6]
    g = Fort(S, W, D, ASH, north=6.5, tops=(6.0, 5.55), ZB=7, wing=(8, 14), door=(11.5, 'wing'))
    g.wall('x', 7, 0, 6, 3, look='stone', tint=STONE), g.wall('z', 6, 8, 13, 9, look='stone', tint=STONE)
    g.stair()
    S.room('training_hall', (1, 1, 6, 5)), S.room('armoury_hall', (8, 1, 12, 5)), S.room('guard_room', (9, 7, 12, 9), public=True)
    g.floor('flags', F, F, W - F, 6.72, (.72, .64, .56)), g.floor('planks', 8.30, 6.72, W - F, D - F, (.72, .55, .42))
    g.inside(look='stone', tint=STONE, posts=False)
    drill(S, g), armoury(S, g), guards(S, g)
    g.light((3.8, 3.4, 90), (10.6, 3.2, 150), (11.0, 8.4, 140))
    g.outside(slits=(('z', 11, 9.6), ('z', 7, 2.2), ('z', 7, 5.2), ('x', 14, 2.6), ('x', 14, 5.0), ('x', 14, 8.8)), lancets=(('z', 11, 11.5), ('z', 7, 2.2), ('z', 7, 5.2), ('x', 14, 3.2), ('x', 14, 8.8)),
              piers=(('z', 11, 8.35), ('z', 11, 13.6), ('x', 14, .35), ('x', 14, 6.6), ('x', 14, 10.6), ('z', 7, .35)))
    yard(S, g)
    g.roofs(chimneys=((3.0, .55, 4.2, 1.35), (12.2, .55, 13.2, 1.35)))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
