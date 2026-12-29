"""The tavern with the great hearth: the worked example of the set recipe (GUIDE.md 7).

One bright place: the hearth in the middle of the west wall. The bar's lamps, the candles and the far lantern stay weak.
The room follows the owner's own picture of 2026-12-24: seats by the fire, two long tables, a booth in each corner.
Front plan, 18 x 12, the street is below. Furniture along a wall stands in the wall's own row.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   S S . s s s s s s . d d v K o . B B     S the stair   B booth in the corner  s back bar  K casks  d dresser  v stove
  1   S . . b . . . . . . . . . . o . B B     b bar: it turns to the back wall
  2   . . . b b b b b / b . t t o o . B B     / the barkeeper's swinging door in the counter   t worktop   o the store's sacks and crates
  3   n . . . o o . o o . # # # # # c . .     n bench   o stools   # the kitchen's low wall
  4   . . . a . . . . . . c t t c c T c .     a armchairs   e settle   l low table   c chairs   t the table on the kitchen's wall
  5   H H . . e m M m m M m c c . . c . .     H hearth   M long tables, m their benches   T round tables
  6   H H . l e m M m m M m . . . . c . .
  7   # . . a . m M m m M m . . . c t c .
  8   k . . . . m M m m M m c . . . c . .     k bookshelf
  9   B B . . . . . . . . c T c . . . B B     booths tight into both front corners (row 11 is the wall row, as row 0 is)
 10   B B . . . . . . . . . c . . . . B B
 11   B B # # # # # # D # # # # # # # B B     D door
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
f, c, o = furniture, clutter, outside

W, D, H = 18, 12, 3.2      # the ground floor's walls are 3.2 high
F = .30                    # the drawn wall is 0.3 thick: its inner face
KZ = 3.5                   # the kitchen's low wall runs along the row z = 3
HZ = 5.9                   # the hearth's middle
RIDGE, EAVE = (9.1, 4.4), (3.30, 12.65)  # (h, z) of the big slope
GX, GW, GZ = 8.5, 2.7, 12.38   # the gable over the door: middle, half its width, its face
GE, GR = 4.7, 7.15             # its eaves and ridge
# The guest rooms in the roof and their stair. The owner, 2026-12-29: taverns serve as the inns, and "for taverns with an upstairs the
# upstairs will be the bedrooms". (From 2026-12-24 to then it had one floor.)
BACK = any(a == '--plan=back' for a in sys.argv)
BX, BN = (4, 4) if BACK else (3, 5)  # the bar's first cell and its length: in the back plan it stands one bay east


def floor_and_hearth(S):
    with part('in_floor'):
        stone = lambda x, z: x < 2.75 + .22 * math.sin(z * 5) and abs(z - HZ) < 1.5 + .15 * math.sin(x * 7)
        kitchen = lambda x, z: 10 < x < 15 and z < KZ
        planks(F, F, W - F, D - F, 0, M.oak.tinted(.66, .52, .41), .27, skip=lambda x, z: stone(x, z) or kitchen(x, z))
        flags(F, HZ - 1.45, 2.75, HZ + 1.45, .012, M.mortar.tinted(.62, .54, .46), (.62, .5))
        planks(13, F, 15, KZ, 0, M.planks_old.tinted(1.0, .92, .80), .24)  # the store has boards, the kitchen tiles
        flags(10, F, 13, KZ, 0, M.terracotta.tinted(.75, .72, .7), (.42, .42), .012)
        planks(*((2.2, -.02, 3.15, F + .02) if BACK else (8, D - F - .02, 9, D + .02)), .01, under=False)
    if BACK:
        with part('in_street_door'):  # this door is in a wall that stays
            door_leaf(2.2, .03, .20, .95, 2.28, M.oak.tinted(.75, .6, .5))
        with part('in_walls'):
            for x in (2.14, 3.21):
                beam((x, 0, F - .02), (x, 2.4, F - .02), .16, .16, sag=0)
            beam((2.02, 2.42, F), (3.33, 2.42, F), .24, .2)
    with part('in_walls'):
        west = [(.1, 0), (3.95, 0), (8.0, 0), (11.9, 0)]
        timber_wall('x', F - .02, 0, D, 0, H, posts=[p for p, _ in west], rail=(1.05,), braces=((2.9, 1.2, 3.8, 2.7), (9.2, 2.8, 8.1, 1.3)))
        timber_wall('z', F - .02, 0, W, 0, H, posts=(.2, 4.45, 11.2, 14.1, 17.9) if BACK else (.2, 2.55, 9.0, 11.2, 14.1, 17.9),
                    holes=((2.2, 3.15, 0, 2.3),) if BACK else (), braces=((1.4, 1.2, 2.5, 2.7), (12.4, 2.8, 11.3, 1.4), (16.6, 1.6, 17.8, 2.9)))
        # the breast over the hearth, up to the ceiling
        rough = M.mortar.tinted(.74, .66, .58)
        soot = lambda u, v: 1 - .62 * max(0, 1 - abs(u - 1.42) / 1.0) * max(0, min(1, (3.3 - v) / 1.4)) * R.uniform(.7, 1)
        stone_block(F, 0, HZ - 1.42, .46, H, HZ + 1.42, rough, (.35, .22), .045, top=False, skew=.07, tone=soot)  # the wall behind it is stone
        stone_block(.46, 2.74, HZ - .42, .92, H, HZ + .42, rough.tinted(.50, .44, .39), (.26, .17), .04, top=False, skew=.06)  # its flue, up to the ceiling
        beam((1.38, 1.69, HZ - 1.3), (1.38, 1.69, HZ + 1.3), .42, .15, M.oak.tinted(.62, .50, .42), sag=.03, segs=5)
    with part('in_furniture'):
        place('fireplace', .93, 0, HZ, 'E', scale=1.28)
        S.piece('cooking_pot', (0, 5), (2, 2), 'E', 'workstation', use=(2, 5), craft='cooking')
    with part('in_props'):
        c.hearth_fire(S, 1.18, .12, HZ, .31, 640, (1, 0, 0))
        f.cooking_pot(S, None, h=.80, at=(1.10, HZ), plan=False)
        tube([(1.10, 1.30, HZ), (1.08, 1.6, HZ)], .012, M.iron, 4)


def structure(S):
    with part('in_beams'):  # at the back only, so they never hide people
        for z, a, b in ((.92, 2.7, 15.0),):  # (from the stair's end on)
            beam((a, 2.98, z), (b, 2.98, z), .24, .24, sag=.012)
        for x in (3.2, 4.9, 6.6, 8.3, 10.0, 11.7, 13.4, 15.1, 16.8):
            beam((x, 3.12, .3), (x, 3.12, .95), .14, .16, sag=0)
        for z in (3.0, 4.2, 7.6, 8.9, 10.2):
            beam((.3, 3.1, z), (.85, 3.1, z), .14, .16, sag=0)
        c.mug_row(BX + .9, 8.8, 2.86, 1.0, 13)
        for x in (10.4, 11.0, 11.5, 12.3, 13.0):
            c.herbs(x, 2.86, 1.0, R.uniform(.8, 1.2))
    with part('in_walls'):  # the kitchen is a room of its own: low stone walls under a timber frame, from the north wall round to the stair
        stone, cap, post = M.fieldstone.tinted(.95, .9, .84), M.table.tinted(.8, .7, .6), M.beam
        stone_block(10, 0, KZ - .13, 15.06, .95, KZ + .13, stone, (.36, .2), .04, top=False)
        stone_block(10, 0, 2.15, 10.26, .95, KZ + .13, stone, (.36, .2), .04, top=False)  # its west side, up to the opening behind the bar
        beam((9.94, 1.0, KZ), (15.12, 1.0, KZ), .36, .11, cap)
        beam((10.13, 1.0, 2.08), (10.13, 1.0, KZ + .14), .36, .11, cap)
        stone_block(12.9, 0, F, 13.1, .95, 1.02, stone, (.30, .2), .03)  # between kitchen and store room, a doorway in it
        stone_block(12.9, 0, 1.95, 13.1, .95, KZ, stone, (.30, .2), .03)
        beam((13, 1.0, F), (13, 1.0, 1.05), .26, .09, cap)
        beam((13, 1.0, 1.92), (13, 1.0, KZ), .26, .09, cap)
        beam((13, 2.77, F), (13, 2.77, KZ), .16, .18)
        beam((13, 2.08, 1.0), (13, 2.08, 1.97), .14, .16)
        beam((13, 2.77, 1.75), (15.0, 2.77, 1.75), .13, .15)  # carries the store's lantern
        beam((15.0, 2.77, F), (15.0, 2.77, KZ), .16, .18)
        stone_block(14.86, 0, F, 15.04, .95, KZ, stone, (.30, .2), .03, top=False)  # closes the store against the stair
        beam((14.95, 1.0, F), (14.95, 1.0, KZ), .28, .09, cap)
        f.plank_door(S, 13.06, 1.06, 1.91)
        for x, z, foot in ((10.13, KZ, 1.0), (13, KZ, 1.0), (15.0, KZ, 0), (10.13, 2.15, 0), (13, 1.0, 0), (13, 1.97, 0)):
            beam((x, foot, z), (x, 2.75, z), .17, .17, post, sag=0)
        beam((9.95, 2.75, KZ), (15.12, 2.75, KZ), .18, .2)
        beam((10.13, 2.77, F), (10.13, 2.77, KZ), .18, .2)  # and the head beam back to the north wall
        for x, s in ((10.13, 1), (13, -1), (13, 1), (15.0, -1)):
            beam((x + s * .05, 2.25, KZ), (x + s * .5, 2.7, KZ), .1, .12)


# The turning stair of the other houses (the owner, 2026-12-29: "Use the new stairs as well"): from beside the fire up the west wall, round the
# back corner and out over the bar's end into the passage. Fifteen risers, closed below with boards.
SX, SZ, GO, UP = 1.24, 1.24, .22, H / 15       # its inner corner, a tread's depth, a riser


def steps(first=0):
    tread, board = M.oak.tinted(.85, .75, .65), M.planks_old.tinted(.86, .70, .56)
    for i in range(first, 15):
        top = UP * (i + 1)
        low = 0 if first == 0 else UP * first - .3
        if i < 6:
            z = SZ + GO * (6 - i)
            box(F, low, z - GO, SX - .02, top - .05, z, board)
            box(F, top - .05, z - GO, SX + .02, top, z + .035, tread, 'x')
        elif i < 9:                               # three winders round the corner
            def rim(a):
                q, r_ = math.radians(a), SX - F
                t = r_ / max(math.cos(q), math.sin(q))
                return (SX - t * math.cos(q), SZ - t * math.sin(q))
            a0, a1 = (i - 6) * 30, (i - 5) * 30
            p, q = rim(a0), rim(a1)
            ring = [(SX, SZ), q] + ([(F, F)] if i == 7 else []) + [p]
            flat([(x, top, z) for x, z in ring], tread)
            flat([(p[0], top - UP, p[1]), (SX, top - UP, SZ), (SX, top, SZ), (p[0], top, p[1])], board)
            beam((p[0], top - .025, p[1]), (SX, top - .025, SZ), .05, .05, tread, sag=0)
        else:
            x = SX + GO * (i - 9)
            hang = BACK and x + GO > 2.1           # (the back plan's street door stands under its end)
            box(x, top - .4 if hang else low, F, x + GO, top - .05, SZ - .02, board)
            box(x - .035, top - .05, F, x + GO, top, SZ + .02, tread, 'z')


def stair(S):
    side, wood = M.beam, M.table.tinted(.95, .8, .66)
    with part('in_stair'):
        steps()
        end = SX + GO * 6
        for (x, z), high in (((SX, SZ + GO * 6 + .02), UP + 1.0), ((SX, SZ), 9 * UP + .30), ((end, SZ), H - .1)):
            if not (BACK and x == end):
                beam((x, 0, z), (x, high, z), .13, .13, side, sag=0)
        beam((SX + .02, .02, SZ + GO * 6), (SX + .02, UP * 6, SZ), .06, .22, side, sag=0)      # the strings
        beam((SX, UP * 9 - .1, SZ + .02), (end, H - .12, SZ + .02), .06, .22, side, sag=0)
        rail = ((SX, UP + .95, SZ + GO * 6), (SX, UP * 6 + 1.0, SZ))
        beam(*rail, .08, .09, wood, sag=0)
        for k in range(1, 6):
            z = SZ + GO * (6 - k) + .1
            beam((SX, UP * k, z), (SX, UP * k + .95, z), .04, .04, M.oak, sag=0)
        if not BACK:                               # a cupboard under it
            door_leaf(1.62, .05, SZ + .03, .74, 1.78, M.oak.tinted(.80, .62, .48))
            for x in (1.57, 2.41):
                beam((x, 0, SZ + .02), (x, 1.9, SZ + .02), .09, .08, side, sag=0)
            beam((1.5, 1.9, SZ + .02), (2.48, 1.9, SZ + .02), .10, .10, side, sag=0)


def bar(S):
    with part('in_furniture'):
        f.bar_counter(S, (BX, 2), BN, 'S', corner='W', use=(BX + 2, 3), staff=(BX + 2, 1), back=.34)
        f.bar_end(S, (9, 2))
        f.bar_gate(S, 8.03, 8.99, 2.72)  # closed on every side: only the barkeeper goes through
        for i, x in enumerate((4, 5, 6, 7)):
            f.stool(S, (x, 3), off=(R.uniform(-.12, .12), -.06 + (.22 if i == 2 else 0)))
    with part('in_shelves'):  # the back bar: bottles with lamps behind them
        X0, SN = BX + .85, 8.15 - BX  # the back bar's shelves
        bay = SN / 3
        for x in (X0 + i * bay for i in range(4)):
            beam((x, 0, .48), (x, 2.72, .48), .36, .09, sag=0)
        beam((X0 - .1, 2.76, .5), (X0 + SN + .1, 2.76, .5), .44, .12, sag=.01)
        for k, y in enumerate((.92, 1.36, 1.80, 2.24)):
            beam((X0 - .05, y, .48), (X0 + SN + .05, y, .48), .36 if k else .5, .05, sag=.004)
            for i in range(3):
                c.bottles(X0 + .11 + i * bay, y + .026, .50, bay - .22)
        for x in (X0 + (i + .5) * bay for i in range(3)):
            for y in (1.27, 1.71, 2.15):
                lamp('B', (x, y, .37), 5.5, CANDLE, .05, note=False)
        for i in range(3 if not BACK else 2):
            f.barrel(S, at=(X0 + .42 + i * .72, .36), h=.40, s=.72, lying='S', plan=False)
        S.piece('shelf', (BX, 0), (9 - BX, 1))
    with part('in_props'):
        for x, s in ((BX + 1.1, 1), (8.1, 1)):
            c.lantern(S, x, 1.98, 2.1, 19, 1.1, hang=.50)


BOOTHS = [((0, 9), 'E', (.20, .02)), ((16, 9), 'W', (-.20, .02)), ((16, 0), 'W', (-.06, -.03))]  # one tight into each corner; the stair has the fourth
LONG = [((6, 5), (-.10, .06)), ((9, 5), (-.32, .06))]
# every table's light: x, h, z, power, how many candles, radius of what stands on it, cups
TOPS = [(1.20, .79, 10.52, 15, 2, .5, 4), (16.80, .79, 10.52, 46, 2, .5, 4), (16.94, .79, 1.47, 44, 2, .5, 4)]
TOPS += [(x + .5 + o_[0], .785, z + 2 + o_[1] + k, w, 2, .30, 3) for ((x, z), o_), w in zip(LONG, (15, 21)) for k in (-1.25, 0, 1.25)]
PAIR = ((15.42, 4.78), (15.45, 7.72))  # the small round and the small square table
TOPS += [(11.70, .92, 9.25, 34, 3, .44, 4), (PAIR[0][0], .81, PAIR[0][1], 34, 2, .34, 3), (PAIR[1][0], .78, PAIR[1][1], 30, 2, .26, 3), (11.55, .785, 4.80, 15, 1, .26, 2), (12.45, .785, 4.80, 15, 1, .26, 2)]
TOPS += [(3.32, .46, 6.30, 5, 1, .24, 2)]


def seats(S):
    """The owner's layout: a corner to sit in by the fire, two long tables in the middle, small tables round the kitchen, booths in the corners."""
    with part('in_furniture'):
        for cell, way, off in BOOTHS:
            f.booth(S, cell, way, off=off)
        for cell, off in LONG:
            f.long_table(S, cell, off=off)
        f.round_table(S, (11, 9), kind='table_gambling', off=(.20, -.25))
        near = lambda cell, at: (at[0] - cell[0] - .5, at[1] - cell[1] - .5)
        a, b = (15, 4), (15, 7)
        f.round_table(S, a, off=near(a, PAIR[0]), out=.84, scale=.80)
        f.small_table(S, b, 'NESW', mat=M.table.tinted(.86, .74, .64), turn=3, off=near(b, PAIR[1]), out=.80)
        f.table(S, (11, 4), (2, 1), off=(0, .30))  # on the kitchen's wall, so nobody sits on its far side
        for cell, way, off in (((10, 4), 'E', (.28, .28)), ((13, 4), 'W', (-.30, .30)), ((11, 5), 'N', (.02, .02)), ((12, 5), 'N', (-.02, .05))):
            f.chair(S, cell, way, off=off)
        # by the fire
        f.low_table(S, (3, 6), off=(-.18, -.20))
        f.settle(S, (4, 5), off=(.04, .50), turn=3)
        f.armchair(S, (3, 4), 'S', off=(-.02, .06), turn=-10)
        f.armchair(S, (3, 7), 'N', off=(.02, .42), turn=12)
        f.bench(S, (0, 3), (1, 1), 'E', plan=False)  # under the coats
        f.bookshelf(S, (0, 8), 'E', along=.10)
        S.piece('carpet', (2, 4), (3, 4))
        if BACK:
            S.piece('carpet', (2, 2), (1, 1))
    with part('in_props'):
        c.rug(3.62, 6.35, 2.5, 3.1, tint=(.34, .20, .18), edge=(.24, .18, .10))
        if BACK:
            c.rug(2.85, 1.15, 1.15, .85, tint=(.50, .44, .34), edge=(.26, .20, .13))
        for x, h, z, power, n, _, _ in TOPS:  # candles on every table, more of them on the big round one
            c.candle(S, x + R.uniform(-.06, .06), h, z + R.uniform(-.06, .06), power)
            for k in range(n - 1):
                a = R.uniform(0, 6.3)
                c.candle(None, x + math.cos(a) * .15, h, z + math.sin(a) * .15, 0, R.uniform(.05, .10))
    with part('in_beams'):
        for x in (6.2, 9.5):
            c.candle(S, x, 1.165, 2.38, 7)
        # iron lanterns on chains from the beams of both back walls, no two at the same height
        # (the owner chose them over string lights)
        for x, top, z, hang, s in ((.74, 3.02, 4.2, .22, 1.0), (.74, 3.02, 8.9, .34, 1.05), (3.05, 2.86, .98, .16, .95), (5.45, 2.86, 1.02, .12, .9), (6.85, 2.86, 1.02, .24, .95),
                                   (9.55, 2.86, 1.02, .18, .95), (11.45, 2.66, KZ + .02, .14, .95), (14.05, 2.66, KZ + .02, .24, 1.0)):
            c.lantern(S, x, top - hang - .37 * s, z, 7, s, hang=hang, note=False)


