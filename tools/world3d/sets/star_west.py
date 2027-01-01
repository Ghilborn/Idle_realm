"""The mages' guild with a court: the hall with the circle of runes in a wing at the west end, the library and the laboratory along the back, the star finder in a wide court. After the approved guild (star_library.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 13
SL = building('star_library')


def upstairs(S, g):
    a, b = (.98, .94, 1.0), (.92, .96, 1.02)
    fl = g.attic(walls=(('x', 11, 0, 6, 3, a), ('z', 5, 0, 7, 4, b), ('x', 7, 5, 7, None, b)), looks=(('z', 11.6, 16, a), ('x', 5.6, 13, b)), tint=(1.0, .95, .92))
    with k.moved(S, -4, 0):
        SL.scriptorium(S, fl)
    SL.archmage(S, fl, 0), SL.study(S, fl)
    S.room('scriptorium', (1, 6, 6, 11), floor=1), S.room('bedroom', (12, 1, 14, 5), floor=1)


def make(plan, preview):
    S = Set('star_west', W, D, 2, seed=421, storey=2.6, height=9.0, types=['mages_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [4.25, 1.6, 8.75], [8.0, .8, 5.6]
    g = House(S, W, D, north=7.5, ZB=7, wing=(0, 8), roof='slate', tint=(1.0, .74, 1.02), wall='stone', stone=M.sandstone.tinted(1.30, 1.24, 1.22), gable='stone', pitch=1.08, wpitch=1.12, door=(4.5, 'wing'), shutter=None)
    g.wall('x', 11, 0, 6, 3, look='stone', tint=(1.40, 1.34, 1.30))
    g.stair()
    S.room('laboratory', (12, 1, 14, 5)), S.room('library', (1, 1, 10, 11), public=True)
    g.floor('planks', F, F, 11.46, 6.72, (.72, .54, .46)), g.floor('flags', 0+F, 6.82, 8 - F, D - F, (1.05, 1.0, 1.02)), g.floor('flags', 11.72, F, W - F, 6.72, (.92, .88, .90))
    g.inside(tint=(.98, .92, .92), looks=(('x', 3.0, 7, 'panel', (.86, .72, .70)), ('w', 6, 13, 'panel', (.86, .72, .70)), ('z', 11.7, 16, 'stone', (1.40, 1.34, 1.30))))
    SL.library(S, g), SL.laboratory(S, g)
    with k.moved(S, -4, 0):
        SL.rune_hall(S, g)
    g.light((2.4, 3.6, 90), (8.6, 3.4, 110), (2, 10.6, 90), (13.6, 3.2, 150))
    g.front(windows=(), door_wood=(.36, .34, .60), hood=False, door_w=1.3)
    with part('base'):
        flags(8.05, 7.05, W - .05, D - .6, -.085, M.mortar.tinted(.92, .88, .90), (.82, .64))
    with k.moved(S, -1.9, .9):
        SL.star_finder(S)
    with part('front_wall'):
        for ax, at, u in (('z', D, 1.6), ('z', D, 6.6), ('x', 8, 8.6), ('x', 8, 10.9), ('x', W, 2.0), ('x', W, 4.8), ('z', 7, 10.0), ('z', 7, 13.8)):
            k.lancet(ax, at, u, 1.05, 1.35, .62, level=.7)
        f.bench(S, (11, 7), (1, 1), plan=False), o.tub(15.3, 7.7, -.08, 1.05), o.tub(8.8, 12.0, -.08, 1.05)
    greens((W + .3, 1.8), (W + .3, 5.4), (15.6, 12.2), (11.4, 12.7), (.4, D + .3))
    sign(S, 'mages_guild', 2.7, D, .15)
    with part('front_wall'):
        for x in (g.DX - 1.15, g.DX + 1.15):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    with part('up_front'):
        for x, high in ((g.DX - .74, 1.0), (g.DX, 1.4), (g.DX + .74, 1.0)):
            k.lancet('z', D + .04, x, g.H + .75, high, .50, level=.75)
        k.lancet('x', W + .02, 3.5, g.H + .75, 1.3, .60, level=.7)
    g.roofs(chimneys=((12.0, .6, 13.0, 1.5),), win=None, side=None)
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
