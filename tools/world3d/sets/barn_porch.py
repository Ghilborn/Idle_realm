"""The barn: a threshing barn of boards on a stone foot, thatched like the farmhouse beside it. Its great doors stand in a tall gabled porch.

A cart drives in through the porch onto the beaten earth, where the corner is threshed; hay goes up into the loft at the back. The animals stand in the west,
the farmer's bench, tools and grain are in the east. The owner: "needs a large barn door", "log cabins or plank walls, have horse stalls, dirt ground", "tables etc against wall".

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   E E E E h h g g L o w w s     E horse stalls  h hay bales, g grain, L ladder: all under the loft  w workbench  s saddle
  1   E E E E . . . . . . . . .
  2   E E E E . . . . . . . . b     b hay bales
  3   E E E E . . . p p . . . b
  4   P P P P g g . . . . . C C     P pen  g heap of threshed grain  p plough  o grindstone  C cart
  5   P P P P . . . . . t t C C     t boards
  6   # # # # . . . . . # # # #
  7           b . . . s             b barrow  s sacks
  8           # . . . s             wagon to the west, paddock with trough and hay to the east
  9           # # D # #
One floor. The door cell is the middle of two leaves, 3.2 wide and 3 high.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.bring import bring  # noqa: E402
from setkit.core import solid  # noqa: E402
from setkit.farm import BOARD, STRAW, boards, board_wall, great_door, hay_rack, litter, rail_fence, stall_side, hurdle, plough, hay_fork, scythe, thatch, thatch_ridge as cap, verge  # noqa: E402
f, c, o = furniture, clutter, outside

W, D, H, F = 13, 10, 3.2, .30
PX, QX, ZB = 4, 9, 7        # the porch from west to east; the barn's own front
DX = 6.5
RZ, TOP, FOOT = 3.5, 7.75, 3.16
WTOP, HALF = 6.65, 2.98
GZ = 10.02
HAY = M.hay.tinted(1.12, .96, .66)
BACK, BX = '--plan=back' in sys.argv, 9.42   # the street is to the north: a plank door beside the workbench; the great doors are the way to the fields
STALL, Z1, Z2 = 3.78, 2.52, 4.74        # the stalls: 3.5 deep and 2.2 wide, for a horse 2.6 long (the destrier, walking 2.7)
STONE = M.fieldstone.tinted(1.42, 1.27, 1.06)
main = lambda z: TOP - abs(z - RZ) * (TOP - FOOT) / 3.98
porch = lambda x: WTOP - abs(x - DX) * (WTOP - FOOT) / HALF
OLD = BOARD.tinted(*[v * q for v, q in zip(BOARD.tint, (.92, .90, .86))])
INNER = BOARD.tinted(*[v * q for v, q in zip(BOARD.tint, (1.02, .96, .88))])
RUNS = [('z', GZ - .02, PX, DX - 1.6), ('z', GZ - .02, DX + 1.6, QX), ('x', QX, ZB, D), ('z', ZB, 0, PX), ('z', ZB, QX, W), ('x', W, 0, ZB)]


def earth(S):
    """Beaten earth, a little uneven, two ruts from the door, boards where the corn is threshed."""
    soil = M.dirt.tinted(.86, .74, .62)
    with part('in_floor'):
        def bed(x0, z0, x1, z1, step=.55):
            n, m = round((x1 - x0) / step), round((z1 - z0) / step)
            v, fs, uv = [], [], []
            for j in range(m + 1):
                for i in range(n + 1):
                    x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * j / m
                    rut = -.035 * max(0, 1 - abs(abs(x - DX) - .62) / .24) if z > 3.2 else 0
                    edge = i in (0, n) or j in (0, m)
                    v.append((x, rut + (0 if edge else R.uniform(-.012, .012)), z))
            for j in range(m):
                for i in range(n):
                    a = j * (n + 1) + i
                    fs.append([a + n + 1, a + n + 2, a + 1, a])
                    uv += [(v[q][0] / soil.span, -v[q][2] / soil.span) for q in fs[-1]]
            add(v, fs, uv, solid(soil), True)
        bed(F, F, W - .28, ZB - .02)
        bed(PX + .28, ZB - .02, QX - .28, D)
        litter(5.3, 2.05, 1.3, .7, n=46), litter(6.75, 2.35, .8, .5, n=34), litter(11.35, 2.7, 1.1, 1.3, n=44)


def frame(S):
    with part('in_walls'):
        for ax, a, b, posts in (('x', 0, ZB, (.12, 2.42, 4.62, 6.85)), ('z', 0, W, (.2, 4.0, 9.0, 12.85))):
            door = BACK and ax == 'z'
            for p, q in ((a, BX - .50), (BX + .50, b)) if door else ((a, b),):
                k.face(ax, F, p, q, 0, .52, STONE.tinted(1.05, .92, .76), (.44, .24), .04)
                board_wall(ax, F - .02, p, q, .50, H - .05, INNER, posts=[u for u in posts if p < u < q and not (door and abs(u - BX) < .7)], rails=(.56, 1.95))
            if door:
                board_wall(ax, F - .02, BX - .50, BX + .50, 2.10, H - .05, INNER, posts=(), rails=())
                for u in (BX - .53, BX + .53):
                    beam((u, 0, F), (u, 2.12, F), .16, .22, M.beam, sag=0)
                beam((BX - .70, 2.16, F), (BX + .70, 2.16, F), .24, .17, M.beam, sag=0)
                flat([(BX - .5, .005, F + .1), (BX + .5, .005, F + .1), (BX + .5, .005, -.05), (BX - .5, .005, -.05)], M.dirt.tinted(.8, .7, .6))
            pts = (((F, H, a), (F, H, b)) if ax == 'x' else ((a, H, F), (b, H, F)))
            beam(*pts, .30, .24, M.beam)
        for z in (2.42, 4.62):
            beam((F + .1, 2.25, z), (F + .75, H - .1, z), .12, .13, M.beam)
        # light through the gaps between the boards
        for u, y in ((10.12, 1.2), (11.42, 2.2), (12.35, 1.15)) if BACK else ((10.02, 1.2), (11.42, 2.2), (12.35, 1.15)):
            flat([(u, y, F + .05), (u + .035, y, F + .05), (u + .035, y + .62, F + .05), (u, y + .62, F + .05)], glow('B', level=.35, tint=(1.0, .86, .62)))
    if BACK:
        with part('in_street_door'):                    # (the game opens it)
            door_leaf(BX - .47, .03, F - .10, .94, 2.06, OLD)
    with part('in_beams'):
        for x in (4.0, 9.0):                         # (whole beams over the floor would hide the horses and the ladder)
            beam((x, H - .06, F), (x, H - .06, F + 1.0), .20, .24, M.beam, sag=0), beam((x, 2.30, F + .12), (x, H - .16, F + .85), .13, .14, M.beam)


def loft(S):
    """Hay up on the loft, bales and grain under it, the ladder at its east end."""
    y, z1, x0, x1 = 2.12, 1.72, PX + .25, 8.25
    with part('in_beams'):
        planks(x0, F, x1, z1, y, M.planks_old.tinted(1.05, .84, .64), .26, under=True)
        beam((x0, y - .12, z1 - .04), (x1, y - .12, z1 - .04), .18, .20, M.beam, sag=.01)
        for x in (x0 + .1, x1 - .1):
            beam((x, 0, z1 - .06), (x, y - .1, z1 - .06), .18, .18, M.beam, sag=0)
            s = 1 if x < 6 else -1
            beam((x + s * .05, 1.55, z1 - .06), (x + s * .6, y - .16, z1 - .06), .11, .12, M.beam)
        bring('out_hay_stack', 5.2, y - .05, .98, 20, (1.15, .84, 1.02), wear=HAY)
        bring('out_hay_bale', 6.55, y, .82, 88, .92, wear=HAY), bring('out_hay_bale', 7.55, y, .90, 97, .92, wear=HAY), bring('out_hay_bale', 7.0, y + .58, .80, 84, .92, wear=HAY)
        for x in (4.6, 5.6, 6.7):                    # wisps that hang over the edge
            litter(x, z1 - .12, .7, .35, y + .02, 10)
    with part('in_furniture'):
        for x, z, h, t in ((4.98, .98, 0, 4), (5.92, .92, 0, -5)):
            bring('out_hay_bale', x, h, z, t + 90, .92, wear=HAY)
        S.piece('hay', (4, 0), (2, 1), 'S')
        place('home_barrel_grain', 6.85, 0, .72, 'S', scale=1.08)
        place('fine_sacks', 7.72, 0, .82, 'S', scale=1.05)
        S.piece('sack', (6, 0), (2, 1), 'S')
        ladder(8.62, 1.45, y + .55, .72)
        S.piece('ladder', (8, 0), (1, 1), 'S')


def ladder(x, z, high, lean, w=.48):
    wood = M.oak.tinted(1.05, .82, .60)
    p = lambda s, t: (x + s * w / 2, high * t, z - lean * t)
    for s in (-1, 1):
        beam(p(s, 0), p(s, 1), .06, .08, wood, sag=0)
    for i in range(1, 9):
        a, b = p(-1, i / 9), p(1, i / 9)
        beam(a, b, .045, .045, wood.tinted(.85, .78, .7), sag=0, segs=1)


def animals(S):
    """Two stalls for the plough horses, a pen for the small beasts."""
    with part('in_furniture'):
        for z in (Z1, Z2):
            stall_side(F + .02, STALL, z)
        for z in ((F + Z1) / 2, (Z1 + Z2) / 2):
            litter(2.3, z, 2.9, 1.85, n=26)
            hay_rack(z - .72, z + .72, F + .02)
            bring('out_trough_feed', .62, 0, z, 0, (.70, .82, .92), wear=M.oak.tinted(.86, .68, .52))
        beam((STALL - .02, .98, .42), (STALL - .02, .98, Z1 - .05), .07, .09, M.oak.tinted(.85, .66, .50), sag=.03)      # the bar that keeps it in
        beam((STALL - .02, .98, Z1 + .05), (STALL - .55, .05, Z2 - .75), .07, .09, M.oak.tinted(.85, .66, .50), sag=0)    # the other let down
        S.piece('trough', (0, 0), (4, 2), 'E'), S.piece('horse_stall', (0, 2), (4, 2), 'E')
        for z in (4.95, 5.82):                      # the pen: hurdles, a tub of water, a heap of hay
            hurdle((STALL - .05, z), (STALL - .05, z + .82))
        litter(2.0, 5.75, 2.9, 1.75, n=26)
        bring('out_hay_stack', 1.0, 0, 5.5, 60, (.80, .60, .80), wear=HAY)
        place('fine_tub', 2.95, 0, 6.15, 20)
        S.piece('pen', (0, 4), (4, 2), 'E')
    with part('in_props'):
        q = M.cloth.tinted(.62, .22, .18)            # a blanket and a halter over the partition
        obox((2.3, 1.36, Z1 + .02), (.86, .035, .20), q, rz=-5), obox((2.3, 1.10, Z1 + .115), (.86, .52, .025), q, rz=-5)
        for y in (1.24, .92):
            obox((2.3, y, Z1 + .13), (.86, .06, .02), M.cloth.tinted(1.0, .82, .45), rz=-5)
        place('fine_bucket', 4.12, 0, Z1 + .1, 30)
        for z in (Z1, Z2):
            tube([(F + .18, 1.86, z - .08), (F + .26, 1.50, z - .16), (F + .24, 1.22, z), (F + .26, 1.50, z + .16), (F + .18, 1.86, z + .08)], .018, M.leather.tinted(.7, .5, .36), 4)


def work(S):
    """East: the bench with its tools on the wall, the saddle, bales, the cart."""
    with part('in_furniture'):
        place('st_workbench', 10.76 if BACK else 10.55, 0, .74, 'S')
        S.piece('table', (10, 0), (2, 1), 'S')
        place('home_tool_wall', 10.55, .42, F + .56, 'S', scale=1.12)
        bring('home_saddle', 12.15, 0, .95, -20, 1.0, wear=M.leather.tinted(.95, .66, .46))
        S.piece('saddle', (12, 0), (1, 1), 'S')
        for x, z, h, t in ((12.22, 2.35, 0, 3), (12.20, 3.40, 0, -4), (12.18, 2.90, .58, 8)):
            bring('out_hay_bale', x, h, z, t, .90, wear=HAY)
        S.piece('hay', (12, 2), (1, 2), 'W')
        bring('st_cart_lo', 11.72, 0, 5.42, 178, .92, wear=M.oak.tinted(.90, .70, .52))
        S.piece('cart', (11, 5), (2, 1), 'W')
        plough(8.55, 3.95, 12)
        S.piece('plough', (7, 3), (2, 1), 'S')
        place('home_grindstone', *((9.35, 0, 6.3) if BACK else (9.30, 0, 1.30)), 'E', scale=1.05)
        place('home_plank_stack', 9.95, 0, 5.92, 'S', scale=.98)
        S.piece('planks', (9, 5), (2, 1), 'N')
        f.barrel(S, at=(11.18, 6.36), plan=False)
        place('fine_barrow', 5.0, 0, 7.72, 82)
        S.piece('barrow', (4, 7), (1, 1), 'E')
    with part('in_props'):
        for x, z, s in ((11.60, 5.30, 1.0), (12.02, 5.55, .9)):
            f.sack(S, at=(x, z), h=.46, s=s * .85, plan=False)
        place('home_basket_roots', 11.62, 0, 1.42, 10, scale=1.0), place('home_basket_grain', 8.35, 0, 8.95, 40, scale=1.15)
        scythe(11.62, F + .16, 1.32), hay_fork((4.20, 0, 1.95), (4.42, 1.66, 1.70)), hay_fork((6.05, .30, 5.02), (4.92, .22, 4.72))
        for x, z, t in ((8.30, 7.72, 0), (8.36, 8.36, 1)):
            f.sack(S, at=(x, z), s=1.05 - .1 * t, plan=False)
        S.piece('sack', (8, 7), (1, 2), 'W')
        # threshed corn, the shovel in it, the flail beside it
        gold = M.straw.tinted(1.25, .98, .52)
        lathe([(.62, 0), (.50, .10), (.30, .24), (.10, .34), (0, .36)], (5.05, 0, 4.72), gold, 13, squash=.9)
        tube([(5.35, .03, 5.45), (6.35, .03, 5.72)], .022, M.oak, 5), tube([(6.36, .03, 5.72), (6.46, .035, 5.66)], .010, M.rope, 3), tube([(6.47, .035, 5.66), (6.80, .035, 5.36)], .032, M.oak.tinted(.8, .7, .6), 5)
        S.piece('grain', (4, 4), (2, 1), 'E')
        place('fine_broom', 8.62 if BACK else 9.62, 0, .52, 0)
        c.lantern(S, DX, 1.70, 2.02, 300, 1.35, group='A', hang=.50)
        o.wall_lamp(S, 'z', F, 9.42 if BACK else 9.35, 2.42 if BACK else 1.95, 34), o.wall_lamp(S, 'x', F + .1, 4.62, 2.25, 34)
        c.lantern(S, QX, H - 1.0, 1.18, 40, 1.1, hang=.70), c.lantern(S, PX + .32, 1.52, 1.98, 40, 1.0, hang=.18, note=False)
        c.candle(S, 11.15, .96, .62, 18)
        for x, z, power in ((1.9, 3.4, 150), (6.4, 4.4, 170), (11.0, 3.6, 170), (6.6, 8.0, 110), (6.0, 1.9, 60)):
            lamp('B', (x, 2.3, z), power, CANDLE, .9, note=False)
        S.piece('carpet', (6, 7), (1, 1))


def front(S):
    with part('stub'):
        for ax, at, a, b in RUNS:
            stones((a, -.1, at) if ax == 'z' else (at, -.1, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, .42, STONE, (.46, .25), .05)
            beam(*(((a, .35, at - .15), (b, .35, at - .15)) if ax == 'z' else ((at - .15, .35, a), (at - .15, .35, b))), .34, .1, M.oak.tinted(.42, .36, .32))
        stone_block(PX - .02, -.1, ZB, PX + .28, .30, D - .02, STONE, (.46, .25), .03)
        beam((PX + .14, .35, ZB - .1), (PX + .14, .35, D), .34, .1, M.oak.tinted(.42, .36, .32))
        flat([(DX - 1.6, .0, GZ), (DX + 1.6, .0, GZ), (DX + 1.6, .0, D - .4), (DX - 1.6, .0, D - .4)], M.dirt.tinted(.8, .7, .6))
    holes = {('z', ZB, QX): ((10.6, 11.5, 1.35, 2.35),), ('x', W, 0): ((1.35, 2.25, 1.35, 2.35), (4.75, 5.65, 1.35, 2.35)), ('x', QX, ZB): ((8.1, 8.9, 1.45, 2.35),), ('z', ZB, 0): ((1.55, 2.45, 1.35, 2.35),)}
    with part('front_wall'):
        for ax, at, a, b in RUNS:
            stones((a, .32, at) if ax == 'z' else (at, .32, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, .42, STONE, (.46, .25), .05)
            put, gaps = k.spots(ax, at - .02), holes.get((ax, at, a), ())
            board_wall(ax, at - .02, a, b, .72, H, OLD, posts=[u for u in (a + .10, b - .10)], gaps=gaps)
            beam(put(a, .78, .05), put(b, .78, .05), .16, .13, M.beam, sag=0)
            for p, q, lo, hi in gaps:                   # openings with a cross, a shutter pushed up over each
                window(ax, at - .02, (p + q) / 2, lo, q - p, hi - lo, bars=(2, 2), level=.7, wood=M.oak.tinted(.62, .52, .42))
                s0, s1 = put(p, hi + .22, .06), put(q, hi + .22, .06)
                dz = (0, 0, .42) if ax == 'z' else (.42, 0, 0)
                ring = [(s0[0] + dz[0], s0[1] - .13, s0[2] + dz[2]), (s1[0] + dz[0], s1[1] - .13, s1[2] + dz[2]), s1, s0]
                flat(ring if ax == 'z' else ring[::-1], OLD), beam(ring[0], ring[1], .05, .05, M.beam, sag=0)
                lamp('B', put((p + q) / 2, 1.5, .6), 5, CANDLE, .35, note=False)
        for x in (DX - 1.70, DX + 1.70):
            beam((x, -.05, GZ + .02), (x, 3.12, GZ + .02), .26, .26, M.beam, sag=0)
        beam((DX - 2.0, 3.16, GZ + .05), (DX + 2.0, 3.16, GZ + .05), .30, .28, M.beam)
        bring('sn_horseshoes', DX, 3.32, GZ + .20, 0, 1.15)
        c.lantern(S, DX - 2.10, 1.95, D + .32, 78, 1.3, hang=.35), c.lantern(S, DX + 2.10, 1.95, D + .32, 78, 1.3, hang=.35, note=False)
    with part('front_wall' if BACK else 'front_door'):
        great_door(DX - 1.58, DX + 1.58, GZ - .02, 3.02)


def yard(S):
    with part('base'):
        for i in range(12):                            # the drive: two ruts of worn stone and earth
            rock((DX + (-.62, .62)[i % 2] + R.uniform(-.1, .1), -.10, D + .5 + i * .30), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.dirt.tinted(.9, .8, .7) if i % 3 else M.mortar.tinted(.8, .74, .66))
        rail_fence([(QX + .30, 9.72), (10.55, 9.78), (11.75, 9.74), (12.85, 9.72)], -.08), rail_fence([(12.85, 9.72), (12.88, 8.45), (12.90, 7.32)], -.08)
        flat([(QX + .1, -.07, 9.7), (12.8, -.07, 9.7), (12.8, -.07, ZB), (QX + .1, -.07, ZB)], M.mud.tinted(1.0, .86, .70))
        bring('out_trough_water', 10.5, -.06, 9.15, 90, .95, wear=M.oak.tinted(.8, .64, .5)), bring('out_hay_stack', 12.0, -.06, 8.15, 40, .92, wear=HAY), litter(11.6, 8.5, 2.0, 1.2, -.05, 20)
        for x, z in ((W + .28, 1.0), (W + .30, 6.4), (.2, ZB + .35), (PX - .4, D + .1)):
            o.foliage(x, .12, z, .36, 40, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        c.logs_pile(W + .08, -.08, 2.55, 1.9, .85, .42, 'z', .085)
    with part('front_wall'):
        place('wagon_full', 1.95, -.08, 8.62, 90, scale=.88)
        f.barrel(S, at=(PX - .42, 7.55), plan=False, h=-.09)


def roofs(S):
    with part('front_gable'):
        boards('z', GZ, PX - .02, QX + .02, H + .06, lambda x: porch(x) - .10, DX, 1.95)
        # the hatch over the doors, its beam and hook
        window('z', GZ + .03, DX, H + .85, .95, .95, bars=(2, 2), level=.5, wood=M.oak.tinted(.62, .52, .42))
        beam((DX, H + 2.32, GZ - .1), (DX, H + 2.32, GZ + .85), .14, .16, M.beam, sag=0)
        tube([(DX, H + 2.24, GZ + .72), (DX, H + 1.72, GZ + .72)], .014, M.rope, 4), tube([(DX, H + 1.72, GZ + .72), (DX + .07, H + 1.62, GZ + .72), (DX, H + 1.55, GZ + .72), (DX - .06, H + 1.60, GZ + .72)], .016, M.iron, 4)
        boards('x', W, 0, ZB + .02, H + .02, lambda z: main(z) - .10, RZ, 2.55)
        # the hay door in the east gable: one leaf open, hay behind it
        z0, z1, y0, y1 = 2.95, 4.05, H + .62, H + 1.95
        e = W + .035
        flat([(e, y0, z1), (e, y0, z0), (e, y1, z0), (e, y1, z1)], HAY)
        bring('out_hay_bale', W + .10, y0 - .02, RZ - .02, 4, .86, wear=HAY)
        bring('out_hay_stack', W - .05, y0 + .50, RZ, 0, (.55, .52, .62), wear=HAY)
        beam((W - .1, H + 2.42, RZ), (W + .95, H + 2.42, RZ), .14, .16, M.beam, sag=0), tube([(W + .80, H + 2.34, RZ), (W + .80, H + 1.55, RZ)], .014, M.rope, 4)
        for i in range(12):
            z, y = R.uniform(z0 + .1, z1 - .1), R.uniform(y0, y0 + .5)
            beam((e, y, z), (e + R.uniform(.12, .26), y - R.uniform(.05, .2), z + R.uniform(-.1, .1)), .02, .014, M.straw.tinted(1.1, .9, .6), sag=0, segs=1, ends=False)
        for p, q in (((y0, z0), (y0, z1)), ((y1, z0), (y1, z1)), ((y0, z0), (y1, z0)), ((y0, z1), (y1, z1))):
            beam((e + .03, p[0], p[1]), (e + .03, q[0], q[1]), .10, .12, M.beam, sag=0)
        for i in range(3):
            beam((e + .12 + .11 * i, y0 + .02, z1 + .10 + .15 * i), (e + .12 + .11 * i, y1 - .02, z1 + .10 + .15 * i), .17, .045, OLD, sag=0, up=(.80, 0, -.60), segs=1)
        flat([(QX, H - .05, GZ), (QX, H - .05, ZB), (QX, porch(QX) - .05, ZB), (QX, porch(QX) - .05, GZ)], BOARD)
        flat([(W, H - .1, .02), (0, H - .1, .02), (0, main(0), .02), (W, main(0), .02)], BOARD)
        flat([(.02, H - .1, 0), (.02, H - .1, ZB), (.02, main(ZB) - .1, ZB), (.02, TOP - .12, RZ), (.02, main(0) - .1, 0)], BOARD)
    thatch(-.42, W + .40, (TOP, RZ), (FOOT, RZ + 3.98), 'roof_1', hidden=lambda x, t: abs(x - DX) < HALF and porch(x) > TOP + (FOOT - TOP) * t + .10)
    thatch(-.42, W + .40, (TOP, RZ), (FOOT, RZ - 3.98), 'roof_1', seg=1.3)
    thatch(RZ + .3, GZ + .55, (WTOP, DX), (FOOT, DX + HALF), 'roof_0', axis='z', sag=.05, hidden=lambda z, t: main(z) > WTOP + (FOOT - WTOP) * t + .10)
    with part('roof_0'):
        cap((DX, WTOP + .06, RZ + 1.0), (DX, WTOP + .06, GZ + .58))
        flat([(DX, WTOP, RZ), (DX, WTOP, GZ + .5), (DX - HALF, FOOT, GZ + .5), (DX - HALF, FOOT, RZ)][::-1], STRAW)
        flat([(DX, WTOP - .1, RZ), (DX, WTOP - .1, GZ), (DX + HALF - .03, FOOT - .07, GZ), (DX + HALF - .03, FOOT - .07, RZ)], M.beam)
        for s in (-1, 1):
            verge((DX + s * HALF, FOOT + .02, GZ + .50), (DX, WTOP + .02, GZ + .50))
    with part('roof_1'):
        cap((-.46, TOP + .06, RZ), (W + .44, TOP + .06, RZ), .20)
        flat([(-.4, TOP - .05, RZ), (W + .36, TOP - .05, RZ), (W + .36, FOOT - .05, RZ - 3.98), (-.4, FOOT - .05, RZ - 3.98)], STRAW)
        flat([(-.3, TOP - .18, RZ), (W + .26, TOP - .18, RZ), (W + .26, FOOT + .02, 7.2), (-.3, FOOT + .02, 7.2)][::-1], M.beam)
        for s in (-1, 1):
            verge((W + .36, FOOT + .02, RZ + s * 3.98), (W + .36, TOP + .02, RZ))
        # a louvre on the ridge lets the hay breathe
        x, y, r = 10.35, TOP - .25, .46
        for q in range(4):
            v = y + .42 + q * .13
            beam((x - r, v, RZ + r), (x + r, v, RZ + r), .05, .10, OLD, sag=0, segs=1), beam((x + r, v, RZ - r), (x + r, v, RZ + r), .05, .10, OLD, sag=0, segs=1)
        box(x - r + .05, y, RZ - r + .05, x + r - .05, y + .92, RZ + r - .05, M.beam.tinted(.35, .32, .3))
        for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            beam((x + a * r, y - .1, RZ + b * r), (x + a * r, y + .98, RZ + b * r), .11, .11, M.beam, sag=0)
        t, g = (x, y + 1.62, RZ), r + .20
        ring = [(x - g, y + .92, RZ + g), (x + g, y + .92, RZ + g), (x + g, y + .92, RZ - g), (x - g, y + .92, RZ - g)]
        for i in range(4):
            flat([ring[i], ring[(i + 1) % 4], t], STRAW)
        tube(ring[:3], .06, STRAW, 6), lathe([(.05, 0), (.06, .06), (.02, .20), (0, .34)], (x, y + 1.56, RZ), M.oak, 6)


def make(plan, preview):
    S = Set('barn_porch', W, D, 1, seed=31, storey=H, height=9.2, types=['barn'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal = [DX, 1.6, 2.2]
    S.view = [6.5, .8, 5.0]
    S.solid = [list(r) for r in ('#############',) + ('#...........#',) * 5 + ('####.....####', '    #...#    ', '    #...#    ', '    #####    ')]
    if BACK:
        S.set_door(9, 0, (9, 1))
    else:
        S.set_door(6, 9, (6, 8))
    S.room('animal_pens', (1, 1, 4, 5))
    S.room('threshing_floor', 'auto', public=True)
    for step in (earth, frame, loft, animals, work, front, yard, roofs):
        step(S)
    S.spill((BX, .6, .5) if BACK else (DX, .6, 9.6), 5.5)
    sun()
    return S


run(make)
