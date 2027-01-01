"""The brothel under one great roof, its long side to the street: stage, bar and gambling tables on the left, the counting room and the doorman's room on the right. After the approved one (dance_hall.py).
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
HX = building('dance_hall', (("fl = g.attic(walls=(('x', 7, 0, 2, 2, b), ('x', 7, 2, 6, 4, a), ('z', 3, 7, 12, None, a), ('z', 5, 0, 7, 4, a)), looks=(('z', 7.6, 13, b), ('x', 5.6, 11, a)), tint=(1.04, .92, .80))", "fl = g.fl"), ("S.room('boudoir', (8, 4, 11, 5), floor=1)", "S.room('boudoir', (8, 4, 11, 9), floor=1)")))


def doorman(S, g):
    """The doorman's room by the street: a bed, his chest, clubs on the wall."""
    with part('in_furniture'):
        bed(S, (11, 6), (1, 2), 12.05, 8.05, tint=(.46, .30, .40)), f.chest(S, (11, 9), 'W', 0, 0, (.2, .1)), f.stool(S, (10, 7), 0, 0, (-.1, -.3))
    with part('in_props'):
        o.wall_lamp(S, 'z', 6.72, 11.6, 2.0, 26), c.rug(10.8, 8.8, 1.2, 1.5, tint=(.30, .16, .16), edge=(.26, .20, .14))


def upstairs(S, g):
    a, b = (1.12, .80, .74), (.84, .88, 1.0)
    g.fl = fl = g.attic(walls=(('x', 7, 0, 2, 2, b), ('x', 7, 2, 6, 4, a), ('x', 7, 6, 10, None, a), ('z', 3, 7, 12, None, a), ('z', 5, 0, 7, 4, a)), looks=(('z', 7.6, 13, b), ('x', 5.6, 11, a)), tint=(1.04, .92, .80))
    HX.upstairs(S, g)
    with part('up_in_furniture'):
        own(S, 'home_armchair', 9.0, 8.3, 'E', h=fl, floor=1, tint=(1.25, .75, .72)), own(S, 'home_potted_tree', 11.9, 9.2, h=fl, floor=1, scale=.85), own(S, 'home_wood_table', 10.5, 8.3, 'S', h=fl, floor=1, tag='table', scale=.7)
    with part('up_in_props'):
        c.rug(10.0, 8.2, 2.6, 1.7, fl + .015, (.62, .18, .22), HX.GOLD), o.wall_lamp(S, 'x', 7.72, 7.4, fl + 1.5, 26), lamp('B', (10.0, fl + 1.9, 7.8), 85, CANDLE, .8, note=False)


def make(plan, preview):
    S = Set('dance_long', W, D, 2, seed=577, storey=2.6, height=8.9, types=['brothel'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [2.45, 2.0, 4.95], [6.4, .8, 5.0]
    g = House(S, W, D, north=2.5, roof='shingle', tint=(.72, .46, .50), wall='lime', lime=M.plaster.tinted(1.55, 1.02, 1.10), gable='framed', pitch=.92, door=(3.5, 'main'), shutter=(.42, .18, .26))
    g.wall('x', 9, 0, 6, 4, look='panel', tint=(.74, .46, .46)), g.wall('z', 6, 9, 12, None, look='panel', tint=(.74, .46, .46)), g.wall('x', 9, 6, 10, 8, look='panel', tint=(.74, .46, .46))
    g.stair()
    S.room('counting_room', (10, 1, 11, 5)), S.room('parlour', (1, 1, 8, 9), public=True), S.room('bedroom', (10, 7, 11, 9))
    g.floor('planks', F, F, 9.46, D - F, (.62, .42, .35)), g.floor('planks', 9.72, F, W - F, D - F, (.58, .46, .38))
    g.inside(tint=(.56, .30, .40), looks=(('x', 3.0, 11, 'panel', (.74, .46, .46)), ('z', 9.7, 13, 'plaster', (.86, .74, .62))))
    HX.hall(S, g), HX.den(S, g), doorman(S, g)
    g.light((3.4, 2.6, 70), (3.4, 8.4, 75), (6.6, 6.6, 60), (11.2, 3.2, 100), (11.2, 8.4, 85))
    g.front(windows=(('z', D, 1.35, 1.1, 1.0, .2), ('z', D, 6.2, 1.5, 1.0, .2), ('z', D, 11.0, 1.1, .9, .2), ('x', W, 2.2, 1.0, .8, .3), ('x', W, 4.9, 1.0, .8, .3), ('x', W, 8.6, 1.0, .8, .3)), door_wood=(.56, .22, .22))
    with part('front_wall'):
        for x in (2.35, 4.65):
            y = 1.62
            lathe([(0, 0), (.10, .02), (.19, .16), (.19, .30), (.10, .44), (0, .46)], (x, y, D + .42), M.cloth.tinted(1.2, .26, .20), 9), beam((x, y + .52, D), (x, y + .52, D + .48), .05, .05, M.iron, sag=0)
            lamp('B', (x, y + .1, D + .55), 55, (1.0, .30, .18), .16, note=False)
        f.bench(S, (8, D), (1, 1), plan=False), f.barrel(S, at=(12.5, D + .5), plan=False, h=-.06), o.tub(9.5, D + .5, -.08, 1.0)
    greens((W + .28, 1.6), (W + .28, 6.8), (-.2, D + .3))
    sign(S, 'brothel', 7.6, D, .15)
    g.roofs(dormers=((2.6, 'main', D - 1.4), (6.4, 'main', D - 1.4), (10.2, 'main', D - 1.4)), chimneys=((7.95, .6, 8.95, 1.5),), win=None, side=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
