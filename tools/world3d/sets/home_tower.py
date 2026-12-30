"""The hero's tower: the castles' cut stone, a high tower with a turret over a lower gatehouse. Dining hall, living room and armoury below; study, treasury and bedroom above.

The owner about the refused one: needs subrooms, better layout; more chests and storage, weapons on walls, mannequins with armour.

      0 1 2 3 4 5 6 7 8 9 0
  0   S S . f f . # m m m #     f hearth   the armoury: m suits of armour
  1   S . . . . . # . . . #
  2   S . a . . a # . . r #     a armchairs  r weapon rack
  3   . . . . . . . . . . #
  4   s . . . . . # . . c #     s sideboard  c chests
  5   . . . . . b # t . c #     b barrel  t table of swords
  6   # # # # . # # # # # #
  7   h k . . . . #             h stove  k dresser
  8   . . T T . . #             T table with chairs
  9   w . T T . c #             w weapons  c chest
 10   # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import Fort, bed, greens, hearth, hung  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 11
ASH = k.ASH.tinted(1.58, 1.48, 1.34)
OAK, STONE = M.oak.tinted(.80, .58, .44), (1.42, 1.30, 1.12)
WINE, BLUE, GOLD, STEEL = (.58, .20, .18), (.26, .36, .56), (.66, .50, .24), (1.9, 1.85, 1.8)
TOP = 8.3


def living(S, g, preview):
    hearth(S, 4.05, .82, 'S', 1.0, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 2.85, 2.5, 'E', tint=(.72, .84, 1.15)), own(S, 'home_armchair', 5.25, 2.5, 'W', tint=(.72, .84, 1.15)), own(S, 'home_sideboard', .72, 4.35, 'E', tag='shelf'), f.barrel(S, (5, 5), at=(5.4, 5.4))
    with part('in_props'):
        c.rug(4.05, 2.7, 2.5, 1.6, tint=BLUE, edge=GOLD), S.piece('carpet', (3, 2), (2, 1)), hung('home_t2_blade_wall', 'E', F, 4.35, .45), hung('home_t2_shield_wall', 'E', F, 5.7, .2), c.candle(S, .72, 1.24, 4.0, 26), place('books', .72, 1.24, 4.7, 80)
        o.wall_lamp(S, 'x', F, 3.3, 2.1, 28), o.wall_lamp(S, 'z', F, 5.55, 2.1, 28)


def armoury(S, g):
    with part('in_furniture'):
        for i, x in (('home_t2_suit_plate', 7.4), ('home_t2_suit_plate', 8.4), ('home_t2_suit_leather', 9.4)):
            own(S, i, x, .74, 'S', scale=.95, tint=STEEL, tag='armour_stand')
        own(S, 'home_t2_weapon_rack', 9.98, 2.5, 'W', tag='weapon_rack'), f.chest(S, (9, 3), 'W', 0, 0, (.1, .35)), f.chest(S, (9, 4), 'W', 0, 0, (.1, .45)), own(S, 'home_t2_sword_table', 7.95, 5.05, 'N', scale=.80)
    with part('in_props'):
        hung('home_t2_axe_wall', 'E', 6.72, 1.5, .1), hung('home_t2_spear_wall', 'E', 6.72, 5.1), o.wall_lamp(S, 'z', F, 7.9, 2.15, 28), o.wall_lamp(S, 'z', F, 9.9, 2.15, 28), c.rug(8.4, 3.1, 1.7, 1.3, tint=(.46, .20, .18), edge=(.32, .24, .14))


def dining(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', .95, 7.36, 'S', scale=.95, tag='stove'), own(S, 'home_hutch', 2.15, 7.04, 'S', tag='shelf'), f.round_table(S, (1, 8), chairs='ES', out=.90), own(S, 'home_t2_suit_plate', 3.35, 7.12, 'S', scale=.92, tag='armour_stand'), f.chest(S, (5, 8), 'W', 0, 0, (.05, .3)), own(S, 'home_potted_tree', 5.4, 9.55, scale=1.0)
    with part('in_props'):
        place('plate_chicken', 2.4, .82, 8.4), place('mug_full', 2.75, .82, 8.6), c.candle(S, 2.5, .82, 8.75, 28), hung('home_herb_rail', 'S', 6.72, 3.45), hung('home_t2_shield_wall', 'E', F, 8.55, .3)
        o.wall_lamp(S, 'z', 6.72, 5.6, 2.05, 28), o.wall_lamp(S, 'x', F, 9.0, 2.1, 28)


def outside_(S, g):
    with part('base'):
        flags(7.05, 7.05, W - .05, D - .3, -.085, M.mortar.tinted(.90, .84, .74), (.74, .58))
    with part('front_wall'):
        place('training_dummy', 9.0, -.08, 9.1, 'S', scale=.95), o.tub(7.5, 7.6, -.08, 1.05), o.tub(10.5, 7.6, -.08, 1.05), f.bench(S, (8, 7), (2, 1), plan=False)
    with part('up_front'):
        k.face('z', 6.98, 0, 7, 5.4, TOP, ASH, (.80, .42), .05)                                 # the high wall over the gatehouse's roof
        k.banner(1.4, 4.75, D + .05, .80, 1.8, tint=(.16, .30, .72)), k.banner(5.6, 4.75, D + .05, .80, 1.8, tint=(.16, .30, .72)), k.banner(9.0, 7.6, 7.05, .95, 2.4, tint=(.16, .30, .72))
        for ax, at, u in (('z', 7, 2.0), ('z', 7, 5.0), ('x', W, 3.4)):                       # the third row of lights
            k.slit(ax, at, u, 6.35, 1.0, level=.7)
    greens((W + .4, 2.4), (W + .4, 5.6), (.3, D + .4))


def turret(x0, z0, x1, z1, y0, y1):
    """A smaller tower on the roof, with its own battlements."""
    with part('roof_1'):
        k.face('z', z1, x0, x1, y0, y1, ASH, (.72, .40), .05), k.face('x', x1, z0, z1, y0, y1, ASH, (.72, .40), .05)
        k.lancet('z', z1, (x0 + x1) / 2, y0 + .95, 1.15, .55, level=.8), k.lancet('x', x1, (z0 + z1) / 2, y0 + .95, 1.15, .55, level=.8)
        k.flat_roof(x0, z0, x1, z1, y1, ASH, 'nsew')


def upstairs(S, g):
    a, b, e = (1.0, .96, .88), (1.04, .92, .80), (.96, .98, 1.0)
    fl = g.attic(walls=(('x', 6, 0, 6, 3, a), ('z', 6, 0, 6, 4, b)), looks=(('z', 6.6, 11, a), ('x', 6.6, 11, b)), tint=(1.0, .96, .88), eaves=False, high=2.3)
    with part('up_in_furniture'):
        bed(S, (1, 7), (2, 2), 2.05, 8.02, tint=(.50, .66, 1.10), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 3.2, 7.40, h=fl, floor=1), own(S, 'home_washstand', .80, 9.5, 'E', h=fl, floor=1, scale=.76), own(S, 'home_wardrobe', 5.55, 8.1, 'W', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (5, 9), 'W', fl, 1, (.05, .05))
        # the treasury
        f.chest(S, (7, 0), 'S', fl, 1, (.1, .3)), f.chest(S, (8, 0), 'S', fl, 1, (.15, .3)), own(S, 'fine_chest_shut', 9.75, .85, 'S', h=fl, floor=1, tag='chest'), own(S, 'home_t2_weapon_rack', 9.98, 2.3, 'W', h=fl, floor=1, tag='weapon_rack'), f.crate(S, (9, 4), at=(9.85, 4.3), h=fl, floor=1, s=.66, turn=8), f.barrel(S, (9, 5), at=(9.75, 5.35), h=fl, floor=1), own(S, 'home_t2_suit_plate', 7.35, 5.2, 'E', h=fl, floor=1, scale=.92, tag='armour_stand')
        # the study
        f.bookshelf(S, (3, 0), 'S', fl, 1, along=.26), own(S, 'home_desk', 5.25, .82, 'S', h=fl, floor=1), f.stool(S, (4, 1), fl, 1, (.4, .1)), own(S, 'home_globe', .80, 5.35, h=fl, floor=1), f.armchair(S, (3, 4), 'N', fl, 1, off=(-.2, .2), turn=-12)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.7, 9.2, 1.7, 1.2, BLUE, GOLD), (3.4, 3.2, 2.4, 1.3, WINE, GOLD), (8.3, 3.2, 1.7, 1.4, WINE, GOLD)):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.2, fl + .6, 7.4, 26), c.candle(S, 5.3, fl + .8, .8, 28), place('books', 4.7, fl + .8, .8, 12), hung('home_t2_axe_wall', 'E', 6.62, 1.6, fl), hung('home_t2_blade_wall', 'S', F, 7.9, fl + .35), hung('home_t2_shield_wall', 'E', F, 3.9, fl), place('map', 5.0, fl + .8, .85)
        o.wall_lamp(S, 'z', F, 4.15, fl + 1.7, 28), o.wall_lamp(S, 'z', F, 9.25, fl + 1.7, 28), o.wall_lamp(S, 'z', 6.72, 3.7, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 9.0, fl + 1.5, 26)
        for x, z, power in ((3.7, 8.6, 110), (3.8, 3.2, 95), (8.6, 3.0, 105)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 7, 5, 9), floor=1), S.room('storeroom', (7, 1, 9, 5), floor=1)


def make(plan, preview):
    S = Set('home_tower', W, D, 2, seed=197, storey=2.6, height=12.4, types=['home_tower'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [4.05, 1.0, 1.5], [5.2, .8, 4.6]
    g = Fort(S, W, D, ASH, north=2.5, tops=(TOP, 5.55), ZB=7, wing=(0, 7), door=(3.5, 'wing'))
    g.wall('x', 6, 0, 6, 3, look='stone', tint=STONE), g.wall('z', 6, 0, 6, 4, look='stone', tint=STONE)
    g.stair()
    S.room('armoury_hall', (7, 1, 9, 5)), S.room('living_room', (1, 1, 5, 5)), S.room('kitchen', (1, 7, 5, 9), public=True)
    g.floor('planks', F, F, 6.46, 6.72, (.80, .60, .46)), g.floor('flags', F, 6.82, 7 - F, D - F, (.86, .78, .68)), g.floor('flags', 6.72, F, W - F, 6.72, (.80, .72, .62))
    g.inside(look='stone', tint=STONE, posts=False)
    living(S, g, preview), armoury(S, g), dining(S, g)
    g.light((2.0, 3.6, 90), (8.4, 3.2, 130), (4.0, 8.6, 130))
    g.outside(slits=(('z', 11, 1.4), ('z', 11, 5.6), ('x', 7, 9.2), ('x', 11, 2.2), ('x', 11, 4.9), ('z', 7, 9.0)), lancets=(('z', 11, 3.5), ('x', 7, 9.2), ('z', 7, 9.0), ('x', 11, 3.4)),
              piers=(('z', 11, .35), ('z', 11, 6.6), ('x', 11, .35), ('x', 11, 6.6)))
    outside_(S, g)
    g.roofs(chimneys=((3.55, .55, 4.55, 1.35),))
    turret(6.2, .1, W, 4.9, TOP - .1, TOP + 2.7)
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
