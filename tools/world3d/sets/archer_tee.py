"""The rangers' guild with its range in the middle: a broad wing towards the street holds the archery range, the workshop and the captain's office lie across behind it. After the approved guild (arrow_lodge.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 17, 13
AL = building('arrow_lodge', (("((5, 6), 5.62, green)", "((7, 6), 7.62, green)"), ("for x in (2.62, 4.62):", "for x in (2.62, 6.72):"), ("own(S, 'home_t2_weapon_rack', 9.85, 6.42, 'S', h=fl, floor=1, tag='weapon_rack'), ", ""), ("'home_stove', 6.95, 6.55", "'home_stove', 9.35, 6.55"),
                              ("o.wall_lamp(S, 'z', 5.72, 7.2, fl + 1.5, 28)", "o.wall_lamp(S, 'z', 5.72, 6.75, fl + 1.5, 28)")))


def upstairs(S, g):
    a, b = (1.0, .92, .76), (.94, .96, .78)
    fl = g.attic(walls=(('x', 11, 0, 4, 3, a), ('z', 5, 2, 14, 7, b), ('x', 14, 5, 7, None, b)), looks=(('z', 11.6, 17, a), ('w', 5.6, 13, b)), tint=(1.0, .94, .80))
    with k.moved(S, 2, 0):
        AL.bunks(S, fl)
    AL.captain(S, fl, 1), AL.landing(S, fl)
    S.room('bunk_room', (3, 6, 12, 11), floor=1), S.room('bedroom', (12, 1, 15, 4), floor=1)


def make(plan, preview):
    S = Set('archer_tee', W, D, 2, seed=409, storey=2.6, height=8.8, types=['rangers_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [7.2, 2.0, 9.4], [8.8, .8, 5.8]
    g = House(S, W, D, north=5.5, ZB=7, wing=(2, 15), roof='shingle', tint=(.72, .84, .60), wall='board', gable='boards', pitch=1.0, door=(12.5, 'wing'), shutter=(.30, .44, .28))
    g.wall('x', 12, 0, 6, 3, tint=(1.0, .92, .78)), g.wall('z', 6, 2, 14, 11, look='panel', tint=(1.0, .82, .64))
    g.stair()
    S.room('office', (13, 1, 15, 5)), S.room('workshop', (1, 1, 11, 5)), S.room('archery_range', (3, 7, 13, 11), public=True)
    g.floor('planks', F, F, W - F, 6.72, (.90, .70, .52)), g.floor('planks', 2+F, 6.72, 15 - F, D - F, (.90, .70, .52))
    g.inside(look='panel', tint=(1.0, .82, .64), looks=(('z', 12.7, 17, 'plaster', (1.0, .92, .78)),))
    with k.moved(S, 2, 0):
        AL.archery(S, g)
    AL.workshop(S, g), AL.office(S, g)
    g.light((3.0, 3.0, 120), (6.8, 3.0, 170), (4.6, 9.4, 100), (14.6, 3.4, 130))
    g.front(windows=(('z', D, 4.2, 1.3, .9, .0), ('z', D, 7.6, 1.3, .9, .0), ('x', 15, 9.8, 1.3, .9, .0), ('x', W, 2.1, .9, .8, .0), ('x', W, 4.9, .9, .8, .0)), door_wood=(.40, .44, .26), hood=False, door_w=1.2)
    with part('front_wall'):
        o.log_pile(S, 15.4, 7.35, 1.2) if hasattr(o, 'log_pile') else o.tub(16.2, 7.7, -.08, 1.05)
        place('archery_target', .95, -.08, 7.9, 'S', scale=.95), o.tub(15.6, 7.65, -.08, 1.0)
        for x in (11.35, 13.65):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    with part('up_front'):
        AL.antlers(8.5, 5.15, D + .10, s=1.5)
    greens((W + .3, 1.8), (W + .3, 5.4), (.4, 9.9), (15.9, 9.6), (3.5, D + .3), (7.4, D + .3))
    sign(S, 'rangers_guild', 10.1, D, .15)
    g.roofs(chimneys=((13.2, .6, 14.2, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
