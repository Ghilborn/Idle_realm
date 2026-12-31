"""The manor: dressed pale stone under dark slates, a columned porch, a clipped garden with a statue. The great hall fills the wing, behind it the dining room at its hearth; the kitchen lies east. Upstairs three bedrooms with doors.

The owner about the refused one: needs rooms of its own, the bed belongs in a bedroom.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   S S . . s . f f . b # w w # h k . #     the dining room: s sideboard  f hearth  b bookshelf | the pantry: w wine, casks | the kitchen
  1   S . . . . . . . . . . . . # . . . #
  2   S . . . . . o . o . . . . # . . . #     o chairs
  3   . . . . . T T T T . . . . . . t t #     T the long table
  4   p . . . . . o . o . . . . # . t t #     p a palm
  5   p . . . . . . . . . . . . # b . . #
  6   # # # # # # # # # . # # # # # # # #
  7           # c . . . . . . p #             c couch   p piano's place: a sideboard, plants
  8           # c . l . . . . . #             l low table, armchairs, carpet
  9           # . . . . . . . a #             a a suit of armour
 10           # t . . . . . . . #             t a tapestry on the wall
 11           # . . . . . . . . #
 12           # p . . . . . . p #
 13           # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung, linen  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 18, 14
from setkit import models as models_  # noqa: E402
models_.LESS.update(chair=.5, bookshelf=.5, home_dining_table=.55, home_armchair=.55, fine_bench=.42, home_column=.42, statue_scholar=.45, home_kitchen_table=.6, home_hutch=.7, home_four_poster=.7, home_suit_plate=.7, fireplace=.7, home_wardrobe=.6)
STONE, OAK = M.sandstone.tinted(1.34, 1.28, 1.18), M.oak.tinted(.66, .46, .38)
WINE, BLUE, GOLD = (.52, .18, .20), (.24, .32, .54), (.64, .50, .22)
PALE = M.mortar.tinted(1.18, 1.10, .98)


def couch(S, x, z, way, tint, fl=0.0, floor=0):
    own(S, 'fine_bench', x, z, way, h=fl, floor=floor, scale=(1.12, 1.0, 1.05), tag='couch', tint=(.85, .62, .55))
    along = way in 'SN'
    obox((x, fl + .47, z), (1.30, .10, .46) if along else (.46, .10, 1.30), M.cloth.tinted(*tint))
    for s, t in ((-.42, (.86, .62, .26)), (.42, (.36, .42, .56))):
        obox((x + (s if along else 0), fl + .58, z + (0 if along else s)), (.36, .13, .30), M.cloth.tinted(*t), 12)


def great_hall(S, g):
    with part('in_furniture'):
        couch(S, 5.05, 8.05, 'E', WINE), f.low_table(S, (6, 8), off=(-.1, .0)), own(S, 'home_armchair', 6.6, 6.98, 'S', tint=(1.1, .72, .70)), own(S, 'home_armchair', 6.6, 9.35, 'N', tint=(1.1, .72, .70))
        own(S, 'home_sideboard', 11.6, 7.24, 'S', tag='shelf'), own(S, 'home_t2_suit_plate', 5.0, 10.35, 'E', scale=.95), own(S, 'home_globe', 12.85, 8.6)
        own(S, 'home_potted_tree', 4.95, 12.6, scale=1.15), own(S, 'home_potted_tree', 12.95, 12.6, scale=1.15), couch(S, 12.95, 10.55, 'W', BLUE)
    with part('in_props'):
        c.rug(6.35, 8.15, 3.0, 2.5, tint=WINE, edge=GOLD), S.piece('carpet', (6, 7), (2, 1)), c.rug(8.6, 10.6, 1.35, 4.6, tint=WINE, edge=GOLD), S.piece('carpet', (8, 9), (1, 4))
        place('tapestry', 4.34, .85, 8.05, 'E', (1.05, .86, .84), 1.1), place('portrait_man', 11.6, 1.6, 6.78, 'S'), place('flowers', 11.1, 1.24, 7.0), place('goblet', 6.3, .45, 8.6), place('bowl', 6.45, .45, 8.2)
        k.chandelier(S, 8.6, 2.75, 9.6, r=.85, power=130, chain=.3), lamp('A', (8.6, 2.45, 9.6), 340, CANDLE, .3)
        o.wall_lamp(S, 'x', 4.30, 9.4, 2.1, 28), o.wall_lamp(S, 'x', 4.30, 11.5, 2.1, 28), o.wall_lamp(S, 'z', 6.72, 8.35, 2.1, 28), o.wall_lamp(S, 'z', 6.72, 10.3, 2.1, 28)


def dining(S, g, preview):
    hearth(S, 7.0, .82, 'S', 1.05, preview, power=380, group='B')
    with part('in_furniture'):
        own(S, 'home_sideboard', 4.55, .72, 'S', tag='shelf'), f.bookshelf(S, (9, 0), 'S', 0, 0, along=.1 if S.north is None else .19), own(S, 'home_wine_rack', 11.35, .82, 'S'), own(S, 'home_cask_rack', 12.35, .90, 'S', scale=.75, plan=False), f.crate(S, (12, 5), at=(12.7, 5.45), s=.62, turn=7), f.crate(S, (12, 5), at=(12.7, 5.45), s=.45, h=.62, turn=-12, plan=False), f.barrel(S, (11, 5), at=(11.35, 5.4))
        for x in (6.05, 7.95):
            place('home_dining_table', x, 0, 3.5, 'S', scale=1.10)
        S.piece('table', (5, 3), (4, 1), 'S')
        for x in (5, 7):
            f.chair(S, (x, 2), 'S', 0, 0, off=(.45, .25)), f.chair(S, (x + 1, 4), 'N', 0, 0, off=(-.1, -.15))
        own(S, 'home_potted_tree', .85, 5.55, scale=1.05), f.settle(S, (0, 3), (1, 2), 'E', off=(.25, .3))
    with part('in_props'):
        for x in (5.6, 6.6, 7.4, 8.4):
            place('plate', x, .86, 3.35 + .3 * (int(x * 10) % 2)), place('goblet', x + .22, .86, 3.6)
        c.candle(S, 6.2, .86, 3.5, 28, tall=.2), c.candle(S, 7.8, .86, 3.5, 28, tall=.2), place('bread', 7.0, .86, 3.5)
        c.rug(7.0, 3.5, 5.4, 2.7, tint=BLUE, edge=GOLD), place('flowers', 4.2, 1.24, .72)
        o.wall_lamp(S, 'z', F, 5.65, 2.1, 28), o.wall_lamp(S, 'z', F, 8.4, 2.1, 28), o.wall_lamp(S, 'z', F, 11.95, 2.1, 28), o.wall_lamp(S, 'x', F, 5.05, 2.1, 28), place('portrait_woman', F + .06, 1.6, 3.95, 'E')


def kitchen(S, g, preview=False):
    with part('in_furniture'):
        own(S, 'home_hutch', 14.02, 5.28, 'E', tag='shelf'), own(S, 'home_kitchen_table', 15.95, 3.05, 'W', tag='table', scale=1.0)
        f.barrel(S, (15, 5), at=(15.25, 5.42)), own(S, 'home_basket_roots', 15.95, 5.55, scale=1.2, plan=False)
        # the pot over its fire, on a hearth of stone (the owner, 30 December: ovens in the manors, "Add the cooking pot over a fire to the manor as well")
        stone_block(15.86, 0, F, 17.42, .14, 1.62, M.fieldstone.tinted(1.18, 1.06, .94), (.42, .30), .03)
        place('st_cooking_pot', 16.62, .13, .98, 'S', scale=.94), S.piece('cooking_pot', (16, 0), (1, 2), 'S', 'workstation', use=(16, 2), craft='cooking', at=(16.62, .98))
        c.hearth_fire(S, 16.70, .15, 1.07, .25, 230, (0, 0, 1)), S.fx('steam', (16.62, 1.05, .98))
    if preview:
        with part('in_preview'):
            c.painted_fire(16.84, .16, 1.21, .46)
    craft.station_oven(S, 14.64, .95, 'S', scale=.90, flue=2.72, cell=(14, 0), size=(2, 2), use=(14, 2)), craft.station_quern(S, 16.72, 5.35, 'N')
    with part('in_props'):
        hung('home_herb_rail', 'S', F, 16.65, .35), o.wall_lamp(S, 'x', 13.72, 4.75, 2.0, 28)


def porch(S, g):
    """Four columns and a flat stone roof before the door."""
    m = g.DX
    with part('base'):
        flags(m - 2.1, D + .02, m + 2.1, D + 1.9, -.05, M.mortar.tinted(1.05, .97, .86), (.86, .62))
    with part('front_wall'):
        for s in (-1, 1):
            for q in (.85, 1.65):
                place('home_column', m + s * q, -.05, D + 1.45, 'S', (1.6, 1.52, 1.4), scale=(.92, 1.16, .92))
        beam((m - 2.0, 2.52, D + 1.42), (m + 2.0, 2.52, D + 1.42), .60, .24, PALE, sag=0), beam((m - 1.95, 2.50, D + .55), (m + 1.95, 2.50, D + .55), 1.2, .20, PALE, sag=0)
        beam((m - 2.12, 2.70, D + .85), (m + 2.12, 2.70, D + .85), 1.95, .12, PALE.tinted(1.05, 1.05, 1.05), sag=0)
        for x in (m - 1.1, m + 1.1):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
        o.tub(m - 2.5, D + 1.5, -.08, 1.15), o.tub(m + 2.5, D + 1.5, -.08, 1.15)


def forecourt(S, g):
    with part('base'):
        flags(14.05, 7.05, W - .05, D - .6, -.085, M.mortar.tinted(1.0, .92, .80), (.86, .68))
    with part('front_wall'):
        place('statue_scholar', 16.0, -.08, 10.3, 'S', scale=.98), o.tub(14.6, 7.7, -.08, 1.15), o.tub(17.3, 12.9, -.08, 1.15)
        f.bench(S, (15, 7), (2, 1), plan=False)
    greens((W + .28, 1.6), (W + .28, 5.4), (4.4, D + .3), (13.4, D + .3))


def up_master(S, fl):
    """The master's room, west in the gable: cells 5-8, 6-12."""
    with part('up_in_furniture'):
        place('home_four_poster', 5.55, fl, 7.95, 'E', (.80, .92, 1.15)), bed(S, (4, 7), (2, 2), 5.52, 7.95, 'E', tint=(.48, .60, 1.05), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 4.95, 9.35, h=fl, floor=1), own(S, 'home_wardrobe', 5.45, 6.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_mirror', 4.95, 10.75, 'E', h=fl, floor=1), f.chest(S, (7, 11), 'N', fl, 1, (.1, .1)), f.armchair(S, (7, 10), 'W', fl, 1, off=(.3, -.3), turn=10)
    with part('up_in_props'):
        c.rug(7.4, 9.0, 1.5, 2.6, fl + .015, BLUE, GOLD), c.candle(S, 4.95, fl + .6, 9.35, 28), o.wall_lamp(S, 'z', 5.72, 6.3, fl + 1.6, 28)
        lamp('B', (7.2, fl + 1.9, 8.8), 110, CANDLE, .8, note=False)


def up_second(S, fl):
    """The second room, east in the gable: cells 10-12, 6-12."""
    with part('up_in_furniture'):
        bed(S, (11, 7), (2, 2), 12.45, 8.15, 'W', tint=(1.0, .50, .50), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 12.75, 6.42, 'S', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_desk', 10.35, 11.05, 'E', h=fl, floor=1), f.stool(S, (11, 11), fl, 1, (-.1, -.4)), f.chest(S, (12, 11), 'W', fl, 1, (.0, .1)), own(S, 'home_nightstand', 12.95, 9.45, h=fl, floor=1)
    with part('up_in_props'):
        c.rug(11.1, 8.7, .9, 1.7, fl + .015, WINE, GOLD), c.candle(S, 12.95, fl + .6, 9.45, 26), c.candle(S, 10.35, fl + .8, 11.35, 28), place('books', 10.35, fl + .8, 10.7, 80), o.wall_lamp(S, 'x', 9.62, 9.2, fl + 1.5, 28)
        lamp('B', (11.4, fl + 1.9, 9.0), 105, CANDLE, .8, note=False)


def up_third(S, fl, up=0):
    """The third, over the kitchen: cells 14-16, 1-5 (up=1: one row less)."""
    with part('up_in_furniture'):
        bed(S, (15, 0), (2, 2), 16.05, 1.32, tint=(.62, .95, .60), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 14.72, .64, h=fl, floor=1), own(S, 'home_washstand', 16.75, 3.2, 'W', h=fl, floor=1, scale=.78), f.chest(S, (16, 4), 'W', fl, 1, (.1, .1 - up * .3)), f.armchair(S, (14, 5 - up), 'N', fl, 1, off=(.1, -.2), turn=-10)
    with part('up_in_props'):
        c.rug(15.6, 3.4 - up * .4, 1.9, 1.2, fl + .015, (.34, .44, .32), GOLD), c.candle(S, 14.72, fl + .6, .64, 26), o.wall_lamp(S, 'z', F, 14.75, fl + 1.65, 28)
        lamp('B', (15.2, fl + 1.9, 3.0), 110, CANDLE, .8, note=False)


def up_gallery(S, fl):
    """The gallery at the head of the stair."""
    with part('up_in_furniture'):
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.26), own(S, 'home_sideboard', 6.3, .72, 'S', h=fl, floor=1), couch(S, 9.1, .85, 'S', WINE, fl, 1), linen(S, (11, 0), 11.6, .58, fl, 1), f.settle(S, (0, 4), (1, 2), 'E', fl, 1, off=(.25, -.3)), own(S, 'home_potted_tree', 12.45, 1.0, h=fl, floor=1)
    with part('up_in_props'):
        c.rug(7.2, 3.0, 6.0, 1.3, fl + .015, WINE, GOLD), c.candle(S, 5.8, fl + 1.24, .72, 24), place('flowers', 6.8, fl + 1.24, .72), place('portrait_man', 7.7, fl + 1.25, F + .07, 'S'), o.wall_lamp(S, 'z', F, 10.3, fl + 1.65, 28)
        lamp('B', (7.4, fl + 1.9, 2.8), 120, CANDLE, .8, note=False)


def upstairs(S, g):
    a, b, e = (1.04, .92, .80), (.90, .96, 1.0), (1.04, .88, .84)
    fl = g.attic(walls=(('x', 13, 0, 6, 3, a), ('z', 5, 4, 9, 7, b), ('z', 5, 9, 13, 11, e), ('x', 9, 5, 12, None, e)), looks=(('z', 13.6, 18, a), ('w', 5.6, 14, b)), tint=(1.04, .98, .86))
    up_master(S, fl), up_second(S, fl), up_third(S, fl), up_gallery(S, fl)
    S.room('bedroom', (5, 6, 8, 12), floor=1), S.room('bedroom', (10, 6, 12, 12), floor=1), S.room('bedroom', (14, 1, 16, 5), floor=1)


def make(plan, preview):
    S = Set('hill_manor', W, D, 2, seed=163, storey=2.8, height=9.2, types=['manor'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [8.6, 2.45, 9.6], [8.6, .8, 6.2]
    g = House(S, W, D, north=8.38, ZB=7, wing=(4, 14), H=2.8, roof='slate', tint=(.72, .74, .82), wall='stone', stone=STONE, gable='stone', pitch=1.12, back=4.95, door=(8.5, 'wing'), shutter=(.30, .36, .52))
    g.wall('x', 13, 0, 6, 3, tint=(1.04, .98, .86)), g.wall('x', 10, 0, 6, 3, look='panel', tint=(1.0, .84, .72)), g.wall('z', 6, 4, 13, 9, look='panel', tint=(1.0, .84, .72))
    g.stair()
    S.room('kitchen', (14, 1, 16, 5)), S.room('storeroom', (11, 1, 12, 5)), S.room('dining_room', (1, 1, 9, 5)), S.room('living_room', (5, 7, 12, 12), public=True)
    g.floor('planks', F, F, 13.46, 6.72, (.82, .60, .46)), g.floor('marble', 4.30, 6.82, 14 - F, D - F, (.95, .88, .76)), g.floor('tiles', 13.72, F, W - F, 6.72, (1.0, .86, .72))
    g.inside(tint=(1.04, .98, .86), looks=(('x', 3.0, 7, 'panel', (1.0, .84, .72)), ('z', 3.0, 13.5, 'panel', (1.0, .84, .72)), ('w', 6, 14, 'panel', (1.0, .84, .72))))
    great_hall(S, g), dining(S, g, preview), kitchen(S, g, preview)
    g.light((2.4, 3.6, 90), (12.0, 3.4, 70), (6.4, 11.4, 90), (11.6, 11.4, 90), (15.4, 3.0, 150))
    g.front(windows=(('z', D, 5.6, 1.2, 1.1, .1), ('z', D, 11.9, 1.2, 1.1, .1), ('x', 14, 8.8, 1.2, 1.0, .1), ('x', 14, 11.4, 1.2, 1.0, .1), ('z', 7, 2.1, 1.2, 1.0, .1), ('z', 7, 16.0, 1.2, 1.0, .2), ('x', W, 2.1, 1.0, .9, .3), ('x', W, 4.9, 1.0, .9, .3)), door_wood=(.34, .36, .52), hood=False, door_w=1.3)
    porch(S, g), forecourt(S, g)
    g.roofs(dormers=((15.9, 'main', 5.7), (2.1, 'main', 5.7)), chimneys=((6.4, .55, 7.6, 1.5),), win=(1.4, 1.2))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
