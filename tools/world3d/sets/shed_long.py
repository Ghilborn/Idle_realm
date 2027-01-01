"""The long shed: logs and thatch, broadside. The workbench and the tools in one half, garden things in the other. After the approved shed (tool_shed.py).

      0 1 2 3 4 5 6 7
  0   t t . b b . s #      t tool rack  b bench  s sacks
  1   . . . . . . . #
  2   r . . . . . . #      r barrel
  3   . . . . . c c #      c crates, the barrow
  4   # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 8, 5
OLD = M.planks_old.tinted(.95, .80, .62)


def room(S):
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 1.05, .78, wear=OLD, tag='tool_rack'), own(S, 'home_wood_table', 4.05, .78, 'S', scale=.95, tag='workbench'), own(S, 'fine_sacks', 6.75, .95, 'S', scale=.82), f.barrel(S, (0, 2), at=(.75, 2.45))
        f.crate(S, (6, 3), at=(6.95, 3.95), s=.72, turn=6), f.crate(S, None, at=(6.92, 3.92), h=.72, s=.5, turn=16, plan=False)
    with part('in_props'):
        hung('home_tool_wall', 'S', F, 4.05, .35), hammer(3.8, .84, .75, 25), hung('home_coat_hooks', 'E', F, 3.3), o.wall_lamp(S, 'x', F, 1.75, 1.85, 28), o.wall_lamp(S, 'z', F, 5.45, 1.85, 26)
        c.lantern(S, 3.6, 1.95, 2.4, 300, 1.15, group='A', hang=.35), fa.litter(3.4, 2.7, 1.6, 1.1, n=20), place('barrow', 5.35, 0, 3.05, 120, scale=.8)


def make(plan, preview):
    S = Set('shed_long', W, D, 1, seed=271, storey=2.3, height=5.2, types=['shed'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.6, 1.95, 2.4], [3.9, .7, 2.4]
    g = House(S, W, D, north=2.5, H=2.3, roof='thatch', tint=M.thatch.tinted(.90, .78, .60), wall='log', gable='boards', pitch=.90, door=(2.5, 'main'), shutter=(.44, .52, .40))
    S.room('shed_floor', (1, 1, 6, 3), public=True)
    g.floor('planks', F, F, W - F, D - F, (.86, .72, .58))
    g.inside(look='panel', tint=(.96, .82, .66))
    room(S)
    g.light((1.8, 3.2, 80), (5.8, 2.2, 80))
    g.front(windows=(('z', D, 5.6, 1.1, .8, .2), ('x', W, 2.4, 1.0, .8, .2)), door_wood=(.60, .44, .32), hood=False, door_w=1.2)
    with part('front_wall'):
        f.barrel(S, None, at=(.8, D + .42), h=-.08, plan=False), place('fine_bucket', 3.65, -.08, D + .55), h.split_logs(W, 1.2, 11, 4, 'x')
    greens((W + .25, 4.4), (4.4, D + .3), (.1, D + .9))
    g.roofs(win=None, side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
