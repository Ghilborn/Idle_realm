"""The trader's yard: a long store and a gate wing round a paved yard, ochre lime under clay tiles, striped awnings. Goods from far away: carpets, jars, spices, chests.

Walls, doors and roofs come from barn_porch, in timbers and lime. The caravan drives in through the wing; its wagon stands in the yard.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   # r r r j j g g . . # d d k #     r carpets on a rack  j jars  g spices  | the trader's room: desk, map, strongbox, couch
  1   # . . . . . . . . . . . . . #
  2   # s . . . . . . . . # . . t #     s silk on shelves
  3   # s . . . . . . . . # . . . #
  4   # . . . . . . . . . # # # # #
  5   # c . . . b b p p . . w w m #     c crates  b bales  p table of wares  w chests  m camel saddle
  6   # . . . # # # # # # # # # # #
  7   # c . . #      the yard: wagon, awnings, a well of cushions and tea
 ...
 11   # t . . #
 12   # D D D #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit.again import wall_end  # noqa: E402
f, c, o = furniture, clutter, outside

W, D = 15, 13
OCHRE = M.plaster.tinted(1.16, .90, .62)
TILE = M.clay_tile.tinted(1.0, .92, .86)
WH = building('warehouse_hoist')
bale, roll = WH.bale, WH.roll


def tiles(x0, x1, top, foot, name, axis='x', hidden=None, sag=.08, **_):
    if not (axis == 'x' and foot[1] < top[1]):
        slope(x0, x1, top, foot, name, parts=1, axis=axis, cut=hidden, sag=sag, mat=TILE)


B = building('barn_porch', (("W, D, H, F = 13, 10, 3.2, .30", "W, D, H, F = 15, 13, 3.0, .30"), ("PX, QX, ZB = 4, 9, 7 ", "PX, QX, ZB = 0, 5, 7 "), ("DX = 6.5\n", "DX = 2.5\n"),
                            ("RZ, TOP, FOOT = 3.5, 7.75, 3.16", "RZ, TOP, FOOT = 3.5, 6.45, 2.96"), ("WTOP, HALF = 6.65, 2.98", "WTOP, HALF = 6.95, 2.98"), ("GZ = 10.02", "GZ = 13.02"), ("('z', ZB, 0, PX), ", ""),
                            (", ('z', ZB, 0): ((1.55, 2.45, 1.35, 2.35),)", ""), ("((10.6, 11.5, 1.35, 2.35),)", "((6.4, 7.3, 1.25, 2.25), (12.6, 13.5, 1.25, 2.25))"),
                            ("((8.1, 8.9, 1.45, 2.35),)", "((10.9, 11.7, 1.25, 2.25),)"), ("x, y, r = 10.35, TOP - .25, .46", "x, y, r = -30, TOP - .25, .40"), ("        bring('sn_horseshoes', DX, 3.32, GZ + .20, 0, 1.15)\n", ""),
                            ("(DX - 1.70, DX + 1.70):\n            beam((x, -.05, GZ + .02), (x, 3.12", "(DX - 1.70, DX + 1.70):\n            beam((x, -.05, GZ + .02), (x, 2.92"), ("beam((DX - 2.0, 3.16, GZ + .05), (DX + 2.0, 3.16, GZ + .05)", "beam((DX - 2.0, 2.96, GZ + .05), (DX + 2.0, 2.96, GZ + .05)"),
                            ("GZ - .02, 3.02)", "GZ - .02, 2.82)"),
                            ("        bring('out_hay_bale', W + .10, y0 - .02, RZ - .02, 4, .86, wear=HAY)\n        bring('out_hay_stack', W - .05, y0 + .50, RZ, 0, (.55, .52, .62), wear=HAY)\n", ""),
                            ("        for i in range(12):\n            z, y = R.uniform(z0", "        for i in range(0):\n            z, y = R.uniform(z0"), ("z1), (e, y0, z0), (e, y1, z0), (e, y1, z1)], HAY)", "z1), (e, y0, z0), (e, y1, z0), (e, y1, z1)], M.beam.tinted(.34, .28, .22))")),
             board_wall=lambda *a, **b: fa.lime_wall(*a, wall=OCHRE, **b), boards=lambda *a: fa.framed(*a, wall=OCHRE), thatch=tiles, cap=lambda p, q, r=.13: ridge(p, q, mat=TILE.tinted(.86, .78, .72)),
             verge=lambda p, q, d=.13: beam((p[0], p[1] - .02, p[2]), q, .09, .27, M.oak.tinted(.6, .52, .46), sag=.02), STRAW=TILE)
H, F, ZB, QX, DX = B.H, B.F, B.ZB, B.QX, B.DX
XO, NX = 10.72, 9.72
JAR = [(.10, 0), (.20, .08), (.27, .34), (.24, .60), (.11, .78), (.10, .90), (.15, .95)]
SPICE = ((.95, .42, .16), (1.05, .78, .18), (.62, .16, .12), (.42, .50, .20), (.92, .86, .66), (.40, .26, .18))


def jar(x, z, s=1.0, tint=(1.15, .92, .76), h=0.0):
    lathe([(r * s, y * s) for r, y in JAR], (x, h, z), M.clay.tinted(*tint), 12)
    for y in (.38, .44):
        lathe([(.272 * s, y * s), (.274 * s, (y + .03) * s)], (x, h, z), M.clay.tinted(*[v * .5 for v in tint]), 12, cap=False)


def awning(x0, x1, z0, z1, h0, h1, tint, name='front_wall', posts=True):
    """Striped cloth from the wall out to two poles, its hem cut in scallops."""
    with part(name):
        n = max(4, round((x1 - x0) / .34))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            m = M.cloth.tinted(*(tint if i % 2 else (1.02, .94, .78)))
            mid = (z0 + z1) / 2
            sag = (h0 + h1) / 2 - .10
            flat([(a, sag, mid), (b, sag, mid), (b, h0, z0), (a, h0, z0)], m), flat([(a, h1, z1), (b, h1, z1), (b, sag, mid), (a, sag, mid)], m)
            flat([(a, h1 - .20, z1 + .02), ((a + b) / 2, h1 - .28, z1 + .02), (b, h1 - .20, z1 + .02), (b, h1, z1 + .01), (a, h1, z1 + .01)], m)
        if posts:
            for x in (x0 + .06, x1 - .06):
                beam((x, -.08, z1 - .04), (x, h1 + .02, z1 - .04), .09, .09, M.oak.tinted(.8, .62, .46), sag=0)
        beam((x0, h1, z1 - .02), (x1, h1, z1 - .02), .06, .06, M.oak.tinted(.8, .62, .46), sag=.01)


def floors_(S):
    tile = M.terracotta.tinted(1.02, .86, .74)
    with part('in_floor'):
        flags(F, F, XO - .2, ZB - F, 0, tile, (.62, .62)), flags(XO - .2, 4.7, W - F, ZB - F, 0, tile, (.62, .62)), flags(F, ZB - F, QX - F, D, 0, M.mortar.tinted(.80, .68, .54), (.70, .56))
        planks(XO, F, W - F, 4.75, .015, M.oak.tinted(.70, .50, .36), .24)


def walls_(S):
    with part('in_walls'):
        k.wall('x', F, 0, D - .02, 0, H, look='plaster', thick=.28, tint=(1.14, .92, .68)), k.wall('z', F, 0, XO - .20, 0, H, ((NX - .48, NX + .48, 2.08),) if B.BACK else (), look='plaster', thick=.28, tint=(1.14, .92, .68))
        if B.BACK:                                      # the street to the north: a plain door there, the great gate is the way to the yard
            k.doorway('z', F, NX - .48, NX + .48, 2.08, 0, M.oak.tinted(.55, .42, .32))
            flat([(NX - .48, .006, F + .1), (NX + .48, .006, F + .1), (NX + .48, .006, -.05), (NX - .48, .006, -.05)], M.mortar.tinted(.7, .62, .54))
        for u in (3.6, 7.2):
            beam((u, 0, F + .05), (u, H, F + .05), .20, .18, M.beam, sag=0)
        for u in (4.6, 8.6):
            beam((F + .05, 0, u), (F + .05, H, u), .20, .18, M.beam, sag=0)
        k.room_walls([dict(cells=(11, 1, 13, 3), look='panel', tint=(1.10, .84, .66), west=1)], 0, H, H - .001, W, wood=M.oak.tinted(.62, .5, .4))
        k.wall('z', 4.72, XO - .26, W, 0, H, look='plaster', tint=(1.14, .92, .68))
        beam((XO - .12, 0, 4.60), (XO - .12, H + .08, 4.60), .32, .32, M.beam, sag=0)
        wall_end(W - .17, 4.59, H, wide=.32), wall_end(W - .17, .14, H), wall_end(.14, D - .17, H)


def store(S):
    wood = M.oak.tinted(.80, .60, .44)
    with part('in_furniture'):
        # carpets: one hangs open on the wall, the others lie rolled on a rack
        for a in (.62, 3.10):
            for z in (.52, 1.08):
                beam((a, 0, z), (a, 1.12, z), .09, .09, wood, sag=0)
            for y in (.22, .66, 1.08):
                beam((a, y, .46), (a, y, 1.14), .07, .07, wood, sag=0)
        for i, (y, z, t) in enumerate(((.36, .66, (.80, .28, .22)), (.36, .95, (.30, .42, .66)), (.80, .66, (.86, .62, .28)), (.80, .95, (.40, .56, .38)), (1.22, .80, (.62, .22, .36)))):
            roll((.48 + .05 * (i % 2), y, z), (3.24 - .06 * (i % 3), y, z + .01), .135, t)
        S.piece('carpet_rack', (0, 0), (3, 1), 'S')
        for x, z, s, t in ((4.32, .80, 1.05, (1.25, .92, .72)), (4.98, .72, .88, (.70, .86, .92)), (4.72, 1.36, .70, (1.05, .74, .52))):
            jar(x, z, s, t)
        S.piece('jars', (4, 0), (1, 1), 'S')
        # spices in open sacks and bowls on a stepped stand
        for i, y in enumerate((.36, .74)):
            obox((6.72, y / 2 + .02, 1.02 - i * .48), (1.86, y, .48), wood)
            for j in range(4):
                x, z, t = 6.05 + j * .45, 1.02 - i * .48, SPICE[(i * 3 + j) % 6]
                lathe([(.13, 0), (.19, .07), (.20, .16), (.17, .16)], (x, y + .02, z), M.canvas.tinted(.9, .78, .6) if i == 0 else M.clay.tinted(.9, .7, .55), 9, cap=False)
                lathe([(.18, .13), (.10, .20), (0, .25)], (x, y + .02, z), M.sand.tinted(*t), 9)
        S.piece('counter', (5, 0), (2, 1), 'S')
        bring('sn_shelf_cloth', 8.52, 0, .86, 0, (1.15, .96, 1.1), wear=wood), S.piece('shelf', (8, 0), (1, 1), 'S')
        own(S, 'sn_shelf_jars', .86, 2.72, 'E', scale=(1.1, .92, 1.0), wear=wood)
        own(S, 'fine_crates', .98, 4.72, 'E', scale=.98)
        S.piece('cushions', (0, 6), (2, 1), 'E')
        B.BACK or (jar(9.72, .82, 1.12, (.62, .80, .88)), S.piece('jars', (9, 0), (1, 1), 'S'))
        own(S, 'home_potted_tree', 1.02, 1.95, 'E', scale=.9, plan=False)
        bale(4.92, 0, 6.02, (.98, .60, .72), (.95, .80, .58), 3), bale(5.92, 0, 6.05, (.84, .52, .70), (.74, .84, .86), -5), bale(5.36, .60, 6.02, (.86, .44, .64), (1.06, .70, .52), 6)
        S.piece('crate', (4, 5), (3, 1), 'N')
        # the table of wares: brass, silk, a carpet over it
        own(S, 'home_wear_coat_table', 8.35, 5.72, 'N', scale=.96, tag='table')
        own(S, 'fine_chest_open', 11.20, 5.82, 'N', scale=.98), own(S, 'home_jewel_case', 12.62, 5.86, 'N', scale=.90)
        bring('home_saddle', 13.92, 0, 5.62, -60, 1.0, wear=M.leather.tinted(1.10, .60, .42)), S.piece('saddle', (13, 5), (1, 1), 'W')
    with part('in_props'):
        for x0, x1, y0, y1, d, t in ((1.0, 2.76, 1.42, 2.72, 0, (.74, .22, .18)), (1.10, 2.66, 1.52, 2.62, .008, (.92, .72, .38)), (1.17, 2.59, 1.59, 2.55, .016, (.24, .30, .50)), (1.42, 2.34, 1.72, 2.42, .024, (.78, .26, .20))):
            flat([(x0, y0, F + .05 + d), (x1, y0, F + .05 + d), (x1, y1, F + .05 + d), (x0, y1, F + .05 + d)], M.carpet.tinted(*t))      # the carpet on the wall
        for x in (1.62, 1.88, 2.14):
            flat([(x - .10, 2.07, F + .085), (x, 1.88, F + .085), (x + .10, 2.07, F + .085), (x, 2.26, F + .085)], M.carpet.tinted(.95, .78, .44))
        # a second one on the west wall, blue, over a heap of cushions
        for z0, z1, y0, y1, d, t in ((5.75, 7.15, 1.30, 2.62, 0, (.22, .32, .52)), (5.84, 7.06, 1.39, 2.53, .008, (.90, .74, .44)), (5.90, 7.00, 1.45, 2.47, .016, (.34, .46, .64)), (6.14, 6.76, 1.62, 2.30, .024, (.76, .28, .20))):
            flat([(F + .05 + d, y0, z1), (F + .05 + d, y0, z0), (F + .05 + d, y1, z0), (F + .05 + d, y1, z1)], M.carpet.tinted(*t))
        beam((F + .07, 2.64, 5.68), (F + .07, 2.64, 7.22), .05, .05, M.brass, sag=0)
        for i, (x, z, h, t) in enumerate(((.78, 6.25, 0, (.80, .26, .20)), (.82, 6.85, 0, (.30, .42, .62)), (.76, 6.52, .17, (.92, .70, .30)), (1.30, 6.62, 0, (.42, .58, .42)))):
            obox((x, h + .09, z), (.54, .17, .54), M.cloth.tinted(*t), 12 * i - 10, taper=.86)
        beam((.92, 2.74, F + .07), (2.84, 2.74, F + .07), .05, .05, M.brass, sag=0)
        c.rug(5.9, 3.45, 3.0, 1.9, tint=(.78, .34, .26), edge=(.26, .30, .42)), S.piece('carpet', (4, 3), (3, 2))
        o.wall_lamp(S, 'z', F, 5.55, 1.95, 32), o.wall_lamp(S, 'x', F, 4.25, 1.92, 32), o.wall_lamp(S, 'z', 4.72, 12.2, 1.72, 34)


def lamps(S):
    """Three lamps of coloured glass on a stand beside the rug: the yard's own light."""
    with part('in_props'):
        x, z = 7.35, 2.35
        lathe([(.20, 0), (.20, .05), (.04, .08), (.035, 1.75), (0, 1.78)], (x, 0, z), M.brass.tinted(.85, .75, .55), 9)
        for a, y, t in ((0, 1.62, (1.0, .55, .25)), (120, 1.38, (.55, .80, 1.0)), (240, 1.50, (1.0, .85, .45))):
            q = math.radians(a)
            u, w = x + .30 * math.cos(q), z + .30 * math.sin(q)
            tube([(x, y + .16, z), (u, y + .22, w), (u, y + .05, w)], .014, M.brass, 4)
            lathe([(0, -.17), (.07, -.13), (.105, -.02), (.06, .06), (.03, .08)], (u, y, w), glow('A', level=.9, tint=t), 8)
        lamp('A', (x, 1.45, z + .1), 330, (1.0, .74, .42), .22)


