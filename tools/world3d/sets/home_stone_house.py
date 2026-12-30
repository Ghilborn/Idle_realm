"""The hero's stone house: grey field stone under dark slates, one chimney over the one hearth. Living room and hearth, the kitchen behind its wall with a workbench; upstairs the bedroom, an armoury and the store with the hero's chests.

The owner about the refused one: doesn't need two chimneys, the layout doesn't make sense.

      0 1 2 3 4 5 6 7 8 9 0 1
  0   S S . . f f . # h k . #      f hearth   the kitchen: h stove  k dresser
  1   S . . . . . . # . . . #
  2   S . . a . . a # . . t #      a armchairs   t kitchen table
  3   . . . . . . . . . . t #
  4   s . . . . . . # . . . #      s sideboard
  5   s . . . . . . # b . w #      b barrel  w workbench
  6   . . T T . . . # # # # #      T table with chairs
  7   m . T T . . . #              m suit of armour
  8   c . . . . . p #              c chest  p palm
  9   # # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hammer, hearth, hung, linen  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 12, 10
STONE, OAK = M.fieldstone.tinted(1.20, 1.12, 1.02), M.oak.tinted(.78, .56, .42)
BLUE, GOLD, STEEL = (.26, .36, .56), (.60, .48, .24), (1.9, 1.85, 1.8)


def living(S, g, preview):
    hearth(S, 5.0, .82, 'S', 1.0, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 3.7, 2.5, 'E', tint=(.72, .84, 1.15)), own(S, 'home_armchair', 6.3, 2.5, 'W', tint=(.72, .84, 1.15))
        own(S, 'home_sideboard', .72, 4.65, 'E', tag='shelf'), own(S, 'home_suit_steel', .78, 7.05, 'E', scale=.95, tint=STEEL, tag='armour_stand'), f.chest(S, (0, 8), 'E', 0, 0, (.05, -.05))
        place('home_dining_table', 3.0, 0, 6.6, 'S', scale=1.05), S.piece('table', (2, 6), (2, 1), 'S'), f.chair(S, (2, 5), 'S', 0, 0, off=(.0, .15)), f.chair(S, (3, 5), 'S', 0, 0, off=(.0, .15)), f.chair(S, (2, 7), 'N', 0, 0, off=(.0, -.15)), f.chair(S, (3, 7), 'N', 0, 0, off=(.0, -.15))
        own(S, 'home_potted_tree', 6.45, 8.55, scale=1.0), own(S, 'fine_bench', 6.45, 6.9, 'W', scale=.95)
    with part('in_props'):
        c.rug(5.0, 2.7, 2.7, 1.5, tint=BLUE, edge=GOLD), S.piece('carpet', (4, 2), (2, 1)), c.rug(3.0, 6.6, 3.2, 2.4, tint=(.46, .24, .20), edge=GOLD)
        place('plate_chicken', 2.7, .81, 6.5), place('mug_full', 3.3, .81, 6.75), c.candle(S, 3.05, .81, 6.6, 28), place('flowers', .72, 1.24, 4.3), hung('home_blade_wall', 'E', F, 4.65, .45), hung('home_shield_wall', 'E', F, 8.25, .3), hung('home_axe_wall', 'E', F, 6.0, .3)
        o.wall_lamp(S, 'x', F, 3.45, 2.05, 28), o.wall_lamp(S, 'x', F, 7.55, 2.05, 28), c.dog(5.6, 0, 3.9, 200)


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 8.35, .90, 'S', scale=.95, tag='stove'), own(S, 'home_hutch', 9.7, .62, 'S', tag='shelf'), own(S, 'home_kitchen_table', 10.9, 2.75, 'W', scale=.95, tag='table'), f.barrel(S, (8, 5), at=(8.35, 5.35)), own(S, 'home_wood_table', 10.45, 5.3, 'N', scale=.85, tag='workbench'), f.stool(S, (9, 3), 0, 0, (.3, .1))
    with part('in_props'):
        hung('home_herb_rail', 'E', 7.72, 1.8), o.wall_lamp(S, 'z', F, 10.5, 2.05, 30), hammer(10.3, .74, 5.25, 30)


def outside_(S, g):
    with part('base'):
        flags(8.05, 7.05, W - .05, D - .4, -.085, M.mortar.tinted(.90, .84, .74), (.74, .58))
    with part('front_wall'):
        f.bench(S, (9, 7), (2, 1), plan=False), o.tub(8.5, 7.6, -.08, 1.0), o.tub(11.5, 7.6, -.08, 1.0), place('training_dummy', 10.4, -.08, 9.0, 'S', scale=.92)
    greens((W + .28, 1.6), (W + .28, 5.2), (.2, D + .3), (6.6, D + .3))


def upstairs(S, g):
    a, b, e = (1.0, .96, .86), (.96, .98, 1.0), (1.04, .92, .80)
    fl = g.attic(walls=(('x', 7, 0, 6, 3, a), ('z', 5, 0, 7, 5, b)), looks=(('z', 7.6, 12, a), ('x', 5.6, 10, b)), tint=(1.02, .96, .86))
    with part('up_in_furniture'):
        bed(S, (1, 6), (2, 2), 2.05, 7.05, tint=(.50, .66, 1.10), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 3.15, 6.40, h=fl, floor=1), own(S, 'home_wardrobe', 4.25, 6.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (6, 8), 'W', fl, 1, (.0, .0)), own(S, 'home_washstand', .85, 8.3, 'E', h=fl, floor=1, scale=.76), f.armchair(S, (4, 8), 'W', fl, 1, off=(.0, -.1), turn=10)
        # the armoury and store
        own(S, 'home_suit_plate', 8.35, .74, 'S', h=fl, floor=1, scale=.92, tint=STEEL, tag='armour_stand'), own(S, 'home_suit_leather', 9.25, .74, 'S', h=fl, floor=1, scale=.92, tint=STEEL, tag='armour_stand'), own(S, 'sn_blades', 10.45, .72, 'S', h=fl, floor=1, tag='weapon_rack', wear=OAK)
        f.chest(S, (10, 2), 'W', fl, 1, (.1, .1)), f.chest(S, (10, 4), 'W', fl, 1, (.1, -.2)), own(S, 'arms_swords', 9.4, 4.85, 'N', h=fl, floor=1, scale=.85)
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_desk', 5.4, .82, 'S', h=fl, floor=1), f.stool(S, (5, 1), fl, 1), f.settle(S, (0, 3), (1, 1), 'E', fl, 1, off=(.25, .2))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((4.1, 7.7, 1.6, 1.9, BLUE, GOLD), (4.8, 3.0, 3.0, 1.3, (.46, .24, .20), GOLD), (9.3, 3.1, 1.9, 1.3, (.44, .20, .18), GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.15, fl + .6, 6.4, 26), c.candle(S, 5.75, fl + .8, .8, 28), place('books', 5.05, fl + .8, .8, 12), hung('home_axe_wall', 'E', 7.62, 1.6, fl), hung('home_shield_wall', 'S', F, 9.8, fl + .45)
        o.wall_lamp(S, 'z', F, 4.35, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 8.8, fl + 1.75, 28), o.wall_lamp(S, 'z', 5.72, 3.5, fl + 1.5, 28)
        for x, z, power in ((3.8, 7.6, 110), (4.8, 2.6, 95), (9.4, 3.0, 110)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 6, 6, 8), floor=1), S.room('storeroom', (8, 1, 10, 5), floor=1)


def make(plan, preview):
    S = Set('home_stone_house', W, D, 2, seed=179, storey=2.6, height=8.0, types=['home_stone_house'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [5.0, 1.0, 1.5], [5.6, .8, 4.4]
    g = House(S, W, D, ZB=7, wing=(0, 8), roof='slate', tint=(.82, .82, .86), wall='stone', stone=STONE, gable='framed', lime=M.plaster.tinted(1.9, 1.8, 1.6), pitch=1.04, back=4.75, door=(4.5, 'wing'), shutter=(.34, .44, .62))
    g.wall('x', 7, 0, 6, 3, tint=(1.02, .96, .86))
    g.stair()
    S.room('kitchen', (8, 1, 10, 5)), S.room('living_room', (1, 1, 6, 8), public=True)
    g.floor('planks', F, F, 7.46, 6.72, (.94, .72, .54)), g.floor('planks', F, 6.72, 8 - F, D - F, (.94, .72, .54)), g.floor('flags', 7.72, F, W - F, 6.72, (.92, .84, .74))
    g.inside(tint=(1.02, .96, .86))
    living(S, g, preview), kitchen(S, g)
    g.light((2.4, 3.6, 80), (3.6, 7.4, 110), (9.4, 3.2, 130))
    g.front(windows=(('z', D, 1.9, 1.1, 1.0, .1), ('z', D, 6.5, 1.0, 1.0, .1), ('x', 8, 8.4, 1.1, .9, .1), ('z', 7, 10.0, 1.3, .9, .2), ('x', W, 2.1, 1.0, .8, .2), ('x', W, 4.9, 1.0, .8, .2)), door_wood=(.40, .48, .62))
    outside_(S, g)
    g.roofs(dormers=((10.0, 'main', 5.7),), chimneys=((4.5, .55, 5.5, 1.45),), win=(1.2, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
