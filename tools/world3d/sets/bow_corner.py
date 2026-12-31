"""The bowyer on a corner: the shop in the wing towards the street, the workshop along the back, a shooting yard in the angle. After the approved bowyer (bow_gable.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   S S . r r f f s . t t . . #     S stair  r rack  f fletcher's bench  s shelf  t target
  1   S . . . . . . . . . . . . #
  2   S . . . . . . . . . . . . #
  3   b . . . H H o . . . . . q #     b staves  H the shaving horse  o stool  q quivers
  4   p . . . . . a a . . . l l #     p parcels  a table of arrows  l logs
  5   # # # # # # # # # . # # # #
  6    the yard     # . . . C C #     C counter, closed at the east wall
  7                 # w . . . . #     w bows on the wall
  8                 # . . T . T #     T tables of bows
  9                 # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 14, 10, 6, 7
BG = building('bow_gable', (("own(S, 'sn_counter_2', 1.36, 4.32), S.floors[0]['furniture'][-1].update(staff=[1, 3]) ", "own(S, 'home_parcels', .9, 4.6, 'E') "), ("place('coins', 1.2, 1.02, 4.32, 0), ", ""), ("place('archery_target', 9.35, 0, 1.02", "place('archery_target', 10.35, 0, 1.02"), ("S.piece('target', (8, 0)", "S.piece('target', (9, 0)"), ("staff((9.35 + (-.18", "staff((10.35 + (-.18"), ("(9.35 + (-.20", "(10.35 + (-.20"),
                             ("place('home_t2_quiver', 10.42, 0, 3.25", "place('home_t2_quiver', 13.42, 0, 2.65"), ("S.piece('quivers', (9, 3)", "S.piece('quivers', (12, 3)"), ("9.55, .02, 4.92", "12.6, .02, 4.62"), ("S.piece('wood', (9, 4)", "S.piece('wood', (12, 4)"), ("beam((8.45, .012, 4.75), (10.1, .012, 4.75)", "beam((9.45, .012, 4.35), (11.1, .012, 4.35)")))
WC = building('wares_corner')
A, B_ = (.94, .98, .84), (1.06, .94, .78)


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 12.0, 7.72), S.floors[0]['furniture'][-1].update(staff=[11, 6])
        own(S, 'home_t2_bow_table', 9.15, 8.45, 'E', tag='table', scale=.98), own(S, 'fine_chest_shut', 13.1, 8.7, 'W', scale=.85)
        for i in range(3):
            place('home_t2_quiver', 13.35, 0, 6.35 + i * .28, 'W')
    with part('in_props'):
        hung('home_t2_bow_wall', 'E', XA + F, 7.45, .1), hung('home_t2_bow_wall', 'S', 5.72, 11.6, .1), place('coins', 11.6, 1.02, 7.75, 0)
        o.wall_lamp(S, 'x', XA + F, 6.5, 2.1, 28), o.wall_lamp(S, 'z', 5.72, 12.75, 2.0, 28), c.lantern(S, 10.6, 2.05, 8.3, 150, 1.2, hang=.55), c.rug(10.6, 8.75, 1.2, 1.0, tint=(.42, .54, .40), edge=(.28, .22, .14))


def upstairs(S, g):
    fl = g.attic(walls=(('x', 6, 0, 3, 2, A), ('z', 3, 6, 13, None, A), ('z', 5, 7, 13, 9, B_)), looks=(('z', 6.6, 14, A), ('w', 5.6, 10, B_)), tint=(1.04, .96, .82))
    with part('up_in_furniture'):
        bed(S, (9, 0), (2, 2), 10.35, 1.22, tint=(.62, .85, .52), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 8.95, .62, h=fl, floor=1), own(S, 'home_wardrobe', 7.65, .64, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.88), own(S, 'home_washstand', 12.75, .64, h=fl, floor=1, scale=.76)
        bed(S, (10, 6), (2, 2), 12.05, 7.15, tint=(.90, .75, .45), by=(1.0, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 11.0, 6.42, h=fl, floor=1), f.chest(S, (8, 8), 'N', fl, 1, (.1, -.1)), f.armchair(S, (8, 7), 'E', fl, 1, off=(-.1, -.2), turn=14)
        linen(S, (3, 0), 3.3, .58, fl, 1), own(S, 'home_produce_table', 1.6, 4.25, 'S', h=fl, floor=1, scale=.9, tag='table'), own(S, 'home_desk', 5.1, .95, h=fl, floor=1), f.stool(S, (5, 1), fl, 1, (-.2, .2)), own(S, 'home_potted_tree', 12.7, 4.35, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((10.3, 2.75, 2.4, .7, (.46, .56, .38), (.28, .24, .14)), (4.4, 3.2, 2.4, 1.4, (.76, .50, .32), (.30, .22, .13)), (10.0, 8.1, 1.6, 1.2, (.46, .56, .70), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 8.95, fl + .6, .62, 26), c.candle(S, 11.0, fl + .6, 6.42, 24), c.candle(S, 5.4, fl + .80, .95, 28), BG.staff((.9, fl + .92, 4.25), (2.3, fl + .92, 4.3), .022, BG.YEW)
        o.wall_lamp(S, 'z', 3.72, 8.2, fl + 1.5, 26), o.wall_lamp(S, 'z', 5.72, 10.35, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), o.wall_lamp(S, 'x', 6.72, 1.6, fl + 1.5, 24)
        for x, z, power in ((10.2, 2.2, 105), (10.6, 7.6, 105), (3.4, 3.2, 100), (9.6, 4.6, 60)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (7, 1, 12, 2), floor=1), S.room('bedroom', (8, 6, 12, 8), floor=1)


def make(plan, preview):
    S = Set('bow_corner', W, D, 2, seed=439, storey=2.6, height=8.0, types=['bowyer'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [5.6, 1.9, 3.05], [7.2, .8, 4.6]
    g = House(S, W, D, north=2.5, ZB=ZB, wing=(XA, W), roof='slate', tint=(.74, .84, .70), wall='stone', gable='framed', lime=M.plaster.tinted(1.7, 1.7, 1.3), pitch=1.14, wpitch=1.10, door=(10.5, 'wing'), shutter=(.36, .54, .34))
    g.wall('z', 5, XA, 13, 9, tint=(1.04, .98, .82))
    g.stair()
    S.room('workshop', (1, 1, 12, 4)), S.room('shop_floor', (8, 6, 12, 8), public=True)
    g.floor('planks', F, F, W - F, 5.72, (.84, .64, .46)), g.floor('planks', XA + F, 5.72, W - F, D - F, (.92, .74, .56))
    g.inside(tint=(1.04, .98, .82))
    BG.workshop(S, g), shop(S, g)
    g.light((3.0, 3.6, 110), (10.4, 3.4, 130), (10.6, 7.4, 130))
    g.front(windows=(('z', D, 8.6, 1.2, 1.0, .0), ('z', D, 12.5, 1.2, 1.0, .0), ('x', W, 3.0, 1.1, .8, .2), ('x', W, 7.6, 1.1, .9, .1), ('z', ZB, 2.0, 1.1, .8, .3), ('z', ZB, 4.9, 1.1, .8, .3)), door_wood=(.46, .62, .42))
    with part('base'):
        flat([(.1, -.085, 9.6), (XA - .1, -.085, 9.6), (XA - .1, -.085, ZB + .05), (.1, -.085, ZB + .05)], M.dirt.tinted(.85, .74, .62))
    with part('front_wall'):
        place('archery_target', 1.3, -.08, 7.0, 'S', scale=.92), place('archery_target', 3.0, -.08, 7.0, 'S', scale=.92), c.logs_pile(5.6, -.08, 6.5, 1.3, .70, .42, 'x', .075), f.barrel(S, at=(6.45, 8.6), plan=False, h=-.06), f.bench(S, (4, 9), (2, 1), plan=False)
    greens((W + .28, 1.4), (W + .28, 8.6), (.4, 9.9), (6.6, 9.7))
    sign(S, 'bowyer', 11.45, D, .35)
    g.roofs(dormers=((3.4, 'main', ZB - 1.0),), chimneys=((8.6, .9, 9.5, 1.8),), win=(1.3, 1.1), side=(1.0, .9))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
