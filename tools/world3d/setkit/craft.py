"""Trade stations the kit draws itself (the owner, 30 December 2026: ovens in taverns, castles, manors and the terrace villa; a tanning rack and a cutting table for the tailor).

Every piece is drawn round the origin on height 0, its front to the south, and then turned and carried to its place: at_(draw, x, h, z, way, scale).
As pieces of the catalogue: tools/world3d/pieces/craft_in.py (tr_oven, tr_quern, tr_tanning_rack, tr_cutting_table).
The station_ functions put one into a set WITH its cells, its craft and the cell in front of it."""
import math
import numpy as np
from . import clutter as c, core as core_
from .build import beam, flat, lathe, obox, stones, tube, turned
from .core import M, PARTS, R, WARM, glow, lamp, part
from .models import FACING, place

OAK = M.oak.tinted(.86, .66, .50)


def _same_dice(fn):
    """A station added to a finished building leaves the chance of everything drawn after it as it was."""
    import functools

    @functools.wraps(fn)
    def same(*a, **k):
        was = R.getstate()
        R.seed(fn.__name__)
        out = fn(*a, **k)
        R.setstate(was)
        return out
    return same


def mark(S, craft, of, tag=None, use=None, floor=0, way=None):
    """A piece that stands there already (the last one with the tag `of`) becomes a working station: its craft, and the cell one works from."""
    e = next(e for e in reversed(S.floors[floor]['furniture']) if e['tag'] == of)
    (x, z), (w, d) = e['cell'], e['size']
    a, b = {'S': (0, 1), 'N': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[way or e['facing']]
    use = use or ((x + w // 2) if not a else x + w if a > 0 else x - 1, (z + d // 2) if not b else z + d if b > 0 else z - 1)
    e.update(tag=tag or of, role='workstation', craft=craft, use=list(use))


def at_(draw, x, h, z, way='S', scale=1.0):
    """What draw() makes round the origin, carried to (x, h, z), its front looking `way`."""
    was, told = {n: len(p.v) for n, p in PARTS.items()}, len(core_.THINGS)
    core_._last[0] = None                                   # (a thing of its own for set_fit.py)
    draw()
    T = turned(FACING.get(way, way)).T
    for n, p in PARTS.items():
        for q in range(was.get(n, 0), len(p.v)):
            p.v[q] = np.asarray(p.v[q], float) * scale @ T + np.array((x, h, z))
            if q in p.nor:
                p.nor[q] = np.asarray(p.nor[q], float) @ T
    core_._last[0] = None
    seen = [t for t in core_.THINGS[told:]]
    if seen:                                                 # what it is made of counts as one thing, where it stands now
        lo, hi = np.min([t[5] for t in seen], 0), np.max([t[6] for t in seen], 0)
        q = np.array([(a, b, d) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for d in (lo[2], hi[2])]) * scale @ T + np.array((x, h, z))
        told_ = seen[0]
        told_[1], told_[2], told_[5], told_[6] = 'station', getattr(draw, 'what', draw.__name__), q.min(0), q.max(0)
        core_.WHERE[told] = sum(core_.WHERE[told:], [])
        del core_.THINGS[told + 1:], core_.WHERE[told + 1:]
    return lambda a, b, d: tuple(np.array((a, b, d), float) * scale @ T + np.array((x, h, z)))


# ---- the bread oven: 1.72 wide, 1.36 deep, its dome 1.72 high -----------------------------------------------------------------
def oven(lit=True, flue=0.0, stone=None):
    """A brick oven: a stone foot with an arch for the wood, a slab, a limewashed dome black over its mouth. flue: how high its hood goes (0: none)."""
    stone = stone or M.fieldstone.tinted(1.18, 1.06, .94)
    wide, back, front, top = .86, -.66, .50, .74
    hole = lambda u, v: abs(u - wide) < .43 and v < .52 - .22 * (abs(u - wide) / .43) ** 2
    dark = M.beam.tinted(.20, .16, .14)
    stones((-wide, 0, front), (1, 0, 0), (0, 1, 0), 2 * wide, top, stone, (.30, .18), .045, hole=hole)
    stones((wide, 0, front), (0, 0, -1), (0, 1, 0), front - back, top, stone, (.30, .18), .045)
    stones((-wide, 0, back), (0, 0, 1), (0, 1, 0), front - back, top, stone, (.30, .18), .045)
    flat([(-.50, 0, front - .30), (.50, 0, front - .30), (.50, .56, front - .30), (-.50, .56, front - .30)], dark)
    flat([(-.50, .01, front), (.50, .01, front), (.50, .01, front - .32), (-.50, .01, front - .32)], M.mortar.tinted(.40, .34, .30))
    for i in range(4):                                                                        # the slab the loaves come out on
        a, b = -wide - .06 + (2 * wide + .12) * i / 4, -wide - .06 + (2 * wide + .12) * (i + 1) / 4
        beam((a + .005, top + .045, front - .06), (b - .005, top + .045, front - .06), .40, .10, stone.tinted(1.06, 1.05, 1.03), sag=0, chamfer=.025)
    flat([(-wide - .03, top + .085, front - .2), (wide + .03, top + .085, front - .2), (wide + .03, top + .085, back), (-wide - .03, top + .085, back)], stone.tinted(.86, .85, .84))
    h0, cz, rx, rz, ry, seg, rings = top + .08, -.12, .80, .54, .84, 16, 5
    v = [(math.cos(a) * math.cos(e) * rx * k, h0 + math.sin(e) * ry * k, cz + math.sin(a) * math.cos(e) * rz * k)
         for e in (i * math.pi / 2 / rings for i in range(rings + 1)) for a in (j * math.tau / seg for j in range(seg)) for k in (R.uniform(.985, 1.015),)]
    lime, fs, uv, mats = M.plaster.tinted(1.55, 1.40, 1.18), [], [], []
    for i in range(rings):
        for j in range(seg):
            q = [i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j][::-1]
            mid = sum(np.array(v[t]) for t in q) / 4
            black = max(0, 1 - math.hypot(mid[0] / .50, (mid[1] - h0 - .68) / .36)) if mid[2] > cz else 0
            g = round((1 - .74 * black) * 10) / 10
            fs.append(q), mats.append(core_.solid(lime.tinted(g, .96 * g, .90 * g)))
            uv += [(math.atan2(v[t][2] - cz, v[t][0]) * .3, v[t][1] / 3) for t in q]
    core_.add(v, fs, uv, mats, True)
    m0, w, sp, base = .30, .62, top + .30, top + .09                                          # its mouth: bricks on two jambs
    brick = lambda: M.adobe.tinted(*[a * R.uniform(.74, 1.06) for a in (.92, .62, .48)])
    for i in range(9):
        a = math.pi * (i + .5) / 9
        p = lambda r_: (-math.cos(a) * r_, sp + math.sin(a) * r_, m0 + .05)
        beam(p(w / 2), p(w / 2 + .15), .30, math.pi * (w / 2 + .07) / 9 - .010, brick(), sag=0, up=(math.sin(a), math.cos(a), 0))
    for s in (-1, 1):
        for i in range(2):
            obox((s * (w / 2 + .075), base + .055 + i * .11, m0 + .05), (.15, .10, .30), brick())
    mouth = [(w / 2, base, m0 - .06)] + [(math.cos(a) * w / 2 * 1.04, sp + math.sin(a) * w / 2 * 1.04, m0 - .06) for a in (math.pi * i / 8 for i in range(9))] + [(-w / 2, base, m0 - .06)]
    flat(mouth, glow('A', level=.35, shown=(.23, .075, .022)) if lit else dark)
    if flue:
        a = [(-.42, 1.44, -.02), (.42, 1.44, -.02), (.28, flue, -.22), (-.28, flue, -.22)]
        flat(a, lime.tinted(.82, .80, .76))
        beam((-.47, 1.50, .0), (.47, 1.50, .0), .16, .10, OAK.tinted(.78, .74, .70), sag=0)
        for s in (1, -1):
            b = [(s * .42, 1.44, -.02), (s * .42, 1.44, back), (s * .28, flue, back), (s * .28, flue, -.22)]
            flat(b[::s], lime.tinted(.78, .75, .70))


def oven_props(lit=True):
    """Its wood, the loaves on the slab, the baker's peel."""
    c.logs_pile(-.38, .02, .30, .76, .36, .24, 'x', .075)
    if lit:
        for i in range(5):
            core_.R.random()
            obox((R.uniform(-.2, .2), .86, .30 + R.uniform(-.03, .05)), (.10, .06, .07), glow('A', level=.22, shown=(.20, .075, .03)), R.uniform(0, 90))
    beam((.90, .02, .52), (.93, 1.72, -.30), .032, .032, OAK.tinted(1.25, 1.2, 1.1), sag=0)
    obox((.935, 1.88, -.38), (.22, .36, .025), OAK.tinted(1.3, 1.22, 1.1), rx=-26)


@_same_dice
def station_oven(S, x, z, way='S', h=0.0, floor=0, scale=1.0, flue=0.0, cell=None, size=None, use=None, stone=None, power=1.0, group='A'):
    """The oven with its cells, its fire and its light."""
    with part('in_furniture'):
        draw = lambda: oven(True, (flue - h) / scale if flue else 0.0, stone)
        draw.what = 'oven'
        go = at_(draw, x, h, z, way, scale)
    with part('in_props'):
        many = len(core_.THINGS)
        at_(oven_props, x, h, z, way, scale)
        del core_.THINGS[many:], core_.WHERE[many:]                # (its peel and loaves are the oven's own)
        for a, b, t in ((-.62, .44, 20), (-.40, .52, 80), (.60, .42, 130)):
            p = go(a, .83, b)
            place('bread', p[0], p[1], p[2], t, scale=1.1)
    way_ = np.array(go(0, 0, 1)) - np.array(go(0, 0, 0))
    way_ = tuple(way_ / np.linalg.norm(way_))
    lamp(group, go(0, 1.06, .62), 20 * power, WARM, .10, always=True)
    lamp(group, go(0, 1.10, .66), 150 * power, WARM, .5, 'AREA', to=(way_[0], .10, way_[2]), note=False)
    lamp(group, go(0, 1.5, 1.7), 70 * power, WARM, .6, note=False)
    S.fx('embers', go(0, .98, .34))
    _cells(S, 'oven', x, z, (1.72 * scale, 1.36 * scale), way, floor, cell, size, use, 'baking')
    return go


# ---- the hand mill --------------------------------------------------------------------------------------------------------------
def quern():
    """Two millstones on a low oak stand, a peg to turn them, flour in the tray."""
    stone = M.rough_stone.tinted(1.25, 1.18, 1.06)
    for sx in (-1, 1):
        for sz in (-1, 1):
            beam((sx * .25, 0, sz * .23), (sx * .22, .50, sz * .20), .075, .075, OAK, sag=0)
        beam((sx * .235, .18, -.22), (sx * .235, .18, .22), .05, .06, OAK.tinted(.85, .85, .85), sag=0)
    for i in range(4):
        beam((-.33, .52, -.225 + i * .15), (.33, .52, -.225 + i * .15), .142, .05, OAK.tinted(*[R.uniform(.88, 1.08)] * 3), sag=0)
    for a, b in (((-.33, .57, -.30), (.33, .57, -.30)), ((-.33, .57, .30), (.33, .57, .30)), ((-.33, .57, -.30), (-.33, .57, .30)), ((.33, .57, -.30), (.33, .57, .30))):
        beam(a, b, .03, .09, OAK.tinted(.9, .9, .9), sag=0)
    lathe([(.29, .55), (.285, .575), (.0, .580)], (0, 0, 0), M.plaster.tinted(2.1, 2.0, 1.8), 14, cap=False)
    lathe([(.235, .56), (.245, .60), (.24, .68), (.0, .69)], (0, 0, 0), stone.tinted(.88, .88, .88), 14, cap=False)
    lathe([(.232, .70), (.240, .74), (.225, .82), (.06, .84), (.05, .79), (.0, .79)], (0, 0, 0), stone, 14, cap=False)
    beam((.16, .80, .06), (.17, 1.02, .065), .035, .035, OAK.tinted(1.1, 1.05, 1.0), sag=0)


@_same_dice
def station_quern(S, x, z, way='S', h=0.0, floor=0, scale=1.0, cell=None, use=None):
    with part('in_furniture'):
        at_(quern, x, h, z, way, scale)
    _cells(S, 'quern', x, z, (.7 * scale, .66 * scale), way, floor, cell, None, use, 'baking')


# ---- the tanner's rack ----------------------------------------------------------------------------------------------------------
HIDE = [(-.10, 1.52), (-.17, 1.38), (-.46, 1.44), (-.52, 1.30), (-.36, 1.12), (-.33, .86), (-.37, .62), (-.53, .44), (-.44, .32), (-.20, .42), (-.07, .30), (.02, .20), (.08, .31), (.20, .41), (.45, .33), (.52, .46), (.36, .63), (.34, .88), (.37, 1.13), (.53, 1.28), (.45, 1.43), (.17, 1.39), (.09, 1.53)]


def tanning_rack():
    """A hide laced into a frame of poles, leaning back on two props; a tub of bark and a scraping knife."""
    pole, lean = M.bark.tinted(1.05, .92, .80), lambda y: -.10 - .16 * y
    P_ = lambda u, y, d=0.0: (u, y, lean(y) + d + .30)
    for s in (-1, 1):
        beam(P_(s * .68, 0), P_(s * .66, 1.78), .085, .085, pole, sag=0)
        beam((s * .60, 0, -.42), P_(s * .60, 1.42, -.05), .065, .065, pole.tinted(.88, .88, .88), sag=0)
    for y in (.14, 1.66):
        beam(P_(-.76, y, .03), P_(.76, y, .03), .075, .075, pole.tinted(1.08, 1.05, 1.0), sag=0)
    for s in (-1, 1):
        for y in (.14, 1.66):                                                                  # its corners are lashed
            tube([P_(s * .67 + a, y + b, .055) for a, b in ((-.06, -.06), (.06, .06))], .016, M.rope, 4), tube([P_(s * .67 + a, y + b, .06) for a, b in ((.06, -.06), (-.06, .06))], .016, M.rope, 4)
    n, mid, hide = len(HIDE), (0, .88), M.leather.tinted(1.45, 1.06, .74)
    bulge = lambda u, y: .05 * max(0, 1 - (u / .5) ** 2) * max(0, 1 - ((y - .88) / .7) ** 2)
    ring = [[(u * k, mid[1] + (y - mid[1]) * k) for u, y in HIDE] for k in (1.0, .72, .38)]
    v = [P_(u, y, .035 + bulge(u, y) + R.uniform(-.004, .004)) for q in ring for u, y in q] + [P_(0, .88, .035 + bulge(0, .88))]
    fs, uv, mats = [], [], []
    for i in range(2):
        for j in range(n):
            t = (j + 1) % n
            fs.append([i * n + j, (i + 1) * n + j, (i + 1) * n + t, i * n + t])
            mats.append(core_.solid(hide.tinted(*((.72, .66, .60) if i == 0 else (.92, .90, .88)))))
    for j in range(n):
        fs.append([2 * n + j, 3 * n, 2 * n + (j + 1) % n]), mats.append(core_.solid(hide))
    for q in fs:
        uv += [(v[t][0], v[t][1]) for t in q]
    core_.add(v, fs, uv, mats, True)
    core_.add([(a, b, d - .012) for a, b, d in v], [q[::-1] for q in fs], [(v[t][0], v[t][1]) for q in fs for t in q[::-1]], [core_.solid(hide.tinted(.7, .66, .62))] * len(fs), True)
    for u, y in HIDE[::2]:                                                                     # and the hide is laced to them
        a, b = u * 1.0, y
        e = (math.copysign(.66, u), y + .05 * (1 if y > .9 else -1)) if abs(u) > .3 else (u * 1.6, 1.64 if y > .9 else .16)
        tube([P_(a, b, .04), P_(*e, .05)], .010, M.rope, 4)
    lathe([(.17, 0), (.19, .13), (.205, .27), (.185, .27), (.17, .20), (.0, .20)], (.45, 0, .42), OAK.tinted(.85, .8, .76), 10, cap=False)
    lathe([(.198, .08), (.203, .11)], (.45, 0, .42), M.iron, 10, cap=False)
    for i in range(7):
        obox((.45 + R.uniform(-.09, .09), .23 + .012 * i, .42 + R.uniform(-.09, .09)), (.16, .02, .05), M.bark.tinted(1.2, .82, .6), R.uniform(0, 180), rz=R.uniform(-18, 18))


@_same_dice
def station_tanning(S, x, z, way='S', h=0.0, floor=0, scale=1.0, cell=None, size=None, use=None):
    with part('in_furniture'):
        at_(tanning_rack, x, h, z, way, scale)
    _cells(S, 'tanning_rack', x, z, (1.5 * scale, .95 * scale), way, floor, cell, size, use, 'tailoring')


# ---- the tailor's table ---------------------------------------------------------------------------------------------------------
def shears(x, h, z, turn=0):
    T = turned(turn).T
    p = lambda a, b, y=0.0: tuple(np.array((a, y, b)) @ T + np.array((x, h, z)))
    for s in (-1, 1):
        beam(p(s * .010, -.02, .012 + .008 * s), p(s * -.045, .24, .012 + .008 * s), .032, .009, M.iron.tinted(2.1, 2.05, 2.0), sag=0)
        beam(p(s * -.010, .0, .012), p(s * .035, -.09, .012), .020, .012, M.iron.tinted(.9, .85, .8), sag=0)
        tube([p(s * .055 + .034 * math.cos(a), -.125 + .045 * math.sin(a), .012) for a in (math.tau * i / 8 for i in range(9))], .009, M.iron.tinted(.9, .85, .8), 4)


def cutting_table(cloth=(.24, .40, .66), pattern=(.80, .28, .24)):
    """A broad table for cutting out: a length of cloth unrolled over it with the pattern chalked on, shears, chalk, pins, thread, bolts below."""
    for i in range(4):
        beam((-.92, .84, -.315 + i * .21), (.92, .84, -.315 + i * .21), .204, .055, OAK.tinted(*[R.uniform(.90, 1.08)] * 3), sag=.003)
    for sx in (-1, 1):
        for sz in (-1, 1):
            beam((sx * .80, 0, sz * .34), (sx * .80, .82, sz * .34), .09, .09, OAK.tinted(.82, .82, .82), sag=0)
        beam((sx * .80, .20, -.34), (sx * .80, .20, .34), .05, .07, OAK.tinted(.8, .8, .8), sag=0)
    for z in (-.30, -.10, .10, .30):
        beam((-.80, .25, z), (.80, .25, z), .19, .035, OAK.tinted(*[R.uniform(.78, .92)] * 3), sag=0)
    beam((-.80, .75, .36), (.80, .75, .36), .03, .10, OAK.tinted(.85, .85, .85), sag=0)
    wool = M.cloth.tinted(*cloth)
    xs, zs = np.linspace(-.58, .74, 9), np.linspace(-.36, .36, 4)                              # the cloth, with soft folds, hanging over the front
    lift = lambda x, z: .892 + .010 * math.sin(x * 9 + z * 3) + .006 * math.sin(z * 14)
    v = [(x, lift(x, z), z) for z in zs for x in xs] + [(x + .01 * math.sin(i * 2), .60 + .03 * math.sin(i * 1.7), .455 + .018 * math.sin(i * 2.4)) for i, x in enumerate(xs)] + [(x, .884, .440) for x in xs]
    row, fs = len(xs), []
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 5), (5, 4)):
        for i in range(row - 1):
            fs.append([a * row + i, b * row + i, b * row + i + 1, a * row + i + 1])
    uv = [(v[t][0], v[t][2] if v[t][2] < .4 else .5 + .87 - v[t][1]) for q in fs for t in q]
    core_.add(v, fs, uv, core_.solid(wool), True)
    core_.add([(a, b - .004, d) for a, b, d in v], [q[::-1] for q in fs], [(v[t][0], v[t][2]) for q in fs for t in q[::-1]], core_.solid(wool.tinted(.7, .7, .7)), True)
    lathe([(.0, -.40), (.075, -.40), (.085, -.38), (.085, .38), (.075, .40), (.0, .40)], (-.66, .955, 0), wool.tinted(1.08, 1.08, 1.08), 10, rx=90)     # the rest of the bolt
    chalk = M.plaster.tinted(2.4, 2.35, 2.2)
    shape = [(-.30, -.25), (.02, -.27), (.10, -.12), (.34, -.10), (.36, .10), (.12, .12), (.06, .26), (-.26, .25), (-.34, .02)]
    for (a, b), (a1, b1) in zip(shape, shape[1:] + shape[:1]):
        beam((a, .910, b), (a1, .910, b1), .012, .008, chalk, sag=0)
    paper = [(.38, -.30), (.70, -.27), (.68, .02), (.55, .06), (.40, .0)]
    flat([(a, .914, b) for a, b in paper[::-1]], M.canvas.tinted(1.55, 1.42, 1.15))
    shears(.52, .915, .20, 58), obox((.18, .920, -.31), (.07, .022, .03), chalk, 25)
    for i, col in enumerate(((.80, .20, .18), (.88, .70, .22), (.26, .50, .32))):              # reels of thread
        lathe([(.034, 0), (.034, .012), (.020, .014), (.026, .035), (.020, .058), (.034, .060), (.034, .072)], (.80, .868, -.26 + i * .10), M.cloth.tinted(*col), 6)
    lathe([(.030, 0), (.055, .02), (.050, .05), (.0, .068)], (.82, .868, .12), M.cloth.tinted(*pattern), 9, cap=False)                                # a cushion of pins
    for i in range(5):
        a = i * 1.3
        tube([(.82 + .02 * math.cos(a), .915, .12 + .02 * math.sin(a)), (.82 + .035 * math.cos(a), .965, .12 + .035 * math.sin(a))], .004, M.iron.tinted(2, 2, 2), 3)
    tape = [(-.42 + i * .085, .914 + (.004 if i % 2 else 0), .30 + .035 * math.sin(i * 1.4)) for i in range(9)]
    for a, b in zip(tape, tape[1:]):
        beam(a, b, .022, .004, M.canvas.tinted(1.5, 1.25, .70), sag=0)
    for i, col in enumerate((pattern, (.86, .74, .42), (.36, .52, .38), (.58, .34, .52))):     # bolts on the shelf below
        lathe([(.0, -.34), (.07, -.34), (.078, -.32), (.078, .32), (.07, .34), (.0, .34)], (-.52 + i * .22, .35, R.uniform(-.03, .03)), M.cloth.tinted(*col), 6, rx=90)


@_same_dice
def station_cutting(S, x, z, way='S', h=0.0, floor=0, scale=1.0, cell=None, size=None, use=None, **k):
    with part('in_furniture'):
        draw = lambda: cutting_table(**k)
        draw.what = 'cutting_table'
        at_(draw, x, h, z, way, scale)
    _cells(S, 'cutting_table', x, z, (1.84 * scale, .86 * scale), way, floor, cell, size, use, 'tailoring')


# ---- the cells ------------------------------------------------------------------------------------------------------------------
def _cells(S, tag, x, z, wd, way, floor, cell, size, use, craft):
    w, d = wd if way in 'NS' else wd[::-1]
    span = lambda m, s: (int(np.floor(m - s / 2 + .34)), int(np.floor(m + s / 2 - .34))) if s > .9 else (int(np.floor(m)),) * 2
    (x0, x1), (z0, z1) = span(x, w), span(z, d)
    if cell:
        (x0, z0), (a, b) = cell, size or (1, 1)
        x1, z1 = x0 + a - 1, z0 + b - 1
    a, b = {'S': (0, 1), 'N': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[way]
    use = use or ((x0 + x1) // 2 if not a else x1 + 1 if a > 0 else x0 - 1, (z0 + z1) // 2 if not b else z1 + 1 if b > 0 else z0 - 1)
    S.piece(tag, (x0, z0), (x1 - x0 + 1, z1 - z0 + 1), way, 'workstation', use, None, craft, floor, (x, z))


@_same_dice
def seat(S, cell, way, h=0.0, floor=0, off=(0, 0)):
    """The chair in front of a loom or a spinning wheel (the owner, 30 December: every one of them, for the hero or the townsfolk to sit on). way: where it looks."""
    from .furniture import chair
    chair(S, cell, way, h, floor, off)
