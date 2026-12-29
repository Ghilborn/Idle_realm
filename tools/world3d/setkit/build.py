"""Walls, timber, stone, floors and roofs. All in game axes: x along the street, h up, z towards the street.
Everything is a little wrong on purpose: beams sag, stones differ, boards end where they like."""
import math
import numpy as np
from .core import PANE, M, Surface, add, glow, lamp, solid, span_of, R, CANDLE

V3 = lambda *a: np.array(a, float)
unit = lambda v: v / np.linalg.norm(v)


def turned(ry=0, rx=0, rz=0):
    """Rotation in degrees: ry about up (seen from above anticlockwise), then rx, rz tilts."""
    a, b, c = (math.radians(v) for v in (ry, rx, rz))
    Y = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


def noise1(n, amount):
    a = np.array([R.uniform(-1, 1) for _ in range(n)])
    return a * amount


# ---- timber --------------------------------------------------------------------------------------------------------------
def beam(p, q, w=.2, h=.2, mat=None, sag=.012, chamfer=.022, segs=None, up=(0, 1, 0), ends=True):
    """A hewn timber from p to q, w across and h high, with chipped edges and a slight bend. Sizes under 0.07 get plain edges."""
    mat = mat or M.beam
    p, q, up = V3(*p), V3(*q), V3(*up)
    L = np.linalg.norm(q - p)
    x = unit(q - p)
    if abs(x @ up) > .95:
        up = V3(0, 0, 1) if abs(x[2]) < .95 else V3(1, 0, 0)
    side = unit(np.cross(x, up))
    y = np.cross(side, x)
    if min(w, h) < .07 or L < .4:
        prof = np.array([(-h / 2, w / 2), (h / 2, w / 2), (h / 2, -w / 2), (-h / 2, -w / 2)])
        segs = segs or 1
    else:
        c = min(chamfer, w * .3, h * .3)
        a, b = h / 2, w / 2
        prof = np.array([(-a + c, b), (a - c, b), (a, b - c), (a, -b + c), (a - c, -b), (-a + c, -b), (-a, -b + c), (-a, b - c)])
        segs = segs or max(1, min(5, round(L / 1.1)))
    k = len(prof)
    t = np.linspace(0, 1, segs + 1)
    down = -sag * L / 2 * np.sin(np.pi * t) * R.uniform(.4, 1) if segs > 1 else 0 * t
    wob = noise1(segs + 1, .008 if segs > 1 else 0)
    fat = 1 + noise1(segs + 1, .05 if segs > 1 else 0)
    v = np.concatenate([p + x * L * a + y * (d + prof[:, :1] * f) + side * (b + prof[:, 1:] * f) for a, d, b, f in zip(t, down, wob, fat)])
    m, sp, ou, ov = solid(mat), span_of(mat), R.random(), R.random()
    edge = np.concatenate([[0], np.cumsum(np.linalg.norm(prof - np.roll(prof, -1, 0), axis=1))])
    faces, uv = [], []
    for s in range(segs):
        for i in range(k):
            j = (i + 1) % k
            faces.append([s * k + i, (s + 1) * k + i, (s + 1) * k + j, s * k + j])
            u0, u1, v0, v1 = t[s] * L / sp + ou, t[s + 1] * L / sp + ou, edge[i] / sp + ov, edge[i + 1] / sp + ov
            uv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if ends:
        for base, order in ((0, range(k)), (segs * k, range(k - 1, -1, -1))):
            faces.append([base + i for i in order])
            uv += [(prof[i][0] / sp * .5 + ou, prof[i][1] / sp + ov) for i in order]
    add(v, faces, uv, m)


def box(x0, h0, z0, x1, h1, z1, mat, grain=None):
    """A plain box between two corners. The grain runs along its longest side."""
    obox(((x0 + x1) / 2, (h0 + h1) / 2, (z0 + z1) / 2), (x1 - x0, h1 - h0, z1 - z0), mat, grain=grain)


