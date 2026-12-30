"""The hero's log cabin: round logs under mossy shingles, one stone chimney, antlers in the gable. Furs and a trophy round the hearth, the kitchen behind a wall; upstairs the bedroom in the loft and a store for the hero's chests.

      0 1 2 3 4 5 6 7 8 9 0
  0   S S . . f f . # h k #      f hearth   the kitchen: h stove  k table
  1   S . . . . . . # . . #
  2   S . . a . . . # . . #      a armchairs on the fur
  3   . . . . . . . . . b #      b barrels
  4   w . . . . . . # b b #      w weapon rack
  5   m . . T . . . # # # #      m a suit of leather   T table with chairs
  6   . . . . . . . #
  7   c . . . . . p #            c chest
  8   # # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung, linen  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
AL = building('arrow_lodge')
OAK = M.oak.tinted(.84, .60, .44)


def living(S, g, preview):
    hearth(S, 5.05, .82, 'S', 1.0, preview)
    with part('in_furniture'):
        own(S, 'home_armchair', 3.75, 2.45, 'E', tint=(1.0, .80, .62)), own(S, 'home_armchair', 6.35, 2.45, 'W', tint=(1.0, .80, .62)), f.round_table(S, (3, 5), chairs='EWN', out=.90)
        own(S, 'sn_blades', .72, 3.95, 'E', tag='weapon_rack', wear=OAK), own(S, 'home_suit_leather', .78, 5.15, 'E', scale=.92, tint=(1.4, 1.3, 1.2), tag='armour_stand'), f.chest(S, (0, 6), 'E', 0, 0, (.05, .1)), f.chest(S, (0, 7), 'E', 0, 0, (.05, .2)), own(S, 'home_potted_tree', 6.45, 7.55, scale=.95), own(S, 'fine_log_stack', 3.15, .72, 'S', scale=.7, plan=False)
    with part('in_props'):
        place('home_hide_rug', 5.05, .01, 2.35, 10, scale=1.15), S.piece('carpet', (4, 2), (2, 1)), AL.antlers(3.15, 1.75, F + .06, s=.9), AL.antlers(6.55, 1.75, F + .06, s=.75), hung('home_spear_wall', 'E', F, 6.3, .2), hung('home_shield_wall', 'E', F, 7.55, .3)
        place('mug_full', 3.3, .82, 5.35), place('plate_chicken', 3.65, .82, 5.65), c.candle(S, 3.5, .82, 5.35, 28), o.wall_lamp(S, 'x', F, 3.35, 2.0, 28), o.wall_lamp(S, 'x', F, 5.6, 2.0, 28), c.dog(6.0, 0, 3.6, 150)


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 8.35, .90, 'S', scale=.95, tag='stove'), own(S, 'home_hutch', 9.6, .62, 'S', tag='shelf'), own(S, 'home_kitchen_table', 9.95, 2.6, 'W', scale=.95, tag='table'), f.barrel(S, (8, 4), at=(8.3, 4.35)), own(S, 'home_basket_roots', 9.2, 4.45, scale=1.1, plan=False)
    with part('in_props'):
        hung('home_herb_rail', 'E', 7.72, 1.8), o.wall_lamp(S, 'z', F, 9.0, 2.0, 28)


def outside_(S, g):
    with part('front_wall'):
        for i in range(12):                                                                  # split logs under the eaves
            n, y = i % 4, i // 4
            beam((8.35 + n * .27 + .12 * (y % 2), .06 + y * .24, 5.08), (8.35 + n * .27 + .12 * (y % 2), .06 + y * .24, 5.75), .26, .26, M.logs.tinted(*[R.uniform(.8, 1.05)] * 3), sag=0)
        lathe([(0, -.1), (.30, -.1), (.30, .34), (0, .34)], (9.95, 0, 6.9), M.logs.tinted(.95, .82, .7), 9), beam((9.95, .34, 6.9), (10.45, .92, 6.75), .05, .05, OAK, sag=0)
        rock((9.92, .40, 6.91), (.16, .14, .05), M.iron), o.tub(7.45, 7.9, -.08, .95), f.bench(S, (1, 9), (2, 1), plan=False)
    with part('up_front'):
        AL.antlers(3.9, 5.05, D + .10, s=1.15)
    greens((W + .28, 1.4), (W + .28, 4.0), (.2, D + .3), (6.4, D + .3))


def upstairs(S, g):
    a, b = (1.0, .92, .76), (1.0, .90, .74)
    fl = g.attic(walls=(('x', 7, 0, 5, 3, a), ('z', 4, 0, 7, 5, b)), looks=(('z', 7.6, 11, a), ('x', 4.6, 9, b)), tint=(1.0, .94, .80))
    with part('up_in_furniture'):
        bed(S, (1, 5), (2, 2), 2.05, 6.05, tint=(1.0, .55, .38), by=(1.10, .98, 1.0), fl=fl, floor=1), own(S, 'home_nightstand', 3.15, 5.40, h=fl, floor=1), own(S, 'home_wardrobe', 4.25, 5.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (6, 7), 'W', fl, 1, (.0, .1)), f.armchair(S, (4, 7), 'W', fl, 1, off=(.0, -.1), turn=10), own(S, 'home_washstand', .85, 7.35, 'E', h=fl, floor=1, scale=.76)
        # the store: chests, crates, a rack
        f.chest(S, (8, 1), 'E', fl, 1, (.0, .2)), f.chest(S, (9, 0), 'S', fl, 1, (.35, .3)), own(S, 'sn_shelf_ropes', 8.55, .58, 'S', h=fl, floor=1, wear=OAK, tag='shelf'), f.crate(S, (9, 4), at=(9.85, 4.3), h=fl, floor=1, s=.6, turn=8), f.barrel(S, (8, 4), at=(8.35, 4.35), h=fl, floor=1)
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_wood_table', 5.6, .80, 'S', h=fl, floor=1, tag='table'), f.stool(S, (5, 1), fl, 1, (0, .1))
    with part('up_in_props'):
        place('home_hide_rug', 4.3, fl + .01, 6.5, 100, scale=1.0), c.rug(5.2, 2.7, 2.8, 1.1, fl + .015, (.44, .36, .24), (.28, .22, .14))
        c.candle(S, 3.15, fl + .6, 5.4, 26), hung('home_blade_wall', 'S', F, 5.6, fl + .25), hung('home_axe_wall', 'E', 7.62, 1.6, fl), place('books', .85, fl + .8, 7.3, 20)
        o.wall_lamp(S, 'z', F, 4.45, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 9.0, fl + 1.65, 28), o.wall_lamp(S, 'z', 4.72, 3.4, fl + 1.5, 28)
        for x, z, power in ((3.8, 6.6, 110), (4.8, 2.5, 95), (9.0, 2.8, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 5, 6, 7), floor=1), S.room('storeroom', (8, 1, 9, 4), floor=1)


def make(plan, preview):
    S = Set('home_log_cabin', W, D, 2, seed=173, storey=2.6, height=7.8, types=['home_log_cabin'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [5.05, 1.0, 1.5], [5.2, .8, 3.8]
    g = House(S, W, D, ZB=6, wing=(0, 8), roof='shingle', tint=(.70, .76, .58), wall='log', gable='boards', pitch=1.06, back=4.75, door=(4.5, 'wing'), shutter=(.50, .24, .18))
    g.wall('x', 7, 0, 5, 3, look='panel', tint=(1.0, .82, .64))
    g.stair()
    S.room('kitchen', (8, 1, 9, 4)), S.room('living_room', (1, 1, 6, 7), public=True)
    g.floor('planks', F, F, 7.46, 5.72, (.92, .70, .52)), g.floor('planks', F, 5.72, 8 - F, D - F, (.92, .70, .52)), g.floor('flags', 7.72, F, W - F, 5.72, (.86, .78, .66))
    g.inside(look='panel', tint=(1.0, .82, .64))
    living(S, g, preview), kitchen(S, g)
    g.light((2.4, 3.4, 80), (4.0, 6.4, 110), (9.2, 2.8, 120))
    g.front(windows=(('z', D, 1.9, 1.1, 1.0, .1), ('z', D, 6.5, 1.0, 1.0, .1), ('x', 8, 7.4, 1.0, .9, .1), ('x', W, 3.0, 1.0, .9, .2)), door_wood=(.62, .40, .26))
    outside_(S, g)
    g.roofs(chimneys=((4.55, .55, 5.55, 1.45),), win=(1.2, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
