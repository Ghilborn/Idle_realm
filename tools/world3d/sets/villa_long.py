"""The long villa: honey sandstone broadside to the street, clipped trees by the door, the vine arbour along the front of the kitchen. After the approved villa (garden_villa.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   S S . . f f b b . . # h k k w #     S stair  f hearth  b books   the kitchen: h stove  k dresser  w wine
  1   S . . . . . . . . . # . . . . #
  2   S . . a . . a . . o # . . . . #     a armchairs at the fire   o couch
  3   . . . . . . . . . o D . . t t #
  4   s . . . . . . . . . # . . t t #     s sideboard   t kitchen table
  5   . . . . . . T T T . # b . . . #     T dining table with chairs   b barrels, sacks
  6   . . . . . . T T T . # . . . . #
  7   c . . . . . . . . p # . . . . #     c chest, lute   p clipped tree
  8   # # # D # # # # # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 9
V = building('garden_villa')
STONE, WINE, GOLD = V.STONE, V.WINE, V.GOLD


def living(S, g, preview):
    hearth(S, 5.0, .82, 'S', 1.0, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 3.75, 2.55, 'E', tint=(1.1, .72, .70)), own(S, 'home_armchair', 6.45, 2.55, 'W', tint=(1.1, .72, .70)), f.low_table(S, (5, 3), off=(-.3, .1))
        f.bookshelf(S, (6, 0), 'S', 0, 0, along=.35), own(S, 'home_sideboard', .72, 4.75, 'E', scale=1.0, tag='shelf')
        place('home_dining_table', 7.5, 0, 6.0, 'S', scale=1.12), S.piece('table', (6, 5), (3, 2), 'S')
        for x in (6, 8):
            f.chair(S, (x, 4), 'S', 0, 0, off=((x - 7) * -.35, .35)), f.chair(S, (x, 7), 'N', 0, 0, off=((x - 7) * -.35, -.25))
        f.chest(S, (0, 6), 'E', 0, 0, (.05, .1)), own(S, 'home_potted_tree', .85, 7.85, scale=1.1), own(S, 'home_potted_tree', 9.2, 7.85, scale=1.1), own(S, 'fine_bench', 9.25, 2.05, 'W', scale=1.05, tag='couch', tint=(.9, .66, .6))
    with part('in_props'):
        c.rug(5.05, 2.75, 3.2, 1.7, tint=WINE, edge=GOLD), S.piece('carpet', (4, 2), (2, 1)), c.rug(7.5, 6.0, 3.6, 2.5, tint=(.30, .36, .50), edge=GOLD), c.rug(3.5, 7.4, 1.4, 1.5, tint=WINE, edge=GOLD)
        c.candle(S, 7.5, .86, 6.0, 30, tall=.2), place('plate', 7.0, .86, 5.8), place('plate', 8.0, .86, 6.2), place('goblet', 6.85, .86, 6.15), place('goblet', 8.2, .86, 5.85), place('flowers', .72, 1.24, 4.4), place('books', 5.2, .45, 3.6, 20)
        place('portrait_woman', F + .06, 1.6, 4.75, 'E'), place('portrait_man', 8.75, 1.6, F + .06, 'S')
        o.wall_lamp(S, 'x', F, 3.45, 2.05, 28), o.wall_lamp(S, 'x', F, 6.2, 2.05, 28), o.wall_lamp(S, 'z', F, 9.5, 2.05, 28), k.chandelier(S, 7.5, 2.6, 6.0, r=.62, power=110, chain=.35), place('lute', .75, .72, 6.5, 20, rx=60)
        obox((9.25, .46, 2.05), (.44, .09, 1.3), M.cloth.tinted(*WINE))


def garden(S, g):
    """The arbour along the front of the kitchen."""
    with part('base'):
        flags(9.9, D + .05, W - .05, D + 2.1, -.085, M.mortar.tinted(.98, .84, .66), (.80, .62)), flags(2.2, D + .05, 4.8, D + 2.0, -.075, M.mortar.tinted(1.02, .88, .70), (.80, .62))
    with part('front_wall'):
        x0, x1, z1 = 10.3, 15.6, D + 1.75
        for x in (x0, (x0 + x1) / 2, x1):
            beam((x, -.08, z1), (x, 2.12, z1), .15, .15, V.OAK, sag=0)
        beam((x0 - .3, 2.18, z1), (x1 + .3, 2.18, z1), .14, .18, V.OAK, sag=0), beam((x0 - .3, 2.30, D + .12), (x1 + .3, 2.30, D + .12), .10, .14, V.OAK, sag=0)
        for i in range(8):
            x = x0 + (x1 - x0) * i / 7
            beam((x, 2.38, D + .08), (x, 2.28, z1 + .3), .08, .11, V.OAK, sag=0)
        for i in range(15):
            o.foliage(R.uniform(x0, x1), 2.42, R.uniform(D + .4, z1 + .1), R.uniform(.22, .36), 11, M.leaves.tinted(*R.choice(((.80, 1.0, .55), (.95, .95, .5), (.70, .92, .60)))))
        for x in (x0, x1):
            for y in (.4, 1.0, 1.6):
                o.foliage(x, y, z1 + .04, .20, 9, M.leaves.tinted(.8, 1.0, .55))
        f.bench(S, (12, D), (2, 1), plan=False), o.tub(2.1, D + .45, -.08, 1.2), o.tub(4.9, D + .45, -.08, 1.2), o.tub(9.5, D + 1.5, -.08, 1.1)
        c.lantern(S, 12.95, 1.62, D + 1.5, 60, 1.1, hang=.4)
    greens((W + .28, 1.6), (W + .28, 6.4), (.4, D + .3), (7.0, D + .3))


def upstairs(S, g):
    a, b, e = (1.04, .92, .80), (1.0, .96, .84), (.92, .96, 1.0)
    fl = g.attic(walls=(('x', 5, 0, 5, None, b), ('x', 10, 0, 5, None, a), ('z', 5, 5, 10, 7, b), ('z', 5, 10, 15, 12, a)), looks=(('z', 5.6, 10, b), ('z', 10.6, 16, a)), tint=(1.04, .98, .84))
    with part('up_in_furniture'):
        # over the stair: the landing with the books, the desk at the front
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.35), own(S, 'home_desk', .92, 4.6, 'E', h=fl, floor=1), f.stool(S, (1, 4), fl, 1, (.35, .1)), f.armchair(S, (3, 4), 'W', fl, 1, off=(.1, .1), turn=-8), own(S, 'home_globe', .95, 6.0, h=fl, floor=1), f.settle(S, (0, 7), (1, 1), 'E', fl, 1, off=(.25, -.3))
        # the great room in the middle
        place('home_four_poster', 7.9, fl, 1.32, 'S', (1.1, .85, .80)), bed(S, (7, 0), (2, 2), 7.9, 1.35, tint=(.95, .42, .44), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 9.25, .64, h=fl, floor=1), own(S, 'home_wardrobe', 6.3, .66, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.80), f.chest(S, (9, 3), 'W', fl, 1, (.0, .1)), own(S, 'home_mirror', 6.35, 4.1, 'E', h=fl, floor=1), f.armchair(S, (6, 2), 'E', fl, 1, off=(.1, .0), turn=12)
        # the guests, east in the gable
        bed(S, (13, 0), (2, 2), 13.65, 1.32, tint=(.55, .70, 1.05), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 12.25, .64, h=fl, floor=1), own(S, 'home_washstand', 14.75, 4.0, 'W', h=fl, floor=1, scale=.78), f.chest(S, (14, 2), 'W', fl, 1, (.1, .2)), f.armchair(S, (11, 3), 'E', fl, 1, off=(.15, .1), turn=-10), f.settle(S, (8, 6), (2, 1), 'S', fl, 1, off=(.2, -.05)), own(S, 'home_potted_tree', 14.9, 7.4, h=fl, floor=1)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((7.9, 3.4, 2.4, 1.2, WINE, GOLD), (10.4, 7.0, 6.0, .9, WINE, GOLD), (2.8, 4.6, 2.0, 1.5, (.30, .38, .34), GOLD), (13.2, 3.0, 2.2, 1.1, (.32, .40, .58), GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 9.25, fl + .6, .64, 26), c.candle(S, 12.25, fl + .6, .64, 26), c.candle(S, .92, fl + .80, 4.95, 28), place('books', .92, fl + .80, 4.3, 80)
        o.wall_lamp(S, 'z', F, 5.0, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 9.7, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 11.6, fl + 1.65, 28), o.wall_lamp(S, 'x', F, 5.6, fl + 1.6, 28), o.wall_lamp(S, 'z', 5.72, 6.4, fl + 1.5, 28), o.wall_lamp(S, 'z', 5.72, 13.9, fl + 1.5, 28)
        for x, z, power in ((7.9, 3.2, 115), (2.8, 4.8, 110), (13.0, 3.2, 115), (10.5, 7.0, 70)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (6, 1, 9, 4), floor=1), S.room('bedroom', (11, 1, 14, 4), floor=1), S.room('library', [[x, z] for z in range(1, 8) for x in range(1, 5) if not (x < 2 and z < 3)], floor=1)


def make(plan, preview):
    S = Set('villa_long', W, D, 2, seed=379, storey=2.7, height=8.2, types=['villa'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [5.0, 1.0, 1.5], [7.6, .8, 4.4]
    g = House(S, W, D, north=2.6, H=2.7, roof='tile', tint=(1.06, .78, .58), wall='stone', stone=STONE, gable='framed', lime=M.plaster.tinted(2.0, 1.75, 1.35), pitch=1.00, door=(3.5, 'main'), shutter=(.30, .42, .52))
    g.wall('x', 10, 0, 8, 3, tint=(1.04, .98, .84))
    g.stair()
    S.room('kitchen', (11, 1, 14, 7)), S.room('living_room', (1, 1, 9, 7), public=True)
    g.floor('planks', F, F, 10.46, D - F, (.90, .66, .50)), g.floor('tiles', 10.72, F, W - F, D - F, (1.0, .86, .72))
    g.inside(tint=(1.04, .98, .84), looks=(('x', 3.0, 9, 'panel', (1.0, .88, .74)), ('z', 3.2, 10.5, 'panel', (1.0, .88, .74))))
    living(S, g, preview)
    with k.moved(S, 2, 0):
        V.kitchen(S, g)
    g.light((2.4, 4.6, 110), (7.4, 4.4, 110), (12.8, 4.2, 160))
    g.front(windows=(('z', D, 1.6, 1.2, 1.0, .1), ('z', D, 5.9, 1.2, 1.0, .1), ('z', D, 8.3, 1.2, 1.0, .1), ('z', D, 11.6, 1.2, 1.0, .1), ('z', D, 14.2, 1.2, 1.0, .1), ('x', W, 2.4, 1.0, .9, .3), ('x', W, 6.4, 1.0, .9, .3)), door_wood=(.34, .46, .56))
    garden(S, g)
    g.roofs(dormers=((4.2, 'main', D - 1.3), (11.2, 'main', D - 1.3)), chimneys=((4.5, .55, 5.5, 1.45),), win=(1.2, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