def obox(at, size, mat, ry=0, rx=0, rz=0, grain=None, taper=1.0):
    """A box round a point, turned. taper: how wide the top is against the foot."""
    s = np.array(size, float) / 2
    c = np.array([(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)], float)
    v = c * s
    v[c[:, 1] > 0] *= (taper, 1, taper)
    m, sp = solid(mat), span_of(mat)
    g = {'x': 0, 'h': 1, 'z': 2}[grain] if grain else int(np.argmax(s))
    faces, uv = [], []
    o = (R.random(), R.random())
    for ax in range(3):
        for sg in (-1, 1):
            a, b = [i for i in range(3) if i != ax]
            idx = [i for i in range(8) if c[i][ax] == sg]
            order = sorted(idx, key=lambda i: math.atan2(c[i][b], c[i][a]))
            q = v[order]
            if np.cross(q[1] - q[0], q[2] - q[0])[ax] * sg < 0:
                order.reverse()
            faces.append(order)
            along, across = (a, b) if a == g else (b, a) if b == g else (a, b)
            uv += [(v[i][along] / sp + o[0], v[i][across] / sp + o[1]) for i in order]
    add(v @ turned(ry, rx, rz).T + np.array(at, float), faces, uv, m)


def flat(points, mat, shift=(0, 0)):
    """One flat polygon, corners anticlockwise seen from the front; the picture lies upright on it."""
    q = np.array(points, float)
    n = unit(sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1)))
    right = unit(np.cross((0, 1, 0), n)) if abs(n[1]) < .95 else V3(1, 0, 0)
    up = np.cross(n, right)
    sp = span_of(mat)
    add(q, [list(range(len(q)))], [(p @ right / sp + shift[0], p @ up / sp + shift[1]) for p in q], solid(mat))


def lathe(profile, at, mat, seg=12, ry=0, rx=0, rz=0, grain='h', smooth=True, squash=1.0, cap=True):
    """Turned things. profile: (radius, height) from the foot up."""
    pr = np.array(profile, float)
    a = np.arange(seg) * 2 * np.pi / seg
    v = np.concatenate([np.stack([r * np.cos(a), np.full(seg, h), -r * np.sin(a) * squash], axis=1) for r, h in pr])
    m, sp = solid(mat), span_of(mat)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]) / sp
    rm, o = pr[:, 0].max(), (R.random(), R.random())
    faces, uv = [], []
    for i in range(len(pr) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append([i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k])
            u0, u1 = k / seg * 2 * np.pi * rm / sp, (k + 1) / seg * 2 * np.pi * rm / sp
            q = [(u0, way[i]), (u1, way[i]), (u1, way[i + 1]), (u0, way[i + 1])]
            uv += [((b, a) if grain == 'h' else (a, b)) for a, b in q]
    if cap and pr[-1][0] > .004:
        faces.append([(len(pr) - 1) * seg + k for k in range(seg)])
        uv += [(pr[-1][0] * math.cos(t) / sp + o[0], pr[-1][0] * math.sin(t) / sp + o[1]) for t in a]
    add(v @ turned(ry, rx, rz).T + np.array(at, float), faces, uv, m, smooth)


def tube(points, r, mat, seg=5, smooth=True):
    """Rope, cable, twig, chain."""
    pts = np.array(points, float)
    rings = []
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        a = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)))
        b = np.cross(d, a)
        rr = r[i] if hasattr(r, '__len__') else r
        rings.append([p + rr * (a * math.cos(t) + b * math.sin(t)) for t in np.arange(seg) * 2 * np.pi / seg])
    sp = span_of(mat)
    faces, uv, L = [], [], 0
    for i in range(len(pts) - 1):
        step = np.linalg.norm(pts[i + 1] - pts[i]) / sp
        for k in range(seg):
            j = (k + 1) % seg
            faces.append([i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j, i * seg + j][::-1])
            uv += [(L, j / seg * .3), (L + step, j / seg * .3), (L + step, k / seg * .3), (L, k / seg * .3)]
        L += step
    add(np.concatenate(rings), faces, uv, solid(mat), smooth)


