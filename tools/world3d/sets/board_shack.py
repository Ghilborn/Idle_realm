"""The shack: one room of old boards under a patched thatch, with a rusty stovepipe. A bed, a stove, a table with two stools, a chest and shelves; outside a wood pile, a tub and a small bed of cabbages.

The owner about the refused one: needs seating, a chest.

      0 1 2 3 4 5 6
  0   b b h h . s #      b bed  h stove  s shelf
  1   b b . . . . #
  2   . . . . . . #
  3   c . . o t . #      c chest  o t table and stools
  4   . . . . o . #      a straw mat in the middle
  5   k . . . . k #      k barrel, crate
  6   # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 7, 7
OLD = M.planks_old.tinted(.95, .84, .70)


def room(S, g):
    with part('in_furniture'):
        bed(S, (0, 0), (2, 2), 1.10, 1.32, tint=(.78, .50, .36), by=(.92, .82, .84))
        own(S, 'home_stove', 3.15, .90, 'S'), own(S, 'sn_shelf_ropes', 5.25 if S.north is None else 6.02, .78, wear=OLD, tag='shelf')
        f.chest(S, (0, 3), 'E', 0, 0, (.05, .1)), f.small_table(S, (4, 3), 'W', 0, 0, off=(.1, .1), out=.80), f.stool(S, (4, 4), 0, 0, (.15, .15))
        own(S, 'home_basket_roots', *((4.25, .72) if S.north is None else (6.2, 1.6)), scale=1.2, plan=False), f.barrel(S, (0, 5), at=(.75, 5.65)), own(S, 'fine_bucket', 5.75, 2.0, plan=False), f.crate(S, (5, 5), at=(5.75, 5.75), s=.6, turn=8)
    with part('in_props'):
        fa.mat(2.45, 4.0, 1.5, 1.9), S.north is None and hung('home_herb_rail', 'S', F, 4.45, -.1), hung('home_coat_hooks', 'E', F, 4.6)
        place('mug_full', 4.45, .78, 3.5), place('bread', 4.75, .78, 3.75), c.candle(S, 4.65, .78, 3.4, 30), c.lantern(S, 3.1, 1.95, 3.2, 300, 1.15, group='A', hang=.35), o.wall_lamp(S, 'x', F, 2.7, 1.85, 28)
        place('bottle_wicker', .75, .82, 5.6)


def outside_(S, g):
    with part('base'):
        flat([(W + .1, -.09, 5.9), (W + 1.7, -.09, 5.9), (W + 1.7, -.09, 2.9), (W + .1, -.09, 2.9)], M.dirt.tinted(.95, .82, .66))
    with part('front_wall'):
        for j in range(2):
            for i in range(4):                                                              # cabbages
                o.foliage(W + .55 + j * .75, .04, 3.3 + i * .68, .20, 12, M.leaves.tinted(.78, 1.05, .62))
        for i in range(9):                                                                 # split logs against the wall
            y, n = divmod(i, 4)
            beam((4.5 + n * .28 + .13 * (y % 2), .07 + y * .23, D + .10), (4.5 + n * .28 + .13 * (y % 2), .07 + y * .23, D + .72), .25, .25, M.logs.tinted(*[R.uniform(.8, 1.05)] * 3), sag=0)
        f.barrel(S, None, at=(.75, D + .42), h=-.08, plan=False), place('fine_tub', 6.35, -.08, D + .55, 20)
        for x, y, w, turn in ((3.55, 1.75, .9, 9), (5.6, .75, .8, -7)):                        # boards nailed over the holes
            beam((x - w / 2, y - .04 * (turn > 0), D + .10), (x + w / 2, y + .06 * (turn > 0), D + .10), .05, .20, M.planks_old.tinted(1.3, 1.1, .9), sag=0)
        c.lantern(S, 3.35, 1.62, D + .30, 60, 1.15, hang=.3)
    greens((W + .25, 1.2), (.1, D + .3), (W + .2, 6.6))


def make(plan, preview):
    S = Set('board_shack', W, D, 1, seed=149, storey=2.3, height=5.4, types=['shack'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [3.1, 1.9, 3.2], [3.4, .7, 3.4]
    g = House(S, W, D, north=4.5, H=2.3, roof='thatch', tint=M.thatch.tinted(.88, .74, .57), wall='board', wood=M.planks_old.tinted(1.05, .88, .72), gable='boards', pitch=.86, door=(2.5, 'wing'), shutter=(.60, .50, .40))
    S.room('living_room', (1, 1, 5, 5), public=True)
    g.floor('planks', F, F, W - F, D - F, (.86, .74, .62))
    g.inside(look='panel', tint=(.92, .80, .68))
    room(S, g)
    g.light((2.0, 3.6, 90), (5.0, 4.6, 70))
    g.front(windows=(('z', D, 4.6, 1.0, .8, .2), ('x', W, 2.0, .9, .8, .2), ('x', W, 4.7, .9, .8, .2)), door_wood=(.62, .50, .38), hood=False)
    outside_(S, g)
    g.roofs(chimneys=((2.85, .65, 3.45, 1.25),), win=None, side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
