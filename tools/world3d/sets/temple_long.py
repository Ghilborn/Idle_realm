"""The long temple, one floor: a plain nave of pale stone, broadside to the street, the altar at its west end, the bell over the door. The sacristy and the priest's room lie behind the altar. After the approved temple (light_temple.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   b b n # c . . . . . . . . . . #     b the priest's bed   c the shrine of candles
  1   b b . . . . p . p . p . . . . #     p pews, a way between them
  2   d . . # . . p . p . p . . . g #     d desk   g a saint in stone
  3   # # # # A l . . . . . . . . . #     A altar   l lectern
  4   j . . # . . . . . . . . . . . #     j shelf
  5   w . . # . . p . p . p . . . . #     w robes
  6   k . . . . . p . p . p . . . f #     k chest   f the font
  7   # # # # # # # # # # # # D # # #
"""
import math, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, sign  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 8
LT = building('light_temple')
STONE, PALE, OAK, BLUE = LT.STONE, LT.PALE, LT.OAK, LT.BLUE
XW = 3.72                                   # the face of the wall behind the altar
MID = 3.92                                  # the middle of the nave


def nave(S):
    with part('in_floor'):
        for i, (e, y) in enumerate(((1.55, .17), (1.12, .34))):                    # two steps of pale stone
            box(XW, 0, MID - 1.75 + i * .42, XW + e, y, MID + 1.75 - i * .42, PALE.tinted(.92, .92, .92))
    with part('in_furniture'):
        place('home_altar', XW + .62, .34, MID, 'E', scale=1.05), S.piece('altar', (4, 3), (1, 2), 'E')
        for z in (MID - 1.22, MID + 1.22):
            place('floor_light', XW + .75, .34, z, scale=.95)
        for x in (7.1, 9.1, 11.1):
            for z in (1.85, 6.0):
                own(S, 'fine_bench', x, z, 'W', scale=(1.06, 1.0, 1.0), tag='pew', tint=(1.15, .95, .85))
        own(S, 'home_lectern', 6.0, 5.55, 'E', scale=1.0), place('statue_scholar', 14.85, 0, 2.3, 'W', scale=.74), S.piece('statue', (14, 2), (1, 1), 'W')
        for i in range(3):                                                         # the shrine: three steps of candles under a blue hanging
            box(5.35 + .12 * i, 0, F, 6.65 - .12 * i, .30 + i * .24, 1.22 - i * .28, OAK)
        S.piece('candle_stand', (5, 0), (2, 1), 'S')
        with k.moved(S, 10, -8):
            lathe([(0, 0), (.34, 0), (.36, .08), (.18, .16), (.15, .52), (.38, .72), (.44, .92), (.36, .92), (.32, .80), (0, .76)], (4.65, 0, 14.35), PALE, 10)
            lathe([(0, 0), (.33, 0)], (4.65, .85, 14.35), M.glass.tinted(.5, .8, 1.0), 10)
            S.piece('font', (4, 14), (1, 1), 'W')
        own(S, 'home_potted_tree', 14.9, .85, scale=.95), own(S, 'home_sideboard', 9.1, .72, 'S', scale=.86, tag='table')
    with part('in_props'):
        for i in range(3):
            for j in range(4 - i):
                c.candle(S, 5.60 + .16 * i + j * .24, .30 + i * .24, 1.06 - i * .28, 26 if j == 1 else 0, tall=.10 + .04 * (j % 2))
        c.picture('z', F + .02, 6.0, 1.95, .95, 1.35, M.cloth.tinted(*BLUE))
        for z in (MID - 1.35, MID + 1.35):
            k.banner(XW + .06, 2.95, z, .80, 1.9, BLUE, sign=False, turn='E')
        for z in (MID - .4, MID + .4):
            c.candle(S, XW + .6, 1.34, z, 40, tall=.2)
        c.rug(9.7, MID, 8.2, 1.05, tint=(.24, .32, .56), edge=(.62, .50, .22)), S.piece('carpet', (6, 3), (8, 1))
        for x in (7.6, 12.4):
            k.chandelier(S, x, 2.95, MID, r=.70, power=100, chain=.4)
        lamp('A', (XW + 1.4, 2.2, MID), 340, CANDLE, .3)
        for x in (6.4, 11.2) + ((13.9,) if S.north is None else ()):
            o.wall_lamp(S, 'z', F, x, 2.05, 28)


