"""The long storehouse: fieldstone under brown shingles, broadside to the street, a double door in the middle, the clerk in a room of his own. After the approved storehouse (sack_store.py).

      0 1 2 3 4 5 6 7 8 9 0 1
  0   h h . j r j . . # d . #     h casks  j jars  r ropes   d the clerk's desk
  1   . . . . . . . . # . . #
  2   k . . . . . . b # . s #     k kegs   b barrels        s shelf
  3   k . . . . . . b . . . #
  4   s . . . . . . . # . . #     s sacks
  5   s c c . . . . w # . m #     c crates  w bales  m chest
  6   # # # # D # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 12, 7
OAK = M.oak.tinted(.84, .62, .46)
WH = building('warehouse_hoist')


def store(S):
    with part('in_furniture'):
        own(S, 'home_cask_rack', 1.15, .92, 'S', tag='barrel'), S.north is None and own(S, 'sn_shelf_jars', 3.0, .78, wear=OAK, tag='shelf'), own(S, 'sn_shelf_ropes', 4.25, .78, wear=OAK, tag='shelf'), own(S, 'sn_shelf_jars', 5.5, .78, wear=OAK, tag='shelf')
        own(S, 'home_barrel_grain', .78, 2.45, scale=1.1), own(S, 'home_barrel_flour', .78, 3.35, scale=1.1), own(S, 'fine_sacks', .95, 4.95, 'E', scale=1.05), own(S, 'fine_crates', 2.35, 5.95, 'N', scale=.92)
        for x, z, s in ((7.95, 1.05, 1.05), (7.35, .80, 1.0), (7.98, 1.85, .95)):
            f.barrel(S, (int(x), int(z)), at=(x, z), s=s, plan=z != 1.85)
        f.crate(S, (7, 5), at=(7.75, 5.9), s=.72, turn=8)
        own(S, 'home_desk', 9.75, .95, 'S', scale=.95), f.stool(S, (9, 1), 0, 0, (.2, .4)), own(S, 'home_hutch', 11.32, 2.6, 'W', tag='shelf'), f.chest(S, (10, 5), 'W', 0, 0, (.35, .0))
    with part('in_props'):
        WH.bale(6.65, 0, 6.05, (.80, .58, .70), (1.0, .88, .66), 5)
        place('books', 9.5, .80, .95, 10), c.candle(S, 10.05, .80, .95, 28), hung('home_key_board', 'E', 8.72, 5.0, tint=(1.4, 1.3, 1.2)), c.rug(10.1, 3.4, 1.7, 1.5, tint=(.62, .40, .30), edge=(.30, .24, .15))
        o.wall_lamp(S, 'x', F, 3.9, 2.0, 30), o.wall_lamp(S, 'z', F, 2.15, 2.1, 28), o.wall_lamp(S, 'z', F, 6.4, 2.1, 28), o.wall_lamp(S, 'x', 8.72, 2.2, 2.0, 28)
        c.lantern(S, 4.6, 2.1, 3.2, 320, 1.2, group='A', hang=.5), bring('out_rope_bundle', 6.6, 0, .95, 20, .8), fa.litter(3.6, 4.0, 1.8, 1.4, n=16)


def make(plan, preview):
    S = Set('store_long', W, D, 1, seed=263, storey=2.7, height=7.2, types=['storehouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.6, 2.1, 3.2], [5.8, .8, 3.3]
    g = House(S, W, D, north=2.5, H=2.7, roof='shingle', tint=(.98, .84, .70), wall='stone', gable='boards', pitch=.98, door=(4.5, 'main'), shutter=(.36, .42, .46))
    g.wall('x', 8, 0, 5, 3, look='stone', tint=(1.30, 1.18, 1.0))
    S.room('storeroom', (1, 1, 7, 5), public=True), S.room('office', (9, 1, 10, 5))
    g.floor('flags', F, F, 8.46, D - F, (.84, .76, .66)), g.floor('planks', 8.72, F, W - F, D - F, (.82, .64, .50))
    g.inside(look='stone', tint=(1.30, 1.18, 1.0), looks=(('z', 8.6, W, 'plaster', (1.05, .95, .80)),))
    store(S)
    g.light((2.4, 3.4, 120), (6.6, 3.0, 110), (10.2, 3.6, 110))
    g.front(windows=(('z', D, 1.8, 1.1, .8, .2), ('z', D, 6.9, 1.0, .8, .2), ('z', D, 10.2, 1.0, .9, .2), ('x', W, 3.4, 1.1, .9, .2)), door_wood=(.50, .36, .26), hood=False, door_w=1.5)
    with part('front_wall'):
        f.crate(S, None, at=(6.0, D + .55), h=-.08, s=.78, turn=5, plan=False), f.crate(S, None, at=(5.98, D + .52), h=.70, s=.55, turn=-14, plan=False), f.barrel(S, None, at=(8.45, D + .45), h=-.08, plan=False), f.barrel(S, None, at=(9.1, D + .42), h=-.08, s=.9, plan=False), place('barrow', 2.2, -.08, D + .95, 80, scale=1.0), c.lantern(S, 5.75, 1.7, D + .30, 60, 1.15, hang=.3)
    greens((W + .28, 1.4), (W + .28, 5.4), (.2, D + .3))
    g.roofs(dormers=((4.5, 'main', D - .9),), win=None, side=(1.0, .9))
    if preview:
        g.preview()
    sun()
    return S


run(make)
