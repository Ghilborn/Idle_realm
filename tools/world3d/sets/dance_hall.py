"""The brothel: a tavern with a dancing stage, rose plaster under plum slates, red lanterns at the door. Stage, bar and sitting corners below, the kitchen behind its wall; three private rooms with doors upstairs.

The owner about the refused one: similar to a tavern with a dancing stage and rooms of its own.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S . . . . . # h t t w #     S stair   the kitchen: h stove t table w wine
  1   S . . . . . . # . . . . #
  2   S . . . B B . # . . . . #     B the bar
  3   s s . . . . . # . . . . #     s the stage with red curtains, on the west wall where the street side sees it
  4   s s . . . . . . . . . b #     T round tables with stools
  5   s s . . T . . # k . b b #     k kegs  b barrels
  6   s . . . . . . # # # # # #
  7   . . T . . c c #               c couch, an armchair, a low table
  8   d . . . . l a #               d sideboard
  9   p . . . . . p #               p palm
 10   # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung, linen, sign  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 11
TR = building('trader_yard')
OAK, ROSE, GOLD = M.oak.tinted(.70, .46, .38), (.62, .18, .22), (.62, .48, .22)


def cushion(x, h, z, tint, turn=0):
    obox((x, h + .07, z), (.38, .13, .30), M.cloth.tinted(*tint), turn)


def couch(S, cell, size, x, z, way, tint=ROSE, fl=0.0, floor=0):
    """The catalogue's long bench under a red cover with cushions."""
    own(S, 'fine_bench', x, z, way, h=fl, floor=floor, scale=(1.12, 1.0, 1.05), tag='couch', tint=(.85, .62, .55))
    a = {'S': (1, 0), 'N': (1, 0), 'E': (0, 1), 'W': (0, 1)}[way]
    q = (1.30, .10, .46) if a[0] else (.46, .10, 1.30)
    obox((x, fl + .47, z), q, M.cloth.tinted(*tint))
    for s, t in ((-1, (.86, .62, .26)), (1, (.36, .42, .56))):
        cushion(x + a[0] * .42 * s, fl + .50, z + a[1] * .42 * s, t, 12 * s + (90 if a[1] else 0))


def hall(S, g):
    with part('in_furniture'):
        own(S, 'home_stage', 1.42, 4.95, 'E', scale=1.32, tag='stage')
        own(S, 'sn_bar_2', 5.0, 2.45, 'S', tag='bar_counter', tint=(.92, .74, .68)), S.floors[0]['furniture'][-1].update(staff=[4, 1], use=[4, 3])
        f.round_table(S, (4, 5), chairs='ENS', out=.92), f.round_table(S, (2, 7), chairs='ESW', out=.92)
        couch(S, None, None, 5.65, 7.25, 'S'), f.low_table(S, (5, 8), off=(.2, .35)), own(S, 'home_armchair', 6.65, 8.65, 'W', tint=(1.25, .75, .72))
        own(S, 'home_potted_tree', 6.75, 9.75, scale=1.05), own(S, 'home_potted_tree', .85, 9.75, scale=1.05), own(S, 'home_sideboard', .72, 8.55, 'E', scale=.9)
    with part('in_props'):
        place('shelf_bottles', 5.0, 1.25, F + .24, 'S', scale=1.05), place('mug_full', 4.6, 1.06, 2.45), place('mug_empty', 5.5, 1.06, 2.5), place('bottle_wicker', 5.65, .45, 8.75)
        for i, x in enumerate((2.3, 3.6, 6.2)):                                           # red paper lanterns over the hall
            z = (8.6, 3.4, 6.2)[i]
            lathe([(0, 0), (.09, .02), (.17, .14), (.17, .26), (.09, .38), (0, .40)], (x, 1.98, z), M.cloth.tinted(1.0, .28, .22), 9), tube([(x, 2.38, z), (x, 2.75, z)], .008, M.iron, 3)
            lamp('B', (x, 2.0, z), 60, (1.0, .42, .26), .16, note=False)
        lamp('A', (2.45, 2.15, 4.95), 330, CANDLE, .3)
        for z in (3.75, 6.15):
            c.candle(S, 2.65, .02, z, 22, tall=.2)
        c.rug(4.5, 5.35, 2.7, 2.3, tint=ROSE, edge=GOLD), c.rug(5.6, 8.4, 2.2, 1.7, tint=(.42, .24, .36), edge=GOLD), S.piece('carpet', (3, 4), (3, 1))
        place('tapestry', F + .04, .95, 8.55, 'E', (1.1, .85, .85)), o.wall_lamp(S, 'x', F, 3.15, 2.0, 30), o.wall_lamp(S, 'x', F, 7.6, 2.0, 30), o.wall_lamp(S, 'z', F, 3.75, 2.05, 26), o.wall_lamp(S, 'z', F, 6.45, 2.05, 26), place('lute', 1.2, .45, 6.0, 30, rx=70)


