"""The warehouse: a stone hall under slate with a gabled loading bay, its hoist over the doors. Goods stand along the walls, sorted; the middle is free for the cart.

Walls, doors and roofs come from barn_porch, laid in stone. The owner about the refused one: "Too many repeating assets, too much clutter in middle of room".

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   # C C L L L L r j # d d #     C casks  L the loft with bales and rolled carpets, crates under it  r j shelves  d the clerk's desk, ledgers
  1   # . . . . . . . . # . . #
  2   # b . . . . . . . . . . #     b barrels
  3   # b . . . . . . . # . s #     s strongbox
  4   # s . . . . . . . # # # #
  5   # s . . . . . . . . c c #     s sacks  c cloth bales, steel, planks
  6   # # # . . . . . # # # # #
  7       # p . . . . #             p parcels and the scales
  8       # p . . . w #             w chests from over the sea
  9       # . . . . w #
 10       # # D D D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit.again import wall_end  # noqa: E402
from setkit.farm import stone_wall  # noqa: E402
f, c, o = furniture, clutter, outside

W, D = 13, 11
STONE = M.fieldstone.tinted(1.22, 1.14, 1.04)
SLATE = M.slate.tinted(1.0, .98, .98)


def slates(x0, x1, top, foot, name, axis='x', hidden=None, sag=.08, **_):
    if not (axis == 'x' and foot[1] < top[1]):
        slope(x0, x1, top, foot, name, parts=1, axis=axis, cut=hidden, sag=sag, mat=SLATE)


B = building('barn_porch', (("W, D, H, F = 13, 10, 3.2, .30", "W, D, H, F = 13, 11, 3.2, .30"), ("PX, QX, ZB = 4, 9, 7 ", "PX, QX, ZB = 2, 9, 7 "), ("DX = 6.5\n", "DX = 5.5\n"),
                            ("WTOP, HALF = 6.65, 2.98", "WTOP, HALF = 7.35, 3.98"), ("GZ = 10.02", "GZ = 11.02"), ("((1.55, 2.45, 1.35, 2.35),)", "()"), ("((10.6, 11.5, 1.35, 2.35),)", "((10.5, 11.4, 1.35, 2.35),)"),
                            ("((8.1, 8.9, 1.45, 2.35),)", "((8.55, 9.45, 1.35, 2.35),)"), ("x, y, r = 10.35, TOP - .25, .46", "x, y, r = 11.2, TOP - .25, .40"), ("        bring('sn_horseshoes', DX, 3.32, GZ + .20, 0, 1.15)\n", ""),
                            ("        bring('out_hay_bale', W + .10, y0 - .02, RZ - .02, 4, .86, wear=HAY)\n        bring('out_hay_stack', W - .05, y0 + .50, RZ, 0, (.55, .52, .62), wear=HAY)\n", "        obox((W + .02, y0 + .36, RZ - .10), (.62, .70, .72), M.canvas.tinted(.95, .84, .66), 6), obox((W + .02, y0 + .36, RZ - .10), (.64, .72, .05), M.rope, 6)\n"),
                            ("        for i in range(12):\n            z, y = R.uniform(z0", "        for i in range(0):\n            z, y = R.uniform(z0"), ("z1), (e, y0, z0), (e, y1, z0), (e, y1, z1)], HAY)", "z1), (e, y0, z0), (e, y1, z0), (e, y1, z1)], M.beam.tinted(.3, .25, .2))")),
             boards=fa.framed,
             board_wall=stone_wall, thatch=slates, cap=lambda p, q, r=.13: ridge(p, q), verge=lambda p, q, d=.13: beam((p[0], p[1] - .02, p[2]), q, .09, .27, M.oak.tinted(.6, .52, .46), sag=.02),
             STRAW=M.slate, OLD=STONE, STONE=STONE)
BACK, BX = B.BACK, 8.5                      # the street is to the north: a door there instead of the two shelves; the great doors lead to the yard
H, F, ZB, PX, QX, DX = B.H, B.F, B.ZB, B.PX, B.QX, B.DX
XO = 9.72                                   # the clerk's room: its wall


def floors_(S):
    with part('in_floor'):
        flags(F, F, XO - .2, ZB + .4, 0, M.mortar.tinted(.76, .64, .51), (.80, .64)), flags(XO - .2, 4.7, W - F, ZB - F, 0, M.mortar.tinted(.76, .64, .51), (.80, .64))
        flags(PX + F, ZB + .4, QX - F, D, 0, M.mortar.tinted(.76, .64, .51), (.80, .64))
        planks(XO, F, W - F, 4.75, .015, M.oak.tinted(.66, .50, .38), .27)
        for x in (DX - .62, DX + .62):               # iron tracks worn by the carts
            planks(x - .17, 3.2, x + .17, D, .018, M.planks_old.tinted(.72, .60, .50), .34, along='z', under=False)


def building_door(x):
    B.door_leaf(x - .47, .03, F - .10, .94, 2.04, M.oak.tinted(.62, .50, .40))


def walls_(S):
    warm = STONE.tinted(1.28, 1.14, .96)
    with part('in_walls'):
        for ax, a, b in (('x', 0, ZB), ('z', 0, XO - .20)):
            k.wall(ax, F, a, b, 0, H, ((BX - .48, BX + .48, 2.08),) if BACK and ax == 'z' else (), thick=.28, mat=warm)
        if BACK:
            k.doorway('z', F, BX - .48, BX + .48, 2.08, 0, M.oak.tinted(.62, .5, .4))
        for u in (3.2, 6.6):
            beam((u, 0, F + .06), (u, H, F + .06), .24, .22, M.beam, sag=0)
        k.room_walls([dict(cells=(10, 1, 11, 3), look='plaster', tint=(1.02, .94, .80), west=2)], 0, H, H - .001, W, wood=M.oak.tinted(.62, .5, .4))
        k.wall('x', PX + F, ZB - .28, D - .02, 0, H, thick=.28, mat=warm)
        k.wall('z', 4.72, XO - .26, W, 0, H, look='plaster', tint=(1.02, .94, .80))
        beam((XO - .12, 0, 4.60), (XO - .12, H + .08, 4.60), .32, .32, M.beam, sag=0)
        wall_end(W - .17, 4.59, H, wide=.32), wall_end(W - .17, .14, H, True), wall_end(.14, ZB - .15, H, True), wall_end(PX + .14, D - .17, H, True)


def bale(x, h, z, size_, tint, turn=0):
    """Cloth sewn into canvas, two ropes round it."""
    w, y, d = size_
    obox((x, h + y / 2, z), size_, M.canvas.tinted(*tint), turn, taper=.94)
    a = math.radians(turn)
    for s in (-.26, .26):
        obox((x + s * w * math.cos(a), h + y / 2, z - s * w * math.sin(a)), (.035, y + .02, d + .02), M.rope, turn)


def roll(p, q, r, tint):
    """A rolled carpet."""
    tube([p, q], r, M.carpet.tinted(*tint), 9)
    d = [(b - a) / math.dist(p, q) for a, b in zip(p, q)]
    lathe([(0, 0), (r * .8, 0), (r * .8, .012), (0, .012)], tuple(v + .004 * e for v, e in zip(q, d)), M.carpet.tinted(*[t * .6 for t in tint]), 9, rx=90, ry=math.degrees(math.atan2(d[0], d[2])))


def loft(S):
    """The shelf over the crates: bales and carpets from far away, a ladder."""
    y, z1, x0, x1 = 1.72, 1.62, 3.32, 7.0
    with part('in_beams'):
        planks(x0, F, x1, z1, y, M.planks_old.tinted(1.05, .84, .64), .27, under=True)
        beam((x0, y - .12, z1 - .04), (x1, y - .12, z1 - .04), .16, .18, M.beam, sag=.01)
        for x in (x0 + .1, x1 - .1):
            beam((x, 0, z1 - .06), (x, y - .1, z1 - .06), .17, .17, M.beam, sag=0)
        bale(3.92, y, .92, (.86, .50, .72), (.95, .86, .70), 6), bale(4.86, y, .88, (.80, .44, .70), (.72, .78, .80), -5), bale(4.32, y + .50, .86, (.80, .40, .66), (1.05, .80, .62), 10)
        for i, (t, z, h) in enumerate((((.80, .28, .22), .72, .13), ((.32, .42, .66), 1.00, .13), ((.86, .66, .30), 1.28, .13), ((.36, .52, .34), .86, .36), ((.70, .24, .34), 1.12, .36))):
            roll((5.45 + i * .03, y + h, z), (6.86 - i * .04, y + h, z + .03), .125, t)
    with part('in_furniture'):
        own(S, 'fine_crates', 4.12, .98, 'S')
        f.crate(S, (5, 0), at=(5.42, .82), s=.74, turn=5), f.crate(S, at=(5.46, .80), h=.70, s=.52, turn=-14, plan=False)
        f.barrel(S, (6, 0), at=(6.32, .86), s=1.02)
        B.ladder(7.22, 1.20, y + .75, .62)


def north_and_west(S):
    with part('in_furniture'):
        own(S, 'home_cask_rack', 1.42, .82, 'S', scale=1.22)
        BACK or (bring('sn_shelf_ropes', 7.98, 0, .86, 0, (1.05, .96, 1.1), wear=M.oak.tinted(.80, .60, .44)), S.piece('shelf', (7, 0), (1, 1), 'S'))
        BACK or own(S, 'sn_shelf_jars', 8.98, .82, scale=(.86, .96, 1.0), wear=M.oak.tinted(.90, .70, .52))
        for x, z, h, s in ((.72, 2.45, 0, 1.0), (.74, 3.22, 0, 1.05), (.72, 2.84, .84, .95)):      # barrels: two standing, one across them
            f.barrel(S, at=(x, z), h=h, s=s, plan=False)
        S.piece('barrel', (0, 2), (1, 2), 'E')
        own(S, 'fine_sacks', .86, 4.30, 'E', scale=1.12), own(S, 'home_barrel_grain', .72, 5.25, 'E', scale=1.12, plan=False), S.piece('barrel', (0, 5), (1, 1), 'E')
        f.sack(S, at=(.70, 5.95), s=1.15, plan=False), f.sack(S, at=(1.18, 6.12), s=1.0, plan=False), f.sack(S, at=(.82, 6.05), h=.42, s=.95, plan=False, rz=14)
        S.piece('sack', (0, 6), (1, 1), 'E')
        # by the clerk's wall: bales, steel, planks
        bale(10.25, 0, 5.28, (1.0, .62, .80), (.92, .84, .70), -3), bale(11.28, 0, 5.24, (.86, .54, .76), (1.0, .72, .52), 5), bale(10.70, .62, 5.24, (.92, .46, .70), (.62, .70, .74), 3)
        S.piece('crate', (9, 5), (3, 1), 'S')
        own(S, 'home_plank_stack', 11.35, 6.20, 'N', scale=.92), own(S, 'home_steel_bars', 9.75, 6.28, 'N', scale=1.1)
        k_ = M.clay.tinted(1.15, .92, .76)                # two tall jars of oil at the free side of the clerk's room
        for x, z, s in ((12.38, 5.15, 1.0),):
            lathe([(.10, 0), (.20, .08), (.27, .34), (.24, .60), (.11, .78), (.10, .90), (.15, .95)], (x, 0, z), k_, 12)
    with part('in_props'):
        o.wall_lamp(S, 'z', F, 7.40, 2.25, 32), o.wall_lamp(S, 'x', F, 3.62, 2.15, 32), o.wall_lamp(S, 'z', 4.72, 10.9, 1.72, 34)
        bring('out_rope_bundle', 2.62, 0, .95, 20, .85), place('fine_broom', 9.14, 0, 3.72, 'W')
        c.coat(F + .06, 1.92, 1.82, (.40, .34, .26), ax='x')


def scales(S, x, z):
    """The great scales: a sack against iron weights."""
    wood = M.oak.tinted(.72, .55, .42)
    obox((x, .06, z), (.62, .12, .86), wood), beam((x, .1, z), (x, 1.72, z), .12, .12, wood, sag=0, up=(1, 0, 0))
    beam((x, 1.66, z - .62), (x, 1.72, z + .62), .06, .08, M.iron.tinted(1.2, 1.1, 1.0), sag=0)
    for s, y in ((-1, .74), (1, .86)):
        e = z + s * .60
        for a in range(3):
            q = math.tau * a / 3
            tube([(x, 1.66 + s * .03, e), (x + .24 * math.cos(q), y, e + .24 * math.sin(q))], .010, M.iron, 3)
        lathe([(0, 0), (.18, .01), (.27, .06), (.25, .06), (.16, .03), (0, .03)], (x, y - .04, e), M.brass.tinted(.9, .8, .6), 12)
    f.sack(S, at=(x, z - .60), h=.72, s=.70, plan=False)
    for a, r_ in ((-.08, .085), (.10, .07)):
        lathe([(r_, 0), (r_, .13), (r_ * .5, .15), (r_ * .5, .19), (0, .19)], (x + a, .84, z + .60), M.iron.tinted(1.1, 1.0, .95), 8)
    S.piece('scales', (round(x), int(z)), (1, 1), 'E')


def bay(S):
    """The loading bay: the scales, parcels with the clerk's marks, chests from over the sea, a barrow ready to go."""
    with part('in_furniture'):
        scales(S, 2.98, 7.75)
        own(S, 'home_parcels', 2.95, 8.98, 'E', scale=1.15), own(S, 'home_parcels', 2.84, 9.82, 90 + 15, h=.57, scale=.88, plan=False)
        f.crate(S, at=(2.80, 9.84), s=.62, turn=8, plan=False), S.piece('crate', (3, 9), (1, 1), 'E')
        own(S, 'fine_chest_shut', 8.20, 8.42, 'W', scale=1.06, tint=(1.15, .95, .8)), own(S, 'fine_chest_open', 8.10, 9.52, 'W', scale=.92)
        place('fine_barrow', 7.85, 0, 4.42, 4), S.piece('barrow', (7, 4), (2, 1), 'S')
        bring('st_cart_lo', 2.62, 0, 5.02, 92, .86, wear=M.oak.tinted(.90, .70, .52)), S.piece('cart', (2, 4), (1, 2), 'E')
        f.sack(S, at=(2.55, 4.90), h=.44, s=.9, plan=False), f.sack(S, at=(2.72, 5.28), h=.44, s=.8, plan=False)
        own(S, 'fine_crates', 7.35, 5.77, 'N', scale=.92)
        f.barrel(S, (6, 6), at=(8.42, 6.42), s=.95, plan=False)
        own(S, 'home_barrel_flour', 8.45, 7.30, 'W', scale=1.1)
        # tall jars of oil and wine in straw by the west wall
        for i, (x_, z_, s_) in enumerate(((.70, 1.62, 1.0),)):
            lathe([(.10, 0), (.20, .08), (.27, .34), (.24, .60), (.11, .78), (.10, .90), (.15, .95)], (x_, 0, z_), M.clay.tinted(1.25, .92, .72), 12)
    with part('in_props'):
        for i in range(5):                                # what the open chest holds: silk
            t = ((.76, .20, .26), (.24, .40, .64), (.92, .74, .34), (.40, .56, .40), (.88, .84, .78))[i]
            roll((8.02 + .05 * i, .36 + .02 * (i % 2), 9.26 + i * .10), (8.32 + .02 * i, .40, 9.28 + i * .10), .055, t)
        c.lantern(S, DX, 2.05, 3.6, 330, 1.45, group='A', hang=.75)
        o.wall_lamp(S, 'x', PX + F, 8.45, 2.05, 34)


