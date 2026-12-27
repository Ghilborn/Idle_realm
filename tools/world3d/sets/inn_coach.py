"""The coaching inn: a tall gabled house of stone and timber, a carriage arch beside it, the wagon in the yard behind the arch.

One bright place: the fire between two high settles, at the north end of the runner that comes in from the street door.
Told from the tavern: gable to the street, two storeys, brown shingles, a gallery over a yard; inside a stone floor, green
panelling, two guest rooms with beds, the desk with its keys, trunks and cloaks.
Front plan, 18 x 13, the street is below. x 0-12 is the house, x 13-17 the yard with the arch at its street end (nobody walks there).

      0 1 2 3 4 5 6 7 8 9 0 1 2 | 3 4 5 6 7
  0   B B . # H H # b k v K o # | . . . . .     B bed  c chair  H hearth  b bar (its return runs to the wall)  k shelf  v cook's stove
  1   . . c s H H . b . . / o # | h . . . .     s high settle     K o the store: casks, crates, sacks     / its door
  2   . . . s . . a b . . o o # | h . W W .     a armchair     W the wagon     h hay
  3   t . / . l l T b . . w w # | . . W W .     t trunk of the guest   / doors of the guest rooms   l low table  T luggage  w worktop
  4   B B c . e e . b . . . . # | . . W W .     e settle, open at its back
  5   B B . . . . r b b b b / # | . . W W .     / the swinging door in the bar     r the runner from the door to the fire
  6   . . / . . . r o o o o . # | . . . . L     o stools   L street lamp
  7   t . . T . . r . . c . . # | . . . . g     g the horses' trough
  8   k . d . . . r . c R c . # | . . . . g     d the desk, k keys and shelf behind it   R round tables
  9   k . d . c . r . . c . . # | A . . . A     A piers of the arch, open to the street and to the east
 10   B B . c R c r . . . . B B | . . . . T     B booths tight into both front corners
 11   B B . . c . r c t c . B B | . . . . T     t small table
 12   B B # # # # D # # # # B B | A . . . A     D street door
Back plan (the street is north): the door stands where the first guest room was, the desk beside it, the guest rooms one place further south.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from setkit import *  # noqa: E402,F403
from setkit import core, models as owners  # noqa: E402
f, c, o = furniture, clutter, outside

BACK = any(a == '--plan=back' for a in sys.argv)
W, D, H = 18, 13, 3.2          # H: the ground floor's walls
F = .30                        # the drawn wall is 0.3 thick: its inner face
E = 13                         # the house ends here, the yard begins
HX = 5.0                       # the hearth's middle
ROOMS = ((4, 6), (8, 10)) if BACK else ((0, 3), (4, 6))      # each guest room: its first row, the row of its door
DESK = 2.0 if BACK else 8.0    # where the reception begins
# the roof: one ridge from north to south, its gable to the street, the tip hipped back
RX, RH, RK = 6.5, 10.30, .75   # the ridge's x and height, how steep
JZ = D + .42                   # the upper storey's face stands out over the street
PLATE = 5.42                   # top of the upper storey's walls
TIP = 8.55                     # where the gable's tip is cut
WZ, WR = 11.2, 7.75            # the ridge over the arch
OAK, DARK = M.oak, M.beam
GREEN = (.24, .50, .43)        # painted panelling
SAGE = M.plaster.tinted(.46, .80, .84)
PAINT = M.mortar.tinted(.30, .52, .45)   # doors, frames and shutters
ROOM_WALLS = (M.plaster.tinted(.44, .70, 1.2), M.plaster.tinted(1.0, .66, .52))
roof = lambda x: RH - RK * abs(x - RX)
few = lambda a, b, n=3: a + (b - a) * R.randrange(n) / (n - 1)   # one of a few shades: a part may hold 256 materials at most




def _pick(self):
    """The kit's shades of a surface, every second one: a part may hold 256 materials at most and this set has many tints."""
    k = R.randrange(4) * 2 + R.randrange(1, 2)
    q = random.Random(k * 7 + 3)
    lum, hue = 1 + (k - 3.5) / 3.5 * .08, q.uniform(-.02, .02)
    t = tuple(min(v * lum * (1 + d), 1.0) if max(self.tint) <= 1 else v * lum * (1 + d) for v, d in zip(self.tint, (hue, 0, -hue)))
    return core.material('%s%s.%d' % (self.name, self.key, k), self.layer, t, rough=core.ROUGH.get(self.name, .8))


core.Surface.pick = _pick


# ---- words of this set ---------------------------------------------------------------------------------------------------
def lighter(i, share):
    """The owner's model with fewer triangles, for things that stand far from the eye."""
    if share >= 1:
        return
    key, v, fs, uv, layer, array = owners._load(i)
    me = bpy.data.meshes.new('lighter')
    me.from_pydata(v.tolist(), [], fs)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    ob = bpy.data.objects.new('lighter', me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = share
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vv = np.array([tuple(q.co) for q in e.vertices])
    owners._have[i] = (key, vv, [list(p.vertices) for p in e.polygons], [tuple(q.uv) for q in e.uv_layers[0].data], layer, array)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)


def put(ax, at):
    """(along, h, out of the wall) -> game axes, for a wall that looks south ('z') or east ('x')."""
    return (lambda u, y, d=0: (u, y, at + d)) if ax == 'z' else (lambda u, y, d=0: (at + d, y, u))


UNEVEN = lambda u, v: (.60, .72, .82, .91, 1.0)[int(u * 7919 + v * 104729) % 5]   # no two stones alike (asked once for each colour, so no dice)


def coursed(ax, at, a, b, h0, h1, mat, gaps=(), size=(.64, .31), depth=.038):
    """A wall of real stones in level courses that end at its openings. gaps: (from, to, low, high) or a function of the height that
    answers (from, to) or None."""
    k = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    right = (1, 0, 0) if ax == 'z' else (0, 0, -1)
    n = max(1, round((h1 - h0) / size[1]))
    cuts = sorted(R.uniform(-.16, .16) for _ in range(n - 1))
    hs = [h0] + [h0 + (h1 - h0) * (i + 1 + .5 * R.uniform(-.5, .5)) / n for i in range(n - 1)] + [h1]
    runs = []                                  # the mortar behind them: one sheet as long as the courses keep their ends
    for lo, hi in zip(hs, hs[1:]):
        mid, free = (lo + hi) / 2, [(a, b)]
        for g in gaps:
            q = g(mid) if callable(g) else (g[0], g[1]) if g[2] < mid < g[3] else None
            if q:
                free = [s for p, e in free for s in ((p, min(e, q[0])), (max(p, q[1]), e)) if s[1] - s[0] > .06]
        for p, e in free:
            start = (p, lo, at) if ax == 'z' else (at, lo, e)
            stones(start, right, (0, 1, 0), e - p, hi - lo, mat, (size[0], (hi - lo) * 4), depth, .026, back=False, skew=.05, tone=UNEVEN)
            same = next((r for r in runs if r[3] == lo and abs(r[0] - p) + abs(r[1] - e) < .001), None)
            if same:
                same[3] = hi
            else:
                runs.append([p, e, lo, hi])
    for p, e, lo, hi in runs:
        P_ = put(ax, at)
        q = [P_(p, lo), P_(e, lo), P_(e, hi), P_(p, hi)]
        flat(q if ax == 'z' else q[::-1], M.mortar.tinted(.40, .36, .33))