def kitchen(S, g):
    with part('in_furniture'):
        own(S, 'home_stove', 8.45, .92, 'S', tag='stove'), own(S, 'home_kitchen_table', 10.15, .82, 'S', tag='table'), own(S, 'home_wine_rack', 11.85, .66, 'S', tag='shelf')
        own(S, 'home_cask_rack', 8.65, 5.45, 'N', scale=.95, tag='barrel'), f.barrel(S, (11, 4), at=(12.1, 4.35)), f.barrel(S, (11, 5), at=(12.05, 5.35), s=.95), f.crate(S, (10, 5), at=(11.2, 5.5), s=.62, turn=8)
    with part('in_props'):
        hung('home_herb_rail', 'E', 7.72, 2.6), o.wall_lamp(S, 'z', F, 11.15, 2.05, 28), o.wall_lamp(S, 'x', 7.72, 1.35, 2.0, 26), place('basket', 9.7, .85, .85), place('bread', 10.6, .85, .9), lamp('A', (8.45, 1.1, 1.65), 60, WARM, .12, note=False)


def outside_(S, g):
    with part('base'):
        flags(8.05, 7.05, W - .05, D - .4, -.085, M.mortar.tinted(.82, .68, .60), (.72, .56))
    with part('front_wall'):
        for x in (2.35, 4.65):
            y = 1.72
            lathe([(0, 0), (.10, .02), (.19, .16), (.19, .30), (.10, .44), (0, .46)], (x, y, D + .42), M.cloth.tinted(1.2, .26, .20), 9), beam((x, y + .52, D), (x, y + .52, D + .48), .05, .05, M.iron, sag=0)
            lamp('B', (x, y + .1, D + .55), 55, (1.0, .30, .18), .16, note=False)
        TR.awning(5.3, 7.5, D + .05, D + 1.1, 2.42, 2.02, (.66, .18, .22), posts=False)
        for x in (8.6, 12.3):
            o.tub(x, 7.65, -.08, 1.05)
        f.bench(S, (10, 7), (2, 1), plan=False)
    greens((W + .28, 1.6), (W + .28, 5.4), (8.4, 10.3))
    sign(S, 'brothel', 7.35, D, .15)


