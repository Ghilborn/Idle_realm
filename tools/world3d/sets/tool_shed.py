"""The shed: a small house of boards beside the hero's home. Tools on the wall, a workbench, crates and sacks.

      0 1 2 3 4 5
  0   t t . b b #      t tool rack  b bench
  1   . . . . . #
  2   r . . . . #      r ropes, a barrel
  3   . . . . c #      c crates
  4   s . . . c #      s sacks
  5   # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 6, 6
OLD = M.planks_old.tinted(.95, .80, .62)


def room(S, g):
    with part('in_furniture'):
        own(S, 'home_wood_table', 4.35, .78, 'S', scale=.95, tag='workbench'), own(S, 'sn_shelf_ropes', 1.05, .78, wear=OLD, tag='tool_rack'), f.barrel(S, (0, 2), at=(.75, 2.4)), own(S, 'fine_sacks', .92, 4.15, 'E', scale=.9)
        f.crate(S, (4, 3), at=(4.95, 3.5), s=.68, turn=6), f.crate(S, (4, 4), at=(4.9, 4.45), s=.75, turn=-7), f.crate(S, None, at=(4.92, 4.42), h=.76, s=.5, turn=16, plan=False)
    with part('in_props'):
        for x, tall in ((2.15, 1.55), (2.45, 1.7), (2.75, 1.5)) if S.north is None else ():                                 # a fork, a scythe's staff, a spade against the wall
            staff((x, .02, .95), (x + .03, tall, F + .06), .022)
        if S.north is None:
            obox((2.77, .16, .95), (.22, .30, .04), M.iron), obox((2.15, .14, .95), (.26, .05, .05), M.iron)
        for q in (-.10, 0, .10) if S.north is None else ():
            beam((2.15 + q, .0, .97), (2.15 + q, .16, .95), .025, .025, M.iron, sag=0)
        hung('home_tool_wall', 'S', F, 4.35, .35), hammer(4.1, .84, .75, 25), hung('home_coat_hooks', 'E', F, 3.2), o.wall_lamp(S, 'x', F, 1.75, 1.85, 28)
        c.lantern(S, 2.9, 1.95, 2.9, 300, 1.15, group='A', hang=.35), fa.litter(2.8, 3.2, 1.4, 1.1, n=20), place('barrow', 3.70, 0, 2.55, 120, scale=.8)


def make(plan, preview):
    S = Set('tool_shed', W, D, 1, seed=181, storey=2.3, height=5.0, types=['shed'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [2.9, 1.95, 2.9], [2.9, .7, 2.9]
    g = House(S, W, D, north=2.5, H=2.3, roof='shingle', tint=(.92, .80, .68), wall='board', wood=M.oak.tinted(.86, .66, .50), gable='boards', pitch=.84, door=(2.5, 'wing'), shutter=(.44, .52, .40))
    S.room('shed_floor', (1, 1, 4, 4), public=True)
    g.floor('planks', F, F, W - F, D - F, (.86, .72, .58))
    g.inside(look='panel', tint=(.96, .82, .66))
    room(S, g)
    g.light((1.6, 3.6, 80), (4.4, 2.2, 70))
    g.front(windows=(('x', W, 3.0, 1.1, .8, .2),), door_wood=(.60, .44, .32), hood=False, door_w=1.2)
    with part('front_wall'):
        f.barrel(S, None, at=(.8, D + .42), h=-.08, plan=False)
        for i in range(11):
            y, n = divmod(i, 4)
            beam((4.0 + n * .27 + .13 * (y % 2), .06 + y * .23, D + .10), (4.0 + n * .27 + .13 * (y % 2), .06 + y * .23, D + .70), .25, .25, M.logs.tinted(*[R.uniform(.8, 1.05)] * 3), sag=0)
        place('fine_bucket', 3.45, -.08, D + .55)
    greens((W + .25, 1.0), (W + .25, 4.6), (.1, D + .9))
    g.roofs(win=None, side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