def rooms(S):
    with part('in_furniture'):
        bed(S, (0, 0), (2, 2), 1.10, 1.32, tint=(.62, .72, 1.0), by=(.98, .95, 1.16)), own(S, 'home_nightstand', 2.32, .64), own(S, 'home_washstand', .78, 2.72, 'E', scale=.76)
        own(S, 'sn_shelf_cloth', .80, 5.0, 'E', wear=OAK, tag='shelf'), own(S, 'home_wardrobe', 2.55, 4.42, 'S', scale=.88), own(S, 'cr_chest', .85, 6.55, 'E', tag='chest')
    with part('in_props'):
        c.candle(S, 2.32, .60, .64, 26), o.wall_lamp(S, 'x', F, 2.35, 1.95, 26), o.wall_lamp(S, 'x', F, 5.95, 1.95, 28), c.rug(2.0, 5.8, 1.3, 1.4, tint=(.46, .30, .30), edge=(.34, .26, .14))


def facade(S, g):
    m = g.DX
    with part('front_wall'):
        for x in (4.9, 7.2, 9.5):
            k.lancet('z', D, x, 1.15, 1.75, .72, level=.8)
        for x in (3.75, 6.05, 8.35, 10.65):
            k.buttress('z', D, x, 2.75, mat=STONE)
        k.lancet('z', D, 1.9, 1.2, 1.45, .62, level=.7), k.lancet('z', D, 14.75, 1.15, 1.6, .62, level=.7)
        for z in (2.2, 5.6):
            k.lancet('x', W, z, 1.15, 1.75, .72, level=.8)
        for s in (-1, 1):                                                          # the portal: pale jambs and a pointed arch
            for i in range(6):
                obox((m + s * .86, .18 + i * .38, D + .06), (.36 + .08 * (i % 2), .365, .36), PALE)
        k.arch('z', D + .14, m, 2.22, .72, mat=PALE, n=11, w=.32, d=.36)
        flat([(m - .7, 2.2, D + .03), (m + .7, 2.2, D + .03), (m + .5, 2.75, D + .03), (m, 3.05, D + .03), (m - .5, 2.75, D + .03)], M.beam)
        for x in (m - 1.40, m + 1.40):
            c.lantern(S, x, 1.65, D + .32, 70, 1.2, hang=.35)
    with part('up_front'):
        for z, high in ((D / 2 - .72, 1.0), (D / 2, 1.45), (D / 2 + .72, 1.0)):
            k.lancet('x', W + .02, z, g.H + .75, high, .50, level=.7)
    with part('base'):
        flags(m - 2.1, D + .1, m + 2.1, D + 2.2, -.055, M.mortar.tinted(1.0, .92, .80), (.80, .62)), o.steps(m - 1.3, m + 1.3, D + .45, .05, 1, .55, PALE)
        for x, z in ((2.6, D + .8), (6.05, D + 1.0), (9.0, D + .9), (W + .8, 1.0), (W + .8, 4.0)):
            o.foliage(x, .16, z, .34, 26, M.leaves)
        for x in (m - 2.3, m + 2.3):
            o.tub(x, D + .55, -.06, 1.1)
    sign(S, 'temple', m + 2.05, D, .25)


def make(plan, preview):
    S = Set('temple_long', W, D, 1, seed=311, storey=3.1, height=10.2, types=['temple'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [XW + 1.4, 2.2, MID], [7.8, .8, 3.8]
    g = House(S, W, D, north=13.5, H=3.1, roof='slate', tint=(.80, .88, 1.04), wall='stone', stone=STONE, gable='stone', pitch=1.06, door=(12.5, 'main'), shutter=None)
    pale = (1.5, 1.42, 1.28)
    g.wall('x', 3, 0, 3, 1, look='stone', tint=pale), g.wall('x', 3, 4, 6, 6, look='stone', tint=pale), g.wall('z', 3, 0, 2, None, look='plaster', tint=(1.0, .96, .88))
    S.room('bedroom', (1, 1, 2, 2)), S.room('sacristy', (1, 4, 2, 6)), S.room('nave', (4, 1, 14, 6), public=True)
    g.floor('planks', F, F, 3.46, D - F, (.80, .62, .48)), g.floor('marble', 3.72, F, W - F, D - F, (.95, .88, .76))
    g.inside(look='stone', tint=pale, looks=(('x', 0, D, 'plaster', (1.0, .96, .88)), ('z', 0, 3.4, 'plaster', (1.0, .96, .88))), posts=False)
    nave(S), rooms(S)
    g.light((6.6, 5.4, 120), (9.8, 2.4, 110), (12.8, 5.0, 130), (1.8, 1.8, 90), (1.8, 5.6, 100))
    g.front(windows=(), door_wood=(.40, .34, .34), hood=False, door_w=1.4)
    facade(S, g)
    g.roofs(win=None, side=None)
    LT.D = g.RZ + 1.6                                                               # the bell of the approved temple, over the door
    LT.bell(S, types.SimpleNamespace(RX=12.5, WTOP=g.TOP, sheet=g.sheet))
    if preview:
        g.preview()
    sun()
    return S


run(make)