def upstairs(S, g):
    a, b = (1.12, .80, .74), (.84, .88, 1.0)
    fl = g.attic(walls=(('x', 7, 0, 2, 1, b), ('x', 7, 2, 6, 4, a), ('z', 3, 7, 12, None, a), ('z', 5, 0, 7, 4, a)), looks=(('z', 7.6, 13, b), ('x', 5.6, 11, a)), tint=(1.04, .92, .80))

    def room(cell, x, z, tint):
        bed(S, cell, (2, 2), x, z, tint=tint, by=(1.18, 1.05, 1.24), fl=fl, floor=1)
    with part('up_in_furniture'):
        room((1, 6), 2.02, 7.05, (1.15, .40, .45)), own(S, 'home_nightstand', 3.12, 6.42, h=fl, floor=1), own(S, 'home_mirror', 6.35, 6.55, 'S', h=fl, floor=1), f.chest(S, (2, 9), 'N', fl, 1, (.2, -.1)), own(S, 'home_armchair', 5.4, 8.7, 'W', h=fl, floor=1, tint=(1.25, .75, .72)), own(S, 'home_folding_screen', .95, 8.75, 'E', h=fl, floor=1, plan=False)
        bed(S, (10, 1), (2, 1), 11.4, 1.22, 'W', tint=(.55, .62, 1.0), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_mirror', 8.65, .72, 'S', h=fl, floor=1, scale=.95), f.chest(S, (9, 0), 'S', fl, 1, (.15, .3))
        bed(S, (10, 5), (2, 1), 11.4, 5.05, 'W', tint=(.95, .72, .35), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_mirror', 10.35, 4.42, 'S', h=fl, floor=1, scale=.95), f.chest(S, (8, 5), 'E', fl, 1, (-.1, .2))
        linen(S, (3, 0), 3.32, .58, fl, 1), couch(S, None, None, 5.35, .85, 'S', fl=fl, floor=1), own(S, 'home_potted_tree', 6.65, 2.6, h=fl, floor=1, scale=.9), own(S, 'home_sideboard', .75, 4.0, 'E', h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.6, 8.4, 2.6, 1.5, ROSE, GOLD), (4.4, 3.1, 3.2, 1.3, (.42, .24, .36), GOLD), (9.3, 2.5, 1.7, .8, (.30, .36, .56), GOLD), (9.6, 5.6, 1.2, .8, (.62, .44, .24), (.30, .22, .14))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.12, fl + .6, 6.42, 28), c.candle(S, .75, fl + 1.12, 4.0, 24), place('flowers', .75, fl + 1.12, 3.6), place('tapestry', 3.9, fl + .85, 5.76, 'S', (1.1, .85, .85), .85), place('portrait_woman', 9.2, fl + 1.15, 3.76, 'S')
        o.wall_lamp(S, 'z', F, 4.35, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 10.35, fl + 1.65, 28), o.wall_lamp(S, 'z', 3.72, 11.45, fl + 1.5, 28), o.wall_lamp(S, 'z', 5.72, 2.75, fl + 1.5, 26)
        for x, z, power in ((3.6, 8.2, 115), (4.4, 2.9, 95), (9.8, 2.2, 80), (10.0, 5.2, 85)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('boudoir', (1, 6, 6, 9), floor=1), S.room('boudoir', (8, 1, 11, 2), floor=1), S.room('boudoir', (8, 4, 11, 5), floor=1)


def make(plan, preview):
    S = Set('dance_hall', W, D, 2, seed=113, storey=2.6, height=8.2, types=['brothel'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [2.45, 2.0, 4.95], [6.0, .8, 4.8]
    g = House(S, W, D, ZB=7, wing=(0, 8), roof='slate', tint=(1.10, .74, .86), wall='lime', lime=M.plaster.tinted(1.95, 1.12, 1.02), gable='framed', pitch=1.04, back=4.75, door=(3.5, 'wing'), shutter=(.52, .20, .24))
    g.wall('x', 7, 0, 6, 4, look='panel', tint=(1.10, .82, .74))
    g.stair()
    S.room('kitchen', (8, 1, 11, 5)), S.room('parlour', (1, 1, 6, 9), public=True)
    g.floor('planks', F, F, 7.46, 6.72, (.80, .56, .44)), g.floor('planks', F, 6.82, 7.72, D - F, (.80, .56, .44)), g.floor('tiles', 7.72, F, W - F, 6.72, (.86, .74, .64))
    g.inside(tint=(1.10, .82, .74), looks=(('x', 3.0, 11, 'panel', (1.10, .82, .74)), ('z', 7.7, 13, 'plaster', (1.05, .96, .82))))
    hall(S, g), kitchen(S, g)
    g.light((2.2, 2.6, 90), (3.0, 8.2, 110), (6.0, 6.4, 80), (10.2, 3.2, 140))
    g.front(windows=(('z', D, 1.35, 1.1, 1.0, .2), ('z', D, 6.2, 1.5, 1.0, .2), ('x', 8, 9.0, 1.0, .9, .2), ('z', 7, 10.4, 1.3, .9, .2), ('x', W, 2.2, 1.0, .8, .3), ('x', W, 4.9, 1.0, .8, .3)), door_wood=(.56, .22, .22))
    outside_(S, g)
    g.roofs(dormers=((10.6, 'main', 5.7),), chimneys=((7.95, .6, 8.95, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
