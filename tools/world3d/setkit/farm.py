"""What a farm has and a town has not: thatch, gables of boards, a churn, a cradle, hams, mats and cabbages. First used by sets/farmhouse_yard.py."""
import math
import numpy as np
from .core import M, R, add, part, span_of, solid
from .build import V3, beam, flat, lathe, obox, ridge, tube, unit
from .castle import spots
from .furniture import _turned
from .outside import foliage

BOARD, STRAW = M.oak.tinted(.86, .74, .62), M.thatch.tinted(1.06, .85, .62)


def thatch(x0, x1, top, foot, name, axis='x', hidden=None, sag=.08, thick=.24, seg=.62, mat=None, eave=True):
    """A slope of thatch: one thick, soft coat, not rows of slates; the courses are in the straw's own picture. The arguments are those of build.slope.
    hidden(a, t) -> True where another roof lies well over it: left out. Let two roofs run into each other, so that the valley has no gap."""
    mat = mat or STRAW
    top, foot = np.array(top, float), np.array(foot, float)
    L, sp, back = np.linalg.norm(foot - top), span_of(mat), axis == 'x' and foot[1] < top[1]
    n, m = max(2, round((x1 - x0) / seg)), max(3, round(L / seg))
    nrm = np.array((abs(foot[1] - top[1]), top[0] - foot[0])) / L * (1, -1 if back else 1)
    mid, half, flip = (x0 + x1) / 2, (x1 - x0) / 2, back or axis == 'z'
    v, f, uv = [], [], []

    def at(a, q):
        return (a, q[0], q[1]) if axis == 'x' else (q[1], q[0], a)
    for j in range(m + 1):
        t = j / m
        for i in range(n + 1):
            a = x0 + (x1 - x0) * i / n
            lump = R.uniform(-.018, .018) if 0 < i < n else 0
            q = top + (foot - top) * t + nrm * (lump - .05 * (j == m))
            q[0] -= sag * (1 - ((a - mid) / half) ** 2)
            v.append(at(a, q))
    for j in range(m):
        for i in range(n):
            if hidden and all(hidden(x0 + (x1 - x0) * (i + p) / n, (j + q) / m) for p in (0, 1) for q in (0, 1)):
                continue
            w = j * (n + 1) + i
            g = [w + n + 1, w + n + 2, w + 1, w]
            e = [((x0 + (x1 - x0) * (i + p) / n) / sp, -(j + q) / m * L / sp) for p, q in ((0, 1), (1, 1), (1, 0), (0, 0))]
            f.append(g[::-1] if flip else g), uv.append(e[::-1] if flip else e)
    with part(name):
        add(v, f, [q for e in uv for q in e], solid(mat), True)
        if eave:                                       # the cut ends of the straw
            for i in range(n):
                if hidden and hidden(x0 + (x1 - x0) * (i + .5) / n, 1.0):
                    continue
                a, b = np.array(v[m * (n + 1) + i]), np.array(v[m * (n + 1) + i + 1])
                d = np.array(at(0, -nrm * thick * .9 - (foot - top) / L * .05))
                ring = [a + d, b + d, b, a]
                flat([tuple(q) for q in (ring[::-1] if flip else ring)], mat.tinted(.74, .70, .66))


def verge(p, q, d=.13):
    """The cut edge of the thatch along a gable: a thick rounded bundle."""
    mid = [tuple(p[i] + (q[i] - p[i]) * t for i in range(3)) for t in (0, .5, 1)]
    tube(mid, d, STRAW.tinted(.86, .82, .76), 7)


def thatch_ridge(p, q, r=.19):
    """The ridge of a thatch: a saddle of straw held by crossed hazel rods."""
    ridge(p, q, STRAW.tinted(1.12, 1.06, .95), sag=.05, r=r)
    n = max(3, round(math.dist(p, q) / .62))
    along_x = abs(q[0] - p[0]) > abs(q[2] - p[2])
    rod = M.bark.tinted(.9, .72, .5)
    for i in range(n):
        a = [p[j] + (q[j] - p[j]) * i / n for j in range(3)]
        b = [p[j] + (q[j] - p[j]) * (i + 1) / n for j in range(3)]
        e = r * 1.15
        for g, h in ((a, b), (b, a)):
            pt = (g[0], g[1] - e * .1, g[2] + e), (h[0], h[1] - e * .95, h[2] + e * 1.5)
            if not along_x:
                pt = (g[0] + e, g[1] - e * .1, g[2]), (h[0] + e * 1.5, h[1] - e * .95, h[2])
            tube(pt, .016, rod, 3)


