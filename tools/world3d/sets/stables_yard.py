"""The town stables: the barn's sister in round logs under shingles. An L: four stalls along the back, a drive-through wing with the great gate, a paddock in the corner.

Its outside comes from barn_porch (front, roofs), its stalls and hay racks from the barn's kit (setkit/farm.py). The owner: "Should be similar to barn. big barn door.
log or plank walls", "Make sure stalls are big enough for the horse model" (3.5 x 2.2, nothing over them).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   # t t t # S S S S S S S S #     t saddles, harness on the wall   S four stalls
  1   # . . . # S S S S S S S S #
  2   # . . c # S S S S S S S S #     c chest
  3   # b . . # S S S S S S S S #     b bridles, bench
  4   # . . . # . . . . . . . . #
  5   # # . # # . . . . . . . . #
  6   # . . . . . . . # # # # # #     (the main house ends at 7; the wing goes on)
  7   # h . . . . #                   h hay bales, the stablemaster's desk by the gate
  8   # h . . . d #    paddock
  9   # . . . . d #
 10   # # D D D # #
"""
import math, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.bring import bring  # noqa: E402
from setkit.farm import BOARD, hay_fork, hay_rack, litter, log_wall, rail_fence, stall_side  # noqa: E402
f, c, o = furniture, clutter, outside