def clutter_(S):
    with part('in_props'):
        # kitchen: a worktop under the low wall, a dresser, the cook's stove (a brick block with its own small fire)
        f.table(S, (11, 2), (2, 1), mat=M.table.tinted(.9, .8, .7))
        S.props.pop()  # (the worktop has its jars)
        c.jars(11.2, .775, 2.45, 1.5)
        f.shelf(S, (10, 0), (2, 1), high=1.5, boards=3, fill=lambda x, h, z, w: c.jars(x, h, z, w))
        S.prop_slot('shelf', (12.0, 1.06, KZ))
        stone_block(12.0, 0, .32, 12.82, .82, 1.02, M.brick.tinted(.72, .62, .56), (.26, .13), .02)
        rock((12.4, .36, 1.05), (.34, .24, .06), glow('B', level=.6), 0)
        f.cooking_pot(S, None, h=.84, at=(12.4, .68), plan=False)
        S.piece('crate', (12, 0))
        lamp('B', (12.4, .75, 1.5), 20, WARM, .2, note=False)
        # the store room: casks on their racks, crates and sacks, all in one place
        f.keg(S, (13, 0))
        f.barrel(S, (14, 0), at=(14.42, .70), s=1.0)
        f.barrel(S, at=(14.40, .70), h=.85, s=.62, plan=False)
        f.crate(S, (13, 2), at=(13.45, 2.36), s=.60, turn=3)
        f.crate(S, at=(13.44, 2.38), h=.56, s=.52, plan=False, turn=-7)
        f.crate(S, at=(13.46, 3.0), s=.58, plan=False, turn=-3)
        f.sack(S, at=(13.46, 3.0), h=.55, s=1.0, plan=False)
        f.crate(S, (14, 2), at=(14.42, 2.95), s=.62, turn=4)
        f.sack(S, at=(14.36, 2.95), h=.58, s=.95, plan=False)
        f.crate(S, (14, 1), at=(14.52, 1.62), s=.56, turn=-5)
        f.sack(S, at=(14.52, 1.60), h=.52, s=1.05, plan=False)
        f.sack(S, at=(14.48, 2.25), s=1.15, plan=False)
        c.lantern(S, 14.0, 1.80, 1.75, 34, 1.1, hang=.80)
        # wood by the fire
        c.logs_pile(.36, .02, 7.24, .44, .62, .40, 'z')
        # poker and tongs
        for z in (4.72, 4.82):
            beam((1.0, .02, z), (.62, 1.0, z - .02), .022, .022, M.iron)
        # coats by the booth, a map, a broom in the corner
        for z, col in ((4.25, (.55, .22, .16)), (4.62, (.32, .38, .28))):
            c.coat(F + .06, 1.95, z, col)
        beam((F + .07, 1.98, 4.0), (F + .07, 1.98, 4.85), .05, .1, M.oak)
        c.picture('x', F, 10.3, 1.40, .95, .7, M.canvas.tinted(1.35, 1.2, .9))
        # rug, crumbs of life
        for i in range(3):
            c.candle(None, 1.32 + R.uniform(-.04, .04), 1.765, HZ - 1.08 + i * .13, 0, R.uniform(.08, .18), 'A')
        S.prop_slot('mantel', (1.37, 1.77, HZ), .6)
        S.prop_slot('floor', (2.7, 0, 10.4))
        S.prop_slot('floor', (17.3, 0, 8.4))
        S.prop_slot('shelf', (12.2, 1.72, .5))
    with part('in_furniture'):
        place('portrait_man', F + .06, 1.75, 2.35, 'E', scale=1.05)
        place('skull_mounted', .62, 2.35, HZ - 1.02, 'E', scale=.75)
        place('clock', F + .10, 1.70, 7.35, 'E')
        place('shelf_herbs', 11.0, 1.72, F + .26, 'S')
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 3.62 if BACK else 2.95, 1.55, 14)
        o.wall_lamp(S, 'x', F, 10.7, 1.55, 14)
        o.wall_lamp(S, 'z', F, 13.95, 1.95, 16)
        c.lantern(S, 14.6, 2.0, 1.0, 12, .9, hang=.9)
        o.wall_lamp(S, 'z', F, 16.9, 1.95, 16)


