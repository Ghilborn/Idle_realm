"""The hero's keep: the castles' cut stone, two turrets over the flat roof, a great hall behind the gate. Hall with its great hearth, library, kitchen and storeroom below; armoury, treasury and two bedrooms above.

The owner about the refused one: needs subrooms, better layout; more chests and storage, weapons on walls, mannequins with armour.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   S S . b b . g . # h h k . # c c c #     the library: b books  g globe   the kitchen: h stove  k dresser   the store: c chests
  1   S . . . . . . . # . . . . # . . . #
  2   S . . . . . . . # . . . t # . . r #     t kitchen table   r shelf
  3   . . . . . . . . # . . . t . . . r #
  4   d . . a . . . . # . . . . # . . . #     d desk  a armchair
  5   . . . . . . . p # b . . . # b . g #     b barrels  g crates
  6   # # # # # # . # # # # . # # # # # #
  7           # m . . . f f . . m #           f the great hearth  m suits of armour
  8           # . . . . . . . . . #
  9   yard    # w . T T T T . . c #   yard    T the long table  w weapon rack  c chests
 10           # . . T T T T . . . #
 11           # m . . . . . . . w #
 12           # . . . . . . . . . #
 13           # p . . . . . . . p #           p palms
 14           # # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import Fort, bed, greens, hearth, hung, books  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 18, 15
from setkit import models as models_  # noqa: E402
models_.LESS.update(lantern_wall=.18, bed=.47, home_t2_suit_plate=.5, home_t2_suit_leather=.55, home_t2_weapon_rack=.55, home_t2_sword_table=.55, home_nightstand=.6, home_washstand=.6, home_t2_axe_wall=.65, home_t2_blade_wall=.65, home_t2_shield_wall=.65, home_shield_wall=.55, home_axe_wall=.5, goblet=.45, home_sideboard=.28, home_potted_tree=.36, chair=.45, bookshelf=.45, home_dining_table=.5, home_armchair=.5, home_kitchen_table=.5, home_hutch=.6, home_four_poster=.6, home_suit_plate=.42, home_suit_steel=.42, home_suit_leather=.42, fireplace=.6, home_wardrobe=.5, training_dummy=.6, sn_blades=.6, chest=.6, home_stove=.6, arms_swords=.6)
k.LARGER = 1.2
ASH = k.ASH.tinted(1.46, 1.40, 1.32)
OAK, STONE = M.oak.tinted(.80, .58, .44), (1.42, 1.30, 1.12)
WINE, BLUE, GOLD, STEEL = (.58, .20, .18), (.26, .36, .56), (.66, .50, .24), (1.9, 1.85, 1.8)
TOP = 6.3


def hall(S, g, preview):
    hearth(S, 9.05, 7.24, 'S', 1.15, preview, power=560)
    with part('in_furniture'):
        for x in (7.55, 9.55):
            place('home_dining_table', x, 0, 10.4, 'S', scale=1.12)
        S.piece('table', (7, 9), (4, 2), 'S')
        for x in (7, 9):
            f.chair(S, (x, 8), 'S', 0, 0, off=(.3, .85)), f.chair(S, (x + 1, 11), 'N', 0, 0, off=(-.3, -.35))
        for i, x, z, way in (('home_t2_suit_plate', 4.85, 7.35, 'E'), ('home_t2_suit_plate', 13.05, 7.35, 'W'), ('home_t2_suit_plate', 4.85, 11.35, 'E')):
            own(S, i, x, z, way, scale=.97, tint=STEEL, tag='armour_stand')
        own(S, 'home_t2_weapon_rack', 4.75, 9.4, 'E', tag='weapon_rack'), f.chest(S, (12, 9), 'W', 0, 0, (.15, .1)), f.chest(S, (12, 10), 'W', 0, 0, (.15, .3))
        own(S, 'home_potted_tree', 4.95, 13.5, scale=1.15), own(S, 'home_potted_tree', 12.95, 13.5, scale=1.15)
    with part('in_props'):
        c.rug(8.55, 10.4, 5.4, 3.0, tint=BLUE, edge=GOLD), c.rug(9.0, 13.0, 1.3, 2.0, tint=BLUE, edge=GOLD), S.piece('carpet', (8, 12), (2, 2)), k.chandelier(S, 8.55, 2.75, 10.4, r=.85, power=120, chain=.3)
        for x in (7.1, 8.0, 9.2, 10.0):
            place('plate', x, .87, 10.25 + .3 * (int(x * 10) % 2)), place('goblet', x + .22, .87, 10.5)
        c.candle(S, 7.6, .87, 10.4, 28, tall=.2), c.candle(S, 9.55, .87, 10.4, 28, tall=.2), place('platter_pig', 8.55, .87, 10.4)
        hung('home_t2_shield_wall', 'E', 4.30, 8.35, .4), hung('home_t2_axe_wall', 'E', 4.30, 9.4, .55), hung('home_t2_shield_wall', 'E', 4.30, 10.45, .4), hung('home_t2_blade_wall', 'E', 4.30, 12.5, .3), hung('home_t2_shield_wall', 'S', 6.72, 7.55, .4), hung('home_t2_spear_wall', 'S', 6.72, 5.52, .1), hung('home_shield_wall', 'S', 6.72, 10.55, .4)
        o.wall_lamp(S, 'x', 4.30, 7.9, 2.15, 28), o.wall_lamp(S, 'x', 4.30, 11.9, 2.15, 28), o.wall_lamp(S, 'z', 6.72, 12.45, 2.15, 28)


def library(S, g):
    with part('in_furniture'):
        f.bookshelf(S, (3, 0), 'S', 0, 0, along=.1), S.north is not None or books(S, (4, 0), 4.99), own(S, 'home_globe', 6.3, .85), own(S, 'home_desk', .80, 4.5, 'E'), f.stool(S, (1, 4), 0, 0, (.1, .0)), own(S, 'home_armchair', 3.6, 4.35, 'N', tint=(1.1, .72, .68)), own(S, 'home_potted_tree', 7.35, 5.45, scale=1.05), own(S, 'home_sideboard', 7.35, 1.6, 'W', tag='shelf')
    with part('in_props'):
        c.rug(4.4, 3.2, 3.4, 1.9, tint=WINE, edge=GOLD), S.piece('carpet', (4, 2), (2, 2)), c.candle(S, .8, .80, 4.85, 28), place('books', .8, .80, 4.2, 80), place('map', .8, .80, 4.5, 90), hung('home_t2_blade_wall', 'E', F, 4.4, .3), place('portrait_man', 7.1, 1.7, F + .07, 'S')
        o.wall_lamp(S, 'z', F, 2.85, 2.15, 28), o.wall_lamp(S, 'z', F, 5.65, 2.1, 28), o.wall_lamp(S, 'x', F, 3.3, 2.1, 28)


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 9.45, .90, 'S', tag='stove'), own(S, 'home_hutch', 11.15, .62, 'S', tag='shelf'), own(S, 'home_kitchen_table', 12.35, 1.95, 'W', tag='table', scale=.95), f.barrel(S, (9, 5), at=(9.4, 5.35)), f.stool(S, (11, 2), 0, 0, (.0, -.2))
    with part('in_props'):
        hung('home_herb_rail', 'E', 8.72, 2.2), o.wall_lamp(S, 'z', F, 10.3, 2.1, 28), o.wall_lamp(S, 'x', 8.72, 4.4, 2.0, 28), place('basket', 10.3, 0, 5.45)


def store(S, g):
    with part('in_furniture'):
        f.chest(S, (14, 0), 'S', 0, 0, (.0, .3)), f.chest(S, (15, 0), 'S', 0, 0, (.05, .3)), own(S, 'home_cask_rack', 16.7, 1.75, 'W', scale=.85, tag='barrel'), f.barrel(S, (16, 3), at=(16.75, 3.35)), f.barrel(S, (14, 5), at=(14.35, 5.35)), f.crate(S, (16, 5), at=(16.65, 5.35), s=.74, turn=7), f.crate(S, None, at=(16.65, 5.35), h=.74, s=.5, turn=-12, plan=False), own(S, 'home_barrel_grain', 16.75, 4.35)
    with part('in_props'):
        hung('home_t2_shield_wall', 'S', F, 15.05, .45), o.wall_lamp(S, 'z', F, 16.2, 2.1, 28), o.wall_lamp(S, 'x', 13.72, 1.7, 2.0, 28)


def turret(x0, z0, x1, z1, y0, y1):
    """A smaller tower on the roof, with its own battlements."""
    with part('roof_1'):
        k.face('z', z1, x0, x1, y0, y1, ASH, (.76, .42), .05), k.face('x', x1, z0, z1, y0, y1, ASH, (.76, .42), .05)
        k.lancet('z', z1, (x0 + x1) / 2, y0 + .75, 1.1, .5, level=.8), k.lancet('x', x1, (z0 + z1) / 2, y0 + .75, 1.1, .5, level=.8)
        k.flat_roof(x0, z0, x1, z1, y1, ASH, 'nsew')


def outside_(S, g):
    with part('base'):
        flat([(.05, -.085, D - .5), (3.95, -.085, D - .5), (3.95, -.085, 7.05), (.05, -.085, 7.05)], M.dirt.tinted(1.15, 1.0, .82)), flags(14.05, 7.05, W - .05, D - .5, -.085, M.mortar.tinted(.95, .88, .78), (.90, .70)), fa.litter(2, 10.4, 1.6, 2.4, h=-.07, n=18)
    with part('front_wall'):
        place('training_dummy', 1.7, -.08, 8.6, 'S', scale=.98), place('archery_target', 1.7, -.08, 11.6, 'S', scale=.95)
        for x, z in ((14.6, 7.7), (17.35, 7.7), (17.35, 14.0)):
            o.tub(x, z, -.08, 1.15)
        f.bench(S, (15, 7), (2, 1), plan=False)
    with part('up_front'):
        for x in (6.6, 11.4):
            k.banner(x, 5.0, D + .05, .95, 2.1, tint=(.16, .30, .72))
        k.banner(16.0, 5.5, 7.05, .85, 2.0, tint=(.16, .30, .72))
    greens((W + .4, 2.4), (W + .4, 5.6), (4.3, D + .4), (13.8, D + .4))


def upstairs(S, g):
    a, b, e = (1.04, .94, .82), (.94, .98, 1.02), (1.04, .90, .84)
    fl = g.attic(walls=(('x', 13, 0, 6, 3, a), ('z', 6, 4, 9, 7, b), ('z', 6, 9, 13, 11, e), ('x', 9, 6, 13, None, e)), looks=(('z', 13.6, 18, a), ('w', 6.6, 15, b)), tint=(1.02, .96, .86), eaves=False, high=2.3)
    with part('up_in_furniture'):
        # the hero's own room, west over the hall
        place('home_four_poster', 5.55, fl, 9.4, 'E', (.80, .92, 1.15)), bed(S, (4, 9), (2, 2), 5.52, 9.4, 'E', tint=(.48, .60, 1.05), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 4.95, 7.85, h=fl, floor=1), own(S, 'home_wardrobe', 6.2, 7.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_washstand', 4.95, 11.35, 'E', h=fl, floor=1, scale=.78), f.chest(S, (4, 13), 'E', fl, 1, (.3, -.2)), f.armchair(S, (8, 12), 'W', fl, 1, off=(-.1, .1), turn=8)
        # the armoury, east over the hall
        for i, z in (('home_t2_suit_plate', 8.1), ('home_t2_suit_leather', 9.1), ('home_t2_suit_plate', 10.1)):
            own(S, i, 10.45, z, 'E', h=fl, floor=1, scale=.93, tint=STEEL, tag='armour_stand')
        own(S, 'home_t2_sword_table', 12.75, 9.5, 'W', h=fl, floor=1, scale=.9), own(S, 'home_t2_weapon_rack', 10.4, 12.0, 'E', h=fl, floor=1, tag='weapon_rack'), f.chest(S, (12, 12), 'W', fl, 1, (.1, .1)), f.chest(S, (12, 13), 'W', fl, 1, (.1, .1))
        # the guest's room, over the store
        bed(S, (15, 0), (2, 2), 16.05, 1.32, tint=(1.0, .50, .50), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 14.72, .64, h=fl, floor=1), f.chest(S, (16, 4), 'W', fl, 1, (.1, .1)), f.stool(S, (14, 5), fl, 1), own(S, 'home_washstand', 16.75, 5.55, 'W', h=fl, floor=1, scale=.76)
        # the gallery with the hero's treasure
        for x in (3, 4, 5):
            f.chest(S, (x, 0), 'S', fl, 1, (.1 * (x - 3), .3))
        own(S, 'home_sideboard', 7.7, .72, 'S', h=fl, floor=1), own(S, 'home_t2_suit_plate', 9.6, .74, 'S', h=fl, floor=1, scale=.93, tag='armour_stand'), own(S, 'home_suit_plate', 11.9, .74, 'S', h=fl, floor=1, scale=.93, tag='armour_stand', tint=(1.9, 1.85, 1.8)), f.settle(S, (0, 4), (1, 2), 'E', fl, 1, off=(.25, -.1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((7.6, 10.4, 1.5, 2.6, BLUE, GOLD), (11.7, 9.6, .9, 2.4, WINE, GOLD), (15.4, 3.4, 1.9, 1.2, WINE, GOLD), (7.4, 3.4, 7.0, 1.4, WINE, GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 4.95, fl + .6, 7.85, 28), c.candle(S, 14.72, fl + .6, .64, 26), c.candle(S, 7.3, fl + 1.24, .72, 24), place('goblet', 8.1, fl + 1.24, .72), hung('home_t2_shield_wall', 'S', F, 10.75, fl + .40), hung('home_t2_axe_wall', 'S', F, 4.5, fl + .35), hung('home_t2_blade_wall', 'S', 6.62, 12.45, fl + .1)
        o.wall_lamp(S, 'z', F, 6.55, fl + 1.7, 28), o.wall_lamp(S, 'z', F, 12.7, fl + 1.7, 28), o.wall_lamp(S, 'z', F, 14.75, fl + 1.65, 28), o.wall_lamp(S, 'z', 6.72, 5.3, fl + 1.6, 28), o.wall_lamp(S, 'x', 9.62, 11.1, fl + 1.6, 28)
        for x, z, power in ((7.3, 10.2, 115), (11.5, 10.0, 115), (15.2, 3.2, 110), (4.4, 3.2, 100), (9.8, 3.2, 100)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 7, 8, 13), floor=1), S.room('armoury_hall', (10, 7, 12, 13), floor=1), S.room('bedroom', (14, 1, 16, 5), floor=1)


def make(plan, preview):
    S = Set('home_keep', W, D, 2, seed=199, storey=2.8, height=10.0, types=['home_keep'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [9.05, 1.05, 7.95], [8.8, .8, 6.8]
    g = Fort(S, W, D, ASH, north=5.5, tops=(TOP, 5.75), ZB=7, wing=(4, 14), H=2.8, back=4.95, door=(9.5, 'wing'))
    g.wall('x', 8, 0, 6, None, look='stone', tint=STONE), g.wall('x', 13, 0, 6, 3, look='stone', tint=STONE), g.wall('z', 6, 4, 9, 6, look='stone', tint=STONE), g.wall('z', 6, 9, 13, 11, look='stone', tint=STONE)
    g.stair()
    S.room('library', (1, 1, 7, 5)), S.room('kitchen', (9, 1, 12, 5)), S.room('storeroom', (14, 1, 16, 5)), S.room('living_room', (5, 7, 12, 13), public=True)
    g.floor('planks', F, F, 8.46, 6.72, (.82, .60, .46)), g.floor('flags', 4.30, 6.82, 14 - F, D - F, (.84, .76, .66)), g.floor('tiles', 8.72, F, 13.46, 6.72, (1.0, .86, .72)), g.floor('flags', 13.72, F, W - F, 6.72, (.72, .64, .56))
    g.inside(look='stone', tint=STONE, posts=False)
    hall(S, g, preview), library(S, g), kitchen(S, g), store(S, g)
    g.light((4.4, 3.4, 130), (10.8, 3.0, 130), (15.2, 3.0, 100), (6.2, 12.4, 80), (11.8, 12.4, 80))
    g.outside(slits=(('z', 15, 5.8), ('z', 15, 12.2), ('z', 7, 2.0), ('z', 7, 16.0), ('x', 14, 9.4), ('x', 14, 12.6), ('x', 18, 2.2), ('x', 18, 4.9)), lancets=(('z', 15, 9.0), ('z', 7, 2.0), ('x', 14, 11.0), ('x', 18, 3.5)),
              piers=(('z', 15, 4.35), ('z', 15, 13.65), ('x', 18, .35), ('x', 18, 6.6), ('x', 14, 14.6), ('z', 7, .35)))
    outside_(S, g)
    g.roofs(chimneys=((8.55, 7.1, 9.55, 7.9),))
    turret(0, .1, 4.2, 4.2, TOP - .1, TOP + 2.2), turret(13.6, .1, W, 4.4, TOP - .1, TOP + 2.2)
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
