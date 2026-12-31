"""The corner shack: old boards under grey shingles. The room with the stove turns the corner, the bed stands in a room of its own, a cabbage patch in the angle. After the approved shack (board_shack.py).

      0 1 2 3 4 5 6 7 8
  0   b b . # h h . s #     b bed  h stove  s shelf
  1   b b . # . . . . #
  2   . . . . . . . . #
  3   c . . # . . . . #     c chest
  4   # # # # . . . t #     t table, two stools
  5   cabbages. . . t #
  6           k . . . #     k barrel, crate
  7           # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 9, 8, 5, 4
OLD = M.planks_old.tinted(.95, .84, .70)


def rooms(S):
    with part('in_furniture'):
        bed(S, (0, 0), (2, 2), 1.10, 1.32, tint=(.70, .36, .30), by=(.92, .82, .84)), f.chest(S, (0, 3), 'E', 0, 0, (.05, .1)), own(S, 'fine_bucket', 2.55, .75, plan=False)
        own(S, 'home_stove', 4.95, .90, 'S'), own(S, 'sn_shelf_ropes', 7.75, .78, wear=OLD, tag='shelf'), f.barrel(S, (4, 6), at=(4.85, 6.55))
        f.small_table(S, (7, 4), 'W', 0, 0, off=(.0, .3), out=.80), f.stool(S, (7, 5), 0, 0, (.05, .35)), f.crate(S, (7, 6), at=(8.05, 7.05), s=.6, turn=8), own(S, 'home_basket_roots', *((6.0, .72) if S.north is None else (7.7, 2.1)), plan=False)
    with part('in_props'):
        fa.mat(6.4, 5.0, 1.5, 1.9), fa.mat(1.7, 3.1, 1.3, 1.0), hung('home_coat_hooks', 'E', XA + F, 6.0), S.north is None and hung('home_herb_rail', 'S', F, 6.35, -.1)
        place('mug_full', 7.35, .78, 4.65), place('bread', 7.62, .78, 4.95), c.candle(S, 7.5, .78, 4.5, 30), c.lantern(S, 6.2, 1.95, 3.0, 320, 1.15, group='A', hang=.35), o.wall_lamp(S, 'x', F, 2.7, 1.85, 28)


def make(plan, preview):
    S = Set('shack_corner', W, D, 1, seed=257, storey=2.3, height=5.4, types=['shack'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.2, 1.9, 3.0], [4.6, .7, 3.6]
    g = House(S, W, D, north=6.5, ZB=ZB, wing=(XA, W), H=2.3, roof='shingle', tint=(.80, .78, .76), wall='board', wood=M.planks_old.tinted(1.10, .96, .82), gable='boards', pitch=.90, door=(6.5, 'wing'), shutter=(.40, .52, .58))
    g.wall('x', XA, 0, 4, 2, look='panel', tint=(.92, .80, .68), flush=True)
    S.room('bedroom', (1, 1, 3, 3)), S.room('living_room', (5, 1, 7, 6), public=True)
    g.floor('planks', F, F, XA + .04, ZB - F, (.86, .74, .62)), g.floor('planks', XA + F, F, W - F, ZB - F, (.86, .74, .62)), g.floor('planks', XA + F, ZB - F, W - F, D - F, (.86, .74, .62))
    g.inside(look='panel', tint=(.92, .80, .68))
    rooms(S)
    g.light((1.8, 2.8, 90), (6.4, 5.2, 100))
    g.front(windows=(('z', ZB, 1.9, .9, .8, .3), ('x', W, 2.4, .9, .8, .2), ('x', W, 5.6, .9, .8, .2)), door_wood=(.62, .50, .38), hood=False)
    with part('base'):
        h.cabbages(1.1, ZB + .75, 4, 3)
    with part('front_wall'):
        h.split_logs(W, 3.2, 7, 4, 'x'), f.barrel(S, None, at=(8.35, D + .42), h=-.08, plan=False), c.lantern(S, 7.35, 1.62, D + .30, 60, 1.15, hang=.3)
        for x, y, w, turn in ((4.75, 1.65, .8, 9), (8.25, 1.55, .8, -7)):                        # boards nailed over the holes
            beam((x - w / 2, y, D + .10), (x + w / 2, y + .06 * (turn > 0), D + .10), .05, .20, M.planks_old.tinted(1.3, 1.1, .9), sag=0)
    greens((W + .25, 1.0), (.1, ZB + .3), (4.4, D + .3))
    g.roofs(chimneys=((4.65, .65, 5.25, 1.25),), win=(.85, .8), side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
