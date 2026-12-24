"""The tavern with the great hearth: the worked example of the set recipe (GUIDE.md 7).

One bright place: the hearth in the middle of the west wall. The bar's lamps, the candles and the far lantern stay weak.
Front plan, 18 x 12, the street is below. Furniture along a wall stands in the wall's own row.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   B B . s s s s s s . d d v K o # # #     B booth in the corner  s back bar  K casks  d dresser  v stove
  1   B B . b . . . . . . . . . . o L ^ #     b bar: it turns to the back wall   L ^ stair and its landing
  2   B B . b b b b b / b . t t o o ^ B B     / the barkeeper's swinging door in the counter   t worktop   o the store's sacks and crates
  3   n . . . o o . o o . # # # # # f B B     n bench   o stools   # the kitchen's low wall   f foot of the stair
  4   . . . . . . . . . . B B B c t . B B     B booth and a table for two along that wall
  5   H H . c . . . c . . B B B . c . . #     H hearth
  6   H H . . . . c T c . . . . . . c . #     c chair   T round table   G gambling table   t table for two
  7   # . . . c . . c . . . c . . . t . #
  8   k . . c T c . . . . c G c . . c . #     k bookshelf
  9   B B . . c . . . . . . c . . . . B B     booths tight into both front corners (row 11 is the wall row, as row 0 is)
 10   B B . . . c t c . . . . . . . . B B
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
BACK = any(a == '--plan=back' for a in sys.argv)
BX, BN = (4, 4) if BACK else (3, 5)  # the bar's first cell and its length: in the back plan it stands one bay east


def floor_and_hearth(S):
    with part('in_floor'):
        stone = lambda x, z: x < 2.75 + .22 * math.sin(z * 5) and abs(z - HZ) < 1.5 + .15 * math.sin(x * 7)
        kitchen = lambda x, z: 10 < x < 15 and z < KZ
        planks(F, F, W - F, D - F, 0, M.oak.tinted(.72, .60, .50), .27, skip=lambda x, z: stone(x, z) or kitchen(x, z))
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
        for z, a, b in ((.92, .3, 15.0),):
            beam((a, 2.98, z), (b, 2.98, z), .24, .24, sag=.012)
        for x in (1.5, 3.2, 4.9, 6.6, 8.3, 10.0, 11.7, 13.4, 15.1, 16.8):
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
    with part('in_stair'):  # up along the east wall row, a turn in the corner
        n = 5
        for i in range(n):  # from the foot (15, 3) north
            y = (i + 1) * H / 13
            z = 2.95 - i * .36
            box(15.05, y - .06, z - .36, 16.0, y, z + .02, M.oak.tinted(.85, .75, .65), 'x')
            box(15.05, y - H / 13, z - .02, 16.0, y - .06, z, M.beam, 'x')
        y0 = 5 * H / 13
        box(15.05, y0 - .02, .3, 16.0, y0 + .05, 1.15, M.oak.tinted(.8, .7, .6))
        for i in range(8):  # then east
            y = y0 + (i + 1) * H / 13
            x = 16.0 + i * .21
            box(x, y - .06, .3, x + .24, y, 1.15, M.oak.tinted(.85, .75, .65), 'z')
        flat([(15.03, 0, 3.0), (15.03, 0, .3), (15.03, y0, .3), (15.03, y0, 1.15)][::-1], M.planks_old.tinted(.6, .5, .42))
        flat([(16.0, 0, 1.17), (17.7, 0, 1.17), (17.7, H, 1.17), (16.0, y0, 1.17)], M.planks_old.tinted(.6, .5, .42))
        beam((16.02, 0, 3.0), (16.02, 1.25, 3.0), .11, .11, sag=0)
        beam((16.02, 1.18, 3.0), (16.02, 2.3, 1.17), .08, .09, M.table)
        for i in range(5):
            z = 2.7 - i * .36
            beam((16.02, (i + 1) * H / 13, z), (16.02, 1.35 + i * .22, z), .04, .04, M.oak, sag=0)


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


BOOTHS = [((0, 0), 'E', (.20, -.03)), ((0, 9), 'E', (.20, .02)), ((16, 9), 'W', (-.20, .02)), ((16, 2), 'W', (-.13, -1.20)), ((10, 4), 'S', (-.27, -.43))]  # tight into four corners, and on the kitchen's wall
ROUND = [((4, 8), 'table_round'), ((7, 6), 'table_round'), ((11, 8), 'table_gambling')]
SMALL = [((6, 10), 'WE', (0, 0)), ((15, 7), 'NS', (0, 0)), ((14, 4), 'WS', (-.1, -.36))]
TOPS = [(1.20, .79, 1.47, 13), (1.20, .79, 10.52, 15), (16.80, .79, 10.52, 40), (16.87, .72, 2.30, 36), (11.23, .79, 4.57, 24)]
TOPS += [(x + .5, .81 if k == 'table_round' else .92, z + .5, 14 if x < 5 else 26) for (x, z), k in ROUND]
TOPS += [(x + .5 + o_[0], .78, z + .5 + o_[1], 20 if x < 9 else 28) for (x, z), _, o_ in SMALL]


def seats(S):
    """Booths along the walls, round tables and tables for two in the middle, a way from the door to the bar between them."""
    with part('in_furniture'):
        for cell, way, off in BOOTHS:
            f.booth(S, cell, way, off=off, scale=.90 if cell[1] == 2 else 1.0)
        for cell, kind in ROUND:
            f.round_table(S, cell, kind=kind)
        for i, (cell, chairs, off) in enumerate(SMALL):
            f.small_table(S, cell, chairs, mat=M.table.tinted(.86, .74, .64), turn=(4, 3, 0)[i], off=off)
        f.bench(S, (0, 3), (1, 1), 'E', plan=False)  # under the coats
        f.bookshelf(S, (0, 8), 'E', along=.10)
        S.piece('carpet', (2, 5), (2, 2))
        S.piece('carpet', (6, 5), (3, 3))
        S.piece('carpet', (2, 2) if BACK else (8, 9), (1, 1))
        for z, t in ((5.2, 66),):  # the best seat
            place('chair', 3.35, .02, z, 270 + (t - 90))
        S.piece('chair', (3, 5), facing='W', role='seat')
    with part('in_props'):
        c.rug(3.25, HZ + .1, 1.7, 2.3)
        c.rug(*((2.85, 1.15, 1.15, .85) if BACK else (8.5, 10.1, 1.5, .85)), tint=(.50, .44, .34), edge=(.26, .20, .13))
        c.rug(7.5, 6.5, 3.3, 2.9, tint=(.42, .46, .40), edge=(.30, .22, .13))
        for i, (x, h, z, power) in enumerate(TOPS):  # a candle on every table, more of them on the round ones
            c.candle(S, x + R.uniform(-.06, .06), h, z + R.uniform(-.06, .06), power)
            for k in range(2 if 4 < i < 8 else 1):
                a = R.uniform(0, 6.3)
                c.candle(None, x + math.cos(a) * .15, h, z + math.sin(a) * .15, 0, R.uniform(.05, .10))
    with part('in_beams'):  # small lamps on cords along the beams of both back walls
        c.string_lights([(.62, 3.0, z) for z in (.95, 2.6, 4.3)], 6, .12)
        c.string_lights([(.62, 3.0, z) for z in (7.5, 9.4, 11.4)], 6, .13)
        c.string_lights([(x, 2.84, 1.06) for x in (.75, 2.4, 4.0, 5.6, 7.2, 8.6, 10.0)], 6, .15)
        c.string_lights([(x, 2.68, KZ + .14) for x in (10.2, 13.0, 14.9)], 6, .16)
        for x, h, z in ((1.15, 2.45, 2.6), (1.15, 2.45, 9.4), (2.2, 2.45, 1.25), (12.5, 2.35, KZ + .3)):
            lamp('B', (x, h, z), 9, CANDLE, .35, note=False)
        for x in (6.2, 9.5):
            c.candle(S, x, 1.165, 2.38, 7)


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
        S.prop_slot('floor', (2.6, 0, 10.4))
        S.prop_slot('floor', (16.4, 0, 6.3))
        S.prop_slot('shelf', (12.2, 1.72, .5))
    with part('in_furniture'):
        place('portrait_man', F + .06, 1.75, 2.35, 'E', scale=1.05)
        place('skull_mounted', .62, 2.35, HZ - 1.02, 'E', scale=.75)
        place('clock', F + .10, 1.70, 7.35, 'E')
        place('tapestry', 1.35, 1.35, F + .07, 'S', scale=1.05)
        place('shelf_herbs', 11.0, 1.72, F + .26, 'S')
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 3.62 if BACK else 2.62, 1.55, 14)
        o.wall_lamp(S, 'x', F, 10.7, 1.55, 14)
        o.wall_lamp(S, 'z', F, 13.95, 1.95, 16)
        c.lantern(S, 14.6, 2.0, 1.0, 12, .9, hang=.9)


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
            window('z', z, x, b + .32, .85, .8, bars=(2, 2), level=.6, curtain=.3) if x < 9 else window('z', z, x, b + .32, .85, .8, lit=None, bars=(2, 2))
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
    S.fx('chimney_smoke', (.5, 10.7, HZ))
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
    """Three guest rooms and a landing, simply furnished. Seen only when the hero is up there."""
    U = H
    with part('up_in_room'):
        planks(F, F, W - F, 9.4, U + .02, M.planks_old.tinted(.8, .66, .52))
        timber_wall('z', F - .02, 0, W, U, U + 2.1, posts=(.2, 4.7, 9.2, 13.6, 17.9))
        timber_wall('x', F - .02, 0, 9.5, U, U + 2.1, posts=(.1, 4.7, 9.4))
        for x in (4.7, 9.2, 13.6):  # low walls between the rooms
            plaster('x', x + .06, F, 5.2, U, U + 1.1)
            beam((x, U + 1.12, F), (x, U + 1.12, 5.2), .2, .12, M.oak)
            beam((x, U, 5.2), (x, U + 1.2, 5.2), .16, .16, sag=0)
    with part('up_in_furniture'):
        for i, x in enumerate((1, 6, 11)):
            f.bed(S, (x, 1), 'S', U + .02, 1, R.choice([(1, 1, 1), (1, .8, .75), (.8, .85, 1)]))
            f.chest(S, (x + 2, 0), 'S', U + .02, 1, (0, .55))
            f.chair(S, (x + 2, 3), 'W', U + .02, 1) if i == 1 else f.stool(S, (x + 2, 3), U + .02, 1)
            c.candle(S, x + 1.75, U + .02, .75, 9, .55)
            S.room('guest_room', (x - 1 + (i == 0), 1, x + 2, 4), floor=1)
        f.carpet(S, 8.5, 7.2, U + .035, 90, .8, (.6, .55, .7))
    with part('up_in_room'):
        flat([(0, U + 1.2, 9.5), (W, U + 1.2, 9.5), (W, U, 9.5), (0, U, 9.5)][::-1], M.plaster)


def preview_props(S):
    """What the game puts on the slots later, so the quick pictures are not of a closed tavern."""
    with part('in_preview'):
        c.painted_fire(1.34, .10, HZ + .02, 1.0)
        for i, (x, h, z, _) in enumerate(TOPS):
            r, n = (.5, 4) if i < 5 else (.44, 4) if i < 8 else (.26, 2)
            for j in range(n):
                a = j * 6.283 / n + R.uniform(-.4, .4)
                place(R.choice(['mug_full', 'mug_empty']), x + math.cos(a) * r, h, z + math.sin(a) * r * .8, R.uniform(0, 360))
            if n > 2 or i == 9:
                place(R.choice(['plate_pork', 'plate_chicken']), x + .22, h, z - .20, R.uniform(0, 360))
            if n > 2:
                place('plate', x - .24, h, z + .20, R.uniform(0, 360))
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
    S.stairs([(15, 2), (15, 1), (16, 1)], (15, 3), (16, 2), 'N', 'E')
    steps_ = os.environ.get('W3_UPTO', 'z')
    for k, step in zip('abcdefgh', (floor_and_hearth, structure, bar, seats, clutter_, front, above, upstairs)):
        if k <= steps_:
            step(S)
    if preview and steps_ > 'd':
        preview_props(S)
        preview_smoke(S)
    S.spill((2.7, .5, .5) if BACK else (8.5, .5, 11.5), 6.0)
    for x in (*((8.5,) if BACK else ()), 2.0, 5.2, 12.0, 15.2):
        S.spill((x, .9, 11.6), 3.5, power=.7)
    sun()
    return S


run(make)
