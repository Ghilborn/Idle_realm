"""The farmhouse: a low L of fieldstone under thatch, its kitchen garden in the corner of the L.

A farmer's family and a farmhand live here. One steps out of the yard into the kitchen (tools, flour, the stove); behind it the hall with the great fire,
where they eat and spin. As in old farmhouses one chimney stands in the middle and warms the hall and the rooms above it.

      0 1 2 3 4 5 6 7 8 9 0 1
  0   S S S . # . d d . . w .     S stair   d sideboard   w spinning wheel
  1   S . . . # a . . . . . .     a armchair
  2   S . . . H H . b T b . .     H hearth on the inner wall, looks east
  3   o . . . H H . b T b . .     o stove   T long table, b its benches
  4   . . . . # . . b T b . .
  5   h . . . . . . . . . c .     h dresser with the plates, c cradle
  6   f . . . # # # # # # # #     f flour
  7   s . . K                     s seed sacks under the tools   K kitchen table
  8   # # D # #                   garden and hen coop in the corner of the L
Upstairs: a landing, the children's room under the front gable, the parents' room with the loom.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k  # noqa: E402
from setkit.bring import bring  # noqa: E402
from setkit.farm import BOARD, STRAW, boards, cabbage, churn, cradle, ham, mat, thatch, thatch_ridge as cap, verge  # noqa: E402
f, c, o = furniture, clutter, outside

W, D, H, F = 12, 9, 2.6, .30
XB, ZB = 5, 7               # the kitchen wing is as wide as XB; the hall's front stands at ZB
XI = 4.72                   # the face of the wall between kitchen and hall
HZ = 2.95                   # the hearth's middle
DX = 2.5                    # the middle of the door
BACK = '--plan=back' in sys.argv   # the street is to the north: the door is beside the stair
BX = 3.5                    # its middle there
RZ, TOP, FOOT, BACK_EAVE = 3.5, 7.15, 2.72, 4.75        # the hall's ridge, its eaves in front and behind
RX, WTOP, HALF = 2.5, 6.35, 2.98                        # the wing's ridge, half its width
GZ = 9.02
STONE, SILL = M.fieldstone.tinted(1.42, 1.27, 1.06), M.oak.tinted(.42, .36, .32)
main = lambda z: TOP - (z - RZ) * (TOP - FOOT) / 3.98 if z > RZ else TOP - (RZ - z) * (TOP - BACK_EAVE) / 3.95
wing = lambda x: WTOP - abs(x - RX) * (WTOP - FOOT) / HALF


def stairs_():
    """tavern_hearth's stair for a lower storey."""
    import types
    m = types.ModuleType('hearth_stair')
    m.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tavern_hearth.py')
    s = open(m.__file__, encoding='utf-8').read()
    for a, b in (("\nrun(make)", "\n"), ("W, D, H = 18, 12, 3.2", "W, D, H = 12, 9, 2.6"), (".74, 1.78,", ".74, 1.28,"), ("(x, 1.9, SZ + .02)", "(x, 1.36, SZ + .02)"), ("(1.5, 1.9, SZ + .02), (2.48, 1.9, SZ + .02)", "(1.5, 1.38, SZ + .02), (2.48, 1.38, SZ + .02)")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(compile(s, m.__file__, 'exec'), m.__dict__)
    return m


T = stairs_()


def back_door():
    """The street door in the kitchen's north wall, seen from the room: a frame and a leaf that is shut."""
    with part('in_street_door'):                    # (the game opens it)
        door_leaf(BX - .46, .03, F - .10, .92, 2.06, M.oak.tinted(.72, .60, .50))
    with part('in_walls'):
        for u in (BX - .52, BX + .52):
            beam((u, 0, F), (u, 2.12, F), .15, .22, M.oak.tinted(.62, .5, .4), sag=0)
        beam((BX - .68, 2.16, F), (BX + .68, 2.16, F), .24, .16, M.oak.tinted(.62, .5, .4), sag=0)
        flat([(BX - .5, .005, F + .1), (BX + .5, .005, F + .1), (BX + .5, .005, -.05), (BX - .5, .005, -.05)], M.mortar.tinted(.8, .72, .62))


# --- the ground floor --------------------------------------------------------------------------------

def floors_(S):
    with part('in_floor'):
        apron = lambda x, z: x < 6.55 + .12 * math.sin(z * 6) and abs(z - HZ) < 1.28
        planks(XI + .02, F, W - F, ZB - F, 0, M.oak.tinted(.74, .58, .45), .27, skip=apron)
        flags(XI + .02, HZ - 1.26, 6.6, HZ + 1.26, .012, M.mortar.tinted(.64, .56, .48), (.58, .48))
        flags(F, F, XI - .24, ZB, .0, M.mortar.tinted(.80, .69, .56), (.66, .54))
        flags(F, ZB, XB - F, D - F, .0, M.mortar.tinted(.80, .69, .56), (.66, .54))
        flags(XI - .26, 5.1, XI + .04, 6.1, .006, M.mortar.tinted(.72, .62, .5), (.5, .3))
        if not BACK:
            flags(DX - .5, D - F - .02, DX + .5, D + .02, .006, M.mortar.tinted(.8, .72, .62), (.5, .3))


def walls_(S):
    lime = M.plaster.tinted(1.05, .99, .88)
    with part('in_walls'):
        timber_wall('x', F - .02, 0, D, 0, H, posts=(.1, 2.95, 5.95, 8.9), rail=(), wall=lime, braces=((3.1, 1.6, 3.9, 2.5),))
        timber_wall('z', F - .02, 0, W, 0, H, posts=(.2, 2.7, 4.6, 8.05, 9.5, 11.9), holes=((BX - .5, BX + .5, 0, 2.1),) if BACK else (), wall=M.plaster.tinted(1.05, .95, .80), braces=((11.8, 1.3, 10.6, 2.5),))
        window('z', F + .03, 8.78, 1.12, .95, .85, lit=None, curtain=.3)
        k.wall('x', XI, F, ZB - .28, 0, 2.42, gaps=((5.18, 6.12, 2.02),), look='plaster', tint=(1.05, .95, .80))
        k.doorway('x', XI, 5.18, 6.12, 2.02, 0, M.oak.tinted(.7, .56, .44))
        rough = M.mortar.tinted(.76, .67, .57)
        soot = lambda u, v: 1 - .60 * max(0, 1 - abs(u - 1.2) / .9) * max(0, min(1, (2.9 - v) / 1.2)) * R.uniform(.7, 1)
        stone_block(XI, 0, HZ - 1.20, XI + .22, 2.55, HZ + 1.20, rough, (.35, .22), .045, skew=.07, tone=soot)
        beam((XI + 1.02, 1.50, HZ - 1.12), (XI + 1.02, 1.50, HZ + 1.12), .36, .13, M.oak.tinted(.62, .50, .42), sag=.02, segs=5)
    with part('in_beams'):                          # two joists show how low the ceiling is; herbs and hams hang from them
        for z in (.98,):
            beam((XI + .1, H - .10, z), (W - .1, H - .10, z), .20, .20, sag=.02)
        c.herbs(7.0, H - .20, .98, 1.0), c.herbs(7.55, H - .20, .98, .8), c.herbs(9.7, H - .20, .98, 1.1)


def hall(S):
    with part('in_furniture'):
        place('fireplace', XI + .60, 0, HZ, 'E', scale=1.12)
        S.piece('cooking_pot', (4, 2), (2, 2), 'E', 'workstation', use=(6, 3), craft='cooking')
        f.long_table(S, (8, 2), (1, 3), off=(.05, -.05))
        f.armchair(S, (5, 1), 'S', off=(.55, .02), turn=-28)
        place('home_sideboard', 7.0, 0, F + .36, 'S')
        S.piece('table', (6, 0), (2, 1), 'S')
        place('st_spinning', 10.45, 0, .98, 'S', scale=.96)
        S.piece('spinning_wheel', (10, 0), (1, 1), 'S')
        craft.seat(S, (10, 1), 'N', off=(-.05, .42)), craft.mark(S, 'tailoring', 'spinning_wheel')
    with part('in_props'):
        cradle(S, 6.72, .02, 4.92, 38)
        S.piece('cradle', (6, 4), (1, 1), 'E')
        c.hearth_fire(S, XI + .84, .11, HZ, .30, 560, (1, 0, 0))
        f.cooking_pot(S, None, h=.62, at=(XI + .78, HZ), plan=False)
        tube([(XI + .78, 1.13, HZ), (XI + .76, 1.4, HZ)], .012, M.iron, 4)
        place('home_hide_rug', 6.62, .02, 3.05, 'E', scale=.78)
        place('cat', 6.45, .06, 3.15, 200)
        c.logs_pile(XI + .30, .02, 4.40, .44, .50, .40, 'z')
        for i in range(3):
            c.candle(None, XI + 1.0, 1.57, HZ - .92 + i * .13, 0, R.uniform(.07, .15), 'A')
        place('jug', XI + 1.0, 1.57, HZ + .75, 'E')
        place('plate', XI + .98, 1.60, HZ + .32, 'E', rx=70)
        for z, power in ((2.55, 30), (4.2, 24)):
            c.candle(S, 8.55, .79, z, power)
        o.wall_lamp(S, 'z', F, 9.75, 1.62, 26)
        o.wall_lamp(S, 'z', F, 5.45, 1.70, 24)
        for x, z, power, cell in ((9.6, 4.7, 190, 0), (7.4, 1.7, 90, 0)):
            lamp('B', (x, 2.2, z), power, CANDLE, .9, note=False)
        for x, z, col in ((10.95, 5.75, 0),):
            place('home_basket_fruit', 10.35, 0, 5.95, 20, scale=1.1)
            place('fine_one_sack', 9.75, 0, 6.05, 40), f.sack(S, at=(9.22, 6.18), s=.95, plan=False)
            S.piece('sack', (9, 5), (2, 1), 'N')
        c.dog(9.95, .02, 2.55, 115)
        c.rug(8.55, 3.45, 2.9, 3.6, tint=(.62, .40, .30), edge=(.30, .24, .15))
    with part('in_furniture'):
        c.picture('z', F + .02, 6.35, 1.62, .62, .5, M.canvas.tinted(1.3, 1.15, .85))
        place('home_produce_table', 11.12, 0, 4.15, 'W')
        S.piece('table', (11, 3), (1, 2), 'W')
        f.chest(S, (11, 2), 'W', 0, 0, (-.30, .10))
        S.piece('carpet', (7, 2), (3, 3))


def kitchen(S):
    with part('in_furniture'):
        place('home_stove', .92, 0, 3.72, 'E', scale=.98)
        S.piece('stove', (0, 3), (1, 1), 'E')
        place('home_hutch', F + .30, 0, 4.98, 'E', scale=(1.12, 1, 1))
        S.piece('shelf', (0, 4), (1, 2), 'E')
        place('home_barrel_flour', .68, 0, 5.98, 'E', scale=1.05)
        S.piece('barrel', (0, 6), (1, 1), 'E')
        place('home_kitchen_table', 4.22, 0, 7.62, 'W', scale=.96)
        S.piece('table', (3, 7), (1, 1), 'W')
        if not BACK:
            f.keg(S, (3, 0))
        f.stool(S, (3, 6), off=(-.08, .12))
        S.piece('basket', (1, 7), (1, 1), 'N')
        place('home_tool_wall', F + .56, .28, 7.62, 'E', scale=1.05)
        place('fine_sacks', .82, 0, 7.72, 'E', scale=.86)
        S.piece('sack', (0, 7), (1, 1), 'E')
        if not BACK:
            place('home_herb_rail', 3.62, .30, F + .52, 'S')
        churn(.70, 0, 6.62, 1.12)
        c.coat(F + .06, 1.92, 6.62, (.36, .30, .24))
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 4.30, 1.80, 26)
        o.wall_lamp(S, 'x', F, 6.02, 1.78, 26)
        c.candle(S, 4.25, .90, 7.05, 26)
        for x, z, power in ((2.3, 4.9, 205), (2.5, 7.3, 105), (3.2, 1.9, 130)):
            lamp('B', (x, 2.2, z), power, CANDLE, .9, note=False)
        place('home_basket_roots', 1.42, 0, 8.34, 30), place('home_basket_greens', .82, 0, 8.42, 70)
        place('fine_bucket', 1.30, 0, 6.55, 60, scale=.9)
        mat(2.55, 5.05, 1.2, 1.9)
        beam((F, 2.42, 6.35), (XI - .1, 2.42, 6.35), .16, .16, M.beam, sag=.01)
        for x in (1.5, 2.1, 2.7, 3.3):
            c.herbs(x, 2.34, 6.35, R.uniform(.8, 1.1)) if x != 2.7 else ham(x, 2.34, 6.35)
        for x, z, a in ((4.28, .62, 4), (4.44, .60, -7)) if BACK else ((3.55, 8.52, 4), (3.72, 8.50, -7)):                      # two pairs of boots by the door
            for u in (0,):
                lathe([(.055, 0), (.05, .22), (.06, .26)], (x, .02, z), M.leather.tinted(.62, .5, .4), 7, cap=False)
                obox((x, .05, z - .07), (.09, .08, .19), M.leather.tinted(.62, .5, .4), ry=a)
        S.prop_slot('shelf', (.6, .95, 5.12))


