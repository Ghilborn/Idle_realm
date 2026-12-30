"""The hero's cottage: the first home. White lime under a deep thatch, one chimney, roses at the door. A living room round the hearth, and a bedroom of its own behind a wall.

The owner about the refused one: doesn't need two chimneys, the layout doesn't make sense.

      0 1 2 3 4 5 6 7 8
  0   d . f f s # b b #      d dresser  f hearth  s shelf   the bedroom: b bed
  1   . . . . . # b b #
  2   w a . o . . . . #      w weapons on the wall  a armchair  o stool
  3   . . . . . # c n #      c chest  n wash stand
  4   s . . . . # # # #      s sideboard
  5   . . T . #              T table with chairs
  6   c . . . #              c chest for the hero's things
  7   # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 9, 8


def living(S, g, preview):
    hearth(S, 3.1, .80, 'S', .92, preview)
    with part('in_furniture'):
        S.north is not None or own(S, 'home_hutch', 1.0, .62, 'S', tag='shelf'), own(S, 'sn_shelf_ropes', 4.75, .78, wear=M.oak.tinted(.8, .6, .45), tag='shelf'), own(S, 'home_armchair', 1.55, 2.35, 'E', tint=(1.05, .78, .62)), f.stool(S, (4, 2), 0, 0, (-.1, .2))
        f.round_table(S, (2, 4), chairs='EWS', out=.88), own(S, 'home_sideboard', .72, 3.95, 'E', scale=.80, tag='shelf'), f.chest(S, (0, 6), 'E', 0, 0, (.05, -.35)), own(S, 'home_potted_tree', 4.25, 6.55, scale=.95)
    with part('in_props'):
        c.rug(3.0, 2.35, 2.2, 1.2, tint=(.60, .30, .24), edge=(.52, .40, .22)), S.piece('carpet', (2, 2), (2, 1)), place('bread', 2.4, .82, 4.4), place('mug_full', 2.75, .82, 4.65), c.candle(S, 2.5, .82, 4.75, 28), place('flowers', .72, 1.0, 3.65)
        hung('home_t2_shield_wall', 'E', F, 5.0, .2), hung('home_t2_blade_wall', 'E', F, 2.5, .2), hung('home_coat_hooks', 'E', F, 6.35), o.wall_lamp(S, 'x', F, 3.3, 1.95, 28), o.wall_lamp(S, 'x', F, 5.75, 1.95, 28)


def chamber(S, g):
    with part('in_furniture'):
        bed(S, (6, 0), (2, 2), 7.28, 1.30, tint=(.52, .72, 1.05), by=(1.14, 1.05, 1.24)), f.chest(S, (6, 3), 'E', 0, 0, (.0, .1)), own(S, 'home_washstand', 7.95, 3.2, 'W', scale=.76), own(S, 'home_nightstand', 8.34, .64, plan=False, scale=.8)
    with part('in_props'):
        o.wall_lamp(S, 'x', 5.72, 1.4, 1.95, 28), c.rug(7.0, 2.65, 1.5, .8, tint=(.40, .50, .62), edge=(.52, .42, .24)), place('flowers', 7.95, .8, 3.2)


def outside_(S, g):
    with part('base'):
        flags(5.05, 5.05, W - .05, D - .5, -.085, M.mortar.tinted(.90, .80, .64), (.62, .50))
    with part('front_wall'):
        for s in (-1, 1):                                                              # roses climb beside the door
            for i in range(6):
                o.foliage(2.5 + s * (.85 + .08 * (i % 2)), .15 + i * .36, D + .12, .20, 9, M.leaves.tinted(.72, .95, .55))
                obox((2.5 + s * (.85 + .10 * (i % 2)) + .06, .25 + i * .36, D + .30), (.09, .09, .07), M.cloth.tinted(*((1.2, .32, .36), (1.2, .95, .80))[i % 2]), 30 * i)
        f.bench(S, (6, 5), (2, 1), plan=False), o.tub(8.4, 5.6, -.08, 1.0), f.barrel(S, None, at=(5.45, 5.55), h=-.08, plan=False)
    greens((W + .25, 1.2), (W + .25, 4.2), (.1, D + .3))


def make(plan, preview):
    S = Set('home_cottage', W, D, 1, seed=167, storey=2.4, height=6.4, types=['home_cottage'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [3.1, 1.0, 1.4], [4.2, .7, 3.4]
    g = House(S, W, D, north=1.5, ZB=5, wing=(0, 5), H=2.4, roof='thatch', wall='lime', lime=M.plaster.tinted(2.1, 2.0, 1.8), gable='framed', pitch=1.10, door=(2.5, 'wing'), shutter=(.62, .26, .24))
    g.wall('x', 5, 0, 4, 2, tint=(1.05, .98, .88))
    S.room('bedroom', (6, 1, 7, 3)), S.room('living_room', (1, 1, 4, 6), public=True)
    g.floor('planks', F, F, W - F, 4.72, (1.0, .80, .60)), g.floor('planks', F, 4.72, 5 - F, D - F, (1.0, .80, .60))
    g.inside(tint=(1.05, .98, .88))
    living(S, g, preview), chamber(S, g)
    g.light((1.9, 4.2, 100), (4.0, 3.4, 70), (7.1, 2.6, 100))
    g.front(windows=(('z', D, 4.0, .9, .9, .1), ('x', 5, 6.3, .9, .8, .1), ('z', 5, 7.2, 1.0, .8, .4), ('x', W, 2.4, 1.0, .8, .4)), door_wood=(.66, .30, .26))
    outside_(S, g)
    g.roofs(chimneys=((2.65, .55, 3.55, 1.4),), win=(.9, .8), side=(.9, .8))
    if preview:
        g.preview()
    sun()
    return S


run(make)
