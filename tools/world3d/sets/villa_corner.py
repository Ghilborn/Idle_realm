"""The corner villa: the great wing at the east end, the kitchen with the stair behind it in the west, the vine arbour in the angle by the street. After the approved villa (garden_villa.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S . . . . # . . . f f b #     S stair  f hearth  b books
  1   S . . . . . # . . . . . . #
  2   . . . . . . D . . a . a . #     a armchairs at the fire
  3   h . . . . . # . . . . . . #     h stove
  4   k . t t . . # s . . . . . #     k dresser  t kitchen table  s sideboard
  5   b . . . . s # . . . . . . #     b barrels  s sacks
  6   # # # # # # # . . . . . . #
  7   the arbour  # . T T . . c #     T dining table with chairs
  8               # . T T . . c #     c couch
  9               # l . . . . . #     l chest and lute
 10               # p . . . . p #     p clipped trees
 11               # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 14, 12, 7, 6
V, CF = building('garden_villa'), building('farmhouse_corner')
STONE, WINE, GOLD = V.STONE, V.WINE, V.GOLD


def upstairs(S, g):
    a, b, e = (1.04, .92, .80), (1.0, .96, .84), (.92, .96, 1.0)
    fl = g.attic(walls=(('x', 6, 0, 4, 2, a), ('z', 4, 6, 13, None, a), ('z', 6, 6, 13, 8, b)), looks=(('z', 6.6, 14, a), ('w', 6.6, 12, b)), tint=(1.04, .98, .84))
    with part('up_in_furniture'):
        # the great room, over the street
        place('home_four_poster', 10.9, fl, 8.02, 'S', (1.1, .85, .80)), bed(S, (10, 7), (2, 2), 10.9, 8.05, tint=(.95, .42, .44), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 12.45, 7.42, h=fl, floor=1), own(S, 'home_wardrobe', 7.35, 9.0, 'E', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (12, 9), 'W', fl, 1, (.0, .1)), own(S, 'home_mirror', 7.15, 10.6, 'E', h=fl, floor=1), f.armchair(S, (9, 10), 'N', fl, 1, off=(.1, -.1), turn=12)
        # the room at the back
        bed(S, (10, 0), (2, 2), 11.05, 1.32, tint=(.55, .70, 1.05), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 12.5, .64, h=fl, floor=1), own(S, 'home_washstand', 12.7, 2.9, 'W', h=fl, floor=1, scale=.78), f.chest(S, (7, 3), 'E', fl, 1, (.1, -.1)), own(S, 'home_wardrobe', 8.35, .66, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.80)
        # the landing: books, a desk, chairs
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.35), own(S, 'home_desk', .92, 4.6, 'E', h=fl, floor=1), f.stool(S, (1, 4), fl, 1, (.35, .1)), f.armchair(S, (3, 4), 'W', fl, 1, off=(.1, .1), turn=-8), own(S, 'home_globe', 5.35, .95, h=fl, floor=1), own(S, 'home_potted_tree', 12.6, 5.4, h=fl, floor=1, scale=.9)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((9.8, 9.9, 2.4, 1.2, WINE, GOLD), (3.2, 3.4, 2.4, 1.6, (.30, .38, .34), GOLD), (9.6, 2.9, 2.2, 1.0, (.32, .40, .58), GOLD), (9.4, 5.6, 4.6, .9, WINE, GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 12.45, fl + .6, 7.42, 26), c.candle(S, 12.5, fl + .6, .64, 26), c.candle(S, .92, fl + .80, 4.95, 28), place('books', .92, fl + .80, 4.3, 80)
        o.wall_lamp(S, 'z', F, 5.0, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 9.5, fl + 1.65, 28), o.wall_lamp(S, 'z', 4.72, 8.0, fl + 1.5, 28), o.wall_lamp(S, 'z', 6.72, 9.75, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 5.6, fl + 1.6, 28)
        for x, z, power in ((9.8, 9.6, 125), (3.0, 3.6, 110), (9.8, 2.6, 110), (9.4, 5.4, 70)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (7, 7, 12, 10), floor=1), S.room('bedroom', (7, 1, 12, 3), floor=1), S.room('library', [[x, z] for z in range(1, 6) for x in range(1, 6) if not (x < 2 and z < 3)], floor=1)


def make(plan, preview):
    S = Set('villa_corner', W, D, 2, seed=383, storey=2.7, height=8.2, types=['villa'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [11.0, 1.0, 1.5], [7.4, .8, 5.4]
    g = House(S, W, D, north=4.5, ZB=ZB, wing=(XA, W), H=2.7, roof='slate', tint=(.80, .78, .82), wall='stone', stone=M.sandstone.tinted(1.34, 1.22, 1.04), gable='framed', lime=M.plaster.tinted(2.1, 1.9, 1.55), pitch=1.04, door=(9.5, 'wing'), shutter=(.52, .30, .30))
    g.wall('x', XA, 0, 6, 2, tint=(1.04, .98, .84), flush=True)
    g.stair()
    S.room('kitchen', (1, 2, 5, 5)), S.room('living_room', (7, 1, 12, 10), public=True)
    g.floor('tiles', F, F, XA + .04, ZB - F, (1.0, .86, .72)), g.floor('planks', XA + F, F, W - F, ZB - F, (.90, .66, .50)), g.floor('planks', XA + F, ZB - F, W - F, D - F, (.90, .66, .50))
    g.inside(tint=(1.04, .98, .84), looks=(('w', 6.6, 12, 'panel', (1.0, .88, .74)), ('z', 6.4, 14, 'panel', (1.0, .88, .74))))
    CF.kitchen(S)
    with k.moved(S, XA, 0):
        V.living(S, g, preview)
    g.light((2.8, 4.4, 160), (9.4, 3.6, 90), (9.4, 8.6, 120), (12.4, 6.0, 80))
    g.front(windows=(('z', ZB, 1.5, 1.1, 1.0, .1), ('z', ZB, 4.2, 1.1, 1.0, .1), ('z', D, 7.6, 1.2, 1.0, .1), ('z', D, 12.2, 1.2, 1.0, .1), ('x', W, 2.3, 1.0, .9, .3), ('x', W, 5.4, 1.0, .9, .3), ('x', W, 8.7, 1.0, .9, .3)), door_wood=(.52, .34, .32))
    with k.moved(S, -8, 0):
        V.terrace(S, g)
    greens((W + .28, 1.6), (W + .28, 9.4))
    g.roofs(chimneys=((10.5, .55, 11.5, 1.45),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
