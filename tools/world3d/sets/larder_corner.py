"""The corner provisioner: the shop in a wing at the east end, the market stall and the barrels in the angle. Boards over fieldstone under brown shingles. After the approved shop (larder_stall.py).

      0 1 2 3 4 5 6 7 8 9 0 1
  0   s s j . # w j h . b b #     s flour and grain  j jars | w wine  j jars  h dresser  b bread on shelves
  1   . . . . # . . . . . . #
  2   . . . . # C C C C . . #     C counter, closed at the inner wall, open at the east
  3   k . . . . . . . . . . #     k casks
  4   c x x . # . . . . . . #     c chest  x crates
  5   # # # # # . T T . T T #     T tables: greens; bread and cheese
  6   the stall # . T T . T T #
  7             . . . . . . #
  8             b . . . . g #     b barrels  g sacks
  9             # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hearth, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 12, 10, 6, 5
OAK = M.oak.tinted(.84, .62, .46)
LS = building('larder_stall')


def shop(S):
    with part('in_furniture'):
        counter_l(S, 6.32, 2.52, 2, 0)
        S.floors[0]['furniture'][-1]['staff'] = [6, 1]
        own(S, 'home_wine_rack', 5.92, .82), own(S, 'sn_shelf_jars', 6.94, .80, wear=OAK), S.north is not None or own(S, 'home_hutch', 7.96, .66), f.shelf(S, (9, 0), (2, 1), high=1.95, boards=4)
        for y in (.46, .98, 1.50):
            LS.loaves(9.32, y + .04, .62, 5, .32, ('bread', 'cheese', 'bread', 'basket', 'cheese') if y != .98 else ('cheese', 'bread', 'bread', 'cheese', 'bread'))
        own(S, 'home_produce_table', 7.5, 5.95, 'E', scale=(1.05, 1.04, 1.1)), own(S, 'home_dining_table', 9.75, 5.95, 'E', scale=(1.0, 1.04, 1.1))
        f.barrel(S, (5, 8), at=(5.80, 8.35)), f.barrel(S, at=(5.80, 7.65), s=.95, plan=False), f.barrel(S, at=(5.80, 8.0), h=.84, s=.8, plan=False), own(S, 'fine_sacks', 10.75, 8.65, 'W', scale=.90)
    with part('in_props'):
        for i, (x, z, m) in enumerate(((9.6, 5.1, 'cheese'), (9.87, 5.4, 'bread'), (9.63, 5.7, 'bread'), (9.85, 6.0, 'plate_chicken'), (9.61, 6.3, 'cheese'), (9.87, 6.55, 'basket'), (9.63, 6.8, 'bread'))):
            place(m, x, .84, z, R.uniform(0, 360), scale=1.15)
        beam((XA + F + .16, 2.22, 6.15), (XA + F + .16, 2.22, 8.95), .06, .07, M.iron, sag=0)      # hams and sausages on an iron rail along the wing's west wall
        for i in range(7):
            z = 6.32 + i * .41
            if i % 3 == 1:
                tube([(XA + F + .16, 2.2, z - .1), (XA + F + .18, 1.82, z), (XA + F + .16, 2.2, z + .1)], .032, M.leather.tinted(1.5, .62, .42), 6)
            else:
                fa.ham(XA + F + .20, 2.20, z)
        o.wall_lamp(S, 'z', F, 8.4 if S.north is None else 7.5, 2.2, 30), o.wall_lamp(S, 'x', XA + F, 4.55, 1.95, 28), c.lantern(S, 7.0, 2.05, 2.55, 300, 1.2, group='A', hang=.55), place('coins', 7.18, 1.02, 2.6, 0), c.candle(S, 9.75, .84, 4.95, 24), fa.mat(7.5, 9.1, 1.4, .9)


def store(S):
    with part('in_furniture'):
        own(S, 'home_barrel_flour', .85, .75, scale=1.12), own(S, 'home_barrel_grain', 1.6, .72, scale=1.12), own(S, 'sn_shelf_jars', 2.75, .80, wear=OAK.tinted(.8, .62, .46)), own(S, 'home_cask_rack', .92, 2.9, 'E', scale=.95)
        f.chest(S, (0, 4), 'E', 0, 0, (.1, .1)), own(S, 'fine_crates', 2.45, 4.85, 'N', scale=.86)
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 2.1, 2.1, 28), o.wall_lamp(S, 'x', F, 1.65, 1.95, 26), fa.litter(2.4, 2.8, 1.2, 1.0, n=10)


def make(plan, preview):
    S = Set('larder_corner', W, D, 1, seed=307, storey=2.6, height=7.4, types=['provisioner'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.4, 1.9, 2.55], [6.0, .8, 4.6]
    g = House(S, W, D, north=8.5, ZB=ZB, wing=(XA, W), roof='shingle', tint=(.92, .78, .66), wall='stone', gable='boards', pitch=1.0, door=(7.5, 'wing'), shutter=(.62, .44, .24))
    g.wall('x', XA, 0, 5, 3, tint=(1.04, .96, .80), flush=True)
    S.room('storeroom', (1, 1, 4, 4)), S.room('shop_floor', (6, 1, 10, 8), public=True)
    g.floor('planks', F, F, XA + .04, ZB - F, (.70, .54, .42)), g.floor('tiles', XA + F, F, W - F, ZB - F, (1.0, .80, .66)), g.floor('tiles', XA + F, ZB - F, W - F, D - F, (1.0, .80, .66))
    g.inside(tint=(1.06, .98, .82))
    shop(S), store(S)
    g.light((2.4, 3.2, 110), (8.6, 3.4, 110), (8.4, 7.8, 130))
    big = dict(low=.92, high=1.08, bars=(4, 3), shutters=False)
    g.front(windows=(('z', ZB, 2.4, 1.0, .8, .2), ('z', D, 9.7, 1.8, 1.0, .0, big), ('x', W, 2.4, 1.1, .8, .2), ('x', W, 6.6, 1.2, .9, .1)), door_wood=(.80, .52, .40))
    building('trader_yard').awning(8.6, 10.8, D + .02, D + .98, 2.50, 2.06, (.80, .60, .22), posts=False)
    with part('base'):
        flags(.3, ZB + .05, XA - .05, D + .3, -.085, M.mortar.tinted(.80, .68, .54), (.74, .60))
    with part('front_wall'):
        place('stall_c_full', 2.25, -.08, 8.15, 0, scale=.84), f.barrel(S, None, at=(4.5, ZB + .45), h=-.08, plan=False)
        f.crate(S, at=(8.95, D + .42), s=.62, turn=4, plan=False, h=-.06), f.barrel(S, at=(9.75, D + .42), s=.9, plan=False, h=-.06), f.sack(S, at=(10.5, D + .45), s=1.05, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 4.9), (5.4, D + .3))
    sign(S, 'provisioner', 6.55, D, .55)
    g.roofs(dormers=((2.4, 'main', ZB - 1.1),), win=(1.3, 1.1), side=(1.0, .9))
    if preview:
        g.preview()
    sun()
    return S


run(make)
