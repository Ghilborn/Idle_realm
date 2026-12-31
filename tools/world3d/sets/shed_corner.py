"""The corner shed: boards under shingles, the door in a small wing, the wood dry in the angle. After the approved shed (tool_shed.py).

      0 1 2 3 4 5 6 7
  0   s s . t t . b #      s sacks  t tool rack  b barrel
  1   . . . . . . . #
  2   w w . . . . . #      w workbench under the west wall
  3   # # # . . . . #
  4         . . . c #      c crates
  5         . . . c #
  6         # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 8, 7, 4, 3
OLD = M.planks_old.tinted(.95, .80, .62)


def room(S):
    with part('in_furniture'):
        own(S, 'home_wood_table', .82, 1.95, 'E', scale=.92, tag='workbench'), own(S, 'fine_sacks', 2.35, .85, 'S', scale=.80), own(S, 'sn_shelf_ropes', 4.05, .78, wear=OLD, tag='tool_rack') if S.north is None else own(S, 'sn_shelf_ropes', 3.75, .78, wear=OLD, tag='tool_rack'), f.barrel(S, (6, 0), at=(6.95, .80))
        f.crate(S, (6, 4), at=(6.95, 4.55), s=.68, turn=6), f.crate(S, (6, 5), at=(6.9, 5.45), s=.75, turn=-7), f.crate(S, None, at=(6.92, 5.42), h=.76, s=.5, turn=16, plan=False)
    with part('in_props'):
        hung('home_tool_wall', 'E', F, 1.95, .35), hammer(.85, .84, 1.7, 25), hung('home_coat_hooks', 'E', XA + F, 5.0), o.wall_lamp(S, 'z', F, 5.95, 1.85, 28), o.wall_lamp(S, 'x', XA + F, 6.1, 1.85, 24)
        c.lantern(S, 4.3, 1.95, 2.6, 300, 1.15, group='A', hang=.35), fa.litter(4.6, 3.8, 1.4, 1.1, n=20), place('barrow', 4.35, 0, 4.75, 40, scale=.8)


def make(plan, preview):
    S = Set('shed_corner', W, D, 1, seed=277, storey=2.3, height=5.0, types=['shed'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.3, 1.95, 2.6], [4.0, .7, 3.2]
    g = House(S, W, D, north=5.35, ZB=ZB, wing=(XA, W), H=2.3, roof='shingle', tint=(.86, .84, .82), wall='board', wood=M.oak.tinted(.70, .54, .44), gable='boards', pitch=.90, door=(5.5, 'wing'), shutter=(.44, .52, .40))
    S.room('shed_floor', (1, 1, 6, 5), public=True)
    g.floor('planks', F, F, W - F, ZB - F, (.86, .72, .58)), g.floor('planks', XA + F, ZB - F, W - F, D - F, (.86, .72, .58))
    g.inside(look='panel', tint=(.96, .82, .66))
    room(S)
    g.light((1.9, 2.4, 80), (5.6, 4.6, 80))
    g.front(windows=(('x', W, 2.2, 1.0, .8, .2), ('x', W, 4.9, 1.0, .8, .2)), door_wood=(.60, .44, .32), hood=False, door_w=1.2)
    with part('front_wall'):
        h.split_logs(.5, ZB, 14, 6), f.barrel(S, None, at=(3.75, D + .42), h=-.08, plan=False), place('fine_bucket', 6.85, -.08, D + .55)
    greens((W + .25, 1.0), (W + .25, 6.2), (2.6, ZB + .4))
    g.roofs(win=(.8, .7), side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
