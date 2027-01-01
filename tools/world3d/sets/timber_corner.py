"""The carpenter on a corner: the workshop in a long wing at the east end, the shop beside it behind the timber yard. After the approved carpenter (timber_yard.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   S S . j s . w # . . r p p . #     S stair  j s shelves  w staves   r ropes and tools  p planks on a rack
  1   S . . . . . . # . . . . . . #
  2   S . . C C . T # . . . . . . #     C counter   T the table of wooden weapons
  3   . . . . . . T # s . . . . . #
  4   . . . . . . . . B . . h h . #     B benches  h a wheel on the sawhorses
  5   # # # D # # # # B . . . . . #
  6    the timber yard # B . . . . p #
  7                    # B . . . . p #
  8                    # . c c b b . #     c chairs that wait for their seats
  9                    # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 15, 10, 6, 7
TY = building('timber_yard', (("own(S, 'sn_seeds', 8.32, .80, wear=OAK), ", ""), ("x, z = 11.72, 2.45", "x, z = 11.42, 2.45"), ("own(S, 'st_workbench', .78, 4.95, 'E', scale=1.05)", "own(S, 'st_workbench', .78, 6.25, 'E', scale=1.05)"), ("own(S, 'st_fletcher', .86, 7.30, 'E', tag='table', scale=.95)", "own(S, 'st_fletcher', .86, 8.15, 'E', tag='table', scale=.95)"), ("place('home_tool_wall', F + .52, .42, 4.95", "place('home_tool_wall', F + .52, .42, 6.25"),
                              ("bring('sn_tongs', F + .51, .10, 6.32", "bring('sn_tongs', F + .51, .10, 7.35"), ("'x', F, 6.02, 2.25, 30", "'x', F, 5.25, 2.1, 30"), ("own(S, 'sn_shelf_ropes', .80, 3.38, 'E', scale=(.66, 1, 1)", "own(S, 'sn_shelf_ropes', .80, 2.38, 'E', scale=(.66, 1, 1)"),
                              ("o.wall_lamp(S, 'x', 7.72, 1.55, 1.95, 28)", "None"), ("((1.55, 8.75, 160), (2.35, 8.82, 185))", "((2.45, 8.75, 160), (3.25, 8.82, 185))"), ("S.piece('chairs', (1, 8)", "S.piece('chairs', (2, 8)"), ("c.rug(11.5, 4.65, 1.2, 1.3", "c.rug(8.5, 4.35, 1.2, 1.0")))
UP = building('bow_corner', (("('z', 3, 6, 13, None, A), ('z', 5, 7, 13, 9, B_)", "('z', 3, 6, 14, None, A), ('z', 5, 7, 14, 9, B_)"), ("tint=(.62, .85, .52), by", "tint=(.95, .78, .42), by"), ("tint=(.90, .75, .45), by", "tint=(.55, .70, .95), by"), (", BG.staff((.9, fl + .92, 4.25), (2.3, fl + .92, 4.3), .022, BG.YEW)", "")))


def make(plan, preview):
    S = Set('timber_corner', W, D, 2, seed=487, storey=2.6, height=8.2, types=['carpenter', 'workshop'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [10.58, 1.9, 4.3], [8.0, .8, 4.6]
    g = House(S, W, D, north=2.5, ZB=ZB, wing=(XA, W), roof='slate', tint=(.78, .74, .70), wall='log', gable='boards', pitch=1.14, wpitch=1.04, door=(3.5, 'main'), shutter=(.80, .56, .30))
    g.wall('x', XA, 0, 5, 4, tint=(1.06, .98, .82), flush=True)
    g.stair()
    S.room('shop_floor', (1, 1, 6, 4), public=True), S.room('workshop', (8, 1, 13, 8))
    g.floor('planks', F, F, XA + .04, ZB - F, (.88, .70, .52)), g.floor('planks', XA + F, F, W - F, D - F, (.80, .62, .46))
    g.inside(tint=(1.06, .98, .82))
    with k.moved(S, -5, 0):
        TY.shop(S, g)
    with k.moved(S, 7, 0):
        TY.workshop(S, g)
    g.light((10.6, 7.2, 150), (10.6, 2.4, 110), (3.6, 3.4, 140))
    g.front(windows=(('z', D, 9.2, 1.5, 1.0, .0), ('z', D, 12.8, 1.5, 1.0, .0), ('x', W, 3.0, 1.1, .8, .2), ('x', W, 7.4, 1.1, .8, .2), ('z', ZB, 1.4, 1.0, .8, .1), ('z', ZB, 5.6, 1.1, .8, .1)), door_wood=(.95, .70, .46))
    with k.moved(S, -7, 0), part('base'):
        flat([(7.1, -.085, 9.9), (13.9, -.085, 9.9), (13.9, -.085, 6.05), (7.1, -.085, 6.05)], M.dirt.tinted(1.05, .92, .74)), fa.litter(9.0, 8.4, 1.8, 1.0, h=-.07, n=26, mat=TY.PINE)
    with part('front_wall'):
        for y, n in ((.10, 4), (.40, 3), (.70, 2)):
            for i in range(n):
                z = 9.0 + (i - (n - 1) / 2) * .34
                tube([(.4, y, z), (1.5, y + .01, z), (2.6, y, z)], .165, M.logs.tinted(.95, .86, .72), 9)
                lathe([(0, 0), (.155, 0), (.155, .008), (0, .008)], (2.61, y, z), M.oak.tinted(1.4, 1.12, .8), 9, rz=-90)
        place('home_plank_stack', 5.7, -.08, 8.9, 'S', scale=1.05), f.barrel(S, at=(6.45, 6.5), plan=False, h=-.06), f.bench(S, (0, 6), (1, 1), plan=False)
    greens((W + .28, 1.4), (W + .28, 8.4), (.2, 10.1))
    sign(S, 'carpenter', 4.62, ZB, .05)
    g.roofs(dormers=((3.4, 'main', ZB - 1.0),), chimneys=((6.4, .9, 7.3, 1.8),), win=(1.4, 1.1), side=(1.0, .9))
    UP.upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