def boards(ax, at, a, b, H, top, mid, tie):
    """A gable of upright boards, no two quite in line. top(u): its height at u; mid: where its point is; H: its foot; tie: the height of the beam across it over H."""
    put, out = spots(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    ring = [put(a, H - .05, -.05), put(b, H - .05, -.05), put(b, top(b), -.05), put(mid, top(mid), -.05), put(a, top(a), -.05)]
    flat(ring if ax == 'z' else ring[::-1], M.beam.tinted(.5, .45, .4))
    n = round((b - a) / .27)
    for i in range(n):
        u, w = a + (b - a) * (i + .5) / n, (b - a) / n
        beam(put(u, H + .05, R.uniform(-.012, .012)), put(u, min(top(u - w / 2), top(u + w / 2)) - .02, R.uniform(-.012, .012)), w - .018, .05, BOARD.tinted(*[t * v for v in [R.choice((.82, .92, 1.0, 1.10))] for t in BOARD.tint]), sag=0, up=out, segs=1)
    beam(put(a - .06, H + .02, .03), put(b + .06, H + .02, .03), .24, .24, M.beam)
    y = H + tie
    span = [u for u in (a + (b - a) * q / 60 for q in range(61)) if top(u) > y + .1]
    beam(put(span[0], y, .04), put(span[-1], y, .04), .12, .16, M.beam, sag=0)


def churn(x, h, z, s=1.0):
    """A butter churn: a tall narrow tub with iron hoops, its lid and the pole."""
    wood = M.oak.tinted(1.0, .82, .62)
    r = lambda y: .185 - .05 * y / .72
    lathe([(r(0), 0), (r(.72), .72)], (x, h, z), wood, 11, cap=False) if s == 1 else lathe([(r(0) * s, 0), (r(.72) * s, .72 * s)], (x, h, z), wood, 11, cap=False)
    for y in (.10, .38, .64):
        lathe([((r(y) + .012) * s, (y - .022) * s), ((r(y) + .010) * s, (y + .022) * s)], (x, h, z), M.iron, 11, cap=False)
    lathe([(.165 * s, .72 * s), (.165 * s, .765 * s), (.05 * s, .785 * s), (0, .785 * s)], (x, h, z), wood.tinted(.75, .62, .47), 11, cap=False)
    beam((x, h + .76 * s, z), (x + .02, h + 1.22 * s, z + .015), .034, .034, wood, sag=0)


def cradle(S, x, h, z, turn=0):
    """A cradle on rockers: arched ends of slats between posts with knobs, a pillow and a quilt that hangs over its sides."""
    wood = M.oak.tinted(1.08, .82, .60)
    dark = wood.tinted(.78, .72, .68)
    p = _turned(x, h, z, turn)
    for v, high in ((-.40, .56), (.40, .30)):
        tube([p(-.34 + .68 * i / 8, .025 + .13 * (abs(i - 4) / 4) ** 2, v) for i in range(9)], .028, dark, 5)
        for s in (-1, 1):                              # posts
            beam(p(s * .20, .05, v), p(s * .27, .20 + high, v), .05, .05, dark, sag=0)
            lathe([(0, 0), (.030, .012), (.040, .04), (.026, .07), (0, .08)], p(s * .27, .20 + high, v), wood, 7)
        for i in range(5):                             # slats under an arch
            u = (i - 2) / 2
            beam(p(u * .16, .13, v), p(u * .20, .20 + high + .13 * (1 - u * u) - .02, v), .082, .022, wood.tinted(*[R.uniform(.9, 1.08)] * 3), sag=0, up=unit(np.array(p(0, 0, 1)) - np.array(p(0, 0, 0))))
        tube([p(-.27 + .54 * i / 8, .20 + high + .15 * (1 - (i / 4 - 1) ** 2) - .02, v) for i in range(9)], .024, dark, 5)
    for s in (-1, 1):                                  # leaning sides of two boards and a rail
        for k, (y, u) in enumerate(((.20, .205), (.32, .235))):
            beam(p(s * u, y, -.40), p(s * u, y, .40), .022, .115, wood.tinted(*[(.92, 1.05)[k]] * 3), sag=0)
        beam(p(s * .262, .41, -.40), p(s * .262, .41, .40), .045, .04, dark, sag=0)
    linen, quilt = M.cloth.tinted(1.15, 1.08, .95), (M.cloth.tinted(.34, .55, 1.15), M.cloth.tinted(1.15, .98, .70))
    obox(p(0, .27, 0), (.40, .14, .76), linen, ry=turn)
    lathe([(0, 0), (.13, .02), (.16, .06), (.11, .10), (0, .115)], p(0, .335, -.27), linen, 10, squash=.7)
    n, m = 6, 7                                        # the quilt: patches over a soft bulge
    top = lambda u, v: .405 + .07 * (1 - u * u) + .012 * math.sin(v * 21) - (.10 if abs(u) > .99 else 0)
    for a in range(n):
        for b in range(m):
            q = []
            for e, g in ((a, b + 1), (a + 1, b + 1), (a + 1, b), (a, b)):
                u, v = e / n * 2 - 1, -.12 + .50 * g / m
                q.append(p(u * (.285 if abs(u) > .99 else .27), top(u, v), v))
            flat(q, quilt[(a + b) % 2])


def mat(x, z, w, d, h=.014):
    """A mat of plaited straw: broad strips with a cord round them."""
    n = max(3, round(d / .19))
    for i in range(n):
        v = z - d / 2 + d * (i + .5) / n
        obox((x, h, v), (w + R.uniform(-.03, .03), .018, d / n - .012), M.straw.tinted(*[R.uniform(.72, .90)] * 2, .62), grain='x')
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        tube([(x + a[0] * w / 2, h + .01, z + a[1] * d / 2), (x + b[0] * w / 2, h + .01, z + b[1] * d / 2)], .022, M.rope.tinted(.7, .58, .42), 4)


def ham(x, h, z):
    """A ham in its net."""
    tube([(x, h, z), (x, h - .18, z)], .008, M.rope, 3)
    lathe([(0, 0), (.075, .05), (.10, .15), (.07, .27), (.025, .36), (0, .37)], (x, h - .52, z), M.leather.tinted(1.0, .55, .40), 8)


def cabbage(x, h, z, s=1.0, red=False):
    leaf = M.leaves.tinted(.95, .62, .95) if red else M.leaves.tinted(1.0, 1.15, .72)
    foliage(x, h + .07 * s, z, .17 * s, 15, leaf, .62, .115)


# --- the barn (sets/barn_porch.py) -----------------------------------------------------------------------

def board_wall(ax, at, a, b, y0, y1, wood=None, wide=.27, rails=(), posts=(), gaps=(), back=True):
    """A wall of upright boards, no two quite in line, on a frame: rails at heights, posts at places. gaps: (from, to, low, high) openings."""
    wood, put, out = wood or BOARD, spots(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    n = max(1, round((b - a) / wide))
    w = (b - a) / n
    if back:
        ring = [put(a, y0, -.05), put(b, y0, -.05), put(b, y1, -.05), put(a, y1, -.05)]
        flat(ring if ax == 'z' else ring[::-1], M.beam.tinted(.42, .38, .34))
    for i in range(n):
        u, runs = a + w * (i + .5), [(y0, y1)]
        for p, q, lo, hi in gaps:
            if p < u < q:
                runs = [(y0, lo), (hi, y1)]
        t = R.choice((.80, .90, 1.0, 1.10))
        for lo, hi in runs:
            if hi - lo > .06:
                e = R.uniform(-.014, .014)
                beam(put(u, lo, e), put(u, hi - R.uniform(0, .02), e + R.uniform(-.008, .008)), w - .02, .05, wood.tinted(*[v * t for v in wood.tint]), sag=0, up=out, segs=1)
    for y in rails:
        beam(put(a, y, .07), put(b, y, .07), .12, .15, M.beam, sag=0)
    for u in posts:
        beam(put(u, y0, .05), put(u, y1, .05), .20, .18, M.beam, sag=0, up=out)


def great_door(x0, x1, z, high, wood=None):
    """The two leaves of a barn door in a wall that looks south: boards in a frame with a cross, long iron hinges, a bar."""
    wood = wood or M.oak.tinted(.96, .70, .50)
    dark, mid = wood.tinted(*[v * .66 for v in wood.tint]), (x0 + x1) / 2
    for a, b, s in ((x0, mid - .015, 1), (mid + .015, x1, -1)):
        n = max(4, round((b - a) / .24))
        for i in range(n):
            t, u = R.choice((.84, .93, 1.0, 1.07)), a + (b - a) * (i + .5) / n
            beam((u, .04, z), (u, high - .01, z), (b - a) / n - .014, .06, wood.tinted(*[v * t for v in wood.tint]), sag=0, up=(0, 0, 1), segs=1)
        f = z + .06
        for y in (.18, high * .5, high - .14):
            beam((a + .02, y, f), (b - .02, y, f), .07, .17, dark, sag=0)
        for u in (a + .09, b - .09):
            beam((u, .05, f), (u, high - .03, f), .16, .07, dark, sag=0, up=(0, 0, 1))
        lo, hi = high * .5 + .06, high - .22
        for p, q in (((a + .15, .26), (b - .15, high * .5 - .06)), ((a + .15, hi), (b - .15, lo))):
            p, q = (p, q) if s > 0 else ((a + b - p[0], p[1]), (a + b - q[0], q[1]))
            beam((p[0], p[1], f + .004), (q[0], q[1], f + .004), .06, .13, dark, sag=0)
        hinge = a if s > 0 else b
        for y in (.18, high - .14):
            obox((hinge + s * .46, y, f + .045), (.92, .055, .018), M.iron)
            lathe([(0, 0), (.05, 0), (.05, .02), (0, .02)], (hinge + s * .92, y, f + .035), M.iron, 7, rx=90)
        tube([(mid + (-s) * .16, high * .42, f + .05), (mid + (-s) * .16, high * .42 + .05, f + .12), (mid + (-s) * .16, high * .42 + .25, f + .12), (mid + (-s) * .16, high * .42 + .30, f + .05)], .017, M.iron, 4)


def litter(x, z, w, d, h=.015, n=26, mat=None):
    """Loose straw on the floor: a ragged patch and single stalks that stick out of it."""
    mat, m = mat or M.straw.tinted(1.0, .84, .56), 22
    ring = [(x + math.cos(6.283 * i / m) * w / 2 * R.uniform(.70, 1.12), h + R.uniform(0, .012), z - math.sin(6.283 * i / m) * d / 2 * R.uniform(.80, 1.08)) for i in range(m)]
    for i in range(m):
        flat([(x, h + .05, z), ring[i], ring[(i + 1) % m]], mat)
    for _ in range(n):
        a, r, t = R.uniform(0, 6.283), R.uniform(.55, 1.12), R.uniform(0, 3.14)
        p = (x + math.cos(a) * w / 2 * r, h + .025, z + math.sin(a) * d / 2 * r)
        s = R.uniform(.09, .20)
        beam((p[0] - math.cos(t) * s, p[1], p[2] - math.sin(t) * s), (p[0] + math.cos(t) * s, p[1] + R.uniform(0, .05), p[2] + math.sin(t) * s), .018, .012, mat.tinted(*[v * R.uniform(.85, 1.15) for v in mat.tint]), sag=0, segs=1, ends=False)


def stall_side(x0, x1, z, high=1.42, low=1.12):
    """The side of a horse's stall: boards that sink from the wall to a round post, a worn rail on top."""
    n, wood = 4, M.oak.tinted(.84, .66, .50)
    beam((x0 + .06, 0, z), (x0 + .06, high + .12, z), .14, .14, M.beam, sag=0)
    lathe([(.095, 0), (.085, low + .16), (.105, low + .20), (.085, low + .28), (0, low + .31)], (x1, 0, z), M.oak.tinted(.70, .54, .42), 9)
    for i in range(n):
        y = .16 + i * .27
        beam((x0 + .1, y * high / low, z), (x1 - .06, y, z), .05, .235, wood.tinted(*[v * R.uniform(.86, 1.10) for v in wood.tint]), sag=0, segs=1)
    beam((x0 + .05, high + .04, z), (x1 - .02, low + .06, z), .13, .09, M.oak.tinted(.62, .48, .38), sag=.02)


def hay_rack(z0, z1, x, h=1.05):
    """A rack of poles on a west wall, full of hay. x: the wall's face."""
    wood = M.oak.tinted(.72, .56, .44)
    for y, d in ((h, .08), (h + .52, .40)):
        beam((x + d, y, z0), (x + d, y, z1), .06, .06, wood, sag=0)
    n = max(4, round((z1 - z0) / .17))
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        beam((x + .08, h, z), (x + .40, h + .52, z), .03, .03, wood, sag=0, segs=1)
    hay = M.hay.tinted(1.05, .92, .66)
    m, L = 8, z1 - z0
    for i in range(m):
        a, b = z0 + L * i / m, z0 + L * (i + 1) / m
        ha, hb = (h + .58 + .16 * math.sin(3.14 * (.08 + .84 * j / m)) for j in (i, i + 1))
        flat([(x + .09, h + .04, b), (x + .09, h + .04, a), (x + .37, h + .50, a), (x + .37, h + .50, b)][::-1], hay.tinted(*[v * .85 for v in hay.tint]))
        flat([(x + .38, h + .50, b), (x + .38, h + .50, a), (x + .22, ha, a), (x + .22, hb, b)], hay)
        flat([(x + .22, hb, b), (x + .22, ha, a), (x + .02, ha - .05, a), (x + .02, hb - .05, b)], hay)


def rail_fence(points, h=0.0, high=.92):
    """Posts and two split rails along the points (x, z)."""
    wood = M.bark.tinted(1.25, .98, .78)
    for a, b in zip(points, points[1:]):
        for y in (.42, .80):
            beam((a[0], h + y + R.uniform(-.03, .03), a[1]), (b[0], h + y + R.uniform(-.03, .03), b[1]), .06, .10, wood, sag=.02)
    for x, z in points:
        beam((x, h - .1, z), (x + R.uniform(-.02, .02), h + high, z), .12, .12, wood.tinted(.85, .82, .8), sag=0)


def plough(x, z, turn=0):
    """A wooden plough with an iron share: beam, two handles, mould board, coulter, a small wheel. It lies along x, the share to the east."""
    wood, dark, iron = M.oak.tinted(.98, .74, .54), M.oak.tinted(.70, .54, .42), M.iron
    a, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p = lambda u, y, v: (x + u * a + v * s, y, z - u * s + v * a)
    beam(p(-.35, .40, 0), p(1.10, .52, 0), .10, .11, wood, sag=-.02)                         # the beam
    beam(p(-.42, .06, 0), p(.42, .06, 0), .11, .10, dark, sag=0)                              # the sole
    beam(p(-.10, .08, 0), p(.02, .44, 0), .08, .09, dark, sag=0)
    for v in (-1, 1):
        tube([p(-.30, .10, v * .04), p(-.55, .48, v * .16), p(-.86, .86, v * .25), p(-1.06, .92, v * .26)], .032, wood, 6)
    beam(p(-.62, .56, -.20), p(-.62, .56, .20), .04, .04, dark, sag=0)
    tip, heel, top = p(.74, .02, 0), p(.30, .02, .22), p(.22, .36, .06)                       # share and mould board
    back = p(-.12, .34, .30)
    low = p(-.10, .06, .26)
    flat([tip, heel, top][::-1], iron), flat([tip, heel, top], iron), flat([heel, low, back, top], dark), flat([heel, low, back, top][::-1], dark)
    flat([tip, p(.30, .02, -.05), top], iron), flat([tip, p(.30, .02, -.05), top][::-1], iron)
    beam(p(.52, .54, 0), p(.60, .06, 0), .025, .06, iron, sag=0)                              # the coulter
    r, n = .20, 10
    hub = p(1.04, r, .09)
    rim = [p(1.04 + r * math.cos(6.283 * i / n), r + r * .95 * math.sin(6.283 * i / n), .09) for i in range(n + 1)]
    tube(rim, .024, dark, 4), beam(p(1.04, r, -.04), p(1.04, r, .16), .05, .05, iron, sag=0), beam(p(1.04, r, .02), p(1.04, .52, .02), .05, .05, dark, sag=0)
    for i in range(0, n, 2):
        beam(hub, rim[i], .025, .025, dark, sag=0, segs=1, ends=False)


def hay_fork(foot, head):
    """A fork of ash wood with two iron tines, from its foot to its head."""
    v = [h - q for q, h in zip(foot, head)]
    L = math.sqrt(sum(q * q for q in v))
    d = [q / L for q in v]
    side = (d[1], -d[0], 0) if abs(d[2]) < .9 else (1, 0, 0)
    n = math.sqrt(sum(q * q for q in side))
    side = [q / n for q in side]
    at = lambda t, w: tuple(foot[i] + d[i] * t + side[i] * w for i in range(3))
    tube([at(0, 0), at(L - .34, 0)], .021, M.oak.tinted(1.15, .88, .62), 5)
    for w in (-1, 1):
        tube([at(L - .36, 0), at(L - .28, w * .075), at(L - .12, w * .085), at(L, w * .07)], .011, M.iron, 4)


def scythe(x, z, y=1.0):
    """A scythe hung on a wall that looks south: the bent pole, two grips, the long blade above."""
    pole = M.oak.tinted(1.10, .84, .60)
    tube([(x - .06, y - .60, z), (x + .02, y - .15, z), (x - .02, y + .35, z), (x + .08, y + .86, z)], .021, pole, 5)
    for q in (-.18, .22):
        tube([(x, y + q, z), (x + .02, y + q + .02, z + .13)], .017, pole, 4)
    m, top, bot = 6, [], []
    for i in range(m + 1):
        t = i / m
        top.append((x + .08 - .72 * t, y + .88 - .20 * t * t, z + .02)), bot.append((x + .08 - .72 * t, y + .88 - .20 * t * t - .085 * (1 - t) ** .6, z + .02))
    for i in range(m):
        flat([bot[i + 1], bot[i], top[i], top[i + 1]], M.iron.tinted(1.5, 1.5, 1.5))


def hurdle(a, b, high=.92):
    """A hurdle of woven hazel."""
    wood, n = M.bark.tinted(1.35, 1.02, .74), 5
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    for x, z in pts:
        beam((x, 0, z), (x, high + R.uniform(-.03, .06), z), .042, .042, wood, sag=0, segs=1)
    along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
    for j in range(9):
        y, t = .10 + j * (high - .16) / 8, R.uniform(.82, 1.08)
        tube([(x + (0 if along_x else (.032 if (i + j) % 2 else -.032)), y + R.uniform(-.008, .008), z + ((.032 if (i + j) % 2 else -.032) if along_x else 0)) for i, (x, z) in enumerate(pts)], .034, wood.tinted(*[v * t for v in wood.tint]), 4)


LOG = M.oak.tinted(1.02, .76, .54)


def log_wall(ax, at, a, b, y0, y1, wood=None, wide=.29, rails=(), posts=(), gaps=(), back=True, crossed=True):
    """A wall of round logs laid tight, as in the approved kit's log houses: at its ends they cross in turn and show their sawn faces. Arguments as in board_wall."""
    wood, put = wood or LOG, spots(ax, at)
    n = max(1, round((y1 - y0) / wide))
    r = (y1 - y0) / n * .53
    if back:
        marks = sorted({a, b} | {v for g in gaps for v in g[:2]})
        for p, q in zip(marks, marks[1:]):
            parts = [(y0, y1)]
            for g in gaps:
                if g[0] - .01 < p and q < g[1] + .01:
                    parts = [(y0, g[2]), (g[3], y1)]
            for lo, hi in parts:
                if hi - lo > .02:
                    ring = [put(p, lo, -.10), put(q, lo, -.10), put(q, hi, -.10), put(p, hi, -.10)]
                    flat(ring if ax == 'z' else ring[::-1], M.mortar.tinted(.62, .52, .42))
    for i in range(n):
        y, s, e = y0 + (y1 - y0) * (i + .5) / n, R.uniform(.80, 1.08), (.17 if i % 2 else .03) if crossed else 0
        runs = [(a - e, b + e)]
        for p, q, lo, hi in gaps:
            if lo - .08 < y < hi + .08:
                runs = [w for u, v in runs for w in (((u, min(v, p)), (max(u, q), v)) if p < v and q > u else ((u, v),)) if w[1] - w[0] > .06]
        for u, v in runs:
            tube([put(u, y, -.06), put((u + v) / 2, y + R.uniform(-.012, .012), -.05), put(v, y, -.06)][::1 if ax == 'z' else -1], r, wood.tinted(*[t * s for t in wood.tint]), 7)
            if crossed and v > b:
                x, h, z = put(v + .004, y, -.06)
                ring = [(x + (0 if ax == 'z' else r * math.cos(w)), h + r * math.sin(w), z - (r * math.cos(w) if ax == 'z' else 0)) for w in (math.tau * j / 7 for j in range(7))]
                flat(ring if ax == 'z' else ring[::-1], M.oak.tinted(1.35, 1.08, .80))
    for u in posts:
        beam(put(u, y0, .06), put(u, y1, .06), .20, .18, M.beam, sag=0, up=(0, 0, 1) if ax == 'z' else (1, 0, 0))


def stone_wall(ax, at, a, b, y0, y1, wood=None, wide=.27, rails=(), posts=(), gaps=(), back=True, size=(.46, .25)):
    """A wall of field stones with the arguments of board_wall, so that a barn's walls can be laid in stone. wood: its stone."""
    from .castle import DARK
    from .build import stones
    mat, put = wood or M.fieldstone.tinted(1.42, 1.27, 1.06), spots(ax, at)
    way = (lambda u: a + u) if ax == 'z' else (lambda u: b - u)
    hole = (lambda u, v: any(p < way(u) < q and lo < y0 + v < hi for p, q, lo, hi in gaps)) if gaps else None
    stones(put(a, y0) if ax == 'z' else put(b, y0), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, y1 - y0, mat, size, .05, mortar=DARK, hole=hole)
    for y in rails:
        beam(put(a, y, .05), put(b, y, .05), .12, .15, M.beam, sag=0)


def framed(ax, at, a, b, H, top, mid, tie, wall=None):
    """A gable of timbers and lime, as on the taverns, with the arguments of boards(): so a roof's gables change their dress."""
    put, up = spots(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    us = sorted({a, b, mid})
    ring = [put(a, H - .05), put(b, H - .05)] + [put(u, top(u)) for u in reversed(us)]
    flat(ring if ax == 'z' else ring[::-1], wall or M.plaster)
    beam(put(a - .06, H + .02, .04), put(b + .06, H + .02, .04), .26, .26, M.beam, sag=0)
    y = H + tie
    span = [u for u in (a + (b - a) * q / 60 for q in range(61)) if top(u) > y + .1]
    beam(put(span[0], y, .04), put(span[-1], y, .04), .16, .18, M.beam, sag=0)
    n = max(4, 2 * round((b - a) / 2.6))
    for i in range(n + 1):
        u = min(max(a + (b - a) * i / n, a + .1), b - .1)
        if abs(u - mid) > .3 and min(top(u), y) > H + .3:
            beam(put(u, H, .03), put(u, min(top(u), y), .03), .16, .15, M.beam, sag=0, up=up)
    beam(put(mid, y, .03), put(mid, top(mid) - .1, .03), .16, .15, M.beam, sag=0, up=up)
    w, one = (b - a) / n, 1 if n < 6 else 0                     # a narrow gable has its window in the middle bays: the brace goes one bay out
    for s in (-1, 1):
        for p, q in (((mid + s * (n / 2 - 1 + one * .92) * w, H + .2), (mid + s * (n / 2 - 2 + one) * w, y - .15)), ((mid + s * w * .95, y + .12), (mid + s * .12, y + (top(mid) - y) * .55))):
            if min(top(p[0]), top(q[0])) > max(p[1], q[1]):
                beam(put(p[0], p[1], .02), put(q[0], q[1], .02), .13, .13, M.beam)


def lime_wall(ax, at, a, b, y0, y1, wood=None, wide=.27, rails=(), posts=(), gaps=(), back=True, wall=None, timbers=True):
    """A wall of timbers and lime with the arguments of board_wall. gaps are windows: no post crosses them. wall: its lime."""
    from .build import plaster, timber_wall
    if not timbers:
        return plaster(ax, at + .02, a, b, y0, y1, wall or M.plaster, holes=gaps)
    n = max(1, round((b - a) / 1.3))
    us = [min(max(a + (b - a) * i / n, a + .1), b - .1) for i in range(n + 1)]
    free = lambda u: not any(p - .12 < u < q + .12 for p, q, _, _ in gaps)
    us = sorted({u for u in us if free(u)} | {v for p, q, _, _ in gaps for v in (p - .16, q + .16) if a < v < b})
    slant = [(p + .1, y0 + .25, q - .1, y1 - .28) if i % 2 else (p + .1, y1 - .28, q - .1, y0 + .25) for i, (p, q) in enumerate(zip(us, us[1:])) if q - p > .7 and free((p + q) / 2)]
    timber_wall(ax, at - .02, a, b, y0, y1, posts=us, wall=wall or M.plaster, braces=slant, holes=gaps)
