"""The long alchemist: a low stone house under grey slates, broadside to the street, the shop at the west end, the laboratory at the east end. After the approved alchemist (brew_gable.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S b . . k # j K K A A #     S stair  b barrels  k crates   j jars  K cauldron  A the alchemist's table
  1   S . . . . . # . K K . . #
  2   S . . . . . # m . . . r #     m mixing table  r seeds
  3   # # # # . # # . . . . r #
  4   j j . . . . . . . . . . #     j jars and bottles
  5   h . . C C . # . b c . l #     h hutch  C counter  b barrel  c crate  l the book
  6   # # D # # # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 7
BR = building('brew_gable')
OAK, GREEN, flask = BR.OAK, BR.GREEN, BR.flask
A, B_ = (.92, .94, .86), (1.0, .92, .86)


def shop(S):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 4.35, 5.45, tint=(.86, .78, .80)), S.floors[0]['furniture'][-1].update(staff=[4, 4])
        own(S, 'sn_shelf_jars', 1.15, 4.24, 'S', wear=OAK.tinted(1.1, 1, 1), tint=(.8, 1.05, .85)), own(S, 'home_hutch', .72, 5.75, 'E', tint=(.9, .85, .9))
        f.barrel(S, (3, 0), at=(3.45, .78), s=.95), own(S, 'fine_crates', 5.6, .92, 'S', scale=.78), S.north is None and own(S, 'fine_sacks', 4.45, .85, 'S', scale=.8)
    with part('in_props'):
        for i in range(4):
            flask(3.85 + i * .17, 1.02, 5.42, i, 1.0)
        place('coins', 4.85, 1.02, 5.5, 0)
        o.wall_lamp(S, 'z', 3.72, 2.35, 2.05, 30), o.wall_lamp(S, 'z', F, 3.55, 1.95, 26), o.wall_lamp(S, 'x', F, 4.75, 2.05, 26), c.lantern(S, 3.2, 2.05, 5.0, 130, 1.2, hang=.55), c.rug(2.55, 5.45, 1.2, 1.5, tint=(.34, .46, .36), edge=(.26, .22, .16))


def outside_(S):
    with part('front_wall'):
        for i in range(7):                                                                 # one long bed of herbs beside the door
            o.foliage(5.55 + i * .62, .12 + .05 * (i % 2), D + .55, .24, 16, M.leaves.tinted(*((.62, .85, .42), (.80, .72, .95), (.45, .75, .55))[i % 3]))
        beam((5.2, .0, D + .85), (9.7, .0, D + .85), .06, .16, OAK, sag=0)
        f.barrel(S, at=(11.9, D + .42), plan=False, h=-.06), f.crate(S, at=(.75, D + .42), s=.6, turn=6, plan=False, h=-.06)
        lamp('B', (7.6, 1.5, D + .35), 26, GREEN, .3, note=False)
    with part('base'):
        flat([(5.2, -.085, D + .85), (9.7, -.085, D + .85), (9.7, -.085, D + .05), (5.2, -.085, D + .05)], M.dirt.tinted(.85, .74, .62))
    greens((W + .28, 1.4), (W + .28, 5.6))
    sign(S, 'alchemist', 3.65, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 8, 0, 5, 3, A),), looks=(('z', 8.6, 13, A),), tint=(1.0, .94, .84))
    with part('up_in_furniture'):
        bed(S, (10, 0), (2, 2), 11.15, 1.25, tint=(.72, .52, 1.0), by=(1.10, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 9.85, .64, h=fl, floor=1), own(S, 'home_wardrobe', 9.25, 5.9, 'E', h=fl, floor=1, tint=(1.4, 1.3, 1.34), scale=.84)
        f.chest(S, (11, 3), 'W', fl, 1, (.1, .1)), own(S, 'home_washstand', 12.1, 5.2, 'W', h=fl, floor=1, scale=.72)
        own(S, 'home_desk', 3.65, .82, h=fl, floor=1), f.chair(S, (3, 1), 'N', fl, 1, off=(.1, .15)), f.bookshelf(S, (0, 4), 'E', fl, 1), own(S, 'home_globe', 5.05, .95, h=fl, floor=1, scale=.95), own(S, 'st_workbench', 6.85, .82, 'S', h=fl, floor=1, scale=.95)
        z = 4.55                                                                           # herbs on a line
        for x in (3.35, 6.65):
            beam((x, fl, z), (x, fl + 1.72, z), .07, .07, OAK, sag=0), beam((x, fl + .04, z - .28), (x, fl + .04, z + .28), .07, .07, OAK, sag=0)
        beam((3.25, fl + 1.68, z), (6.75, fl + 1.68, z), .06, .06, OAK, sag=0)
        for i in range(11):
            c.herbs(3.6 + i * .28, fl + 1.64, z, 1.15)
        S.piece('herbs', (3, 4), (4, 1), 'S', floor=1), f.barrel(S, (1, 5), at=(1.35, 5.75), h=fl, floor=1), own(S, 'home_basket_greens', 2.3, 5.75, h=fl, floor=1, scale=1.2), own(S, 'home_basket_roots', 7.55, 5.75, h=fl, floor=1, scale=1.2)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((10.6, 3.6, 2.0, 1.3, (.46, .36, .60), (.26, .22, .28)), (4.4, 2.9, 2.6, 1.2, (.44, .54, .42), (.26, .24, .16))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 9.85, fl + .6, .64, 24), c.candle(S, 3.95, fl + .80, .80, 28), place('books', 3.35, fl + .80, .80, 20)
        for i in range(4):
            flask(6.45 + i * .26, fl + .86, .80, i, 1.2)
        o.wall_lamp(S, 'z', F, 5.75, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 12.3, fl + 1.65, 26), o.wall_lamp(S, 'x', F, 3.6, fl + 1.6, 26), o.wall_lamp(S, 'x', 8.72, 1.95, fl + 1.5, 26)
        for x, z, power in ((10.8, 3.4, 105), (4.4, 3.0, 110), (5.2, 5.6, 80)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (9, 1, 11, 5), floor=1)


def make(plan, preview):
    S = Set('brew_long', W, D, 2, seed=349, storey=2.6, height=7.6, types=['alchemist'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [10.0, 1.9, 4.2], [6.6, .8, 3.4]
    g = House(S, W, D, north=4.5, H=2.6, roof='slate', tint=(.86, .88, .96), wall='stone', stone=M.fieldstone.tinted(1.16, 1.10, 1.02), lime=M.plaster.tinted(1.6, 1.5, 1.4), gable='framed', pitch=1.16, door=(2.5, 'main'), shutter=(.44, .34, .58))
    g.wall('z', 3, 0, 5, 4, tint=(.96, .96, .84)), g.wall('x', 6, 0, 5, 4, tint=(.94, .96, .84))
    g.stair()
    S.room('storeroom', (1, 1, 5, 2)), S.room('laboratory', (7, 1, 11, 5)), S.room('shop_floor', (1, 4, 5, 5), public=True)
    g.floor('flags', 6.72, F, W - F, D - F, (.70, .66, .66)), g.floor('planks', F, F, 6.46, D - F, (.76, .58, .46))
    g.inside(tint=(.96, .96, .84))
    shop(S)
    with k.moved(S, 2, 0):
        BR.laboratory(S, g)
    g.light((3.6, 1.9, 90), (3.4, 5.0, 100), (10.4, 3.0, 90), (9.4, 5.2, 70))
    g.front(windows=(('z', D, 4.7, 1.2, 1.0, .0), ('z', D, 8.0, 1.2, .8, .2), ('z', D, 10.8, 1.2, .8, .2), ('x', W, 3.4, 1.1, .8, .2)), door_wood=(.46, .36, .56))
    outside_(S)
    g.roofs(dormers=((3.6, 'main', D - 1.1), (9.4, 'main', D - 1.1)), chimneys=((8.4, .25, 9.6, 1.35),), win=None, side=(1.0, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