def front(S):
    stone, wall = M.fieldstone.tinted(.95, .92, .88), M.plaster
    with part('stub'):
        for a, b in ((0, W),) if BACK else ((0, 8), (9, W)):
            stones((a, -.1, D), (1, 0, 0), (0, 1, 0), b - a, .42, stone, (.42, .2), .045)
            beam((a, .37, D - .15), (b, .37, D - .15), .34, .1, M.oak.tinted(.42, .36, .32))
        stones((W, -.1, D), (0, 0, -1), (0, 1, 0), D, .42, stone, (.42, .2), .045)
        beam((W - .15, .37, 0), (W - .15, .37, D), .34, .1, M.oak.tinted(.42, .36, .32))
    south = [(2.0, 1.2), (5.2, 1.2), (12.0, 1.2), (15.2, 1.2)] + ([(8.5, 1.2)] if BACK else [])
    with part('front_wall'):
        for a, b in ((0, W),) if BACK else ((0, 7.9), (9.1, W)):
            stones((a, .42, D - .02), (1, 0, 0), (0, 1, 0), b - a, .6, stone, (.42, .22), .05)
        stones((W - .02, .42, D), (0, 0, -1), (0, 1, 0), D, .6, stone, (.42, .22), .05)
        timber_wall('z', D - .06, 0, W, 1.02, H, posts=(.1, 1.2, 2.8, 4.4, 6.0, 7.8, 9.2, 11.2, 12.8, 14.4, 16.0, 17.9), wall=wall,
                    holes=() if BACK else ((7.9, 9.1, 0, 2.35),), braces=((.2, 2.9, 1.1, 1.3), (6.1, 1.3, 7.7, 2.9), (9.3, 2.9, 11.1, 1.3), (16.1, 1.3, 17.8, 2.9)))
        timber_wall('x', W - .06, 0, D, 1.02, H, posts=(.1, 2.2, 3.8, 6.0, 7.4, 9.0, 11.9), wall=wall, braces=((.2, 1.3, 2.1, 2.9), (4.0, 2.9, 5.9, 1.3), (11.8, 1.3, 9.2, 2.9)))
        for x, y in south:
            window('z', D - .02, x, y, 1.0, 1.05, shutters=x < 4 or x > 13, level={2.0: .62, 5.2: 1.0, 12.0: .88, 15.2: .45, 8.5: .9}[x], curtain={2.0: .30, 12.0: .2, 15.2: .42}.get(x, 0))
        window('x', W - .02, 3.0, 1.25, .95, 1.0, level=.5, curtain=.25)
        window('x', W - .02, 8.2, 1.25, .95, 1.0, level=.8)
        for x, k in ((2.0, 6), (5.2, 9), (12.0, 8), (15.2, 5)) + (((8.5, 9),) if BACK else ()):  # their light on sill, stones and what stands there
            lamp('B', (x, 1.45, D + .55), k, CANDLE, .35, note=False)
        for z, k in ((3.0, 4), (8.2, 6)):
            lamp('B', (W + .55, 1.45, z), k, CANDLE, .35, note=False)
        # brackets that carry the gable, and the sign's iron arm
        for x in (GX - GW + .2, 7.4, 9.6, GX + GW - .2):
            beam((x, 2.55, D), (x, 3.12, GZ), .14, .15)
    if not BACK:
        street_door(S)
    with part('base'):
        if BACK:
            for i in range(5):  # a kitchen garden where the front plan has its door
                o.foliage(7.0 + i * .75, -.05, D + .5, .34, 40, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        f.bench(S, (4, 12), (2, 1), plan=False)
        o.tub(6.7, D + .42, -.09)
        rock((W + .35, -.02, D + .2), (.6, .4, .5))
        for x, z in ((W + .3, 1.2), (W + .35, 5.2), (W + .3, 10.0), (-.2, D + .4), (3.4, D + .35)):
            o.foliage(x, .12, z, .38, 46, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
    with part('front_wall'):  # what leans on the wall goes with it when the house is opened
        f.barrel(S, at=(11.55, D + .45), plan=False, h=-.09)
        f.barrel(S, at=(12.2, D + .40), plan=False, s=.85, h=-.09)
        c.logs_pile(14.0, -.08, D + .03, 2.2, .80, .42, 'x', .088)
        f.crate(S, at=(17.1, D + .45), plan=False, h=-.09)
        o.vine('x', W + .04, 10.6, 0, 10.2, 2.6)


def street_door(S):
    with part('front_wall'):
        for x in (7.85, 9.15):
            beam((x, 0, D + .02), (x, 2.45, D + .02), .24, .24, sag=0)
        beam((7.65, 2.5, D + .03), (9.35, 2.5, D + .03), .3, .24)
        box(7.9, 2.38, D - .05, 9.1, 3.1, D - .03, M.planks_old)
        c.lantern(S, 7.35, 1.62, D + .30, 75, 1.25, hang=.35)
        c.lantern(S, 9.65, 1.62, D + .30, 50, 1.25, hang=.35, note=False)
        lamp('B', (11.0, 2.5, D + .8), 10, CANDLE, .1, note=False)
        beam((10.4, 2.72, D), (10.4, 2.72, D + 1.05), .06, .07, M.iron)
        beam((10.4, 2.2, D + .02), (10.4, 2.68, D + .55), .04, .05, M.iron)
        # the sign: a carved tankard, no letters (a swapped set would mirror them)
        for z in (D + .28, D + .88):
            tube([(10.4, 2.69, z), (10.4, 2.52, z)], .01, M.iron, 3)
        for i in range(3):
            obox((10.4, 2.42 - i * .235, D + .58), (.06, .225, .84), M.oak.tinted(.62, .44, .30), grain='z')
        obox((10.44, 2.15, D + .60), (.03, .36, .26), M.brass)
        obox((10.44, 2.37, D + .60), (.045, .09, .32), M.wax)
        tube([(10.45, 2.28, D + .46), (10.45, 2.25, D + .35), (10.45, 2.08, D + .35), (10.45, 2.04, D + .46)], .02, M.brass, 5)
    with part('front_door'):
        door_leaf(8.0, .03, D - .02, 1.0, 2.33, M.oak.tinted(.75, .6, .5))
    S.sign([10.4, 2.2, D + .58])
    with part('base'):
        o.steps(7.75, 9.25, D, .05, 1, .55)
        for i in range(9):  # stepping stones to the street
            rock((8.5 + math.sin(i * 1.3) * .35, -.10, D + .85 + i * .42), (R.uniform(.45, .7), .10, R.uniform(.38, .5)), M.mortar.tinted(.8, .76, .7))


def above(S):
    wall = M.plaster
    main = lambda z: RIDGE[0] - (z - RIDGE[1]) * (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])  # height of the slope at z
    with part('up_front'):
        # the gable over the door
        face = [(GX - GW, H - .05, GZ), (GX + GW, H - .05, GZ), (GX + GW, GE, GZ), (GX, GR, GZ), (GX - GW, GE, GZ)]
        flat(face, wall)
        beam((GX - GW - .1, H + .02, GZ + .04), (GX + GW + .1, H + .02, GZ + .04), .3, .28)
        beam((GX - GW, GE - .1, GZ + .04), (GX + GW, GE - .1, GZ + .04), .2, .2)
        for x in (GX - GW + .1, GX - 1.0, GX + 1.0, GX + GW - .1):
            beam((x, H, GZ + .03), (x, GE, GZ + .03), .2, .16, sag=0, up=(0, 0, 1))
        for s in (-1, 1):
            beam((GX + s * (GW - .15), H + .2, GZ + .02), (GX + s * 1.1, GE - .2, GZ + .02), .14, .14)
            beam((GX + s * 1.5, GE, GZ + .02), (GX + s * .5, GR - .75, GZ + .02), .13, .13)
        beam((GX, GE + 1.35, GZ + .03), (GX, GR - .1, GZ + .03), .17, .15, sag=0, up=(0, 0, 1))
        window('z', GZ, GX, H + .42, 1.3, .95, bars=(3, 3), level=.7, curtain=.22)
        window('z', GZ, GX, GE + .35, .55, .7, bars=(2, 2), level=.4)
        for s in (-1, 1):  # barge boards
            beam((GX + s * (GW + .35), GE - .36, GZ + .36), (GX, GR + .06, GZ + .36), .09, .26, M.oak.tinted(.6, .52, .46), sag=.03)
        flat([(GX + GW, H, GZ), (GX + GW, H, 9.5), (GX + GW, GE, 9.5), (GX + GW, GE, GZ)], wall)
        beam((GX + GW, H, GZ), (GX + GW, GE, GZ), .2, .2, sag=0)
        # what closes the roof's space to the north and west (seen only from behind)
        flat([(W, H - .1, .02), (0, H - .1, .02), (0, 5.15, .02), (W, 5.15, .02)], wall)
        flat([(.02, H - .1, 0), (.02, H - .1, D), (.02, main(D) - .12, D), (.02, RIDGE[0] - .12, RIDGE[1]), (.02, 5.1, 0)], wall)
        # the east gable end
        e = W - .02
        north = 5.3
        flat([(e, H - .05, D + .05), (e, H - .05, 0), (e, north, 0), (e, RIDGE[0] - .12, RIDGE[1]), (e, main(D) - .12, D + .05)], wall)
        beam((e + .02, H, 0), (e + .02, H, D + .1), .26, .26)
        beam((e + .02, 5.35, .1), (e + .02, 5.35, 9.5), .18, .18)
        for z in (.12, 2.0, 4.4, 6.8, 9.2):
            beam((e + .01, H, z), (e + .01, min(5.35, main(max(z, RIDGE[1]))), z), .2, .15, sag=0, up=(1, 0, 0))
        beam((e + .01, 7.1, 4.4), (e + .01, RIDGE[0] - .3, 4.4), .18, .15, sag=0, up=(1, 0, 0))
        for z in (3.75, 5.05):
            beam((e + .01, 5.35, z), (e + .01, 7.1, z), .15, .14, sag=0, up=(1, 0, 0))
        beam((e + .01, 7.1, 2.7), (e + .01, 7.1, 6.3), .14, .15)
        for a, b in (((5.2, .25), (H + .2, 1.9)), ((H + .2, 7.0), (4.9, 8.6)), ((5.5, 1.6), (6.9, 3.4)), ((5.5, 7.4), (6.9, 5.4))):
            beam((e + .01, a[0], a[1]), (e + .01, b[0], b[1]), .13, .14)
        window('x', e, 3.2, H + .75, .85, .95, lit=None)
        window('x', e, 5.6, H + .75, .85, .95, level=.72, curtain=.28)
        window('x', e, 4.4, 6.05, .6, .75, bars=(2, 2), level=.35)
        beam((e + .42, EAVE[0] - .06, EAVE[1]), (e + .42, RIDGE[0] + .04, RIDGE[1]), .09, .28, M.oak.tinted(.6, .52, .46), sag=.02)
        beam((e + .42, 4.9, -.35), (e + .42, RIDGE[0] + .04, RIDGE[1]), .09, .28, M.oak.tinted(.6, .52, .46), sag=.02)
        # two dormers
        for x in (3.2, 14.6):
            z, w = 10.6, .85
            b = main(z)
            flat([(x - w, b, z), (x + w, b, z), (x + w, b + 1.15, z), (x, b + 1.95, z), (x - w, b + 1.15, z)], wall)
            window('z', z, x, b + .32, .85, .8, bars=(2, 2), level=.6, curtain=.3) if x < 9 else window('z', z, x, b + .32, .85, .8, level=.42, curtain=.42, bars=(2, 2))
            for s in (-1, 1):
                beam((x + s * w, b - .05, z + .02), (x + s * w, b + 1.15, z + .02), .13, .13, sag=0)
                beam((x + s * (w + .22), b + .92, z + .2), (x, b + 2.02, z + .2), .08, .18, M.oak.tinted(.6, .52, .46), sag=0)
            flat([(x + w, b, z), (x + w, b + 1.15, z - 1.6), (x + w, b + 1.15, z)], wall)
    slope(-.42, W + .42, RIDGE, EAVE, 'roof_%d', parts=3, cut=lambda x, t: abs(x - GX) < GW and t > .93)
    flat_back = [(W + .3, 4.9, -.35), (-.4, 4.9, -.35), (-.4, RIDGE[0], RIDGE[1]), (W + .3, RIDGE[0], RIDGE[1])]
    with part('roof_2'):
        ridge((-.45, RIDGE[0] + .05, RIDGE[1]), (W + .45, RIDGE[0] + .05, RIDGE[1]))
        add([tuple(q) for q in flat_back], [[3, 2, 1, 0]], [(0, 0), (1, 0), (1, 1), (0, 1)], M.slate.pick())
        stone_block(-.02, 6.2, HZ - .85, 1.05, 10.0, HZ + .85, M.fieldstone.tinted(.95, .9, .85), (.36, .22), .05)
        o.chimney(-.02, HZ - .85, 1.05, HZ + .85, 9.9, 10.15)
    with part('roof_1'):  # boards under the slates, so that no lamp of the guest rooms shines through the joints
        flat([(-.3, main(12.5) - .16, 12.5), (W + .3, main(12.5) - .16, 12.5), (W + .3, RIDGE[0] - .16, RIDGE[1]), (-.3, RIDGE[0] - .16, RIDGE[1])], M.beam)
    S.fx('chimney_smoke', (.5, 10.7, HZ))
    with part('roof_2'):  # the cook's stove has a flue of its own; it stands on the ridge, so the street sees it smoke
        stone_block(12.05, 8.2, 3.70, 12.80, 9.80, 4.42, M.fieldstone.tinted(.95, .9, .85), (.32, .2), .045)
        o.chimney(12.05, 3.70, 12.80, 4.42, 9.75, 9.95)
    S.fx('chimney_smoke', (12.42, 10.35, 4.06))
    reach = RIDGE[1] + (RIDGE[0] - GR) / ((RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])) - .1  # where the gable's ridge meets the slope
    slope(reach, GZ + .42, (GR + .10, GX), (GE - .30, GX + GW + .38), 'roof_1', parts=1, axis='z', sag=.03)
    with part('roof_1'):
        ridge((GX, GR + .14, reach), (GX, GR + .14, GZ + .42), sag=.02)
        flat([(GX, GR + .06, reach), (GX, GR + .06, GZ + .3), (GX - GW - .3, GE - .3, GZ + .3), (GX - GW - .3, GE - .3, reach)][::-1], M.slate)
    for x in (3.2, 14.6):
        b = main(10.6)
        slope(8.1, 10.85, (b + 2.05, x), (b + .95, x + 1.10), 'roof_1', parts=1, axis='z', sag=.0, step=.3)
        with part('roof_1'):
            ridge((x, b + 2.07, 8.2), (x, b + 2.07, 10.85), sag=0, r=.1)


