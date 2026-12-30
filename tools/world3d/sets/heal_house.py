"""The hospital: white plaster under warm tiles, its gable in the middle of the front, a garden of healing herbs. Beds along the walls, a painted screen beside each; the healer's desk by the door, the apothecary behind its own wall.

The owner about the refused one: it looks like a barracks; rooms of their own, less clutter in the middle.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S l B | B | B w # j k t #     l linen  B sickbeds, | screens  w washstand
  1   S . . B . B . B . # . . t #     j jars  k cauldron  t healer's bench
  2   S . . . . . . . . # . . . #
  3   . . . . . . . . . . . . . #
  4   B B . . . . . . . # . . s #     s stool, baskets of herbs
  5   . . . . . . b T T # . . . #     T table with bandages  b brazier
  6   # # # # # # . # # # # # # #
  7           # . . . d #             d the healer's desk
  8           w . . . . #             w a bench to wait on
  9           # . . . s #
 10           # # D # # #
Upstairs: the healers' bedroom in the gable, two quiet rooms.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung, linen, sign  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 11
OAK, WHITE = M.oak.tinted(.86, .66, .50), (1.7, 1.62, 1.5)


def sickbed(S, cell, size, x, z, way='S', fl=0.0, floor=0, tint=WHITE):
    bed(S, cell, size, x, z, way, tint=tint, by=(.92, .95, 1.10), fl=fl, floor=floor)
    S.floors[floor]['furniture'][-1]['tag'] = 'sickbed'


def bandages(x, h, z, n=4):
    for i in range(n):
        tube([(x + i * .11 - .05, h + .045, z + .03 * (i % 2)), (x + i * .11 + .05, h + .045, z + .03 * (i % 2))], .045, M.canvas.tinted(1.7, 1.6, 1.45), 8)


def ward(S, g):
    with part('in_furniture'):
        for cell, x in (((3, 0), 3.62), ((5, 0), 5.62), ((7, 0), 7.62)):
            sickbed(S, cell, (1, 2), x, 1.28)
        for x in (4.62, 6.62):
            place('home_folding_screen', x, 0, 1.30, 'E', WHITE, scale=1.0)
        sickbed(S, (0, 4), (2, 1), 1.30, 4.62, 'E')
        linen(S, (2, 0), 2.55, .58), own(S, 'home_washstand', 8.65, .85, scale=.80), own(S, 'home_folding_screen', 1.4, 3.55, 'S', scale=1.0, tint=WHITE, plan=False)
        own(S, 'home_dining_table', 7.95, 5.62, 'S', scale=1.0), own(S, 'fine_brazier', .85, 5.55, scale=.9)
    with part('in_props'):
        bandages(7.4, .84, 5.6), place('jug', 8.2, .84, 5.5), place('bowl', 7.95, .84, 5.75), place('bottle_wicker', 8.55, .84, 5.6)
        o.wall_lamp(S, 'z', F, 4.62, 1.95, 28), o.wall_lamp(S, 'z', F, 6.62, 1.95, 28), o.wall_lamp(S, 'x', F, 3.55, 1.95, 26), o.wall_lamp(S, 'x', F, 5.6, 1.95, 26)
        c.lantern(S, 4.6, 2.05, 4.0, 320, 1.2, group='A', hang=.55), c.rug(4.6, 4.05, 2.9, 1.5, tint=(.40, .56, .52), edge=(.26, .28, .24)), S.piece('carpet', (3, 3), (3, 2))


def apothecary(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 10.22, .80, wear=OAK), own(S, 'st_cauldron', 11.35, 1.05, 'S', use=(11, 2), scale=.95), own(S, 'st_alchemist', 13.05, 2.95, 'W', scale=.92), own(S, 'home_brew_table', 10.15, 4.75, 'E', scale=.95)
        own(S, 'home_basket_greens', 12.65, 4.75, scale=1.15), own(S, 'home_basket_greens', 12.75, 5.35, scale=1.0, tint=(1.1, .9, .8)), f.stool(S, (11, 5), 0, 0)
    with part('in_props'):
        hung('home_herb_rail', 'E', 9.72, 2.0), o.wall_lamp(S, 'z', F, 12.45, 1.95, 28), lamp('A', (11.35, 1.5, 1.6), 70, (.45, 1.0, .5), .2, note=False), o.wall_lamp(S, 'x', 9.72, 5.55, 1.95, 26)


def office(S, g):
    with part('in_furniture'):
        own(S, 'home_desk', 8.45, 7.45, 'S', scale=1.05), f.chair(S, (8, 8), 'N', 0, 0, off=(-.05, -.1)), own(S, 'fine_bench', 5.25, 8.85, 'E', scale=1.0), own(S, 'sn_shelf_ropes', 5.35, 7.42, wear=OAK, tag='shelf'), own(S, 'home_potted_tree', 9.15, 9.95, scale=.95)
    with part('in_props'):
        place('books', 8.2, .80, 7.42, 15), c.candle(S, 8.8, .80, 7.4, 26)
        o.wall_lamp(S, 'z', 6.72, 7.72, 1.95, 28), o.wall_lamp(S, 'x', 4.30, 9.95, 1.95, 28), c.rug(6.9, 8.85, 1.7, 1.5, tint=(.40, .56, .52), edge=(.26, .28, .24))


def garden(S, g):
    with part('base'):
        for x0, x1 in ((-.02, 3.95), (10.05, W)):
            flags(x0, 7.05, x1, 9.9, -.085, M.mortar.tinted(.84, .76, .64), (.62, .50))
    with part('front_wall'):
        for x0, x1 in ((.35, 2.9), (10.95, 13.6)):
            for j, z in enumerate((7.75, 8.75)):                                             # raised beds of herbs
                box(x0, -.08, z - .32, x1, .16, z + .32, OAK.tinted(.75, .72, .7))
                for i in range(5):
                    o.foliage(x0 + .28 + i * (x1 - x0 - .5) / 4, .26, z, .22, 14, M.leaves.tinted(*((.62, .85, .42), (.80, .72, .95), (.95, .88, .55))[(i + j) % 3]))
        f.bench(S, (10, 7), (1, 1), plan=False), place('barrow', 3.2, -.08, 9.55, 70, scale=.9)
    greens((W + .28, 1.6), (W + .28, 5.4), (-.2, 7.4), (4.4, 11.3))
    sign(S, 'healer', 8.1, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 9, 0, 6, 3, (1.02, 1.0, .92)), ('z', 5, 4, 9, 6, (1.02, 1.0, .92))), looks=(('z', 9.6, 14, (1.02, 1.0, .92)), ('w', 6, 11, (1.02, 1.0, .92))), tint=(1.06, 1.0, .90))
    with part('up_in_furniture'):
        # the healers' room in the gable
        bed(S, (7, 6), (2, 2), 8.05, 7.05, tint=(.55, .95, .88), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 5.35, 6.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84)
        f.chest(S, (8, 9), 'W', fl, 1, (.1, -.1)), own(S, 'home_desk', 4.95, 8.35, 'E', h=fl, floor=1, scale=.95), f.stool(S, (6, 8), fl, 1, (-.2, -.1))
        # a quiet room for the very ill at the east, the linen landing
        sickbed(S, (11, 0), (1, 2), 11.62, 1.30, fl=fl, floor=1), own(S, 'home_nightstand', 12.75, .62, h=fl, floor=1), f.armchair(S, (12, 3), 'W', fl, 1, off=(.0, .0), turn=-10), own(S, 'home_washstand', 10.35, .85, h=fl, floor=1, scale=.76), f.chest(S, (12, 5), 'W', fl, 1, (.1, .05))
        linen(S, (3, 0), 3.32, .58, fl, 1), linen(S, (4, 0), 4.42, .58, fl, 1), f.bookshelf(S, (7, 0), 'S', fl, 1, along=.1), f.settle(S, (0, 4), (1, 2), 'E', fl, 1, off=(.25, -.1)), f.low_table(S, (2, 4), fl, 1, off=(-.3, .3)), own(S, 'home_potted_tree', 8.55, 1.05, h=fl, floor=1, scale=.9)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((6.5, 8.75, 2.4, 1.3, (.40, .56, .52), (.26, .28, .24)), (5.0, 3.0, 3.2, 1.3, (.76, .56, .36), (.30, .22, .13)), (11.4, 3.6, 1.8, 1.2, (.46, .52, .66), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((5, 8), (4, 2), (10, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 12.75, fl + .6, .62, 26), c.candle(S, 4.95, fl + .80, 8.7, 28), place('books', 4.95, fl + .80, 8.1, 95), c.candle(S, 1.8, fl + .45, 4.9, 22)
        o.wall_lamp(S, 'z', F, 5.65, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 12.2, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 7.72, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 3.4, fl + 1.5, 26)
        for x, z, power in ((6.8, 8.0, 95), (4.6, 2.8, 110), (11.6, 3.0, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 6, 8, 9), floor=1), S.room('sick_room', (10, 1, 12, 5), floor=1)


def make(plan, preview):
    S = Set('heal_house', W, D, 2, seed=103, storey=2.6, height=8.0, types=['hospital'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [4.6, 1.9, 4.0], [7.0, .8, 4.6]
    g = House(S, W, D, ZB=7, wing=(4, 10), roof='tile', tint=(1.12, .92, .78), wall='lime', lime=M.plaster.tinted(2.1, 2.05, 1.9), gable='framed', pitch=1.06, back=4.75, door=(6.5, 'wing'), shutter=(.40, .62, .56))
    g.wall('x', 9, 0, 6, 3, tint=(1.02, 1.0, .92)), g.wall('z', 6, 4, 9, 6, tint=(1.02, 1.0, .92))
    g.stair()
    S.room('sick_ward', (1, 1, 8, 5)), S.room('apothecary', (10, 1, 12, 5)), S.room('office', (5, 7, 8, 9), public=True)
    g.floor('planks', F, F, 9.46, 6.72, (1.0, .82, .64)), g.floor('flags', 9.72, F, W - F, 6.72, (.92, .82, .70)), g.floor('planks', 4.30, 6.72, 9.72, D - F, (1.0, .82, .64))
    g.inside(tint=(1.06, 1.02, .92))
    ward(S, g), apothecary(S, g), office(S, g)
    g.light((3.0, 3.0, 120), (7.0, 3.6, 100), (11.4, 3.6, 120), (7.0, 8.6, 130))
    g.front(windows=(('z', D, 5.05, .9, 1.0, .1), ('z', 7, 2.2, 1.3, .9, .3), ('z', 7, 12.0, 1.3, .9, .3), ('x', W, 2.2, 1.0, .8, .2), ('x', W, 4.9, 1.0, .8, .2), ('x', 10, 9.2, 1.0, .9, .1)), door_wood=(.42, .64, .58))
    garden(S, g)
    g.roofs(dormers=((2.2, 'main', 5.7), (12.0, 'main', 5.7)), chimneys=((10.9, .6, 11.9, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