def clerk(S):
    """The clerk's room: his desk under the window, ledgers, the strongbox."""
    with part('in_furniture'):
        own(S, 'home_desk', 10.72, .88, 'S', scale=1.05)
        f.chair(S, (10, 1), 'N', off=(.25, .15))
        own(S, 'sn_shelf_jars', 12.0, .80, wear=M.oak.tinted(.90, .70, .52))
        own(S, 'fine_chest_shut', 12.15, 3.05, 'W', scale=.95)
        place('home_key_board', XO + .52, .32, 1.32, 'E', scale=.9)
    with part('in_props'):
        c.candle(S, 11.02, .80, .82, 34), place('books', 10.42, .80, .86, 20), place('coins', 10.78, .80, 1.02, 0)
        c.rug(11.35, 2.55, 1.8, 1.5, tint=(.36, .46, .52), edge=(.22, .20, .18))
        o.wall_lamp(S, 'z', F, 10.05, 1.75, 26)


def light(S):
    with part('in_props'):
        for x, z, power in ((2.6, 3.6, 150), (6.8, 3.4, 150), (11.0, 2.6, 130), (5.6, 8.4, 150), (11.0, 5.9, 60)):
            lamp('B', (x, 2.3, z), power, CANDLE, .9, note=False)


def yard(S):
    with part('base'):
        for i in range(14):
            rock((DX + (-.72, .72)[i % 2] + R.uniform(-.12, .12), -.10, D + .45 + i * .27), (R.uniform(.5, .75), .09, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))
        flags(QX + .05, ZB + .05, W - .1, D - .3, -.085, M.mortar.tinted(.70, .64, .57), (.72, .60))
        for x, z in ((W + .28, 1.2), (W + .30, 5.4), (.6, ZB + .4), (PX - .3, 9.6)):
            o.foliage(x, .12, z, .36, 40, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
    with part('front_wall'):
        f.crate(S, at=(9.62, 7.62), h=-.08, s=.86, turn=4, plan=False), f.crate(S, at=(9.60, 7.60), h=.72, s=.62, turn=-12, plan=False), f.crate(S, at=(10.52, 7.55), h=-.08, s=.66, turn=16, plan=False)
        f.barrel(S, at=(11.40, 7.52), plan=False, h=-.08), f.barrel(S, at=(12.05, 7.60), plan=False, h=-.08, s=.9), f.barrel(S, at=(12.45, 8.35), plan=False, h=-.06, s=.9, lying='S')
        bale(9.62, -.08, 8.70, (.80, .52, .86), (.92, .84, .70), 88)
        beam((QX + .02, 0, ZB + .02), (QX + .02, H, ZB + .02), .14, .14, M.beam, sag=0)
        x, z = QX + .0, 10.45                              # the sign: a crate and a weight
        beam((QX, 2.62, z), (QX + 1.15, 2.62, z), .06, .07, M.iron), beam((QX + .02, 2.10, z), (QX + .58, 2.58, z), .04, .05, M.iron)
        for i in range(3):
            obox((QX + .66, 2.32 - i * .235, z), (.84, .225, .06), M.oak.tinted(.62, .44, .30), grain='x')
        obox((QX + .66, 2.08, z + .05), (.42, .38, .05), M.oak.tinted(1.4, 1.1, .8))
        for a, b in (((-.21, -.19), (.21, .19)), ((-.21, .19), (.21, -.19)), ((-.21, .19), (.21, .19)), ((-.21, -.19), (.21, -.19))):
            beam((QX + .66 + a[0], 2.08 + a[1], z + .085), (QX + .66 + b[0], 2.08 + b[1], z + .085), .03, .045, M.oak.tinted(.8, .6, .45), sag=0)
    S.sign([QX + .66, 2.1, z])


def make(plan, preview):
    S = Set('warehouse_hoist', W, D, 1, seed=41, storey=H, height=9.0, types=['warehouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [DX, 1.9, 3.6], [6.0, .8, 5.0]
    S.solid = [list(r) for r in ('#############', '#........#..#', '#...........#', '#........#..#', '#........####', '#...........#', '###.....#####', '  #.....#    ', '  #.....#    ', '  #.....#    ', '  #######    ')]
    S.set_door(8, 0, (8, 1)) if BACK else S.set_door(5, 10, (5, 9))
    S.room('office', (10, 1, 11, 3)), S.room_door((9, 2), (10, 2))
    S.room('warehouse_floor', 'auto', public=True)
    for step in (floors_, walls_, loft, north_and_west, bay, clerk, light, B.front, yard, B.roofs):
        step(S)
    if BACK:
        with part('in_street_door'):                    # (the game opens it)
            building_door(BX)
    S.spill((BX, .6, .5) if BACK else (DX, .6, 10.6), 5.5)
    sun()
    return S


run(make)