# ---- stone ---------------------------------------------------------------------------------------------------------------
def rock(at, size, mat=None, ry=None):
    """A boulder or loose stone: a pillow with uneven corners."""
    mat = mat or M.mortar
    s = np.array(size if hasattr(size, '__len__') else (size,) * 3, float) / 2
    c = np.array([(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)], float)
    mid = np.array([(-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1)], float)
    v = np.concatenate([c * [[R.uniform(.62, .86) for _ in range(3)] for _ in c], mid * [[R.uniform(.92, 1.08)] * 3 for _ in mid]]) * s
    faces, uv, sp, o = [], [], span_of(mat), (R.random(), R.random())
    for k, n in enumerate(mid):
        ax = int(np.argmax(np.abs(n)))
        a, b = [i for i in range(3) if i != ax]
        ring = sorted([i for i in range(8) if c[i][ax] == n[ax]], key=lambda i: math.atan2(c[i][b], c[i][a]))
        if np.cross(c[ring[1]] - c[ring[0]], c[ring[2]] - c[ring[0]])[ax] * n[ax] < 0:
            ring.reverse()
        for i in range(4):
            t = [ring[i], ring[(i + 1) % 4], 8 + k]
            faces.append(t)
            uv += [(v[j][a] / sp + o[0], v[j][b] / sp + o[1]) for j in t]
    add(v @ turned(R.uniform(0, 360) if ry is None else ry).T + np.array(at, float), faces, uv, solid(mat), True)


