"""The gable tavern: a third shape for taverns, after the look of tavern_hearth (the owner, 29 December 2026: the plain drawings of new shapes were "very
bland and boring", with "too much open space" and "a bit too big compared to the current existing ones").

A T: a cross wing at the back (17 x 7: stair, bar, kitchen, store, a booth) and a hall nine wide that comes forward under one great gable (rows 7 to 11).
164 cells of ground where tavern_hearth has 216. Bar, kitchen, stair, door and hearth are tavern_hearth's own: its file is read, not copied.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6
  0   S S . s s s s s s . d d v K o B B     as in tavern_hearth
  2   . . . b b b b b / b . t t o o B B
  3   . . . . o o o o . . # # # # # . .
  4   H H . a . . . . . . c t t c . . .
  5   H H . l e m M m . c . c c . c T c
  6   . . . a e m M m . . T . . . . c .     row 7 on: only the hall, x = 4 to 12
  7           k m M m . . c .
  9           B B . . . . . B B
 11           B B # # D # # B B

Upstairs: a landing along the back with a corner to read in, two guest rooms side by side under the gable, a washroom over the store.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import models as models_  # noqa: E402

models_.LESS.update(lantern_wall=.3, bed=.7, chair=.7, chest=.7)  # (seen small)
f, c, o = furniture, clutter, outside

W, D, H, F = 17, 12, 3.2, .30
XA, XB, ZB = 4, 13, 7       # the hall: x from XA to XB, before the wing's front at ZB
HZ = 5.25                   # the hearth's middle
MX = 8.5                    # the hall's ridge runs over the door
TOP, FOOT = 8.35, 3.28      # the hall's ridge and eaves; half its width over the eaves
HALF = 4.95
WING = ((6.75, 3.5), (3.28, 7.45))   # (h, z) of the wing's ridge and eave
GZ = 12.38                  # the great gable's face stands out over the street


def hearth_tavern():
    """tavern_hearth as a module: its things where they stand there, without what this smaller house has no room for."""
    import types
    m = types.ModuleType('hearth_tavern')
    m.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tavern_hearth.py')
    s = open(m.__file__, encoding='utf-8').read()
    for a, b in (("\nrun(make)", "\n"), ("HZ = 5.9 ", "HZ = 5.25 "), ("W, D, H = 18, 12, 3.2", "W, D, H = 17, 12, 3.2"),
                 ("for x in (3.2, 4.9, 6.6, 8.3, 10.0, 11.7, 13.4, 15.1, 16.8):", "for x in (3.2, 4.9, 6.6, 8.3, 10.0, 11.7, 13.4, 15.1, 16.4):"),
                 ("for z in (3.0, 4.2, 7.6, 8.9, 10.2):", "for z in (3.0,):")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    a, b = s.index("        # wood by the fire\n"), s.index("def front(S):")
    exec(compile(s[:a] + "\n\n" + s[b:], m.__file__, 'exec'), m.__dict__)
    return m


T = hearth_tavern()
BACK = T.BACK
hall = lambda x: TOP - abs(x - MX) * (TOP - FOOT) / HALF
BACK_EAVE = 5.15            # the wing's roof comes down less at the back: the stair and the landing need the height
wing = lambda z: WING[0][0] - abs(z - WING[0][1]) * (WING[0][0] - (WING[1][0] if z > WING[0][1] else BACK_EAVE)) / (WING[1][1] - WING[0][1])
OAK = M.oak.tinted(.6, .52, .46)


def back_door():
    """The street is behind the house: its door is in the north wall, where the stair ends, and that wall stays when the house is opened."""
    with part('in_floor'):
        planks(2.2, -.02, 3.15, F + .02, .01, under=False)
    with part('in_street_door'):
        door_leaf(2.2, .03, .20, .95, 2.28, M.oak.tinted(.75, .6, .5))
    with part('in_walls'):
        for x in (2.14, 3.21):
            beam((x, 0, F - .02), (x, 2.4, F - .02), .16, .16, sag=0)
        beam((2.02, 2.42, F), (3.33, 2.42, F), .24, .2)


def floor_and_hearth(S):
    if BACK:
        back_door()
    with part('in_floor'):
        stone = lambda x, z: x < 2.75 + .22 * math.sin(z * 5) and abs(z - HZ) < 1.5 + .15 * math.sin(x * 7)
        kitchen = lambda x, z: 10 < x < 15 and z < 3.5
        oak = M.oak.tinted(.66, .52, .41)
        planks(F, F, W - F, ZB - F, 0, oak, .27, skip=lambda x, z: stone(x, z) or kitchen(x, z))
        planks(XA + F, ZB - F, XB - F, D - F, 0, oak, .27)
        flags(F, HZ - 1.45, 2.75, HZ + 1.45, .012, M.mortar.tinted(.62, .54, .46), (.62, .5))
        planks(13, F, 15, 3.5, 0, M.planks_old.tinted(1.0, .92, .80), .24)
        flags(10, F, 13, 3.5, 0, M.terracotta.tinted(.75, .72, .7), (.42, .42), .012)
        if not BACK:
            planks(8, D - F - .02, 9, D + .02, .01, under=False)
    with part('in_walls'):
        timber_wall('x', F - .02, 0, ZB, 0, H, posts=(.1, 3.75, 6.9), rail=(1.05,), braces=((2.6, 1.2, 3.6, 2.7),))
        timber_wall('x', XA + F - .02, ZB, D, 0, H, posts=(7.1, 8.9, 11.9), rail=(1.05,), braces=((8.8, 1.2, 7.3, 2.8), (9.1, 2.8, 10.2, 1.3)))
        timber_wall('z', F - .02, 0, W, 0, H, posts=(.2, 4.45, 11.2, 14.1, 16.9) if BACK else (.2, 2.55, 9.0, 11.2, 14.1, 16.9), holes=((2.2, 3.15, 0, 2.3),) if BACK else (), braces=((1.4, 1.2, 2.5, 2.7), (12.4, 2.8, 11.3, 1.4), (15.6, 1.6, 16.8, 2.9)))
        beam((XA + F, H - .12, ZB), (XB - .3, H - .12, ZB), .20, .22, M.beam, sag=.03)      # where the hall joins the wing: a beam on one post
        beam((XA + F, 0, ZB), (XA + F, H - .1, ZB), .24, .24, M.beam, sag=0)
        beam((XA + F + .1, 2.35, ZB), (XA + 1.05, H - .2, ZB), .13, .14, M.beam)
        rough = M.mortar.tinted(.74, .66, .58)
        soot = lambda u, v: 1 - .62 * max(0, 1 - abs(u - 1.42) / 1.0) * max(0, min(1, (3.3 - v) / 1.4)) * R.uniform(.7, 1)
        stone_block(F, 0, HZ - 1.42, .46, H, HZ + 1.42, rough, (.35, .22), .045, top=False, skew=.07, tone=soot)
        stone_block(.46, 2.74, HZ - .42, .92, H, HZ + .42, rough.tinted(.50, .44, .39), (.26, .17), .04, top=False, skew=.06)
        beam((1.38, 1.69, HZ - 1.3), (1.38, 1.69, HZ + 1.3), .42, .15, M.oak.tinted(.62, .50, .42), sag=.03, segs=5)
    with part('in_furniture'):
        place('fireplace', .93, 0, HZ, 'E', scale=1.28)
        S.piece('cooking_pot', (0, 4), (2, 2), 'E', 'workstation', use=(2, 5), craft='cooking')
    with part('in_props'):
        c.hearth_fire(S, 1.18, .12, HZ, .31, 640, (1, 0, 0))
        f.cooking_pot(S, None, h=.80, at=(1.10, HZ), plan=False)
        tube([(1.10, 1.30, HZ), (1.08, 1.6, HZ)], .012, M.iron, 4)


BOOTHS = [((4, 9), 'E', (.20, .02)), ((11, 9), 'W', (-.20, .02)), ((15, 0), 'W', (-.06, -.03))]
ROUND = (10.55, 6.95)
CARD = (14.95, 5.55)
TOPS = [(5.20, .79, 10.52, 24, 2, .5, 4), (11.80, .79, 10.52, 40, 2, .5, 4), (15.94, .79, 1.47, 44, 2, .5, 4)]
TOPS += [(6.40, .785, 7.06 + k, w, 2, .30, 3) for k, w in ((-1.25, 15), (0, 18), (1.25, 18))]
TOPS += [(ROUND[0], .92, ROUND[1], 34, 3, .44, 4), (CARD[0], .81, CARD[1], 34, 2, .34, 3), (11.55, .785, 4.80, 15, 1, .26, 2), (12.45, .785, 4.80, 15, 1, .26, 2), (3.32, .46, 5.65, 5, 1, .24, 2),
         (7.42, .92, 10.62, 10, 1, .20, 2)]


def seats(S):
    near = lambda cell, at: (at[0] - cell[0] - .5, at[1] - cell[1] - .5)
    with part('in_furniture'):
        for cell, way, off in BOOTHS:
            f.booth(S, cell, way, off=off)
        f.long_table(S, (6, 5), off=(-.10, .06))
        f.round_table(S, (10, 6), kind='table_gambling', off=near((10, 6), ROUND))
        f.round_table(S, (14, 5), off=near((14, 5), CARD), out=.84, scale=.80, chairs='NEW')
        f.table(S, (11, 4), (2, 1), off=(0, .30))
        for cell, way, off in (((10, 4), 'E', (.28, .28)), ((13, 4), 'W', (-.30, .30)), ((11, 5), 'N', (.02, .02)), ((12, 5), 'N', (-.02, .05))):
            f.chair(S, cell, way, off=off)
        f.low_table(S, (3, 5), off=(-.18, .15))
        f.settle(S, (4, 5), off=(.04, -.15), turn=3)
        f.armchair(S, (3, 4), 'S', off=(-.02, -.28), turn=-10)
        f.bench(S, (0, 3), (1, 1), 'E', plan=False)
        f.bookshelf(S, (4, 7), 'E', along=.18)
        S.piece('carpet', (2, 4), (3, 3))
        f.barrel(S, (7, 10), at=(7.42, 10.62), s=1.0)      # a cask to stand at, by the door
    with part('in_props'):
        c.rug(3.62, 5.62, 2.4, 2.4, tint=(.34, .20, .18), edge=(.24, .18, .10))
        place('home_hide_rug', 8.55, .012, 9.7, 'S', scale=1.15)
        for x, h, z, power, n, _, _ in TOPS:
            c.candle(S, x + R.uniform(-.06, .06), h, z + R.uniform(-.06, .06), power)
            for k in range(n - 1):
                a = R.uniform(0, 6.3)
                c.candle(None, x + math.cos(a) * .15, h, z + math.sin(a) * .15, 0, R.uniform(.05, .10))
        c.dog(2.35, .02, 6.35, 30)
        c.logs_pile(3.0, .02, 6.72, .85, .55, .42, 'x')      # wood for the fire
    with part('in_beams'):
        for x in (6.2, 9.5):
            c.candle(S, x, 1.165, 2.38, 7)
        for x, top, z, hang, s in ((.74, 3.02, 3.0, .22, 1.0), (3.05, 2.86, .98, .16, .95), (5.45, 2.86, 1.02, .12, .9), (6.85, 2.86, 1.02, .24, .95), (9.55, 2.86, 1.02, .18, .95),
                                   (11.45, 2.66, 3.52, .14, .95), (14.05, 2.66, 3.52, .24, 1.0), (6.6, 2.96, ZB, .18, 1.0), (9.9, 2.96, ZB, .30, 1.0)):
            c.lantern(S, x, top - hang - .37 * s, z, 9 if z == ZB else 7, s, hang=hang, note=False)


def walls_and_corners(S):
    with part('in_props'):
        c.logs_pile(.36, .02, 6.72, .44, .55, .40, 'x')
        for z in (4.02, 4.12):
            beam((1.0, .02, z), (.62, 1.0, z - .02), .022, .022, M.iron)
        for z, col in ((3.20, (.55, .22, .16)), (3.52, (.32, .38, .28))):
            c.coat(F + .06, 1.95, z, col)
        beam((F + .07, 1.98, 3.0), (F + .07, 1.98, 3.75), .05, .1, M.oak)
        c.picture('x', XA + F, 10.4, 1.40, .95, .7, M.canvas.tinted(1.35, 1.2, .9))
        for i in range(3):
            c.candle(None, 1.32 + R.uniform(-.04, .04), 1.765, HZ - 1.08 + i * .13, 0, R.uniform(.08, .18), 'A')
        S.prop_slot('mantel', (1.37, 1.77, HZ), .6)
        S.prop_slot('floor', (9.6, 0, 11.1))
        S.prop_slot('shelf', (12.2, 1.72, .5))
        o.wall_lamp(S, 'z', F, 3.62 if BACK else 2.95, 1.55, 14)
        o.wall_lamp(S, 'x', XA + F, 9.35, 1.75, 16)
        o.wall_lamp(S, 'z', F, 13.95, 1.95, 16)
        o.wall_lamp(S, 'z', F, 15.6, 1.95, 16)
    with part('in_furniture'):
        place('portrait_man', F + .06, 1.75, 2.35, 'E', scale=1.05)
        place('skull_mounted', .62, 2.35, HZ, 'E', scale=.85)
        place('clock', XA + F + .10, 1.95, 8.55, 'E')
        place('shelf_herbs', 12.42, 1.72, F + .26, 'S')
        place('portrait_woman', 16.35, 1.80, F + .06, 'S')


def front(S):
    stone, sill = M.fieldstone.tinted(.95, .92, .88), M.oak.tinted(.42, .36, .32)
    runs = ([('z', D, XA, XB)] if BACK else [('z', D, XA, 8), ('z', D, 9, XB)]) + [ ('z', ZB, 0, XA), ('z', ZB, XB, W), ('x', XB, ZB, D), ('x', W, 0, ZB)]
    with part('stub'):
        for ax, at, a, b in runs:
            if ax == 'z':
                stones((a, -.1, at), (1, 0, 0), (0, 1, 0), b - a, .42, stone, (.42, .2), .045)
                beam((a, .37, at - .15), (b, .37, at - .15), .34, .1, sill)
            else:
                stones((at, -.1, b), (0, 0, -1), (0, 1, 0), b - a, .42, stone, (.42, .2), .045)
                beam((at - .15, .37, a), (at - .15, .37, b), .34, .1, sill)
    with part('front_wall'):
        for ax, at, a, b in runs:
            a, b = (a, b - .1 if b == 8 else b) if a != 9 else (9.1, b)
            stones((a, .42, at - .02) if ax == 'z' else (at - .02, .42, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, .6, stone, (.42, .22), .05)
        timber_wall('z', D - .06, XA, XB, 1.02, H, posts=(4.1, 5.0, 6.6, 7.8, 9.2, 10.4, 12.0, 12.9), wall=M.plaster, holes=() if BACK else ((7.9, 9.1, 0, 2.35),),
                    braces=((4.2, 2.9, 4.9, 1.3), (6.7, 1.3, 7.7, 2.9), (9.3, 2.9, 10.3, 1.3), (12.1, 1.3, 12.8, 2.9)))
        timber_wall('z', ZB - .06, 0, XA, 1.02, H, posts=(.1, 1.2, 2.8, 3.9), wall=M.plaster, braces=((.2, 2.9, 1.1, 1.3),))
        timber_wall('z', ZB - .06, XB, W, 1.02, H, posts=(13.1, 14.2, 15.8, 16.9), wall=M.plaster, braces=((15.9, 1.3, 16.8, 2.9),))
        timber_wall('x', XB - .06, ZB, D, 1.02, H, posts=(7.1, 8.7, 10.3, 11.9), wall=M.plaster, braces=((11.8, 1.3, 10.4, 2.9), (7.2, 2.9, 8.6, 1.3)))
        timber_wall('x', W - .06, 0, ZB, 1.02, H, posts=(.1, 2.7, 4.3, 6.9), wall=M.plaster, braces=((.2, 1.3, 2.6, 2.9), (6.8, 1.3, 4.4, 2.9)))
        for x, z, lv, cu, sh in ((5.8, D, .85, .25, True), (11.2, D, 1.0, .0, True), (2.0, ZB, .6, .3, True), (15.0, ZB, .8, .2, True)) + (((8.5, D, .9, .15, False),) if BACK else ()):
            window('z', z - .02, x, 1.2, 1.0, 1.05, shutters=sh, level=lv, curtain=cu)
            lamp('B', (x, 1.45, z + .55), 7, CANDLE, .35, note=False)
        for x, z, lv in ((XB, 9.5, .9), (W, 3.5, .6)):
            window('x', x - .02, z, 1.25, .95, 1.0, level=lv)
            lamp('B', (x + .55, 1.45, z), 5, CANDLE, .35, note=False)
        for x in (XA + .2, 7.4, 9.6, XB - .2):
            beam((x, 2.55, D), (x, 3.12, GZ), .14, .15)
    if not BACK:
        T.street_door(S)
    with part('base'):
        if BACK:                                   # herbs for the kitchen where the other plan has its door
            for i in range(5):
                o.foliage(7.1 + i * .7, -.05, D + .5, .34, 40, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        f.bench(S, (5, 12), (2, 1), plan=False)
        o.tub(7.0, D + .42, -.09)
        o.tub(3.55, ZB + .45, -.09)
        rock((XB + .35, -.02, D + .2), (.6, .4, .5))
        for x, z in ((W + .3, 1.2), (W + .3, 5.6), (XB + .3, 11.0), (4.3, D + .35), (.6, ZB + .4), (1.4, ZB + .45), (14.0, ZB + .4)):
            o.foliage(x, .12, z, .38, 46, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
    with part('front_wall'):
        f.barrel(S, at=(11.95, D + .45), plan=False, h=-.09)
        f.barrel(S, at=(12.6, D + .40), plan=False, s=.85, h=-.09)
        c.logs_pile(14.6, -.08, ZB + .03, 1.8, .80, .42, 'x', .088)       # the corner of wing and hall keeps the wood dry
        f.crate(S, at=(13.75, ZB + .5), plan=False, h=-.09)
        o.vine('x', XB + .04, 11.2, 0, 10.9, 2.8)
        o.vine('z', ZB + .04, .6, 0, 1.0, 2.6)


def above(S):
    wall, e, g = M.plaster, W - .02, GZ
    bar_ = lambda p, q, w=.14, h=.14: beam(p, q, w, h)
    with part('up_front'):
        # the great gable: a jetty on brackets, two windows for the two guest rooms, a small one under the ridge
        face = lambda x: hall(x) - .10
        flat([(XA - .05, H - .05, g), (XB + .05, H - .05, g), (XB + .05, face(XB + .05), g), (MX, face(MX), g), (XA - .05, face(XA - .05), g)], wall)
        beam((XA - .15, H + .02, g + .04), (XB + .15, H + .02, g + .04), .3, .28)
        beam((5.0, 4.55, g + .04), (12.0, 4.55, g + .04), .16, .18)
        beam((5.75, 5.95, g + .04), (11.25, 5.95, g + .04), .18, .2)
        beam((7.35, 7.15, g + .04), (9.65, 7.15, g + .04), .14, .16)
        for x in (4.25, 5.35, 6.05, 7.55, 8.5, 9.45, 10.95, 11.65, 12.75):
            beam((x, H, g + .03), (x, min(face(x), 5.95), g + .03), .17, .15, sag=0, up=(0, 0, 1))
        for x in (7.35, 8.5, 9.65):
            beam((x, 5.95, g + .03), (x, face(x) - .05, g + .03), .15, .14, sag=0, up=(0, 0, 1))
        for s in (-1, 1):
            for p, q in (((.12, H + .2), (.85, 4.45)), ((.85, H + .2), (.12, 4.45)), ((1.25, 6.05), (2.3, 6.05 + .05)), ((2.6, 5.85), (3.2, 4.65)), ((3.25, H + .2), (4.05, 3.95))):
                bar_((MX + s * p[0], p[1], g + .02), (MX + s * q[0], q[1], g + .02))
            window('z', g, MX + s * 1.70, 4.68, 1.15, 1.1, bars=(3, 3), level=.85 if s < 0 else .6, curtain=.25, shutters=False)
            beam((MX + s * (HALF + .02), FOOT - .06, g + .40), (MX, TOP + .06, g + .40), .10, .30, OAK, sag=.03)
        window('z', g, MX, 6.15, .6, .75, bars=(2, 2), level=.4)
        flat([(XB, H - .05, g), (XB, H - .05, ZB), (XB, hall(XB) - .08, ZB), (XB, hall(XB) - .08, g)], wall)
        # the wing's east end
        flat([(e, H - .05, ZB + .05), (e, H - .05, 0), (e, wing(0) - .1, 0), (e, WING[0][0] - .12, WING[0][1]), (e, wing(ZB) - .1, ZB + .05)], wall)
        beam((e + .02, H, 0), (e + .02, H, ZB + .1), .26, .26)
        beam((e + .02, 4.95, .1), (e + .02, 4.95, 5.25), .17, .18)
        for z in (.9, 2.2, 4.8, 6.1):
            beam((e + .01, H, z), (e + .01, min(4.95, wing(z) - .1), z), .17, .15, sag=0, up=(1, 0, 0))
        beam((e + .01, 4.95, 3.5), (e + .01, WING[0][0] - .3, 3.5), .17, .15, sag=0, up=(1, 0, 0))
        bar_((e + .01, H + .2, 1.0), (e + .01, 4.75, 2.1))
        bar_((e + .01, 4.75, 4.9), (e + .01, H + .2, 6.0))
        window('x', e, 3.5, H + .55, .95, 1.0, level=.5, curtain=.3)
        for s in (-1, 1):
            beam((e + .42, (FOOT if s > 0 else BACK_EAVE) - .06, 3.5 + s * 3.95), (e + .42, WING[0][0] + .04, 3.5), .09, .28, OAK, sag=.02)
        # what closes the roofs' space to the north and west (seen only from behind)
        flat([(W, H - .1, .02), (0, H - .1, .02), (0, wing(0), .02), (W, wing(0), .02)], wall)
        flat([(XA - .05, H, .03), (MX, TOP - .1, .03), (XB + .05, H, .03)], wall)
        flat([(.02, H - .1, 0), (.02, H - .1, ZB), (.02, wing(ZB) - .1, ZB), (.02, WING[0][0] - .12, 3.5), (.02, wing(0) - .1, 0)], wall)
        flat([(XA, H - .1, ZB), (XA, H - .1, D), (XA, hall(XA) - .1, D), (XA, hall(XA) - .1, ZB)], wall)
        # a dormer in the hall's long side
        x, z, w = 11.35, 9.7, .85
        b = hall(x)
        flat([(x, b, z + w), (x, b, z - w), (x, b + 1.1, z - w), (x, b + 1.85, z), (x, b + 1.1, z + w)], wall)
        window('x', x, z, b + .30, .85, .8, bars=(2, 2), level=.7, curtain=.3)
        for s in (-1, 1):
            beam((x + .02, b - .05, z + s * w), (x + .02, b + 1.1, z + s * w), .13, .13, sag=0)
            beam((x + .2, b + .87, z + s * (w + .22)), (x + .2, b + 1.92, z), .08, .18, OAK, sag=0)
        flat([(x - 1.15, b + 1.1, z + w), (x, b, z + w), (x, b + 1.1, z + w)], wall)
    # the slates: each roof is left out where the other one stands over it
    slope(-.42, W + .42, *WING, 'roof_1', parts=1, cut=lambda x, t: hall(x) > WING[0][0] + (WING[1][0] - WING[0][0]) * t + .12)
    slope(-.35, GZ + .45, (TOP, MX), (FOOT, MX + HALF), 'roof_%d', parts=2, axis='z', cut=lambda z, t: wing(z) > TOP + (FOOT - TOP) * t + .12)
    slope(-.42, W + .42, WING[0], (BACK_EAVE, -.45), 'roof_1', parts=1, step=.46, seg=.8, cut=lambda x, t: hall(x) > WING[0][0] + (BACK_EAVE - WING[0][0]) * t + .12)
    slope(x - 2.0, x + .28, (b + 1.95, z), (b + .85, z + 1.12), 'roof_1', parts=1, sag=0, step=.3)
    with part('roof_0'):
        ridge((MX, TOP + .05, -.4), (MX, TOP + .05, GZ + .48))
        flat([(MX, TOP, -.35), (MX, TOP, GZ + .4), (MX - HALF, FOOT, GZ + .4), (MX - HALF, FOOT, -.35)][::-1], M.slate)
        flat([(MX, TOP - .16, .1), (MX, TOP - .16, GZ), (MX + HALF - .3, FOOT + .1, GZ), (MX + HALF - .3, FOOT + .1, .1)], M.beam)
        stone_block(-.02, 3.4, HZ - .62, .92, 7.5, HZ + .62, M.fieldstone.tinted(.95, .9, .85), (.36, .22), .05)
        o.chimney(-.02, HZ - .62, .92, HZ + .62, 7.4, 7.65)
    with part('roof_1'):
        ridge((-.45, WING[0][0] + .05, 3.5), (W + .45, WING[0][0] + .05, 3.5))
        flat([(-.4, WING[0][0] - .05, 3.5), (W + .4, WING[0][0] - .05, 3.5), (W + .4, BACK_EAVE - .05, -.45), (-.4, BACK_EAVE - .05, -.45)], M.slate)
        flat([(-.3, WING[0][0] - .16, 3.5), (W + .3, WING[0][0] - .16, 3.5), (W + .3, WING[1][0] + .1, 7.1), (-.3, WING[1][0] + .1, 7.1)][::-1], M.beam)
        ridge((x - 2.1, b + 1.97, z), (x + .28, b + 1.97, z), sag=0, r=.1)
        stone_block(12.86, 5.6, 3.2, 13.56, 7.75, 3.9, M.fieldstone.tinted(.95, .9, .85), (.32, .2), .045)
        o.chimney(12.86, 3.2, 13.56, 3.9, 7.7, 7.9)
    S.fx('chimney_smoke', (.5, 8.2, HZ))
    S.fx('chimney_smoke', (13.21, 8.3, 3.55))


def upstairs(S):
    """The guest rooms: a landing along the north wall, where the stair comes up, with a corner to read in by the warm chimney; two rooms side by side under
    the great gable, each behind one of its windows; over the store a washroom with a tub, warmed by the kitchen's flue."""
    U, HIGH = H, 2.32
    A, B, M_, E, N, END = XA + .30, 12.72, MX, W - .28, 4.72, GZ - .10       # west wall, east wall, the wall between, east end, north wall, front
    high = lambda x, z: max(.42, min(HIGH, max(hall(x) if XA - .1 < x < XB + .1 else 0, wing(z) if z < ZB + .3 else 0) - .22 - U))   # headroom
    doors = (7.12, 11.10)
    DZ = 2.0                                       # the washroom's door, in its west wall
    wood, dark, pale = M.oak.tinted(.80, .66, .54), M.beam, M.plaster
    boards = M.planks_old.tinted(1.12, .90, .70)
    hole = lambda x, z: x < T.SX + T.GO * 6 and z < T.SZ or x < T.SX and z < T.SZ + T.GO * 5

    def side_wall(x, z0, z1, gap=None, step=.45):
        """A wall that runs north and south, seen from the east, as high as the roof lets it be."""
        n = max(1, round((z1 - z0) / step))
        zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
        if gap:
            zs = sorted([z for z in zs if not gap[0] - .05 < z < gap[1] + .05] + list(gap))
        for a, b in zip(zs, zs[1:]):
            low = U + 2.06 if gap and a >= gap[0] - .01 and b <= gap[1] + .01 else U
            flat([(x + .08, low, b), (x + .08, low, a), (x + .08, U + high(x, a), a), (x + .08, U + high(x, b), b)], pale)
            beam((x, U + high(x, a) + .04, a), (x, U + high(x, b) + .04, b), .20, .15, dark, sag=0)
        for a, b in (((z0, gap[0]), (gap[1], z1)) if gap else ((z0, z1),)):
            beam((x + .02, U + .10, a), (x + .02, U + .10, b), .16, .18, dark, sag=0)
        m = max(1, round((z1 - z0) / 1.8))
        for i in range(m + 1):
            z = z0 + (z1 - z0) * i / m
            if not (gap and gap[0] - .1 < z < gap[1] + .1):
                beam((x + .01, U, z), (x + .01, U + high(x, z), z), .16, .16, dark, sag=0)
    with part('up_in_room'):
        planks(F, F, E, ZB - .25, U + .02, boards, .36, under=False, skip=hole)
        planks(A, ZB - .25, XB - .28, END, U + .02, boards, .36, under=False)
        dirt = M.planks_old.tinted(.30, .25, .20)     # under the boards, so that no grass shows through their joints
        for x0, z0, x1, z1 in ((T.SX + T.GO * 6, F, E, T.SZ), (T.SX, T.SZ, E, T.SZ + T.GO * 5), (F, T.SZ + T.GO * 5, E, ZB - .25), (A, ZB - .25, XB - .28, END)):
            flat([(x0, U - .06, z1), (x1, U - .06, z1), (x1, U - .06, z0), (x0, U - .06, z0)], dirt)
        timber_wall('z', F - .02, 0, W, U, U + 1.92, posts=(.2, 3.0, 5.7, 8.5, 11.3, 14.2, 16.9))
        for x in (.36, 3.0, 5.7, 8.5, 11.3, 14.2, 16.6):
            beam((x, U + 1.86, F + .02), (x, U + 2.10, F + .52), .12, .13, dark, sag=0)
        side_wall(F - .10, .1, ZB - .2)            # the west end, with the hearth's chimney in it
        stone_block(.1, U, HZ - .62, .74, U + 1.72, HZ + .62, M.mortar.tinted(.80, .70, .60), (.42, .26), .04, top=False)
        # the rooms' north wall with their doors
        timber_wall('z', N, A - .1, B + .1, U, U + HIGH, posts=(A, 6.0, M_, 10.1, B), rail=(1.05 + U,), sill=False, holes=tuple((d, d + .92, U, U + 2.06) for d in doors))
        beam((A - .15, U + HIGH + .05, N - .05), (B + .15, U + HIGH + .05, N - .05), .28, .14, dark, sag=.01)
        for x0, x1 in zip((A,) + tuple(d + 1.0 for d in doors), tuple(d - .1 for d in doors) + (B,)):
            beam((x0, U + .10, N + .03), (x1, U + .10, N + .03), .08, .18, dark, sag=0)
        for d in doors:
            for x in (d - .03, d + .95):
                beam((x, U, N), (x, U + 2.08, N), .13, .19, wood, sag=0)
            beam((d - .13, U + 2.12, N), (d + 1.05, U + 2.12, N), .21, .14, wood, sag=0)
        side_wall(A - .06, N, END)                 # west of the rooms: a low wall, the roof comes down to it
        side_wall(M_, N, END)
        side_wall(B, F, ZB - .2, (DZ, DZ + .92))   # between the rooms and the washroom
        for z in (DZ - .03, DZ + .95):
            beam((B, U, z), (B, U + 2.08, z), .19, .13, wood, sag=0)
        beam((B, U + 2.12, DZ - .13), (B, U + 2.12, DZ + 1.05), .21, .14, wood, sag=0)
        stone_block(B + .12, U, 3.18, B + .86, U + HIGH - .1, 3.92, M.mortar.tinted(.80, .70, .60), (.36, .22), .04)      # the kitchen's flue
        for z in (7.6, 9.2, 10.8):                 # the rafters over the west room show how the roof lies
            beam((A, U + high(A, z) + .06, z), (5.95, U + HIGH + .10, z), .12, .15, dark, sag=0)
        # floor's edge and the gable's low front with the window seats
        beam((E, U - .02, .2), (E, U - .02, ZB - .1), .24, .26, dark.tinted(.8, .74, .7), sag=0)
        flat([(A - .1, U - .05, GZ), (XB - .1, U - .05, GZ), (XB - .1, U + .42, GZ), (A - .1, U + .42, GZ)], pale)
        beam((A - .15, U + .44, GZ - .05), (XB - .1, U + .44, GZ - .05), .22, .10, dark, sag=0)
        # the stairhead
        y0, x9, z9 = U - 2.2, T.SX + T.GO * 6, T.SZ + T.GO * 5 + .06
        for q in ([(F, y0, z9), (x9, y0, z9), (x9, y0, F), (F, y0, F)], [(F, y0, F), (x9, y0, F), (x9, U - .02, F), (F, U - .02, F)], [(F, y0, z9), (F, y0, F), (F, U - .02, F), (F, U - .02, z9)]):
            flat(q, M.planks_old.tinted(.34, .28, .24))
        T.steps(6)
        way = [(x9, T.SZ + .06), (T.SX + .06, T.SZ + .06), (T.SX + .06, z9), (F + .05, z9)]
        for a, b in zip(way, way[1:]):
            beam((a[0], U + .98, a[1]), (b[0], U + .98, b[1]), .08, .08, M.table, sag=0)
            beam((a[0], U + .06, a[1]), (b[0], U + .06, b[1]), .10, .12, dark, sag=0)
            m = max(2, round(math.dist(a, b) / .24))
            for i in range(m + 1):
                x, z = a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m
                beam((x, U + .05, z), (x, U + (1.10 if i in (0, m) else .96), z), *((.11, .11) if i in (0, m) else (.04, .04)), wood, sag=0)
        for d, o_ in zip(doors, (0, 62)):
            door_leaf(d + .02, U + .04, N - .02, .88, 1.98, M.oak.tinted(1.0, .78, .58), open_=o_)
    ky, kz = (TOP - FOOT) / HALF, (WING[0][0] - WING[1][0]) / (WING[1][1] - WING[0][1])       # the slates over the eaves stay in the picture
    slope(ZB + .3, GZ + .45, (FOOT + .62, MX + HALF - .62 / ky), (FOOT, MX + HALF), 'up_in_room', rows=2, parts=1, axis='z', seg=.8)
    slope(XB + .3, W + .42, (FOOT + .62, WING[1][1] - .62 / kz), WING[1], 'up_in_room', rows=2, parts=1, seg=.8)
    slope(-.42, XA - .1, (FOOT + .62, WING[1][1] - .62 / kz), WING[1], 'up_in_room', rows=2, parts=1, seg=.8)

    floor = U + .02
    LIGHTER = (1.5, 1.42, 1.34)

    def own(i, x, z, way='S', cell=None, size=(1, 1), tag=None, scale=1.0, tint=None):
        place('home_' + i, x, floor, z, way, tint, scale)
        if cell:
            S.piece(tag or i, cell, size, way, floor=1, at=(x, z))

    def bed(cell, size, x, z, tint, by):
        place('bed', x, floor, z, 'S', tint, np.array(by))
        S.piece('bed', cell, size, 'S', 'bed', floor=1, at=(x, z))
    with part('up_in_furniture'):
        # west: two beds for those who share
        bed((4, 5), (1, 2), 5.02, 5.86, (.85, 1.0, .75), (.90, 1.0, 1.26))
        bed((6, 5), (1, 2), 6.46, 5.86, (.95, .80, .62), (.90, 1.0, 1.26))
        own('nightstand', 5.74, 5.10, 'S', (5, 5))
        own('washstand', 5.38, 8.10, 'E', (5, 8), scale=.76)      # (small: the roof is low there)
        f.chest(S, (4, 9), 'E', floor, 1, (.55, -.05))
        f.small_table(S, (6, 9), 'E', floor, 1, off=(-.05, .45), out=.72)
        # east: the best room, with the four-poster
        bed((9, 5), (2, 2), 9.86, 5.90, (.80, .95, 1.0), (1.20, 1.10, 1.28))
        own('four_poster', 9.86, 5.88)
        own('wardrobe', 9.12, 7.85, 'E', (8, 7), (1, 2), tint=LIGHTER)
        own('washstand', 9.24, 9.20, 'E', (8, 9))
        own('mirror', 9.34, 10.45, 'E', (8, 10))
        f.round_table(S, (10, 9), floor, chairs='SE', floor=1, off=(.45, .10), out=.80, scale=.74)
        f.chest(S, (12, 7), 'W', floor, 1, (-.32, .0))
        own('hide_rug', 10.5, 7.95, 'S', scale=1.2)
        # the landing: books and a chair by the chimney; linen, a sideboard, the tree in its tub
        f.bookshelf(S, (0, 3), 'E', floor, 1, along=.05)
        f.armchair(S, (1, 4), 'E', floor, 1, off=(.05, -.10), turn=-20)
        f.low_table(S, (2, 4), floor, 1, off=(.22, .15))
        f.shelf(S, (4, 0), (2, 1), floor, 1, high=1.75, boards=3)
        for y in (.46, .98, 1.50):
            for i in range(4):
                obox((4.32 + i * .45, floor + y + .10, .62), (.34, .16 + .04 * (i % 2), .30), M.cloth.tinted(*((.95, .90, .80), (.70, .42, .34), (.85, .82, .74), (.45, .52, .56))[(i + int(y * 2)) % 4]), ry=R.uniform(-6, 6))
        own('sideboard', 8.6, .84, 'S', (8, 0), (2, 1), tint=LIGHTER)
        own('potted_tree', 11.3, .75, 'S', (11, 0))
        # the washroom: the tub by the warm flue, a stand, a mirror, towels, water
        place('fine_tub', 15.55, floor, 4.30, 'S', (2.6, 2.1, 1.7), np.array((2.3, 1.75, 2.0)))
        lathe([(.0, .555), (.64, .555)], (15.55, floor, 4.30), M.cloth.tinted(.55, .78, .88), 16)      # full of water
        S.piece('tub', (15, 3), (1, 2), 'S', floor=1, at=(15.55, 4.30))
        own('washstand', 13.7, .72, 'S', (13, 0))
        own('mirror', 14.75, .75, 'S', (14, 0))
        f.shelf(S, (15, 0), (1, 1), floor, 1, high=1.55, boards=3)
        for y in (.42, .92, 1.38):
            for i in range(2):
                obox((15.30 + i * .42, floor + y + .08, .60), (.34, .16, .30), M.cloth.tinted(*((.95, .92, .85), (.62, .70, .74))[(i + int(y * 2)) % 2]), ry=R.uniform(-6, 6))
        f.barrel(S, (16, 1), at=(16.35, 1.75), h=floor, s=.85, floor=1)
        place('fine_bucket', 14.62, floor, 5.75, 30)
        place('fine_bucket', 15.55, floor, 2.05, 100)
        f.stool(S, (15, 5), floor, 1, off=(-.05, .05))
        own('folding_screen', 15.55, 2.75, 'S', (15, 2))
        f.chest(S, (13, 5), 'E', floor, 1, (-.05, .30))
        obox((13.45, floor + .66, 5.80), (.34, .10, .30), M.cloth.tinted(.95, .92, .85), ry=12)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((6.5, 8.1, 2.5, 1.9, (.66, .74, .48), (.30, .28, .16)), (10.95, 9.6, 2.5, 2.1, (.55, .70, .82), (.24, .26, .30)), (6.8, 2.75, 8.4, 1.2, (.80, .46, .38), (.34, .22, .13)),
                                       (2.1, 4.35, 2.1, 1.5, (.95, .62, .50), (.40, .26, .14)), (14.35, 4.45, .95, 1.7, (.80, .80, .72), (.40, .44, .46))):
            c.rug(x, z, w, d, U + .035, tint, edge)
        for cell, size in (((5, 7), (2, 1)), ((9, 7), (2, 1)), ((3, 2), (8, 1))):
            S.piece('carpet', cell, size, floor=1)
        place('tapestry', 3.35, U + .50, F + .07, 'S', scale=.95)
        place('portrait_man', 7.25, U + .98, F + .05, 'S', scale=.90)
        place('portrait_woman', 10.35, U + .98, F + .05, 'S', scale=.90)
        c.picture('z', N + .06, 5.74, U + 1.50, .8, .6, M.canvas.tinted(1.2, 1.05, .8))
        for x, w in ((6.80, 1.9), (10.20, 1.9)):     # a seat in each window
            box(x - w / 2, U, 11.70, x + w / 2, U + .42, 12.22, wood, 'x')
            obox((x, U + .47, 11.96), (w - .16, .10, .46), M.cloth.tinted(.80, .62, .42))
        for x, z, h, power in ((5.74, 5.10, .60, 28), (6.45, 9.95, .775, 28), (10.95, 9.6, .60, 26), (8.6, .80, .98, 26), (2.72, 4.65, .44, 16)):
            c.candle(S, x, floor + h, z, power)
        for x, y, power in ((10.80, N + .06, 36), (6.55, F, 34), (12.0, F, 30), (16.3, F, 34)):
            o.wall_lamp(S, 'z', y, x, U + 1.50, power)
        o.wall_lamp(S, 'x', M_ + .08, 8.65, U + 1.55, 40)
        o.wall_lamp(S, 'x', B + .08, 1.45, U + 1.50, 34)
        for x, z, power in ((6.3, 8.7, 34), (10.6, 8.7, 34), (14.8, 3.2, 26), (2.2, 3.6, 36)):  # what the pale walls throw back
            lamp('B', (x, U + 1.9, z), power, CANDLE, .5, note=False)
    S.room('guest_room', (4, 5, 7, 10), floor=1)
    S.room('guest_room', (9, 5, 11, 10), floor=1)
    S.room('washroom', (13, 1, 15, 5), floor=1)
    S.room_door((7, 4), (7, 3), floor=1)
    S.room_door((11, 4), (11, 3), floor=1)
    S.room_door((12, 2), (11, 2), floor=1)
    S.floors[1]['solid'] = ['#' * 17, '##..........#...#', '##..............#', '#...........##..#', '#...###.###.#...#', '####....#...#...#'] + ['####....#...#####'] * 5 + ['#' * 17]


