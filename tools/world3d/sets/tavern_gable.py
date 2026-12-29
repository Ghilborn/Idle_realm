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
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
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
hall = lambda x: TOP - abs(x - MX) * (TOP - FOOT) / HALF
wing = lambda z: WING[0][0] - abs(z - WING[0][1]) * (WING[0][0] - WING[1][0]) / (WING[1][1] - WING[0][1])
OAK = M.oak.tinted(.6, .52, .46)


def floor_and_hearth(S):
    with part('in_floor'):
        stone = lambda x, z: x < 2.75 + .22 * math.sin(z * 5) and abs(z - HZ) < 1.5 + .15 * math.sin(x * 7)
        kitchen = lambda x, z: 10 < x < 15 and z < 3.5
        oak = M.oak.tinted(.66, .52, .41)
        planks(F, F, W - F, ZB - F, 0, oak, .27, skip=lambda x, z: stone(x, z) or kitchen(x, z))
        planks(XA + F, ZB - F, XB - F, D - F, 0, oak, .27)
        flags(F, HZ - 1.45, 2.75, HZ + 1.45, .012, M.mortar.tinted(.62, .54, .46), (.62, .5))
        planks(13, F, 15, 3.5, 0, M.planks_old.tinted(1.0, .92, .80), .24)
        flags(10, F, 13, 3.5, 0, M.terracotta.tinted(.75, .72, .7), (.42, .42), .012)
        planks(8, D - F - .02, 9, D + .02, .01, under=False)
    with part('in_walls'):
        timber_wall('x', F - .02, 0, ZB, 0, H, posts=(.1, 3.75, 6.9), rail=(1.05,), braces=((2.6, 1.2, 3.6, 2.7),))
        timber_wall('x', XA + F - .02, ZB, D, 0, H, posts=(7.1, 8.9, 11.9), rail=(1.05,), braces=((8.8, 1.2, 7.3, 2.8), (9.1, 2.8, 10.2, 1.3)))
        timber_wall('z', F - .02, 0, W, 0, H, posts=(.2, 2.55, 9.0, 11.2, 14.1, 16.9), braces=((1.4, 1.2, 2.5, 2.7), (12.4, 2.8, 11.3, 1.4), (15.6, 1.6, 16.8, 2.9)))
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
CARD = (15.45, 5.35)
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
        f.round_table(S, (15, 5), off=near((15, 5), CARD), out=.84, scale=.80)
        f.table(S, (11, 4), (2, 1), off=(0, .30))
        for cell, way, off in (((13, 4), 'W', (-.30, .30)), ((12, 5), 'N', (-.02, .05))):
            f.chair(S, cell, way, off=off)
        f.low_table(S, (3, 5), off=(-.18, .15))
        f.settle(S, (4, 5), off=(.04, -.15), turn=3)
        f.armchair(S, (3, 4), 'S', off=(-.02, -.28), turn=-10)
        f.armchair(S, (3, 6), 'N', off=(-.10, .10), turn=12)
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
        o.wall_lamp(S, 'z', F, 2.95, 1.55, 14)
        o.wall_lamp(S, 'x', XA + F, 9.35, 1.75, 16)
        o.wall_lamp(S, 'z', F, 13.95, 1.95, 16)
        o.wall_lamp(S, 'z', F, 15.6, 1.95, 16)
    with part('in_furniture'):
        place('portrait_man', F + .06, 1.75, 2.35, 'E', scale=1.05)
        place('skull_mounted', .62, 2.35, HZ, 'E', scale=.85)
        place('clock', XA + F + .10, 1.95, 8.55, 'E')
        place('shelf_herbs', 11.0, 1.72, F + .26, 'S')
        place('portrait_woman', 16.35, 1.80, F + .06, 'S')