def stones(origin, right, up, W, H, mat=None, size=(.34, .2), depth=.05, joint=.022, mortar=None, hole=None, skew=.03, back=True, tone=None):
    """A face of real stones in courses: origin is its lower left corner seen from the front, right and up its directions.
    tone(u, v) darkens single stones (soot); hole(u, v) -> True leaves a stone out (fire openings, arches). Also paving: up = away from the viewer."""
    mat = mat or M.fieldstone
    o, r, u = V3(*origin), unit(V3(*right)), unit(V3(*up))
    n = np.cross(r, u)
    if back:
        q = [o, o + r * W, o + r * W + u * H, o + u * H]
        if hole is None:
            flat(q, mortar or M.mortar.tinted(.42, .38, .34))
        else:  # the mortar goes round the hole in small squares
            nu, nv = max(1, round(W / .12)), max(1, round(H / .12))
            mm = solid(mortar or M.mortar.tinted(.42, .38, .34))
            for i in range(nu):
                for j in range(nv):
                    a, b = (i + .5) / nu * W, (j + .5) / nv * H
                    if not hole(a, b):
                        c = [(i / nu * W, j / nv * H), ((i + 1) / nu * W, j / nv * H), ((i + 1) / nu * W, (j + 1) / nv * H), (i / nu * W, (j + 1) / nv * H)]
                        add([o + r * a + u * b for a, b in c], [[0, 1, 2, 3]], [(a / 2, b / 2) for a, b in c], mm)
    v = 0.0
    sp = span_of(mat)
    while v < H - .02:
        h = min(size[1] * R.uniform(.72, 1.35), H - v)
        if H - v - h < size[1] * .45:
            h = H - v
        a = -R.uniform(0, size[0] * .6)
        while a < W - .02:
            w = size[0] * R.uniform(.6, 1.45)
            a0, a1 = max(a, 0), min(a + w, W)
            if W - a1 < size[0] * .3:
                a1 = W
            a += w
            if a1 - a0 < .05 or (hole and hole((a0 + a1) / 2, v + h / 2)):
                continue
            j = joint / 2
            foot = [(a0 + j, v + j), (a1 - j, v + j), (a1 - j, v + h - j), (a0 + j, v + h - j)]
            foot = [(x + R.uniform(-skew, skew) * .35, y + R.uniform(-skew, skew) * .35) for x, y in foot]
            d = depth * R.uniform(.55, 1.3)
            m = solid(mat if tone is None else mat.tinted(*[t * tone((a0 + a1) / 2, v + h / 2) for t in mat.tint]))
            inset = min(.032, w * .16, h * .18)
            cx, cy = sum(x for x, _ in foot) / 4, sum(y for _, y in foot) / 4
            top = [(x + np.sign(cx - x) * inset * R.uniform(.7, 1.6), y + np.sign(cy - y) * inset * R.uniform(.7, 1.6)) for x, y in foot]
            pts = [o + r * x + u * y + n * .001 for x, y in foot] + [o + r * x + u * y + n * d * R.uniform(.82, 1.1) for x, y in top]
            ou = (R.random(), R.random())
            uv2 = [(x / sp + ou[0], y / sp + ou[1]) for x, y in foot + top]
            fs = [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
            add(pts, fs, [uv2[i] for f in fs for i in f], m, True)
            if a1 == W:
                break
        v += h


def stone_block(x0, h0, z0, x1, h1, z1, mat=None, size=(.36, .21), depth=.05, top=True, **k):
    """A stone body: its south, east and top faces in real stones (nobody sees the others)."""
    stones((x0, h0, z1), (1, 0, 0), (0, 1, 0), x1 - x0, h1 - h0, mat, size, depth, **k)
    stones((x1, h0, z1), (0, 0, -1), (0, 1, 0), z1 - z0, h1 - h0, mat, size, depth, **k)
    if top:
        stones((x0, h1, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, mat, (size[0] * 1.2, size[0]), depth * .6, **{a: b for a, b in k.items() if a != 'hole'})
    for q in ([(x0, h0, z0), (x0, h0, z1), (x0, h1, z1), (x0, h1, z0)], [(x1, h0, z0), (x0, h0, z0), (x0, h1, z0), (x1, h1, z0)]):  # (stop the light)
        flat(q, M.mortar)


# ---- floors --------------------------------------------------------------------------------------------------------------
def planks(x0, z0, x1, z1, h=0.0, mat=None, wide=.24, along='x', under=True, skip=None, differ=.16):
    """Real boards, each its own tint, not quite level, with dark gaps. skip(x, z) -> True leaves a spot out."""
    mat = mat or M.oak
    kinds = [mat.tinted(*[t * k for t in mat.tint]) for k in (1 - differ * 1.6, 1 - differ * .8, 1 - differ * .3, 1, 1 + differ * .5)]
    if under:
        flat([(x0, h - .03, z1), (x1, h - .03, z1), (x1, h - .03, z0), (x0, h - .03, z0)], M.beam.tinted(.25, .22, .2))
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == 'x' else (z0, z1, x0, x1)
    b = b0
    while b < b1 - .02:
        w = min(wide * R.uniform(.82, 1.2), b1 - b)
        a = a0 - R.uniform(0, 1.8)
        while a < a1:
            L = R.choice([1.5, 1.9, 2.4, 2.9])
            s, e = max(a, a0), min(a + L, a1)
            a += L
            if e - s < .08:
                continue
            up, m, sp, g = h + R.uniform(-.006, .006), solid(R.choice(kinds)), span_of(mat), .006
            tilt = R.uniform(-.003, .003)
            ou, ov = R.random(), R.random()
            n = max(1, round((e - s) / .6)) if skip else 1
            for i in range(n):  # (cut to pieces only where something is left out)
                p, q = s + (e - s) * i / n, s + (e - s) * (i + 1) / n
                mid = ((p + q) / 2, b + w / 2) if along == 'x' else (b + w / 2, (p + q) / 2)
                if skip and skip(*mid):
                    continue
                p, q = p + (g if i == 0 else 0), q - (g if i == n - 1 else 0)
                c = [(p, b + w - g, up + tilt), (q, b + w - g, up + tilt), (q, b + g, up - tilt), (p, b + g, up - tilt)]
                v = [(x, y, z) for x, z, y in c] if along == 'x' else [(z, y, x) for x, z, y in c][::-1]
                t = [(x / sp + ou, z / sp + ov) for x, z, _ in c]
                add(v, [[0, 1, 2, 3]], t if along == 'x' else t[::-1], m)
        b += w


def flags(x0, z0, x1, z1, h=0.0, mat=None, size=(.62, .5), depth=.025):
    """Flagstones: uneven slabs, worn round at the edges."""
    stones((x0, h - depth * .8, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, mat or M.mortar, size, depth, .03, skew=.09)


# ---- walls ---------------------------------------------------------------------------------------------------------------
def plaster(ax, at, a, b, h0, h1, mat=None, bumpy=.018, holes=(), step=.62):
    """Uneven plaster. ax 'z': a wall along x that looks south, standing at z = at; ax 'x': along z, looking east, at x = at.
    holes: (from, to, low, high) for windows and doors."""
    mat = mat or M.plaster
    cut = lambda lo, hi, marks: sorted({round(v, 3) for v in [lo, hi] + [m for m in marks if lo < m < hi]})
    def lines(lo, hi, marks):
        out = []
        c = cut(lo, hi, marks)
        for p, q in zip(c, c[1:]):
            n = max(1, round((q - p) / step))
            out += [p + (q - p) * i / n for i in range(n)]
        return out + [hi]
    us, vs = lines(a, b, [v for w in holes for v in w[:2]]), lines(h0, h1, [v for w in holes for v in w[2:]])
    m, sp, ou = solid(mat), span_of(mat), (R.random(), R.random())
    v = []
    for y in vs:
        for u in us:
            d = at + (R.uniform(-bumpy, bumpy) if a < u < b and h0 < y < h1 else 0)
            v.append((u, y, d) if ax == 'z' else (d, y, u))
    k = len(us)
    faces, uv = [], []
    for j in range(len(vs) - 1):
        for i in range(k - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(p < cu < q and r < cv < s for p, q, r, s in holes):
                continue
            f = [j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i]
            faces.append(f if ax == 'z' else f[::-1])
            t = [(us[x] / sp * (1 if ax == 'z' else -1) + ou[0], vs[y] / sp + ou[1]) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            uv += t if ax == 'z' else t[::-1]
    add(v, faces, uv, m, True)


def timber_wall(ax, at, a, b, h0, h1, posts=(), rail=(), braces=(), wall=None, wood=None, thick=.16, proud=.05, sill=True, plate=True, holes=(), post=.19):
    """Plaster between posts. posts: places along the wall; rail: heights; braces: (from, low, to, high) slanting timbers."""
    wood = wood or M.beam
    plaster(ax, at, a, b, h0, h1, wall, holes=holes)
    d = at + proud - thick / 2 + .02
    put = (lambda u, y: (u, y, d)) if ax == 'z' else (lambda u, y: (d, y, u))
    for u in posts:
        lo, hi = h0, h1
        cuts = [w for w in holes if w[0] - .02 < u < w[1] + .02]
        for w in cuts:
            lo = w[3] if w[2] <= h0 + .05 else lo
        beam(put(u, lo), put(u, hi), post, thick, wood, sag=.004, up=(0, 0, 1) if ax == 'z' else (1, 0, 0))
    if sill:
        beam(put(a, h0 + .09), put(b, h0 + .09), thick, .18, wood, sag=.002)
    if plate:
        beam(put(a - .04, h1 - .1), put(b + .04, h1 - .1), thick + .06, .22, wood, sag=.006)
    for y in rail:
        beam(put(a, y), put(b, y), thick * .8, .13, wood, sag=.004)
    for u0, y0, u1, y1 in braces:
        beam(put(u0, y0), put(u1, y1), thick * .75, .14, wood, sag=.02, up=(0, 0, 1) if ax == 'z' else (1, 0, 0))


def window(ax, at, mid, low, w=.8, h=.9, lit='B', wood=None, bars=(2, 3), shutters=False, level=1.0, curtain=0.0):
    """A window seen from outside (or a dark one seen from inside: lit=None). Glows with its fire group."""
    wood = wood or M.beam
    put = (lambda u, y, d=0: (u, y, at + d)) if ax == 'z' else (lambda u, y, d=0: (at + d, y, u))
    a, b = mid - w / 2, mid + w / 2
    q = [put(a, low, .015), put(b, low, .015), put(b, low + h, .015), put(a, low + h, .015)]
    g = glow(lit, level=level, shown=PANE) if lit else M.window_dark
    flat(q if ax == 'z' else q[::-1], g)
    if curtain:  # drawn part of the way, the light comes through dimmer
        for s, u in ((1, a), (-1, b)):
            t = u + s * w * curtain * R.uniform(.8, 1.2)
            c = [put(min(u, t), low + h * .02, .022), put(max(u, t) - (s < 0) * 0, low + h * .02, .022), put(max(u, t), low + h, .022), put(min(u, t), low + h, .022)]
            flat(c if ax == 'z' else c[::-1], glow(lit, level=round(level * .38, 2), shown=PANE) if lit else M.cloth.tinted(.5, .3, .25))
    up = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    for u in (a - .04, b + .04):
        beam(put(u, low - .06, .04), put(u, low + h + .06, .04), .11, .12, wood, sag=0, up=up)
    beam(put(a - .13, low - .06, .07), put(b + .13, low - .06, .07), .18, .09, wood, sag=0)
    beam(put(a - .11, low + h + .05, .05), put(b + .11, low + h + .05, .05), .14, .12, wood, sag=0)
    for i in range(1, bars[0]):
        beam(put(a + w * i / bars[0], low, .035), put(a + w * i / bars[0], low + h, .035), .035, .03, wood, up=up, ends=False)
    for i in range(1, bars[1]):
        beam(put(a, low + h * i / bars[1], .035), put(b, low + h * i / bars[1], .035), .03, .03, wood, ends=False)
    if shutters:
        for s, u in ((-1, a - .1), (1, b + .1)):
            for i in range(3):
                c = u + s * (.07 + i * .125)
                beam(put(c, low - .02, .05 + i * .012), put(c, low + h + .02, .05 + i * .012), .118, .03, M.planks_old.tinted(.75, .62, .5), up=up)
            for y in (low + .15, low + h - .15):
                beam(put(u + s * .02, y, .08), put(u + s * .37, y, .10), .02, .07, wood)


# ---- roof ----------------------------------------------------------------------------------------------------------------
def slope(x0, x1, top, foot, name, rows=None, parts=8, mat=None, sag=.08, thick=.065, step=.36, seg=.54, cut=None, axis='x', first=0):
    """A roof slope that looks at the street, in overlapping rows; axis 'x': the ridge runs along x and the slope falls south.
    top, foot: (h, z) of ridge and eave. axis 'z': the ridge runs along z, falls east, and top, foot are (h, x); x0, x1 are z.
    A foot north of its ridge (axis 'x') makes the slope at the back.
    name: part names get numbers from the eave up (roof_0 ...). cut(a, t) -> True leaves a spot open (dormers)."""
    from .core import part
    mat = mat or M.slate
    top, foot = np.array(top, float), np.array(foot, float)
    L = np.linalg.norm(foot - top)
    rows = rows or max(3, round(L / step))
    n = max(2, round((x1 - x0) / seg))
    nrm = np.array((abs(foot[1] - top[1]), top[0] - foot[0])) / L  # up and outwards
    back = axis == 'x' and foot[1] < top[1]
    if back:
        nrm[1] = -nrm[1]
    sp = span_of(mat)
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    for r in range(rows):  # 0 = ridge
        t0, t1 = r / rows, (r + 1) / rows
        nr = first + min(parts - 1, int((rows - 1 - r) * parts / rows))
        off = (r % 2) * .5 * (x1 - x0) / n + R.uniform(-.06, .06)  # joints never sit above each other
        xs = [x0] + [x for x in (x0 + (x1 - x0) * i / n + off + R.uniform(-.07, .07) for i in range(n)) if x0 + .12 < x < x1 - .12] + [x1]
        with part(name % nr if '%' in name else name):
            shades = [mat.tinted(*[q * k for q in mat.tint]) for k in (.74, .86, .95, 1.0, 1.07)]
            for i in range(len(xs) - 1):  # every group of slates is its own piece with its own lower edge
                p0, p1 = xs[i], xs[i + 1]
                if cut and cut((p0 + p1) / 2, (t0 + t1) / 2):
                    continue
                end, th, slant = R.uniform(-.014, .030) / L, thick * R.uniform(.85, 1.2), R.uniform(-.008, .008)
                v = []
                for x, k in ((p0 + .004, -1), (p1 - .004, 1)):
                    dip = sag * (1 - ((x - mid) / half) ** 2)
                    qa = top + (foot - top) * t0 + nrm * .004
                    qb = top + (foot - top) * (t1 + end + .012) + nrm * (th + slant * k)
                    for q in (qa, qb, qb - nrm * th * 1.15):
                        v.append((x, q[0] - dip, q[1]) if axis == 'x' else (q[1], q[0] - dip, x))
                m, ou = solid(R.choice(shades)), R.random()
                f, uv = [], []
                for q, (va, vb) in (([1, 4, 3, 0], (t1, t0)), ([2, 5, 4, 1], (t1 + .03, t1))):
                    s0, s1 = p0 / sp + ou, p1 / sp + ou
                    t = [(s0, -va * L / sp), (s1, -va * L / sp), (s1, -vb * L / sp), (s0, -vb * L / sp)]
                    if axis == 'z':
                        q, t = q[::-1], [(-g, e) for g, e in t][::-1]
                    elif back:
                        q, t = q[::-1], t[::-1]
                    f.append(q), uv.extend(t)
                add(v, f, uv, m)
            for i in range(len(xs) - 1):  # single slates that have slipped or lifted
                if R.random() < .022 and not (cut and cut((xs[i] + xs[i + 1]) / 2, (t0 + t1) / 2)):
                    x, s, wd, ln = R.uniform(xs[i], xs[i + 1]), min(R.uniform(t0, t1 + .3 / rows), .985), R.uniform(.10, .16), R.uniform(.28, .38)
                    dip, tw = sag * (1 - ((x - mid) / half) ** 2), R.uniform(-.05, .05)
                    a, b = top + (foot - top) * s + nrm * .03, top + (foot - top) * (s + ln / L) + nrm * (thick * 1.3 + R.uniform(.02, .05))
                    q = [(x - wd + tw, b), (x + wd + tw, b), (x + wd, a), (x - wd, a)]
                    c = b - nrm * .045
                    q3 = [(u, e[0] - dip, e[1]) if axis == 'x' else (e[1], e[0] - dip, u) for u, e in q + [(x - wd + tw, c), (x + wd + tw, c)]]
                    fs = [[0, 1, 2, 3], [4, 5, 1, 0]]
                    ts = [(0, 0), (.13, 0), (.13, .2), (0, .2), (0, 0), (.13, 0), (.13, .03), (0, .03)]
                    if axis == 'z' or back:
                        fs, ts = [g[::-1] for g in fs], ts[3::-1] + ts[7:3:-1]
                    o1, o2 = R.random(), R.random()
                    add(q3, fs, [(p + o1, g + o2) for p, g in ts], solid(R.choice(shades)))


def ridge(p, q, mat=None, sag=.07, r=.13):
    """Ridge tiles along the top of a roof."""
    mat = mat or M.slate
    p, q = V3(*p), V3(*q)
    n = max(2, round(np.linalg.norm(q - p) / .42))
    for i in range(n):
        a, b = p + (q - p) * i / n, p + (q - p) * (i + 1.08) / n
        dip = lambda t: sag * (1 - (2 * min(t, 1) - 1) ** 2)
        a[1] -= dip(i / n)
        b[1] -= dip((i + 1) / n)
        beam(a + V3(0, R.uniform(0, .02), 0), b + V3(0, R.uniform(.01, .035), 0), r * 2, r, mat, sag=0, chamfer=.05, segs=1)


def door_leaf(x, h, z, w, high, mat=None, open_=0):
    """A door of upright boards with iron straps, in a wall along x, hinged on its west side."""
    mat = mat or M.oak
    n = max(3, round(w / .19))
    c, s = math.cos(math.radians(open_)), math.sin(math.radians(open_))
    for i in range(n):
        u = (i + .5) * w / n
        obox((x + u * c, h + high / 2, z + u * s), (w / n - .012, high - R.uniform(0, .015), .055), mat, ry=-open_, grain='h')
    for y in (.22, .78):
        obox((x + w * .44 * c + .035 * -s, h + high * y, z + w * .44 * s + .035 * c), (w * .86, .06, .02), M.iron, ry=-open_)
    obox((x + w * .86 * c - .06 * s, h + high * .5, z + w * .86 * s + .06 * c), (.03, .14, .05), M.iron, ry=-open_)
