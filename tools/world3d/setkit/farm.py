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
