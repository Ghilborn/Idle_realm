"""The tailor: rose-white plaster between timbers under red tiles, a wide window with the week's best dress. Clothes on two long tables, a corner to try them on, the loom room.

The owner about the refused one: large display tables with clothes, a spinning wheel.

      0 1 2 3 4 5 6 7 8 9 0
  0   S S r r r . # l l w #     r shelves of cloth   l loom   w spinning wheel, each with its chair s
  1   S . . . . . # . . s #
  2   S . . . . . # . s . #
  3   m . . . C C # h . t #     m mirror  C counter, closed at the wall   h the hide on its rack   t the cutting table
  4   s . . . . . . . . t #     s chair
  5   f . . . . . # # # # #     f folding screen
  6   . T T . T T #             T the two tables of clothes
  7   d . . . . d #             d dresses on their stands
  8   # # # D # # #
Upstairs: the tailor's bedroom under the gable, the seamstress's room at the east, the landing.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
OAK = M.oak.tinted(.92, .70, .52)
TR = building('trader_yard')
WOOL = ((.78, .22, .20), (.22, .38, .62), (.86, .66, .24), (.30, .52, .34), (.62, .34, .56), (.90, .84, .72))


def bolt(x, h, z, i, turn=0, long=.62, r=.075):
    """A bolt of cloth, lying."""
    a = math.radians(turn)
    u = (math.cos(a) * long / 2, -math.sin(a) * long / 2)
    tube([(x - u[0], h + r, z - u[1]), (x, h + r, z), (x + u[0], h + r, z + u[1])], r, M.cloth.tinted(*WOOL[i % 6]), 8)


def shop(S, g):
    with part('in_furniture'):
        for y in (.30, .86, 1.42):                                                        # bolts of cloth on a long rack
            box(3.72, y - .05, F + .02, 5.72, y, .86, OAK)
            for i in range(9):
                tube([(3.86 + i * .215, y + .085, F + .08), (3.86 + i * .215, y + .085, .55), (3.86 + i * .215, y + .085, .90)], .085, M.cloth.tinted(*[v * R.uniform(.85, 1.1) for v in WOOL[(i * 5 + int(y * 7)) % 6]]), 7)
        for x in (3.72, 5.70):
            box(x - .04, 0, F + .02, x + .04, 1.95, .86, OAK.tinted(.8, .8, .8))
        S.piece('shelf', (4, 0), (2, 1), 'S')
        own(S, 'sn_counter_2', 5.02, 3.50), S.floors[0]['furniture'][-1].update(staff=[4, 2])
        own(S, 'home_mirror', .86, 3.42, 'E', scale=1.06), f.chair(S, (1, 4), 'E', 0, 0, off=(-.5, .12)), own(S, 'home_folding_screen', .82, 5.52, 'E', scale=1.08)
        own(S, 'home_wear_gown_table', 2.02, 6.62, 'S', tag='table'), own(S, 'home_wear_coat_table', 4.95, 6.62, 'S', tag='table')
        own(S, 'home_dress_form', .80, 7.80, 'E', scale=1.05), own(S, 'home_dress_form', 6.0, 7.62, 'S', scale=1.05, tint=(.75, 1.5, 3.2))
        own(S, 'fine_chest_shut', 6.12, 5.58, 'W', scale=.9)
    with part('in_props'):
        c.coat(F + .06, 1.75, 6.55, (.30, .44, .60)), c.coat(F + .06, 1.75, 7.0, (.62, .26, .24)), beam((F + .05, 1.86, 6.2), (F + .05, 1.86, 7.4), .05, .07, OAK, sag=0)
        bolt(4.62, 1.02, 3.48, 0, 12), bolt(5.5, 1.02, 3.52, 1, -8, .5)
        o.wall_lamp(S, 'x', F, 2.68, 1.95, 28), o.wall_lamp(S, 'x', F, 4.75, 1.95, 30), o.wall_lamp(S, 'z', F, 2.35, 2.12, 24)
        c.lantern(S, 3.6, 2.05, 6.4, 330, 1.2, group='A', hang=.55)
        c.rug(1.95, 4.45, 1.9, 1.5, tint=(.62, .30, .40), edge=(.34, .24, .18)), S.piece('carpet', (1, 4), (2, 1))


def loom(S, g):
    with part('in_furniture'):
        own(S, 'st_loom', 7.92, 1.08, 'S', scale=.98), craft.seat(S, (8, 2), 'N', off=(-.55, -.12))
        own(S, 'st_spinning', 9.98, .86, 'S', scale=1.0), craft.seat(S, (9, 1), 'N', off=(.45, .28))
    craft.station_tanning(S, 7.22, 3.02, 'E', scale=.92, cell=(7, 3), use=(8, 3)), craft.station_cutting(S, 9.98, 3.72, 'W', cell=(9, 3), size=(1, 2), use=(8, 4))
    with part('in_furniture'):
        for i, (x, z) in enumerate(((7.05, 5.05), (7.48, 5.30))):          # baskets of wool
            place('basket', x, 0, z, 30 * i, scale=1.35)
            for j in range(4):
                lathe([(0, -.09), (.08, -.05), (.10, 0), (.08, .05), (0, .09)], (x + .08 * math.cos(j * 1.6), .23, z + .08 * math.sin(j * 1.6)), M.cloth.tinted(*WOOL[(i + j) % 6]), 8)
        S.piece('basket', (7, 5), (1, 1), 'W')
    with part('in_props'):
        o.wall_lamp(S, 'x', 6.72, 1.62, 1.95, 28), c.rug(8.45, 2.72, 1.5, 1.1, tint=(.40, .50, .62), edge=(.26, .24, .24))


def outside_(S, g):
    with part('base'):
        flags(7.05, 6.05, W - .05, 8.6, -.085, M.mortar.tinted(.86, .74, .62), (.66, .54))
    with part('front_wall'):
        TR.awning(4.15, 6.25, D + .05, D + 1.15, 2.42, 2.02, (.72, .26, .30), posts=False)
        o.tub(8.0, 6.62, -.08, 1.0), o.tub(10.35, 6.62, -.08, 1.0), f.bench(S, (8, 6), (2, 1), plan=False)
        place('fine_laundry', 9.1, -.08, 8.05, 0, scale=.92)
    greens((W + .28, 1.4), (W + .28, 4.9), (7.3, 8.7), (-.2, 9.2))
    sign(S, 'tailor', 6.62, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 6, 0, 5, 3, (1.04, .92, .84)), ('z', 4, 0, 6, 4, (1.06, .96, .82))), looks=(('z', 6.6, 11, (1.04, .92, .84)), ('x', 4.6, 9, (1.06, .96, .82))), tint=(1.04, .96, .82))
    with part('up_in_furniture'):
        bed(S, (1, 5), (2, 2), 2.02, 6.05, tint=(1.05, .55, .60), by=(1.20, 1.05, 1.24), fl=fl, floor=1)
        own(S, 'home_nightstand', 3.12, 5.42, h=fl, floor=1), own(S, 'home_wardrobe', 5.45, 5.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.86)
        f.chest(S, (4, 7), 'N', fl, 1, (.2, .1)), own(S, 'home_washstand', 5.15, 7.0, 'W', h=fl, floor=1, scale=.72), f.armchair(S, (1, 7), 'E', fl, 1, off=(-.1, .1), turn=20)
        bed(S, (8, 0), (1, 2), 8.62, 1.30, tint=(.62, .72, 1.0), by=(.90, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 9.60, .62, h=fl, floor=1)
        own(S, 'home_dress_form', 9.75, 2.35, 'W', h=fl, floor=1, scale=.98, tint=(.95, 1.4, .8)), f.small_table(S, (9, 3), 'W', fl, 1, off=(-.05, .1), out=.70), own(S, 'fine_chest_shut', 7.45, .82, h=fl, floor=1, scale=.86)
        own(S, 'home_desk', 4.72, .82, h=fl, floor=1), f.chair(S, (4, 1), 'N', fl, 1, off=(.1, .15)), linen(S, (3, 0), 3.12, .58, fl, 1), own(S, 'home_potted_tree', 5.5, 2.0, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.2, 7.35, 2.4, 1.2, (.70, .36, .42), (.34, .24, .18)), (3.6, 2.7, 2.6, 1.3, (.76, .56, .36), (.30, .22, .13)), (8.7, 3.0, 1.7, 1.1, (.42, .50, .70), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((2, 7), (3, 2), (8, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 3.12, fl + .6, 5.42, 24), c.candle(S, 9.60, fl + .6, .62, 26), c.candle(S, 5.0, fl + .80, .80, 28), place('books', 4.45, fl + .80, .80, 20), c.candle(S, 9.4, fl + .78, 3.5, 22)
        o.wall_lamp(S, 'z', F, 4.05, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 3.95, fl + 1.5, 30), o.wall_lamp(S, 'z', F, 10.1, fl + 1.6, 28), o.wall_lamp(S, 'x', F, 3.6, fl + 1.2, 24)
        c.picture('z', 4.74, 2.02, fl + 1.60, .72, .46, M.canvas.tinted(1.2, .95, .9))
        for x, z, power in ((3.2, 7.0, 105), (3.8, 2.8, 85), (8.9, 2.6, 90)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 5, 5, 7), floor=1), S.room('bedroom', (7, 1, 9, 4), floor=1)


def make(plan, preview):
    S = Set('cloth_gable', W, D, 2, seed=79, storey=2.6, height=7.3, types=['tailor'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [3.6, 1.9, 6.4], [5.0, .8, 4.2]
    g = House(S, W, D, north=2.5, ZB=6, wing=(0, 7), roof='tile', tint=(1.05, .86, .78), wall='lime', lime=M.plaster.tinted(2.0, 1.30, 1.22), gable='framed', pitch=1.14, back=4.75, door=(3.5, 'wing'), shutter=(.40, .50, .62))
    g.wall('x', 6, 0, 5, 4, look='panel', tint=(1.06, .92, .82))
    g.stair()
    S.room('loom_room', (7, 1, 9, 4)), S.room('fitting_room', (1, 3, 3, 5), public=True)
    S.room('shop_floor', [[x, z] for z in range(1, 8) for x in range(1, 6) if not (x < 4 and 3 <= z <= 5)], public=True)
    g.floor('planks', F, F, 6.46, D - F, (.92, .72, .54)), g.floor('planks', 6.72, F, W - F, 5.72, (.86, .68, .52))
    g.inside(tint=(1.06, .94, .82), looks=(('x', 3.0, 9, 'panel', (1.06, .92, .82)),))
    shop(S, g), loom(S, g)
    g.light((3.4, 3.6, 130), (2.6, 7.2, 100), (8.7, 2.9, 125))
    g.front(windows=(('z', D, 1.7, 1.3, 1.0, .0), ('z', D, 5.2, 1.7, .8, .0), ('x', W, 3.0, 1.1, .8, .3), ('x', 7, 7.4, 1.0, .9, .1), ('z', 6, 9.0, 1.3, .9, .3)), door_wood=(.42, .50, .62))
    outside_(S, g)
    g.roofs(chimneys=((8.9, .9, 9.8, 1.8),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
