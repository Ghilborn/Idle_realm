"""The tall town house: its gable to the street, two full storeys of white lime and timbers under dark slates. Kitchen behind, living room in front. After the approved town house (lane_house.py).

      0 1 2 3 4 5 6 7
  0   S S . . h k . #     S stair  h stove  k dresser
  1   S . . . . . . #
  2   . . . . . t t #     t kitchen table
  3   b . . . . . . #     b barrel, baskets
  4   # # # . # # # #
  5   s . . . . . c #     s sideboard  c chest
  6   f . . a . T T #     f hearth  a armchair  T table with chairs
  7   f . . . . T T #
  8   . . . . . . p #     p a palm
  9   # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hearth, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, UP = 8, 10, 2.28
A, B_ = (1.0, .98, .90), (1.04, .92, .78)


def rooms(S, preview):
    hearth(S, .90, 6.95, 'E', .95, preview)
    with part('in_furniture'):
        own(S, 'home_stove', 4.35, .90, 'S', scale=.95, tag='stove'), own(S, 'home_hutch', 5.75, .62, 'S', tag='shelf'), own(S, 'home_kitchen_table', 6.35, 2.65, 'W', tag='table', scale=.92), f.barrel(S, (0, 3), at=(.78, 3.55)), own(S, 'home_basket_greens', 1.65, 3.75, scale=1.1, plan=False), own(S, 'home_basket_roots', 6.9, .85, scale=1.1, plan=False)
        own(S, 'home_armchair', 3.05, 6.35, 'W', tint=(.80, .95, 1.1)), f.round_table(S, (5, 6), chairs='NWS', out=.90), own(S, 'home_sideboard', .72, 5.42, 'E', scale=.86, tag='shelf'), f.chest(S, (6, 5), 'S', 0, 0, (.1, .05)), own(S, 'home_potted_tree', 7.15, 8.95, scale=.9)
    with part('in_props'):
        c.rug(2.75, 7.25, 1.9, 2.0, tint=(.40, .50, .62), edge=(.56, .44, .24)), place('bowl', 5.8, .82, 6.8), place('bread', 6.2, .82, 7.1), c.candle(S, 6.0, .82, 7.2, 28), fa.mat(3.5, 9.0, 1.3, .9)
        o.wall_lamp(S, 'x', F, 8.35, 1.95, 28), o.wall_lamp(S, 'z', 4.72, 5.15, 1.95, 28), o.wall_lamp(S, 'z', F, 5.05, 1.95, 30), o.wall_lamp(S, 'x', F, 3.25, 1.95, 26)
        c.picture('z', 4.74, 1.6, 1.65, .75, .55, M.canvas.tinted(1.2, 1.05, .8)), place('flowers', .72, 1.05, 5.15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 4, 0, 3, 2, B_), ('z', 4, 0, 7, 3, A)), looks=(('z', 4.6, 8, B_), ('x', 4.6, 10, A)), tint=(1.04, .98, .88), eaves=False)
    with part('up_in_furniture'):
        bed(S, (5, 0), (2, 2), 6.55, 1.30, tint=(1.0, .66, .52), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_nightstand', 5.35, .62, h=fl, floor=1), f.chest(S, (6, 3), 'W', fl, 1, (.1, .0))
        bed(S, (0, 5), (2, 2), 1.45, 6.10, tint=(.50, .66, 1.0), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 2.55, 5.42, h=fl, floor=1), own(S, 'home_wardrobe', 5.35, 5.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.86), f.chest(S, (6, 7), 'W', fl, 1, (.1, .0)), f.chair(S, (5, 8), 'W', fl, 1, off=(.1, -.1)), own(S, 'home_washstand', .85, 8.25, 'E', h=fl, floor=1, scale=.76)
        linen(S, (3, 0), 3.35, .58, fl, 1), own(S, 'home_potted_tree', .75, 3.6, h=fl, floor=1, scale=.8)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((4.2, 7.3, 2.0, 1.5, (.40, .50, .62), (.56, .44, .24)), (2.4, 2.9, 2.2, 1.1, (.62, .34, .26), (.34, .26, .16)), (5.9, 2.75, 1.3, 1.0, (.66, .46, .34), (.36, .28, .18))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 5.35, fl + .6, .62, 26), c.candle(S, 2.55, fl + .6, 5.42, 26), place('flowers', .85, fl + .8, 8.25), c.picture('x', F + .02, 7.1, fl + 1.55, .62, .46, M.canvas.tinted(1.2, 1.05, .8))
        o.wall_lamp(S, 'z', 4.72, 4.45, fl + 1.6, 28), o.wall_lamp(S, 'z', F, 2.6, fl + 1.65, 28), o.wall_lamp(S, 'x', 4.72, 1.0, fl + 1.6, 26)
        for x, z, power in ((3.6, 7.0, 120), (2.4, 2.7, 90), (5.9, 2.4, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 1, 6, 3), floor=1), S.room('bedroom', (1, 5, 6, 8), floor=1)


def make(plan, preview):
    S = Set('lane_tall', W, D, 2, seed=281, storey=2.6, height=8.9, types=['house'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [1.4, 1.0, 6.95], [3.9, .8, 5.0]
    g = House(S, W, D, north=3.5, ZB=0, wing=(0, W), roof='slate', tint=(.76, .78, .86), wall='lime', lime=M.plaster.tinted(2.1, 2.0, 1.8), gable='framed', pitch=.80, door=(3.5, 'wing'), upper=UP, shutter=(.56, .30, .26))
    g.wall('z', 4, 0, 6, 3, tint=(1.04, .98, .88))
    g.stair()
    S.room('kitchen', (1, 1, 6, 3)), S.room('living_room', (1, 5, 6, 8), public=True)
    g.floor('tiles', F, F, W - F, 4.46, (.96, .84, .72)), g.floor('planks', F, 4.72, W - F, D - F, (1.0, .80, .60))
    g.inside(tint=(1.04, .98, .88))
    rooms(S, preview)
    g.light((3.6, 2.8, 110), (4.6, 7.4, 120))
    g.front(windows=(('z', D, 1.55, 1.1, 1.0, .1), ('z', D, 6.0, 1.3, 1.0, .1), ('x', W, 1.9, 1.0, .9, .3), ('x', W, 6.9, 1.1, 1.0, .1)), door_wood=(.62, .36, .30))
    with part('front_wall'):
        f.bench(S, (5, D), (2, 1), plan=False), o.tub(1.1, D + .42, -.08, 1.0), f.barrel(S, None, at=(W + .42, 9.3), h=-.08, plan=False)
    greens((W + .28, 1.6), (W + .28, 5.2), (7.6, D + .3))
    g.roofs(chimneys=((.45, 6.45, 1.35, 7.40),), win=(1.1, .9), up_windows=(('z', D, 1.7, 1.0, 1.0), ('z', D, 4.0, 1.0, 1.0), ('z', D, 6.3, 1.0, 1.0), ('x', W, 1.9, 1.0, 1.0), ('x', W, 5.4, 1.0, 1.0), ('x', W, 8.2, 1.0, 1.0)))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