def upstairs(S):
    """The guest rooms in the roof: a passage along the north wall, where the stair comes up, and three rooms at the front, each behind a window
    one sees from outside: the west dormer, the door's gable (the best room), the east dormer (for two). Their walls go up to where the roof cuts them."""
    U = H
    HIGH = 2.32                                    # the rooms' walls
    K = (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])
    under = lambda z: RIDGE[0] - (z - RIDGE[1]) * K - .22 - U      # headroom under the front slope
    at = lambda h: RIDGE[1] + (RIDGE[0] - .22 - U - h) / K          # and where it is this high
    N, A, B, E = 4.72, 5.5, 11.5, W - .28           # the rooms' north wall, the two walls between them, the east end
    END = 11.62                                    # the floor ends under the eaves
    doors = (3.72, 6.12, 12.18)                    # west edge of each door
    hole = lambda x, z: x < SX + GO * 6 and z < SZ or x < SX and z < SZ + GO * 5
    wood, dark, pale = M.oak.tinted(.80, .66, .54), M.beam, M.plaster
    boards = M.planks_old.tinted(1.12, .90, .70)
    with part('up_in_room'):
        planks(F, F, E, END, U + .02, boards, .36, under=False, skip=hole)
        planks(A + .35, END, B - .35, GZ - .1, U + .02, boards, .36, under=False)
        # north: a wall as high as a man, then the slope begins
        timber_wall('z', F - .02, 0, W, U, U + 1.98, posts=(.2, 3.0, 5.7, 8.5, 11.3, 14.2, 17.9))
        for x in (.36, 3.0, 5.7, 8.5, 11.3, 14.2, 17.6):
            beam((x, U + 1.92, F + .02), (x, U + HIGH + .05, F + .50), .12, .13, dark, sag=0)
        # west: the gable end, with the chimney going up through it
        flat([(F - .02, U, END), (F - .02, U, .1), (F - .02, U + 1.98, .1), (F - .02, U + HIGH, .5), (F - .02, U + HIGH, at(HIGH)), (F - .02, U + under(END), END)], pale)
        beam((F, U + HIGH + .06, .3), (F, U + HIGH + .06, at(HIGH) + .1), .26, .16, dark)
        beam((F, U + HIGH + .02, at(HIGH)), (F, U + under(END) + .05, END), .26, .16, dark, sag=0)
        for z in (2.9, N, 7.6, at(HIGH)):
            beam((F + .02, U, z), (F + .02, U + HIGH, z), .15, .17, dark, sag=0)
        beam((F + .02, U + .1, SZ + GO * 5), (F + .02, U + .1, END), .13, .16, dark)
        beam((F + .02, U + 1.2, 7.7), (F + .02, U + HIGH - .1, 8.5), .11, .13, dark, sag=0)
        stone_block(.1, U, HZ - .80, .82, U + HIGH, HZ + .80, M.mortar.tinted(.80, .70, .60), (.42, .26), .04)
        # the wall between the passage and the rooms: plaster and posts like the house's own, a door in it for each
        timber_wall('z', N, F, E, U, U + HIGH, posts=(1.9, A, 8.6, B, 15.1, E - .1), rail=(1.05 + U,), sill=False, holes=tuple((d, d + .92, U, U + 2.06) for d in doors))
        beam((F, U + HIGH + .05, N - .05), (E, U + HIGH + .05, N - .05), .28, .14, dark, sag=.01)
        for x0, x1 in zip((F,) + tuple(d + 1.0 for d in doors), tuple(d - .1 for d in doors) + (E,)):
            beam((x0, U + .10, N + .03), (x1, U + .10, N + .03), .08, .18, dark, sag=0)
        for d in doors:
            for x in (d - .03, d + .95):
                beam((x, U, N), (x, U + 2.08, N), .13, .19, wood, sag=0)
            beam((d - .13, U + 2.12, N), (d + 1.05, U + 2.12, N), .21, .14, wood, sag=0)
        # the two between the rooms: up to the slope and down with it
        for x in (A, B):
            face = x + .08
            top = at(HIGH)
            flat([(face, U, END), (face, U, N), (face, U + HIGH, N), (face, U + HIGH, top), (face, U + under(END), END)], pale)
            beam((x, U + HIGH + .05, N - .1), (x, U + HIGH + .05, top + .05), .20, .16, dark)
            beam((x, U + HIGH + .03, top), (x, U + under(END) + .04, END), .20, .16, dark, sag=0)
            beam((x + .02, U + .10, N), (x + .02, U + .10, END), .16, .18, dark, sag=0)
            beam((x + .02, U + 1.05, N), (x + .02, U + 1.05, END - .3), .13, .11, dark, sag=0)
            for z in (N, 6.9, top):
                beam((x + .01, U, z), (x + .01, U + HIGH, z), .17, .17, dark, sag=0)
            beam((x, U, END), (x, U + under(END), END), .18, .16, dark, sag=0)
        beam((E, U + .12, .2), (E, U + .12, END), .24, .26, dark.tinted(.8, .74, .7), sag=0)
        # the gable over the door from inside: a low front with the window's seat
        flat([(A + .33, U - .05, GZ), (B - .33, U - .05, GZ), (B - .33, U + .42, GZ), (A + .33, U + .42, GZ)], pale)
        beam((A + .30, U + .44, GZ - .05), (B - .30, U + .44, GZ - .05), .22, .10, dark, sag=0)
        # the stairhead: the last treads over the dark below, rails round the opening
        for q in ([(F, U - 2.2, 2.4), (2.56, U - 2.2, 2.4), (2.56, U - 2.2, F), (F, U - 2.2, F)], [(F, U - 2.2, F), (2.56, U - 2.2, F), (2.56, U - .02, F), (F, U - .02, F)],
                  [(F, U - 2.2, 2.4), (F, U - 2.2, F), (F, U - .02, F), (F, U - .02, 2.4)]):
            flat(q, M.planks_old.tinted(.34, .28, .24))
        steps(6)
        way = [(SX + GO * 6, SZ + .06), (SX + .06, SZ + .06), (SX + .06, SZ + GO * 5 + .06), (F + .05, SZ + GO * 5 + .06)]
        for a, b in zip(way, way[1:]):
            beam((a[0], U + .98, a[1]), (b[0], U + .98, b[1]), .08, .08, M.table, sag=0)
            beam((a[0], U + .06, a[1]), (b[0], U + .06, b[1]), .10, .12, dark, sag=0)
            m = max(2, round(math.dist(a, b) / .24))
            for i in range(m + 1):
                x, z = a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m
                beam((x, U + .05, z), (x, U + (1.10 if i in (0, m) else .96), z), *((.11, .11) if i in (0, m) else (.04, .04)), wood, sag=0)
    for x0, x1 in ((-.42, A + .28), (B - .28, W + .42)):   # the slates over the eaves stay in the picture
        slope(x0, x1, (EAVE[0] + .74, EAVE[1] - .74 / K), EAVE, 'up_in_room', rows=2, parts=1, seg=.8)
    for d in doors:
        with part('up_in_room'):
            door_leaf(d + .02, U + .04, N - .02, .88, 1.98, M.oak.tinted(1.0, .78, .58), open_=0 if d < 12 else 62)

    floor = U + .02
    LIGHTER = (1.5, 1.42, 1.34)                    # (dark walnut is black in a room lit by candles)

    def own(i, x, z, way='S', cell=None, size=(1, 1), h=0.0, tag=None, scale=1.0, tint=None):
        """A piece of the rooms of the other houses."""
        place('home_' + i, x, floor + h, z, way, tint, scale)
        if cell:
            S.piece(tag or i, cell, size, way, floor=1, at=(x, z))

    def bed(cell, size, x, z, tint, by):
        place('bed', x, floor, z, 'S', tint, np.array(by))
        S.piece('bed', cell, size, 'S', 'bed', floor=1, at=(x, z))
    with part('up_in_furniture'):
        # west: a double bed by the warm chimney
        bed((1, 5), (2, 2), 1.98, 5.92, (1, .72, .62), (1.32, 1.12, 1.36))
        own('nightstand', 3.26, 5.10, 'S', (3, 5))
        own('wardrobe', .78, 8.0, 'E', (0, 7), (1, 2), tint=LIGHTER)
        own('washstand', .92, 9.45, 'E', (0, 9))
        f.small_table(S, (3, 9), 'W', floor, 1, off=(-.10, .35), out=.72)
        # the middle, over the door: the four-poster, a mirror, a chair on a hide, the seat in the window
        bed((7, 5), (2, 2), 8.22, 5.90, (.80, .95, 1.0), (1.20, 1.10, 1.28))
        own('four_poster', 8.22, 5.88)
        own('nightstand', 9.46, 5.10, 'S', (9, 5))
        own('wardrobe', 6.10, 7.55, 'E', (5, 7), tint=LIGHTER)
        own('washstand', 6.22, 8.85, 'E', (5, 8))
        own('mirror', 6.32, 10.2, 'E', (5, 10))
        own('armchair', 9.75, 10.35, 'W', (9, 10), tag='chair')
        own('hide_rug', 8.0, 9.7, 'S', scale=1.25)
        # east: two beds for those who share
        bed((13, 5), (1, 2), 14.0, 5.86, (.85, 1.0, .75), (.90, 1.0, 1.26))
        bed((16, 5), (1, 2), 16.72, 5.86, (.95, .80, .62), (.90, 1.0, 1.26))
        own('nightstand', 15.36, 5.10, 'S', (15, 5))
        own('wardrobe', 12.10, 7.55, 'E', (11, 7), tint=LIGHTER)
        own('washstand', 12.22, 8.85, 'E', (11, 8))
        f.small_table(S, (15, 9), 'E', floor, 1, off=(.0, .25), out=.72)
        for cell, off, way in (((1, 7), (.50, -.12), 'S'), ((16, 7), (.25, -.05), 'S')):
            f.chest(S, cell, way, floor, 1, off)
        for x, z, w, d, tint, edge in ((2.9, 8.35, 2.3, 1.5, (.95, .62, .50), (.40, .26, .14)), (8.22, 7.35, 2.9, 1.3, (.55, .70, .82), (.24, .26, .30)),
                                       (15.36, 7.5, 2.4, 1.5, (.66, .74, .48), (.30, .28, .16)), (8.6, 2.55, 9.4, 1.2, (.80, .46, .38), (.34, .22, .13))):
            c.rug(x, z, w, d, U + .035, tint, edge)
        for cell, size in (((2, 7), (2, 2)), ((7, 7), (2, 1)), ((14, 7), (2, 1)), ((4, 2), (9, 1))):
            S.piece('carpet', cell, size, floor=1)
        # the passage: linen, a sideboard, a tree in its tub, what else ends up in a roof
        f.shelf(S, (6, 0), (2, 1), floor, 1, high=1.75, boards=3)
        for y in (.46, .98, 1.50):                    # folded linen
            for i in range(4):
                obox((6.32 + i * .45, floor + y + .10, .62), (.34, .16 + .04 * (i % 2), .30), M.cloth.tinted(*((.95, .90, .80), (.70, .42, .34), (.85, .82, .74), (.45, .52, .56))[(i + int(y * 2)) % 4]), ry=R.uniform(-6, 6))
        own('sideboard', 11.4, .84, 'S', (10, 0), (2, 1), tint=LIGHTER)
        own('potted_tree', 13.1, .72, 'S', (13, 0))
        f.crate(S, (16, 0), at=(16.75, .85), h=floor, s=.66, floor=1, turn=5)
        f.crate(S, at=(16.72, .85), h=floor + .62, s=.50, plan=False, turn=-9)
        f.sack(S, (16, 1), at=(16.9, 1.75), h=floor, s=1.1, floor=1)
        place('tapestry', 4.35, U + .55, F + .07, 'S', scale=1.0)
        place('portrait_man', 9.9, U + 1.15, F + .05, 'S', scale=.95)
        place('portrait_woman', 15.6, U + 1.15, F + .05, 'S', scale=.95)
        place('portrait_woman', 2.05, U + 1.52, N + .06, 'S', scale=.8)
        place('skull_mounted', 11.05, U + 1.45, N + .28, 'S', scale=.8)
        for x in (7.5, 9.5):                         # the seat in the gable's window
            box(x - .98, U, 11.75, x + .98, U + .42, 12.25, wood, 'x')
            obox((x, U + .47, 12.0), (1.80, .10, .46), M.cloth.tinted(.80, .62, .42))
        c.picture('z', N + .06, 15.36, U + 1.45, .8, .62, M.canvas.tinted(1.2, 1.05, .8))
        for x, z, h, power in ((3.26, 5.10, .60, 26), (9.46, 5.10, .60, 28), (15.36, 5.10, .60, 26), (3.4, 9.85, .775, 26), (15.5, 9.75, .775, 26), (11.4, .80, .98, 24)):
            c.candle(S, x, floor + h, z, power)
        for x, y, power in ((3.0, N + .06, 34), (5.95, N + .06, 36), (13.32, N + .06, 34), (5.2, F, 34), (14.6, F, 34)):
            o.wall_lamp(S, 'z', y, x, U + 1.50, power)
        o.wall_lamp(S, 'x', A + .06, 9.52, U + 1.45, 40)
        for x, power in ((2.9, 26), (8.6, 40), (14.6, 26)):  # what the pale walls throw back into each room
            lamp('B', (x, U + 1.9, 8.7), power, CANDLE, .5, note=False)
    for cells in ((1, 5, 4, 10), (6, 5, 10, 10), (12, 5, 16, 10)):
        S.room('guest_room', cells, floor=1)
    for x in (4, 6, 12):
        S.room_door((x, 4), (x, 3), floor=1)
    S.floors[1]['solid'] = ['#' * 18, '##...............#', '##...............#', '#................#', '####.#.#####.#####'] + ['#....#.....#.....#'] * 5 + ['#' * 18] * 2


