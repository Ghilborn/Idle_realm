"""The hero's villa: white lime on a stone foot under red tiles, a court with a basin in the angle. A dining hall under a chandelier, a living room round the hearth, the kitchen; upstairs the library, the bedroom, and an armoury with the hero's chests.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   S S . . f f . . # h k . w . #     f hearth   the kitchen: h stove  k dresser  w wine
  1   S . . . . . . . # . . . . . #
  2   S . . a . . a . # . . . . t #     a armchairs   t kitchen table
  3   . . . . . . . . . . . . . t #
  4   c . . . . . . . # . . . . . #     c sideboard
  5   . . . . . . . p # b . . . g #     p palm  b barrel  g crate
  6   # # # # # # . # # # # # # # #
  7   m . s s . . . . #                 m suits of armour  s sideboard
  8   . . T T T . . . #                 T table with chairs
  9   w . T T T . . . #   the court
 10   m . . . . . . c #                 c chest
 11   # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung, books  # noqa: E402
from setkit.bring import own  # noqa: E402
from setkit import models as models_  # noqa: E402

models_.LESS.update(lantern_wall=.3, bookshelf=.6, chest=.6, bed=.6, home_t2_spear_wall=.55, home_t2_suit_plate=.75, home_t2_suit_leather=.75, home_t2_sword_table=.75, home_t2_weapon_rack=.75, home_suit_plate=.8)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 12
STONE, OAK = M.fieldstone.tinted(1.30, 1.18, 1.0), M.oak.tinted(.82, .58, .42)
WINE, BLUE, GOLD, STEEL = (.62, .20, .18), (.26, .36, .56), (.66, .50, .24), (1.9, 1.85, 1.8)
PALE = M.mortar.tinted(1.18, 1.10, .98)


def living(S, g, preview):
    hearth(S, 5.0, .82, 'S', 1.05, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 3.65, 2.5, 'E', tint=(1.1, .72, .68)), own(S, 'home_armchair', 6.35, 2.5, 'W', tint=(1.1, .72, .68)), f.low_table(S, (5, 3), off=(-.5, .2))
        own(S, 'home_sideboard', .72, 4.35, 'E', tag='shelf'), f.bookshelf(S, (7, 0), 'S', 0, 0, along=-.1), own(S, 'home_potted_tree', 7.35, 5.45, scale=1.05)
    with part('in_props'):
        c.rug(5.0, 2.8, 3.0, 1.9, tint=WINE, edge=GOLD), S.piece('carpet', (4, 2), (2, 1)), place('goblet', 4.8, .45, 3.6), place('flowers', .72, 1.24, 4.0), place('portrait_man', F + .06, 1.65, 4.35, 'E')
        o.wall_lamp(S, 'z', F, 3.45, 2.1, 28), o.wall_lamp(S, 'z', F, 6.6, 2.1, 28), o.wall_lamp(S, 'x', F, 3.3, 2.1, 28)


def hall(S, g):
    with part('in_furniture'):
        place('home_dining_table', 5.35, 0, 9.0, 'S', scale=1.15), S.piece('table', (4, 8), (2, 2), 'S')      # clear of the street door
        for x in (4, 5):
            f.chair(S, (x, 7), 'S', 0, 0, off=(.35, .55)), f.chair(S, (x, 10), 'N', 0, 0, off=(.35, -.55))
        own(S, 'home_t2_suit_plate', .80, 7.35, 'E', scale=.95, tag='armour_stand'), own(S, 'home_t2_suit_plate', .80, 10.35, 'E', scale=.95, tag='armour_stand'), own(S, 'home_t2_weapon_rack', .72, 8.85, 'E', tag='weapon_rack')
        own(S, 'home_hutch', 2.6, 7.04, 'S', tag='shelf'), f.chest(S, (7, 9), 'W', 0, 0, (.05, .2)), own(S, 'home_potted_tree', 7.35, 10.6, scale=1.1)
    with part('in_props'):
        c.rug(5.0, 9.0, 4.0, 2.8, tint=BLUE, edge=GOLD), k.chandelier(S, 5.35, 2.65, 9.0, r=.80, power=110, chain=.3)
        for x in (4.85, 5.85):
            place('plate', x, .89, 8.85), place('goblet', x + .22, .89, 9.15)
        c.candle(S, 5.35, .89, 9.0, 28, tall=.2), hung('home_t2_shield_wall', 'S', 6.72, 1.55, .3), hung('home_t2_blade_wall', 'S', 6.72, 4.5, .25), hung('home_t2_shield_wall', 'E', F, 9.75, .5)
        o.wall_lamp(S, 'z', 6.72, 5.45, 2.1, 28), o.wall_lamp(S, 'x', F, 8.05, 2.1, 28)


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 9.35, .90, 'S', tag='stove'), own(S, 'home_hutch', 10.65, .62, 'S', tag='shelf'), own(S, 'home_wine_rack', 12.75, .82, 'S'), own(S, 'home_kitchen_table', 13.35, 3.0, 'W', tag='table')
        f.barrel(S, (9, 5), at=(9.35, 5.35)), f.crate(S, (13, 5), at=(13.75, 5.4), s=.66, turn=7), f.stool(S, (12, 3), 0, 0, (-.1, .1)), own(S, 'home_basket_roots', 10.4, 5.4, scale=1.1, plan=False)
    with part('in_props'):
        hung('home_herb_rail', 'E', 8.72, 1.8), o.wall_lamp(S, 'z', F, 11.7, 2.05, 30), o.wall_lamp(S, 'x', 8.72, 4.7, 2.0, 28)


def court(S, g):
    x, z = 11.8, 9.6
    with part('base'):
        flags(9.05, 7.05, W - .05, D - .3, -.085, M.mortar.tinted(1.05, .95, .80), (.80, .62))
    with part('front_wall'):
        lathe([(1.05, -.1), (1.05, .30), (1.14, .30), (1.14, .42), (.90, .42), (.90, .24), (0, .24)], (x, 0, z), PALE, 16)
        lathe([(0, .34), (.91, .34)][::-1], (x, 0, z), M.glass.tinted(.26, .46, .52), 16), lathe([(.20, .3), (.13, .55), (.15, .92), (.46, 1.05), (.50, 1.14), (.40, 1.14), (.12, 1.06), (.10, 1.32), (0, 1.36)], (x, 0, z), PALE, 12)
        for a in range(6):
            q = math.tau * a / 6
            tube([(x + .42 * math.cos(q), 1.10, z + .42 * math.sin(q)), (x + .56 * math.cos(q), .92, z + .56 * math.sin(q)), (x + .62 * math.cos(q), .36, z + .62 * math.sin(q))], .014, M.glass.tinted(.9, 1.1, 1.2), 4)
        for tx, tz in ((9.55, 7.55), (14.45, 7.55), (14.45, 11.2)):
            o.tub(tx, tz, -.08, 1.2)
        f.bench(S, (11, 7), (2, 1), plan=False)
    greens((W + .28, 1.6), (W + .28, 5.4), (.2, D + .3), (7.4, D + .3))


def upstairs(S, g):
    a, b, e = (1.04, .94, .80), (1.02, .96, .88), (.96, .98, 1.0)
    fl = g.attic(walls=(('x', 8, 0, 6, 3, e), ('z', 5, 0, 8, 6, b)), looks=(('z', 8.6, 15, e), ('x', 5.6, 12, b)), tint=(1.04, .98, .86))
    with part('up_in_furniture'):
        place('home_four_poster', 2.55, fl, 7.12, 'S', (1.05, .80, .76)), bed(S, (2, 6), (2, 2), 2.55, 7.15, tint=(.95, .42, .44), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 3.85, 6.42, h=fl, floor=1), own(S, 'home_wardrobe', 4.95, 6.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.86)
        own(S, 'home_washstand', .85, 8.35, 'E', h=fl, floor=1, scale=.78), f.chest(S, (0, 9), 'E', fl, 1, (.1, .4)), f.armchair(S, (5, 9), 'W', fl, 1, off=(.0, .0), turn=10), f.chest(S, (7, 10), 'W', fl, 1, (.05, .0)), own(S, 'home_potted_tree', 7.35, 8.7, h=fl, floor=1, scale=.95)
        # the armoury
        own(S, 'home_t2_suit_plate', 9.35, .74, 'S', h=fl, floor=1, scale=.92, tag='armour_stand'), own(S, 'home_suit_plate', 10.25, .74, 'S', h=fl, floor=1, scale=.92, tag='armour_stand', tint=(1.9, 1.85, 1.8)), own(S, 'home_t2_suit_leather', 11.15, .74, 'S', h=fl, floor=1, scale=.92, tag='armour_stand'), own(S, 'home_t2_weapon_rack', 12.6, .72, 'S', h=fl, floor=1, tag='weapon_rack')
        f.chest(S, (13, 2), 'W', fl, 1, (.1, .0)), f.chest(S, (13, 3), 'W', fl, 1, (.1, .2)), f.chest(S, (13, 4), 'W', fl, 1, (.1, .4)), own(S, 'home_t2_sword_table', 11.0, 4.85, 'N', h=fl, floor=1, scale=.9), f.barrel(S, (9, 5), at=(9.3, 5.3), h=fl, floor=1)
        # the library
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.26), books(S, (4, 0), 5.15, 'S', fl, 1), own(S, 'home_desk', 6.5, .82, 'S', h=fl, floor=1), f.stool(S, (6, 1), fl, 1), own(S, 'home_globe', 7.45, 2.0, h=fl, floor=1), f.settle(S, (0, 3), (1, 2), 'E', fl, 1, off=(.25, -.1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.9, 8.9, 2.0, 1.4, WINE, GOLD), (4.4, 3.2, 3.4, 1.4, BLUE, GOLD), (11.3, 3.0, 2.4, 1.4, (.44, .20, .18), GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.85, fl + .6, 6.42, 26), c.candle(S, 6.85, fl + .8, .8, 28), place('books', 6.15, fl + .8, .8, 12), hung('home_t2_axe_wall', 'E', 8.62, 1.6, fl), hung('home_shield_wall', 'S', F, 13.55, fl + .45), hung('home_t2_spear_wall', 'E', 8.62, 5.1, fl - .1)
        o.wall_lamp(S, 'z', F, 5.65, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 11.8, fl + 1.75, 28), o.wall_lamp(S, 'z', 5.72, 5.8, fl + 1.5, 28)
        for x, z, power in ((4.2, 8.8, 115), (5.0, 2.8, 105), (11.2, 3.0, 125)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 6, 7, 10), floor=1), S.room('storeroom', (9, 1, 13, 5), floor=1)


def make(plan, preview):
    S = Set('home_villa', W, D, 2, seed=193, storey=2.7, height=8.4, types=['home_villa'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [5.0, 1.0, 1.5], [7.0, .8, 5.4]
    g = House(S, W, D, north=2.5, ZB=7, wing=(0, 9), H=2.7, roof='tile', tint=(1.12, .66, .52), wall='lime', stone=STONE, lime=M.plaster.tinted(2.1, 2.0, 1.8), gable='framed', pitch=1.02, back=4.85, door=(3.5, 'wing'), shutter=(.28, .40, .56))
    g.wall('x', 8, 0, 6, 3, tint=(1.04, .98, .84)), g.wall('z', 6, 0, 8, 6, tint=(1.04, .98, .84))
    g.stair()
    S.room('kitchen', (9, 1, 13, 5)), S.room('living_room', (1, 1, 7, 5)), S.room('dining_room', (1, 7, 7, 10), public=True)
    g.floor('planks', F, F, 8.46, 6.72, (.90, .66, .50)), g.floor('tiles', F, 6.82, 9 - F, D - F, (1.05, .92, .80)), g.floor('flags', 8.72, F, W - F, 6.72, (.95, .86, .74))
    g.inside(tint=(1.04, .98, .84), looks=(('x', 3.0, 6.5, 'panel', (1.0, .84, .70)), ('z', 3.0, 8.5, 'panel', (1.0, .84, .70))))
    living(S, g, preview), hall(S, g), kitchen(S, g)
    g.light((2.4, 3.6, 90), (6.2, 9.6, 90), (11.6, 3.0, 150))
    g.front(windows=(('z', D, 1.6, 1.2, 1.0, .1), ('z', D, 6.4, 1.4, 1.0, .1), ('x', 9, 9.2, 1.3, .9, .1), ('z', 7, 10.8, 1.3, .9, .2), ('z', 7, 13.2, 1.2, .9, .2), ('x', W, 2.1, 1.0, .8, .3), ('x', W, 4.9, 1.0, .8, .3)), door_wood=(.34, .42, .56))
    court(S, g)
    g.roofs(dormers=((12.0, 'main', 5.7),), chimneys=((4.5, .55, 5.5, 1.45),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
