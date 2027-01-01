"""The storehouse with a loading bay: dark boards under slates, the double door in a wing in the middle, a hoist over it. After the approved storehouse (sack_store.py).

      0 1 2 3 4 5 6 7 8 9 0 1
  0   h h . j . r . j . b b #     h casks  j jars  r ropes  b barrels
  1   . . . . . . . . . . b #
  2   k . . . . . . . . . . #     k kegs
  3   k . . . . . . . . . c #     c crates
  4   s . . . . . . . . . c #     s sacks
  5   # # # . . . . . . # # #
  6         w . . . . d           w bales   d the clerk's desk
  7         w . . . . o
  8         # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hammer, hung, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA, XB = 12, 9, 6, 3, 9
OAK = M.oak.tinted(.84, .62, .46)
WH = building('warehouse_hoist')


def store(S):
    with part('in_furniture'):
        own(S, 'home_cask_rack', 1.15, .92, 'S', tag='barrel'), own(S, 'sn_shelf_jars', 3.35, .78, wear=OAK, tag='shelf'), S.north is None and own(S, 'sn_shelf_ropes', 5.5, .78, wear=OAK, tag='shelf'), own(S, 'sn_shelf_jars', 7.6, .78, wear=OAK, tag='shelf')
        for x, z, s in ((9.65, .85, 1.05), (10.4, .80, 1.0), (11.1, 1.0, .95), (10.9, 1.75, .9)):
            f.barrel(S, (int(x), int(z)), at=(x, z), s=s, plan=x != 11.1)
        own(S, 'home_barrel_grain', .78, 2.45, scale=1.1), own(S, 'home_barrel_flour', .78, 3.35, scale=1.1), own(S, 'fine_sacks', .95, 4.65, 'E', scale=1.05), own(S, 'fine_crates', 10.9, 4.35, 'W', scale=.95)
        own(S, 'home_desk', 8.15, 6.65, 'W', scale=.92), f.stool(S, (7, 7), 0, 0, (.35, .30)), f.chest(S, (10, 2), 'W', 0, 0, (.1, .35)), S.piece('crate', (3, 6), (1, 2), 'E')
    with part('in_props'):
        WH.bale(3.95, 0, 6.45, (.80, .58, .70), (1.0, .88, .66), 92), WH.bale(3.98, 0, 7.45, (.62, .66, .80), (1.0, .88, .66), 88), WH.bale(3.92, .60, 6.95, (.86, .70, .46), (1.0, .88, .66), 95)
        place('books', 8.15, .80, 6.4, 80), c.candle(S, 8.15, .80, 6.95, 28), o.wall_lamp(S, 'x', F, 3.1, 2.0, 30), o.wall_lamp(S, 'z', F, 2.35, 2.1, 28), o.wall_lamp(S, 'z', F, 6.55, 2.1, 28), o.wall_lamp(S, 'x', XA + F, 7.0, 2.1, 28)
        c.lantern(S, 5.5, 2.1, 3.4, 320, 1.2, group='A', hang=.5), bring('out_rope_bundle', 8.6, 0, .95, 20, .8), fa.litter(5.4, 4.6, 1.8, 1.4, n=16)


def make(plan, preview):
    S = Set('store_tee', W, D, 1, seed=269, storey=2.7, height=7.4, types=['storehouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [5.5, 2.1, 3.4], [5.8, .8, 3.9]
    g = House(S, W, D, north=5.5, ZB=ZB, wing=(XA, XB), H=2.7, roof='slate', tint=(.80, .82, .88), wall='board', wood=M.oak.tinted(.66, .50, .40), gable='boards', pitch=1.0, door=(5.5, 'wing'), shutter=(.50, .34, .28))
    S.room('storeroom', (1, 1, 10, 7), public=True)
    g.floor('flags', F, F, W - F, ZB - F, (.84, .76, .66)), g.floor('flags', XA + F, ZB - F, XB - F, D - F, (.84, .76, .66))
    g.inside(look='stone', tint=(1.30, 1.18, 1.0))
    store(S)
    g.light((2.4, 3.2, 110), (9.4, 3.2, 120), (6.0, 6.8, 110))
    g.front(windows=(('z', ZB, 1.6, 1.0, .8, .2), ('z', ZB, 10.5, 1.0, .8, .2), ('x', W, 3.0, 1.2, .8, .2), ('x', XB, 7.5, .9, .8, .2)), door_wood=(.50, .36, .26), hood=False, door_w=1.5)
    with part('base'):
        flat([(XB + .05, -.085, D - .3), (W - .05, -.085, D - .3), (W - .05, -.085, ZB + .05), (XB + .05, -.085, ZB + .05)], M.dirt.tinted(1.05, .92, .76))
    with part('front_wall'):
        f.crate(S, None, at=(9.65, ZB + .65), h=-.08, s=.78, turn=5, plan=False), f.crate(S, None, at=(9.62, ZB + .68), h=.70, s=.55, turn=-14, plan=False), f.barrel(S, None, at=(11.3, ZB + .5), h=-.08, plan=False), place('barrow', 10.9, -.08, 7.6, 150, scale=1.0)
        f.barrel(S, None, at=(.7, ZB + .45), h=-.08, plan=False), h.split_logs(1.4, ZB, 7, 4)
    with part('up_front'):
        dark = OAK.tinted(.8, .8, .8)
        beam((5.5, 4.05, D - .2), (5.5, 4.05, D + 1.15), .20, .22, dark, sag=0), beam((5.5, 3.45, D + .02), (5.5, 3.95, D + .75), .11, .12, dark, sag=0)
        tube([(5.5, 3.95, D + .95), (5.5, 3.05, D + .95)], .02, M.rope, 5), obox((5.5, 2.98, D + .95), (.10, .16, .06), M.iron)
    greens((W + .28, 1.4), (W + .28, 4.4), (3.2, D + .3))
    g.roofs(win=(.9, .7), side=None)
    if preview:
        g.preview()
    sun()
    return S


run(make)
