"""The long shack: logs under thatch, broadside to the street. A living room with a stove and a table, the bed in a room of its own. After the approved shack (board_shack.py).

      0 1 2 3 4 5 6 7 8
  0   h h . s s # b b #     h stove  s shelf  b bed
  1   . . . . . # b b #
  2   k . . t . # . . #     k barrel  t table, two stools
  3   . . . . . . . . #
  4   c . . . . # . w #     c crates  w chest
  5   # # D # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 9, 6
OLD = M.planks_old.tinted(.95, .84, .70)


def rooms(S):
    with part('in_furniture'):
        own(S, 'home_stove', 1.05, .90, 'S'), own(S, 'sn_shelf_ropes', 4.55, .78, wear=OLD, tag='shelf'), f.barrel(S, (0, 2), at=(.75, 2.45)), own(S, 'fine_crates', .98, 4.45, 'E', scale=.72)
        f.small_table(S, (3, 2), 'W', 0, 0, off=(.2, .2), out=.80), f.stool(S, (4, 2), 0, 0, (.10, .35)), own(S, 'home_basket_roots', *((2.05, .72) if S.north is None else (3.7, .72)), plan=False)
        bed(S, (6, 0), (2, 2), 7.40, 1.32, tint=(.52, .54, .40), by=(.92, .82, .84)), f.chest(S, (7, 4), 'W', 0, 0, (.1, .1)), own(S, 'fine_bucket', 6.25, 2.55, plan=False)
    with part('in_props'):
        fa.mat(2.5, 4.1, 1.5, 1.2), fa.mat(6.9, 3.1, 1.3, 1.0), S.north is None and hung('home_herb_rail', 'S', F, 2.65, -.1), hung('home_coat_hooks', 'E', 5.72, 4.55 - 3.1)
        place('mug_full', 3.55, .78, 2.55), place('bread', 3.82, .78, 2.85), c.candle(S, 3.75, .78, 2.40, 30), place('bottle_wicker', .75, .82, 2.4), o.wall_lamp(S, 'x', F, 3.4, 1.85, 28), o.wall_lamp(S, 'z', F, 6.15, 1.85, 24)
        c.lantern(S, 2.6, 1.95, 2.6, 300, 1.15, group='A', hang=.35)


def make(plan, preview):
    S = Set('shack_long', W, D, 1, seed=251, storey=2.3, height=5.8, types=['shack'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [2.6, 1.9, 2.6], [4.3, .7, 2.9]
    g = House(S, W, D, north=2.5, H=2.3, roof='thatch', tint=M.thatch.tinted(.80, .66, .52), wall='log', gable='boards', pitch=.88, door=(2.5, 'main'), shutter=(.42, .46, .40))
    g.wall('x', 5, 0, 4, 3, look='panel', tint=(.92, .80, .68))
    S.room('living_room', (1, 1, 4, 4), public=True), S.room('bedroom', (6, 2, 7, 4))
    g.floor('planks', F, F, 5.46, D - F, (.86, .74, .62)), g.floor('planks', 5.72, F, W - F, D - F, (.86, .74, .62))
    g.inside(look='panel', tint=(.92, .80, .68))
    rooms(S)
    g.light((1.8, 3.4, 90), (7.0, 3.0, 90))
    g.front(windows=(('z', D, 4.4, .9, .8, .2), ('z', D, 7.1, .9, .8, .3), ('x', W, 2.6, .9, .8, .3)), door_wood=(.62, .50, .38), hood=False)
    with part('base'):
        h.cabbages(W + .55, 1.3, 2, 4)
    with part('front_wall'):
        h.split_logs(5.05, D, 7, 4), f.barrel(S, None, at=(.75, D + .42), h=-.08, plan=False), place('fine_tub', 1.5, -.08, D + .55, 20), c.lantern(S, 3.35, 1.62, D + .30, 60, 1.15, hang=.3)
    greens((W + .2, .6), (.1, D + .9), (W + .2, D - .2))
    g.roofs(chimneys=((.75, .65, 1.35, 1.25),), win=None, side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
