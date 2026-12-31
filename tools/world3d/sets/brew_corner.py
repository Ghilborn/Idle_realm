"""The corner alchemist: dark timbers and yellow lime under brown shingles, the shop in a wing at the east end, the laboratory behind it, herb beds in the angle. After the approved alchemist (brew_gable.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S b . w w # j K K A A #     S stair  b barrel  w the drying bench   j jars  K cauldron  A the alchemist's table
  1   S . . . . . # . K K . . #
  2   S . . . . . # m . . . r #     m mixing table  r seeds
  3   s . . . . . . . . . . r #     s sacks
  4   . . . . . . # . . . . . #
  5   k . . . . c # . . . . l #     k kegs  c crates  l the book
  6   # # # # # # # # # # . # #
  7     herb beds   # j . . . h #     j jars and bottles  h hutch
  8                 # . . C C . #     C counter
  9                 # p . . . t #     p a potted tree  t chest
 10                 # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 13, 11, 7, 7
BR = building('brew_gable', (("own(S, 'sn_shelf_jars', 5.45, .80", "own(S, 'sn_shelf_jars', 5.88, .80"), ("'home_brew_table', 5.15, 2.50", "'home_brew_table', 5.74, 2.50"), ("hung('home_herb_rail', 'E', 4.72, 1.85)", "hung('home_herb_rail', 'E', 5.30, 1.85)")))
OAK, GREEN, flask = BR.OAK, BR.GREEN, BR.flask
A, B_ = (.92, .94, .86), (1.0, .92, .86)


def shop(S):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 11.0, 8.55, tint=(.86, .78, .80)), S.floors[0]['furniture'][-1].update(staff=[10, 7])
        own(S, 'sn_shelf_jars', 8.15, 7.24, 'S', wear=OAK.tinted(1.1, 1, 1), tint=(.8, 1.05, .85)), own(S, 'home_hutch', 11.85, 7.18, 'S', tint=(.9, .85, .9)), own(S, 'fine_chest_shut', 12.15, 9.75, 'W', scale=.9), own(S, 'home_potted_tree', 7.85, 9.35, scale=.95)
    with part('in_props'):
        for i in range(4):
            flask(10.5 + i * .17, 1.02, 8.52, i, 1.0)
        place('coins', 11.5, 1.02, 8.6, 0)
        o.wall_lamp(S, 'x', XA + F, 8.4, 2.05, 30), o.wall_lamp(S, 'z', 6.72, 9.55, 2.0, 28), c.lantern(S, 9.6, 2.05, 8.8, 130, 1.2, hang=.55), c.rug(9.35, 9.5, 1.5, 1.4, tint=(.34, .46, .36), edge=(.26, .22, .16))


def store(S):
    """Behind the laboratory: what the garden gives, drying, and what is ready to be sold."""
    with part('in_furniture'):
        own(S, 'st_workbench', 5.25, .82, 'S', scale=.95), S.north is None and f.barrel(S, (3, 0), at=(3.45, .78), s=.95), own(S, 'fine_sacks', .88, 3.75, 'E', scale=1.0), own(S, 'home_barrel_grain', .78, 5.65, 'E', scale=1.0), own(S, 'fine_crates', 5.7, 5.75, 'W', scale=.86)
        z = 5.2
        for x in (2.05, 4.35):
            beam((x, 0, z), (x, 1.72, z), .07, .07, OAK, sag=0), beam((x, .04, z - .28), (x, .04, z + .28), .07, .07, OAK, sag=0)
        beam((1.95, 1.68, z), (4.45, 1.68, z), .06, .06, OAK, sag=0)
        for i in range(8):
            c.herbs(2.25 + i * .27, 1.64, z, 1.15)
        S.piece('herbs', (2, 5), (3, 1), 'S')
    with part('in_props'):
        for i in range(4):
            flask(4.85 + i * .24, .86, .80, i, 1.2)
        hung('home_herb_rail', 'E', F, 4.75, .1), o.wall_lamp(S, 'z', F, 4.0 if S.north is None else 4.35, 1.95, 28), o.wall_lamp(S, 'x', F, 5.95, 1.95, 28), fa.litter(3.2, 4.6, 1.2, .5, n=10, mat=M.leaves.tinted(.7, .8, .5)), c.lantern(S, 3.6, 2.05, 3.2, 120, 1.2, hang=.55)


def outside_(S):
    with part('base'):
        flat([(.05, -.085, 9.9), (XA - .05, -.085, 9.9), (XA - .05, -.085, ZB + .05), (.05, -.085, ZB + .05)], M.dirt.tinted(.85, .74, .62))
    with part('front_wall'):
        for j, z in enumerate((7.75, 8.6, 9.45)):                                         # beds of herbs beside the house
            beam((1.0, .0, z + .30), (6.2, .0, z + .30), .06, .16, OAK, sag=0)
            for i in range(9):
                o.foliage(1.2 + i * .60, .10 + .05 * ((i + j) % 2), z, .22, 14, M.leaves.tinted(*((.62, .85, .42), (.80, .72, .95), (.45, .75, .55))[(i + j) % 3]))
        f.barrel(S, at=(12.45, D + .42), plan=False, h=-.06), f.crate(S, at=(7.55, D + .42), s=.6, turn=6, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 8.4))
    sign(S, 'alchemist', 11.35, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 6, 0, 3, 2, A), ('z', 3, 6, 12, None, A), ('z', 6, 7, 12, 9, B_)), looks=(('z', 6.6, 13, A), ('w', 6.6, 11, B_)), tint=(1.0, .94, .84))
    with part('up_in_furniture'):
        # the alchemist, over the shop
        bed(S, (10, 7), (2, 2), 11.35, 8.05, tint=(.72, .52, 1.0), by=(1.10, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 8.05, 7.42, h=fl, floor=1, tint=(1.4, 1.3, 1.34), scale=.84), f.chest(S, (10, 9), 'N', fl, 1, (.6, .1)), own(S, 'home_washstand', 7.85, 9.7, 'E', h=fl, floor=1, scale=.72)
        # the pupil and the books
        bed(S, (10, 0), (1, 2), 11.1, 1.30, tint=(.55, .85, .62), by=(.90, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 10.2, .62, h=fl, floor=1), own(S, 'home_desk', 7.95, .82, h=fl, floor=1), f.chair(S, (7, 1), 'N', fl, 1, off=(.35, .15)), own(S, 'home_potted_tree', 12.15, 4.3, h=fl, floor=1, scale=.9), f.settle(S, (10, 5), (2, 1), 'N', fl, 1)
        own(S, 'home_desk', 4.25, .78, 'S', h=fl, floor=1, scale=1.1), own(S, 'home_globe', 5.75, .95, h=fl, floor=1, scale=.95), f.armchair(S, (4, 4), 'W', fl, 1, off=(.3, .12), turn=-15), f.bookshelf(S, (0, 4), 'E', fl, 1), f.barrel(S, (2, 5), at=(2.4, 5.7), h=fl, floor=1), own(S, 'home_basket_greens', 3.25, 5.7, h=fl, floor=1, scale=1.2)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((9.3, 9.2, 1.9, 1.2, (.46, .36, .60), (.26, .22, .28)), (9.0, 2.5, 2.2, 1.0, (.36, .50, .44), (.26, .24, .16)), (3.4, 3.1, 2.2, 1.3, (.44, .54, .42), (.26, .24, .16))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 10.2, fl + .6, .62, 24), c.candle(S, 8.2, fl + .80, .80, 28), place('books', 7.65, fl + .80, .80, 20)
        for i in range(4):
            flask(3.85 + i * .26, fl + .86, .80, i, 1.2)
        o.wall_lamp(S, 'z', F, 5.05, fl + 1.65, 26), o.wall_lamp(S, 'z', F, 9.35, fl + 1.65, 28), o.wall_lamp(S, 'z', 6.72, 10.35, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 3.6, fl + 1.6, 26)
        for x, z, power in ((9.6, 8.8, 110), (9.2, 2.5, 95), (9.4, 5.2, 70), (3.4, 3.4, 105)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (8, 7, 11, 9), floor=1), S.room('bedroom', (7, 1, 11, 2), floor=1)


def make(plan, preview):
    S = Set('brew_corner', W, D, 2, seed=353, storey=2.6, height=8.0, types=['alchemist'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [10.0, 1.9, 4.2], [6.6, .8, 5.0]
    g = House(S, W, D, north=3.5, ZB=ZB, wing=(XA, W), roof='shingle', tint=(.86, .72, .60), wall='lime', lime=M.plaster.tinted(1.9, 1.55, 1.0), gable='framed', pitch=1.10, wpitch=1.28, door=(9.5, 'wing'), shutter=(.40, .32, .54))
    g.wall('x', XA, 0, 5, 4, tint=(.94, .96, .84), flush=True), g.wall('z', 6, 7, 12, 10, tint=(.96, .96, .84))
    g.stair()
    S.room('storeroom', (1, 1, 6, 5)), S.room('laboratory', (8, 1, 11, 5)), S.room('shop_floor', (8, 7, 11, 9), public=True)
    g.floor('flags', XA + F, F, W - F, 6.72, (.70, .66, .66)), g.floor('planks', XA + F, 6.72, W - F, D - F, (.76, .58, .46)), g.floor('planks', F, F, XA + .04, ZB - F, (.70, .54, .42))
    g.inside(tint=(.96, .96, .84))
    with k.moved(S, 2, 0):
        BR.laboratory(S, g)
    shop(S), store(S)
    g.light((3.4, 3.4, 110), (10.4, 3.0, 90), (10.0, 8.6, 120))
    g.front(windows=(('z', D, 11.75, 1.0, 1.0, .0), ('z', ZB, 2.0, 1.1, .8, .2), ('z', ZB, 5.0, 1.1, .8, .2), ('x', W, 3.2, 1.1, .8, .2), ('x', W, 8.6, 1.1, .9, .1)), door_wood=(.46, .36, .56))
    outside_(S)
    g.roofs(dormers=((3.4, 'main', ZB - 1.0),), chimneys=((8.4, .25, 9.6, 1.35),), win=(1.0, 1.0), side=(1.0, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