def trader(S):
    """His own room: a desk, the map of the roads, the strongbox, a couch with cushions."""
    with part('in_furniture'):
        own(S, 'home_desk', 11.82, .88, 'S', scale=1.02), f.chair(S, (11, 1), 'N', off=(.35, .12))
        own(S, 'home_globe', 13.05, .82, 'S', scale=.95, plan=False), own(S, 'sn_seeds', 14.02, .80, 'S', scale=.98, wear=M.oak.tinted(.86, .56, .40))
        x, z, red = 13.95, 2.95, M.cloth.tinted(.78, .24, .20)
        obox((x, .22, z), (.78, .24, 1.62), M.oak.tinted(.7, .5, .38)), obox((x, .40, z), (.74, .16, 1.56), red, taper=.97), obox((x + .34, .66, z), (.14, .46, 1.60), red)
        for dz, t in ((-.52, (.92, .70, .30)), (.50, (.30, .42, .62))):
            obox((x + .12, .60, z + dz), (.16, .30, .34), M.cloth.tinted(*t), 0, rz=-18, taper=.9)
        S.piece('couch', (13, 2), (1, 2), 'W', 'seat')
        own(S, 'fine_chest_shut', XO + .62, 3.42, 'E', scale=.94)
    with part('in_props'):
        c.rug(12.35, 2.75, 1.7, 1.8, tint=(.34, .40, .60), edge=(.72, .52, .26)), S.piece('carpet', (11, 2), (2, 2))
        c.candle(S, 12.12, .80, .82, 34), place('coins', 11.62, .80, .95, 0), place('books', 11.40, .80, .80, 20)
        c.picture('z', F + .02, 12.0, 1.62, 1.1, .74, M.canvas.tinted(1.35, 1.12, .78))
        for p, q in (((11.62, 1.52), (11.92, 1.72)), ((11.92, 1.72), (12.18, 1.58)), ((12.18, 1.58), (12.40, 1.78))):
            beam((p[0], p[1], F + .06), (q[0], q[1], F + .06), .012, .012, M.cloth.tinted(.8, .2, .15), sag=0)


