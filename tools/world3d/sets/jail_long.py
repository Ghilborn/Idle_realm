"""The long jail: one low stone block along the street. Three cells and their passage in the west, the guard room behind the door, the warden in the east; the gallows beside it. After the approved jail (jail_block.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8
  0   s b | s b | s . | # . . . . . # r b w #     s straw  b bucket   r shelf  b books  w wardrobe
  1   . . | . . | . . | # A . . . . # . . . #     A armour
  2   . . | . . | . . | # T t . . . # . d . #     T weapon rack  t table with cards   d desk
  3   = g = = g = = g = # c . . . b # . d . #     = bars  g a gate   c chest  b bench
  4   . . . . . . . . . . . . . . . . . . S #     S strongbox
  5   . . . . k k . . # . . . . . # b . c . #     k stocks   b barrel  c chest
  6   # # # # # # # # # # # D # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 19, 7
JB = building('jail_block', (("hung('home_key_board', 'S', 6.72, 1.95", "hung('home_key_board', 'S', 6.30, 1.95"), ("hung('home_t2_shield_wall', 'S', 6.72, 4.75", "hung('home_t2_shield_wall', 'S', 6.30, 4.75"), ("o.wall_lamp(S, 'z', 6.72, 3.0 + 1.15", "o.wall_lamp(S, 'z', 6.30, 3.0 + .35")))


def make(plan, preview):
    S = Set('jail_long', W, D, 1, seed=457, storey=2.6, height=4.6, types=['jail'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.preview_ = preview
    S.focal, S.view = [2.4, 1.9, 4.9], [9.0, .8, 3.6]
    g = Fort(S, W, D, JB.ASH, north=16.5, tops=(3.35, 3.35), ZB=D, wing=None, door=(11.5, 'main'))
    g.wall('x', 8, 0, 6, 4, look='stone', tint=(1.25, 1.18, 1.08), flush=True), g.wall('x', 14, 0, 6, 4, look='stone', tint=(1.25, 1.18, 1.08))
    S.room('dungeon_cells', (1, 1, 7, 5)), S.room('office', (15, 1, 17, 5)), S.room('guard_room', (9, 1, 13, 5), public=True)
    g.floor('flags', F, F, 8.04, D - F, (.62, .57, .52)), g.floor('flags', 8.30, F, 14.46, D - F, (.74, .66, .58)), g.floor('planks', 14.72, F, W - F, D - F, (.66, .50, .40))
    g.inside(look='stone', tint=(1.25, 1.18, 1.08), looks=(('z', 14.7, 19, 'panel', (1.0, .92, .80)),), posts=False)
    JB.cells(S, g)
    with part('in_furniture'):
        place('home_cell_grille', 7.48, 0, 3.32, 'S', (1.5, 1.4, 1.3), scale=(1.02, 1.0, 1.0)), S.piece('cell_bars', (7, 3), (1, 1), 'S')
    with k.moved(S, 7, 0):
        JB.warden(S, g)
    with k.moved(S, 8, -6):
        JB.guards(S, g)
    g.light((1.3, 1.7, 75), (3.6, 1.7, 85), (6.0, 1.7, 75), (3.4, 4.6, 110), (16.6, 3.2, 130), (11.4, 3.4, 130))
    g.outside(slits=(('z', D, 1.6), ('z', D, 4.4), ('z', D, 7.2), ('z', D, 14.4), ('z', D, 16.9), ('x', W, 2.2), ('x', W, 4.8)), piers=(('z', D, .35), ('z', D, 5.8), ('z', D, 13.0), ('x', W, .35), ('x', W, 6.6)))
    with part('base'):
        flags(1.2, D + .05, 7.4, D + 3.2, -.085, M.mortar.tinted(.62, .58, .54), (.86, .66))
    with part('front_wall'):
        place('gallows', 4.3, -.08, D + 1.75, 'S', (1.2, 1.1, 1.0), .95)
        f.barrel(S, at=(9.6, D + .5), plan=False, h=-.06), place('home_gibbet', 15.65, .15, D + .75, 'S', (1.4, 1.3, 1.2), .9)
        k.banner(13.0, 2.72, D + .05, .62, 1.5, sign=False)
    greens((W + .3, 1.6), (W + .3, 5.4), (.6, D + .4), (18.2, D + .4))
    sign(S, 'jail', 10.25, D, .0)
    g.roofs(chimneys=((16.4, .55, 17.4, 1.35),))
    if preview:
        g.preview()
    sun()
    return S


run(make)
