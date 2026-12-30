"""The scribe: a white house with dark timbers and grey-blue slates, its long side to the street, two dormers. The writing room at the west, the library behind an inner wall.

The owner about the refused one: too many repeating assets, a room of its own for the bed.

      0 1 2 3 4 5 6 7 8 9
  0   S S q q p # b b g #     q the scribe's bench  p parcels    b books  g globe
  1   S . . . . # . . . #
  2   S . . . . # a . . #     a armchair by the lamp
  3   d . . . . # . . m #     d a copying desk   m the map table
  4   d . . . . . . . m #
  5   b . . . . # t . . #     b books, bound to be sold   t the great book on its stand
  6   . . C C . # . . . #     C counter
  7   . . . . . # c . . #     c chest of deeds
  8   # # # D # # # # # #
Upstairs: the scribe's bedroom at the west, the reading room under the other dormer, the landing.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 10, 9
OAK, INK = M.oak.tinted(.66, .48, .38), M.cloth.tinted(.24, .32, .46)


def scroll(x, h, z, turn=0, long=.34, r=.03, open_=False):
    a = math.radians(turn)
    u = (math.cos(a) * long / 2, -math.sin(a) * long / 2)
    if open_:
        n = (math.sin(a) * .22, math.cos(a) * .22)
        flat([(x - u[0] + n[0], h + .008, z - u[1] + n[1]), (x + u[0] + n[0], h + .008, z + u[1] + n[1]), (x + u[0] - n[0], h + .008, z + u[1] - n[1]), (x - u[0] - n[0], h + .008, z - u[1] - n[1])], M.canvas.tinted(1.45, 1.35, 1.1))
    else:
        tube([(x - u[0], h + r, z - u[1]), (x, h + r, z), (x + u[0], h + r, z + u[1])], r, M.canvas.tinted(1.4, 1.25, .98), 7)


def ink(x, h, z):
    lathe([(0, 0), (.04, 0), (.045, .05), (.02, .07), (0, .07)], (x, h, z), INK, 8), tube([(x, h + .05, z), (x + .05, h + .18, z - .02), (x + .12, h + .30, z - .03)], .008, M.canvas.tinted(1.6, 1.55, 1.4), 4)


def writing(S, g):
    with part('in_furniture'):
        own(S, 'st_scribe', 3.10, .92, 'S', scale=1.0), own(S, 'home_parcels', 4.62, .85, scale=.95), f.chair(S, (3, 2), 'N', 0, 0, off=(-.4, -.35))
        own(S, 'home_desk', .72, 4.05, 'E', scale=1.05), f.chair(S, (1, 4), 'W', 0, 0, off=(.05, -.45)), f.bookshelf(S, (0, 5), 'E', 0, 0)
        own(S, 'sn_counter_2', 2.25, 6.55), S.floors[0]['furniture'][-1].update(staff=[2, 5])
        # scrolls in pigeonholes on the inner wall: seen from the library side only, so they stand by the front wall instead
        own(S, 'fine_chest_shut', .85, 7.85, 'E', scale=.88)
    with part('in_props'):
        for i in range(5):
            scroll(1.6 + i * .09, 1.02 + .055 * (i % 2), 6.55, 82 + 4 * i)
        scroll(2.65, 1.02, 6.58, 8, .4, open_=True), ink(3.0, 1.02, 6.5), scroll(.72, .80, 3.95, 85, .34, open_=True), ink(.60, .80, 4.4)
        c.picture('x', F + .02, 2.95, 1.62, .66, .50, M.canvas.tinted(1.1, 1.0, .75))
        o.wall_lamp(S, 'x', F, 3.52, 1.95, 28), o.wall_lamp(S, 'x', F, 6.75, 1.95, 30), o.wall_lamp(S, 'z', F, 4.05, 2.05, 26)
        c.lantern(S, 3.0, 2.05, 4.2, 320, 1.2, group='A', hang=.55), c.rug(3.1, 4.15, 2.3, 1.7, tint=(.30, .38, .56), edge=(.28, .24, .22)), S.piece('carpet', (2, 3), (2, 2)), place('cat', 1.55, 0, 7.6, 40)


def library(S, g):
    with part('in_furniture'):
        f.bookshelf(S, (6, 0), 'S', 0, 0, along=.18), f.bookshelf(S, (7, 0), 'S', 0, 0, along=.30), own(S, 'home_globe', 8.95, .95, scale=1.05)
        own(S, 'home_armchair', 6.40, 2.55, 'E', scale=1.05), own(S, 'home_map_table', 8.35, 3.52, 'S', scale=.86), own(S, 'home_lectern', 6.35, 5.75, 'E', scale=1.05)
        own(S, 'home_jewel_case', 8.65, 6.90, 'S', scale=.85, tag='case'), f.chest(S, (6, 7), 'E', 0, 0, (-.1, .15))
    with part('in_props'):
        for i in range(4):
            scroll(7.8 + i * .16, .90, 3.72, 70 + 9 * i)
        place('floor_light', 6.42, 0, 1.72, 0, scale=.95), lamp('B', (6.45, 1.75, 1.75), 60, CANDLE, .12, note=False)
        o.wall_lamp(S, 'x', 5.72, 3.55, 1.95, 28), o.wall_lamp(S, 'x', 5.72, 6.7, 1.95, 28), c.picture('x', 5.74, 5.85, 1.62, .62, .72, M.canvas.tinted(.9, 1.0, 1.05))
        c.rug(7.7, 5.55, 2.2, 1.2, tint=(.56, .28, .26), edge=(.30, .22, .15)), S.piece('carpet', (7, 5), (2, 1)), c.rug(7.6, 2.2, 1.7, 1.1, tint=(.34, .46, .40), edge=(.26, .24, .18))


def outside_(S, g):
    with part('front_wall'):
        o.tub(1.0, D + .42, -.06, 1.0), o.tub(9.0, D + .42, -.06, 1.0), f.bench(S, (6, D), (2, 1), plan=False)
    greens((W + .28, 1.4), (W + .28, 6.9), (-.2, 9.2))
    sign(S, 'scribe', 4.6, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('z', 4, 0, 5, 3, (1.02, .98, .86)), ('x', 5, 0, 8, 3, (.90, .96, 1.0))), looks=(('z', 5.6, 10, (.90, .96, 1.0)), ('x', 4.6, 9, (1.02, .98, .86))), tint=(1.04, .98, .86))
    with part('up_in_furniture'):
        bed(S, (1, 5), (2, 2), 1.92, 6.05, tint=(.55, .68, 1.0), by=(1.14, 1.05, 1.24), fl=fl, floor=1)
        own(S, 'home_wardrobe', 4.45, 5.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (3, 7), 'N', fl, 1, (.3, -.1)), f.chair(S, (4, 6), 'W', fl, 1, off=(.1, .2))
        linen(S, (3, 0), 3.02, .58, fl, 1), own(S, 'home_washstand', 4.45, .85, h=fl, floor=1, scale=.76), own(S, 'home_potted_tree', 4.5, 2.5, h=fl, floor=1, scale=.85)
        f.bookshelf(S, (6, 0), 'S', fl, 1, along=.2), own(S, 'home_desk', 8.35, .82, h=fl, floor=1), f.stool(S, (8, 1), fl, 1, (-.1, .1)), f.settle(S, (6, 5), (1, 2), 'E', fl, 1, off=(-.05, .0)), f.low_table(S, (7, 5), fl, 1, off=(.15, .35)), f.armchair(S, (8, 5), 'W', fl, 1, off=(.2, .4), turn=-12)
        own(S, 'fine_crates', 8.7, 3.2, 'W', h=fl, floor=1, scale=.72)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.0, 6.75, 2.0, 1.1, (.36, .44, .64), (.24, .24, .28)), (2.9, 2.8, 2.2, 1.2, (.76, .56, .36), (.30, .22, .13)), (7.5, 5.8, 2.6, 1.8, (.58, .30, .28), (.30, .22, .15))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((2, 6), (2, 2), (7, 6)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 8.6, fl + .80, .80, 28), scroll(8.15, fl + .80, .85, 10, open_=True), ink(8.0, fl + .80, .65), c.candle(S, 7.65, fl + .45, 5.8, 24), place('books', 7.6, fl + .45, 6.15, 30, scale=.9)
        o.wall_lamp(S, 'z', F, 3.75, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 3.72, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 7.55, fl + 1.6, 28), o.wall_lamp(S, 'x', 5.72, 2.2, fl + 1.6, 24)
        c.picture('z', 4.74, 1.92, fl + 1.60, .72, .46, M.canvas.tinted(.9, 1.0, 1.1))
        for x, z, power in ((2.9, 6.6, 90), (3.0, 2.8, 80), (7.6, 2.6, 85), (7.6, 5.9, 90)):
            lamp('B', (x, fl + 1.8, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 5, 4, 7), floor=1)


def make(plan, preview):
    S = Set('quill_house', W, D, 2, seed=89, storey=2.6, height=8.4, types=['scribe'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [3.0, 1.9, 4.2], [4.8, .8, 4.4]
    g = House(S, W, D, roof='slate', tint=(.86, .92, 1.0), wall='lime', lime=M.plaster.tinted(1.95, 2.05, 2.20), gable='framed', pitch=1.02, back=4.75, door=(3.5, 'main'), shutter=(.28, .38, .52))
    g.wall('x', 5, 0, 8, 4, look='panel', tint=(1.0, .98, .88))
    g.stair()
    S.room('scriptorium', (1, 1, 4, 7), public=True), S.room('library', (6, 1, 8, 7), public=True)
    g.floor('planks', F, F, 5.46, D - F, (.78, .58, .44)), g.floor('planks', 5.72, F, W - F, D - F, (.70, .52, .40))
    g.inside(tint=(1.02, .98, .86), looks=(('x', 3.0, 9, 'panel', (1.0, .98, .88)), ('z', 5.7, 10, 'panel', (1.0, .98, .88))))
    writing(S, g), library(S, g)
    g.light((2.6, 7.2, 95), (3.2, 2.2, 85), (7.6, 2.9, 110), (7.6, 6.4, 110))
    g.front(windows=(('z', D, 1.7, 1.4, 1.0, .1), ('z', D, 7.6, 1.5, 1.0, .1), ('x', W, 2.6, 1.1, .8, .2), ('x', W, 6.2, 1.1, .8, .2)), door_wood=(.36, .46, .60))
    outside_(S, g)
    g.roofs(dormers=((2.4, 'main', 7.4), (7.5, 'main', 7.4)), chimneys=((8.3, .9, 9.2, 1.8),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
