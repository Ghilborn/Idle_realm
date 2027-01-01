"""The hospital under one great roof, its long side to the street: the waiting room behind the door, a room for the healers' stores on either side, the ward and the apothecary behind. After the approved hospital (heal_house.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S l B | B | B w # j k t #     l linen  B sickbeds, | screens  w washstand
  1   S . . B . B . B . # . . t #     j jars  k cauldron  t healer's bench
  2   S . . . . . . . . # . . . #
  3   . . . . . . . . . . . . . #
  4   B B . . . . . . . # . . s #     s stool, baskets of herbs
  5   . . . . . . b T T # . . . #     T table with bandages  b brazier
  6   # # # # # # . # # # # # # #
  7   l l b # . . . . d # h . B #     l b linen, a tub  d the healer's desk   h herbs, drying  B a bed for the night watch
  8   . . . . w . . . . . . . B #     w a bench to wait on
  9   . . c # . . . . s # c . . #     c chests
 10   # # # # # # D # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 11
HH = building('heal_house', (("f.settle(S, (0, 4), (1, 2), 'E'", "f.settle(S, (0, 4), (1, 1), 'E'"), ("fl = g.attic(walls=(('x', 9, 0, 6, 3, (1.02, 1.0, .92)), ('z', 5, 4, 9, 6, (1.02, 1.0, .92))), looks=(('z', 9.6, 14, (1.02, 1.0, .92)), ('w', 6, 11, (1.02, 1.0, .92))), tint=(1.06, 1.0, .90))", "fl = g.fl"),))


def sides(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_cloth', .92, 7.24, wear=HH.OAK), own(S, 'fine_tub', 2.75, 7.45, scale=1.1), f.chest(S, (0, 9), 'E', 0, 0, (.25, .1)), own(S, 'home_basket_grain', 2.9, 9.7)
        bed(S, (12, 7), (1, 2), 13.05, 8.0, tint=(.55, .95, .88), by=(.88, .95, 1.10), fl=0, floor=0), f.chest(S, (12, 9), 'W', 0, 0, (.1, .1)), own(S, 'st_workbench', 10.95, 7.55, 'S', scale=.85)
    with part('in_props'):
        o.wall_lamp(S, 'z', 6.72, 1.9, 1.95, 28), o.wall_lamp(S, 'z', 6.72, 11.95, 1.95, 28), hung('home_herb_rail', 'E', 9.72, 9.6), HH.bandages(10.7, .86, 7.55), fa.litter(11.4, 8.9, .8, .5, n=8, mat=M.leaves.tinted(.7, .8, .5))


def upstairs(S, g):
    a = (1.02, 1.0, .92)
    g.fl = fl = g.attic(walls=(('x', 9, 0, 10, 3, a), ('z', 5, 0, 4, 3, a), ('z', 5, 4, 9, 6, a), ('x', 4, 5, 10, None, a)), looks=(('z', 9.6, 14, a), ('x', 5.6, 11, a), ('w', 6, 11, a)), tint=(1.06, 1.0, .90))
    HH.upstairs(S, g)
    with part('up_in_furniture'):
        HH.sickbed(S, (0, 6), (1, 2), .98, 7.05, fl=fl, floor=1), own(S, 'home_nightstand', 1.95, 6.42, h=fl, floor=1), f.chest(S, (1, 9), 'N', fl, 1, (.2, -.2))
        HH.sickbed(S, (11, 6), (2, 1), 12.6, 6.6, 'W', fl=fl, floor=1), own(S, 'home_washstand', 10.3, 8.2, 'E', h=fl, floor=1, scale=.76)
    with part('up_in_props'):
        o.wall_lamp(S, 'z', 5.72, 2.1, fl + 1.5, 26), c.candle(S, 1.95, fl + .6, 6.42, 24), o.wall_lamp(S, 'x', 9.72, 6.6, fl + 1.5, 26)
        lamp('B', (2.2, fl + 1.9, 7.8), 85, CANDLE, .8, note=False), lamp('B', (11.6, fl + 1.9, 7.4), 80, CANDLE, .8, note=False)
    S.room('sick_room', (1, 6, 3, 9), floor=1)


def make(plan, preview):
    S = Set('heal_hall', W, D, 2, seed=499, storey=2.6, height=9.0, types=['hospital'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.6, 1.9, 4.0], [7.0, .8, 5.0]
    g = House(S, W, D, north=2.5, roof='tile', tint=(1.0, .84, .72), wall='stone', stone=M.sandstone.tinted(1.36, 1.30, 1.20), gable='framed', lime=M.plaster.tinted(2.1, 2.05, 1.9), pitch=.88, door=(6.5, 'main'), shutter=(.40, .62, .56))
    g.wall('x', 9, 0, 6, 3, tint=(1.02, 1.0, .92)), g.wall('z', 6, 0, 13, 6, tint=(1.02, 1.0, .92)), g.wall('x', 3, 6, 10, 8, tint=(1.02, 1.0, .92)), g.wall('x', 9, 6, 10, 8, tint=(1.02, 1.0, .92))
    g.stair()
    S.room('sick_ward', (1, 1, 8, 5)), S.room('apothecary', (10, 1, 12, 5)), S.room('office', (4, 7, 8, 9), public=True), S.room('storeroom', (1, 7, 2, 9)), S.room('bedroom', (10, 7, 12, 9))
    g.floor('planks', F, F, 9.46, D - F, (1.0, .82, .64)), g.floor('flags', 9.72, F, W - F, 6.46, (.92, .82, .70)), g.floor('planks', 9.72, 6.46, W - F, D - F, (1.0, .82, .64))
    g.inside(tint=(1.06, 1.02, .92))
    HH.ward(S, g), HH.apothecary(S, g), HH.office(S, g), sides(S, g)
    g.light((3.0, 3.0, 120), (7.0, 3.6, 100), (11.4, 3.6, 120), (6.4, 8.8, 120), (1.8, 8.6, 70), (11.4, 8.7, 80))
    g.front(windows=(('z', D, 1.7, 1.1, .9, .2), ('z', D, 4.5, .9, 1.0, .1), ('z', D, 8.5, .9, 1.0, .1), ('z', D, 11.6, 1.2, .9, .2), ('x', W, 2.2, 1.0, .8, .2), ('x', W, 4.9, 1.0, .8, .2), ('x', W, 8.6, 1.0, .8, .2)), door_wood=(.42, .64, .58))
    with part('front_wall'):
        for x0, x1 in ((.5, 3.6), (9.4, 13.2)):
            box(x0, -.08, D + .15, x1, .16, D + .75, HH.OAK.tinted(.75, .72, .7))
            for i in range(6):
                o.foliage(x0 + .28 + i * (x1 - x0 - .5) / 5, .26, D + .45, .22, 14, M.leaves.tinted(*((.62, .85, .42), (.80, .72, .95), (.95, .88, .55))[i % 3]))
    greens((W + .28, 1.6), (W + .28, 8.4), (-.2, D + .4))
    sign(S, 'healer', 7.75, D, .15)
    g.roofs(dormers=((3.0, 'main', D - 1.4), (11.0, 'main', D - 1.4)), chimneys=((10.9, .6, 11.9, 1.5),), win=None, side=(1.4, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
