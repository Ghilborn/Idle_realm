"""The provisioner: food for the town. A fieldstone shop under red clay tiles, its broad gable to the street, a laden market stall in the corner beside it.

      0 1 2 3 4 5 6 7 8 9 0
  0   w j h b b . # s s j #     w wine  j jars  h dresser  b bread on shelves  s flour and sacks
  1   . . . . . . # . . . #
  2   C C C C . . # . . . #     C counter, closed at the west wall, open at the east
  3   . . . . . . . . . . #     door to the store room
  4   b . T . T . # H . k #     b barrels   T tables: greens; bread and cheese   H the cellar's hatch   k crates
  5   b . T . T . # # # # #
  6   . . . . . . #   the stall
  7   c . . . . g #
  8   # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
OAK = M.oak.tinted(.92, .70, .50)


def loaves(x, h, z, n=3, step=.30, kinds=('bread', 'bread', 'cheese'), turn=0):
    for i in range(n):
        place(kinds[i % len(kinds)], x + i * step, h, z, turn + R.uniform(-25, 25))


def shop(S, g):
    with part('in_furniture'):
        counter_l(S, 1.32, 2.52, 2, 0)
        S.floors[0]['furniture'][-1]['staff'] = [2, 1]
        own(S, 'home_wine_rack', .92, .82), own(S, 'sn_shelf_jars', 1.98, .80, wear=OAK), own(S, 'home_hutch', 3.02, .66)
        if S.north is None:
            f.shelf(S, (4, 0), (2, 1), high=1.95, boards=4)                       # bread, cheese and pies to the ceiling
        for y in (.46, .98, 1.50) if S.north is None else ():
            loaves(4.32, y + .04, .62, 5, .32, ('bread', 'cheese', 'bread', 'basket', 'cheese') if y != .98 else ('cheese', 'bread', 'bread', 'cheese', 'bread'))
        own(S, 'home_produce_table', 2.5, 5.05, 'E', scale=(1.15, 1.04, 1.2)), own(S, 'home_dining_table', 4.5, 5.05, 'E', scale=(1.0, 1.04, 1.2))
        f.barrel(S, (0, 4), at=(.72, 4.42)), f.barrel(S, at=(.70, 5.10), s=.95, plan=False), f.barrel(S, at=(.70, 4.76), h=.84, s=.8, plan=False)
        own(S, 'fine_crates', 1.12, 7.55, 'E', scale=.92)
        own(S, 'fine_sacks', 5.72, 7.45, 'W', scale=.92)
    with part('in_props'):
        for i, (x, z, m) in enumerate(((4.35, 4.25, 'cheese'), (4.62, 4.55, 'bread'), (4.38, 4.85, 'bread'), (4.60, 5.15, 'plate_chicken'), (4.36, 5.40, 'cheese'), (4.62, 5.70, 'basket'), (4.38, 5.95, 'bread'))):
            place(m, x, .84, z, R.uniform(0, 360), scale=1.15)
        beam((F + .16, 2.22, 2.95), (F + .16, 2.22, 6.05), .06, .07, M.iron, sag=0)      # hams and sausages on an iron rail along the west wall
        for i in range(8):
            z = 3.12 + i * .40
            if i % 3 == 1:
                tube([(F + .16, 2.2, z - .1), (F + .18, 1.82, z), (F + .16, 2.2, z + .1)], .032, M.leather.tinted(1.5, .62, .42), 6)
                tube([(F + .16, 2.2, z - .06), (F + .20, 1.66, z + .02), (F + .16, 2.2, z + .14)], .030, M.leather.tinted(1.3, .52, .36), 6)
            else:
                fa.ham(F + .20, 2.20, z)
        o.wall_lamp(S, 'z', F, 3.62, 2.2, 30), o.wall_lamp(S, 'x', F, 6.55, 1.9, 30), o.wall_lamp(S, 'x', F, 2.05, 1.9, 24)
        c.lantern(S, 1.9, 2.05, 2.55, 300, 1.2, group='A', hang=.55)
        place('home_basket_fruit', 5.55, 0, 6.42, 0, scale=1.15), place('home_basket_roots', 1.02, 0, 6.52, 40, scale=1.1), place('coins', 2.1, 1.02, 2.6, 0)
        fa.mat(3.5, 7.2, 1.4, 1.0)


def store(S, g):
    with part('in_furniture'):
        own(S, 'home_barrel_flour', 7.35, .75, scale=1.12), own(S, 'home_barrel_grain', 8.05, .72, scale=1.12), own(S, 'sn_shelf_ropes', 9.05, .80, wear=OAK.tinted(.8, .62, .46))
        S.piece('crate', (9, 4), (1, 1), 'W'), f.crate(S, at=(10.18, 4.55), s=.74, turn=4, plan=False), f.crate(S, at=(10.2, 4.5), h=.74, s=.55, turn=-12, plan=False)
        own(S, 'fine_chest_shut', 7.22, 1.92, 'E', scale=.9)
        own(S, 'home_cask_rack', 10.02, 2.35, 'W', scale=1.0)
        # the cellar's hatch, one leaf up
        x0, z0 = 8.28, 4.42
        flat([(x0, .012, z0 + .98), (x0 + 1.12, .012, z0 + .98), (x0 + 1.12, .012, z0), (x0, .012, z0)], M.beam.tinted(.12, .10, .09))
        for a, b in (((x0 - .05, z0 - .05), (x0 + 1.17, z0 - .05)), ((x0 - .05, z0 + 1.03), (x0 + 1.17, z0 + 1.03)), ((x0 - .05, z0 - .05), (x0 - .05, z0 + 1.03)), ((x0 + 1.17, z0 - .05), (x0 + 1.17, z0 + 1.03))):
            beam((a[0], .03, a[1]), (b[0], .03, b[1]), .10, .09, M.oak.tinted(.7, .54, .42), sag=0)
        for i in range(3):
            box(x0 + .08, .012, z0 + .06 + i * .26, x0 + .56, .03 + .0 * i, z0 + .22 + i * .26, M.oak.tinted(.5, .4, .3)) if i else None
            beam((x0 + .15 + i * .17, .06, z0 - .03), (x0 + .15 + i * .17, .98, z0 - .22), .16, .045, OAK, sag=0, up=(0, 0, 1))
        beam((x0 + .06, .72, z0 - .13), (x0 + .58, .72, z0 - .13), .05, .10, OAK, sag=0)
        for i in range(3):
            obox((x0 + .84, .045, z0 + .17 + i * .32), (.54, .05, .30), OAK, grain='x')
        S.piece('hatch', (8, 4), (1, 1), 'S')
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 8.55, 2.2 - .1, 28), o.wall_lamp(S, 'x', 6.72, 2.2, 1.85, 24)
        place('fine_ladder', 10.38, 0, .72, 'S')


def outside_(S, g):
    TR = building('trader_yard')
    TR.awning(.55, 2.65, D + .02, D + .98, 2.62, 2.16, (.78, .26, .20), posts=False), TR.awning(4.35, 6.45, D + .02, D + .98, 2.62, 2.16, (.78, .26, .20), posts=False)
    with part('base'):
        flags(7.05, 6.05, 10.95, 9.2, -.085, M.mortar.tinted(.80, .68, .54), (.74, .60))
    with part('front_wall'):
        place('stall_c_full', 9.1, -.08, 7.72, 0, scale=.90)
        f.crate(S, at=(.95, D + .42), s=.62, turn=4, plan=False, h=-.06), f.barrel(S, at=(1.75, D + .42), s=.9, plan=False, h=-.06), f.sack(S, at=(4.75, D + .45), s=1.05, plan=False, h=-.06), f.crate(S, at=(5.65, D + .42), s=.66, turn=-6, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 4.9), (6.9, 9.3), (-.2, 9.2))
    sign(S, 'provisioner', 6.6, D, .55)


def make(plan, preview):
    S = Set('larder_stall', W, D, 1, seed=53, storey=2.6, height=7.0, types=['provisioner'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [1.9, 1.9, 2.55], [5.0, .8, 4.4]
    g = House(S, W, D, north=5.5, ZB=6, wing=(0, 7), roof='tile', tint=(1.0, .90, .82), wall='stone', lime=M.plaster.tinted(1.12, 1.0, .82), gable='framed', pitch=1.0, door=(3.5, 'wing'), shutter=(.62, .30, .24))
    g.wall('x', 6, 0, 5, 3, tint=(1.04, .96, .80))
    S.room('storeroom', (7, 1, 9, 4)), S.room('shop_floor', (1, 1, 5, 7), public=True)
    g.floor('tiles', F, F, 6.46, D - F, (1.0, .80, .66)), g.floor('planks', 6.72, F, W - F, 5.72, (.70, .54, .42))
    g.inside(tint=(1.06, .98, .82))
    shop(S, g), store(S, g)
    g.light((3.4, 6.9, 150), (3.0, 1.3, 90), (5.4, 3.4, 80), (8.6, 2.6, 130))
    g.front(windows=(('z', D, 1.6, 1.7, 1.0, .0, dict(low=.92, high=1.08, bars=(4, 3), shutters=False)), ('z', D, 5.4, 1.7, 1.0, .0, dict(low=.92, high=1.08, bars=(4, 3), shutters=False)), ('x', 7, 7.5, 1.0, .9, .1), ('x', W, 3.0, 1.1, .8, .2)), door_wood=(.80, .52, .40))
    outside_(S, g)
    g.roofs(dormers=((9.0, 'main', 4.9),), win=(1.3, 1.1))
    if preview:
        g.preview()
    sun()
    return S


run(make)
