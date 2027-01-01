"""The trader's long store: one great roof along the street, striped awnings on either side of the door, his own room at the east end behind a wall. After the approved trader's yard (trader_yard.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   r r r . j g g . s . # d d k #     r carpets on a rack  j jars  g spices  s silk | the trader's room: desk, map, strongbox, couch
  1   . . . . j . . . . . . . . . #
  2   s . . . . . . . . . # . . t #     s jars on shelves
  3   . . . . . . . . . . # c . t #
  4   c . . . . . . . . . # # # # #     c crates
  5   . . . . b b . p p . . w w m #     b bales  p table of wares  w chests  m camel saddle
  6   u . . . b b . . . . . . . . #     u cushions under a blue carpet
  7   # # # # # # D # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 8
TY = building('trader_yard', (("bale(4.92, 0, 6.02,", "bale(4.02, 0, 6.02,"), ("bale(5.92, 0, 6.05,", "bale(5.02, 0, 6.05,"), ("bale(5.36, .60, 6.02,", "bale(4.46, .60, 6.02,"), ("S.piece('crate', (4, 5), (3, 1), 'N')", "S.piece('crate', (3, 5), (3, 1), 'N')"), ("'fine_chest_open', 11.20, 5.82", "'fine_chest_open', 10.95, 5.82"), ("'home_jewel_case', 12.62, 5.86", "'home_jewel_case', 12.30, 5.86")))


def make(plan, preview):
    S = Set('trader_long', W, D, 1, seed=557, storey=3.0, height=8.4, types=['trader_yard'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.35, 1.45, 2.35], [7.3, .8, 4.2]
    g = House(S, W, D, north=9.5, H=3.0, roof='tile', tint=(1.06, .84, .66), wall='lime', lime=M.plaster.tinted(1.95, 1.45, .86), gable='framed', pitch=.94, door=(6.5, 'main'), shutter=(.24, .42, .52))
    g.wall('x', 10, 0, 4, 1, look='panel', tint=(1.10, .84, .66)), g.wall('z', 4, 11, 14, None, tint=(1.14, .92, .68))
    S.room('office', (11, 1, 13, 3)), S.room('warehouse_floor', 'auto', public=True)
    tile = M.terracotta.tinted(1.02, .86, .74)
    with part('in_floor'):
        flags(F, F, 10.52, D - F, 0, tile, (.62, .62)), flags(10.52, 4.7, W - F, D - F, 0, tile, (.62, .62)), planks(10.72, F, W - F, 4.75, .015, M.oak.tinted(.70, .50, .36), .24)
    g.inside(tint=(1.14, .92, .68))
    TY.store(S), TY.lamps(S), TY.trader(S)
    with part('in_furniture'):
        own(S, 'fine_sacks', 2.3, 5.75, 'N', scale=.9), f.barrel(S, (0, 3), at=(.78, 3.72))
    g.light((2.6, 3.4, 170), (6.9, 4.4, 150), (12.4, 2.4, 140), (12.2, 6.2, 90))
    g.front(windows=(('z', D, 2.2, 1.4, 1.0, .1), ('z', D, 9.6, 1.4, 1.0, .1), ('z', D, 12.8, 1.2, .9, .1), ('x', W, 2.4, 1.0, .9, .3), ('x', W, 5.8, 1.0, .9, .3)), door_wood=(.34, .50, .58), door_w=1.2)
    TY.awning(1.0, 3.6, D + .02, D + 1.3, 2.72, 2.12, (.82, .26, .20)), TY.awning(8.3, 10.9, D + .02, D + 1.3, 2.72, 2.12, (.26, .42, .62))
    with part('front_wall'):
        for i, (x, t) in enumerate(((3.05, (.80, .28, .22)), (3.38, (.86, .62, .28)))):                  # carpets that lean on the wall
            TY.roll((x, -.06, D + .52), (x + .05, 1.45 - .12 * i, D + .16), .13, t)
        for x, z, s, t in ((8.8, .55, 1.0, (1.25, .92, .72)), (9.35, .75, .74, (.70, .86, .92)), (10.4, .5, .95, (1.05, .74, .52)), (4.6, .5, .9, (1.15, .92, .76))):
            TY.jar(x, D + z, s, t, -.08)
        f.crate(S, None, at=(1.6, D + .62), h=-.08, s=.74, turn=6, plan=False), TY.bale(12.6, -.08, D + .55, (.95, .6, .7), (.95, .80, .58), 4), f.barrel(S, None, at=(13.6, D + .5), h=-.08, plan=False)
    greens((W + .28, 1.4), (W + .28, 6.4), (.3, D + .3))
    g.roofs(dormers=((3.4, 'main', D - 1.0), (11.2, 'main', D - 1.0)), win=None, side=(1.1, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
