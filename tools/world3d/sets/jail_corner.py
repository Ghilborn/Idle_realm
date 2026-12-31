"""The jail on a corner: the guard room in a wing at the east end, the cells behind it, the warden in the west; the gallows in the angle by the street. After the approved jail (jail_block.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   r b . w . # s b | s b | s |     r shelf  b books  w wardrobe   s straw  b bucket
  1   . . . . . # . . | . . | . |
  2   . . d . . # . . | . . | . |     d desk
  3   . . d . . # = g = = g = = g     = bars  g a gate
  4   . . . . S . . . . . . . . #     S strongbox
  5   b . c . . # . . . . k k . #     b barrel  c chest   k stocks
  6   # # # # # # # # # # . # # #
  7   the yard        A . . . . #     A armour
  8                 T t . . . . #     T weapon rack  t table with cards
  9                 c . . . b . #     c chest  b bench
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 11
JB = building('jail_block', (("own(S, 'cr_chest', 11.05, 4.25", "own(S, 'cr_chest', 11.05, 2.45"), ("own(S, 'home_stocks', 4.68, 5.42", "own(S, 'home_stocks', 2.75, 5.42"), ("o.wall_lamp(S, 'x', 7.72, 3.3", "o.wall_lamp(S, 'x', 7.30, 3.3"), ("place('clock', 7.76, 1.35", "place('clock', 7.34, 1.35")))
TAN = k.ASH.tinted(1.50, 1.40, 1.22)


def make(plan, preview):
    S = Set('jail_corner', W, D, 1, seed=461, storey=2.6, height=4.6, types=['jail'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.preview_ = preview
    S.focal, S.view = [7.4, 1.9, 4.9], [6.4, .8, 4.8]
    g = Fort(S, W, D, TAN, north=2.5, tops=(3.35, 3.0), ZB=7, wing=(7, 13), door=(9.5, 'wing'))
    g.wall('z', 6, 7, 12, 10, look='stone', tint=(1.25, 1.18, 1.08)), g.wall('x', 5, 0, 6, 4, look='stone', tint=(1.25, 1.18, 1.08), flush=True)
    S.room('dungeon_cells', (6, 1, 11, 5)), S.room('office', (1, 1, 4, 5)), S.room('guard_room', (8, 7, 11, 9), public=True)
    g.floor('planks', F, F, 5.04, 6.72, (.66, .50, .40)), g.floor('flags', 5.30, F, W - F, 6.46, (.62, .57, .52)), g.floor('flags', 7 + F, 6.72, W - F, D - F, (.74, .66, .58))
    g.inside(look='stone', tint=(1.25, 1.18, 1.08), looks=(('z', 0, 5, 'panel', (1.0, .92, .80)), ('x', 0, 7, 'panel', (1.0, .92, .80))), posts=False)
    with k.moved(S, -7, 0):
        JB.warden(S, g)
    with k.moved(S, 5, 0):
        JB.cells(S, g)
    with part('in_furniture'):
        place('home_cell_grille', 12.32, 0, 3.32, 'S', (1.5, 1.4, 1.3), scale=(.70, 1.0, 1.0))
    with k.moved(S, 7, 0):
        JB.guards(S, g)
    g.light((6.3, 1.7, 75), (8.6, 1.7, 85), (11.0, 1.7, 75), (8.4, 4.6, 110), (2.6, 3.2, 130), (9.9, 8.2, 120))
    g.outside(slits=(('z', D, 11.6), ('x', W, 2.4), ('x', W, 4.8), ('x', W, 9.2), ('z', 7, 1.6), ('z', 7, 4.6)), piers=(('z', D, 7.35), ('z', D, 12.6), ('x', W, .35), ('x', W, 6.6), ('z', 7, .35)))
    with part('base'):
        flags(.05, 7.05, 6.95, D - .3, -.085, M.mortar.tinted(.66, .60, .52), (.86, .66))
    with part('front_wall'):
        place('gallows', 3.0, -.08, 8.95, 'S', (1.2, 1.1, 1.0), .95)
        f.barrel(S, at=(6.5, 7.6), plan=False, h=-.06), place('home_gibbet', 5.75, .15, 9.6, 'S', (1.4, 1.3, 1.2), .9)
        k.banner(11.45, 2.72, D + .05, .62, 1.5, sign=False)
    greens((W + .3, 2.2), (W + .3, 8.4), (.4, 10.6))
    sign(S, 'jail', 8.35, D, .0)
    g.roofs(chimneys=((2.4, .55, 3.4, 1.35),))
    if preview:
        g.preview()
    sun()
    return S


run(make)
