"""The corner manor: the great hall in a broad wing at the east end, dining room with the stair, storeroom and kitchen along the back, a flagged court with the scholar's statue by the street. After the approved manor (hill_manor.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   S S . . s . h h . b # w k # o . d #     S stair  s sideboard  h hearth  b books   w wine  k casks   the kitchen: o stove  d dresser
  1   S . . . . . . . . . # . . # . . . #
  2   . . . . . c . c . . # . . # . . . #     c chairs
  3   e . . . . T T T T . D . . D . . t #     T dining table  e settle   t kitchen table
  4   e . . . . . c . c . # . . # . . t #
  5   p . . . . . . . . . # . c # b . . #     p clipped tree  c crates  b barrel
  6   # # # # # # # # # D # # # # # # # #
  7   the court   # c . . . . . s . . . #     c couch   s sideboard
  8               # c t . . . . . . . g #     t low table  g globe
  9               # . a . . . . . . . . #     a armchair
 10               # u . . . . . . . . c #     u suit of armour  c couch
 11               # . . . . . . . . . . #
 12               # p . . . . . . . . p #
 13               # # # # # D # # # # # #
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
HM = building('hill_manor', (("own(S, 'home_armchair', 6.6, 6.98, 'S', tint=(1.1, .72, .70)), ", ""), ("own(S, 'home_sideboard', 11.6, 7.24", "own(S, 'home_sideboard', 12.6, 7.24"), ("own(S, 'home_globe', 12.85, 8.6)", "own(S, 'home_globe', 13.85, 8.6)"),
                             ("own(S, 'home_potted_tree', 12.95, 12.6, scale=1.15), couch(S, 12.95, 10.55", "own(S, 'home_potted_tree', 13.95, 12.6, scale=1.15), couch(S, 13.95, 10.55"), ("place('portrait_man', 11.6, 1.6, 6.78, 'S'), place('flowers', 11.1", "place('portrait_man', 12.6, 1.6, 6.78, 'S'), place('flowers', 12.1")))


def court(S):
    with part('base'):
        flags(.4, 7.5, 6.95, D - .3, -.085, M.mortar.tinted(1.0, .92, .80), (.86, .68)), flags(3.2, D - .4, 5.0, D + .6, -.09, M.mortar.tinted(1.0, .92, .80), (.86, .68))
    with part('front_wall'):
        place('statue_scholar', 3.4, -.08, 11.2, 'S', scale=.98)
        for x, z in ((.8, 7.9), (.8, D - .8), (6.4, D - .7)):
            o.tub(x, z, -.08, 1.15)
        f.bench(S, (2, 7), (2, 1), plan=False)
    greens((W + .28, 1.6), (W + .28, 9.4), (8.2, D + .3), (17.2, D + .3))


def upstairs(S, g):
    a, b, e = (1.04, .92, .80), (.90, .96, 1.0), (1.04, .88, .84)
    fl = g.attic(walls=(('x', 13, 0, 5, 3, a), ('z', 5, 7, 11, 10, b), ('z', 5, 11, 17, 12, e), ('x', 11, 5, 12, None, e)), looks=(('z', 13.6, 18, a), ('w', 5.6, 14, b)), tint=(1.04, .98, .86))
    with k.moved(S, 3, 0):
        HM.up_master(S, fl)
    with k.moved(S, 4, 0):
        HM.up_second(S, fl)
    HM.up_third(S, fl, 1), HM.up_gallery(S, fl)
    S.room('bedroom', (8, 6, 10, 12), floor=1), S.room('bedroom', (12, 6, 16, 12), floor=1), S.room('bedroom', (14, 1, 16, 4), floor=1)


def make(plan, preview):
    S = Set('manor_corner', W, D, 2, seed=389, storey=2.8, height=9.2, types=['manor'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [11.6, 2.45, 9.6], [9.6, .8, 6.6]
    g = House(S, W, D, north=8.38, ZB=7, wing=(7, 18), H=2.8, roof='tile', tint=(.92, .70, .62), wall='stone', stone=M.sandstone.tinted(1.12, 1.10, 1.08), gable='stone', pitch=1.12, wpitch=.96, door=(12.5, 'wing'), shutter=(.44, .26, .28))
    g.wall('x', 13, 0, 6, 3, tint=(1.04, .98, .86)), g.wall('x', 10, 0, 6, 3, look='panel', tint=(1.0, .84, .72)), g.wall('z', 6, 7, 17, 9, look='panel', tint=(1.0, .84, .72))
    g.stair()
    S.room('kitchen', (14, 1, 16, 5)), S.room('storeroom', (11, 1, 12, 5)), S.room('dining_room', (1, 1, 9, 5)), S.room('living_room', (8, 7, 16, 12), public=True)
    g.floor('planks', F, F, 13.46, 6.72, (.82, .60, .46)), g.floor('marble', 7.30, 6.82, W - F, D - F, (.95, .88, .76)), g.floor('tiles', 13.72, F, W - F, 6.72, (1.0, .86, .72))
    g.inside(tint=(1.04, .98, .86), looks=(('x', 3.0, 7, 'panel', (1.0, .84, .72)), ('z', 3.0, 13.5, 'panel', (1.0, .84, .72)), ('w', 6, 14, 'panel', (1.0, .84, .72))))
    with k.moved(S, 3, 0):
        HM.great_hall(S, g)
    HM.dining(S, g, preview), HM.kitchen(S, g, preview)
    g.light((2.4, 3.6, 90), (12.0, 3.4, 70), (9.4, 11.4, 90), (15.6, 11.4, 90), (15.4, 3.0, 150))
    g.front(windows=(('z', D, 9.4, 1.2, 1.1, .1), ('z', D, 15.6, 1.2, 1.1, .1), ('z', 7, 2.1, 1.2, 1.0, .1), ('z', 7, 5.0, 1.2, 1.0, .1), ('x', W, 2.1, 1.0, .9, .3), ('x', W, 4.9, 1.0, .9, .3), ('x', W, 8.8, 1.2, 1.0, .1), ('x', W, 11.6, 1.2, 1.0, .1)), door_wood=(.46, .26, .26), hood=False, door_w=1.3)
    HM.porch(S, g), court(S)
    g.roofs(chimneys=((6.4, .55, 7.6, 1.5),), win=(1.4, 1.2))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