def front(S):
    stone, sill = M.fieldstone.tinted(.95, .92, .88), M.oak.tinted(.42, .36, .32)
    runs = [('z', D, XA, 8), ('z', D, 9, XB), ('z', ZB, 0, XA), ('z', ZB, XB, W), ('x', XB, ZB, D), ('x', W, 0, ZB)]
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
        timber_wall('z', D - .06, XA, XB, 1.02, H, posts=(4.1, 5.0, 6.6, 7.8, 9.2, 10.4, 12.0, 12.9), wall=M.plaster, holes=((7.9, 9.1, 0, 2.35),),
                    braces=((4.2, 2.9, 4.9, 1.3), (6.7, 1.3, 7.7, 2.9), (9.3, 2.9, 10.3, 1.3), (12.1, 1.3, 12.8, 2.9)))
        timber_wall('z', ZB - .06, 0, XA, 1.02, H, posts=(.1, 1.2, 2.8, 3.9), wall=M.plaster, braces=((.2, 2.9, 1.1, 1.3),))
        timber_wall('z', ZB - .06, XB, W, 1.02, H, posts=(13.1, 14.2, 15.8, 16.9), wall=M.plaster, braces=((15.9, 1.3, 16.8, 2.9),))
        timber_wall('x', XB - .06, ZB, D, 1.02, H, posts=(7.1, 8.7, 10.3, 11.9), wall=M.plaster, braces=((11.8, 1.3, 10.4, 2.9), (7.2, 2.9, 8.6, 1.3)))
        timber_wall('x', W - .06, 0, ZB, 1.02, H, posts=(.1, 2.7, 4.3, 6.9), wall=M.plaster, braces=((.2, 1.3, 2.6, 2.9), (6.8, 1.3, 4.4, 2.9)))
        for x, z, lv, cu, sh in ((5.8, D, .85, .25, True), (11.2, D, 1.0, .0, True), (2.0, ZB, .6, .3, True), (15.0, ZB, .8, .2, True)):
            window('z', z - .02, x, 1.2, 1.0, 1.05, shutters=sh, level=lv, curtain=cu)
            lamp('B', (x, 1.45, z + .55), 7, CANDLE, .35, note=False)
        for x, z, lv in ((XB, 9.5, .9), (W, 3.5, .6)):
            window('x', x - .02, z, 1.25, .95, 1.0, level=lv)
            lamp('B', (x + .55, 1.45, z), 5, CANDLE, .35, note=False)
        for x in (XA + .2, 7.4, 9.6, XB - .2):
            beam((x, 2.55, D), (x, 3.12, GZ), .14, .15)
    T.street_door(S)
    with part('base'):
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
        beam((e + .02, 4.95, 1.75), (e + .02, 4.95, 5.25), .17, .18)
        for z in (.9, 2.2, 4.8, 6.1):
            beam((e + .01, H, z), (e + .01, min(4.95, wing(z) - .1), z), .17, .15, sag=0, up=(1, 0, 0))
        beam((e + .01, 4.95, 3.5), (e + .01, WING[0][0] - .3, 3.5), .17, .15, sag=0, up=(1, 0, 0))
        bar_((e + .01, H + .2, 1.0), (e + .01, 4.75, 2.1))
        bar_((e + .01, 4.75, 4.9), (e + .01, H + .2, 6.0))
        window('x', e, 3.5, H + .55, .95, 1.0, level=.5, curtain=.3)
        for s in (-1, 1):
            beam((e + .42, FOOT - .06, 3.5 + s * 3.95), (e + .42, WING[0][0] + .04, 3.5), .09, .28, OAK, sag=.02)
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
    slope(x - 2.0, x + .28, (b + 1.95, z), (b + .85, z + 1.12), 'roof_1', parts=1, sag=0, step=.3)
    with part('roof_0'):
        ridge((MX, TOP + .05, -.4), (MX, TOP + .05, GZ + .48))
        flat([(MX, TOP, -.35), (MX, TOP, GZ + .4), (MX - HALF, FOOT, GZ + .4), (MX - HALF, FOOT, -.35)][::-1], M.slate)
        flat([(MX, TOP - .16, .1), (MX, TOP - .16, GZ), (MX + HALF - .3, FOOT + .1, GZ), (MX + HALF - .3, FOOT + .1, .1)][::-1], M.beam)
        stone_block(-.02, 3.4, HZ - .62, .92, 7.5, HZ + .62, M.fieldstone.tinted(.95, .9, .85), (.36, .22), .05)
        o.chimney(-.02, HZ - .62, .92, HZ + .62, 7.4, 7.65)
    with part('roof_1'):
        ridge((-.45, WING[0][0] + .05, 3.5), (W + .45, WING[0][0] + .05, 3.5))
        flat([(-.4, WING[0][0], 3.5), (W + .4, WING[0][0], 3.5), (W + .4, WING[1][0], -.45), (-.4, WING[1][0], -.45)], M.slate)
        flat([(-.3, WING[0][0] - .16, 3.5), (W + .3, WING[0][0] - .16, 3.5), (W + .3, WING[1][0] + .1, 7.1), (-.3, WING[1][0] + .1, 7.1)][::-1], M.beam)
        ridge((x - 2.1, b + 1.97, z), (x + .28, b + 1.97, z), sag=0, r=.1)
        stone_block(13.9, 5.6, 3.2, 14.65, 7.75, 3.9, M.fieldstone.tinted(.95, .9, .85), (.32, .2), .045)
        o.chimney(13.9, 3.2, 14.65, 3.9, 7.7, 7.9)
    S.fx('chimney_smoke', (.5, 8.2, HZ))
    S.fx('chimney_smoke', (14.27, 8.3, 3.55))


def make(plan, preview):
    S = Set('tavern_gable', W, D, 1, seed=11, storey=H, height=8.6, types=['tavern'], plan=plan, res=1536)
    S.info['since'] = 9
    S.info['waits'] = True      # no town takes it before the owner's yes
    S.focal = [1.2, .8, HZ]
    S.view = [7.4, .8, 6.0]
    S.skins = {'plaster': {}, 'stone': {'0': 2, '1': 2}, 'log': {'0': 6, '1': 6}}
    for z in range(D):          # the T: no floor beside the hall
        for x in range(W):
            if z >= ZB - 1 and not XA < x < XB - 1:
                S.solid[z][x] = '#' if z <= ZB - 1 or XA <= x <= XB - 1 else ' '
    S.set_door(8, 11, (8, 10))
    S.room('taproom', public=True)
    S.wall(10, 3, 14, 3)
    S.room('kitchen', [[x, 1] for x in range(3, 10)] + [[x, z] for z in (1, 2) for x in range(10, 13)])
    S.room('storeroom', (13, 1, 14, 2))
    S.room_door((8, 2), (8, 1))
    S.room_door((12, 1), (13, 1))
    for step in (floor_and_hearth, T.structure, T.bar, seats, T.clutter_, walls_and_corners, front, above, T.stair):
        step(S)
    if preview:
        T.TOPS = TOPS
        T.preview_props(S)
        with part('roof_preview'):
            c.painted_smoke(.5, 8.1, HZ, 5.0)
    S.spill((8.5, .5, 11.5), 6.0)
    for x, z in ((5.8, D), (11.2, D), (2.0, ZB), (15.0, ZB)):
        S.spill((x, .9, z + .45), 4.5, power=1.1)
    sun()
    return S


run(make)
