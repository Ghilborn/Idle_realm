"""The trader's yard with the way in on the other side: the caravan drives in through a wing at the east end, the yard with the wagon and the awnings lies west of it. After the approved trader's yard (trader_yard.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   r r r . j g g . s . # d d k #     r carpets on a rack  j jars  g spices  s silk | the trader's room: desk, map, strongbox, couch
  1   . . . . j . . . . . . . . . #
  2   s . . . . . . . . . # . . t #     s jars on shelves
  3   . . . . . . . . . . # c . t #
  4   c . . . . . . . . . # # # # #     c crates
  5   . . . . b b . p p . . w w m #     b bales  p table of wares  w chests  m camel saddle
  6   u # # # # # # # # # . . . . #     u cushions under a blue carpet
  7                       # t . . j     t trough  j jars
  8    the yard:          # . . . .
  9    wagon, awnings,    # s . . b     s sacks  b bench
 10    cushions and tea   # b . . b     b barrels
 11                       # p . . g     p parcels  g feed
 12                       # # D D #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA, DX = 15, 13, 7, 10, 12.5
TY = building('trader_yard', (("'fine_chest_open', 11.20, 5.82, 'N'", "'fine_chest_open', 12.55, 5.28, 'S'"), ("'home_wear_coat_table', 8.35, 5.72, 'N'", "'home_wear_coat_table', 8.55, 3.75, 'N'"), ("own(S, 'home_jewel_case', 12.62, 5.86, 'N', scale=.90)", "own(S, 'home_jewel_case', 2.70, 5.75, 'N', scale=.90)"), ("bring('home_saddle', 13.92, 0, 5.62", "bring('home_saddle', 14.02, 0, 5.40"),
                              ("((2.6, 3.4, 170), (6.9, 4.0, 150), (12.4, 2.4, 140), (2.5, 9.6, 165), (12.2, 5.7, 70))", "()")))


def make(plan, preview):
    S = Set('trader_corner', W, D, 1, seed=563, storey=3.0, height=8.4, types=['trader_yard'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.35, 1.45, 2.35], [7.6, .8, 6.0]
    g = House(S, W, D, north=9.5, ZB=ZB, wing=(XA, W), H=3.0, roof='slate', tint=(1.0, .78, .62), wall='stone', stone=M.sandstone.tinted(1.40, 1.16, .84), gable='framed', lime=M.plaster.tinted(1.95, 1.50, .95), pitch=.96, wpitch=1.04, door=(DX, 'wing'), shutter=(.24, .42, .52))
    g.wall('x', 10, 0, 4, 1, look='panel', tint=(1.10, .84, .66)), g.wall('z', 4, 11, 14, None, tint=(1.14, .92, .68))
    S.room('office', (11, 1, 13, 3)), S.room('warehouse_floor', 'auto', public=True)
    tile = M.terracotta.tinted(1.02, .86, .74)
    with part('in_floor'):
        flags(F, F, 10.52, ZB - F, 0, tile, (.62, .62)), flags(10.52, 4.7, W - F, ZB - F, 0, tile, (.62, .62)), flags(XA + F, ZB - F, W - F, D, 0, M.mortar.tinted(.80, .68, .54), (.70, .56)), planks(10.72, F, W - F, 4.75, .015, M.oak.tinted(.70, .50, .36), .24)
    g.inside(tint=(1.14, .92, .68))
    TY.store(S), TY.lamps(S), TY.trader(S)
    with k.moved(S, 10, 0):
        TY.wing(S)
    g.light((2.6, 3.4, 170), (6.9, 4.0, 150), (12.4, 2.4, 140), (12.5, 9.6, 165), (12.2, 6.2, 80))
    g.front(windows=(('z', ZB, 1.6, 1.1, .9, .2), ('z', ZB, 5.0, 1.2, .9, .2), ('x', W, 3.0, 1.1, .9, .2), ('x', W, 6.2, 1.0, .9, .2), ('x', W, 10.0, 1.1, .8, .2)), door_wood=(.40, .52, .56), hood=False, door_w=3.0)
    with part('base'):
        flags(.1, ZB + .05, XA - .05, D - .25, -.085, M.mortar.tinted(.80, .68, .54), (.86, .70))
        for a, b in ((.1, 3.0), (6.2, XA - .1)):                                              # a low wall with an open gateway
            stone_block(a, -.1, D - .38, b, .62, D - .06, M.sandstone.tinted(1.2, 1.0, .74), (.46, .25), .04)
        for x in (3.0, 6.2):
            stone_block(x - .24, -.1, D - .46, x + .24, 1.10, D + .02, M.sandstone.tinted(1.3, 1.08, .8), (.4, .25), .03), o.tub(x, D - .22, 1.10, .62)
    TY.awning(.6, 3.2, ZB + .02, ZB + 1.75, 2.72, 2.12, (.82, .26, .20)), TY.awning(6.4, 9.0, ZB + .02, ZB + 1.75, 2.72, 2.12, (.26, .42, .62))
    with part('front_wall'):
        place('wagon_full', 5.1, -.08, 10.75, 4, scale=1.45)                         # (the game's horse fits between the shafts)
        for i, (x, t) in enumerate(((1.0, (.80, .28, .22)), (1.38, (.86, .62, .28)), (1.76, (.30, .42, .66)))):
            TY.roll((x, -.06, ZB + .52), (x + .05, 1.45 - .12 * i, ZB + .16), .13, t)
        for x, z, s, t in ((2.42, 7.52, 1.0, (1.25, .92, .72)), (2.92, 7.85, .74, (.70, .86, .92)), (9.2, 7.55, .95, (1.05, .74, .52))):
            TY.jar(x, z, s, t, -.08)
        x, z = 7.7, 8.0                                                               # tea on a low table, cushions round it
        lathe([(.34, 0), (.36, .05), (.10, .08), (.09, .26), (.46, .30), (.46, .34), (0, .34)], (x, -.08, z), M.brass.tinted(.9, .78, .55), 12), lathe([(.05, 0), (.10, .05), (.09, .14), (.03, .19), (0, .22)], (x - .08, .26, z), M.copper, 8)
        for dx, dz, t in ((-.75, .15, (.82, .26, .20)), (.1, .82, (.92, .70, .30)), (.80, .22, (.30, .42, .62))):
            obox((x + dx, .0, z + dz), (.52, .17, .52), M.cloth.tinted(*t), R.uniform(0, 40), taper=.86)
    greens((W + .28, 1.4), (W + .28, 11.4), (.3, D + .3))
    g.roofs(dormers=((4.6, 'main', ZB - 1.0),), win=(1.1, 1.0), side=(1.1, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
