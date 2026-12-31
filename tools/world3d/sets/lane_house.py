"""The town house: white lime and timbers under brown shingles, blue shutters. The hearth in the living room, the kitchen behind a wall, two bedrooms with doors upstairs.

      0 1 2 3 4 5 6 7 8 9
  0   S S . f f . # h k k      f hearth   the kitchen: h stove  k dresser, table
  1   S . . . . . # . . #
  2   S . . a . . # . . #      a armchair
  3   . . . . . . . . . #
  4   s . . . . . # b . #      s shelf  b barrel, sacks
  5   s . t t . . # # # #      t table with chairs
  6   . . t t . . #
  7   c . . . . . #            c chest
  8   # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung, linen  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 10, 9
OAK = M.oak.tinted(.84, .62, .46)


def living(S, g, preview):
    hearth(S, 4.35, .80, 'S', .95, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 3.2, 2.35, 'E', tint=(.80, .95, 1.1)), f.round_table(S, (2, 5), chairs='NWE', out=.90)
        own(S, 'home_sideboard', .72, 4.75, 'E', scale=.92, tag='shelf'), f.chest(S, (0, 7), 'E', 0, 0, (.05, -.1)), own(S, 'fine_bench', 5.45, 5.85, 'W', scale=.9), own(S, 'home_potted_tree', 5.45, 7.55, scale=.95)
    with part('in_props'):
        c.rug(3.9, 2.75, 2.2, 1.4, tint=(.40, .50, .62), edge=(.56, .44, .24)), S.piece('carpet', (3, 3), (2, 1)), place('bowl', 2.3, .82, 5.35), place('bread', 2.7, .82, 5.6), c.candle(S, 2.5, .82, 5.75, 28), place('flowers', .72, 1.12, 4.4)
        place('portrait_woman', F + .06, 1.45, 4.75, 'E'), o.wall_lamp(S, 'x', F, 3.55, 1.95, 28), o.wall_lamp(S, 'x', F, 6.35, 1.95, 28)


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 7.35, .90, 'S', scale=.95, tag='stove'), own(S, 'home_hutch', 8.85, .62, 'S', tag='shelf'), own(S, 'home_kitchen_table', 9.05, 2.75, 'W', tag='table', scale=.95), f.barrel(S, (7, 4), at=(7.25, 4.85)), own(S, 'home_basket_greens', 8.05, 5.0, scale=1.1, plan=False)
    with part('in_props'):
        hung('home_herb_rail', 'E', 6.72, 1.9), o.wall_lamp(S, 'z', F, 8.1, 1.95, 30)


def outside_(S, g):
    with part('base'):
        flags(7.05, 6.05, W - .05, D - .6, -.085, M.mortar.tinted(.86, .76, .62), (.66, .52))
    with part('front_wall'):
        f.bench(S, (7, 6), (2, 1), plan=False), o.tub(9.5, 6.5, -.08, 1.0), f.barrel(S, None, at=(7.45, 8.1), h=-.08, plan=False), place('barrow', 9.0, -.08, 7.9, 60, scale=.85)
    greens((W + .28, 1.6), (W + .28, 4.4), (.2, D + .3), (6.3, D + .3))


def upstairs(S, g):
    a, b = (1.0, .98, .90), (1.04, .94, .82)
    fl = g.attic(walls=(('x', 6, 0, 5, 3, a), ('z', 4, 0, 6, 4, b)), looks=(('z', 6.6, 10, a), ('x', 4.6, 9, b)), tint=(1.04, .98, .88))
    with part('up_in_furniture'):
        bed(S, (1, 5), (2, 2), 2.05, 6.05, tint=(.50, .66, 1.0), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 3.12, 5.40, h=fl, floor=1), f.chest(S, (5, 7), 'W', fl, 1, (.0, .1)), own(S, 'home_wardrobe', 5.75, 5.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chair(S, (4, 7), 'W', fl, 1, off=(.2, -.1)), own(S, 'home_washstand', .85, 7.35, 'E', h=fl, floor=1, scale=.76)
        bed(S, (7, 0), (1, 2), 7.62, 1.30, tint=(1.0, .66, .52), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_nightstand', 8.55, .62, h=fl, floor=1), f.chest(S, (8, 2), 'W', fl, 1, (.1, .2)), f.stool(S, (8, 4), fl, 1, (.0, -.1))
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_desk', 5.0, .82, 'S', h=fl, floor=1), f.stool(S, (4, 1), fl, 1, (.3, .1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((4.05, 6.6, 1.5, 1.7, (.40, .50, .62), (.56, .44, .24)), (4.4, 2.8, 2.6, 1.1, (.62, .34, .26), (.34, .26, .16)), (7.8, 3.4, 1.2, 1.3, (.66, .46, .34), (.36, .28, .18))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.12, fl + .6, 5.4, 26), c.candle(S, 8.55, fl + .6, .62, 26), c.candle(S, 5.3, fl + .80, .8, 28), place('books', 4.7, fl + .80, .8, 12), place('flowers', .85, fl + .8, 7.35)
        o.wall_lamp(S, 'z', F, 4.15, fl + 1.65, 28), o.wall_lamp(S, 'z', 4.72, 3.7, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 9.2, fl + 1.6, 26)
        for x, z, power in ((3.6, 6.6, 110), (4.2, 2.4, 90), (8.2, 2.6, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 5, 5, 7), floor=1), S.room('bedroom', (7, 1, 8, 4), floor=1)


def make(plan, preview):
    S = Set('lane_house', W, D, 2, seed=151, storey=2.6, height=7.8, types=['house'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [4.35, 1.0, 1.4], [4.8, .8, 3.8]
    g = House(S, W, D, north=2.5, ZB=6, wing=(0, 7), roof='shingle', tint=(.90, .74, .62), wall='lime', lime=M.plaster.tinted(2.1, 2.0, 1.8), gable='framed', pitch=1.12, back=4.75, door=(3.5, 'wing'), shutter=(.34, .48, .66))
    g.wall('x', 6, 0, 5, 3, tint=(1.04, .98, .88))
    g.stair()
    S.room('kitchen', (7, 1, 8, 4)), S.room('living_room', (1, 1, 5, 7), public=True)
    g.floor('planks', F, F, 6.46, 5.72, (1.0, .80, .60)), g.floor('planks', F, 5.72, 7 - F, D - F, (1.0, .80, .60)), g.floor('tiles', 6.72, F, W - F, 5.72, (.96, .84, .72))
    g.inside(tint=(1.04, .98, .88))
    living(S, g, preview), kitchen(S, g)
    g.light((2.4, 3.4, 80), (3.4, 6.6, 110), (8.2, 3.0, 120))
    g.front(windows=(('z', D, 1.55, 1.1, 1.0, .1), ('z', D, 5.55, 1.1, 1.0, .1), ('x', 7, 7.4, 1.0, .9, .1), ('z', 6, 8.5, 1.1, .9, .3), ('x', W, 3.0, 1.0, .9, .3)), door_wood=(.42, .52, .66))
    outside_(S, g)
    g.roofs(dormers=((8.4, 'main', 4.8),), chimneys=((3.85, .55, 4.85, 1.45),), win=(1.2, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
