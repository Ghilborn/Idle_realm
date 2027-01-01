"""The hospital on a corner: the healer's office in a wing at the west end, the ward and the apothecary along the back, the herb garden in the wide angle. After the approved hospital (heal_house.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S l B | B | B w # j k t #     l linen  B sickbeds, | screens  w washstand
  1   S . . B . B . B . # . . t #     j jars  k cauldron  t healer's bench
  2   S . . . . . . . . # . . . #
  3   . . . . . . . . . . . . . #
  4   B B . . . . . . . # . . s #     s stool, baskets of herbs
  5   . . . . . . b T T # . . . #     T table with bandages  b brazier
  6   # # # . # # # # # # # # # #
  7   . . . d #                       d the healer's desk
  8   w . . . #      the garden       w a bench to wait on
  9   . . . s #
 10   # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 11
HH = building('heal_house', (("own(S, 'home_desk', 8.45, 7.45, 'S', scale=1.05), f.chair(S, (8, 8), 'N', 0, 0, off=(-.05, -.1))", "own(S, 'home_desk', 8.95, 8.55, 'W', scale=.95), f.stool(S, (7, 8), 0, 0, (.2, .0))"), ("place('books', 8.2, .80, 7.42, 15), c.candle(S, 8.8, .80, 7.4, 26)", "place('books', 8.95, .80, 8.3, 95), c.candle(S, 8.95, .80, 8.9, 26)"),
                             ("o.wall_lamp(S, 'z', 6.72, 7.72, 1.95, 28)", "o.wall_lamp(S, 'z', 6.72, 8.62, 1.95, 28)")))


def garden(S):
    with part('base'):
        flags(6.05, 7.05, W, 10.4, -.085, M.mortar.tinted(.84, .76, .64), (.62, .50))
    with part('front_wall'):
        for x0, x1 in ((6.6, 9.2), (10.2, 13.3)):
            for j, z in enumerate((7.85, 8.85, 9.85)):
                box(x0, -.08, z - .30, x1, .16, z + .30, HH.OAK.tinted(.75, .72, .7))
                for i in range(5):
                    o.foliage(x0 + .28 + i * (x1 - x0 - .5) / 4, .26, z, .22, 14, M.leaves.tinted(*((.62, .85, .42), (.80, .72, .95), (.95, .88, .55))[(i + j) % 3]))
    greens((W + .28, 1.6), (W + .28, 5.4), (.4, 11.3), (5.6, 11.3))
    sign(S, 'healer', 3.62, D, .15)


def upstairs(S, g):
    a = (1.02, 1.0, .92)
    fl = g.attic(walls=(('x', 9, 0, 6, 3, a), ('z', 5, 0, 5, 3, a), ('x', 5, 5, 7, None, a)), looks=(('z', 9.6, 14, a), ('x', 6, 11, a)), tint=(1.06, 1.0, .90))
    with part('up_in_furniture'):
        bed(S, (0, 6), (2, 2), 1.35, 7.35, 'E', tint=(.55, .95, .88), by=(1.05, 1.0, 1.20), fl=fl, floor=1), own(S, 'home_nightstand', .85, 6.42, h=fl, floor=1), own(S, 'home_wardrobe', 4.75, 7.6, 'W', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (4, 9), 'W', fl, 1, (-.1, -.1)), own(S, 'home_desk', 1.6, 9.2, 'E', h=fl, floor=1, scale=.9), f.stool(S, (2, 9), fl, 1, (.2, -.1))
        HH.sickbed(S, (11, 0), (1, 2), 11.62, 1.30, fl=fl, floor=1), own(S, 'home_nightstand', 12.75, .62, h=fl, floor=1), f.armchair(S, (12, 3), 'W', fl, 1, off=(.0, .0), turn=-10), own(S, 'home_washstand', 10.35, .85, h=fl, floor=1, scale=.76), f.chest(S, (12, 5), 'W', fl, 1, (.1, .05))
        linen(S, (3, 0), 3.32, .58, fl, 1), linen(S, (5, 0), 5.42, .58, fl, 1), f.bookshelf(S, (7, 0), 'S', fl, 1, along=.1), f.settle(S, (0, 4), (1, 1), 'E', fl, 1, off=(.25, -.3)), own(S, 'home_potted_tree', 8.45, 4.6, h=fl, floor=1, scale=.9), f.settle(S, (6, 5), (2, 1), 'N', fl, 1, off=(.0, -.1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((2.9, 7.6, 1.6, 1.6, (.40, .56, .52), (.26, .28, .24)), (5.0, 3.0, 3.2, 1.3, (.76, .56, .36), (.30, .22, .13)), (11.4, 3.6, 1.8, 1.2, (.46, .52, .66), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 12.75, fl + .6, .62, 26), c.candle(S, .85, fl + .6, 6.42, 24), c.candle(S, 1.6, fl + .80, 9.5, 26)
        o.wall_lamp(S, 'z', F, 5.65, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 2.35, fl + 1.5, 28), o.wall_lamp(S, 'x', 9.72, 1.7, fl + 1.5, 26), o.wall_lamp(S, 'x', F, 3.4, fl + 1.5, 26)
        for x, z, power in ((2.8, 7.8, 100), (4.6, 2.8, 110), (11.6, 3.0, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 6, 4, 9), floor=1), S.room('sick_room', (10, 1, 12, 5), floor=1)


def make(plan, preview):
    S = Set('heal_corner', W, D, 2, seed=491, storey=2.6, height=8.0, types=['hospital'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.6, 1.9, 4.0], [6.6, .8, 4.6]
    g = House(S, W, D, north=2.5, ZB=7, wing=(0, 6), roof='slate', tint=(.66, .84, .86), wall='lime', lime=M.plaster.tinted(2.1, 2.05, 1.9), gable='framed', pitch=1.06, door=(2.5, 'wing'), shutter=(.34, .52, .60))
    g.wall('x', 9, 0, 6, 3, tint=(1.02, 1.0, .92)), g.wall('z', 6, 0, 5, 3, tint=(1.02, 1.0, .92))
    g.stair()
    S.room('sick_ward', (1, 1, 8, 5)), S.room('apothecary', (10, 1, 12, 5)), S.room('office', (1, 7, 4, 9), public=True)
    g.floor('planks', F, F, 9.46, 6.72, (1.0, .82, .64)), g.floor('flags', 9.72, F, W - F, 6.72, (.92, .82, .70)), g.floor('planks', F, 6.72, 5.72, D - F, (1.0, .82, .64))
    g.inside(tint=(1.06, 1.02, .92))
    HH.ward(S, g), HH.apothecary(S, g)
    with k.moved(S, -4, 0):
        HH.office(S, g)
    g.light((3.0, 3.0, 120), (7.0, 3.6, 100), (11.4, 3.6, 120), (3.0, 8.6, 130))
    g.front(windows=(('z', D, 4.7, .9, 1.0, .1), ('z', 7, 7.6, 1.3, .9, .3), ('z', 7, 11.8, 1.3, .9, .3), ('x', W, 2.2, 1.0, .8, .2), ('x', W, 4.9, 1.0, .8, .2), ('x', 6, 9.2, 1.0, .9, .1)), door_wood=(.40, .56, .66))
    garden(S)
    g.roofs(dormers=((9.6, 'main', 5.7),), chimneys=((10.9, .6, 11.9, 1.5),), win=(1.2, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
