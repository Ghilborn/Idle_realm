"""The long provisioner: broadside to the street, white lime and timbers under slates, a wide shop window either side of the door, a market stall before the store. After the approved shop (larder_stall.py).

      0 1 2 3 4 5 6 7 8 9 0 1
  0   w j h b b . . o # s s j #     w wine  j jars  h dresser  b bread on shelves  o casks   s flour and grain
  1   . . . . . . . . # . . . #
  2   C C C C . . . . # . . . #     C counter, closed at the west wall, open at the east
  3   . . . . . . . . . . . k #     k casks
  4   b . T T . T T . # c . . #     b barrels  T tables   c chest
  5   k . . . . . . g # x x . #     k crates  g sacks  x crates
  6   # # # # D # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hearth, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 7
OAK = M.oak.tinted(.84, .62, .46)
LS = building('larder_stall')


def shop(S):
    with part('in_furniture'):
        counter_l(S, 1.32, 2.52, 2, 0)
        S.floors[0]['furniture'][-1]['staff'] = [2, 1]
        own(S, 'home_wine_rack', .92, .82), own(S, 'sn_shelf_jars', 1.98, .80, wear=OAK), own(S, 'home_hutch', 3.02, .66), f.shelf(S, (4, 0), (2, 1), high=1.95, boards=4)
        for y in (.46, .98, 1.50):
            LS.loaves(4.32, y + .04, .62, 5, .32, ('bread', 'cheese', 'bread', 'basket', 'cheese') if y != .98 else ('cheese', 'bread', 'bread', 'cheese', 'bread'))
        own(S, 'home_cask_rack', 7.55, 1.05, 'W', scale=.92)
        own(S, 'home_produce_table', 3.0, 4.55, 'S', scale=(1.05, 1.04, 1.1)), own(S, 'home_dining_table', 6.0, 4.55, 'S', scale=(1.0, 1.04, 1.1))
        f.barrel(S, (0, 4), at=(.72, 4.42)), f.barrel(S, at=(.70, 5.10), s=.95, plan=False), f.barrel(S, at=(.70, 4.76), h=.84, s=.8, plan=False), own(S, 'fine_crates', 1.0, 5.95, 'E', scale=.80), own(S, 'fine_sacks', 7.62, 5.85, 'W', scale=.86)
    with part('in_props'):
        for i, (x, z, m) in enumerate(((5.15, 4.45, 'cheese'), (5.45, 4.7, 'bread'), (5.75, 4.4, 'bread'), (6.05, 4.65, 'plate_chicken'), (6.35, 4.42, 'cheese'), (6.62, 4.7, 'basket'), (6.85, 4.45, 'bread'))):
            place(m, x, .84, z, R.uniform(0, 360), scale=1.15)
        beam((F + .16, 2.22, 3.15), (F + .16, 2.22, 5.65), .06, .07, M.iron, sag=0)      # hams and sausages on an iron rail along the west wall
        for i in range(6):
            z = 3.32 + i * .42
            if i % 3 == 1:
                tube([(F + .16, 2.2, z - .1), (F + .18, 1.82, z), (F + .16, 2.2, z + .1)], .032, M.leather.tinted(1.5, .62, .42), 6)
            else:
                fa.ham(F + .20, 2.20, z)
        o.wall_lamp(S, 'z', F, 3.62, 2.2, 30), o.wall_lamp(S, 'z', F, 6.75, 2.1, 28), o.wall_lamp(S, 'x', F, 2.05, 1.9, 24)
        c.lantern(S, 1.9, 2.05, 2.55, 300, 1.2, group='A', hang=.55), c.candle(S, 6.0, .84, 4.2, 24), place('coins', 2.1, 1.02, 2.6, 0), fa.mat(4.5, 5.95, 1.4, .9)


def store(S):
    with part('in_furniture'):
        own(S, 'home_barrel_flour', 9.35, .75, scale=1.12), own(S, 'home_barrel_grain', 10.1, .72, scale=1.12), own(S, 'sn_shelf_jars', 11.4, .80, wear=OAK.tinted(.8, .62, .46)), own(S, 'home_cask_rack', 12.02, 3.0, 'W', scale=.95)
        f.chest(S, (9, 4), 'E', 0, 0, (.1, .1)), own(S, 'fine_crates', 9.75, 5.9, 'N', scale=.92), f.sack(S, at=(11.4, 5.95), s=1.05, plan=False), f.sack(S, at=(11.95, 5.8), s=.95, plan=False)
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 10.6, 2.1, 28), o.wall_lamp(S, 'x', 8.72, 2.1, 1.95, 26), fa.litter(10.8, 3.4, 1.2, 1.0, n=10)


def make(plan, preview):
    S = Set('larder_long', W, D, 1, seed=293, storey=2.6, height=6.8, types=['provisioner'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [1.9, 1.9, 2.55], [6.2, .8, 3.3]
    g = House(S, W, D, north=6.6, roof='slate', tint=(.78, .80, .86), wall='lime', lime=M.plaster.tinted(2.0, 1.9, 1.65), gable='framed', pitch=.98, door=(4.5, 'main'), shutter=(.36, .50, .40))
    g.wall('x', 8, 0, 5, 3, tint=(1.04, .96, .80))
    S.room('storeroom', (9, 1, 11, 5)), S.room('shop_floor', (1, 1, 7, 5), public=True)
    g.floor('tiles', F, F, 8.46, D - F, (1.0, .80, .66)), g.floor('planks', 8.72, F, W - F, D - F, (.70, .54, .42))
    g.inside(tint=(1.06, .98, .82))
    shop(S), store(S)
    g.light((2.4, 4.4, 110), (6.0, 3.2, 120), (10.8, 3.4, 120))
    big = dict(low=.92, high=1.08, bars=(4, 3), shutters=False)
    g.front(windows=(('z', D, 2.1, 1.7, 1.0, .0, big), ('z', D, 6.9, 1.7, 1.0, .0, big), ('z', D, 10.6, 1.0, .8, .2), ('x', W, 3.4, 1.1, .8, .2)), door_wood=(.52, .62, .46))
    TR = building('trader_yard')
    for x in (2.1, 6.9):
        TR.awning(x - 1.05, x + 1.05, D + .02, D + .98, 2.50, 2.06, (.34, .50, .30), posts=False)
    with part('front_wall'):
        place('stall_c_full', 10.8, -.08, D + 1.35, 0, scale=.84)
        f.crate(S, at=(1.35, D + .42), s=.62, turn=4, plan=False, h=-.06), f.barrel(S, at=(2.1, D + .42), s=.9, plan=False, h=-.06), f.sack(S, at=(2.85, D + .45), s=1.05, plan=False, h=-.06), f.crate(S, at=(7.35, D + .42), s=.66, turn=-6, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 5.6), (.1, D + .4))
    sign(S, 'provisioner', 5.85, D, .55)
    g.roofs(dormers=((8.6, 'main', D - .9),), win=None, side=(1.1, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
