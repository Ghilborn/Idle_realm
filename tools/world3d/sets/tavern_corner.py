"""The corner tavern: a small L (the owner, 29 December 2026: "let's try a small l shape tavern"), in the look of tavern_hearth and tavern_gable.

A hall seven wide with a tall gable to the street and a lower wing to the east; in the corner between them a paved place with a table.
119 cells of ground where tavern_hearth has 216 and tavern_gable 164. Bar, stair, door and hearth are tavern_hearth's own: its file is read, not copied.

      0 1 2 3 4 5 6 7 8 9 0 1
  0   S S . s s s s d d K o .     S stair  s back bar  d dresser  K casks and o crates of the store
  1   S . . b . . . . . . . .     b bar, it turns to the back wall
  2   . . . b b b b / b . . .     / the barkeeper's swinging door
  3   . . . o o o o . c # # #     o stools  # the store's low wall
  4   H H . . e . . c T c B B     H hearth  e settle  a armchair  T round tables, c their chairs  B booths
  5   H H . l e . . . c . B B
  6   . . . a . . . # # # B B     row 7 on: only the hall, x = 0 to 6
  7   k . . . c . .
  8   . . . c T c .
  9   B B . . c B B
 11   B B # D # B B
Upstairs: a landing with a corner to read in, the big room under the gable, a room for two in the wing.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
f, c, o = furniture, clutter, outside

W, D, H, F = 12, 12, 3.2, .30
XB, ZB = 7, 7               # the hall is as wide as XB; the wing's front stands at ZB
HZ = 4.6                    # the hearth's middle
MX, DX = 3.5, 3.5           # the hall's ridge, and the middle of the door under it
TOP, FOOT, HALF = 7.9, 3.28, 3.95
WING, BACK_EAVE = ((6.55, 3.5), (3.28, 7.45)), 5.15
GZ = 12.38
OAK = M.oak.tinted(.6, .52, .46)
hall = lambda x: TOP - abs(x - MX) * (TOP - FOOT) / HALF
wing = lambda z: WING[0][0] - abs(z - WING[0][1]) * (WING[0][0] - (WING[1][0] if z > WING[0][1] else BACK_EAVE)) / (WING[1][1] - WING[0][1])


def hearth_tavern():
    """tavern_hearth as a module, its bar one cell shorter."""
    import types
    m = types.ModuleType('hearth_tavern')
    m.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tavern_hearth.py')
    s = open(m.__file__, encoding='utf-8').read()
    for a, b in (("\nrun(make)", "\n"), ("HZ = 5.9 ", "HZ = 4.6 "), ("W, D, H = 18, 12, 3.2", "W, D, H = 12, 12, 3.2"), ("(4, 4) if BACK else (3, 5)", "(4, 3) if BACK else (3, 4)"),
                 ("f.bar_end(S, (9, 2))", "f.bar_end(S, (8, 2))"), ("f.bar_gate(S, 8.03, 8.99, 2.72)", "f.bar_gate(S, 7.03, 7.99, 2.72)"), ("enumerate((4, 5, 6, 7))", "enumerate((3, 4, 5, 6))"),
                 ("8.15 - BX", "7.15 - BX"), ("(9 - BX, 1)", "(7 - BX, 1)"), ("(8.1, 1)", "(7.1, 1)"), ("2.6, 3.8, 4.4)", "2.6, 3.7)")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(compile(s, m.__file__, 'exec'), m.__dict__)
    return m


T = hearth_tavern()
BACK = T.BACK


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
        oak = M.oak.tinted(.66, .52, .41)
        planks(F, F, W - F, ZB - F, 0, oak, .27, skip=lambda x, z: stone(x, z) or x > 9 and z < 3.5)
        planks(F, ZB - F, XB - F, D - F, 0, oak, .27)
        flags(F, HZ - 1.45, 2.75, HZ + 1.45, .012, M.mortar.tinted(.62, .54, .46), (.62, .5))
        planks(9, F, W - F, 3.5, 0, M.planks_old.tinted(1.0, .92, .80), .24)
        if not BACK:
            planks(DX - .5, D - F - .02, DX + .5, D + .02, .01, under=False)
    with part('in_walls'):
        timber_wall('x', F - .02, 0, D, 0, H, posts=(.1, 3.05, 7.0, 8.9, 11.9), rail=(1.05,), braces=((6.2, 1.2, 6.9, 2.7), (8.8, 1.2, 7.3, 2.8), (9.1, 2.8, 10.4, 1.3)))
        timber_wall('z', F - .02, 0, W, 0, H, posts=(.2, 4.45, 8.0, 10.1, 11.9) if BACK else (.2, 2.55, 8.0, 10.1, 11.9), holes=((2.2, 3.15, 0, 2.3),) if BACK else (), braces=((1.4, 1.2, 2.5, 2.7),))
        beam((F, H - .12, ZB), (XB - .3, H - .12, ZB), .20, .22, M.beam, sag=.03)       # where the hall joins the wing
        beam((F + .02, 0, ZB), (F + .02, H - .1, ZB), .24, .24, M.beam, sag=0)
        beam((F + .1, 2.35, ZB), (1.1, H - .2, ZB), .13, .14, M.beam)
        rough = M.mortar.tinted(.74, .66, .58)
        soot = lambda u, v: 1 - .62 * max(0, 1 - abs(u - 1.42) / 1.0) * max(0, min(1, (3.3 - v) / 1.4)) * R.uniform(.7, 1)
        stone_block(F, 0, HZ - 1.42, .46, H, HZ + 1.42, rough, (.35, .22), .045, top=False, skew=.07, tone=soot)
        stone_block(.46, 2.74, HZ - .42, .92, H, HZ + .42, rough.tinted(.50, .44, .39), (.26, .17), .04, top=False, skew=.06)
        beam((1.38, 1.69, HZ - 1.3), (1.38, 1.69, HZ + 1.3), .42, .15, M.oak.tinted(.62, .50, .42), sag=.03, segs=5)
    with part('in_furniture'):
        place('fireplace', .93, 0, HZ, 'E', scale=1.28)
        S.piece('cooking_pot', (0, 4), (2, 2), 'E', 'workstation', use=(2, 4), craft='cooking')
    with part('in_props'):
        c.hearth_fire(S, 1.18, .12, HZ, .31, 640, (1, 0, 0))
        f.cooking_pot(S, None, h=.80, at=(1.10, HZ), plan=False)
        tube([(1.10, 1.30, HZ), (1.08, 1.6, HZ)], .012, M.iron, 4)


def structure(S):
    stone, cap = M.fieldstone.tinted(.95, .9, .84), M.table.tinted(.8, .7, .6)
    with part('in_beams'):
        beam((2.7, 2.98, .92), (W - .2, 2.98, .92), .24, .24, sag=.012)
        for x in (3.2, 4.9, 6.6, 8.3, 10.0, 11.4):
            beam((x, 3.12, .3), (x, 3.12, .95), .14, .16, sag=0)
        c.mug_row(3.9, 7.8, 2.86, 1.0, 10)
        for x in (9.3, 10.0, 10.8):
            c.herbs(x, 2.86, 1.0, R.uniform(.8, 1.2))
    with part('in_walls'):                         # the store: low stone walls under a frame, a door behind the bar's end
        stone_block(8.96, 0, 3.37, W - .28, .95, 3.63, stone, (.36, .2), .04, top=False)
        stone_block(8.96, 0, 2.02, 9.16, .95, 3.5, stone, (.30, .2), .03, top=False)
        beam((8.9, 1.0, 3.5), (W - .26, 1.0, 3.5), .36, .11, cap)
        beam((9.06, 1.0, 1.98), (9.06, 1.0, 3.55), .30, .10, cap)
        for x, z, foot in ((9.06, 3.5, 1.0), (W - .36, 3.5, 1.0), (9.06, 1.98, 0), (9.06, 1.0, 0)):
            beam((x, foot, z), (x, 2.75, z), .16, .16, M.beam, sag=0)
        beam((8.92, 2.75, 3.5), (W - .25, 2.75, 3.5), .18, .2)
        beam((9.06, 2.77, F), (9.06, 2.77, 3.5), .16, .18)
        beam((9.06, 2.08, .95), (9.06, 2.08, 2.0), .14, .16)
        for x, s in ((9.06, 1), (W - .36, -1)):
            beam((x + s * .05, 2.25, 3.5), (x + s * .5, 2.7, 3.5), .1, .12)
        f.plank_door(S, 9.12, 1.06, 1.91)


BOOTHS = [((0, 9), 'E', (.20, .02)), ((5, 9), 'W', (-.20, .02)), ((10, 4), 'W', (-.20, -.05))]
A, B = (4.75, 8.05), (8.55, 4.75)
TOPS = [(1.20, .79, 10.52, 26, 2, .5, 4), (5.80, .79, 10.52, 36, 2, .5, 4), (10.80, .79, 5.45, 42, 2, .5, 4), (A[0], .92, A[1], 34, 3, .44, 4), (B[0], .81, B[1], 34, 2, .34, 3), (3.32, .46, 5.30, 5, 1, .24, 2)]


def seats(S):
    near = lambda cell, at: (at[0] - cell[0] - .5, at[1] - cell[1] - .5)
    with part('in_furniture'):
        for cell, way, off in BOOTHS:
            f.booth(S, cell, way, off=off)
        f.round_table(S, (4, 8), kind='table_gambling', off=near((4, 8), A), out=.92)
        f.round_table(S, (8, 4), off=near((8, 4), B), out=.84, scale=.80)
        f.low_table(S, (3, 5), off=(-.18, -.20))
        f.settle(S, (4, 4), off=(-.08, .20), turn=3)
        f.armchair(S, (3, 6), 'N', off=(-.12, -.05), turn=10)
        f.bookshelf(S, (0, 7), 'E', along=.12)
        S.piece('carpet', (2, 4), (3, 3))
    with part('in_props'):
        c.rug(3.42, 5.35, 2.2, 2.4, tint=(.34, .20, .18), edge=(.24, .18, .10))
        for x, h, z, power, n, _, _ in TOPS:
            c.candle(S, x + R.uniform(-.06, .06), h, z + R.uniform(-.06, .06), power)
            for k in range(n - 1):
                a = R.uniform(0, 6.3)
                c.candle(None, x + math.cos(a) * .15, h, z + math.sin(a) * .15, 0, R.uniform(.05, .10))
        c.dog(2.15, .02, 6.45, 40)
        place('home_hide_rug', 3.1, .012, 9.75, 'S', scale=.95)
    with part('in_beams'):
        for x in (5.6, 8.5):
            c.candle(S, x, 1.165, 2.38, 7)
        for x, top, z, hang, s in ((.74, 3.02, 2.9, .22, 1.0), (3.05, 2.86, .98, .16, .95), (4.75, 2.86, 1.02, .12, .9), (6.2, 2.86, 1.02, .24, .95), (8.4, 2.86, 1.02, .18, .95),
                                   (10.3, 2.66, 3.52, .20, 1.0), (2.2, 2.96, ZB, .18, 1.0), (5.2, 2.96, ZB, .30, 1.0)):
            c.lantern(S, x, top - hang - .37 * s, z, 9 if z == ZB else 7, s, hang=hang, note=False)


def clutter_(S):
    with part('in_props'):
        f.shelf(S, (7, 0), (2, 1), high=1.5, boards=3, fill=lambda x, h, z, w: c.jars(x, h, z, w))
        f.keg(S, (9, 0))
        f.barrel(S, (10, 0), at=(10.55, .72), s=1.0)
        f.barrel(S, at=(10.52, .72), h=.85, s=.62, plan=False)
        f.barrel(S, (11, 0), at=(11.35, .72), s=.95)
        f.crate(S, (11, 1), at=(11.36, 1.62), s=.60, turn=-5)
        f.sack(S, at=(11.36, 1.60), h=.55, s=1.05, plan=False)
        f.crate(S, (11, 2), at=(11.33, 2.62), s=.62, turn=4)
        f.crate(S, at=(11.34, 2.62), h=.58, s=.50, plan=False, turn=-7)
        f.sack(S, (10, 2), at=(10.5, 2.85), s=1.1)
        f.sack(S, at=(9.75, 2.95), s=.95, plan=False)
        c.lantern(S, 10.3, 1.80, 1.75, 34, 1.1, hang=.80)
        c.logs_pile(.36, .02, 6.35, .44, .55, .40, 'z')
        for z in (3.36, 3.46):
            beam((1.0, .02, z), (.62, 1.0, z - .02), .022, .022, M.iron)
        for z, col in ((8.35, (.55, .22, .16)), (8.70, (.32, .38, .28))):
            c.coat(F + .06, 1.95, z, col)
        beam((F + .07, 1.98, 8.1), (F + .07, 1.98, 8.95), .05, .1, M.oak)
        c.picture('x', F, 10.4, 1.40, .95, .7, M.canvas.tinted(1.35, 1.2, .9))
        for i in range(3):
            c.candle(None, 1.32 + R.uniform(-.04, .04), 1.765, HZ - 1.08 + i * .13, 0, R.uniform(.08, .18), 'A')
        S.prop_slot('mantel', (1.37, 1.77, HZ), .6)
        S.prop_slot('floor', (4.4, 0, 11.1))
        S.prop_slot('shelf', (7.8, 1.72, .5))
        o.wall_lamp(S, 'z', F, 3.62 if BACK else 2.95, 1.55, 14)
        o.wall_lamp(S, 'x', F, 9.45, 1.75, 18)
        o.wall_lamp(S, 'z', F, 9.75, 1.95, 16)
    with part('in_furniture'):
        place('portrait_man', F + .06, 1.75, 2.35, 'E', scale=1.05)
        place('skull_mounted', .62, 2.35, HZ, 'E', scale=.85)
        place('clock', F + .10, 1.70, 6.35, 'E')
        place('shelf_herbs', 8.0, 1.85, F + .26, 'S')


def street_door(S):
    with part('front_wall'):
        for s in (-1, 1):
            beam((DX + s * .65, 0, D + .02), (DX + s * .65, 2.45, D + .02), .24, .24, sag=0)
        beam((DX - .85, 2.5, D + .03), (DX + .85, 2.5, D + .03), .3, .24)
        box(DX - .6, 2.38, D - .05, DX + .6, 3.1, D - .03, M.planks_old)
        c.lantern(S, DX - 1.15, 1.62, D + .30, 75, 1.25, hang=.35)
        c.lantern(S, DX + 1.05, 1.62, D + .30, 50, 1.25, hang=.35, note=False)
        x = 6.75                                    # the sign on its iron arm: a tankard, no letters
        beam((x, 2.72, D), (x, 2.72, D + 1.05), .06, .07, M.iron)
        beam((x, 2.2, D + .02), (x, 2.68, D + .55), .04, .05, M.iron)
        for z in (D + .28, D + .88):
            tube([(x, 2.69, z), (x, 2.52, z)], .01, M.iron, 3)
        for i in range(3):
            obox((x, 2.42 - i * .235, D + .58), (.06, .225, .84), M.oak.tinted(.62, .44, .30), grain='z')
        obox((x + .04, 2.15, D + .60), (.03, .36, .26), M.brass)
        obox((x + .04, 2.37, D + .60), (.045, .09, .32), M.wax)
        tube([(x + .05, 2.28, D + .46), (x + .05, 2.25, D + .35), (x + .05, 2.08, D + .35), (x + .05, 2.04, D + .46)], .02, M.brass, 5)
    S.sign([6.75, 2.2, D + .58])
    with part('front_door'):
        door_leaf(DX - .5, .03, D - .02, 1.0, 2.33, M.oak.tinted(.75, .6, .5))


def front(S):
    stone, sill = M.fieldstone.tinted(.95, .92, .88), M.oak.tinted(.42, .36, .32)
    runs = ([('z', D, 0, XB)] if BACK else [('z', D, 0, DX - .5), ('z', D, DX + .5, XB)]) + [ ('z', ZB, XB, W), ('x', XB, ZB, D), ('x', W, 0, ZB)]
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
            if at == D and ax == 'z' and not BACK:
                a, b = (a, b - .1) if a == 0 else (a + .1, b)
            stones((a, .42, at - .02) if ax == 'z' else (at - .02, .42, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, .6, stone, (.42, .22), .05)
        timber_wall('z', D - .06, 0, XB, 1.02, H, posts=(.1, .75, 2.1, 2.8, 4.2, 4.95, 6.3, 6.9), wall=M.plaster, holes=() if BACK else ((DX - .6, DX + .6, 0, 2.35),), braces=((2.15, 1.3, 2.75, 2.9), (4.25, 2.9, 4.9, 1.3)))
        timber_wall('z', ZB - .06, XB, W, 1.02, H, posts=(7.1, 8.7, 10.3, 11.9), wall=M.plaster, braces=((7.2, 1.3, 8.6, 2.9), (10.4, 2.9, 11.8, 1.3)))
        timber_wall('x', XB - .06, ZB, D, 1.02, H, posts=(7.1, 8.8, 10.4, 11.9), wall=M.plaster, braces=((11.8, 1.3, 10.5, 2.9), (7.2, 2.9, 8.7, 1.3)))
        timber_wall('x', W - .06, 0, ZB, 1.02, H, posts=(.1, 2.7, 4.3, 6.9), wall=M.plaster, braces=((.2, 1.3, 2.6, 2.9), (6.8, 1.3, 4.4, 2.9)))
        for x, z, lv, cu, sh in ((1.42, D, .85, .25, False), (5.62, D, 1.0, .0, False), (9.5, ZB, .9, .2, True)) + (((DX, D, .9, .15, False),) if BACK else ()):
            window('z', z - .02, x, 1.2, .95 if z == D else 1.0, 1.05, shutters=sh, level=lv, curtain=cu)
            lamp('B', (x, 1.45, z + .55), 7, CANDLE, .35, note=False)
        for x, z, lv in ((XB, 9.6, .9), (W, 3.5, .6)):
            window('x', x - .02, z, 1.25, .95, 1.0, level=lv)
            lamp('B', (x + .55, 1.45, z), 5, CANDLE, .35, note=False)
        for x in (.2, 2.35, 4.65, XB - .2):
            beam((x, 2.55, D), (x, 3.12, GZ), .14, .15)
    if not BACK:
        street_door(S)
    with part('base'):
        if BACK:                                   # herbs for the kitchen where the other plan has its door
            for i in range(4):
                o.foliage(2.6 + i * .65, -.05, D + .5, .34, 40, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        else:
            o.steps(DX - .75, DX + .75, D, .05, 1, .55)
        for i in range(0 if BACK else 9):
            rock((DX + math.sin(i * 1.3) * .35, -.10, D + .85 + i * .42), (R.uniform(.45, .7), .10, R.uniform(.38, .5)), M.mortar.tinted(.8, .76, .7))
        f.bench(S, (0, 12), (2, 1), plan=False)
        o.tub(5.4, D + .42, -.09)
        # the paved corner: flagstones, a table with its benches, all close to the walls
        flags(XB + .02, ZB + .02, 11.7, 11.3, -.085, M.mortar.tinted(.74, .69, .62), (.72, .58))
        for x, z in ((W + .3, 1.2), (W + .3, 5.6), (11.6, ZB + .4), (XB + .35, 11.5), (.1, D + .4)):
            o.foliage(x, .12, z, .38, 46, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        o.tub(8.2, ZB + .42, -.09)
        rock((XB + .35, -.02, D + .2), (.6, .4, .5))
    with part('front_wall'):
        n, m = len(S.floors[0]['furniture']), len(S.props)
        f.long_table(S, (9, 8), (1, 3), h=-.09)
        del S.floors[0]['furniture'][n:], S.props[m:]       # (it stands outside: only to look at)
        f.barrel(S, at=(XB + .48, 8.1), plan=False, h=-.09)
        f.barrel(S, at=(XB + .45, 10.95), plan=False, s=.85, h=-.09)
        c.logs_pile(10.35, -.08, ZB + .03, 1.45, .80, .42, 'x', .088)
        c.lantern(S, XB + .32, 2.15, 8.45, 26, 1.15, hang=.30)
        o.vine('x', XB + .04, 11.4, 0, 11.2, 2.8)
        o.vine('z', ZB + .04, 7.4, 0, 7.7, 2.7)


def above(S):
    wall, e, g = M.plaster, W - .02, GZ
    face = lambda x: hall(x) - .10
    with part('up_front'):
        flat([(-.05, H - .05, g), (XB + .05, H - .05, g), (XB + .05, face(XB + .05), g), (MX, face(MX), g), (-.05, face(-.05), g)], wall)
        beam((-.15, H + .02, g + .04), (XB + .15, H + .02, g + .04), .3, .28)
        beam((1.45, 5.70, g + .04), (5.55, 5.70, g + .04), .18, .2)
        beam((.75, 4.30, g + .04), (2.35, 4.30, g + .04), .15, .17)
        beam((4.65, 4.30, g + .04), (6.25, 4.30, g + .04), .15, .17)
        for x in (.12, 1.2, 2.40, 4.60, 5.8, 6.88):
            beam((x, H, g + .03), (x, min(face(x), 5.70), g + .03), .17, .15, sag=0, up=(0, 0, 1))
        for x in (2.75, 4.25):
            beam((x, 5.70, g + .03), (x, face(x) - .05, g + .03), .15, .14, sag=0, up=(0, 0, 1))
        for s in (-1, 1):
            for p, q in (((1.2, H + .2), (2.2, 4.2)), ((2.2, H + .2), (1.2, 4.2)), ((2.25, 4.4), (1.2, 5.6))):
                beam((MX + s * p[0], p[1], g + .02), (MX + s * q[0], q[1], g + .02), .13, .13)
            beam((MX + s * (HALF + .02), FOOT - .06, g + .40), (MX, TOP + .06, g + .40), .10, .30, OAK, sag=.03)
        window('z', g, MX, 4.15, 1.75, 1.25, bars=(4, 3), level=.85, curtain=.22)       # the big room's window
        window('z', g, MX, 6.0, .6, .75, bars=(2, 2), level=.4)
        flat([(XB, H - .05, g), (XB, H - .05, ZB), (XB, hall(XB) - .08, ZB), (XB, hall(XB) - .08, g)], wall)
        # the wing's east end
        flat([(e, H - .05, ZB + .05), (e, H - .05, 0), (e, wing(0) - .1, 0), (e, WING[0][0] - .12, 3.5), (e, wing(ZB) - .1, ZB + .05)], wall)
        beam((e + .02, H, 0), (e + .02, H, ZB + .1), .26, .26)
        beam((e + .02, 4.9, .1), (e + .02, 4.9, 5.2), .17, .18)
        for z in (.12, .9, 2.2, 4.8, 6.1):
            beam((e + .01, H, z), (e + .01, min(4.9, wing(z) - .1), z), .17, .15, sag=0, up=(1, 0, 0))
        beam((e + .01, 4.9, 3.5), (e + .01, WING[0][0] - .3, 3.5), .17, .15, sag=0, up=(1, 0, 0))
        beam((e + .01, H + .2, 1.0), (e + .01, 4.7, 2.1), .14, .14)
        beam((e + .01, 4.7, 4.9), (e + .01, H + .2, 6.0), .14, .14)
        window('x', e, 3.5, H + .55, .95, 1.0, level=.55, curtain=.3)
        for s in (-1, 1):
            beam((e + .42, (FOOT if s > 0 else BACK_EAVE) - .06, 3.5 + s * 3.95), (e + .42, WING[0][0] + .04, 3.5), .09, .28, OAK, sag=.02)
        # what closes the roofs' space to the north and west (seen only from behind)
        flat([(W, H - .1, .02), (0, H - .1, .02), (0, wing(0), .02), (W, wing(0), .02)], wall)
        flat([(-.05, H, .03), (MX, TOP - .1, .03), (XB + .05, H, .03)], wall)
        flat([(.02, H - .1, 0), (.02, H - .1, ZB), (.02, wing(ZB) - .1, ZB), (.02, WING[0][0] - .12, 3.5), (.02, wing(0) - .1, 0)], wall)
        flat([(.02, H - .1, ZB), (.02, H - .1, D), (.02, hall(0) - .1, D), (.02, hall(0) - .1, ZB)], wall)
        # a dormer in the hall's long side and one in the wing's
        x, z, w = 5.75, 9.7, .85
        b = hall(x)
        flat([(x, b, z + w), (x, b, z - w), (x, b + 1.1, z - w), (x, b + 1.85, z), (x, b + 1.1, z + w)], wall)
        window('x', x, z, b + .30, .85, .8, bars=(2, 2), level=.7, curtain=.3)
        flat([(x - 1.0, b + 1.1, z + w), (x, b, z + w), (x, b + 1.1, z + w)], wall)
        u, v = 9.7, 5.75
        k = wing(v)
        flat([(u - w, k, v), (u + w, k, v), (u + w, k + 1.0, v), (u, k + 1.7, v), (u - w, k + 1.0, v)], wall)
        window('z', v, u, k + .26, .85, .75, bars=(2, 2), level=.5, curtain=.4)
        flat([(u + w, k, v), (u + w, k + 1.0, v - 1.15), (u + w, k + 1.0, v)], wall)
        for s in (-1, 1):
            beam((x + .02, b - .05, z + s * w), (x + .02, b + 1.1, z + s * w), .13, .13, sag=0)
            beam((x + .2, b + .87, z + s * (w + .22)), (x + .2, b + 1.92, z), .08, .18, OAK, sag=0)
            beam((u + s * w, k - .05, v + .02), (u + s * w, k + 1.0, v + .02), .13, .13, sag=0)
            beam((u + s * (w + .22), k + .78, v + .2), (u, k + 1.77, v + .2), .08, .18, OAK, sag=0)
    slope(-.42, W + .42, *WING, 'roof_1', parts=1, cut=lambda x, t: hall(x) > WING[0][0] + (WING[1][0] - WING[0][0]) * t + .12)
    slope(-.35, GZ + .45, (TOP, MX), (FOOT, MX + HALF), 'roof_%d', parts=2, axis='z', cut=lambda z, t: wing(z) > TOP + (FOOT - TOP) * t + .12)
    slope(-.42, W + .42, WING[0], (BACK_EAVE, -.45), 'roof_1', parts=1, step=.46, seg=.8, cut=lambda x, t: hall(x) > WING[0][0] + (BACK_EAVE - WING[0][0]) * t + .12)
    slope(x - 1.7, x + .28, (b + 1.95, z), (b + .85, z + 1.12), 'roof_1', parts=1, sag=0, step=.3)
    slope(v - 1.9, v + .28, (k + 1.80, u), (k + .76, u + 1.12), 'roof_1', parts=1, axis='z', sag=0, step=.3)
    with part('roof_0'):
        ridge((MX, TOP + .05, -.4), (MX, TOP + .05, GZ + .48))
        flat([(MX, TOP, -.35), (MX, TOP, GZ + .4), (MX - HALF, FOOT, GZ + .4), (MX - HALF, FOOT, -.35)][::-1], M.slate)
        flat([(MX, TOP - .10, .1), (MX, TOP - .10, GZ), (MX + HALF - .03, FOOT - .07, GZ), (MX + HALF - .03, FOOT - .07, .1)], M.beam)   # (down to the eave: a lantern hangs under it)
        stone_block(-.02, 3.4, HZ - .62, .92, 7.9, HZ + .62, M.fieldstone.tinted(.95, .9, .85), (.36, .22), .05)
        o.chimney(-.02, HZ - .62, .92, HZ + .62, 7.8, 8.05)
    with part('roof_1'):
        p, y = WING, .05
        ridge((-.45, p[0][0] + .05, 3.5), (W + .45, p[0][0] + .05, 3.5))
        flat([(-.4, p[0][0] - y, 3.5), (W + .4, p[0][0] - y, 3.5), (W + .4, BACK_EAVE - y, -.45), (-.4, BACK_EAVE - y, -.45)], M.slate)
        flat([(-.3, p[0][0] - .16, 3.5), (W + .3, p[0][0] - .16, 3.5), (W + .3, p[1][0] + .1, 7.1), (-.3, p[1][0] + .1, 7.1)][::-1], M.beam)
        ridge((x - 1.8, b + 1.97, z), (x + .28, b + 1.97, z), sag=0, r=.1)
        ridge((u, k + 1.82, v - 1.9), (u, k + 1.82, v + .28), sag=0, r=.1)
        flat([(u, k + 1.78, v - 1.9), (u, k + 1.78, v + .2), (u - 1.12, k + .74, v + .2), (u - 1.12, k + .74, v - 1.9)][::-1], M.slate)
    S.fx('chimney_smoke', (.45, 8.6, HZ))


def upstairs(S):
    """A landing where the stair comes up, with a chair by the warm chimney; the big room under the gable; a room for two in the wing."""
    U, HIGH = H, 2.32
    N, A, B, E, END = 5.72, XB - .28, XB + .72, W - .28, GZ - .10       # the big room's north wall, the hall's east side, the wing room's west wall
    high = lambda x, z: max(.42, min(HIGH, max(hall(x) if x < XB + .1 else 0, wing(z) if z < ZB + .3 else 0) - .22 - U))
    DN, DZ = 4.10, 3.02                            # the doors: in the big room's north wall, in the wing room's west wall
    wood, dark, pale = M.oak.tinted(.80, .66, .54), M.beam, M.plaster
    boards = M.planks_old.tinted(1.12, .90, .70)
    hole = lambda x, z: x < T.SX + T.GO * 6 and z < T.SZ or x < T.SX and z < T.SZ + T.GO * 5

    def run_(ax, at, a, b, gap=None, step=.45):
        """A wall as high as the roof lets it be: ax 'x' runs north and south and looks east, 'z' runs west and east and looks south."""
        put = (lambda u, y, d=0: (at + d, y, u)) if ax == 'x' else (lambda u, y, d=0: (u, y, at + d))
        top = (lambda u: high(at, u)) if ax == 'x' else (lambda u: high(u, at))
        n = max(1, round((b - a) / step))
        us = [a + (b - a) * i / n for i in range(n + 1)]
        if gap:
            us = sorted([u for u in us if not gap[0] - .05 < u < gap[1] + .05] + list(gap))
        for p, q in zip(us, us[1:]):
            low = U + 2.06 if gap and p >= gap[0] - .01 and q <= gap[1] + .01 else U
            if low < U + min(top(p), top(q)):
                ring = [put(p, low, .08), put(q, low, .08), put(q, U + top(q), .08), put(p, U + top(p), .08)]
                flat(ring if ax == 'z' else ring[::-1], pale)
            beam(put(p, U + top(p) + .04), put(q, U + top(q) + .04), .20, .15, dark, sag=0)
        for p, q in (((a, gap[0]), (gap[1], b)) if gap else ((a, b),)):
            beam(put(p, U + .10, .02), put(q, U + .10, .02), .16, .18, dark, sag=0)
            beam(put(p, U + .98, .03), put(q, U + .98, .03), .12, .11, dark, sag=0) if ax == 'z' and min(top(p), top(q)) > 1.1 else None
        m = max(1, round((b - a) / 1.8))
        for i in range(m + 1):
            u = a + (b - a) * i / m
            if not (gap and gap[0] - .1 < u < gap[1] + .1):
                beam(put(u, U, .01), put(u, U + top(u), .01), .16, .16, dark, sag=0)
        if gap:
            for u in (gap[0] - .03, gap[1] + .03):
                beam(put(u, U), put(u, U + 2.08), .16, .16, wood, sag=0)
            beam(put(gap[0] - .13, U + 2.12), put(gap[1] + .13, U + 2.12), .21, .14, wood, sag=0)
    with part('up_in_room'):
        planks(F, F, E, ZB - .25, U + .02, boards, .36, under=False, skip=hole)
        planks(F, ZB - .25, A, END, U + .02, boards, .36, under=False)
        dirt = M.planks_old.tinted(.30, .25, .20)  # under the boards, so that no grass shows through their joints
        for x0, z0, x1, z1 in ((T.SX + T.GO * 6, F, E, T.SZ), (T.SX, T.SZ, E, T.SZ + T.GO * 5), (F, T.SZ + T.GO * 5, E, ZB - .25), (F, ZB - .25, A, END)):
            flat([(x0, U - .06, z1), (x1, U - .06, z1), (x1, U - .06, z0), (x0, U - .06, z0)], dirt)
        timber_wall('z', F - .02, 0, W, U, U + 1.92, posts=(.2, 3.0, 5.4, 7.6, 9.8, 11.9))
        for x in (.36, 3.0, 5.4, 7.6, 9.8, 11.6):
            beam((x, U + 1.86, F + .02), (x, U + 2.10, F + .52), .12, .13, dark, sag=0)
        run_('x', F - .10, .1, END)
        stone_block(.1, U, HZ - .62, .74, U + 1.95, HZ + .62, M.mortar.tinted(.80, .70, .60), (.42, .26), .04, top=False)
        run_('z', N, F, A, (DN, DN + .92))
        run_('x', B, F, ZB - .2, (DZ, DZ + .92))
        for z in (7.5, 9.1, 10.7):                 # the rafters over the big room show how the roof lies
            beam((F, U + high(F, z) + .06, z), (1.75, U + HIGH + .10, z), .12, .15, dark, sag=0)
        beam((E, U - .02, .2), (E, U - .02, ZB - .1), .24, .26, dark.tinted(.8, .74, .7), sag=0)
        flat([(0, U - .05, GZ), (XB, U - .05, GZ), (XB, U + .42, GZ), (0, U + .42, GZ)], pale)
        beam((-.05, U + .44, GZ - .05), (XB, U + .44, GZ - .05), .22, .10, dark, sag=0)
        y0, x9, z9 = U - 2.2, T.SX + T.GO * 6, T.SZ + T.GO * 5 + .06        # the stairhead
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
        door_leaf(DN + .02, U + .04, N - .02, .88, 1.98, M.oak.tinted(1.0, .78, .58), open_=58)
    ky, kz = (TOP - FOOT) / HALF, (WING[0][0] - WING[1][0]) / (WING[1][1] - WING[0][1])       # the slates over the eaves stay in the picture
    slope(ZB + .3, GZ + .45, (FOOT + .62, MX + HALF - .62 / ky), (FOOT, MX + HALF), 'up_in_room', rows=2, parts=1, axis='z', seg=.8)
    slope(XB + .3, W + .42, (FOOT + .62, WING[1][1] - .62 / kz), WING[1], 'up_in_room', rows=2, parts=1, seg=.8)

    floor, LIGHTER = U + .02, (1.5, 1.42, 1.34)

    def own(i, x, z, way='S', cell=None, size=(1, 1), tag=None, scale=1.0, tint=None):
        place('home_' + i, x, floor, z, way, tint, scale)
        if cell:
            S.piece(tag or i, cell, size, way, floor=1, at=(x, z))

    def bed(cell, size, x, z, tint, by):
        place('bed', x, floor, z, 'S', tint, np.array(by))
        S.piece('bed', cell, size, 'S', 'bed', floor=1, at=(x, z))
    with part('up_in_furniture'):
        # the big room: a broad bed, a round table by the window's seat
        bed((1, 6), (2, 2), 2.05, 6.92, (1, .72, .62), (1.24, 1.10, 1.32))
        own('nightstand', .92, 6.12, 'S', (0, 6))
        own('wardrobe', 3.42, 6.22, 'S', (3, 6), tint=LIGHTER, scale=.92)
        own('washstand', 1.42, 9.15, 'E', (1, 9), scale=.76)
        f.round_table(S, (3, 9), floor, chairs='NE', floor=1, off=(.35, .35), out=.80, scale=.72)
        f.chest(S, (5, 6), 'W', floor, 1, (.45, .10))
        own('potted_tree', 5.95, 11.05, 'S', (5, 11), scale=.8)
        # the wing: two beds
        bed((8, 0), (1, 2), 8.62, 1.44, (.85, 1.0, .75), (.90, 1.0, 1.26))
        bed((10, 0), (1, 2), 10.62, 1.44, (.95, .80, .62), (.90, 1.0, 1.26))
        own('nightstand', 9.62, .70, 'S', (9, 0))
        own('washstand', 8.32, 4.85, 'E', (8, 4))
        f.small_table(S, (10, 4), 'W', floor, 1, off=(.15, .10), out=.72)
        f.chest(S, (11, 2), 'W', floor, 1, (-.25, .45))
        # the landing: books and a chair by the chimney, linen, a sideboard
        f.bookshelf(S, (0, 3), 'E', floor, 1, along=-.12)
        f.armchair(S, (1, 4), 'E', floor, 1, off=(.05, .02), turn=-20)
        f.low_table(S, (2, 4), floor, 1, off=(.25, .20))
        f.shelf(S, (3, 0), (2, 1), floor, 1, high=1.75, boards=3)
        for y in (.46, .98, 1.50):
            for i in range(4):
                obox((3.32 + i * .45, floor + y + .10, .62), (.34, .16 + .04 * (i % 2), .30), M.cloth.tinted(*((.95, .90, .80), (.70, .42, .34), (.85, .82, .74), (.45, .52, .56))[(i + int(y * 2)) % 4]), ry=R.uniform(-6, 6))
        own('sideboard', 6.15, .84, 'S', (5, 0), (2, 1), tint=LIGHTER, scale=.9)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((2.6, 8.35, 2.7, 1.0, (.95, .62, .50), (.40, .26, .14)), (3.85, 10.0, 2.5, 2.1, (.55, .70, .82), (.24, .26, .30)), (4.7, 2.65, 3.9, 1.5, (.80, .46, .38), (.34, .22, .13)),
                                       (2.1, 4.45, 2.1, 1.4, (.66, .74, .48), (.30, .28, .16)), (9.65, 3.15, 2.2, 1.1, (.66, .74, .48), (.30, .28, .16))):
            c.rug(x, z, w, d, U + .035, tint, edge)
        for cell, size in (((4, 2), (2, 1)), ((9, 2), (1, 2))):
            S.piece('carpet', cell, size, floor=1)
        place('portrait_man', 6.15, U + 1.22, F + .05, 'S', scale=.80)
        c.picture('z', F + .02, 9.62, U + 1.35, .8, .5, M.canvas.tinted(1.2, 1.05, .8))
        place('portrait_woman', 2.05, U + 1.62, N + .12, 'S', scale=.55)
        for z, col in ((2.35, (.36, .40, .52)), (2.65, (.55, .30, .20))):
            c.coat(B + .14, U + 1.80, z, col)
        beam((B + .13, U + 1.83, 2.15), (B + .13, U + 1.83, 2.85), .05, .1, M.oak)
        box(1.75, U, 11.70, 5.25, U + .42, 12.22, wood, 'x')      # the seat in the big window
        for x in (2.63, 4.37):
            obox((x, U + .47, 11.96), (1.66, .10, .46), M.cloth.tinted(.80, .62, .42))
        for x, z, h, power in ((.92, 6.12, .60, 24), (3.85, 9.85, .60, 34), (9.62, .70, .60, 30), (10.65, 4.60, .775, 28), (6.0, .80, .90, 26), (2.75, 4.70, .44, 18)):
            c.candle(S, x, floor + h, z, power)
        for x, y, power in ((7.35, F, 26), (11.35, F, 34), (2.75, F, 26)):
            o.wall_lamp(S, 'z', y, x, U + 1.50, power)
        o.wall_lamp(S, 'x', B + .08, 5.6, U + 1.25, 30)
        for x, z, power in ((3.4, 8.9, 40), (9.8, 3.2, 28), (3.2, 3.2, 34)):      # what the pale walls throw back
            lamp('B', (x, U + 1.9, z), power, CANDLE, .5, note=False)
    S.room('guest_room', (1, 6, 5, 10), floor=1)
    S.room('guest_room', (8, 1, 10, 5), floor=1)
    S.room_door((4, 5), (4, 4), floor=1)
    S.room_door((7, 3), (6, 3), floor=1)
    S.floors[1]['solid'] = ['#' * 12, '##.....#...#', '##.....#...#', '#..........#', '#......#...#', '####.###...#', '#.....######'] + ['#.....#     '] * 4 + ['#######     ']


def make(plan, preview):
    S = Set('tavern_corner', W, D, 2, seed=17, storey=H, height=8.3, types=['tavern'], plan=plan, res=1536)
    S.info['since'] = 9
    S.info['waits'] = True      # no town takes it before the owner's yes
    S.focal = [1.2, .8, HZ]
    S.view = [5.2, .8, 6.0]
    S.skins = {'plaster': {}, 'stone': {'0': 2, '1': 2}, 'log': {'0': 6, '1': 6}}
    for z in range(ZB - 1, D):  # the L: no floor east of the hall
        for x in range(XB - 1, W):
            S.solid[z][x] = '#' if z == ZB - 1 or x == XB - 1 else ' '
    if BACK:
        S.set_door(2, 0, (2, 1))
        S.piece('carpet', (2, 2), (1, 1))
    else:
        S.set_door(3, 11, (3, 10))
    S.room('taproom', public=True)
    S.wall(9, 3, 11, 3)
    S.room('kitchen', [[x, 1] for x in range(T.BX, 9)])
    S.room('storeroom', (9, 1, 10, 2))
    S.room_door((7, 2), (7, 1))
    S.room_door((8, 1), (9, 1))
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    for step in (floor_and_hearth, structure, T.bar, seats, clutter_, front, above, T.stair, upstairs):
        step(S)
    if preview:
        T.TOPS = TOPS
        T.preview_props(S)
        with part('roof_preview'):
            c.painted_smoke(.45, 8.5, HZ, 5.0)
    S.spill((2.7, .5, .5) if BACK else (DX, .5, 11.5), 6.0)
    for x, z in ((1.42, D), (5.62, D), (9.5, ZB)):
        S.spill((x, .9, z + .45), 4.5, power=1.1)
    sun()
    return S


run(make)
