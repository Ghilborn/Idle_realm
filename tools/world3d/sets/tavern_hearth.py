"""The tavern with the great hearth: the worked example of the set recipe (GUIDE.md 7).

One bright place: the hearth in the middle of the west wall. The bar's lamps, the candles and the far lantern stay weak.
Front plan, 18 x 12, the street is below. The wall row holds furniture along the north and west sides.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7
  0   # # # s s s s s s k k # h h # # # #     s back bar shelves   k casks   h kitchen shelves
  1   B B . . . . . . . . . . . t . L ^ #     B booth   t kitchen table   ^ stair   L its landing
  2   B B . b b b b b b . . o o . . ^ ^ #     b bar     o sacks and barrels
  3   B B . . o o o o . . . . . . . f . #     o stools  f foot of the stair
  4   # . . . . . . . . . = = = = . . . #     = half wall of the kitchen (on the line between rows 3 and 4)
  5   H H . c . . . b b b . . . B B B . #     H hearth   b b b benches
  6   H H . c . . . L L L . c . B B B . #     c chair   T round table   G gambling table   L L L long table
  7   # . . . c . . b b b c G c . . . . #
  8   B B . c T c . . . . . c . . . . b #     b barrels
  9   B B . . c . . . . . . . . d d . b #     d the innkeeper's desk
 10   B B . . . . . . . . . . . . . . . #
 11   # # # # # # # # D # # # # # # # # #     D door
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
f, c, o = furniture, clutter, outside

W, D, H = 18, 12, 3.2      # the ground floor's walls are 3.2 high
F = .30                    # the drawn wall is 0.3 thick: its inner face
HZ = 5.9                   # the hearth's middle
RIDGE, EAVE = (9.1, 4.4), (3.30, 12.65)  # (h, z) of the big slope
GX, GW, GZ = 8.5, 2.7, 12.38   # the gable over the door: middle, half its width, its face
GE, GR = 4.7, 7.15             # its eaves and ridge


def floor_and_hearth(S):
    with part('in_floor'):
        stone = lambda x, z: x < 2.75 + .22 * math.sin(z * 5) and abs(z - HZ) < 1.5 + .15 * math.sin(x * 7)
        kitchen = lambda x, z: 10 < x < 14 and z < 4
        planks(F, F, W - F, D - F, 0, M.oak.tinted(.72, .60, .50), .27, skip=lambda x, z: stone(x, z) or kitchen(x, z))
        flags(F, HZ - 1.45, 2.75, HZ + 1.45, .012, M.flagstone.tinted(.95, .88, .8), (.62, .5))
        flags(10, F, 14, 4, 0, M.terracotta.tinted(.75, .72, .7), (.42, .42), .012)
        planks(8, D - F - .02, 9, D + .02, .01, under=False)
    with part('in_walls'):
        west = [(.1, 0), (3.95, 0), (8.0, 0), (11.9, 0)]
        timber_wall('x', F - .02, 0, D, 0, H, posts=[p for p, _ in west], rail=(1.05,), braces=((2.9, 1.2, 3.8, 2.7), (9.2, 2.8, 8.1, 1.3)))
        timber_wall('z', F - .02, 0, W, 0, H, posts=(.2, 2.55, 9.0, 11.2, 14.1, 17.9), braces=((1.4, 1.2, 2.5, 2.7), (12.4, 2.8, 11.3, 1.4), (16.6, 1.6, 17.8, 2.9)))
        # the breast over the hearth, up to the ceiling
        stone_block(F, 2.35, HZ - .78, .98, H, HZ + .78, M.fieldstone.tinted(1.0, .94, .86), (.34, .2), .055, top=False)
        beam((1.02, 2.33, HZ - 1.05), (1.02, 2.33, HZ + 1.05), .3, .17, M.oak.tinted(.6, .52, .46), sag=.01)
    with part('in_furniture'):
        place('fireplace', .86, 0, HZ, 'E', scale=1.13)
        S.piece('cooking_pot', (0, 5), (2, 2), 'E', 'workstation', use=(2, 5), craft='cooking')
    with part('in_props'):
        c.hearth_fire(S, 1.08, .10, HZ, .27, 520, (1, 0, 0))
        f.cooking_pot(S, None, h=.62, at=(1.12, HZ), plan=False)
        tube([(1.12, 1.14, HZ), (1.05, 1.5, HZ)], .012, M.iron, 4)


def structure(S):
    with part('in_beams'):  # at the back only, so they never hide people
        for z, a, b in ((.92, .3, 14.2),):
            beam((a, 2.98, z), (b, 2.98, z), .24, .24, sag=.012)
        for x in (1.5, 3.2, 4.9, 6.6, 8.3, 10.0, 11.7, 13.4, 15.1, 16.8):
            beam((x, 3.12, .3), (x, 3.12, .95), .14, .16, sag=0)
        for z in (3.0, 4.2, 7.6, 8.9, 10.2):
            beam((.3, 3.1, z), (.85, 3.1, z), .14, .16, sag=0)
        c.mug_row(3.4, 8.6, 2.86, 1.0, 13)
        for x in (10.4, 11.0, 11.5, 12.3, 13.0):
            c.herbs(x, 2.86, 1.0, R.uniform(.8, 1.2))
    with part('in_walls'):  # the kitchen's half wall
        stone_block(10, 0, 3.86, 14.0, .95, 4.08, M.fieldstone.tinted(.95, .9, .84), (.36, .2), .04, top=False)
        beam((9.9, 1.0, 3.98), (14.1, 1.0, 3.98), .36, .11, M.table.tinted(.8, .7, .6))
        for x in (10.05, 13.95):
            beam((x, 1.0, 3.98), (x, 2.75, 3.98), .17, .17, sag=0)
        beam((9.8, 2.75, 3.98), (14.2, 2.75, 3.98), .18, .2)
        for x, s in ((10.05, 1), (13.95, -1)):
            beam((x + s * .05, 2.15, 3.98), (x + s * .6, 2.7, 3.98), .1, .12)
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
        f.bar_counter(S, (3, 2), 6, 'S', corner='E', use=(5, 3), staff=(5, 1))
        for i, x in enumerate((4, 5, 6, 7)):
            f.stool(S, (x, 3), off=(R.uniform(-.12, .12), -.06 + (.22 if i == 2 else 0)))
    with part('in_shelves'):  # the back bar: bottles with lamps behind them
        for x in (3.05, 4.85, 6.65, 8.45):
            beam((x, 0, .48), (x, 2.72, .48), .36, .09, sag=0)
        beam((2.95, 2.76, .5), (8.55, 2.76, .5), .44, .12, sag=.01)
        for k, y in enumerate((.92, 1.36, 1.80, 2.24)):
            beam((3.0, y, .48), (8.5, y, .48), .36 if k else .5, .05, sag=.004)
            for x in (3.13, 4.93, 6.73):
                (c.jars if k == 3 and x != 4.93 else c.bottles)(x + .05, y + .026, .50, 1.55)
        for x in (3.95, 5.75, 7.55):
            for y in (1.27, 1.71, 2.15):
                lamp('B', (x, y, .36), 3.2, CANDLE, .05, note=False)
        for i in range(3):
            f.barrel(S, at=(3.5 + i * .9, .28), h=.44, s=.80, lying='S', plan=False)
        for i in range(2):
            f.crate(S, at=(6.98 + i * .85, .52), s=.52, plan=False, turn=0)
        for x, y in ((3.0, 0), (4.0, 0), (5.0, 0), (6.0, 0), (7.0, 0)):
            pass
        S.piece('shelf', (3, 0), (6, 1))
        f.keg(S, (9, 0))
        f.keg(S, (10, 0))
    with part('in_props'):
        for x, s in ((4.1, 1), (7.0, 1)):
            c.lantern(S, x, 1.98, 2.1, 26, 1.1, hang=.50)


def seats(S):
    with part('in_furniture'):
        f.booth(S, (0, 1), 'E', off=(.22, 0))
        f.booth(S, (0, 8), 'E', off=(.22, 0))
        f.booth(S, (13, 5), 'S', off=(0, 0))
        f.round_table(S, (4, 8))
        f.round_table(S, (11, 7), kind='table_gambling')
        # the innkeeper's desk with his books
        f.table(S, (13, 9), (2, 1), mat=M.table.tinted(.8, .7, .62))
        f.chair(S, (13, 8), 'S', off=(.4, .3))
        f.carpet(S, 3.3, 5.9, .014, 90, .62, (.60, .42, .40), (3, 5), (1, 2))
        for z, t in ((5.25, 62), (6.62, 118)):  # the two best seats
            place('chair', 3.55, .02, z, 270 + (t - 90))
        S.piece('chair', (3, 5), facing='W', role='seat')
        S.piece('chair', (3, 6), facing='W', role='seat')
        # the long table in the middle
        f.table(S, (7, 6), (3, 1), mat=M.table.tinted(.82, .72, .64))
        f.bench(S, (7, 5), (3, 1), 'S')
        f.bench(S, (7, 7), (3, 1), 'N')
        place('floor_light', 16.2, 0, 7.5, 40)
        place('bookshelf', 16.95, 0, 4.35, 'S')
    with part('in_props'):
        for x, h, z in ((1.22, .79, 2.5), (1.22, .79, 9.5), (14.5, .79, 6.0), (4.5, .81, 8.5), (13.6, .78, 9.45), (7.8, .78, 6.5), (9.3, .78, 6.5)):
            c.candle(S, x + R.uniform(-.1, .1), h, z + R.uniform(-.1, .1), 7 if x < 10 else 9)
        lamp('B', (16.2, 1.95, 7.5), 16, CANDLE, .2)
        f.barrel(S, (16, 8), at=(16.75, 8.45))
        f.barrel(S, (16, 9), at=(16.85, 9.2), s=.92)
        f.barrel(S, at=(16.8, 8.8), h=.84, s=.78, plan=False)
        f.sack(S, at=(16.2, 9.85), plan=False)


def clutter_(S):
    with part('in_props'):
        # kitchen
        f.table(S, (12, 1), (2, 1), mat=M.table.tinted(.9, .8, .7))
        c.jars(12.2, .775, 1.45, 1.5)
        f.sack(S, (11, 2), at=(11.0, 2.9), s=1.05)
        f.sack(S, at=(11.45, 3.15), s=.9, plan=False)
        f.barrel(S, (12, 2), at=(12.3, 3.0), s=.85)
        f.crate(S, at=(13.2, 3.1), s=.55, plan=False)
        S.prop_slot('shelf', (12.5, 1.06, 3.98))
        # wood by the fire
        c.logs_pile(.36, .02, 7.12, .82, .62, .40, 'z')
        c.dog(2.55, .03, 7.0, 28)
        # poker and tongs
        for z in (4.72, 4.82):
            beam((1.0, .02, z), (.62, 1.0, z - .02), .022, .022, M.iron)
        # coats by the booth, a map, a broom in the corner
        for z, col in ((4.25, (.55, .22, .16)), (4.62, (.32, .38, .28))):
            c.coat(F + .06, 1.95, z, col)
        beam((F + .07, 1.98, 4.0), (F + .07, 1.98, 4.85), .05, .1, M.oak)
        c.picture('x', F, 8.55, 1.45, .95, .7, M.canvas.tinted(1.0, .86, .62))
        # rug, crumbs of life
        for i in range(3):
            c.candle(None, .98 + R.uniform(-.04, .04), 2.42, HZ - .75 + i * .16, 0, R.uniform(.08, .18), 'A')
        for i in range(4):
            c.bottle(.96, 2.42, HZ + .35 + i * .13)
        S.prop_slot('mantel', (.98, 2.42, HZ))
        S.prop_slot('floor', (2.6, 0, 10.4))
        S.prop_slot('floor', (15.4, 0, 10.3))
        S.prop_slot('shelf', (12.2, 1.72, .5))
    with part('in_furniture'):
        place('portrait_man', F + .06, 1.75, 2.35, 'E', scale=1.05)
        place('skull_mounted', 1.12, 2.62, HZ, 'E', scale=.85)
        place('clock', F + .10, 1.70, 7.35, 'E')
        place('tapestry', 1.35, 1.35, F + .07, 'S', scale=1.05)
        place('shelf_herbs', 12.15, 1.25, F + .26, 'S')
        place('shelf_bottles', 13.35, 1.35, F + .24, 'S')
        place('shield_swords', 14.75, 1.75, F + .10, 'S', scale=.8)
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 2.62, 1.55, 14)
        o.wall_lamp(S, 'x', F, 10.7, 1.55, 14)
        o.wall_lamp(S, 'z', F, 11.0, 1.6, 12)
        c.lantern(S, 14.6, 2.0, 1.0, 12, .9, hang=.9)


def front(S):
    stone, wall = M.fieldstone.tinted(.95, .92, .88), M.plaster
    with part('stub'):
        for a, b in ((0, 8), (9, W)):
            stones((a, -.1, D), (1, 0, 0), (0, 1, 0), b - a, .42, stone, (.42, .2), .045)
            beam((a, .37, D - .15), (b, .37, D - .15), .34, .1, M.oak.tinted(.7, .6, .52))
        stones((W, -.1, D), (0, 0, -1), (0, 1, 0), D, .42, stone, (.42, .2), .045)
        beam((W - .15, .37, 0), (W - .15, .37, D), .34, .1, M.oak.tinted(.7, .6, .52))
    south = [(2.0, 1.2), (5.2, 1.2), (12.0, 1.2), (15.2, 1.2)]
    with part('front_wall'):
        for a, b in ((0, 7.9), (9.1, W)):
            stones((a, .42, D - .02), (1, 0, 0), (0, 1, 0), b - a, .6, stone, (.42, .22), .05)
        stones((W - .02, .42, D), (0, 0, -1), (0, 1, 0), D, .6, stone, (.42, .22), .05)
        timber_wall('z', D - .06, 0, W, 1.02, H, posts=(.1, 1.2, 2.8, 4.4, 6.0, 7.8, 9.2, 11.2, 12.8, 14.4, 16.0, 17.9), wall=wall,
                    holes=((7.9, 9.1, 0, 2.35),), braces=((.2, 2.9, 1.1, 1.3), (6.1, 1.3, 7.7, 2.9), (9.3, 2.9, 11.1, 1.3), (16.1, 1.3, 17.8, 2.9)))
        timber_wall('x', W - .06, 0, D, 1.02, H, posts=(.1, 2.2, 3.8, 6.0, 7.4, 9.0, 11.9), wall=wall, braces=((.2, 1.3, 2.1, 2.9), (4.0, 2.9, 5.9, 1.3), (11.8, 1.3, 9.2, 2.9)))
        for x, y in south:
            window('z', D - .02, x, y, 1.0, 1.05, shutters=x < 4 or x > 13)
        window('x', W - .02, 3.0, 1.25, .95, 1.0)
        window('x', W - .02, 8.2, 1.25, .95, 1.0)
        for x in (7.85, 9.15):
            beam((x, 0, D + .02), (x, 2.45, D + .02), .24, .24, sag=0)
        beam((7.65, 2.5, D + .03), (9.35, 2.5, D + .03), .3, .24)
        box(7.9, 2.38, D - .05, 9.1, 3.1, D - .03, M.planks_old)
        # brackets that carry the gable, and the sign's iron arm
        for x in (GX - GW + .2, 7.4, 9.6, GX + GW - .2):
            beam((x, 2.55, D), (x, 3.12, GZ), .14, .15)
        c.lantern(S, 7.35, 1.62, D + .30, 30, 1.25, hang=.35)
        c.lantern(S, 9.65, 1.62, D + .30, 18, 1.25, hang=.35, note=False)
        beam((10.6, 2.75, D), (10.6, 2.75, D + .95), .06, .07, M.iron)
    with part('front_door'):
        door_leaf(8.0, .03, D - .02, 1.0, 2.33, M.oak.tinted(.75, .6, .5))
    S.sign([10.6, 2.65, D + .55])
    with part('base'):
        o.steps(7.75, 9.25, D, .05, 1, .55)
        for i in range(9):  # stepping stones to the street
            rock((8.5 + math.sin(i * 1.3) * .35, -.10, D + .85 + i * .42), (R.uniform(.45, .7), .10, R.uniform(.38, .5)), M.flagstone)
        f.bench(S, (4, 12), (2, 1), plan=False)
        f.barrel(S, at=(11.55, D + .45), plan=False, h=-.09)
        f.barrel(S, at=(12.2, D + .40), plan=False, s=.85, h=-.09)
        o.tub(6.7, D + .42, -.09)
        c.logs_pile(14.0, -.08, D + .03, 2.6, .95, .42, 'x', .075)
        f.crate(S, at=(17.1, D + .45), plan=False, h=-.09)
        rock((W + .35, -.02, D + .2), (.6, .4, .5))
        for x, z in ((W + .3, 1.2), (W + .35, 5.2), (W + .3, 10.0), (-.2, D + .4), (3.4, D + .35)):
            o.foliage(x, .12, z, .38, 46, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        o.vine('x', W + .04, 10.6, 0, 10.2, 2.6)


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
        window('z', GZ, GX, H + .42, 1.3, .95, bars=(3, 3), shutters=False)
        window('z', GZ, GX, GE + .35, .55, .7, bars=(2, 2))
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
        beam((e + .01, 5.35, 4.4), (e + .01, RIDGE[0] - .3, 4.4), .18, .15, sag=0, up=(1, 0, 0))
        for a, b in (((H + .2, 2.2), (5.2, 4.2)), ((H + .2, 6.6), (5.2, 4.6)), ((5.5, 2.2), (7.6, 4.2)), ((5.5, 7.6), (7.6, 4.6))):
            beam((e + .01, a[0], a[1]), (e + .01, b[0], b[1]), .13, .14)
        window('x', e, 3.2, H + .75, .85, .95)
        window('x', e, 5.6, H + .75, .85, .95)
        window('x', e, 4.4, 6.1, .6, .75, bars=(2, 2))
        beam((e + .42, EAVE[0] - .06, EAVE[1]), (e + .42, RIDGE[0] + .04, RIDGE[1]), .09, .28, M.oak.tinted(.6, .52, .46), sag=.02)
        beam((e + .42, 4.9, -.35), (e + .42, RIDGE[0] + .04, RIDGE[1]), .09, .28, M.oak.tinted(.6, .52, .46), sag=.02)
        # two dormers
        for x in (3.2, 14.6):
            z, w = 10.6, .85
            b = main(z)
            flat([(x - w, b, z), (x + w, b, z), (x + w, b + 1.15, z), (x, b + 1.95, z), (x - w, b + 1.15, z)], wall)
            window('z', z, x, b + .32, .85, .8, bars=(2, 2))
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
            f.chair(S, (x + 2, 3), 'W', U + .02, 1)
            c.candle(S, x + 1.75, U + .02, .75, 9, .55)
            S.room('guest_room', (x - 1 + (i == 0), 1, x + 2, 4), floor=1)
        f.carpet(S, 8.5, 7.2, U + .035, 90, .8, (.6, .55, .7))
    with part('up_base'):
        flat([(0, U + 1.2, 9.5), (W, U + 1.2, 9.5), (W, U, 9.5), (0, U, 9.5)][::-1], M.plaster)


def preview_props(S):
    """What the game puts on the slots later, so the quick pictures are not of a closed tavern."""
    with part('in_preview'):
        for x, h, z, r in ((1.22, .79, 2.5, .5), (1.22, .79, 9.5, .5), (14.5, .79, 6.0, .5), (4.5, .81, 8.5, .45), (7.6, .78, 6.5, .3), (8.6, .78, 6.5, .3), (9.5, .78, 6.5, .28)):
            for i in range(4):
                a = i * 1.57 + R.uniform(-.4, .4)
                place(R.choice(['mug_full', 'mug_empty']), x + math.cos(a) * r, h, z + math.sin(a) * r * .8, R.uniform(0, 360))
            place(R.choice(['plate_pork', 'plate_chicken']), x + .22, h, z - .24, R.uniform(0, 360))
            place('plate', x - .24, h, z + .20, R.uniform(0, 360))
        place('platter_pig', 4.6, .81, 8.62, 30)
        for x in (3.6, 4.7, 5.6, 6.8, 7.4):
            place(R.choice(['mug_full', 'mug_empty', 'mug_full']), x, 1.11, 2.55 + R.uniform(-.15, .15), R.uniform(0, 360))
        place('bottle_wicker', 5.2, 1.11, 2.4, 30)
        place('plate_chicken', 6.2, 1.11, 2.55, 30)


def make(plan, preview):
    S = Set('tavern_hearth', W, D, 2, seed=11, storey=H, height=9.3, types=['tavern'], plan=plan, res=1536)
    S.focal = [1.2, .8, HZ]
    S.view = [7.0, .8, 6.2]
    S.skins = {'plaster': {}, 'stone': {'0': 2, '1': 2}, 'log': {'0': 6, '1': 6}}
    S.set_door(8, 11, (8, 10))
    S.room('taproom', public=True)
    S.room('kitchen', (10, 1, 13, 3))
    S.stairs([(15, 2), (15, 1), (16, 1)], (15, 3), (16, 2), 'N', 'E')
    steps_ = os.environ.get('W3_UPTO', 'z')
    for k, step in zip('abcdefgh', (floor_and_hearth, structure, bar, seats, clutter_, front, above, upstairs)):
        if k <= steps_:
            step(S)
    if preview and steps_ > 'd':
        preview_props(S)
    S.spill((8.5, .5, 11.5), 6.0)
    S.spill((5.2, .9, 11.6), 3.5, power=.8)
    sun()
    return S


run(make)
