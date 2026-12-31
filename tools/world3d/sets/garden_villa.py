"""The villa: honey sandstone under warm tiles, an arbour of vines over the garden terrace. Below the great living room with its hearth, and the kitchen; upstairs a library and two bedrooms, each with its door.

The owner about the refused one: needs rooms of its own, a separate bedroom.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S . . f f . . # h k k t #     f hearth   the kitchen: h stove  k dresser  t long table
  1   S . . . . . . . # . . . . #
  2   S . . . a . a . # . . . . #     a armchairs at the fire
  3   . . . . . . . . . . . t t #
  4   s . . . . . . . # . . t t #     s sideboard
  5   s . . . . . . . # b . . . #     b barrels, sacks
  6   . . . . . . . . # # # # # #
  7   . . T T . . c #                 T dining table with chairs  c clock, plants
  8   . . T T . . . #
  9   l . . . . . o #                 l lute, a chest   o couch
 10   . . . . . . . #
 11   # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 12
STONE, OAK = M.sandstone.tinted(1.22, 1.06, .84), M.oak.tinted(.80, .56, .42)
WINE, GOLD = (.52, .20, .24), (.62, .48, .22)


def living(S, g, preview):
    hearth(S, 5.0, .82, 'S', 1.0, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 3.75, 2.55, 'E', tint=(1.1, .72, .70)), own(S, 'home_armchair', 6.45, 2.55, 'W', tint=(1.1, .72, .70)), f.low_table(S, (5, 3), off=(-.3, .1))
        f.bookshelf(S, (6, 0), 'S', 0, 0, along=.35), own(S, 'home_sideboard', .72, 4.75, 'E', scale=1.0, tag='shelf')
        place('home_dining_table', 3.0, 0, 7.75, 'S', scale=1.12), S.piece('table', (2, 7), (2, 1), 'S'), f.chair(S, (2, 6), 'S', 0, 0, off=(.0, .25)), f.chair(S, (3, 6), 'S', 0, 0, off=(.0, .25)), f.chair(S, (2, 8), 'N', 0, 0, off=(.0, -.1)), f.chair(S, (3, 8), 'N', 0, 0, off=(.0, -.1))
        f.chest(S, (0, 9), 'E', 0, 0, (.05, .1)), own(S, 'home_potted_tree', .85, 10.75, scale=1.1), own(S, 'home_potted_tree', 7.1, 10.75, scale=1.1), own(S, 'fine_bench', 7.15, 8.75, 'W', scale=1.05, tag='couch', tint=(.9, .66, .6))
    with part('in_props'):
        c.rug(5.05, 2.75, 3.2, 1.7, tint=WINE, edge=GOLD), S.piece('carpet', (4, 2), (2, 1)), c.rug(3.0, 7.75, 3.6, 2.7, tint=(.30, .36, .50), edge=GOLD)
        c.candle(S, 3.0, .86, 7.75, 30, tall=.2), place('plate', 2.5, .86, 7.55), place('plate', 3.5, .86, 7.95), place('goblet', 2.35, .86, 7.9), place('goblet', 3.7, .86, 7.6), place('flowers', .72, 1.24, 4.4), place('books', 5.2, .45, 3.6, 20)
        place('tapestry', F + .04, .95, 7.6, 'E', (1.05, .88, .84)), place('portrait_woman', F + .06, 1.6, 4.75, 'E'), o.wall_lamp(S, 'x', F, 3.45, 2.05, 28), o.wall_lamp(S, 'x', F, 6.2, 2.05, 28), o.wall_lamp(S, 'x', F, 9.2, 2.05, 28), k.chandelier(S, 3.6, 2.6, 7.6, r=.62, power=110, chain=.35), place('lute', .75, .72, 9.5, 20, rx=60)
        obox((7.15, .46, 8.75), (.44, .09, 1.3), M.cloth.tinted(*WINE))


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 9.35, .90, 'S', tag='stove'), own(S, 'home_hutch', 10.75, .62, 'S', tag='shelf'), own(S, 'home_wine_rack', 12.1, .82, 'S'), own(S, 'home_kitchen_table', 12.0, 3.6, 'S', tag='table', scale=1.0)
        f.barrel(S, (9, 5), at=(9.35, 5.35)), f.barrel(S, (9, 5), at=(9.95, 5.55), s=.85, plan=False), own(S, 'fine_sacks', 12.65, 5.35, 'W', scale=.85), f.stool(S, (11, 5), 0, 0, (-.1, -.3))
    with part('in_props'):
        hung('home_herb_rail', 'E', 8.72, 1.75), hung('home_herb_rail', 'E', 8.72, 4.9), o.wall_lamp(S, 'z', F, 11.45, 2.0, 30), place('basket', 10.9, 0, 5.4)


def terrace(S, g):
    with part('base'):
        flags(8.05, 7.05, W - .05, D - .4, -.085, M.mortar.tinted(.98, .84, .66), (.80, .62))
    with part('front_wall'):
        x0, x1, z1 = 8.5, 13.3, 9.7
        for x in (x0, (x0 + x1) / 2, x1):                                                    # the arbour: posts, beams, vines
            beam((x, -.08, z1), (x, 2.12, z1), .15, .15, OAK, sag=0)
        beam((x0 - .3, 2.18, z1), (x1 + .3, 2.18, z1), .14, .18, OAK, sag=0), beam((x0 - .3, 2.30, 7.1), (x1 + .3, 2.30, 7.1), .10, .14, OAK, sag=0)
        for i in range(8):
            x = x0 + (x1 - x0) * i / 7
            beam((x, 2.38, 7.05), (x, 2.28, z1 + .35), .08, .11, OAK, sag=0)
        for i in range(17):
            x, z = R.uniform(x0, x1), R.uniform(7.6, z1 + .1)
            o.foliage(x, 2.42, z, R.uniform(.22, .36), 11, M.leaves.tinted(*R.choice(((.80, 1.0, .55), (.95, .95, .5), (.70, .92, .60)))))
        for x in (x0, x1):
            for y in (.4, 1.0, 1.6):
                o.foliage(x, y, z1 + .04, .20, 9, M.leaves.tinted(.8, 1.0, .55))
        place('table_round', 10.6, -.08, 8.5, 12, scale=.8)
        place('chair', 9.65, -.08, 8.5, 'E'), place('chair', 11.55, -.08, 8.5, 'W'), place('jug', 10.6, .58, 8.45), place('basket', 12.8, -.08, 7.6)
        o.tub(8.5, 10.6, -.08, 1.1), o.tub(13.3, 10.6, -.08, 1.1)
        c.lantern(S, 10.9, 1.62, 9.5, 60, 1.1, hang=.4)
    greens((W + .28, 1.6), (W + .28, 5.4), (.2, D + .3), (6.9, D + .3))


def upstairs(S, g):
    a, b = (1.04, .92, .80), (1.0, .96, .84)
    fl = g.attic(walls=(('x', 8, 0, 6, 3, a), ('z', 5, 0, 8, 6, b), ('x', 3, 0, 4, 3, b)), looks=(('z', 8.6, 14, a), ('x', 5.6, 12, b)), tint=(1.04, .98, .84))
    with part('up_in_furniture'):
        place('home_four_poster', 2.0, fl, 7.02, 'S', (1.1, .85, .80)), bed(S, (1, 6), (2, 2), 2.0, 7.05, tint=(.95, .42, .44), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 3.35, 6.42, h=fl, floor=1), own(S, 'home_wardrobe', 4.75, 6.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (6, 9), 'W', fl, 1, (.0, .1)), own(S, 'home_mirror', .95, 9.2, 'E', h=fl, floor=1), f.armchair(S, (4, 9), 'W', fl, 1, off=(.1, -.1), turn=12)
        bed(S, (10, 0), (2, 2), 11.05, 1.32, tint=(.55, .70, 1.05), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 12.25, .64, h=fl, floor=1), own(S, 'home_washstand', 12.65, 3.0, 'W', h=fl, floor=1, scale=.78), f.chest(S, (12, 4), 'W', fl, 1, (.1, .2)), f.stool(S, (10, 4), fl, 1), own(S, 'home_wardrobe', 9.35, .66, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.80)
        f.bookshelf(S, (4, 0), 'S', fl, 1, along=.35), own(S, 'home_desk', 6.85, .82, 'S', h=fl, floor=1), f.stool(S, (6, 1), fl, 1, (.3, .1)), f.armchair(S, (4, 2), 'E', fl, 1, off=(.1, .1), turn=-8), own(S, 'home_globe', 7.45, 2.6, h=fl, floor=1), f.settle(S, (0, 4), (1, 1), 'E', fl, 1, off=(.25, -.3))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.6, 8.6, 2.6, 1.6, WINE, GOLD), (5.6, 2.8, 2.4, 1.3, (.30, .38, .34), GOLD), (10.8, 3.4, 1.9, 1.2, (.32, .40, .58), GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.35, fl + .6, 6.42, 26), c.candle(S, 12.25, fl + .6, .64, 26), c.candle(S, 7.2, fl + .80, .8, 28), place('books', 6.55, fl + .80, .8, 12)
        o.wall_lamp(S, 'z', F, 6.05, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 12.9, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 4.0, fl + 1.6, 28)
        for x, z, power in ((3.6, 8.4, 115), (5.8, 2.6, 100), (11.0, 3.0, 110), (1.9, 3.2, 60)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 6, 6, 10), floor=1), S.room('bedroom', (9, 1, 12, 5), floor=1), S.room('library', (4, 1, 7, 4), floor=1)


def make(plan, preview):
    S = Set('garden_villa', W, D, 2, seed=157, storey=2.7, height=8.2, types=['villa'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [5.0, 1.0, 1.5], [6.6, .8, 5.2]
    g = House(S, W, D, north=3.5, ZB=7, wing=(0, 8), H=2.7, roof='tile', tint=(1.10, .84, .66), wall='stone', stone=STONE, gable='framed', lime=M.plaster.tinted(2.0, 1.75, 1.35), pitch=1.04, back=4.85, door=(3.5, 'wing'), shutter=(.36, .50, .40))
    g.wall('x', 8, 0, 6, 3, tint=(1.04, .98, .84))
    g.stair()
    S.room('kitchen', (9, 1, 12, 5)), S.room('living_room', (1, 1, 7, 10), public=True)
    g.floor('planks', F, F, 8.46, 6.72, (.90, .66, .50)), g.floor('planks', F, 6.72, 8 - F, D - F, (.90, .66, .50)), g.floor('tiles', 8.72, F, W - F, 6.72, (1.0, .86, .72))
    g.inside(tint=(1.04, .98, .84), looks=(('x', 3.0, 12, 'panel', (1.0, .88, .74)), ('z', 3.0, 8.5, 'panel', (1.0, .88, .74))))
    living(S, g, preview), kitchen(S, g)
    g.light((2.4, 3.6, 90), (3.4, 8.6, 110), (6.4, 6.0, 80), (11.0, 3.0, 150))
    g.front(windows=(('z', D, 1.6, 1.2, 1.0, .1), ('z', D, 6.2, 1.5, 1.0, .1), ('x', 8, 9.6, 1.4, .9, .1), ('z', 7, 10.2, 1.3, .9, .2), ('z', 7, 12.4, 1.1, .9, .2), ('x', W, 2.1, 1.0, .8, .3), ('x', W, 4.9, 1.0, .8, .3)), door_wood=(.40, .50, .40))
    terrace(S, g)
    g.roofs(dormers=((11.0, 'main', 5.7),), chimneys=((4.5, .55, 5.5, 1.45),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