def wing(S):
    """The way in for the caravans: water skins, ropes, feed, a barrow; a bench for the drivers."""
    with part('in_furniture'):
        own(S, 'out_trough_water', .92, 7.85, 'E', scale=.92, wear=M.oak.tinted(.82, .66, .52))
        own(S, 'fine_sacks', .92, 9.25, 'E', scale=1.05)
        f.barrel(S, (0, 10), at=(.72, 10.35)), f.barrel(S, at=(1.22, 10.72), s=.82, plan=False)
        own(S, 'home_dining_bench', 4.12, 9.85, 'W', scale=.95)
        own(S, 'home_barrel_grain', 4.28, 11.55, 'W', scale=1.1), own(S, 'home_parcels', .82, 11.62, 'E', scale=1.05)
        jar(4.35, 7.55, 1.0, (.62, .80, .88)), jar(4.30, 8.25, .78, (1.25, .92, .72)), S.piece('jars', (4, 7), (1, 1), 'W')
    with part('in_props'):
        bring('out_rope_bundle', 1.62, 0, 11.35, 30, .74)
        o.wall_lamp(S, 'x', F, 8.62 + .5, 1.95, 32), c.coat(F + .06, 1.92, 9.9, (.62, .34, .22), ax='x')
        for x, z, power in ((2.6, 3.4, 170), (6.9, 4.0, 150), (12.4, 2.4, 140), (2.5, 9.6, 165), (12.2, 5.7, 70)):
            lamp('B', (x, 2.25, z), power, CANDLE, .9, note=False)


