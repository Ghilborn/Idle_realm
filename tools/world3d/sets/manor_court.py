"""The manor with the garden court: the great hall in the wing at the west end, the kitchen at the east end, between them on the sunny side a flagged court with the scholar's statue, clipped trees and benches. After the approved manor (hill_manor.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   S S . . s . h h . b # w k # o . d #     S stair  s sideboard  h hearth  b books   w wine  k casks   the kitchen: o stove  d dresser
  1   S . . . . . . . . . # . . # . . . #
  2   . . . . . c . c . . # . . # . . . #     c chairs
  3   e . . . . T T T T . D . . D . . t #     T dining table  e settle   t kitchen table
  4   e . . . . . c . c . # . . # . . t #
  5   p . . . . . . . . . # . c # b . . #     p clipped tree  c crates  b barrel
  6   # # # # # D # # # # # # # # # # # #
  7   c . a . . . . s . #                     c couch  a armchairs  s sideboard
  8   c . t . . . . . g #    the court        t low table  g globe
  9   . . a . . . . . . #
 10   u . . . . . . . c #                     u suit of armour  c couch
 11   . . . . . . . . . #
 12   p . . . . . . . p #
 13   # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 18, 14
HM = building('hill_manor', (("f.settle(S, (0, 4), (1, 2), 'E', fl, 1, off=(.25, -.3))", "f.settle(S, (0, 3), (1, 1), 'E', fl, 1, off=(.25, .1))"),))


def court(S):
    with part('base'):
        flags(10.05, 7.05, W - .05, D - .4, -.085, M.mortar.tinted(1.0, .92, .80), (.86, .68)), flat([(12.3, -.06, 12.2), (15.7, -.06, 12.2), (15.7, -.06, 8.8), (12.3, -.06, 8.8)], M.dirt.tinted(.7, .62, .5))
    with part('front_wall'):
        place('statue_scholar', 14.0, -.08, 10.5, 'S', scale=1.05)
        for x, z in ((12.6, 9.1), (15.4, 9.1), (12.6, 11.9), (15.4, 11.9)):
            o.foliage(x, .25, z, .34, 16, M.leaves.tinted(.62, .86, .46))
        for x, z in ((10.7, 7.7), (17.3, 7.7), (10.7, 13.0), (17.3, 13.0)):
            o.tub(x, z, -.08, 1.15)
        f.bench(S, (11, 7), (2, 1), plan=False), f.bench(S, (15, 7), (2, 1), plan=False)
    greens((W + .28, 1.6), (W + .28, 5.4), (.4, D + .3), (9.4, D + .3))


def upstairs(S, g):
    a, b, e = (1.04, .92, .80), (.90, .96, 1.0), (1.04, .88, .84)
    fl = g.attic(walls=(('x', 13, 0, 6, 3, a), ('z', 5, 0, 5, 3, b), ('z', 5, 5, 9, 7, e), ('x', 5, 5, 12, None, e), ('x', 9, 5, 7, None, e)), looks=(('z', 13.6, 18, a), ('x', 5.6, 14, b)), tint=(1.04, .98, .86))
    with k.moved(S, -4, 0):
        HM.up_master(S, fl), HM.up_second(S, fl)
    HM.up_third(S, fl), HM.up_gallery(S, fl)
    S.room('bedroom', (1, 6, 4, 12), floor=1), S.room('bedroom', (6, 6, 8, 12), floor=1), S.room('bedroom', (14, 1, 16, 5), floor=1)


def make(plan, preview):
    S = Set('manor_court', W, D, 2, seed=397, storey=2.8, height=9.2, types=['manor'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.6, 2.45, 9.6], [7.6, .8, 6.2]
    g = House(S, W, D, north=8.38, ZB=7, wing=(0, 10), H=2.8, roof='slate', tint=(.62, .72, .78), wall='stone', stone=M.sandstone.tinted(1.44, 1.42, 1.36), gable='framed', lime=M.plaster.tinted(2.1, 1.95, 1.65), pitch=1.12, door=(4.5, 'wing'), shutter=(.28, .40, .36))
    g.wall('x', 13, 0, 6, 3, tint=(1.04, .98, .86)), g.wall('x', 10, 0, 6, 3, look='panel', tint=(1.0, .84, .72)), g.wall('z', 6, 0, 9, 5, look='panel', tint=(1.0, .84, .72))
    g.stair()
    S.room('kitchen', (14, 1, 16, 5)), S.room('storeroom', (11, 1, 12, 5)), S.room('dining_room', (1, 1, 9, 5)), S.room('living_room', (1, 7, 8, 12), public=True)
    g.floor('planks', F, F, 13.46, 6.72, (.82, .60, .46)), g.floor('marble', F, 6.82, 10 - F, D - F, (.95, .88, .76)), g.floor('tiles', 13.72, F, W - F, 6.72, (1.0, .86, .72))
    g.inside(tint=(1.04, .98, .86), looks=(('x', 3.0, 14, 'panel', (1.0, .84, .72)), ('z', 3.0, 13.5, 'panel', (1.0, .84, .72))))
    with k.moved(S, -4, 0):
        HM.great_hall(S, g)
    HM.dining(S, g, preview), HM.kitchen(S, g, preview)
    g.light((2.4, 3.6, 90), (12.0, 3.4, 70), (2.4, 11.4, 90), (7.6, 11.4, 90), (15.4, 3.0, 150))
    g.front(windows=(('z', D, 1.6, 1.2, 1.1, .1), ('z', D, 7.9, 1.2, 1.1, .1), ('x', 10, 8.8, 1.2, 1.0, .1), ('x', 10, 11.4, 1.2, 1.0, .1), ('z', 7, 12.0, 1.2, 1.0, .1), ('z', 7, 15.8, 1.2, 1.0, .1), ('x', W, 2.1, 1.0, .9, .3), ('x', W, 4.9, 1.0, .9, .3)), door_wood=(.30, .42, .38), hood=False, door_w=1.3)
    HM.porch(S, g), court(S)
    g.roofs(chimneys=((6.4, .55, 7.6, 1.5),), win=(1.4, 1.2))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