# --- the outside ---------------------------------------------------------------------------------------

RUNS = ([('z', D, 0, XB)] if BACK else [('z', D, 0, DX - .5), ('z', D, DX + .5, XB)]) + [('x', XB, ZB, D), ('z', ZB, XB, W), ('x', W, 0, ZB)]


def front(S):
    wall = lambda ax, at, a, b, y, high, size=(.46, .25), depth=.055: stones((a, y, at) if ax == 'z' else (at, y, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, high, STONE, size, depth)
    with part('stub'):
        for ax, at, a, b in RUNS:
            wall(ax, at, a, b, -.1, .40)
            beam(*(((a, .35, at - .15), (b, .35, at - .15)) if ax == 'z' else ((at - .15, .35, a), (at - .15, .35, b))), .34, .1, SILL)
    with part('front_wall'):
        for ax, at, a, b in RUNS:
            wall(ax, at, a, b, .38, H - .36)
            # a dark back, so that no light comes through the joints
            q = [(a, 0, at - .05), (b, 0, at - .05), (b, H, at - .05), (a, H, at - .05)] if ax == 'z' else [(at - .05, 0, b), (at - .05, 0, a), (at - .05, H, a), (at - .05, H, b)]
            flat(q, M.mortar.tinted(.5, .45, .4))
        if not BACK:
            stones((DX - .5, 2.24, D), (1, 0, 0), (0, 1, 0), 1.0, .30, STONE, (.4, .2), .05)
        for x, z in ((XB, D), (W, ZB)):                # dressed corners
            for i in range(9):
                w = (.40, .26)[i % 2]
                stone_block(x - w, .0 + i * .285, z - (.26, .40)[i % 2], x + .06, .275 + i * .285, z + .06, M.mortar.tinted(1.0, .93, .82), (.5, .3), .012)
        for x, w, lv, cu in ((1.05, .85, .9, .2), (4.05, .85, 1.0, .1)):
            hole(S, 'z', D, x, w, lv, cu)
        for x, lv, cu in ((6.65, .95, .15), (10.25, .9, .3)):
            hole(S, 'z', ZB, x, 1.05, lv, cu)
        hole(S, 'x', XB, 8.05, .85, .85, .2)
        hole(S, 'x', W, 3.5, 1.05, .8, .2)
    if BACK:
        return
    with part('front_door'):
        door_leaf(DX - .5, .03, D + .0, 1.0, 2.16, M.oak.tinted(.72, .60, .50))
        flat([(DX - .5, 1.12, D + .035), (DX + .5, 1.12, D + .035), (DX + .5, 1.17, D + .035), (DX - .5, 1.17, D + .035)], M.beam.tinted(.4, .36, .32))    # a door in two halves


def hole(S, ax, at, mid, w, level, curtain):
    """A window set into the stone, with a timber over it and painted shutters."""
    window(ax, at + .055, mid, 1.02, w, .98, level=level, curtain=curtain, wood=M.oak.tinted(.62, .52, .42))
    put = k.spots(ax, at)
    beam(put(mid - w / 2 - .26, 2.13, .03), put(mid + w / 2 + .26, 2.13, .03), .16, .17, M.beam, sag=0)
    stone = M.mortar.tinted(1.0, .93, .82)
    beam(put(mid - w / 2 - .12, .95, .07), put(mid + w / 2 + .12, .95, .07), .18, .10, stone, sag=0)
    for s in (-1, 1):                                  # shutters folded back
        for i in range(2):
            u = mid + s * (w / 2 + .17 + i * .155)
            q = (.148, .96, .035)
            obox(put(u, 1.51, .085), q if ax == 'z' else (q[2], q[1], q[0]), M.oak.tinted(.50, .60, .60), grain='h')
        for y in (1.22, 1.80):
            a, b = put(mid + s * (w / 2 + .10), y, .11), put(mid + s * (w / 2 + .40), y, .11)
            beam(a, b, .03, .07, M.oak.tinted(.40, .48, .48), sag=0)
    p = put(mid, 1.45, .6)
    lamp('B', p, 6, CANDLE, .35, note=False)


def yard(S):
    """The kitchen garden, the hens and what lies about."""
    with part('base'):
        if BACK:                                       # herbs where the other plan has its door
            for i in range(4):
                o.foliage(2.05 + i * .42, -.02, D + .42, .30, 34, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        else:
            o.steps(DX - .72, DX + .72, D, .05, 1, .55)
        for i in range(0 if BACK else 9):
            rock((DX + math.sin(i * 1.3) * .35, -.10, D + .85 + i * .42), (R.uniform(.45, .7), .10, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))
        flags(XB + .02, ZB + .02, 7.65, 9.0, -.085, M.mortar.tinted(.74, .67, .57), (.66, .54))
        # the bed: dark earth between boards, four rows
        x0, x1, z0, z1 = 7.95, 11.75, 7.52, 9.02
        flat([(x0, .02, z1), (x1, .02, z1), (x1, .02, z0), (x0, .02, z0)], M.mud.tinted(.80, .66, .52))
        for i in range(4):
            z = z0 + .24 + i * .34
            tube([(x0 + .06, .02, z), (x0 + 1.3, .05, z + .02), (x0 + 2.5, .04, z - .02), (x1 - .06, .02, z)], .13, M.mud.tinted(.92, .76, .60), 6)
        for a, b in (((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))):
            beam((a[0], .06, a[1]), (b[0], .06, b[1]), .07, .26, BOARD, sag=0)
        for i, kind in enumerate(('green', 'roots', 'red', 'beans')):
            z = z0 + .24 + i * .34
            for j in range(9 if kind in ('green', 'red') else 13):
                n = 9 if kind in ('green', 'red') else 13
                x = x0 + .25 + j * (x1 - x0 - .5) / (n - 1) + R.uniform(-.04, .04)
                if kind in ('green', 'red'):
                    cabbage(x, .08, z, R.uniform(.80, 1.1), kind == 'red')
                elif kind == 'roots':
                    o.foliage(x, .16, z, .11, 9, M.leaves.tinted(.9, 1.1, .6), 1.5, .10)
        for j in range(6):                             # beans on poles at the back would hide the wall: they stand in front, thin
            x = x0 + .4 + j * .6
            tube([(x, .0, z1 - .22), (x + .02, .72, z1 - .22)], .016, M.bark, 4)
            o.foliage(x, .36, z1 - .22, .16, 14, M.leaves.tinted(.85, 1.0, .55), 1.9, .085)
        for x, z in ((W + .28, 1.0), (W + .30, 6.4), (.1, D + .35)):
            o.foliage(x, .12, z, .36, 42, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        c.logs_pile(W + .08, -.08, 2.25, 1.75, .85, .42, 'z', .085)
        f.bench(S, (0, D), (2, 1), plan=False)
        o.tub(3.75, D + .40, -.09)
    with part('front_wall'):
        f.barrel(S, at=(XB + .45, ZB + .50), plan=False, h=-.09)
        bring('st_coop_lo', 6.72, -.08, 7.98, 25, .95)
        if BACK:
            return
        c.lantern(S, DX + .92, 1.55, D + .30, 70, 1.2, hang=.35)
        # a small lean-to roof of thatch over the door, on two brackets
        for q in (-1, 1):
            beam((DX + q * .86, 2.27, D), (DX + q * .86, 2.27, D + .92), .12, .13, M.beam, sag=0)
            beam((DX + q * .86, 1.55, D + .06), (DX + q * .86, 2.22, D + .76), .10, .11, M.beam)
            beam((DX + q * .86, 2.86, D + .04), (DX + q * .86, 2.34, D + .96), .09, .10, M.beam, sag=0)
        beam((DX - 1.0, 2.30, D + .88), (DX + 1.0, 2.30, D + .88), .12, .12, M.beam, sag=0)


# --- roofs and gables -----------------------------------------------------------------------------------

def roofs(S):
    with part('up_front'):
        boards('z', GZ, -.02, XB + .02, H, lambda x: wing(x) - .10, RX, 2.05)
        boards('x', W, 0, ZB + .02, H, lambda z: main(z) - .10, RZ, 2.10)
        window('z', GZ + .03, RX, H + .82, 1.05, 1.0, level=.85, curtain=.25, wood=M.oak.tinted(.62, .52, .42))
        window('x', W + .03, RZ, H + .70, .95, 1.0, level=.6, curtain=.3, wood=M.oak.tinted(.62, .52, .42))
        window('x', W + .03, RZ, H + 2.45, .5, .55, bars=(2, 2), level=.35, wood=M.oak.tinted(.62, .52, .42))
        flat([(XB, H - .05, GZ), (XB, H - .05, ZB), (XB, wing(XB) - .05, ZB), (XB, wing(XB) - .05, GZ)], BOARD)
        # what closes the space under the roofs to the north and west
        flat([(W, H - .1, .02), (0, H - .1, .02), (0, main(0), .02), (W, main(0), .02)], BOARD)
        flat([(.02, H - .1, 0), (.02, H - .1, ZB), (.02, main(ZB) - .1, ZB), (.02, TOP - .12, RZ), (.02, main(0) - .1, 0)], BOARD)
        flat([(.02, H - .1, ZB), (.02, H - .1, D), (.02, wing(0) - .05, D), (.02, wing(0) - .05, ZB)], BOARD)
        # the dormer over the hall
        u, v, w = 8.45, 5.72, .82
        y = main(v)
        flat([(u - w, y, v), (u + w, y, v), (u + w, y + .92, v), (u, y + 1.55, v), (u - w, y + .92, v)], BOARD)
        window('z', v, u, y + .22, .85, .72, bars=(2, 2), level=.6, curtain=.3, wood=M.oak.tinted(.62, .52, .42))
        flat([(u + w, y, v), (u + w, y + .92, v - .95), (u + w, y + .92, v)], BOARD)
    thatch(-.40, W + .38, (TOP, RZ), (FOOT, RZ + 3.98), 'roof_1', hidden=lambda x, t: abs(x - RX) < HALF and wing(x) > TOP + (FOOT - TOP) * t + .10)
    thatch(-.40, W + .38, (TOP, RZ), (BACK_EAVE, -.45), 'roof_1', seg=1.2)
    thatch(RZ - .1, GZ + .42, (WTOP, RX), (FOOT, RX + HALF), 'roof_0', axis='z', sag=.04, hidden=lambda z, t: main(z) > WTOP + (FOOT - WTOP) * t + .10)
    thatch(v - 1.7, v + .30, (y + 1.72, u), (y + .72, u + 1.08), 'roof_1', axis='z', sag=0, thick=.14, seg=.5)
    if not BACK:
        thatch(DX - 1.12, DX + 1.12, (3.02, D - .02), (2.36, D + 1.10), 'front_wall', sag=0, thick=.15, seg=.5)
        with part('front_wall'):
            flat([(DX - 1.08, 2.96, D), (DX + 1.08, 2.96, D), (DX + 1.08, 2.32, D + 1.06), (DX - 1.08, 2.32, D + 1.06)], BOARD)
            verge((DX + 1.09, 3.0, D), (DX + 1.09, 2.37, D + 1.08), .065)
            verge((DX - 1.09, 3.0, D), (DX - 1.09, 2.37, D + 1.08), .065)
    with part('roof_0'):
        cap((RX, WTOP + .06, RZ + .8), (RX, WTOP + .06, GZ + .46), .19)
        flat([(RX, WTOP, RZ), (RX, WTOP, GZ + .4), (RX - HALF, FOOT, GZ + .4), (RX - HALF, FOOT, RZ)][::-1], STRAW)
        flat([(RX, WTOP - .1, RZ), (RX, WTOP - .1, GZ), (RX + HALF - .03, FOOT - .07, GZ), (RX + HALF - .03, FOOT - .07, RZ)], M.beam)
        for s in (-1, 1):
            verge((RX + s * HALF, FOOT + .02, GZ + .36), (RX, WTOP + .02, GZ + .36), .13)
        stone_block(4.18, 2.6, HZ - .52, 5.22, 8.0, HZ + .52, STONE, (.36, .22), .05)
        o.chimney(4.18, HZ - .52, 5.22, HZ + .52, 7.9, 8.15)
    with part('roof_1'):
        cap((-.45, TOP + .06, RZ), (W + .42, TOP + .06, RZ), .20)
        flat([(-.4, TOP - .05, RZ), (W + .35, TOP - .05, RZ), (W + .35, BACK_EAVE - .05, -.45), (-.4, BACK_EAVE - .05, -.45)], STRAW)
        flat([(-.3, TOP - .18, RZ), (W + .25, TOP - .18, RZ), (W + .25, FOOT + .02, 7.2), (-.3, FOOT + .02, 7.2)][::-1], M.beam)
        for z, h in ((RZ + 3.98, FOOT), (-.45, BACK_EAVE)):
            verge((W + .34, h + .02, z), (W + .34, TOP + .02, RZ), .13)
        cap((u, y + 1.76, v - 1.7), (u, y + 1.76, v + .32), .12)
        flat([(u, y + 1.70, v - 1.7), (u, y + 1.70, v + .24), (u - 1.08, y + .70, v + .24), (u - 1.08, y + .70, v - 1.7)][::-1], STRAW)
        for s in (-1, 1):
            verge((u + s * 1.05, y + .76, v + .24), (u, y + 1.74, v + .24), .08)
    S.fx('chimney_smoke', (4.7, 8.7, HZ))


# --- upstairs ----------------------------------------------------------------------------------------------

def upstairs(S):
    U, HIGH = H, 2.30
    E, N1 = W - .28, 3.02
    high = lambda x, z: max(.36, min(HIGH, max(main(z), wing(x) if z > 2.9 and x < XB + .1 else 0) - .24 - U))
    dark, wood = M.beam, M.oak.tinted(.80, .66, .54)
    boards = M.planks_old.tinted(1.12, .92, .72)
    x9, z9 = T.SX + T.GO * 6, T.SZ + T.GO * 5
    hole_ = lambda x, z: x < x9 and z < T.SZ or x < T.SX and z < z9

    def run_(ax, at, a, b, lime, gap=None, step=.5):
        put = k.spots(ax, at)
        top = (lambda u: high(at, u)) if ax == 'x' else (lambda u: high(u, at))
        n = max(1, round((b - a) / step))
        us = [a + (b - a) * i / n for i in range(n + 1)]
        if gap:
            us = sorted([u for u in us if not gap[0] - .05 < u < gap[1] + .05] + list(gap))
        for p, q in zip(us, us[1:]):
            low = U + 1.98 if gap and p >= gap[0] - .01 and q <= gap[1] + .01 else U
            if low < U + min(top(p), top(q)):
                ring = [put(p, low, .08), put(q, low, .08), put(q, U + top(q), .08), put(p, U + top(p), .08)]
                flat(ring if ax == 'z' else ring[::-1], lime)
            beam(put(p, U + top(p) + .04), put(q, U + top(q) + .04), .20, .15, dark, sag=0)
        for p, q in (((a, gap[0]), (gap[1], b)) if gap else ((a, b),)):
            beam(put(p, U + .09, .02), put(q, U + .09, .02), .16, .17, dark, sag=0)
        m = max(1, round((b - a) / 1.7))
        for i in range(m + 1):
            u = a + (b - a) * i / m
            if not (gap and gap[0] - .15 < u < gap[1] + .15):
                beam(put(u, U, .02), put(u, U + top(u), .02), .15, .15, dark, sag=0)
        if gap:
            for u in (gap[0] - .03, gap[1] + .03):
                beam(put(u, U), put(u, U + 2.0), .16, .16, wood, sag=0)
            beam(put(gap[0] - .13, U + 2.04), put(gap[1] + .13, U + 2.04), .21, .14, wood, sag=0)
    warm, blue, sand = M.plaster.tinted(1.08, .96, .80), M.plaster.tinted(.88, .98, 1.04), M.plaster.tinted(1.02, .98, .88)
    with part('up_in_room'):
        planks(F, F, E, ZB - .25, U + .02, boards, .34, under=False, skip=hole_)
        planks(F, ZB - .25, XB - .28, D - .1, U + .02, boards, .34, under=False)
        under = M.planks_old.tinted(.30, .25, .20)
        for x0, z0, x1, z1 in ((x9, F, E, T.SZ), (T.SX, T.SZ, E, z9), (F, z9, E, ZB - .25), (F, ZB - .25, XB - .28, D - .1)):
            flat([(x0, U - .06, z1), (x1, U - .06, z1), (x1, U - .06, z0), (x0, U - .06, z0)], under)
        run_('z', F - .10, 0, 4.6, sand)
        run_('z', F - .10, 4.6, W, warm)
        run_('x', F - .10, .1, N1, sand)
        run_('x', F - .10, N1, D - .1, blue)
        run_('z', N1 + .62, F, XI - .2, blue, (3.02, 3.92))
        run_('x', XI - .08, F, ZB - .3, warm, (1.02, 1.92))
        stone_block(4.18, U, HZ - .52, 5.22, U + 2.0, HZ + .52, M.mortar.tinted(.84, .74, .62), (.40, .24), .04, top=False)
        flat([(4.18, U + 1.99, HZ + .52), (5.22, U + 1.99, HZ + .52), (5.22, U + 1.99, HZ - .52), (4.18, U + 1.99, HZ - .52)], M.mortar.tinted(.3, .26, .22))
        # the cut outer wall
        for a, b in (((XB - .05, D - .08), (0, D - .08)), ((XB - .12, D - .08), (XB - .12, ZB)), ((XB - .1, ZB - .12), (W, ZB - .12)), ((W - .12, ZB), (W - .12, 0))):
            beam((a[0], U + .10, a[1]), (b[0], U + .10, b[1]), .24, .34, BOARD, sag=0)
            beam((a[0], U + .30, a[1]), (b[0], U + .30, b[1]), .28, .09, dark, sag=0)
        y0 = U - 2.0                                  # the stairhead
        for q in ([(F, y0, z9), (x9, y0, z9), (x9, y0, F), (F, y0, F)], [(F, y0, F), (x9, y0, F), (x9, U - .02, F), (F, U - .02, F)], [(F, y0, z9), (F, y0, F), (F, U - .02, F), (F, U - .02, z9)]):
            flat(q, M.planks_old.tinted(.34, .28, .24))
        T.steps(6)
        way = [(x9, T.SZ + .06), (T.SX + .06, T.SZ + .06), (T.SX + .06, z9 + .06), (F + .05, z9 + .06)]
        for a, b in zip(way, way[1:]):
            beam((a[0], U + .98, a[1]), (b[0], U + .98, b[1]), .08, .08, M.table, sag=0)
            beam((a[0], U + .06, a[1]), (b[0], U + .06, b[1]), .10, .12, dark, sag=0)
            m = max(2, round(math.dist(a, b) / .24))
            for i in range(m + 1):
                x, z = a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m
                beam((x, U + .05, z), (x, U + (1.10 if i in (0, m) else .96), z), *((.11, .11) if i in (0, m) else (.04, .04)), wood, sag=0)
    # the thatch over the eaves stays in the picture
    e1, e2 = (TOP - FOOT) / 3.98, (WTOP - FOOT) / HALF
    thatch(XB + .45, W + .38, (FOOT + .52, RZ + 3.98 - .52 / e1), (FOOT, RZ + 3.98), 'up_in_room', sag=.03)
    thatch(ZB + .35, GZ + .42, (FOOT + .52, RX + HALF - .52 / e2), (FOOT, RX + HALF), 'up_in_room', axis='z', sag=.02)

    fl, LIGHT = U + .02, (1.5, 1.42, 1.34)

    def own(i, x, z, way='S', cell=None, size=(1, 1), tag=None, scale=1.0, tint=None):
        place('home_' + i, x, fl, z, way, tint, scale)
        if cell:
            S.piece(tag or i, cell, size, way, floor=1, at=(x, z))

    def bed(cell, size, x, z, tint, by, way='S'):
        place('bed', x, fl, z, way, tint, np.array(by))
        S.piece('bed', cell, size, way, 'bed', floor=1, at=(x, z))
    with part('up_in_furniture'):
        # the parents: a broad bed, a cradle's place beside it is in the hall; the loom in the light of the dormer
        bed((6, 0), (2, 2), 7.15, 1.22, (1.0, .74, .60), (1.22, 1.08, 1.32))
        own('nightstand', 5.98, .62, 'S', (5, 0))
        place('st_loom', 9.92, fl, F + .68, 'S', scale=.94)
        S.piece('loom', (9, 0), (2, 1), 'S', floor=1)
        place('home_basket_grain', 10.85, fl, 2.15, 30)
        craft.seat(S, (9, 1), 'N', fl, 1, (.42, .35)), craft.mark(S, 'tailoring', 'loom', use=(9, 1), floor=1)
        own('wardrobe', 5.04, 4.50, 'E', (5, 4), tint=LIGHT, scale=.92)
        f.small_table(S, (8, 5), 'WE', fl, 1, off=(.05, -.05), out=.72)
        f.bench(S, (6, 2), (2, 1), 'S', fl, 1, off=(.15, .12))
        own('clothes_table', 11.12, 3.35, 'W', (10, 3), (1, 1), 'table', .86)
        own('washstand', 8.42, .64, 'S', (8, 0), scale=.74)
        f.chest(S, (10, 5), 'W', fl, 1, (.55, -.12))
        place('home_parcels', 5.35, fl, 5.75, 20, scale=.85)
        # the children: two beds, a chest of toys
        bed((1, 4), (1, 2), 1.55, 5.00, (.55, .62, 1.7), (.92, .95, 1.16))
        bed((0, 7), (2, 1), 1.38, 7.72, (1.0, .92, .55), (.92, .92, 1.16), 'E')
        own('nightstand', .72, 6.60, 'E', (0, 6), scale=.9)
        f.chest(S, (4, 7), 'W', fl, 1, (-.28, .30))
        f.low_table(S, (3, 6), fl, 1, off=(.30, -.10), size=(.60, .85))
        f.stool(S, (3, 5), fl, 1, (.10, .15))
        place('home_basket_grain', 2.35, fl, 8.35, 0, (1.0, .7, .6))
        # the landing: linen
        f.shelf(S, (3, 0), (1, 1), fl, 1, high=1.70, boards=3)
        for y in (.46, .96, 1.46):
            for i in range(2):
                obox((3.32 + i * .38, fl + y + .10, .58), (.32, .15 + .04 * (i % 2), .30), M.cloth.tinted(*((.95, .90, .80), (.70, .42, .34), (.85, .82, .74), (.45, .52, .56))[(i + int(y * 2)) % 4]), ry=R.uniform(-6, 6))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((7.75, 3.75, 3.3, 1.9, (.80, .46, .38), (.34, .22, .13)), (3.35, 2.0, 1.3, 1.3, (.66, .74, .48), (.30, .28, .16))):
            c.rug(x, z, w, d, U + .035, tint, edge)
        S.piece('carpet', (6, 3), (3, 2), floor=1)
        for x, z, t in ((9.05, 1.62, (.80, .30, .22)), (9.32, 1.80, (.92, .86, .70)), (9.16, 1.95, (.36, .44, .60))):    # wool for the loom
            lathe([(0, 0), (.09, .03), (.12, .11), (.09, .19), (0, .22)], (x, fl, z), M.cloth.tinted(*t), 8)
        place('home_hide_rug', 2.85, U + .04, 6.45, 'S', scale=.86)
        place('jug', 8.32, fl + .77, 5.62, 40), place('books', 8.70, fl + .77, 5.62, 70)
        c.picture('z', F + .02, 7.15, U + 1.62, .72, .46, M.canvas.tinted(1.2, 1.05, .8))
        ball = lathe([(0, 0), (.09, .03), (.12, .12), (.09, .21), (0, .24)], (2.42, fl + .16, 8.33), M.cloth.tinted(.95, .30, .22), 10)
        for x, z, h, power in ((5.98, .62, .60, 30), (8.62, 5.38, .775, 30), (.72, 6.60, .55, 26)):
            c.candle(S, x, fl + h, z, power)
        place('books', 3.80, fl + .47, 6.55, 30)
        o.wall_lamp(S, 'z', F, 8.72, U + 1.86, 34)
        o.wall_lamp(S, 'x', XI, 3.98, U + 1.55, 28)
        o.wall_lamp(S, 'z', N1 + .72, 2.55, U + 1.55, 28)
        o.wall_lamp(S, 'z', F, 2.95, U + 1.62, 24)
        for x, z, power in ((7.8, 3.3, 115), (9.9, 2.4, 105), (2.6, 6.4, 90), (3.2, 1.8, 50)):
            lamp('B', (x, U + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (5, 1, 10, 5), floor=1)
    S.room('bedroom', (1, 4, 3, 7), floor=1)
    S.room_door((4, 1), (5, 1), floor=1)
    S.room_door((3, 3), (3, 4), floor=1)
    S.floors[1]['solid'] = ['############', '##.........#', '##..#......#', '###.#......#', '#...#......#', '#...#......#', '#...########', '#...#       ', '#####       ']


def make(plan, preview):
    S = Set('farmhouse_yard', W, D, 2, seed=23, storey=H, height=8.4, types=['farmhouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal = [XI + .9, .7, HZ]
    S.view = [6.0, .7, 4.0]
    S.solid = [list(r) for r in ('############', '#...#......#', '#...#......#', '#...#......#', '#...#......#', '#..........#', '#...########', '#...#       ', '#####       ')]
    if BACK:
        back_door()
        S.set_door(3, 0, (3, 1))
    else:
        S.set_door(2, 8, (2, 7))
    S.room('living_room', (5, 1, 10, 5), public=True)
    S.room('kitchen', (1, 1, 3, 7))
    S.room_door((4, 5), (5, 5))
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    for step in (floors_, walls_, hall, kitchen, T.stair, front, yard, roofs, upstairs):
        step(S)
    if preview:
        T.TOPS = [(8.55, .79, 3.4, 26, 1, .9, 4)]
        with part('in_props'):                       # what the game puts on the table
            for i, x, z in (('bread', 8.45, 3.0), ('cheese', 8.72, 3.35), ('bowl_stew', 8.32, 3.75), ('bowl_stew', 8.80, 2.75), ('jug', 8.62, 3.95), ('mug_full', 8.30, 2.6), ('mug_full', 8.78, 4.35), ('apples', 8.5, 4.55)):
                place(i, x, .80, z, R.uniform(0, 360))
        with part('roof_preview'):
            c.painted_smoke(4.7, 8.6, HZ, 4.5)
    S.spill((BX, .5, .5) if BACK else (DX, .5, 8.5), 5.5)
    for x, z in ((6.65, ZB), (10.25, ZB), (4.05, D)):
        S.spill((x, .9, z + .45), 4.0, power=1.0)
    sun()
    return S


run(make)
