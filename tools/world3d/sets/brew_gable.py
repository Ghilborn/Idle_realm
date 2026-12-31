"""The alchemist: grey fieldstone under violet slates, a steep gable, green light in the laboratory's windows. Cauldron, bench and shelves stand along the walls.

The owner about the refused one: the cauldron along the walls, not so many repeating assets.

      0 1 2 3 4 5 6 7 8 9 0
  0   S S c b # j k k t t #     store: c crates b casks    laboratory: j jars  k cauldron  t alchemist's bench
  1   S . . . # . k k . . #
  2   S . . . # . . . . s #     s seeds and powders in drawers
  3   # # # . # a . . . . #     a scales and potions, against the wall
  4   j . . . . . . . . . #     j jars   the maker's door from behind the counter
  5   . . . C C # . . . l #     C counter  l the great book on its stand
  6   h . . . . # # # # # #     h herbs in drawers
  7   . . T T . #                T the table of potions
  8   . . . . c #                c chest
  9   # D # # # #
Upstairs: bedroom under the gable, study at the back, the drying loft full of herbs.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import bed, counter_l, greens, House, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 10
OAK, GREEN = M.oak.tinted(.72, .54, .42), (.35, 1.0, .42)
GLOWS = ((.30, .95, .45), (.62, .35, .95), (.95, .42, .30), (.35, .65, 1.0), (.95, .80, .30))


def flask(x, h, z, i, s=1.0):
    """A round flask of something bright, corked."""
    lathe([(0, 0), (.055 * s, 0), (.085 * s, .05 * s), (.075 * s, .11 * s), (.025 * s, .15 * s), (.025 * s, .21 * s), (0, .21 * s)], (x, h, z), M.glass.tinted(*GLOWS[i % 5]), 9)
    lathe([(0, 0), (.022 * s, 0), (.022 * s, .04 * s), (0, .04 * s)], (x, h + .21 * s, z), OAK, 6)


def laboratory(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 5.45, .80, wear=OAK), own(S, 'st_cauldron', 7.05, 1.18, 'S', use=(7, 2), scale=1.08), own(S, 'st_alchemist', 9.25, .86, 'S', scale=.96)
        own(S, 'home_brew_table', 5.15, 2.50, 'E', scale=1.0), own(S, 'sn_seeds', 10.12, 3.0, 'W', wear=OAK)
        own(S, 'home_lectern', 9.75, 5.12, 'W', scale=1.05), f.barrel(S, (6, 5), at=(6.45, 6.0), s=.92), f.crate(S, (7, 5), at=(7.15, 6.02), s=.58, turn=8), f.stool(S, (8, 2), 0, 0, (.2, -.2))
    with part('in_props'):
        hung('home_herb_rail', 'E', 4.72, 1.85), place('shelf_bottles', 9.3, 1.62, F + .22, 'S', scale=1.05)
        for i, (x, z) in enumerate(((7.0, 6.0), (7.28, 6.1), (6.42, 5.95))):
            flask(x, .60 if i < 2 else .64, z, i, 1.2)
        lamp('A', (7.05, 1.55, 1.75), 130, GREEN, .25, note=False), lamp('A', (7.05, .22, 1.6), 60, WARM, .2, note=False)
        o.wall_lamp(S, 'z', F, 8.08, 2.05, 24), c.lantern(S, 8.0, 2.05, 4.2, 200, 1.2, group='A', hang=.55)
        c.rug(7.7, 4.05, 2.4, 1.7, tint=(.42, .34, .58), edge=(.26, .22, .28)), S.piece('carpet', (7, 4), (2, 1))
        fa.litter(7.0, 2.5, .8, .4, n=8, mat=M.leaves.tinted(.7, .8, .5))


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 3.98, 5.45, tint=(.86, .78, .80)), S.floors[0]['furniture'][-1].update(staff=[3, 4])
        own(S, 'sn_shelf_jars', .86, 4.85, 'E', wear=OAK.tinted(1.1, 1, 1), tint=(.8, 1.05, .85)), own(S, 'home_hutch', .72, 6.45, 'E', tint=(.9, .85, .9))
        x, z = 3.25, 7.70                                                                # the table of potions on dark cloth
        place('home_dining_table', x, 0, z, 'S', scale=(1.10, 1.0, 1.0)), S.piece('table', (2, 7), (2, 1), 'S')
        flat([(x - .95, .845, z + .40), (x + .95, .845, z + .40), (x + .95, .845, z - .40), (x - .95, .845, z - .40)], M.cloth.tinted(.34, .24, .46))
        flat([(x - .95, .60, z + .405), (x + .95, .60, z + .405), (x + .95, .85, z + .405), (x - .95, .85, z + .405)], M.cloth.tinted(.34, .24, .46))
        for i in range(9):
            flask(x - .76 + i * .19, .85, z + (.20 if i % 2 else -.02), i, 1.15 + .25 * (i % 3 == 0))
        for i in range(5):
            flask(x - .6 + i * .3, .85, z - .26, i + 2, 1.35)
        own(S, 'fine_chest_shut', 5.02, 8.95, 'W', scale=.9)
    with part('in_props'):
        for i in range(3):
            flask(3.4 + i * .17, 1.02, 5.42, i, 1.0)
        o.wall_lamp(S, 'x', F, 5.68, 2.05, 30), o.wall_lamp(S, 'x', F, 8.0, 1.95, 28), c.lantern(S, 2.5, 2.05, 6.6, 130, 1.2, hang=.55)
        c.rug(1.75, 8.25, 1.4, 1.2, tint=(.34, .46, .36), edge=(.26, .22, .16))


def store(S, g):
    with part('in_furniture'):
        own(S, 'fine_crates', 1.55, 2.92, 'N', scale=.72), f.barrel(S, at=(4.05, .78), s=.95, plan=False), f.barrel(S, at=(4.08, 1.42), s=.8, plan=False)
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 3.42, 1.95, 26)


def outside_(S, g):
    with part('base'):
        flat([(6.05, -.085, 9.7), (W - .05, -.085, 9.7), (W - .05, -.085, 7.05), (6.05, -.085, 7.05)], M.dirt.tinted(.85, .74, .62))
    with part('front_wall'):
        for j, z in enumerate((7.75, 8.55, 9.35)):                                         # beds of herbs beside the house
            beam((6.5, .0, z + .30), (10.6, .0, z + .30), .06, .16, OAK, sag=0)
            for i in range(7):
                o.foliage(6.75 + i * .60, .10 + .05 * ((i + j) % 2), z, .22, 14, M.leaves.tinted(*((.62, .85, .42), (.80, .72, .95), (.45, .75, .55))[(i + j) % 3]))
        f.barrel(S, at=(5.45, D + .42), plan=False, h=-.06), f.crate(S, at=(4.55, D + .42), s=.6, turn=6, plan=False, h=-.06)
        lamp('B', (8.4, 1.5, 7.35), 26, GREEN, .3, note=False)
    greens((W + .28, 1.4), (W + .28, 5.4), (-.2, 10.2))
    sign(S, 'alchemist', 3.9, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 5, 0, 6, 3, (.92, .94, .86)), ('z', 5, 0, 5, 3, (1.0, .92, .86))), looks=(('z', 5.6, 11, (.92, .94, .86)), ('x', 5.6, 10, (1.0, .92, .86))), tint=(1.0, .94, .84))
    with part('up_in_furniture'):
        bed(S, (1, 6), (2, 2), 1.85, 7.05, tint=(.72, .52, 1.0), by=(1.10, 1.05, 1.24), fl=fl, floor=1)
        own(S, 'home_nightstand', 2.92, 6.42, h=fl, floor=1), own(S, 'home_wardrobe', 4.55, 6.42, h=fl, floor=1, tint=(1.4, 1.3, 1.34), scale=.86)
        f.chest(S, (1, 8), 'E', fl, 1, (-.1, .1)), own(S, 'home_washstand', 4.55, 8.0, 'W', h=fl, floor=1, scale=.72)
        own(S, 'home_desk', 3.45, .82, h=fl, floor=1), f.chair(S, (3, 1), 'N', fl, 1, off=(-.1, .15)), f.bookshelf(S, (0, 4), 'E', fl, 1), own(S, 'home_globe', 4.45, 1.05, h=fl, floor=1, scale=.95), f.armchair(S, (4, 4), 'W', fl, 1, off=(.12, .12), turn=-15)
        own(S, 'st_workbench', 7.0, .82, 'S', h=fl, floor=1, scale=.95), own(S, 'fine_sacks', 9.75, .95, h=fl, floor=1, scale=.85), f.barrel(S, (6, 5), at=(6.35, 5.35), h=fl, floor=1), own(S, 'home_basket_greens', 7.35, 5.45, h=fl, floor=1, scale=1.2), f.crate(S, (9, 5), at=(9.85, 5.45), h=fl, s=.62, floor=1, turn=6)
        own(S, 'home_basket_roots', 8.25, 5.45, h=fl, floor=1, scale=1.2)
        for j, z in enumerate((2.55, 4.5)):                                               # herbs on lines
            for x in (6.35, 9.02):
                beam((x, fl, z), (x, fl + 1.72, z), .07, .07, OAK, sag=0), beam((x, fl + .04, z - .28), (x, fl + .04, z + .28), .07, .07, OAK, sag=0)
            beam((6.25, fl + 1.68, z), (9.12, fl + 1.68, z), .06, .06, OAK, sag=0)
            for i in range(9):
                c.herbs(6.55 + i * .28, fl + 1.64, z, 1.15)
        S.piece('herbs', (6, 2), (3, 1), 'S', floor=1), S.piece('herbs', (6, 4), (3, 1), 'S', floor=1)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((2.9, 8.2, 2.0, 1.1, (.46, .36, .60), (.26, .22, .28)), (2.6, 3.4, 2.2, 1.3, (.44, .54, .42), (.26, .24, .16))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((2, 7), (2, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 2.92, fl + .6, 6.42, 24), c.candle(S, 3.7, fl + .80, .80, 28), place('books', 3.15, fl + .80, .80, 20)
        for i in range(4):
            flask(6.55 + i * .28, fl + .86, .80, i, 1.2)
        o.wall_lamp(S, 'z', F, 2.62, fl + 1.6, 26), o.wall_lamp(S, 'z', 5.72, 3.7, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 8.4, fl + 1.6, 28)
        for x, z, power in ((2.8, 7.8, 95), (2.8, 3.2, 95), (8.0, 3.2, 110)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 6, 4, 8), floor=1)


def make(plan, preview):
    S = Set('brew_gable', W, D, 2, seed=83, storey=2.6, height=8.0, types=['alchemist'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [8.0, 1.9, 4.2], [5.6, .8, 4.6]
    g = House(S, W, D, north=2.5, ZB=7, wing=(0, 6), roof='slate', tint=(.98, .80, 1.10), wall='stone', stone=M.fieldstone.tinted(1.10, 1.10, .98), lime=M.plaster.tinted(.92, .90, .84), gable='framed', pitch=1.16, wpitch=1.45, back=4.75, door=(1.7, 'wing'), shutter=(.44, .34, .58))
    g.wall('z', 3, 0, 5, 3, tint=(.96, .96, .84)), g.wall('x', 4, 0, 3, None, tint=(.94, .96, .84)), g.wall('x', 5, 4, 6, 4, tint=(.94, .96, .84))
    g.stair()
    S.room('storeroom', (1, 1, 3, 2)), S.room('laboratory', (6, 1, 9, 5)), S.room('shop_floor', (1, 4, 4, 8), public=True)
    g.floor('flags', 4.72, F, W - F, 6.72, (.70, .66, .66)), g.floor('planks', F, 3.72, 5.0, 6.72, (.76, .58, .46)), g.floor('planks', F, 6.82, 5.72, D - F, (.76, .58, .46)), g.floor('planks', F, F, 4.5, 3.6, (.70, .54, .42))
    g.inside(tint=(.96, .96, .84))
    laboratory(S, g), shop(S, g), store(S, g)
    g.light((2.6, 5.0, 100), (3.0, 1.9, 90), (8.4, 3.0, 90), (2.8, 8.0, 80))
    g.front(windows=(('z', D, 4.0, 1.5, 1.0, .0), ('x', W, 2.4, 1.1, .8, .2), ('x', W, 5.0, 1.1, .8, .2), ('x', 6, 8.6, 1.0, .9, .1), ('z', 7, 8.4, 1.4, .9, .1)), door_wood=(.46, .36, .56))
    outside_(S, g)
    g.roofs(chimneys=((6.4, .25, 7.6, 1.35),), win=(1.0, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
