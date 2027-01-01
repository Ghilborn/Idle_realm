"""The carpenter in one broad hall with its long side to the street: the workshop in the west, the shop behind and the timber store before it in the east. After the approved carpenter (timber_yard.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S . r p p . # j s . w #     S stair  r ropes and tools  p planks on a rack   j s shelves  w staves
  1   S . . . . . . # . . . . #
  2   S . . . . . . # C C C . #     C counter
  3   . . . . . . . . . . . . #
  4   B . . h h . . # T T . . #     B benches  h a wheel on the sawhorses   T wooden weapons
  5   B . . . . . . # # . # # #
  6   B . . . . . p # p p . l #     the timber store: p planks  l logs
  7   B . . . . . p . . . . l #
  8   . c c . b b . # . k k . #     c chairs   k crates
  9   # # # D # # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 10
TY = building('timber_yard', (("attic(walls=(('x', 7, 0, 5, 3,", "attic(walls=(('x', 7, 0, 9, 3,"),))


def store(S, g):
    with part('in_furniture'):
        own(S, 'home_plank_stack', 8.95, 6.75, 'S', scale=.92), own(S, 'fine_log_stack', 11.6, 7.3, 'W', scale=.82), own(S, 'fine_crates', 10.2, 8.75, 'N', scale=.85), f.barrel(S, (11, 8), at=(12.0, 8.95), s=.95)
    with part('in_props'):
        o.wall_lamp(S, 'z', 5.72, 11.3, 2.0, 28), o.wall_lamp(S, 'x', 7.72, 6.4, 1.95, 28), fa.litter(9.9, 7.9, 1.4, .8, n=16, mat=TY.PINE)


def upstairs(S, g):
    TY.upstairs(S, g)
    fl = S.info['storey'] + .02
    with part('up_in_furniture'):
        f.settle(S, (10, 7), (2, 1), 'N', fl, 1), own(S, 'home_potted_tree', 8.4, 8.1, h=fl, floor=1, scale=.85), own(S, 'home_wardrobe', 8.2, 6.1, 'E', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84)
    with part('up_in_props'):
        c.rug(10.4, 6.2, 2.4, 1.2, fl + .015, (.50, .60, .40), (.28, .24, .14)), o.wall_lamp(S, 'x', 7.72, 5.1, fl + 1.6, 28)
        lamp('B', (10.2, fl + 1.9, 6.4), 95, CANDLE, .8, note=False)


def make(plan, preview):
    S = Set('timber_hall', W, D, 2, seed=479, storey=2.6, height=9.0, types=['carpenter', 'workshop'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.58, 1.9, 4.3], [6.2, .8, 4.6]
    g = House(S, W, D, north=10.5, roof='thatch', wall='board', wood=M.oak.tinted(.92, .70, .50), gable='boards', pitch=.92, door=(3.5, 'main'), shutter=(.36, .50, .44))
    g.wall('x', 7, 0, 9, 3, tint=(1.06, .98, .82)), g.wall('z', 5, 7, 12, 10, tint=(1.06, .98, .82))
    g.stair()
    S.room('shop_floor', (8, 1, 11, 4), public=True), S.room('storeroom', (8, 6, 11, 8)), S.room('workshop', (1, 1, 6, 8))
    g.floor('planks', F, F, 7.46, D - F, (.80, .62, .46)), g.floor('planks', 7.72, F, W - F, D - F, (.88, .70, .52))
    g.inside(tint=(1.06, .98, .82))
    TY.workshop(S, g), TY.shop(S, g), store(S, g)
    g.light((3.6, 7.2, 150), (3.6, 2.4, 110), (10.2, 3.0, 150), (10.0, 7.4, 110))
    g.front(windows=(('z', D, 1.6, 1.3, 1.0, .0), ('z', D, 5.6, 1.5, 1.0, .0), ('z', D, 9.9, 1.5, 1.0, .0), ('x', W, 3.0, 1.1, .8, .2), ('x', W, 7.3, 1.1, .8, .2)), door_wood=(.52, .66, .56))
    with part('front_wall'):
        for y, n in ((.10, 3), (.40, 2)):
            for i in range(n):
                x = W + .72 + (i - (n - 1) / 2) * .34
                tube([(x, y, 5.6), (x, y + .01, 6.9), (x, y, 8.2)], .165, M.logs.tinted(.95, .86, .72), 9)
                lathe([(0, 0), (.155, 0), (.155, .008), (0, .008)], (x, y, 8.21), M.oak.tinted(1.4, 1.12, .8), 9, rx=90)
        f.bench(S, (6, D), (2, 1), plan=False), f.barrel(S, at=(.7, D + .45), plan=False, h=-.06), f.crate(S, at=(11.6, D + .45), s=.62, turn=5, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 4.4), (-.2, 10.2), (12.5, D + .3))
    sign(S, 'carpenter', 4.62, D, .10)
    g.roofs(dormers=((3.0, 'main', D - 1.3), (9.9, 'main', D - 1.3)), chimneys=((6.9, 1.5, 7.75, 2.4),), win=None, side=(1.4, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
