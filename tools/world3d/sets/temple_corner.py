"""The corner temple, one floor: the nave of the approved temple (light_temple.py) at the east end, one arm to the west with the sacristy and the priest's room, a garden with a saint in the angle.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   b b n # j w # b A A A b . #     b the priest's bed   j shelf  w robes   A altar   b banners, candles
  1   b b . # . . # l . . . l . #     l tall lights
  2   . . . # . . # . . . . . . #
  3   d . . . . . . . . . . . . #     d desk
  4   s . . # . c # r . . . . . #     c chest   r the lectern
  5   # # # # # # # . . . . . . #
  7     garden        h . . . . #     h the shrine of candles
  8                   . p p . p p     p pews, a way between them
 14                   f . . . . #     f the font
 16                   # # D # # #
"""
import math, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, sign  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 13, 18, 6, 6
LT = building('light_temple')
STONE, PALE, OAK = LT.STONE, LT.PALE, LT.OAK


def rooms(S):
    LT.priest(S, None)
    with part('in_furniture'):
        own(S, 'sn_shelf_cloth', 4.42, .80, wear=OAK, tag='shelf'), own(S, 'home_wardrobe', 5.42, .66, scale=.84), own(S, 'cr_chest', 5.35, 4.55, 'W', tag='chest'), own(S, 'home_washstand', 4.15, 4.75, 'E', scale=.76)
    with part('in_props'):
        o.wall_lamp(S, 'x', 3.72, 2.0, 2.0, 28), c.rug(4.75, 2.7, 1.0, 1.7, tint=(.46, .30, .30), edge=(.34, .26, .14))


def facade(S, g):
    m = g.DX
    with part('front_wall'):
        for z in (2.6, 5.2, 7.7, 10.0, 12.3, 14.6):
            k.lancet('x', W, z, 1.15, 1.75, .72, level=.8)
        for z in (3.9, 6.45, 8.85, 11.15, 13.45, 16.6):
            k.buttress('x', W, z, 2.75, mat=STONE)
        for x in (1.5, 4.6):
            k.lancet('z', ZB, x, 1.2, 1.45, .62, level=.7)
        for x in (m - 2.15, m + 2.15):
            k.lancet('z', D, x, 1.15, 1.6, .62, level=.7)
        for s in (-1, 1):                                                          # the portal: pale jambs and a pointed arch
            for i in range(6):
                obox((m + s * .86, .18 + i * .38, D + .06), (.36 + .08 * (i % 2), .365, .36), PALE)
        k.arch('z', D + .14, m, 2.22, .72, mat=PALE, n=11, w=.32, d=.36)
        flat([(m - .7, 2.2, D + .03), (m + .7, 2.2, D + .03), (m + .5, 2.75, D + .03), (m, 3.05, D + .03), (m - .5, 2.75, D + .03)], M.beam)
        for x in (m - 1.40, m + 1.40):
            c.lantern(S, x, 1.65, D + .32, 70, 1.2, hang=.35)
    with part('up_front'):
        for x, high in ((m - .72, 1.0), (m, 1.45), (m + .72, 1.0)):
            k.lancet('z', D + .04, x, g.H + .55, high, .50, level=.8)
        k.lancet('x', W + .02, 3.0, g.H + .75, 1.35, .60, level=.6)
    with part('base'):
        flags(m - 2.1, D + .1, m + 2.1, D + 2.6, -.055, M.mortar.tinted(1.0, .92, .80), (.80, .62)), o.steps(m - 1.3, m + 1.3, D + .45, .05, 1, .55, PALE)
        flags(1.2, ZB + 1.6, 4.9, 11.2, -.075, M.mortar.tinted(.92, .84, .72), (.70, .56))        # the garden: a paved round with the saint, clipped green
        lathe([(0, 0), (.62, 0), (.62, .22), (.48, .28), (0, .28)], (3.05, -.08, 9.3), PALE, 10), place('statue_scholar', 3.05, .20, 9.3, 'S', scale=.80)
        for x, z in ((1.0, 7.4), (5.1, 7.4), (1.0, 11.4), (5.1, 11.4), (2.2, 11.9), (3.9, 11.9), (W + .7, 1.2)):
            o.foliage(x, .16, z, .34, 26, M.leaves)
        for x in (m - 2.4, m + 2.4):
            o.tub(x, D + .55, -.06, 1.1)
    sign(S, 'temple', m + 2.7, D, .25)


def make(plan, preview):
    S = Set('temple_corner', W, D, 1, seed=313, storey=3.1, height=10.6, types=['temple'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [9.5, 2.2, 1.9], [7.4, .8, 8.0]
    g = House(S, W, D, north=7.5, ZB=ZB, wing=(XA, W), H=3.1, roof='tile', tint=(.96, .82, .72), wall='stone', stone=STONE, gable='stone', pitch=1.10, wpitch=1.12, door=(9.5, 'wing'), shutter=None)
    pale = (1.5, 1.42, 1.28)
    g.wall('x', 3, 0, 5, 3, look='plaster', tint=(1.0, .96, .88)), g.wall('x', 6, 0, 5, 3, look='stone', tint=pale)
    S.room('bedroom', (1, 1, 2, 4)), S.room('sacristy', (4, 1, 5, 4)), S.room('nave', (7, 1, 11, 16), public=True)
    g.floor('planks', F, F, 3.46, ZB - F, (.80, .62, .48)), g.floor('planks', 3.72, F, 6.46, ZB - F, (.80, .62, .48)), g.floor('marble', 6.72, F, W - F, ZB - F, (.95, .88, .76)), g.floor('marble', XA + F, ZB - F + .10, W - F, D - F, (.95, .88, .76))
    g.inside(look='stone', tint=pale, looks=(('x', 0, 6, 'plaster', (1.0, .96, .88)), ('z', 0, 6.4, 'plaster', (1.0, .96, .88))), posts=False)
    with k.moved(S, 3, 0):
        LT.nave(S, g)
    rooms(S)
    g.light((9.4, 4.2, 110), (9.4, 9.0, 120), (9.4, 13.6, 130), (4.8, 2.8, 100), (1.7, 3.0, 90))
    g.front(windows=(), door_wood=(.40, .34, .34), hood=False, door_w=1.4)
    facade(S, g)
    g.roofs(win=None, side=None)
    LT.bell(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