def arch(ax, at, mid, half, spring, rise, mat, wide=.36, n=15, depth=.09, foot=None):
    """The ring of wedge stones round an opening, a bigger one at its crown; below the spring it runs down as jamb stones."""
    P_ = put(ax, at)
    ring = [(mid - half * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    def stone(q, d):
        k = few(.84, 1.10)
        m = solid(mat.tinted(*[v * k for v in mat.tint]))
        cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
        inner = [(x + (cx - x) * .20, y + (cy - y) * .20) for x, y in q]
        pts = [P_(x + (cx - x) * .03, y + (cy - y) * .03, .004) for x, y in q] + [P_(x, y, d * R.uniform(.9, 1.1)) for x, y in inner]
        fs = [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
        if ax != 'z':
            fs = [g[::-1] for g in fs]
        t = [(x / 2 + cx, y / 2) for x, y in q + inner]
        add(pts, fs, [t[i] for g in fs for i in g], m, True)
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        key = i == n // 2
        w = wide * (1.30 if key else R.uniform(.92, 1.08))
        out = lambda x, y: (lambda dx, dy: (x + dx / math.hypot(dx, dy) * w, y + dy / math.hypot(dx, dy) * w))((x - mid) / half ** 2, max((y - spring), .0) / rise ** 2 + 1e-6)
        stone([(x0, y0), (x1, y1), out(x1, y1), out(x0, y0)], depth * (1.7 if key else 1))
    if foot is not None:
        k = max(2, round((spring - foot) / .30))
        for s in (-1, 1):
            for i in range(k):
                y0, y1 = foot + (spring - foot) * i / k, foot + (spring - foot) * (i + 1) / k
                a, b = mid + s * half, mid + s * (half + wide * (1.15 if i % 2 else .85))
                stone([(min(a, b), y0), (max(a, b), y0), (max(a, b), y1), (min(a, b), y1)], depth)


def solid(mat):
    return mat.pick()


def panelling(ax, at, a, b, high=1.12, tint=GREEN, h0=0.0):
    """Painted boards up to the elbow, with a rail."""
    P_ = put(ax, at)
    n = max(1, round((b - a) / .24))
    for i in range(n):
        u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        k = few(.84, 1.08)
        m = M.mortar.tinted(*[v * k for v in tint])
        q, r0, r1 = [P_(u0 + .008, h0 + .08, .035), P_(u1 - .008, h0 + .08, .035), P_(u1 - .008, h0 + high, .035), P_(u0 + .008, h0 + high, .035)], R.random(), R.random()
        t = [(r0, r1), (r0, r1 + .14), (r0 + high / 1.6, r1 + .14), (r0 + high / 1.6, r1)]  # the grain runs up
        add(q if ax == 'z' else q[::-1], [[0, 1, 2, 3]], t if ax == 'z' else t[::-1], solid(m))
    q = [P_(a, h0, .015), P_(b, h0, .015), P_(b, h0 + high, .015), P_(a, h0 + high, .015)]
    flat(q if ax == 'z' else q[::-1], M.beam.tinted(.3, .3, .28))
    for y, w in ((.10, .20), (high, .09)):
        beam(P_(a, h0 + y, .05), P_(b, h0 + y, .05), .08, w, M.mortar.tinted(*[v * .72 for v in tint]), sag=.002, segs=1)


def leaf(x, z, w, turn, high=1.98, mat=None):
    """A boarded door that stands open: hinge at (x, z), its boards run the way `turn` says (0 = east, 180 = west)."""
    a = math.radians(turn)
    pale, rail = mat or OAK.tinted(.88, .68, .50), OAK.tinted(.50, .38, .29)
    p = lambda u, y, v=0: (x + u * math.cos(a) + v * math.sin(a), y, z - u * math.sin(a) + v * math.cos(a))
    s = 1 if math.cos(a) >= 0 else -1  # rails on the side one sees
    for i in range(4):
        u = w * (i + .5) / 4
        beam(p(u, .04), p(u, high), w / 4 - .010, .05, pale, sag=0, up=(math.sin(a), 0, math.cos(a)))
    for y in (.35, high - .30):
        beam(p(.04, y, .045 * s), p(w - .04, y, .045 * s), .04, .12, rail, sag=0)
        beam(p(0, y, .068 * s), p(w * .5, y, .068 * s), .015, .05, M.iron, sag=0)


def settle(S, cell, facing, at, cushion, turn=0, back=1.56):
    """A settle as inns have them by the fire: a chest to sit on and a boarded back as high as a man, with wings against the draught."""
    x, z = at
    p = f._turned(x, 0, z, f.FACING[facing] + turn)
    L, dp = 1.72, .58
    wood, dark = OAK.tinted(.66, .47, .34), OAK.tinted(.44, .32, .24)
    for i in range(3):
        v = -.16 + i * .20
        beam(p(-L / 2, .44, v), p(L / 2, .44, v), .19, .055, wood, sag=.004)
    for v0, d in ((dp / 2 - .05, .04),):                                         # the chest under the seat, panelled
        beam(p(-L / 2 + .04, .22, v0), p(L / 2 - .04, .22, v0), d, .38, dark, sag=0)
        for u in (-L / 2 + .06, -.27, .27, L / 2 - .06):
            beam(p(u, .02, v0 + .03), p(u, .42, v0 + .03), .10, .035, wood, sag=0, up=(p(0, 0, 1)[0] - x, 0, p(0, 0, 1)[2] - z))
    n = 7
    for i in range(n):                                                           # the back
        u = -L / 2 + L * (i + .5) / n
        top = back + .07 * math.sin(math.pi * (i + .5) / n)
        beam(p(u, .02, -dp / 2 + .03), p(u, top, -dp / 2 - .05), L / n - .010, .045, wood if i % 3 else wood.tinted(.60, .43, .31), sag=0, up=(p(0, 0, 1)[0] - x, 0, p(0, 0, 1)[2] - z))
    for y in (.30, back - .28):
        beam(p(-L / 2, y, -dp / 2 - .045), p(L / 2, y, -dp / 2 - .045), .035, .09, dark, sag=0)
    beam(p(-L / 2 - .04, back + .06, -dp / 2 - .05), p(L / 2 + .04, back + .06, -dp / 2 - .05), .13, .09, dark, sag=-.03, segs=4)
    for u in (-L / 2 - .01, L / 2 + .01):                                         # the wings: narrow above, wide at the arm
        for q in ((.02, min(.92, back - .22), -dp / 2, .54), (min(.92, back - .22), back - .04, -dp / 2, .27)):
            m = (q[0] + q[1]) / 2
            beam(p(u, m, q[2]), p(u, m, q[2] + q[3]), .05, q[1] - q[0], wood, sag=0)
        beam(p(u, .72, -dp / 2 + .05), p(u, .72, dp / 2 + .04), .10, .05, dark, sag=0)
    for u, t in ((-.42, cushion), (.40, tuple(v * .82 for v in cushion))):
        q = p(u, .50, .0)
        obox(q, (.66, .09, .44), M.cloth.tinted(*t), f.FACING[facing] + turn + R.uniform(-3, 3))
    q = p(.52, .70, -.13)
    obox(q, (.36, .30, .10), M.leather.tinted(.34, .52, .40), f.FACING[facing] + turn + 6, rx=-14)
    S.piece('bench', cell, (1, 2), facing, 'seat', at=at)


def trunk(x, h, z, L=.74, dp=.44, hi=.40, turn=0, tint=(.52, .36, .25), straps=2, brass=True):
    """A traveller's trunk with straps and corners."""
    T = lambda u, y, v: tuple(np.array((x, h, z)) + turned(turn) @ np.array((u, y, v)))
    obox(T(0, hi * .40, 0), (L, hi * .80, dp), M.leather.tinted(*tint), turn, grain='x')
    obox(T(0, hi * .90, 0), (L + .02, hi * .20, dp + .02), M.leather.tinted(*[v * 1.12 for v in tint]), turn, grain='x', taper=.94)
    for i in range(straps):
        u = L * ((i + .5) / straps - .5)
        obox(T(u, hi * .505, 0), (.055, hi * 1.03, dp + .045), M.leather.tinted(.30, .20, .14), turn, grain='h')
        obox(T(u, hi * .66, dp / 2 + .03), (.075, .06, .02), M.brass, turn)
    if brass:
        for s in (-1, 1):
            obox(T(s * L / 2, .05, dp / 2), (.09, .09, .05), M.brass.tinted(.8, .7, .5), turn)
            obox(T(s * L / 2, hi * .95, dp / 2), (.09, .08, .05), M.brass.tinted(.8, .7, .5), turn)


def luggage(x, z, turn=0, kind=0):
    """What a coach sets down: trunks on each other, a hat box, a rolled blanket, a carpet bag."""
    trunk(x, 0, z, .88, .50, .46, turn, (.50, .33, .22) if kind == 0 else (.34, .42, .34))
    trunk(x + .04, .465, z - .02, .66, .40, .30, turn + 9, (.60, .22, .16) if kind == 0 else (.62, .46, .28), 2)
    T = lambda u, y, v: tuple(np.array((x, 0, z)) + turned(turn) @ np.array((u, y, v)))
    if kind == 0:
        q = T(-.02, .775, 0)
        lathe([(.17, 0), (.17, .17), (.185, .17), (.185, .22), (0, .225)], q, M.leather.tinted(.86, .76, .56), 12, cap=False)
        lathe([(.188, .08), (.188, .11)], q, M.cloth.tinted(.24, .42, .34), 12, cap=False)
    else:
        a, b = T(-.30, .86, 0), T(.30, .86, .02)
        tube([a, tuple((np.array(a) + b) / 2), b], .10, M.cloth.tinted(.30, .44, .56), 9)
        for k in (.25, .75):
            q0 = np.array(a) + (np.array(b) - a) * k
            tube([q0 - (np.array(b) - a) * .03, q0 + (np.array(b) - a) * .03], .108, M.leather.tinted(.3, .2, .14), 9)


def key_board(at, u, h, w=.94, hi=.56):
    """The rack with the keys of the guest rooms: brass keys on hooks, a coloured tag on each, two gone with their guests."""
    P_ = put('x', at)
    obox(P_(u, h + hi / 2, .025), (.05, hi, w), OAK.tinted(.60, .42, .30), grain='z')
    for y in (0, hi):
        beam(P_(u - w / 2 - .03, h + y, .035), P_(u + w / 2 + .03, h + y, .035), .07, .06, OAK.tinted(.42, .30, .22), sag=0)
    for r in range(2):
        for i in range(5):
            z, y = u + w * ((i + .5) / 5 - .5), h + hi * (.90 - r * .45)
            tube([P_(z, y, .05), P_(z, y, .10)], .012, M.iron, 4)
            if (r, i) in ((0, 3), (1, 1)):
                continue
            s = R.uniform(-.01, .01)
            lathe([(.030, 0), (.030, .012)], P_(z, y - .035, .085), M.brass, 8, 0, 0, 90, cap=True)
            beam(P_(z, y - .05, .09), P_(z + s, y - .17, .09), .016, .016, M.brass, sag=0)
            beam(P_(z + s, y - .165, .09), P_(z + s + .035, y - .165, .09), .014, .030, M.brass, sag=0)
            obox(P_(z - .03, y - .10, .085), (.012, .06, .04), M.cloth.tinted(*((.80, .24, .18), (.26, .46, .62), (.86, .70, .26), (.30, .56, .34), (.75, .72, .66))[i]))


def runner(x, z0, z1, w):
    """A long woven runner: green, gold stripes, a row of lozenges."""
    n = round((z1 - z0) / .46)
    fold = [R.uniform(0, .014) for _ in range(n + 1)]
    z = lambda i: z0 + (z1 - z0) * i / n
    green, gold, red = M.cloth.tinted(.16, .42, .32), M.cloth.tinted(.86, .62, .24), M.cloth.tinted(.52, .14, .11)
    lines = (-.5, -.43, -.37, .37, .43, .5)
    v = [(x + u * w, .038 + fold[i], z(i)) for i in range(n + 1) for u in lines]
    fs = [[(i + 1) * 6 + j, (i + 1) * 6 + j + 1, i * 6 + j + 1, i * 6 + j] for i in range(n) for j in range(5)]
    mats = [m.pick() for m in (green, gold, green, gold, green)]
    add(v, fs, [(v[k][0], v[k][2]) for g in fs for k in g], [mats[j] for _ in range(n) for j in range(5)], True)
    for i in range(1, n, 2):
        for r, m, d in ((.215, gold, .008), (.15, red, .012)):
            h = .038 + fold[i] + d
            flat([(x, h, z(i) + r * 1.25), (x + r, h, z(i)), (x, h, z(i) - r * 1.25), (x - r, h, z(i))], m)
    for s, e in ((-1, z0), (1, z1)):
        for i in range(15):
            u = x + w * ((i + .5) / 15 - .5)
            flat([(u - .014, .036, e + s * .10), (u + .014, .036, e + s * .10), (u + .014, .036, e), (u - .014, .036, e)][::s], gold)


def realm_map(ax, at, u, h, w, hi):
    """A painted map of a realm that is nowhere: coast, islands, ranges, woods, a river, roads and a compass rose. No writing."""
    P_ = put(ax, at)
    def area(points, m, d):
        q = [P_(u + (x - .5) * w * (1 if ax == 'z' else -1), h + y * hi, d) for x, y in points]  # x runs to the right as one looks at it
        a = np.array(q, float)
        n = sum(np.cross(a[i] - a[0], a[i + 1] - a[0]) for i in range(1, len(a) - 1))
        flat(q if n @ np.array((0, 0, 1) if ax == 'z' else (1, 0, 0)) > 0 else q[::-1], m)
    line = lambda pts, r, m, d: [area([(x0 - (y1 - y0) * r, y0 + (x1 - x0) * r), (x0 + (y1 - y0) * r, y0 - (x1 - x0) * r), (x1 + (y1 - y0) * r, y1 - (x1 - x0) * r), (x1 - (y1 - y0) * r, y1 + (x1 - x0) * r)], m, d)
                                 for (x0, y0), (x1, y1) in zip(pts, pts[1:])]
    sea, land, coast = M.mortar.tinted(.52, .82, .92), M.plaster.tinted(1.0, .92, .80), M.mortar.tinted(0.72, 0.52, 0.32)
    area([(0, 0), (1, 0), (1, 1), (0, 1)], sea, .030)
    rim = [(.10, .14), (.22, .07), (.36, .12), (.47, .06), (.60, .14), (.72, .10), (.83, .20), (.80, .33), (.90, .45), (.86, .62), (.92, .76), (.80, .90), (.66, .86), (.55, .93), (.42, .84),
           (.30, .91), (.17, .84), (.20, .70), (.10, .60), (.17, .46), (.09, .32)]
    mid = (.50, .50)
    for grow, m, d in ((1.045, coast, .033), (1.0, land, .036)):
        pts = [(mid[0] + (x - mid[0]) * grow, mid[1] + (y - mid[1]) * grow) for x, y in rim]
        for a, b in zip(pts, pts[1:] + pts[:1]):  # as a fan, for the outline is not convex
            area([mid, a, b], m, d)
    for x, y, r in ((.05, .90, .035), (.95, .10, .045), (.90, .93, .03), (.045, .12, .03)):
        for k, m, d in ((1.3, coast, .033), (1, land, .036)):
            area([(x + math.cos(i * 1.047) * r * k * R.uniform(.8, 1.1), y + math.sin(i * 1.047) * r * k * 1.3) for i in range(6)], m, d)
    for x, y, s in ((.26, .74, 1), (.32, .77, 1.2), (.38, .73, 1), (.44, .76, 1.3), (.50, .72, 1), (.35, .68, .8), (.47, .67, .8), (.76, .30, .9), (.70, .27, .7)):  # mountains
        area([(x - .035 * s, y), (x + .035 * s, y), (x, y + .085 * s)], M.mortar.tinted(0.75, 0.61, 0.49), .039)
        area([(x, y + .085 * s), (x - .035 * s, y), (x - .008 * s, y)], M.plaster, .041)
    for i in range(16):  # woods
        x, y = R.choice(((.68, .66), (.26, .33))) if i % 2 else (.72, .60)
        x, y = x + R.uniform(-.09, .09), y + R.uniform(-.09, .09)
        area([(x - .016, y), (x + .016, y), (x, y + .055)], M.mortar.tinted(0.49, 0.72, 0.41), .040)
    line([(.42, .70), (.45, .58), (.40, .48), (.47, .36), (.44, .22), (.47, .08)], .045, M.mortar.tinted(0.52, 0.84, 0.99), .038)
    road = [(.16, .22), (.25, .24), (.34, .32), (.43, .34), (.54, .42), (.64, .46), (.74, .47), (.84, .55)]
    for a, b in zip(road, road[1:]):
        for k in (0, .5):
            p, q = [tuple(a[j] + (b[j] - a[j]) * t for j in (0, 1)) for t in (k + .05, k + .38)]
            line([p, q], .10, M.mortar.tinted(1.00, 0.23, 0.14), .042)
    for x, y in (road[0], road[4], road[-1], (.36, .60), (.60, .78)):  # towns
        area([(x - .015, y - .02), (x + .015, y - .02), (x + .015, y + .018), (x, y + .045), (x - .015, y + .018)], M.mortar.tinted(0.90, 0.17, 0.12), .044)
    x, y = .93, .30  # the rose
    for i in range(8):
        a, r = i * math.pi / 4, .055 if i % 2 == 0 else .032
        area([(x, y), (x + math.cos(a - .35) * .014, y + math.sin(a - .35) * .02), (x + math.cos(a) * r, y + math.sin(a) * r * 1.4), (x + math.cos(a + .35) * .014, y + math.sin(a + .35) * .02)], M.mortar.tinted(*((.90, .20, .14) if i % 2 == 0 else (.50, .38, .29))), .040)
    m = OAK.tinted(.44, .30, .20)
    for y in (0, hi):
        beam(P_(u - w / 2 - .05, h + y, .05), P_(u + w / 2 + .05, h + y, .05), .07, .085, m, sag=0)
        for s in (-1, 1):
            obox(P_(u + s * (w / 2 + .07), h + y, .05), (.10, .10, .10), M.brass.tinted(.8, .65, .45))
    for s in (-1, 1):
        beam(P_(u + s * w / 2, h, .045), P_(u + s * w / 2, h + hi, .045), .05, .05, m, sag=0)


def plates(ax, at, a, b, h, r=.12):
    """Painted plates on their rims along a shelf."""
    P_ = put(ax, at)
    n = max(1, round((b - a) / (r * 2.15)))
    for i in range(n):
        u = a + (b - a) * (i + .5) / n
        if R.random() < .14:
            continue
        lathe([(r, 0), (r * .96, .018), (r * .62, .006), (0, .010)], P_(u, h + r, .06), M.clay.tinted(*R.choice([(1.3, 1.24, 1.12), (.62, .80, .95), (1.25, 1.15, .95), (.95, .62, .42)])), 10, 0, 78, cap=False)


# ---- the ground floor ----------------------------------------------------------------------------------------------------
def floor_(S):
    with part('in_floor'):
        # big worn flags: the inn's floor is stone, only its rooms and the bar have boards
        paved = [(3, F, 7.05, 5.3), (F, DESK if not BACK else F, 3, D - F if not BACK else 4), (3, 5.3, E - F, D - F)]
        for x0, z0, x1, z1 in paved:
            flat([(x0, -.03, z1), (x1, -.03, z1), (x1, -.03, z0), (x0, -.03, z0)], M.mortar.tinted(.34, .31, .29))
        inside = lambda x, z: any(a <= x < b_ and p <= z < q for a, p, b_, q in paved) and not (3.75 < x < 6.25 and z < 2.0)
        stones((F, -.022, D - F), (1, 0, 0), (0, 0, -1), E - F * 2, D - F * 2, M.mortar.tinted(.74, .67, .58), (.92, .66), .024, .032, back=False, skew=.10,
               hole=lambda u, v: not inside(F + u, D - F - v), tone=UNEVEN)
        stones((3.72, .01, 2.06), (1, 0, 0), (0, 0, -1), 2.56, 1.76, M.mortar.tinted(.74, .66, .58), (.64, .58), .035, .02, skew=.05)  # the hearth's own slab
        for r0, _ in ROOMS:
            planks(F, max(F, r0), 3, r0 + 4, .0, OAK.tinted(.72, .55, .42), .25)
        planks(7.05, F, E - F, 5.3, 0, M.beam.tinted(1.0, .96, .90), .26)
        planks(*((2.2, -.02, 3.15, F + .02) if BACK else (6, D - F - .02, 7, D + .02)), .01, under=False)
    if BACK:
        with part('in_street_door'):
            door_leaf(2.2, .03, .20, .95, 2.28, M.mortar.tinted(.22, .48, .42))
        with part('in_walls'):
            for x in (2.14, 3.21):
                beam((x, 0, F - .02), (x, 2.4, F - .02), .16, .16, sag=0)
            beam((2.02, 2.42, F), (3.33, 2.42, F), .24, .2)


def walls(S):
    inner = F - .02
    with part('in_walls'):
        # west and north: each room has its own colour
        colour = {r: ROOM_WALLS[i] for i, (r, _) in enumerate(ROOMS)}
        for z0 in (0, 4, 8, 12):
            z1 = min(z0 + 4, D)
            mat = colour.get(z0, SAGE)
            plaster('x', inner, z0, z1, 0, H, mat)
        hole = ((2.2, 3.15, 0, 2.3),) if BACK else ()
        plaster('z', inner, 0, 3, 0, H, SAGE if BACK else ROOM_WALLS[0], holes=hole)
        plaster('z', inner, 3, E, 0, H, SAGE, holes=hole)
        for z in (.1, 4.0, 8.0, 12.0 if BACK else 10.18, D - .1):
            beam((inner, 0, z), (inner, H, z), .17, .17, sag=.004, up=(1, 0, 0))
        for x in (.2, 3.0, 3.72, 6.28, 7.4, 10.0, E - .1):
            beam((x, 2.4 if BACK and 2.2 < x < 3.2 else 0, inner), (x, H, inner), .17, .17, sag=.004, up=(0, 0, 1))
        beam((inner, H - .1, -.02), (inner, H - .1, D), .22, .22, sag=.006)
        beam((0, H - .1, inner), (E, H - .1, inner), .22, .22, sag=.006)
        beam((inner, .09, 0), (inner, .09, D), .15, .17, sag=.002)
        beam((0, .09, inner), (E, .09, inner), .15, .17, sag=.002)
        for (r0, _), s in zip(ROOMS, (1, -1)):  # a rail and a brace in each guest room
            beam((inner, 1.12, r0), (inner, 1.12, r0 + 4), .11, .10, sag=.003)
        for a, b_ in (((.3, 2.0), (1.3, 3.0)), ((8.2, 3.0), (9.2, 2.35)), ((11.4, 2.3), (12.7, 3.0))):
            beam((a[0], a[1], inner), (b_[0], b_[1], inner), .12, .13, sag=.02)
        # painted panelling where guests sit
        P0, P1 = (F, 4) if BACK else (8, D - F)
        panelling('x', inner, P0, P1)
        if BACK:
            panelling('z', inner, F, 2.0)
        panelling('z', inner, 3.05, 3.76)
        panelling('z', inner, 6.24, 7.0)
        # the breast behind the fire, and its flue
        rough = M.mortar.tinted(.70, .63, .57)
        soot = lambda u, v: 1 - .62 * max(0, 1 - abs(u - 1.18) / .95) * max(0, min(1, (3.3 - v) / 1.4)) * R.uniform(.7, 1)
        stone_block(HX - 1.18, 0, F, HX + 1.18, H, .46, rough, (.44, .27), .038, top=False, skew=.07, tone=soot)
        stone_block(HX - .46, 2.70, .46, HX + .46, H, .92, rough.tinted(.50, .44, .39), (.32, .21), .034, top=False, skew=.06)
        beam((HX - 1.22, 1.69, 1.38), (HX + 1.22, 1.69, 1.38), .42, .15, OAK.tinted(.56, .42, .32), sag=.03, segs=5)
        for s in (-1, 1):  # carved corbels carry it
            beam((HX + s * 1.0, 1.38, .52), (HX + s * 1.0, 1.60, 1.42), .16, .20, OAK.tinted(.46, .34, .26), sag=0)


def guest_rooms(S):
    dark, cap = DARK, OAK.tinted(.62, .46, .34)
    with part('in_walls'):
        top = 1.10
        z_lines = sorted({r for r, _ in ROOMS} | {r + 4 for r, _ in ROOMS} - {0})
        for r0, door in ROOMS:
            for a, b_ in ((r0 + (F if r0 == 0 else 0), door + .02), (door + .94, r0 + 4)):
                if b_ - a > .1:
                    plaster('x', 3.06, a, b_, 0, top, SAGE, step=1.2)
                    panelling('x', 3.05, a, b_, .96)
                    beam((3.0, top + .04, a - .04), (3.0, top + .04, b_ + .04), .24, .09, cap, sag=0)
            for z in (door - .02, door + .98):
                beam((3.0, 0, z), (3.0, 2.72, z), .15, .15, dark, sag=0)
            beam((3.0, 2.10, door - .04), (3.0, 2.10, door + 1.0), .15, .13, dark, sag=0)
        for z in z_lines:
            if z in (0, 12) and not (BACK and z == 12):
                continue
            above = next((i for i, (r, _) in enumerate(ROOMS) if r == z), None)
            mat = ROOM_WALLS[above] if above is not None else SAGE
            plaster('z', z + .06, F, 3.0, 0, top, mat, step=1.2)
            if above is None:
                panelling('z', z + .05, F, 3.0, .96)
            beam((F - .02, top + .04, z), (3.1, top + .04, z), .24, .09, cap, sag=0)
            beam((3.0, 0, z), (3.0, 2.72, z), .18, .18, dark, sag=0)
            beam((F, 2.78, z), (3.1, 2.78, z), .15, .17, dark)
            beam((2.95, 2.30, z), (2.50, 2.74, z), .10, .11, dark, sag=0)
        a, b_ = ROOMS[0][0], ROOMS[1][0] + 4
        beam((3.0, 2.78, max(a, F)), (3.0, 2.78, b_ + .1), .17, .18, dark, sag=.01)
    for i, (r0, door) in enumerate(ROOMS):
        zb = r0 + (.98 if r0 == 0 else .82)
        with part('in_furniture'):
            place('bed', 1.05, 0, zb, 'E', ((.90, .98, 1.1), (1.15, .86, .72))[i], .92)
            S.piece('bed', (0, r0), (2, 1), 'E', 'bed', at=(1.05, zb))
            place('chest', .72, 0, r0 + 3.08, 'E')
            S.piece('chest', (0, r0 + 3), (1, 1), 'E', at=(.72, r0 + 3.4))
            f.chair(S, (2, max(r0, 1)), 'S', off=(-.06, -.75 if r0 == 0 else .12))
            # the bedside table
            x, z = .60, zb + .92
            for u in (-.15, .15):
                for v in (-.13, .13):
                    beam((x + u, 0, z + v), (x + u, .50, z + v), .045, .045, OAK, sag=0)
            obox((x, .52, z), (.42, .05, .38), M.table.tinted(.80, .62, .48))
            leaf(2.96, door + .05, .86, 176, mat=OAK.tinted(*((.78, .60, .46), (.70, .54, .42))[i]))
        with part('in_props'):
            c.candle(S, x, .545, z, (44, 34)[i], .10)
            lathe([(.05, 0), (.055, .012), (.02, .02)], (x, .545, z), M.brass, 8)
            c.rug(2.0, zb + 1.35, 1.35, 1.15, tint=((.42, .52, .70), (.72, .40, .32))[i], edge=((.80, .70, .48), (.40, .30, .18))[i])
            window('x', F - .01, r0 + (2.55 if r0 == 0 else 2.75), 1.30, .86, 1.0, lit=None, bars=(2, 3), wood=OAK.tinted(.62, .46, .34))
            for s in (-1, 1):  # curtains
                z = r0 + (2.55 if r0 == 0 else 2.75) + s * .50
                for k in range(3):
                    beam((F + .10 + .02 * (k % 2), 1.12, z + s * (k - 1) * .075), (F + .10 + .02 * (k % 2), 2.42, z + s * (k - 1) * .06), .085, .05, M.cloth.tinted(*(((.34, .44, .66), (.38, .48, .70)), ((.70, .30, .22), (.76, .36, .26)))[i][k % 2]), sag=0, up=(1, 0, 0))
            z = r0 + (2.55 if r0 == 0 else 2.75)
            beam((F + .11, 2.46, z - .72), (F + .11, 2.46, z + .72), .035, .035, M.iron, sag=0)
            # what the guest has left: boots before the bed, a cloak over the chair, a bag
            for s in (0, .17):
                bx, bz = 1.95 + s, zb + .72
                obox((bx, .045, bz + .06), (.09, .09, .26), M.leather.tinted(.30, .20, .14), 8)
                lathe([(.05, 0), (.055, .26), (.062, .30)], (bx, .07, bz - .03), M.leather.tinted(.36, .24, .16), 7, cap=False)
            if i == 0:
                obox((2.44, .74, r0 + .52), (.48, .42, .10), M.cloth.tinted(.24, .34, .30), 0, rx=8)
                obox((2.44, .52, r0 + .74), (.42, .05, .36), M.cloth.tinted(.24, .34, .30), 4)
                trunk(1.66, .0, r0 + 3.52 if not BACK else r0 + 3.4, .56, .34, .28, -4, (.62, .44, .26))
            else:
                f.sack(S, at=(1.55, r0 + 3.55), s=.85, plan=False)
    with part('in_furniture'):
        place('portrait_woman', F + .04, 1.80, ROOMS[0][0] + 1.02, 'E', scale=.80)
        place('shield_swords', F + .06, 1.62, ROOMS[1][0] + .95, 'E', scale=.95)


def hearth(S):
    with part('in_furniture'):
        place('fireplace', HX, 0, .93, 'S', scale=1.28)
        if not BACK:  # (there the way in passes on this side)
            settle(S, (3, 1), 'E', (3.52, 1.98), (.52, .16, .12), turn=-3)
        f.settle(S, (4, 4), (2, 1), 'N', off=(.02, .06), turn=3)   # open at the back: over it one looks into the fire
        f.armchair(S, (6, 2), 'W', off=(-.26, .02), turn=-14)
        f.low_table(S, (4, 3), off=(.45, -.42), size=(1.02, .60))
    with part('in_props'):
        c.hearth_fire(S, HX, .12, 1.18, .31, 820, (0, 0, 1))
        f.cooking_pot(S, None, h=.80, at=(HX, 1.10), plan=False)
        tube([(HX, 1.30, 1.10), (HX, 1.6, 1.08)], .012, M.iron, 4)
        for x in (HX + .98, HX + 1.05):
            beam((x, .02, 1.62), (x + .02, .95, 1.42), .022, .022, M.iron)
        c.logs_pile(HX - 1.13, .03, 1.60, .42, .40, .36, 'x')
        c.rug(5.0, 3.05, 2.45, 1.95, .036, tint=(.62, .20, .15), edge=(.64, .48, .24))
        S.piece('carpet', (4, 2), (2, 2))
        for i in range(3):
            c.candle(None, HX - 1.0 + i * .13, 1.765, 1.34 + R.uniform(-.04, .04), 0, R.uniform(.08, .18), 'A')
        for x, r in ((HX + .55, .15), (HX + .88, .12)):  # copper on the mantel
            lathe([(r * .7, 0), (r, .05), (r * .95, .16), (r * .45, .22), (r * .5, .25)], (x, 1.765, 1.36), M.copper, 10)
        S.prop_slot('mantel', (HX - .05, 1.77, 1.37), .4)


def bar(S):
    with part('in_furniture'):
        f.bar_counter(S, (7, 5), 4, 'S', corner='W', use=(8, 6), staff=(8, 4), back=.34)
        S.piece('table', (7, 1), (1, 4))  # its return, up to the wall
        f.bar_gate(S, 11.02, 11.93, 5.72)
        box(11.95, 0, 5.36, E - .30, 1.08, 5.84, OAK.tinted(.72, .56, .42))
        for i in range(3):
            beam((11.92, 1.125, 5.86 - i * .23), (E - .30, 1.125, 5.86 - i * .23), .225, .075, M.table.tinted(1.0, .84, .7), sag=0)
        for y in (.12, .98):
            beam((11.95, y, 5.855), (E - .30, y, 5.855), .035, .09, OAK.tinted(.55, .42, .32), sag=0)
        for i, x in enumerate((7, 8, 9, 10)):
            f.stool(S, (x, 6), off=(.10 + R.uniform(-.10, .10), -.08 + (.24 if i == 1 else 0)))
        place('shelf_bottles', 8.28, 1.42, F + .22, 'S', scale=1.12)
        S.piece('shelf', (8, 0), (1, 1))
    with part('in_shelves'):  # a dresser under the owner's shelf
        box(7.72, 0, .32, 8.86, .84, .80, PAINT, 'x')
        beam((7.68, .88, .56), (8.90, .88, .56), .52, .06, M.table.tinted(.9, .76, .62), sag=0)
        for x in (7.76, 8.29, 8.82):
            beam((x, .04, .815), (x, .82, .815), .06, .03, M.mortar.tinted(.20, .36, .31), sag=0)
        for y in (.40, .80):
            beam((7.72, y, .815), (8.86, y, .815), .03, .05, M.mortar.tinted(.20, .36, .31), sag=0)
        c.jars(7.85, .912, .55, .95)
        beam((7.62, 2.62, F + .10), (9.95, 2.62, F + .10), .20, .045, OAK.tinted(.6, .46, .36), sag=0)  # plates high up
        plates('z', F + .02, 7.70, 9.85, 2.645)
        for y in (.30, .70):  # crocks and jugs under the counter's long side
            beam((7.67, y, .42), (7.67, y, 4.55), .20, .035, OAK.tinted(.62, .48, .36), sag=0)
            z = .55
            while z < 4.4:
                k, t = R.random(), few(.85, 1.1)
                if k < .45:
                    r = R.uniform(.06, .085)
                    lathe([(r * .7, 0), (r, .05), (r * .95, .15), (r * .55, .19), (r * .7, .21)], (7.68, y + .018, z), M.clay.tinted(*[v * t for v in R.choice([(1.2, 1.1, .92), (.95, .60, .40), (.55, .72, .84), (.60, .78, .62)])]), 7)
                elif k < .8:
                    lathe([(.04, 0), (.045, .14), (.016, .20), (.02, .25)], (7.68, y + .018, z), M.glass.tinted(*R.choice([(.30, .42, .22), (.55, .34, .16), (.60, .58, .46)])), 6)
                elif k < .92:  # a pile of bowls
                    for i in range(3):
                        lathe([(.045, 0), (.085, .05), (.08, .05)], (7.68, y + .018 + i * .035, z), M.clay.tinted(1.1, .92, .68), 7, cap=False)
                z += R.uniform(.17, .25)
        for z in (.42, 1.80, 3.18, 4.56):
            beam((7.68, 0, z), (7.68, 1.05, z), .20, .05, OAK.tinted(.55, .42, .32), sag=0, up=(1, 0, 0))
    with part('in_walls'):  # kitchen and store: low stone walls under a frame
        stone, cap, post = M.mortar.tinted(.92, .84, .74), M.table.tinted(.8, .7, .6), DARK
        stone_block(9.9, 0, F, 10.1, .95, 1.02, stone, (.44, .26), .034, tone=UNEVEN)
        stone_block(9.9, 0, 1.95, 10.1, .95, 3.0, stone, (.44, .26), .034, tone=UNEVEN)
        stone_block(9.9, 0, 2.90, E - F, .95, 3.12, stone, (.46, .26), .036, top=False, tone=UNEVEN)
        beam((9.84, 1.0, 3.01), (E - .28, 1.0, 3.01), .34, .10, cap)
        beam((10, 1.0, F), (10, 1.0, 1.05), .26, .09, cap)
        beam((10, 1.0, 1.92), (10, 1.0, 3.0), .26, .09, cap)
        beam((10, 2.77, F), (10, 2.77, 3.0), .16, .18)
        beam((10, 2.08, 1.0), (10, 2.08, 1.97), .14, .16)
        beam((9.9, 2.77, 3.01), (E - .1, 2.77, 3.01), .17, .19)
        beam((10, 2.77, 1.7), (E - .2, 2.77, 1.7), .13, .15)
        for x, z, foot in ((10, 3.01, 1.0), (E - .2, 3.01, 0), (10, 1.0, 0), (10, 1.97, 0)):
            beam((x, foot, z), (x, 2.75, z), .16, .16, post, sag=0)
        for x, s in ((10, 1), (E - .2, -1)):
            beam((x + s * .05, 2.25, 3.01), (x + s * .5, 2.7, 3.01), .1, .12)
        f.plank_door(S, 10.06, 1.06, 1.91)
    with part('in_props'):
        # the cook's stove under a copper hood, his table on the store's wall
        stone_block(9.02, 0, .32, 9.80, .82, 1.02, M.brick.tinted(.72, .62, .56), (.32, .17), .018)
        rock((9.41, .36, 1.05), (.34, .24, .06), glow('B', level=.6), 0)
        f.cooking_pot(S, None, h=.84, at=(9.41, .68), plan=False)
        S.piece('cooking_pot', (9, 0), (1, 1), 'S', 'workstation', use=(9, 1), craft='cooking')
        lathe([(.44, 0), (.40, .10), (.16, .55), (.13, .60)], (9.41, 1.92, .66), M.copper.tinted(.85, .62, .48), 4, 45, smooth=False, cap=False)
        box(9.30, 2.50, .32, 9.52, H, .62, M.copper.tinted(.6, .42, .34))
        lamp('B', (9.41, .75, 1.5), 34, WARM, .2, note=False)
        f.table(S, (10, 3), (2, 1), mat=M.table.tinted(.9, .8, .7), off=(.05, .06))
        S.props.pop()
        c.jars(10.25, .775, 3.38, .8)
        obox((11.45, .80, 3.60), (.46, .04, .30), M.table.tinted(1.1, .95, .75), 6)
        for i, x in enumerate((11.32, 11.52)):
            lathe([(.0, 0), (.09, .02), (.10, .07), (.05, .12), (0, .13)], (x, .82, 3.60), M.crops.tinted(.95, .62, .34), 8, squash=1.5, cap=False)
        for i, x in enumerate((10.5, 10.95, 11.4, 11.85)):
            c.herbs(x, 2.66, 3.01, R.uniform(.8, 1.1)) if i % 2 else lathe([(.03, .02), (.10, .08), (.125, .20), (.07, .36), (.02, .42)], (x, 2.24, 3.01), M.leather.tinted(.95, .50, .34), 9)  # hams between the herbs
        # the store: all casks, crates and sacks
        f.keg(S, (10, 0))
        f.barrel(S, (11, 0), at=(11.45, .70), s=1.0)
        f.barrel(S, at=(11.43, .70), h=.85, s=.62, plan=False)
        f.barrel(S, at=(12.20, .74), s=.95, plan=False)
        f.crate(S, (11, 2), at=(12.25, 1.62), s=.62, turn=4)
        f.crate(S, at=(12.22, 1.60), h=.575, s=.50, plan=False, turn=-9)
        f.crate(S, at=(12.22, 2.45), s=.60, plan=False, turn=-3)
        f.sack(S, at=(12.20, 2.42), h=.555, s=.95, plan=False)
        f.sack(S, at=(11.55, 2.52), s=1.15, plan=False)
        f.sack(S, at=(11.02, 2.56), s=1.0, plan=False)
        S.floors[0]['furniture'][-1]['cell'] = [11, 2]
        c.lantern(S, 11.3, 1.80, 1.70, 44, 1.1, hang=.80)


def reception(S):
    Z = DESK
    with part('in_furniture'):
        if BACK:
            place('st_scribe', 1.22, 0, 2.55, 'N')
            S.piece('counter', (0, 2), (2, 1), 'N', 'counter', (1, 1), (1, 3), at=(1.22, 2.55))
        else:
            place('st_scribe', 2.46, 0, 8.98, 'E')
            S.piece('counter', (2, 8), (1, 2), 'E', 'counter', (3, 8), (1, 8), at=(2.46, 8.98))
        place('shelf_herbs', F + .22, 1.36, Z + 1.42, 'E')
        place('clock', 3.42, 1.72, F + .10, 'S')
        place('shackles', *((.95, 1.55, F + .06, 'S') if BACK else (F + .06, 1.55, Z + 2.02, 'E')))
    with part('in_props'):
        key_board(F, Z + (.52 if BACK else .60), 1.52, .84)
        realm_map('x', F, *((1.18, 1.50, 1.60, 1.24) if BACK else (11.58, 1.42, 2.16, 1.44)))
        if BACK:
            c.lantern(S, 1.2, 2.0, 3.98, 24, 1.05, hang=.32)
        else:
            c.lantern(S, 1.55, 1.92, 8.10, 30, 1.05, hang=.38)
        c.candle(S, *((1.95, 1.02, 2.6) if BACK else (2.42, 1.02, 8.30)), 12, .10)


BOOTHS = [((11, 10), 'W', (-.20, .0))] + ([] if BACK else [((0, 10), 'E', (.22, .0))])
ROUND = [((9, 8), 'table_gambling', (.10, .22), 'NESW', .92), ((4, 10), 'table_round', (.22, .10), 'NES' if BACK else 'NESW', .81)]


def seats(S):
    with part('in_furniture'):
        for cell, way, off in BOOTHS:
            f.booth(S, cell, way, off=off)
        for cell, kind, off, chairs, _ in ROUND:
            f.round_table(S, cell, kind=kind, chairs=chairs, off=off)
        f.small_table(S, (8, 11), 'EW', mat=M.table.tinted(.80, .64, .52), turn=4, off=(-.05, .10), out=.80)
        S.piece('carpet', (6, 5), (1, 7))
    with part('in_props'):
        runner(6.50, 5.35, 12.25, 1.16)  # from the door to the fire
        for x, h, z, power, n in TOPS:
            c.candle(S, x + R.uniform(-.05, .05), h, z + R.uniform(-.05, .05), power)
            for k in range(n - 1):
                a = R.uniform(0, 6.3)
                c.candle(None, x + math.cos(a) * .15, h, z + math.sin(a) * .15, 0, R.uniform(.05, .10))
    with part('in_beams'):  # joists over the back walls, and what hangs from them
        for x in ((1.55, 3.9, 6.6, 8.0, 9.2, 10.6, 12.0) if BACK else (3.9, 6.6, 8.0, 9.2, 10.6, 12.0)):
            beam((x, 3.10, .3), (x, 3.10, .92), .14, .16, sag=0)
        for z in (9.0, 11.6) if not BACK else (1.0, 2.6):
            beam((.3, 3.10, z), (.88, 3.10, z), .14, .16, sag=0)
        beam((7.3, 2.98, .92), (9.9, 2.98, .92), .20, .20, sag=.01)
        c.mug_row(7.6, 9.0, 2.88, .92, 7)
        for x, top, z, hang, s in ((7.75, 2.88, .98, .22, .95), (8.95, 2.88, .98, .34, .9), (10.9, 2.66, 3.04, .16, .95)):
            c.lantern(S, x, top - hang - .37 * s, z, 15, s, hang=hang, note=False)
        c.lantern(S, 6.6, 2.22, .80, 14, .95, hang=.45, note=False)
        lamp('B', (4.2, 2.0, 1.5), 8, CANDLE, .1, note=False)  # the candles on the mantel
        if BACK:
            c.lantern(S, 1.55, 2.30, .78, 16, .95, hang=.33, note=False)
        for x in (7.9, 9.7):
            c.candle(S, x, 1.165, 5.40, 16)


# every table's light: x, h, z, power, how many candles
TOPS = [(11.80, .79, 11.5, 58, 2), (9.60, .92, 8.72, 52, 3), (4.72, .81, 10.60, 30, 2), (8.45, .78, 11.6, 24, 1), (5.02, .46, 3.08, 5, 1)] + ([] if BACK else [(1.22, .79, 11.5, 24, 2)])


def travellers(S):
    """Cloaks, trunks, what a full inn leaves about."""
    with part('in_props'):
        beam((6.20, 1.98, F + .07), (6.98, 1.98, F + .07), .05, .10, OAK)  # pegs by the fire: two cloaks drying
        for x, col in ((6.42, (.70, .26, .19)), (6.78, (.36, .54, .68))):
            c.coat(x, 1.95, F + .06, col, 'z', .92)
        luggage(6.45, 3.38, 86, 0)
        S.piece('chest', (6, 3), (1, 1), 'W')
        luggage(3.50, 7.48 if not BACK else 7.50, 88, 1)
        S.piece('chest', (3, 7), (1, 1), 'E')
        if not BACK:
            beam((F + .07, 1.98, 9.88), (F + .07, 1.98, 10.42), .05, .10, OAK)
            c.coat(F + .06, 1.95, 10.14, (.46, .38, .20), 'x', .80)
        tube([(3.30, .0, 7.05), (3.16, 1.55, 7.06)], .02, M.bark, 5)  # a staff on the post
    with part('in_furniture'):
        place('tapestry', 11.25, 1.35, F + .06, 'S', (.8, 1.0, .9))
    with part('in_props'):
        o.wall_lamp(S, 'x', F, 10.14 if not BACK else 3.72, 2.12, 16)


# ---- outside -------------------------------------------------------------------------------------------------------------
STONE = M.mortar.tinted(1.0, .93, .82)
AX, AHALF, ASPRING, ARISE = 15.45, 1.72, 1.36, 1.36          # the arch to the street
BZ, BHALF = 10.98, 1.28                                      # and the one to the east
SOUTH = [(1.55, .88), (3.95, 1.0), (9.05, .95), (11.35, .8)] + ([(6.5, .9)] if BACK else [])


def oval(mid, half, spring, rise):
    return lambda h: (mid - half, mid + half) if h < spring else (mid - half * math.sqrt(max(0, 1 - ((h - spring) / rise) ** 2)), mid + half * math.sqrt(max(0, 1 - ((h - spring) / rise) ** 2))) if h < spring + rise else None


def yard(S):
    with part('base'):
        flat([(E, -.075, D + .30), (W + .1, -.075, D + .30), (W + .1, -.075, 0), (E, -.075, 0)], M.dirt.tinted(.58, .60, .62))
        for x in (14.78, 16.16):  # the wheels run on slabs
            z = D + .26
            while z > .5:
                L = min(R.uniform(.55, 1.0), z - .1)
                stones((x - .27 + R.uniform(-.03, .03), -.07, z), (1, 0, 0), (0, 0, -1), R.uniform(.50, .58), L, M.mortar.tinted(.72, .68, .62), (2, 4 * L), .03, .03, skew=.09, back=False, tone=UNEVEN)
                z -= L
        for _ in range(26):  # trodden earth
            x, z, r = R.uniform(E + .4, W - .5), R.uniform(.5, D - .1), R.uniform(.2, .55)
            m = R.choice([M.mud.tinted(.62, .60, .58), M.dirt.tinted(.48, .50, .52), M.dirt.tinted(.70, .70, .68)])
            flat([(x + math.cos(-k * .698) * r * R.uniform(.6, 1.2), -.068 + R.uniform(0, .010), z + math.sin(-k * .698) * r * R.uniform(.6, 1.2)) for k in range(9)], m)
        for i in range(30):  # straw, thickest by the hay
            x, z, a = 13.5 + abs(R.gauss(0, 1.5)), 1.6 + abs(R.gauss(0, 3.2)), R.uniform(0, 6.3)
            if E + .1 < x < W - .5 and z < D:
                u, v, L = math.cos(a), math.sin(a), R.uniform(.12, .26)
                q = [(x - u * L - v * .012, z - v * L + u * .012), (x + u * L - v * .012, z + v * L + u * .012), (x + u * L + v * .012, z + v * L - u * .012), (x - u * L + v * .012, z - v * L - u * .012)]
                flat([(p[0], -.045, p[1]) for p in q], M.straw.tinted(.95, .82, .55))
        # walls round it, low enough to look over
        coursed('x', W, 0, 9.0, -.1, .62, STONE, size=(.66, .27))
        flat([(W - .32, .62, 0), (W - .32, .62, 9.0), (W, .62, 9.0), (W, .62, 0)][::1], M.mortar.tinted(.5, .46, .42))
        for z0, z1 in ((0, 9.0),):
            n = 17
            for i in range(n):
                obox((W - .16, .67, z0 + (z1 - z0) * (i + .5) / n), (.42, .11, (z1 - z0) / n - .02), STONE.tinted(.92, .84, .76), R.uniform(-3, 3))
        gaps = ((14.1, 17.0),) if BACK else ()
        for a, b_ in ((E, 14.1), (17.0, W)) if gaps else ((E, W),):
            coursed('z', .34, a, b_, -.1, 1.05, STONE, size=(.66, .27))
            n = max(1, round((b_ - a) / .55))
            for i in range(n):
                obox((a + (b_ - a) * (i + .5) / n, 1.10, .18), ((b_ - a) / n - .02, .12, .44), STONE.tinted(.92, .84, .76), R.uniform(-3, 3))
        # hay and a lantern on it: what one sees through the arch
        lighter('hay_bale', .7)
        place('hay_bale', 13.75, -.07, 1.05, 80)
        place('hay_bale', 13.80, -.07, 2.12, 96)
        place('trough_water', 17.02, -.07, 7.72, 90)
        lighter('wagon_empty', .43)
        place('wagon_empty', 15.48, -.07, 4.1, 0)
        lighter('street_light', .62)
        place('street_light', 17.24, -.07, 6.35, 200)
        lamp('B', (17.0, 2.05, 6.0), 170, CANDLE, .12, note=False)
        luggage_out(17.05, 9.98)
        c.lantern(S, 17.02, .47, 10.02, 55, 1.2, note=False)


def luggage_out(x, z):
    trunk(x, -.07, z, .84, .50, .46, 84, (.46, .30, .20))
    trunk(x - .05, -.07, z + .74, .62, .42, .34, 70, (.34, .40, .32))


def front(S):
    sill = OAK.tinted(.42, .36, .32)
    door = (5.94, 7.06, 0, 2.52)
    with part('stub'):
        for a, b_ in ((0, E),) if BACK else ((0, 6), (7, E)):
            coursed('z', D, a, b_, -.1, .42, STONE, size=(.66, .27))
            beam((a, .37, D - .15), (b_, .37, D - .15), .34, .1, sill)
        coursed('x', E, 0, D, -.1, .42, STONE, size=(.66, .27))
        beam((E - .15, .37, 0), (E - .15, .37, D), .34, .1, sill)
        for x0, z0, x1, z1 in ((AX + AHALF, BZ + BHALF, W, D), (W - .55, 9.0, W, BZ - BHALF), (E, D - .56, AX - AHALF, D)):  # what stays of the arch's piers
            stone_block(x0, -.1, z0, x1, .40, z1, STONE, (.42, .25), .042, tone=UNEVEN)
    windows = [(x, 1.18, 1.02, 1.16) for x, _ in SOUTH]
    with part('front_wall'):
        coursed('z', D - .02, 0, E, .42, H - .02, STONE, [(x - w / 2 - .06, x + w / 2 + .06, y - .1, y + h + .14) for x, y, w, h in windows] + ([] if BACK else [door]))
        for (x, y, w, h), (_, level) in zip(windows, SOUTH):
            window('z', D - .03, x, y, w, h, bars=(2, 3), level=level, curtain={1.55: .28, 11.35: .22}.get(x, 0), wood=PAINT, shutters=False)
            for s in (-1, 1):  # painted shutters stand open against the stones
                for i in range(3):
                    u = x + s * (w / 2 + .20 + i * .125)
                    beam((u, y - .02, D + .085), (u, y + h + .02, D + .085), .118, .035, PAINT, up=(0, 0, 1), sag=0)
                for q in (y + .16, y + h - .16):
                    beam((x + s * (w / 2 + .15), q, D + .11), (x + s * (w / 2 + .51), q, D + .11), .02, .07, OAK.tinted(.24, .38, .30), sag=0)
            lamp('B', (x, 1.45, D + .60), 9 * level, CANDLE, .35, note=False)
        # the east wall under the gallery: a back door and two windows
        ew = ((1.55, .7), (7.35, .55))
        coursed('x', E - .02, 0, D, .42, H - .02, STONE, [(z - .52, z + .52, 1.1, 2.4) for z, _ in ew] + [(3.95, 4.95, 0, 2.3)])
        for z, level in ew:
            window('x', E - .03, z, 1.2, .9, 1.05, bars=(2, 3), level=level, wood=PAINT)
            lamp('B', (E + .55, 1.5, z), 6, CANDLE, .35, note=False)
        for i in range(4):
            beam((E - .06, -.02, 4.07 + i * .25), (E - .06, 2.2, 4.07 + i * .25), .24, .05, PAINT, sag=0, up=(1, 0, 0))
        for y in (.5, 1.75):
            beam((E - .02, y, 4.0), (E - .02, y, 4.9), .03, .10, M.iron, sag=0)
        for z in (3.92, 4.98):
            beam((E, 0, z), (E, 2.3, z), .16, .16, sag=0, up=(1, 0, 0))
        beam((E, 2.36, 3.8), (E, 2.36, 5.1), .2, .18)
        # the arches
        street, east = oval(AX, AHALF, ASPRING, ARISE), oval(BZ, BHALF, ASPRING, ARISE)
        wall = lambda g, k: (lambda h: (lambda q: q and (q[0] - k, q[1] + k))(g(h)))
        coursed('z', D - .02, E, W, .40, H - .02, STONE, [wall(street, .30)])
        coursed('x', W - .02, 9.0, D, .40, H - .02, STONE, [wall(east, .26)])
        arch('z', D - .03, AX, AHALF, ASPRING, ARISE, STONE.tinted(1.10, 1.02, .92), .36, 15, .10, .40)
        arch('x', W - .03, BZ, BHALF, ASPRING, ARISE, STONE.tinted(1.10, 1.02, .92), .32, 13, .10, .40)
        coursed('x', AX - AHALF, D - .56, D - .02, .40, ASPRING + .5, STONE, size=(.40, .28))  # the jamb one sees through the arch
        coursed('z', BZ - BHALF, W - .55, W - .03, .40, ASPRING + .5, STONE, size=(.40, .28))
        for z in (9.3, 10.6, 11.9):  # joists over the passage
            beam((E, 3.06, z), (W - .1, 3.06, z), .20, .22, sag=0)
        c.lantern(S, 15.5, 2.12, 11.9, 40, 1.35, hang=.55, note=False)
        # jetty: joist ends and carved brackets
        for i in range(27):
            x = .25 + i * .672
            if x < W:
                box(x - .07, H - .18, D - .02, x + .07, H - .03, JZ + .02, DARK)
        for x in (.12, 2.75, 5.35, 7.65, 10.2, 12.9, 17.72):
            beam((x, 2.35, D + .07), (x, H - .02, D + .10), .17, .16, sag=0, up=(0, 0, 1))
            beam((x, 2.50, D + .08), (x, H - .16, JZ - .02), .13, .17, sag=-.05, segs=3)
        # what stands before the house
        c.logs_pile(13.06, -.06, 5.45, 1.10, .70, .42, 'z', .10)
        f.barrel(S, at=(E + .42, 3.45), plan=False, h=-.07)
        lighter('bench', .5)
        place('bench', 3.95, -.08, D + .42, 0, (.66, .58, .50))
    if not BACK:
        street_door(S)
    with part('base'):
        if BACK:
            for i in range(6):
                o.foliage(5.2 + i * .62, -.05, D + .42, .32, 16, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))
        o.tub(5.35, D + .42, -.09)
        for x, z in ((W + .26, 2.2), (W + .3, 5.4), (W + .28, 8.4), (-.15, D + .35), (12.6, D + .32), (1.0, D + .3)):
            o.foliage(x, .10, z, .32, 20, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))


def street_door(S):
    with part('front_wall'):
        place('sign_inn_tavern', 8.05, .02, D + .04, 0, scale=1.32)  # the owner's sign for inns and taverns
        S.sign([8.05, 2.4, D + .6])
        arch('z', D - .03, 6.5, .60, 2.12, .42, STONE.tinted(1.12, 1.04, .94), .26, 9, .10, .0)
        box(5.9, 2.10, D - .10, 7.1, 2.56, D - .06, PAINT)
        for s, k in ((-1, 80), (1, 60)):  # lanterns on iron arms
            x = 6.5 + s * 1.12
            beam((x, 2.42, D), (x, 2.42, D + .34), .035, .045, M.iron, sag=0)
            c.lantern(S, x, 1.92, D + .30, k, 1.25, hang=.17)
    with part('front_door'):
        door_leaf(6.0, .03, D - .02, 1.0, 2.33, M.mortar.tinted(.22, .48, .42))
    with part('base'):
        o.steps(5.75, 7.25, D, .05, 1, .55)


def frame(ax, at, line, post=.18, mat=None):
    """Timbers on a wall: line = [(u0, h0, u1, h1, width)]."""
    P_ = put(ax, at)
    for u0, y0, u1, y1, w in line:
        beam(P_(u0, y0, .03), P_(u1, y1, .03), .13, w, mat or DARK, sag=.015 if u0 != u1 and y0 != y1 else .0, up=(0, 1, 0) if u0 != u1 else (0, 0, 1) if ax == 'z' else (1, 0, 0),
             segs=2 if u0 != u1 and y0 != y1 and math.dist((u0, y0), (u1, y1)) > 1.3 else 1)


def cross(u0, u1, y0, y1, w=.12):
    return [(u0, y0, u1, y1, w), (u0, y1, u1, y0, w)]


def above(S):
    cream = M.plaster.tinted(1.05, .98, .86)
    barge = OAK.tinted(.46, .36, .30)
    pane = PAINT
    shingle = M.shingle.tinted(.88, .74, .63)
    with part('roof_0'):
        # ---- the gable to the street
        half = (RH - TIP) / RK
        flat([(0, H, JZ), (E, H, JZ), (E, roof(E) - .1, JZ), (RX + half, TIP - .1, JZ), (RX - half, TIP - .1, JZ), (0, roof(0) - .1, JZ)], cream)
        beam((-.1, H + .06, JZ + .03), (W + .1, H + .06, JZ + .03), .28, .32)              # the bressumer, all along the front
        beam((-.05, PLATE, JZ + .08), (E + .05, PLATE, JZ + .08), .30, .24)                   # the gable stands out once more
        posts = (.10, 1.75, 3.55, 5.20, 7.80, 9.45, 11.25, 12.90)
        T = [(x, H + .2, x, PLATE - .1, .19) for x in posts]
        T += [(.10, 4.02, 5.2, 4.02, .13), (7.8, 4.02, 12.9, 4.02, .13)]
        for a, b_ in ((.10, 1.75), (3.55, 5.20), (7.80, 9.45), (11.25, 12.90)):
            T += cross(a + .08, b_ - .08, H + .24, 3.96)
            m = (a + b_) / 2
            T += [(a + .08, 5.22, m, 4.12, .13), (b_ - .08, 5.22, m, 4.12, .13)]
        for a, b_ in ((1.75, 3.55), (9.45, 11.25)):
            T += [((a + b_) / 2, H + .2, (a + b_) / 2, 3.98, .13)]
        frame('z', JZ, T)
        for x, lv, cu in ((2.65, .85, .24), (10.35, .62, .34)):
            window('z', JZ + .03, x, 4.16, 1.16, 1.04, bars=(3, 2), level=lv, curtain=cu, wood=pane)
        G = [(x, PLATE + .1, x, min(7.45, roof(x) - .2), .17) for x in (2.6, 4.15, 5.65, 7.35, 8.85, 10.4)]
        G += [(4.2, 7.42, 8.8, 7.42, .16), (2.35, 6.42, 4.15, 6.42, .12), (8.85, 6.42, 10.65, 6.42, .12), (5.65, 6.0, 7.35, 6.0, .13)]
        G += [(2.7, PLATE + .15, 4.05, 6.36, .13), (10.3, PLATE + .15, 8.95, 6.36, .13), (5.72, PLATE + .14, 6.5, 5.94, .11), (7.28, PLATE + .14, 6.5, 5.94, .11),
              (RX - 1.05, 7.5, RX - 1.05, TIP - .15, .14), (RX + 1.05, 7.5, RX + 1.05, TIP - .15, .14), (4.9, 7.5, 5.42, 8.2, .12), (8.1, 7.5, 7.58, 8.2, .12), (1.0, PLATE + .1, 2.55, 6.1, .12), (12.0, PLATE + .1, 10.45, 6.1, .12)]
        frame('z', JZ + .04, G)
        for x, lv in ((4.90, .7), (8.10, .9)):
            window('z', JZ + .06, x, 6.02, .92, 1.08, bars=(2, 3), level=lv, curtain=.26 if x < 6 else 0, wood=pane)
        window('z', JZ + .06, RX, 7.62, .70, .74, bars=(2, 2), level=.45, wood=pane)
        # ---- the bay over the door
        x0, x1, zb = 5.42, 7.58, JZ + .52
        for y, k in ((3.05, .10), (3.20, .30), (3.34, .52)):                                    # its corbels
            beam((x0 + .2 * (.52 - k), y, JZ + k / 2), (x1 - .2 * (.52 - k), y, JZ + k / 2), k + .06, .15, sag=0)
        flat([(x0, 3.4, zb), (x1, 3.4, zb), (x1, 5.1, zb), (x0, 5.1, zb)], cream)
        flat([(x1, 3.4, zb), (x1, 3.4, JZ), (x1, 5.1, JZ), (x1, 5.1, zb)], cream)
        for x in (x0 + .06, x1 - .06):
            beam((x, 3.4, zb - .02), (x, 5.14, zb - .02), .15, .15, sag=0)
        for y in (3.46, 4.0, 5.08):
            beam((x0 - .03, y, zb), (x1 + .03, y, zb), .15, .14, sag=0)
            beam((x1, y, zb), (x1, y, JZ), .13, .13, sag=0)
        for i in range(4):
            u = x0 + .15 + (x1 - x0 - .3) * (i + .5) / 4
            beam((u, 3.5, zb + .01), (u, 3.95, zb + .01), .10, .06, sag=0, up=(0, 0, 1))
        window('z', zb, RX, 4.12, 1.72, .84, bars=(5, 2), level=1.0, curtain=.10, wood=pane)
        window('x', x1, (zb + JZ) / 2 + .02, 4.12, .30, .84, bars=(1, 2), level=.9, wood=pane)
        lamp('B', (RX, 4.4, zb + .7), 9, CANDLE, .3, note=False)
    slope(x0 - .16, x1 + .16, (5.72, JZ + .06), (5.12, zb + .26), 'roof_0', parts=1, sag=.0, rows=3, mat=shingle)
    with part('roof_0'):
        flat([(x1 + .1, 5.14, zb + .2), (x1 + .1, 5.14, JZ), (x1 + .1, 5.70, JZ + .04)], shingle)
        # verge boards, up to the hipped tip
        for s in (-1, 1):
            a, b_ = RX + s * (E - RX + .55), RX + s * half
            beam((a, roof(a) - .02, JZ + .40), (b_, TIP - .02, JZ + .40), .09, .30, barge, sag=.02)
        beam((RX - half - .1, TIP - .10, JZ + .42), (RX + half + .1, TIP - .10, JZ + .42), .10, .20, barge, sag=.0)
        # of the west slope only what looks over the ridge (nobody sees the rest, nor the north gable)
        flat([(RX, RH, -.35), (RX - 1.1, roof(RX - 1.1), -.35), (RX - 1.1, roof(RX - 1.1), JZ - .75), (RX, RH, JZ - 1.4)], shingle)
    # ---- the big slope to the east, the hipped tip
    ex = E + .52
    hz0, hz1 = JZ - 1.45, JZ + .44                                       # the tip's top and foot
    tip = lambda z: TIP - .06 + (hz1 - z) * (RH - TIP + .06) / (hz1 - hz0)
    wing = lambda z: WR - abs(z - WZ) * (WR - 5.02) / (D + .82 - WZ)
    def gone(z, t):
        h = RH + (roof(ex) - RH) * t
        return h > tip(z) + .12 or (8.95 < z < D + .3 and h < wing(z) - .22)
    slope(-.36, hz1, (RH, RX), (roof(ex), ex), 'roof_0', parts=1, axis='z', mat=shingle, step=.45, seg=.95, cut=gone, sag=.09)
    slope(RX - half - .1, RX + half + .1, (RH, hz0), (TIP - .08, hz1), 'roof_0', parts=1, mat=shingle, step=.34, seg=.42, cut=lambda x, t: abs(x - RX) > (half + .22) * t + .02, sag=0)
    with part('roof_0'):
        flat([(RX, RH - .10, hz0), (RX - half, TIP - .14, hz1 - .05), (RX + half, TIP - .14, hz1 - .05)], shingle.tinted(.4, .33, .28))
        flat([(RX, RH - .10, -.3), (RX, RH - .10, hz0), (RX + half, TIP - .12, hz1 - .06), (ex - .1, roof(ex) - .05, hz1 - .06), (ex - .1, roof(ex) - .05, -.3)], shingle.tinted(.4, .33, .28))
        ridge((RX, RH + .06, -.40), (RX, RH + .06, hz0 + .1), shingle.tinted(.72, .56, .46))
        for s in (-1, 1):
            ridge((RX + s * (half + .06), TIP - .02, hz1 - .02), (RX, RH + .06, hz0), shingle.tinted(.72, .56, .46), sag=0, r=.10)
        beam((ex - .10, roof(ex) - .20, -.3), (ex - .10, roof(ex) - .20, 9.0), .06, .14, barge, sag=0)
        # ---- the upper storey on the yard, and its gallery
        e = E + .0
        flat([(e, H, 9.2), (e, H, 0), (e, roof(E) - .20, 0), (e, roof(E) - .20, 9.2)], cream)
        zs = (.12, 1.9, 3.1, 4.9, 6.0, 7.8, 9.0)
        frame('x', e, [(z, H, z, PLATE - .42, .17) for z in zs] + [(.1, PLATE - .34, 9.1, PLATE - .34, .18)] + [(a, 4.0, b_, 4.0, .12) for a, b_ in ((.12, 1.9), (3.1, 4.9), (6.0, 7.8))])
        for z, lv in ((1.0, .8), (4.0, .95), (6.9, .5)):
            window('x', e + .03, z, 4.10, 1.0, .92, bars=(2, 2), level=lv, curtain=.25 if z != 4.0 else 0, wood=pane)
        for z in (2.5, 5.45, 8.4):                                                # the guests' doors
            for i in range(3):
                beam((e + .05, H + .04, z - .27 + i * .27), (e + .05, 5.12, z - .27 + i * .27), .26, .05, PAINT, sag=0, up=(1, 0, 0))
            beam((e + .09, 3.75, z - .38), (e + .09, 3.75, z + .38), .03, .07, M.iron, sag=0)
            beam((e + .09, 4.75, z - .38), (e + .09, 4.75, z + .38), .03, .07, M.iron, sag=0)
        gx = E + 1.12
        planks(E, .1, gx, 9.0, H, M.beam.tinted(1.0, .96, .88), .28, along='z', under=False)
        beam((gx, H - .06, .05), (gx, H - .06, 9.05), .16, .24)
        for z in (.18, 3.05, 5.95, 8.85):
            beam((gx, -.07, z), (gx, 4.34, z), .17, .17, sag=0, up=(1, 0, 0))
            obox((gx, 4.38, z), (.24, .07, .24), barge)
            if z > 1:
                beam((gx, 2.35, z - .06), (gx, 3.0, z - .62), .11, .13, sag=0)
            if z < 8:
                beam((gx, 2.35, z + .06), (gx, 3.0, z + .62), .11, .13, sag=0)
        beam((gx, 4.18, .1), (gx, 4.18, 8.9), .12, .09, OAK.tinted(.62, .48, .38), sag=.01)
        beam((gx, 3.36, .1), (gx, 3.36, 8.9), .07, .07, OAK.tinted(.55, .42, .34), sag=0)
        for i in range(31):
            z = .40 + i * .274
            if all(abs(z - q) > .12 for q in (3.05, 5.95, 8.85)):
                beam((gx, 3.38, z), (gx, 4.15, z), .045, .075, OAK.tinted(.58, .44, .35), sag=0, ends=False, up=(1, 0, 0))
        for z, wd, col in ((1.55, .95, (.95, .88, .74)), (4.55, 1.05, (.62, .20, .16)), (5.3, .34, (.90, .84, .72))):  # bedding aired on the rail
            n = 5
            v = [(gx + .10 + (.03 if (i + j) % 2 else 0), 4.24 - j * .27 - (.03 if i in (0, n) else 0), z + wd / 2 - wd * i / n) for j in range(4) for i in range(n + 1)]
            v = [(gx + (.0 if j == 0 else q[0] - gx), q[1], q[2]) for q, j in zip(v, [j for j in range(4) for _ in range(n + 1)])]
            fs = [[j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1] for j in range(3) for i in range(n)]
            add(v, fs, [(v[k][2], v[k][1]) for g in fs for k in g], M.cloth.tinted(*col).pick(), True)
        c.lantern(S, E + .30, 4.40, 3.05, 34, 1.15, hang=.35, note=False)
        beam((E, 5.0, 3.05), (E + .36, 5.0, 3.05), .035, .045, M.iron, sag=0)
        c.lantern(S, E + .30, 4.40, 6.0, 26, 1.15, hang=.35, note=False)
        beam((E, 5.0, 6.0), (E + .36, 5.0, 6.0), .035, .045, M.iron, sag=0)
        # ---- over the arch
        ge = W + .02
        flat([(E, H, JZ), (W, H, JZ), (W, 5.25, JZ), (E, 5.25, JZ)], cream)
        flat([(ge, H - .05, JZ), (ge, H - .05, 9.0), (ge, 5.05, 9.0), (ge, WR - .12, WZ), (ge, wing(JZ) - .1, JZ)], cream)
        frame('z', JZ, [(x, H + .2, x, 5.2, .18) for x in (14.05, 15.45, 16.75, 17.9)] + [(13.2, 5.18, 18.0, 5.18, .20), (13.1, 4.02, 18.0, 4.02, .13)] + cross(13.1, 13.98, H + .24, 3.96) + cross(16.83, 17.82, H + .24, 3.96)
              + [(13.1, 5.08, 13.95, 4.12, .12), (17.85, 5.08, 16.85, 4.12, .12), (14.75, H + .2, 14.75, 3.96, .12), (16.1, H + .2, 16.1, 3.96, .12)])
        for x, lv in ((14.75, .75), (16.10, .9)):
            window('z', JZ + .03, x, 4.15, .92, .90, bars=(2, 2), level=lv, curtain=.24 if x < 15 else .0, wood=pane)
        beam((ge + .02, H + .06, 8.95), (ge + .02, H + .06, JZ + .1), .28, .32)
        frame('x', ge, [(z, H + .2, z, min(6.9, wing(z) - .15), .18) for z in (9.12, 10.4, 12.0, 13.3)] + [(9.0, 5.12, 13.4, 5.12, .18), (9.1, 4.02, 13.35, 4.02, .13), (10.1, 6.35, 12.3, 6.35, .13)] + cross(9.2, 10.32, H + .24, 3.96) + cross(12.08, 13.22, H + .24, 3.96)
              + [(9.2, 5.02, 10.32, 4.12, .12), (13.22, 5.02, 12.08, 4.12, .12), (11.2, 6.4, 11.2, WR - .25, .13), (10.45, 5.2, 11.1, 6.3, .11), (11.95, 5.2, 11.3, 6.3, .11)])
        window('x', ge + .03, 11.2, 4.14, 1.10, .92, bars=(3, 2), level=.82, curtain=.2, wood=pane)
        for s in (-1, 1):
            zf = WZ + s * (D + .82 - WZ if s > 0 else WZ - 8.95)
            beam((W + .42 if s > 0 else W + .16, wing(zf) - .02, zf), (W + .42 if s > 0 else W + .16, WR + .06, WZ), .09, .26, barge, sag=.02)
    slope(10.1, W + .44, (WR + .04, WZ), (5.02, D + .82), 'roof_0', parts=1, mat=shingle, step=.42, seg=.85, sag=.03, cut=lambda x, t: WR + (5.02 - WR) * t < roof(x) - .25)
    with part('roof_0'):
        flat([(10.1, WR - .08, WZ), (E + .35, 4.94, D + .78), (W + .3, 4.94, D + .78), (W + .3, WR - .08, WZ)], shingle.tinted(.4, .33, .28))
        ridge((10.0, WR + .08, WZ), (W + .46, WR + .08, WZ), shingle.tinted(.72, .56, .46), sag=.03, r=.11)
        # ---- two dormers on the big slope
        for z, lv in ((2.35, .75), (6.25, .55)):
            x, w = 11.35, .70
            b_ = roof(x)
            flat([(x, b_, z + w), (x, b_, z - w), (x, b_ + 1.0, z - w), (x, b_ + 1.72, z), (x, b_ + 1.0, z + w)], cream)
            flat([(x, b_, z + w), (x, b_ + 1.0, z + w), (x - 1.35, b_ + 1.0, z + w)], cream)
            for s in (-1, 1):
                beam((x + .02, b_ - .05, z + s * w), (x + .02, b_ + 1.0, z + s * w), .12, .12, sag=0, up=(1, 0, 0))
                beam((x + .20, b_ + .82, z + s * (w + .20)), (x + .20, b_ + 1.80, z), .08, .17, barge, sag=0)
            window('x', x, z, b_ + .26, .76, .72, bars=(2, 2), level=lv, curtain=.3, wood=pane)
    for z in (2.35, 6.25):
        b_ = roof(11.35)
        slope(9.0, 11.62, (b_ + 1.84, z), (b_ + .86, z + .98), 'roof_0', parts=1, mat=shingle, step=.32, seg=.5, sag=0, cut=lambda x, t: b_ + 1.84 - .98 * t < roof(x) - .2)
        with part('roof_0'):
            ridge((9.0, b_ + 1.87, z), (11.62, b_ + 1.87, z), shingle.tinted(.72, .56, .46), sag=0, r=.09)
    with part('roof_0'):  # chimneys: the hearth's beside the ridge, the kitchen's lower down
        brick = STONE
        stone_block(HX - .55, 8.9, .35, HX + .55, 11.35, 1.35, brick, (.46, .28), .042, top=False, tone=UNEVEN)
        o.chimney(HX - .55, .35, HX + .55, 1.35, 11.3, 11.5, brick)
        stone_block(9.05, 7.8, .32, 9.80, 9.75, 1.02, brick, (.42, .26), .040, top=False, tone=UNEVEN)
        o.chimney(9.05, .32, 9.80, 1.02, 9.7, 9.9, brick)
    S.fx('chimney_smoke', (HX, 11.95, .85))
    S.fx('chimney_smoke', (9.42, 10.3, .67))


def preview_props(S):
    """What the game puts on the slots later, so the quick pictures are not of a closed inn."""
    with part('in_preview'):
        c.painted_fire(HX + .02, .10, 1.34, 1.0)
        for i, (x, h, z, _, n) in enumerate(TOPS):
            r = .24 if h < .5 else .46 if n > 1 else .27
            for j in range(2 if h < .5 else 2 + n):
                a = j * 6.283 / (2 + n) + R.uniform(-.4, .4)
                place(R.choice(['mug_full', 'mug_empty']), x + math.cos(a) * r, h, z + math.sin(a) * r * .8, R.uniform(0, 360))
            if n > 1:
                place(R.choice(['plate_pork', 'plate_chicken']), x + .22, h, z - .20, R.uniform(0, 360))
        for x in (7.9, 8.6, 9.3, 10.3):
            place(R.choice(['mug_full', 'mug_empty']), x, 1.165, 5.5 + R.uniform(-.15, .15), R.uniform(0, 360))


def make(plan, preview):
    S = Set('inn_coach', W, D, 1, seed=23, storey=H, height=11.5, types=['inn'], plan=plan, res=1536)
    S.info['since'] = 9  # only for the towns made for their buildings (layout version 9)
    S.info['waits'] = True  # no town takes it before the owner's yes; --samples=1 lets it stand
    S.focal = [HX, .8, 1.2]
    S.view = [6.6, .8, 6.6]
    S.skins = {'plaster': {}}
    S.wall(E, 0, W - 1, D - 1)     # the yard: seen, not walked
    S.wall(E - 1, 0, E - 1, D - 1)
    S.wall(4, 1, 5, 1)             # the hearth stands out into the room
    if plan == 'back':
        S.set_door(2, 0, (2, 1))
    else:
        S.set_door(6, 12, (6, 11))
    S.room('taproom', public=True)
    for r0, door in ROOMS:
        S.room('guest_room', (1, max(r0, 1), 2, min(r0 + 3, 11)))
        S.room_door((2, door), (3, door))
    S.room('kitchen', [[x, z] for x in (8, 9) for z in (1, 2, 3, 4)] + [[x, z] for x in (10, 11) for z in (3, 4)])
    S.room('storeroom', (10, 1, 11, 2))
    S.room_door((11, 5), (11, 4))  # the bar's swinging door
    S.room_door((9, 1), (10, 1))
    upto = os.environ.get('W3_UPTO', 'z')
    for k, step in zip('abcdefghijk', (floor_, walls, guest_rooms, hearth, bar, reception, seats, travellers, yard, front, above)):
        if k <= upto:
            step(S)
    if preview and upto > 'g':
        preview_props(S)
        with part('roof_preview'):
            c.painted_smoke(HX, 11.9, .85, 6.0)
    S.spill((2.7, .5, .5) if BACK else (6.5, .5, D - .5), 6.0)
    for x, _ in SOUTH:
        S.spill((x, .9, D + .45), 4.0, power=.9)
    S.spill((AX, .9, D + .5), 5.0, power=1.2)
    sun()
    return S


run(make)