def make(plan, preview):
    S = Set('tavern_gable', W, D, 2, seed=11, storey=H, height=8.6, types=['tavern'], plan=plan, res=1536)
    S.info['since'] = 9       # (towns of older worlds keep the taverns they have)
    S.focal = [1.2, .8, HZ]
    S.view = [7.4, .8, 6.0]
    S.skins = {'plaster': {}, 'stone': {'0': 2, '1': 2}, 'log': {'0': 6, '1': 6}, 'adobe': {'0': 5, '1': 5}}
    for z in range(D):          # the T: no floor beside the hall
        for x in range(W):
            if z >= ZB - 1 and not XA < x < XB - 1:
                S.solid[z][x] = '#' if z <= ZB - 1 or XA <= x <= XB - 1 else ' '
    if BACK:
        S.set_door(2, 0, (2, 1))
        S.piece('carpet', (2, 2), (1, 1))
    else:
        S.set_door(8, 11, (8, 10))
    S.room('taproom', public=True)
    S.wall(10, 3, 14, 3)
    S.room('kitchen', [[x, 1] for x in range(T.BX, 10)] + [[x, z] for z in (1, 2) for x in range(10, 13)])
    S.room('storeroom', (13, 1, 14, 2))
    S.room_door((8, 2), (8, 1))
    S.room_door((12, 1), (13, 1))
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    for step in (floor_and_hearth, T.structure, T.bar, seats, T.clutter_, walls_and_corners, front, above, T.stair, upstairs):
        step(S)
    if preview:
        T.TOPS = TOPS
        T.preview_props(S)
        with part('roof_preview'):
            c.painted_smoke(.5, 8.1, HZ, 5.0)
    S.spill((2.7, .5, .5) if BACK else (8.5, .5, 11.5), 6.0)
    for x, z in ((5.8, D), (11.2, D), (2.0, ZB), (15.0, ZB)):
        S.spill((x, .9, z + .45), 4.5, power=1.1)
    sun()
    return S


run(make)
