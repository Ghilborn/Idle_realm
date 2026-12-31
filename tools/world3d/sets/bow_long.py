"""The long bowyer: one house along the street, the workshop with the stair in the west, the shop in a room of its own in the east. After the approved bowyer (bow_gable.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   S S . r r f f s t t # . w w #     S stair  r rack  f fletcher's bench  s shelf  t target   w bows on the wall
  1   S . . . . . . . . . # C C C #     C counter, closed at the east wall
  2   S . . . . . . . . . # . . . #
  3   b . . . H H o . . q . . . . #     b staves  H the shaving horse  o stool  q quivers
  4   . . . . . . . . . . # T . T #     T tables of bows
  5   p . . . a . . . . l # T . T #     p parcels  a table of arrows  l logs
  6   . . . . . . . . . . # . . . #
  7   # # # # # # # # # # # D # # #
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
BG = building('bow_gable', (("own(S, 'sn_counter_2', 1.36, 4.32), S.floors[0]['furniture'][-1].update(staff=[1, 3]) ", "own(S, 'home_parcels', .9, 5.35, 'E') "), ("'home_wood_table', 7.42, 4.42", "'home_wood_table', 6.42, 5.35"), ("7.05 + (i % 5) * .035, .84 + .02 * (i // 5), 4.42", "6.05 + (i % 5) * .035, .84 + .02 * (i // 5), 5.35"), ("(7.62 + R.uniform(-.18, .18), .835, 4.42", "(6.62 + R.uniform(-.18, .18), .835, 5.35"),
                             ("place('coins', 1.2, 1.02, 4.32, 0), ", ""), ("place('home_t2_quiver', 10.42, 0, 3.25", "place('home_t2_quiver', 9.62, 0, 4.25"), ("S.piece('quivers', (9, 3)", "S.piece('quivers', (9, 4)"), ("9.55, .02, 4.92", "8.95, .02, 6.35"), ("S.piece('wood', (9, 4)", "S.piece('wood', (8, 6)"), ("beam((8.45, .012, 4.75), (10.1, .012, 4.75)", "beam((8.55, .012, 5.35), (9.9, .012, 5.35)")))
UP = building('farmhouse_long')
A, B_ = (.94, .98, .84), (1.06, .94, .78)


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 13.0, 2.35), S.floors[0]['furniture'][-1].update(staff=[12, 1]), own(S, 'sn_shelf_ropes', 13.05, .80, wear=BG.OAK, tag='shelf')
        own(S, 'home_t2_bow_table', 13.72, 5.0, 'W', tag='table', scale=1.0)
        for i in range(3):
            place('home_t2_quiver', 11.05, 0, 5.55 + i * .32, 'E')
        S.piece('quivers', (11, 5), (1, 1), 'E'), own(S, 'home_potted_tree', 13.75, 6.75, scale=.9)
    with part('in_props'):
        hung('home_t2_bow_wall', 'E', 10.72, 5.0, .1), hung('home_t2_bow_wall', 'E', 10.72, 1.6, .1), place('coins', 12.6, 1.02, 2.4, 0)
        o.wall_lamp(S, 'z', F, 11.55, 2.0, 28), o.wall_lamp(S, 'x', 10.72, 6.35, 1.95, 28), c.lantern(S, 12.5, 2.05, 3.9, 140, 1.2, hang=.55), c.rug(12.2, 4.6, 1.3, 1.7, tint=(.42, .54, .40), edge=(.28, .22, .14))


def upstairs(S, g):
    fl = g.attic(walls=(('z', 3, 0, 9, 5, A), ('x', 9, 0, 7, 2, B_), ('x', 4, 3, 7, None, A)), looks=(('z', 9.6, 15, B_), ('x', 3.6, 8, A)), tint=(1.04, .96, .82))
    with part('up_in_furniture'):
        bed(S, (5, 5), (2, 1), 7.6, 5.0, 'W', tint=(.62, .85, .52), by=(1.16, 1.05, 1.24), fl=fl, floor=1), S.floors[1]['furniture'].pop(), S.piece('bed', (7, 4), (2, 2), 'W', floor=1)
        own(S, 'home_nightstand', 8.55, 6.35, h=fl, floor=1), f.chest(S, (6, 6), 'N', fl, 1, (.1, -.1)), own(S, 'home_wardrobe', 5.12, 6.1, 'E', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.86)
        bed(S, (12, 0), (2, 2), 12.65, 1.55, tint=(.90, .75, .45), by=(1.10, .98, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 11.4, .70, h=fl, floor=1), f.chest(S, (13, 4), 'W', fl, 1, (.1, .1)), f.small_table(S, (11, 5), 'W', fl, 1, off=(.1, .1), out=.78), f.armchair(S, (10, 1), 'E', fl, 1, off=(.1, .2), turn=12)
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_desk', 5.4, .95, h=fl, floor=1), f.stool(S, (5, 1), fl, 1, (.0, .2)), f.bookshelf(S, (7, 0), 'S', fl, 1, along=.1)
        f.barrel(S, (1, 6), at=(1.3, 6.2), h=fl, floor=1), own(S, 'home_parcels', 2.5, 5.9, 'N', h=fl, floor=1), own(S, 'st_workbench', 2.2, 3.95, 'S', h=fl, floor=1, scale=.95)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((6.2, 5.9, 1.7, 1.1, (.46, .56, .38), (.28, .24, .14)), (5.2, 2.2, 3.4, 1.1, (.76, .50, .32), (.30, .22, .13)), (12.2, 3.6, 2.0, 1.3, (.46, .56, .70), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 8.55, fl + .6, 6.35, 24), c.candle(S, 11.4, fl + .6, .70, 26), c.candle(S, 5.7, fl + .80, .95, 28), place('books', 5.1, fl + .80, .95, 20), BG.staff((1.5, fl + .92, 3.95), (2.9, fl + .92, 4.0), .022, BG.YEW)
        o.wall_lamp(S, 'z', 3.72, 6.35, fl + 1.5, 28), o.wall_lamp(S, 'x', 9.72, 4.0, fl + 1.5, 28), o.wall_lamp(S, 'z', 3.72, 3.4, fl + 1.5, 26), o.wall_lamp(S, 'x', F, 4.3, fl + 1.5, 24)
        for x, z, power in ((6.4, 5.2, 105), (5.2, 2.2, 85), (12.0, 3.6, 110), (2.2, 5.1, 80)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 4, 8, 6), floor=1), S.room('bedroom', (10, 1, 13, 6), floor=1)


def make(plan, preview):
    S = Set('bow_long', W, D, 2, seed=433, storey=2.6, height=8.0, types=['bowyer'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [5.6, 1.9, 3.05], [7.4, .8, 4.0]
    g = House(S, W, D, north=2.5, roof='shingle', tint=(1.0, .84, .66), wall='log', gable='boards', pitch=1.04, door=(11.5, 'main'), shutter=(.36, .54, .34))
    g.wall('x', 10, 0, 7, 3, tint=(1.04, .98, .82))
    g.stair()
    S.room('workshop', (1, 1, 9, 6)), S.room('shop_floor', (11, 1, 13, 6), public=True)
    g.floor('planks', F, F, 10.46, D - F, (.84, .64, .46)), g.floor('planks', 10.72, F, W - F, D - F, (.92, .74, .56))
    g.inside(look='panel', tint=(1.0, .84, .66), looks=(('z', 10.7, 15, 'plaster', (1.04, .98, .82)),))
    BG.workshop(S, g), shop(S, g)
    g.light((3.0, 3.6, 110), (8.6, 3.4, 110), (5.2, 6.2, 90), (12.4, 5.4, 110))
    g.front(windows=(('z', D, 2.0, 1.1, .9, .1), ('z', D, 5.0, 1.3, .9, .1), ('z', D, 8.3, 1.1, .9, .1), ('z', D, 13.4, 1.1, .9, .1), ('x', W, 2.4, 1.0, .9, .2), ('x', W, 5.6, 1.0, .9, .2)), door_wood=(.46, .62, .42))
    with part('base'):
        flags(8.6, D + .05, 14.4, D + 1.0, -.085, M.mortar.tinted(.80, .70, .56), (.66, .54))
    with part('front_wall'):
        c.logs_pile(3.5, -.08, D + .45, 1.3, .70, .42, 'x', .075), f.bench(S, (6, D), (2, 1), plan=False), f.barrel(S, at=(9.4, D + .45), plan=False, h=-.06), bring('home_t2_quiver', 10.1, -.06, D + .35, wear=M.leather.tinted(1.1, .8, .6))
        place('archery_target', W + .9, -.08, 5.2, 'E', scale=.92)
    greens((W + .28, 1.4), (W + .28, 7.4), (1.0, D + .3), (14.4, D + .4))
    sign(S, 'bowyer', 12.62, D, .55)
    g.roofs(dormers=((3.4, 'main', D - 1.1), (7.6, 'main', D - 1.1)), chimneys=((8.6, 1.0, 9.5, 1.9),), win=None, side=(1.1, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