def barn(**new):
    """barn_porch as a module, with other measures: its walls, doors and roofs."""
    m = types.ModuleType('barn_porch')
    m.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'barn_porch.py')
    s = open(m.__file__, encoding='utf-8').read()
    for a, b in (("\nrun(make)", "\n"), ("W, D, H, F = 13, 10, 3.2, .30", "W, D, H, F = 14, 11, 3.2, .30"), ("PX, QX, ZB = 4, 9, 7 ", "PX, QX, ZB = 0, 6, 7 "), ("DX = 6.5\n", "DX = 3.0\n"),
                 ("WTOP, HALF = 6.65, 2.98", "WTOP, HALF = 6.95, 3.46"), ("GZ = 10.02", "GZ = 11.02"), ("('z', ZB, 0, PX), ", ""), (", ('z', ZB, 0): ((1.55, 2.45, 1.35, 2.35),)", ""),
                 ("((10.6, 11.5, 1.35, 2.35),)", "((7.6, 8.5, 1.35, 2.35), (10.9, 11.8, 1.35, 2.35))"), ("('x', QX, ZB): ((8.1, 8.9, 1.45, 2.35),)", "('x', QX, ZB): ((8.55, 9.45, 1.35, 2.35),)"),
                 ("x, y, r = 10.35, TOP - .25, .46", "x, y, r = 9.6, TOP - .25, .46")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(compile(s, m.__file__, 'exec'), m.__dict__)
    m.__dict__.update(new)
    return m


SHINGLE = M.shingle.tinted(1.05, .92, .80)


def shingles(x0, x1, top, foot, name, axis='x', hidden=None, sag=.08, **_):
    if axis == 'x' and foot[1] < top[1]:                  # (the back is closed by one sheet in roofs())
        return
    slope(x0, x1, top, foot, name, parts=1, axis=axis, cut=hidden, sag=sag, mat=SHINGLE)


def barge(p, q, d=.13):
    beam((p[0], p[1] - .02, p[2]), (q[0], q[1], q[2]), .09, .27, M.oak.tinted(.6, .52, .46), sag=.02)


B = barn(board_wall=log_wall, thatch=shingles, cap=lambda p, q, r=.13: ridge(p, q, mat=SHINGLE.tinted(.85, .74, .64)), verge=barge, STRAW=SHINGLE, OLD=fa.LOG.tinted(.92, .68, .48))
W, D = 14, 11
H, F, ZB, QX, DX = B.H, B.F, B.ZB, B.QX, B.DX
STONE, HAY = B.STONE, B.HAY
XW = 4.72                                   # the wall between tack room and stalls
LINES = (4.98, 7.16, 9.34, 11.52, 13.68)    # the sides of the four stalls
DEEP = 3.80
BACK, BX = '--plan=back' in sys.argv, 5.62    # the street is to the north: one stall less, there one comes in; the great gate leads to the fields


def earth(S):
    soil = M.dirt.tinted(.86, .74, .62)
    with part('in_floor'):
        fa_bed(F, 5.46, W - .28, ZB - .02, soil), fa_bed(XW - .1, F, W - .28, 5.5, soil), fa_bed(F, ZB - .02, QX - .28, D, soil)
        planks(F, F, XW - .2, 5.50, .02, M.planks_old.tinted(1.02, .80, .60), .26)
        # a gutter of stones before the stalls, straw at the edges
        flags(XW + .1, DEEP + .30, W - .3, DEEP + .72, .012, M.mortar.tinted(.62, .54, .47), (.46, .40))
        litter(6.0, 5.0, 1.0, .6, n=22), litter(10.8, 5.3, 1.3, .5, n=26), litter(1.6, 7.6, 1.2, 1.0, n=26)


def fa_bed(x0, z0, x1, z1, mat, step=.55):
    from setkit.core import solid
    n, m = max(1, round((x1 - x0) / step)), max(1, round((z1 - z0) / step))
    v, fs, uv = [], [], []
    for j in range(m + 1):
        for i in range(n + 1):
            v.append((x0 + (x1 - x0) * i / n, 0 if i in (0, n) or j in (0, m) else R.uniform(-.013, .013), z0 + (z1 - z0) * j / m))
    for j in range(m):
        for i in range(n):
            a = j * (n + 1) + i
            fs.append([a + n + 1, a + n + 2, a + 1, a])
            uv += [(v[q][0] / mat.span, -v[q][2] / mat.span) for q in fs[-1]]
    add(v, fs, uv, solid(mat), True)


def frame(S):
    with part('in_walls'):
        for ax, a, b, posts in (('x', 0, D - .02, (.16, 5.4, 10.8)), ('z', 0, W, (.2, 7.16, 9.34, 11.52, 13.85))):
            door = BACK and ax == 'z'
            for p, q in ((a, BX - .50), (BX + .50, b)) if door else ((a, b),):
                k.face(ax, F, p, q, 0, .40, STONE.tinted(1.05, .92, .76), (.44, .24), .04)
            log_wall(ax, F, a, b, .38, H - .05, fa.LOG.tinted(1.0, .74, .52), posts=posts, crossed=False, gaps=((BX - .50, BX + .50, 0, 2.12),) if door else ())
            if door:
                for u in (BX - .53, BX + .53):
                    beam((u, 0, F), (u, 2.12, F), .16, .24, M.beam, sag=0)
                beam((BX - .70, 2.16, F), (BX + .70, 2.16, F), .26, .17, M.beam, sag=0)
                flat([(BX - .5, .005, F + .1), (BX + .5, .005, F + .1), (BX + .5, .005, -.05), (BX - .5, .005, -.05)], M.dirt.tinted(.8, .7, .6))
            beam(*(((F, H, a), (F, H, b)) if ax == 'x' else ((a, H, F), (b, H, F))), .30, .24, M.beam)
        # the tack room's walls, as high as a man reaches
        for ax, at, a, b, gaps in (('x', XW, F, 5.46, ()), ('z', 5.72, F, XW, ((2.02, 2.98, 0, 2.06),))):
            log_wall(ax, at, a, b, 0, H - .06, fa.LOG.tinted(.96, .72, .52), gaps=gaps, crossed=False)
            core.SLABS.append([0, ax, at, a, b, .24, H, [list(q) for q in gaps]])
            put = k.spots(ax, at)
            beam(put(a, H, -.10), put(b, H, -.10), .36, .14, M.beam, sag=0)
        ring = [(XW - .26, 0, F), (XW - .26, 0, 5.46), (XW - .26, H - .06, 5.46), (XW - .26, H - .06, F)]
        flat(ring, M.beam.tinted(.45, .40, .36))
        beam((XW - .12, 0, 5.60), (XW - .12, H + .10, 5.60), .34, .34, M.beam, sag=0)
        k.doorway('z', 5.72, 2.02, 2.98, 2.06, 0, M.oak.tinted(.62, .5, .4))


def stalls(S):
    if BACK:
        with part('in_street_door'):                    # (the game opens it)
            B.door_leaf(BX - .47, .03, F - .10, .94, 2.06, B.OLD)
    with part('in_furniture'):
        for x in LINES[1:-1]:                         # (turned by a quarter: from the back wall to the aisle)
            swung(lambda: stall_side(F + .02, DEEP, 0), lambda a, h, b: (x - b, h, a))
        # the post at the open end, where the bar of the last stall rests
        lathe([(.095, 0), (.085, 1.28), (.105, 1.32), (.085, 1.40), (0, 1.43)], (13.58, 0, DEEP - .04), M.oak.tinted(.70, .54, .42), 9)
    with part('in_props'):
        q = M.cloth.tinted(.28, .36, .56)
        x = LINES[2]
        obox((x, 1.36, 2.3), (.20, .035, .86), q, rx=5), obox((x + .115, 1.10, 2.3), (.025, .52, .86), q, rx=5)
        for y in (1.24, .92):
            obox((x + .13, y, 2.3), (.02, .06, .86), M.cloth.tinted(1.0, .82, .45), rx=5)


def swung(make, how):
    """What make() draws, its points moved by how(x, h, z): a piece of the kit that knows one wall only stands at another one."""
    from setkit.core import PARTS
    import numpy as np
    was = {n: len(p.v) for n, p in PARTS.items()}
    make()
    for n, p in PARTS.items():
        for q in range(was.get(n, 0), len(p.v)):
            v = np.asarray(p.v[q], float)
            p.v[q] = np.stack(how(v[..., 0], v[..., 1], v[..., 2]), axis=-1)


def in_stalls(S):
    with part('in_furniture'):
        for i, (a, b) in enumerate(zip(LINES, LINES[1:])):
            if BACK and i == 0:
                continue
            x = (a + b) / 2
            litter(x, 2.2, 1.85, 2.9, n=24)
            rack_(x)
            bring('out_trough_feed', x + .55, 0, .62, 90, (.62, .78, .72), wear=M.oak.tinted(.86, .68, .52))
            S.piece('stall', (5 + 2 * i + (i > 3), 0), (2, 4), 'S')
            wood = M.oak.tinted(.85, .66, .50)
            if i != 2:
                beam((a + .08, .98, DEEP - .04), (b - .08, .98, DEEP - .04), .07, .09, wood, sag=.03)
            else:
                beam((a + .08, .98, DEEP - .04), (a + .75, .06, DEEP + 1.35), .07, .09, wood, sag=0)
            # its name board over the bar: a horseshoe, no letters
        S.piece('trough', (13, 4), (1, 1), 'W')
        bring('out_trough_water', 12.72, 0, 6.05, 0, .92, wear=M.oak.tinted(.82, .66, .52))


def rack_(x):
    """The barn's hay rack, turned to the back wall."""
    swung(lambda: hay_rack(-.66, .66, 0), lambda a, h, b: (x - .30 - b * .72, h, F + .04 + a))


def tack(S):
    """Saddles on their stands, harness on the wall, a chest, a bench to mend at."""
    leather = M.leather.tinted(.95, .66, .46)
    with part('in_furniture'):
        bring('home_saddle', 1.02, 0, .92, -12, .98, wear=leather), bring('home_saddle', 2.02, 0, .90, 8, .94, wear=M.leather.tinted(.60, .42, .32)), bring('home_saddle', 3.05, 0, .92, 18, .98, wear=M.leather.tinted(1.05, .82, .60))
        S.piece('saddle_rack', (1, 0), (3, 1), 'S')
        place('home_wardrobe', F + .40, 0, 2.55, 'E', scale=.88)
        S.piece('wardrobe', (0, 2), (1, 1), 'E')
        f.chest(S, (3, 3), 'W', off=(.14, -.10))
        place('home_workbench', F + .55, 0, 4.32, 'E', scale=.80)
        S.piece('table', (0, 4), (1, 1), 'E')
        f.stool(S, (1, 4), off=(.12, .05))
        place('home_key_board', 2.55, .30, F + .52, 'S', scale=.95)
        place('home_coat_hooks', F + .52, .25, 1.45, 'E', scale=.9)
    with part('in_props'):
        for z, t in ((2.0, .7), (2.36, 1.0)):                # reins and halters on pegs by the wall of the stalls (seen from its room only from above: they hang on the north wall)
            tube([(1.35 + z * .35, 2.05, F + .10), (1.30 + z * .35, 1.55, F + .16), (1.44 + z * .35, 1.32, F + .15), (1.52 + z * .35, 1.60, F + .16), (1.42 + z * .35, 2.05, F + .10)], .020, M.leather.tinted(t, t * .7, t * .5), 5)
        place('home_basket_grain', 3.55, 0, 2.20, 0), place('fine_bucket', 3.62, 0, 1.55, 40)
        c.rug(2.25, 2.55, 1.3, 1.5, tint=(.46, .40, .34), edge=(.30, .22, .15))
        c.candle(S, F + .60, .92, 4.0, 30), o.wall_lamp(S, 'x', F, 3.35, 1.72, 40), o.wall_lamp(S, 'z', F, 3.62, 1.72, 40)


def aisle(S):
    """The wing: hay and grain on the west wall, the stablemaster's desk by the gate, water and tools along the aisle."""
    with part('in_furniture'):
        for x, z, h, t in ((.86, 7.05, 0, 3), (.90, 8.15, 0, -4), (.88, 7.55, .58, 6)):
            bring('out_hay_bale', x, h, z, t, .92, wear=HAY)
        S.piece('hay', (0, 7), (1, 2), 'E')
        bring('out_hay_stack', 1.0, 0, 9.45, 60, (.86, .66, .86), wear=HAY)
        S.piece('hay', (0, 9), (2, 1), 'E')
        place('home_desk', 5.12, 0, 8.55, 'W', scale=.95)
        S.piece('table', (4, 8), (1, 1), 'W')
        f.chair(S, (3, 8), 'E', off=(.62, -.08))
        place('home_barrel_grain', 5.32, 0, 7.42, 0, scale=1.05), place('home_barrel_grain', 5.30, 0, 9.55, 60, scale=.95)
        S.piece('barrel', (5, 7), (1, 1), 'W'), S.piece('barrel', (5, 9), (1, 1), 'W')
        place('fine_barrow', 7.35, 0, 6.02, 4)
        S.piece('barrow', (6, 6), (2, 1), 'N')
        place('fine_sacks', 9.55, 0, 6.05, 180, scale=1.0)
        S.piece('sack', (9, 6), (1, 1), 'N')
        bring('sn_shelf_ropes', F + .52, 0, 6.28, 90, (.70, .92, 1.0), wear=M.oak.tinted(.85, .64, .48))
        S.piece('shelf', (0, 6), (1, 1), 'E')
        f.barrel(S, (10, 6), s=.95)
    with part('in_props'):
        hay_fork((5.05, 0, 5.98), (4.92, 1.66, 5.66)), place('fine_broom', 3.55, 0, 5.95, 0)
        bring('sn_horseshoes', 1.30, 0, 6.27, 0, 1.05)
        place('fine_bucket', 6.35, 0, 4.42, 30), place('fine_bucket', 11.35, 0, 4.45, 80), f.sack(S, at=(8.62, 6.25), s=.95, plan=False)
        bring('out_rope_bundle', 10.95, 0, 5.98, 20, .72)
        place('books', 5.12, .80, 8.32, 100)
        c.candle(S, 5.10, .80, 8.88, 26)
        # one lantern over the aisle, where the wing meets the stalls
        beam((DX + 1.9, 0, 5.72), (DX + 1.9, 0, 5.73), .01, .01, M.beam)
        c.lantern(S, 5.05, 1.72, 6.05, 290, 1.35, group='A', hang=.35)
        beam((4.62, 2.28, 5.78), (5.10, 2.28, 6.10), .07, .08, M.iron, sag=0)
        for x in (7.16, 11.52):
            o.wall_lamp(S, 'z', F + .1, x, 2.10, 32)
        o.wall_lamp(S, 'x', F + .06, 7.60, 1.90, 34), o.wall_lamp(S, 'x', F + .06, 10.1, 1.80, 30)
        for x, z, power in ((2.4, 2.6, 190), (7.2, 3.4, 135), (11.4, 3.4, 135), (3.0, 8.4, 165), (9.2, 5.6, 85)):
            lamp('B', (x, 2.3, z), power, CANDLE, .9, note=False)


def yard(S):
    """The paddock in the corner of the L: rails, trough, hay, the wagon beside the gate."""
    with part('base'):
        for i in range(12):
            rock((DX + (-.62, .62)[i % 2] + R.uniform(-.1, .1), -.10, D + .5 + i * .30), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.dirt.tinted(.9, .8, .7) if i % 3 else M.mortar.tinted(.8, .74, .66))
        flat([(QX + .1, -.07, 10.8), (13.8, -.07, 10.8), (13.8, -.07, ZB), (QX + .1, -.07, ZB)], M.mud.tinted(1.0, .86, .70))
        rail_fence([(QX + .30, 10.75), (8.3, 10.80), (10.2, 10.76), (12.1, 10.80), (13.8, 10.75)], -.08), rail_fence([(13.8, 10.75), (13.84, 9.0), (13.82, 7.32)], -.08)
        bring('out_trough_water', 8.2, -.06, 10.05, 90, .95, wear=M.oak.tinted(.8, .64, .5)), bring('out_hay_stack', 12.75, -.06, 8.05, 40, .95, wear=HAY), litter(12.2, 8.7, 2.0, 1.3, -.05, 22), litter(9.0, 8.6, 1.4, .9, -.05, 14)
        for x, z in ((W + .28, 1.0), (W + .30, 6.4), (.2, D + .30), (13.9, 11.0)):
            o.foliage(x, .12, z, .36, 40, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        c.logs_pile(W + .08, -.08, 2.55, 1.9, .85, .42, 'z', .085)
        # a mounting block and a post with rings
        stone_block(5.15, -.1, D + .35, 5.85, .22, D + .95, M.mortar.tinted(.9, .82, .72), (.7, .3), .02), stone_block(5.42, .2, D + .35, 5.85, .46, D + .95, M.mortar.tinted(.9, .82, .72), (.7, .3), .02)
    with part('front_wall'):
        f.barrel(S, at=(QX + .45, 7.5), plan=False, h=-.08)
        x = 7.15                                          # the sign: a horse's head in relief, on an arm at the corner of the wing
        z = 10.55
        beam((QX, 2.62, z), (QX + 1.15, 2.62, z), .06, .07, M.iron), beam((QX + .02, 2.10, z), (QX + .58, 2.58, z), .04, .05, M.iron)
        for i in range(3):
            obox((QX + .66, 2.32 - i * .235, z), (.84, .225, .06), M.oak.tinted(.62, .44, .30), grain='x')
        for u in (.36, .96):
            tube([(QX + u, 2.60, z), (QX + u, 2.42, z)], .01, M.iron, 3)
        shoe = [(QX + .66 + .19 * math.cos(t), 2.10 + .22 * math.sin(t), z + .045) for t in (math.radians(v) for v in range(-55, 236, 24))]
        tube(shoe, .038, M.iron.tinted(1.5, 1.4, 1.25), 5)
    S.sign([QX + .66, 2.1, z])


def make(plan, preview):
    S = Set('stables_yard', W, D, 1, seed=37, storey=H, height=9.0, types=['stables'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.info['logs'] = True                          # (walls of long logs: check_set.py allows their straight lines)
    S.focal = [5.0, 1.6, 6.2]
    S.view = [6.2, .8, 5.0]
    rows = ['##############'] + ['#...#........#'] * 4 + ['##.##........#', '#............#', '#....#########'.replace('#########', '#        ')] + ['#....#        '] * 2 + ['######        ']
    S.solid = [list(r) for r in rows]
    S.set_door(5, 0, (5, 1)) if BACK else S.set_door(3, 10, (3, 9))
    S.room('tack_room', (1, 1, 3, 4)), S.room_door((2, 5), (2, 4))
    S.room('office', (4, 7, 4, 9))
    S.room('stalls', 'auto', public=True)
    for step in (earth, frame, stalls, in_stalls, tack, aisle, B.front, yard, B.roofs):
        step(S)
    S.spill((BX, .6, .5) if BACK else (DX, .6, 10.6), 5.5)
    sun()
    return S


run(make)