def preview_props(S):
    """What the game puts on the slots later, so the quick pictures are not of a closed tavern."""
    with part('in_preview'):
        c.painted_fire(1.34, .10, HZ + .02, 1.0)
        for i, (x, h, z, _, _, r, n) in enumerate(TOPS):
            for j in range(n):
                a = j * 6.283 / n + R.uniform(-.4, .4)
                place(R.choice(['mug_full', 'mug_empty']), x + math.cos(a) * r, h, z + math.sin(a) * r * .8, R.uniform(0, 360))
            if n > 2 and i % 2 == 0:
                place(R.choice(['plate_pork', 'plate_chicken']), x + .22, h, z - .20, R.uniform(0, 360))
            elif n > 2:
                place('plate', x - .20, h, z + .20, R.uniform(0, 360))
        for x in (BX + k for k in ((.6, 1.7, 2.65, 3.7) if BACK else (.6, 1.7, 2.6, 3.8, 4.4))):
            place(R.choice(['mug_full', 'mug_empty', 'mug_full']), x, 1.165, 2.55 + R.uniform(-.15, .15), R.uniform(0, 360))
        place('bottle_wicker', BX + 2.2, 1.165, 2.4, 30)
        place('plate_chicken', BX + 3.15, 1.165, 2.55, 30)


