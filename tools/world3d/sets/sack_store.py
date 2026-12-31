"""The storehouse: a stone foot, broad boards and a hoist beam over the double door. Shelves, barrels, crates and sacks along the walls, the middle free for a cart.

      0 1 2 3 4 5 6 7 8 9
  0   h h . j . r . b b #      h grain  j jars  r ropes  b barrels
  1   . . . . . . . . . #
  2   k . . . . . . . b #      k kegs
  3   k . . . . . . . . #
  4   . . . . . . . c c #      c crates
  5   s . . . . # # # # #      s sacks
  6   s . . . . #
  7   . . . . . #              a chest, the clerk's desk
  8   # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, greens, hung  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 10, 9
OAK = M.oak.tinted(.84, .62, .46)
WH = building('warehouse_hoist')


def store(S, g):
    with part('in_furniture'):
        own(S, 'home_cask_rack', 1.15, .92, 'S', tag='barrel'), S.north is None and own(S, 'sn_shelf_jars', 3.05, .78, wear=OAK, tag='shelf'), own(S, 'sn_shelf_ropes', 4.35 if S.north is None else 4.62, .78, wear=OAK, tag='shelf'), own(S, 'sn_shelf_jars', 5.65, .78, wear=OAK, tag='shelf')
        for x, z, s in ((7.55, .85, 1.05), (8.3, .80, 1.0), (8.95, 1.0, .95), (8.0, 1.5, .9)):
            f.barrel(S, (int(x), int(z)), at=(x, z), s=s, plan=x != 8.95)
        own(S, 'fine_crates', 8.4, 4.55, 'W', scale=.95), own(S, 'fine_sacks', .95, 5.45, 'E', scale=1.05), own(S, 'home_barrel_grain', .78, 2.65, scale=1.1), own(S, 'home_barrel_flour', .78, 3.55, scale=1.1)
        f.crate(S, (6, 4), at=(6.75, 4.75), s=.72, turn=8), f.chest(S, (0, 7), 'E', 0, 0, (.05, -.1)), own(S, 'home_desk', 4.35, 6.35, 'W', scale=.95), f.stool(S, (3, 6), 0, 0, (-.05, -.1))
    with part('in_props'):
        WH.bale(4.2, 0, 7.5, (.80, .58, .70), (1.0, .88, .66), 5)
        place('books', 4.35, .80, 6.15, 80), c.candle(S, 4.35, .80, 6.65, 28), hung('home_key_board', 'E', F, 7.0, tint=(1.4, 1.3, 1.2)), o.wall_lamp(S, 'x', F, 4.55, 2.0, 30), o.wall_lamp(S, 'z', F, 3.7, 2.1, 28), o.wall_lamp(S, 'z', F, 6.6, 2.1, 28)
        c.lantern(S, 4.6, 2.1, 3.2, 320, 1.2, group='A', hang=.5), bring('out_rope_bundle', 6.3, 0, 1.15, 20, .8), fa.litter(3.4, 4.4, 1.8, 1.4, n=16)


def outside_(S, g):
    with part('base'):
        flat([(5.05, -.085, D - .3), (W - .05, -.085, D - .3), (W - .05, -.085, 6.05), (5.05, -.085, 6.05)], M.dirt.tinted(1.05, .92, .76))
    with part('front_wall'):
        f.crate(S, None, at=(5.75, 6.75), h=-.08, s=.78, turn=5, plan=False), f.crate(S, None, at=(5.72, 6.78), h=.70, s=.55, turn=-14, plan=False), f.barrel(S, None, at=(6.7, 6.6), h=-.08, plan=False), place('barrow', 8.1, -.08, 7.3, 150, scale=1.0)
    with part('up_front'):
        beam((2.5, 3.95, D - .2), (2.5, 3.95, D + 1.15), .20, .22, OAK.tinted(.8, .8, .8), sag=0), beam((2.5, 3.35, D + .02), (2.5, 3.85, D + .75), .11, .12, OAK.tinted(.8, .8, .8), sag=0)
        tube([(2.5, 3.85, D + .95), (2.5, 2.95, D + .95)], .02, M.rope, 5), obox((2.5, 2.88, D + .95), (.10, .16, .06), M.iron)
    greens((W + .28, 1.4), (W + .28, 4.4), (.2, D + .3))


def make(plan, preview):
    S = Set('sack_store', W, D, 1, seed=191, storey=2.7, height=7.4, types=['storehouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [4.6, 2.1, 3.2], [4.8, .8, 3.9]
    g = House(S, W, D, north=3.5, ZB=6, wing=(0, 6), H=2.7, roof='shingle', tint=(.72, .70, .72), wall='board', wood=M.oak.tinted(.92, .62, .44), gable='boards', pitch=1.0, door=(2.5, 'wing'), shutter=(.36, .42, .46))
    S.room('storeroom', (1, 1, 8, 7), public=True)
    g.floor('flags', F, F, W - F, 5.72, (.84, .76, .66)), g.floor('flags', F, 5.72, 6 - F, D - F, (.84, .76, .66))
    g.inside(look='stone', tint=(1.30, 1.18, 1.0))
    store(S, g)
    g.light((2.4, 2.4, 100), (7.4, 3.0, 120), (2.6, 6.8, 110))
    g.front(windows=(('z', 6, 8.0, 1.2, .8, .2), ('x', W, 3.0, 1.2, .8, .2), ('x', 6, 7.5, .9, .8, .2)), door_wood=(.50, .36, .26), hood=False, door_w=1.5)
    outside_(S, g)
    g.roofs(win=(1.0, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
