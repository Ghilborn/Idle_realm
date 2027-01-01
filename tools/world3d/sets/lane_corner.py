"""The corner town house: the living room in a wing at the east end, a little garden in the angle. Ochre lime and timbers under clay tiles. After the approved town house (lane_house.py).

      0 1 2 3 4 5 6 7 8 9 0
  0   S S . b # . s s . c #     S stair  b barrel  s sideboard  c chest
  1   S . . . # f . . . . #     f hearth on the inner wall
  2   . . . . # f . T T . #     T table with chairs
  3   h . . . . . . T T . #     h stove
  4   k . t t # . . . . . #     k dresser  t kitchen table
  5   # # # # # # . . . . #
  6   garden    a . . . o #     a armchair  o couch
  7             l . . . o #     l low table
  8             . . . . p #     p a palm
  9             # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hearth, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 11, 10, 6, 5
A, B_ = (1.10, .92, .72), (.98, .98, .92)


def rooms(S, preview):
    hearth(S, 5.94, 2.05, 'E', .95, preview)
    with part('in_furniture'):
        own(S, 'home_stove', .92, 3.35, 'E', scale=.92, tag='stove'), own(S, 'home_hutch', F + .32, 4.62, 'E', scale=(.95, 1, 1), tag='shelf'), own(S, 'home_kitchen_table', 2.85, 4.45, 'S', scale=.86, tag='table'), f.barrel(S, (3, 0), at=(3.65, .75)), own(S, 'home_basket_greens', 3.7, 1.55, scale=1.0, plan=False)
        own(S, 'home_sideboard', 7.05, .72, 'S', tag='shelf'), f.chest(S, (9, 0), 'S', 0, 0, (.1, .15)), f.round_table(S, (7, 3), chairs='WES', out=.90)
        own(S, 'home_armchair', 5.95, 6.5, 'E', tint=(1.1, .80, .62)), f.low_table(S, (5, 7), off=(.35, .1), size=(.60, .75)), own(S, 'fine_bench', 10.35, 7.0, 'W', tint=(1.1, .8, .7)), own(S, 'home_potted_tree', 10.05, 8.8, scale=.9)
    with part('in_props'):
        c.rug(8.0, 7.2, 2.2, 1.7, tint=(.62, .34, .26), edge=(.34, .26, .16)), S.piece('carpet', (7, 7), (2, 1)), place('bowl', 7.8, .82, 3.85), place('bread', 8.2, .82, 4.1), c.candle(S, 8.0, .82, 4.25, 28), place('books', 5.85, .46, 7.5, 20), c.candle(S, 5.85, .46, 7.75, 22)
        hung('home_herb_rail', 'E', F, 2.6 - .1, -.1), o.wall_lamp(S, 'x', F, 4.0, 1.95, 28), o.wall_lamp(S, 'z', F, 2.6, 1.95, 26), o.wall_lamp(S, 'z', F, 8.6, 1.95, 28), o.wall_lamp(S, 'x', XA + F, 8.4, 1.95, 28), fa.mat(7.5, 9.0, 1.3, .9)
        c.picture('x', XA + F + .02, 6.5, 1.62, .75, .55, M.canvas.tinted(1.2, 1.05, .8))


def yard(S):
    h.garden(.7, ZB + 1.15, 3.9, ZB + 2.75, kinds=('green', 'red', 'roots'), poles=False)
    with part('base'):
        flags(4.05, ZB + .05, XA - .02, D + .1, -.085, M.mortar.tinted(.86, .76, .62), (.60, .5))
    with part('front_wall'):
        f.barrel(S, None, at=(4.55, ZB + .45), h=-.08, plan=False), f.bench(S, (1, ZB), (2, 1), plan=False), o.tub(9.6, D + .42, -.08, 1.0)
    greens((W + .28, 1.6), (W + .28, 6.4), (5.6, D + .3), (.3, ZB + .3))


def upstairs(S, g):
    fl = g.attic(walls=(('x', 4, 0, 3, 2, A), ('z', 3, 4, 10, None, A), ('z', 5, 5, 10, 8, B_)), looks=(('z', 4.6, 11, A), ('w', 5.6, 10, B_)), tint=(1.04, .98, .88))
    with part('up_in_furniture'):
        bed(S, (7, 0), (2, 2), 8.15, 1.22, tint=(1.0, .74, .60), by=(1.10, 1.05, 1.22), fl=fl, floor=1), own(S, 'home_nightstand', 6.85, .62, h=fl, floor=1), own(S, 'home_wardrobe', 5.55, .64, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_washstand', 9.95, .64, h=fl, floor=1, scale=.74)
        bed(S, (6, 6), (2, 2), 7.2, 7.10, tint=(.50, .66, 1.0), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_nightstand', 6.3, 6.42, h=fl, floor=1, scale=.8), f.chest(S, (8, 8), 'N', fl, 1, (.3, .1))
        linen(S, (3, 0), 3.35, .58, fl, 1), own(S, 'home_desk', .78, 4.55, 'E', h=fl, floor=1), f.stool(S, (1, 4), fl, 1, (.25, .1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((8.1, 2.65, 2.4, .8, (.80, .46, .38), (.34, .22, .13)), (8.6, 7.6, 1.4, 1.3, (.40, .50, .62), (.56, .44, .24)), (2.6, 3.6, 1.6, 1.3, (.62, .34, .26), (.34, .26, .16))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 6.85, fl + .6, .62, 26), c.candle(S, 8.05, fl + .6, 6.42, 26), c.candle(S, .78, fl + .80, 4.85, 28), place('books', .78, fl + .80, 4.25, 90)
        o.wall_lamp(S, 'z', F, 7.0, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 8.45, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 3.6, fl + 1.6, 28), o.wall_lamp(S, 'z', 3.72, 8.9, fl + 1.5, 26)
        for x, z, power in ((7.4, 2.3, 100), (7.8, 7.4, 105), (2.6, 3.4, 90)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 1, 9, 2), floor=1), S.room('bedroom', (6, 6, 9, 8), floor=1)


def make(plan, preview):
    S = Set('lane_corner', W, D, 2, seed=283, storey=2.6, height=7.8, types=['house'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [5.9, 1.0, 2.05], [5.6, .8, 4.6]
    g = House(S, W, D, north=8.6, ZB=ZB, wing=(XA, W), roof='tile', tint=(1.0, .88, .78), wall='lime', lime=M.plaster.tinted(1.9, 1.55, 1.10), gable='framed', pitch=1.12, door=(7.5, 'wing'), shutter=(.36, .52, .44))
    g.wall('x', XA, 0, 5, 3, tint=(1.04, .98, .88), flush=True)
    g.stair()
    S.room('kitchen', (1, 2, 4, 4)), S.room('living_room', (6, 1, 9, 8), public=True)
    g.floor('tiles', F, F, XA + .04, ZB - F, (.96, .84, .72)), g.floor('planks', XA + F, F, W - F, ZB - F, (1.0, .80, .60)), g.floor('planks', XA + F, ZB - F, W - F, D - F, (1.0, .80, .60))
    g.inside(tint=(1.04, .98, .88))
    rooms(S, preview)
    g.light((2.3, 3.2, 110), (8.0, 4.4, 110), (7.6, 7.6, 110))
    g.front(windows=(('z', ZB, 2.4, 1.1, .9, .2), ('z', D, 9.5, 1.0, 1.0, .1), ('x', W, 2.4, 1.0, .9, .3), ('x', W, 5.2, 1.0, .9, .3), ('x', W, 8.0, 1.0, .9, .1)), door_wood=(.42, .56, .46))
    yard(S)
    g.roofs(dormers=((2.4, 'main', 4.8),), chimneys=((5.13, 1.55, 6.03, 2.55),), win=(1.2, 1.1), side=(1.0, .9))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
