"""The long fishmonger: one board house along the street, the shop with its hatch in the west, the store with the smoked fish in the east. After the approved fishmonger (fish_hatch.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   T . t t c c . . # b . r #     T table  t tubs of fish  c the cleaning station   b barrels  r ropes
  1   T . . . . . . . # . . . #
  2   . . . . . . k . # n . . #     k crate   n nets
  3   . . . . . . . . . . . . #
  4   . C C C C . . . # x . c #     C counter   x crates  c chest
  5   b . . . . . t . # . . . #     b barrels  t a tub
  6   b . . f f . b . # . . . #     f fish on ice, at the hatch
  7   # D # h h h h # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 8
FH = building('fish_hatch', (("smoke_rail(F + .16, 2.0, 4.3)", "smoke_rail(F + .16, 1.2, 2.8)"), ("8.55, 7.35, 'S', scale=(1.35", "8.55, 6.45, 'S', scale=(1.35"), ("(4, 6), at=(4.72, 6.30)", "(4, 5), at=(4.72, 5.45)"), ("at=(4.70, 6.98)", "at=(4.70, 6.13)"), ("at=(4.72, 6.62), h=.84", "at=(4.72, 5.78), h=.84"), ("tub(S, (9, 6), 10.25, 6.45)", "tub(S, (9, 5), 10.25, 5.55)"), ("at=(10.32, 7.35)", "at=(10.32, 6.45)"),
                             ("'x', 4.30, 7.6, 1.95", "'x', 4.30, 6.9, 1.95"), ("'x', 4.72, 1.2, 1.95", "'x', 4.30, 2.6, 1.95")))
BLUE = M.planks_old.tinted(1.06, .72, .52)


def make(plan, preview):
    S = Set('fish_long', W, D, 1, seed=443, storey=2.6, height=6.4, types=['fishmonger'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.6, 1.9, 4.4], [6.2, .8, 4.0]
    g = House(S, W, D, north=9.5, roof='shingle', tint=(.88, .72, .58), wall='board', wood=BLUE, gable='boards', pitch=.98, door=(1.5, 'main'), shutter=(.90, .88, .80))
    g.wall('x', 8, 0, 7, 3, look='panel', tint=(.94, 1.0, 1.0), flush=True)
    S.room('storeroom', (9, 1, 11, 6)), S.room('fish_stall', (1, 1, 7, 6), public=True)
    g.floor('flags', F, F, W - F, D - F, (.72, .74, .74))
    g.inside(tint=(.94, 1.0, 1.0))
    with k.moved(S, -4, 0):
        FH.shop(S, g)
    with k.moved(S, 8, 0):
        FH.store(S, g)
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 7.35, .80, wear=FH.OAK), f.barrel(S, (8, 6), at=(9.0, 6.6)), own(S, 'home_parcels', 11.6, 6.35, 'W')
    with part('in_props'):
        o.wall_lamp(S, 'x', 8 + F, 5.6, 1.95, 28)
    g.light((3.6, 5.8, 150), (3.4, 1.6, 110), (10.4, 3.4, 130))
    g.front(windows=(('z', D, 9.3, 1.1, .8, .1), ('z', D, 11.4, 1.1, .8, .1), ('x', W, 2.4, 1.0, .9, .1), ('x', W, 5.6, 1.0, .9, .1)), door_wood=(.72, .50, .38), open_=(('z', D, 2.8, 6.4, .96, 2.24),))
    TR = building('trader_yard')
    TR.awning(2.85, 6.35, D + .02, D + 1.35, 2.62, 2.12, (.66, .30, .26))
    with part('front_wall'):
        place('row_boat', W + 1.0, -.08, 4.6, 96, scale=1.0), f.crate(S, at=(8.0, D + .45), s=.62, turn=10, plan=False, h=-.06), f.barrel(S, at=(7.2, D + .45), s=.95, plan=False, h=-.06), f.barrel(S, at=(12.4, D + .45), s=.9, plan=False, h=-.06)
        beam((2.8, .98, D + .06), (6.4, .98, D + .06), .34, .08, FH.OAK, sag=0)
        for i in range(9):
            FH.fish(3.05 + i * .39, 1.07, D + .08, .40, 78 + R.uniform(-10, 10))
    greens((W + .28, .8), (W + .28, 7.4), (10.4, D + .3))
    sign(S, 'fishmonger', 2.35, D, .60)
    g.roofs(chimneys=((11.2, 1.2, 12.0, 2.0),), win=None, side=(1.0, .9))
    if preview:
        g.preview()
    sun()
    return S


run(make)