def preview_smoke(S):
    with part('roof_preview'):
        c.painted_smoke(.5, 10.6, HZ, 6.0)


def make(plan, preview):
    S = Set('tavern_hearth', W, D, 2, seed=11, storey=H, height=9.3, types=['tavern'], plan=plan, res=1536)
    S.focal = [1.2, .8, HZ]
    S.view = [7.0, .8, 6.2]
    S.skins = {'plaster': {}, 'stone': {'0': 2, '1': 2}, 'log': {'0': 6, '1': 6}}
    if plan == 'back':  # the street is behind the house: the door is in the north wall, where the bar ends
        S.set_door(2, 0, (2, 1))
    else:
        S.set_door(8, 11, (8, 10))
    S.room('taproom', public=True)
    S.wall(10, 3, 14, 3)  # the kitchen's low wall
    S.room('kitchen', [[x, 1] for x in range(BX, 10)] + [[x, z] for z in (1, 2) for x in range(10, 13)])  # behind the bar too: patrons stay out
    S.room('storeroom', (13, 1, 14, 2))
    S.room_door((8, 2), (8, 1))
    S.room_door((12, 1), (13, 1))
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    steps_ = os.environ.get('W3_UPTO', 'z')
    all_ = (floor_and_hearth, structure, bar, seats, clutter_, front, above, stair, upstairs)
    for k, step in zip('abcdefghi', all_):
        if k <= steps_:
            step(S)
    if preview and steps_ > 'd':
        preview_props(S)
        preview_smoke(S)
    S.spill((2.7, .5, .5) if BACK else (8.5, .5, 11.5), 6.0)
    for x in (*((8.5,) if BACK else ()), 2.0, 5.2, 12.0, 15.2):
        S.spill((x, .9, D + .45), 4.5, power=1.1)  # before the wall: from inside, the wall would stop it
    sun()
    return S


run(make)
