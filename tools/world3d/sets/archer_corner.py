"""The rangers' guild on a corner: the archery range in the wing at the east end, the bow maker's workshop and the captain's office behind it, targets for practice in the open angle. After the approved guild (arrow_lodge.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402

models_.LESS.update(lantern_wall=.3, fine_crates=.35, bed=.6, chest=.6, chair=.6, bookshelf=.6, home_t2_bow_table=.7, home_t2_weapon_rack=.75, home_wood_table=.6, stool=.6)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 17, 13
AL = building('arrow_lodge', (("((5, 6), 5.62, green)", "((7, 6), 7.62, green)"), ("for x in (2.62, 4.62):", "for x in (2.62, 6.72):"), ("own(S, 'home_t2_weapon_rack', 9.85, 6.42, 'S', h=fl, floor=1, tag='weapon_rack'), ", ""), ("'home_stove', 6.95, 6.55", "'home_stove', 9.35, 6.55"),
                              ("o.wall_lamp(S, 'z', 5.72, 7.2, fl + 1.5, 28)", "o.wall_lamp(S, 'z', 5.72, 6.75, fl + 1.5, 28)"), ("own(S, 'fine_bench', 5.55, 7.42, 'S', tag='bench'), ", "")))


def upstairs(S, g):
    a, b = (1.0, .92, .76), (.94, .96, .78)
    fl = g.attic(walls=(('x', 11, 0, 4, 3, a), ('z', 5, 4, 16, 9, b)), looks=(('z', 11.6, 17, a), ('w', 5.6, 13, b)), tint=(1.0, .94, .80))
    with k.moved(S, 4, 0):
        AL.bunks(S, fl)
    AL.captain(S, fl, 1), AL.landing(S, fl)
    S.room('bunk_room', (5, 6, 14, 11), floor=1), S.room('bedroom', (12, 1, 15, 4), floor=1)


def make(plan, preview):
    S = Set('archer_corner', W, D, 2, seed=401, storey=2.6, height=8.8, types=['rangers_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [9.2, 2.0, 9.4], [8.8, .8, 5.8]
    g = House(S, W, D, north=5.5, ZB=7, wing=(4, 17), roof='thatch', tint=M.thatch.tinted(.80, .72, .56), wall='log', gable='boards', pitch=1.0, door=(14.5, 'wing'), shutter=(.30, .44, .28))
    g.wall('x', 12, 0, 6, 3, tint=(1.0, .92, .78)), g.wall('z', 6, 4, 16, 10, look='panel', tint=(1.0, .82, .64))
    g.stair()
    S.room('office', (13, 1, 15, 5)), S.room('workshop', (1, 1, 11, 5)), S.room('archery_range', (5, 7, 15, 11), public=True)
    g.floor('planks', F, F, W - F, 6.72, (.90, .70, .52)), g.floor('planks', 4+F, 6.72, 17 - F, D - F, (.90, .70, .52))
    g.inside(look='panel', tint=(1.0, .82, .64), looks=(('z', 12.7, 17, 'plaster', (1.0, .92, .78)),))
    with k.moved(S, 4, 0):
        AL.archery(S, g)
    AL.workshop(S, g), AL.office(S, g)
    g.light((3.0, 3.0, 120), (6.8, 3.0, 170), (6.6, 9.4, 100), (14.6, 3.4, 130))
    g.front(windows=(('z', D, 6.4, 1.3, .9, .0), ('z', D, 10.2, 1.3, .9, .0), ('z', 7, 2.0, 1.1, .9, .0), ('x', W, 2.1, .9, .8, .0), ('x', W, 4.9, .9, .8, .0), ('x', W, 9.6, 1.3, .9, .0)), door_wood=(.40, .44, .26), hood=False, door_w=1.2)
    with part('base'):
        flat([(.2, -.06, 12.4), (3.8, -.06, 12.4), (3.8, -.06, 7.3), (.2, -.06, 7.3)], M.dirt.tinted(.8, .70, .56))
    with part('front_wall'):
        place('archery_target', 1.3, -.08, 7.9, 'S', scale=.95), place('archery_target', 2.7, -.08, 7.9, 'S', scale=.95)
        o.tub(3.55, 7.65, -.08, 1.0), f.bench(S, (1, 11), (1, 1), plan=False)
        for x in (13.35, 15.65):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    with part('up_front'):
        AL.antlers(10.5, 5.15, D + .10, s=1.5)
    greens((W + .3, 1.8), (W + .3, 8.4), (.3, 12.9), (5.4, D + .3), (9.4, D + .3))
    sign(S, 'rangers_guild', 12.2, D, .15)
    g.roofs(chimneys=((13.2, .6, 14.2, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