def yard(S):
    """The paved yard: the wagon under way, awnings on the store's wall, cushions and tea."""
    with part('base'):
        for i in range(12):
            rock((DX + (-.62, .62)[i % 2] + R.uniform(-.1, .1), -.10, D + .45 + i * .28), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))
        flags(QX + .05, ZB + .05, W - .05, D - .25, -.085, M.mortar.tinted(.80, .68, .54), (.86, .70))
        for a, b in (((QX + .1, D - .22), (8.7, D - .22)), ((11.6, D - .22), (W - .1, D - .22))):   # a low wall with an open gateway
            stone_block(a[0], -.1, a[1] - .16, b[0], .62, a[1] + .16, B.STONE, (.46, .25), .04)
        stone_block(W - .36, -.1, ZB + 2.6, W - .04, .62, D - .06, B.STONE, (.46, .25), .04)
        for x in (8.7, 11.6):
            stone_block(x - .24, -.1, D - .46, x + .24, 1.10, D + .02, B.STONE.tinted(1.1, 1.0, .9), (.4, .25), .03)
            o.tub(x, D - .22, 1.10, .62)
        for x, z in ((W + .28, 1.2), (W + .30, 5.4), (W + .2, 11.0)):
            o.foliage(x, .12, z, .36, 36, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
    awning(5.55, 8.15, ZB + .02, ZB + 1.75, 2.72, 2.12, (.82, .26, .20)), awning(11.75, 14.35, ZB + .02, ZB + 1.75, 2.72, 2.12, (.26, .42, .62))
    with part('front_wall'):
        place('wagon_full', 10.15, -.08, 10.75, 4, scale=1.45)                       # its shafts just take the game's horse (.60 wide)
        for i, (x, t) in enumerate(((5.98, (.80, .28, .22)), (6.38, (.86, .62, .28)), (6.78, (.30, .42, .66)))):   # carpets that lean on the wall
            roll((x, -.06, ZB + .52), (x + .05, 1.45 - .12 * i, ZB + .16), .13, t)
        for x, z, s, t in ((7.42, 7.52, 1.0, (1.25, .92, .72)), (7.92, 7.85, .74, (.70, .86, .92)), (14.2, 7.55, .95, (1.05, .74, .52))):
            jar(x, z, s, t, -.08)
        x, z = 13.0, 8.0                                   # tea on a low table, cushions round it
        lathe([(.34, 0), (.36, .05), (.10, .08), (.09, .26), (.46, .30), (.46, .34), (0, .34)], (x, -.08, z), M.brass.tinted(.9, .78, .55), 12)
        lathe([(.05, 0), (.10, .05), (.09, .14), (.03, .19), (0, .22)], (x - .08, .26, z), M.copper, 8)
        for dx, dz, t in ((-.75, .15, (.82, .26, .20)), (.1, .82, (.92, .70, .30)), (.80, .22, (.30, .42, .62))):
            obox((x + dx, .0, z + dz), (.52, .17, .52), M.cloth.tinted(*t), R.uniform(0, 40), taper=.86)
        beam((QX + .02, 0, ZB + .02), (QX + .02, H, ZB + .02), .16, .16, M.beam, sag=0)
        x, z = QX, 12.35
        beam((x, 2.52, z), (x + 1.15, 2.52, z), .06, .07, M.iron), beam((x + .02, 2.0, z), (x + .58, 2.48, z), .04, .05, M.iron)
        for i in range(3):
            obox((x + .66, 2.22 - i * .235, z), (.84, .225, .06), M.oak.tinted(.62, .44, .30), grain='x')
        lathe([(r * .42, y * .46) for r, y in JAR], (x + .66, 1.78, z + .04), M.brass, 9, squash=1.0)
    S.sign([x + .66, 2.0, z])


def make(plan, preview):
    S = Set('trader_yard', W, D, 1, seed=43, storey=H, height=8.6, types=['trader_yard'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [7.35, 1.45, 2.35], [7.0, .8, 6.0]
    S.solid = [list(r) for r in ('###############', '#.............#', '#.........#...#', '#.........#...#', '#.........#####', '#.............#', '#...###########') + ('#...#          ',) * 5 + ('#####          ',)]
    S.set_door(9, 0, (9, 1)) if B.BACK else S.set_door(2, 12, (2, 11))
    if B.BACK:
        with part('in_street_door'):                    # (the game opens it)
            door_leaf(NX - .47, .03, F - .10, .94, 2.04, M.oak.tinted(.72, .60, .50))
    S.room('office', (11, 1, 13, 3)), S.room_door((10, 1), (11, 1))
    S.room('warehouse_floor', 'auto', public=True)
    for step in (floors_, walls_, store, lamps, trader, wing, B.front, yard, B.roofs):
        step(S)
    S.spill((NX, .6, .5) if B.BACK else (DX, .6, 12.6), 5.5)
    sun()
    return S


run(make)
