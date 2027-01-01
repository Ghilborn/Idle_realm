"""The fishmonger on a corner: the shop with its hatch in the wing at the west end, the store along the back, the boat in the angle. After the approved fishmonger (fish_hatch.py).

      0 1 2 3 4 5 6 7 8 9 0 1
  0   T . t t c c # b . r s #     T table  t tubs of fish  c the cleaning station   b barrels  r ropes  s sacks
  1   T . . . . . # . . . . #
  2   . . . . . . # n . . . #     n nets
  3   . . . . . . . . . . . #
  4   . C C C C . # x . c . #     C counter   x crates  c chest
  5   . . . . . . # # # # # #
  6   b . . . . t #                 b barrels  t a tub
  7   b . . f f b #   the boat      f fish on ice, at the hatch
  8   # D # h h h h
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB = 12, 9, 6
FH = building('fish_hatch', (("f.crate(S, (9, 2), at=(10.32, 2.98), s=.62, turn=5)", "None"), ("own(S, 'sn_shelf_ropes', 2.60, .80, wear=OAK)", "S.north is None and own(S, 'sn_shelf_ropes', 2.60, .80, wear=OAK)"), ("smoke_rail(F + .16, 2.0, 4.3)", "smoke_rail(F - .42, 1.2, 2.8)"), ("o.wall_lamp(S, 'x', F, 1.35, 1.95, 28)", "o.wall_lamp(S, 'x', F - .58, 4.55, 1.95, 28)"), ("bring('out_net_pile', 1.02", "bring('out_net_pile', .92"), ("'x', 4.72, 1.2, 1.95", "'x', 4.30, 2.6, 1.95")))
WHITE = M.planks_old.tinted(1.25, 1.22, 1.12)


def make(plan, preview):
    S = Set('fish_corner', W, D, 1, seed=449, storey=2.6, height=7.0, types=['fishmonger'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.6, 1.9, 4.4], [6.0, .8, 4.6]
    g = House(S, W, D, north=9.0, ZB=ZB, wing=(0, 7), roof='slate', tint=(.70, .82, .94), wall='board', wood=WHITE, gable='boards', pitch=1.02, door=(1.5, 'wing'), shutter=(.30, .48, .62))
    g.wall('x', 6, 0, 5, 3, look='panel', tint=(.94, 1.0, 1.0))
    S.room('storeroom', (7, 1, 10, 4)), S.room('fish_stall', (1, 1, 5, 7), public=True)
    g.floor('flags', F, F, W - F, 5.72, (.72, .74, .74)), g.floor('flags', F, 5.72, 7 - F, D - F, (.72, .74, .74))
    g.inside(tint=(.94, 1.0, 1.0))
    with k.moved(S, -4, 0):
        FH.shop(S, g)
    with k.moved(S, 7, 0):
        FH.store(S, g)
    with part('in_furniture'):
        S.north is None and own(S, 'home_barrel_flour', 11.15, .80, scale=1.05), f.sack(S, (10, 2), at=(11.2, 2.2), s=1.0)
    g.light((3.6, 6.6, 150), (3.4, 1.6, 110), (9.2, 2.8, 130))
    g.front(windows=(('x', 7, 7.4, 1.0, .9, .1), ('x', W, 3.0, 1.1, .8, .1), ('z', ZB, 9.4, 1.3, .8, .2)), door_wood=(.40, .56, .70), hood=False, open_=(('z', D, 2.8, 6.4, .96, 2.24),))
    TR = building('trader_yard')
    TR.awning(2.85, 6.35, D + .02, D + 1.35, 2.62, 2.12, (.36, .46, .72))
    with part('base'):
        flat([(7.05, -.08, 9.2), (W - .05, -.08, 9.2), (W - .05, -.08, ZB + .05), (7.05, -.08, ZB + .05)], M.pebbles.tinted(.86, .80, .70))
    with part('front_wall'):
        place('row_boat', 9.7, -.08, 7.75, -12, scale=1.0)
        f.barrel(S, at=(7.5, 6.52), plan=False, h=-.06), f.crate(S, at=(11.4, 6.55), s=.62, turn=10, plan=False, h=-.06)
        beam((2.8, .98, D + .06), (6.4, .98, D + .06), .34, .08, FH.OAK, sag=0)
        for i in range(9):
            FH.fish(3.05 + i * .39, 1.07, D + .08, .40, 78 + R.uniform(-10, 10))
        f.crate(S, at=(6.75, D + .45), s=.56, turn=8, plan=False, h=-.06)
    greens((W + .28, 1.6), (W + .28, 5.4), (7.3, 9.1))
    sign(S, 'fishmonger', 2.35, D, .60)
    g.roofs(chimneys=((10.4, 1.0, 11.2, 1.8),), win=(1.1, 1.0), side=(.9, .9))
    if preview:
        g.preview()
    sun()
    return S


run(make)
