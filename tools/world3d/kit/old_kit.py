"""The look of the kit before this one, in real 3D (the owner, 2026-12-25: "the previous kit had a good look to them, they just weren't 3d").

That kit's pictures were taken of real shapes: every stone, board and beam a bevelled slab with its own colour (tools/blender/wall3d.py,
roof3d.py, kit4_*.py: lists of kit4_solid.Solid and Sheet, kept in a wall3d.Part). This turns them into light models:

    import old_kit as old
    with part('in_x'):
        p = old.wall3d.Part(); old.wall3d.stair(0, 0, (1, 0), 0, old.wall3d.STOREY, 3, p, kind='stone')
        old.solids(p.solids, own=(-.5, .5, -.5, .5))      # own: the plan rectangle (x0, x1, y0, y1) that this piece keeps, at = its middle
        old.sheets(p.sheets)      # coats of plaster
Then bake as always (make.sh, bake_piece.py). A piece that old scripts give only as voxels (kit3_*.py: Vox) is built anew from slabs:
        old.solids([old.kit4_solid.box((x, y, z), (long, deep, high), old.wall3d.srgb_lin('#8d867a'), old.K_STONE, bev=.02)])

Every slab keeps its place, size and colour. What goes: faces that lie against another slab, undersides, and all but one bevel.
The colours are the old ones, corrected (LIGHT, CURVE) so that they look the same under the light and film of the 3D world. Old plan (x east, y north, z up) becomes the game's (x east, h up, z south).
"""
import copy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'blender'))
import kit4_mat, kit4_solid, wall3d
from kit4_mat import K_STONE, K_WOOD
from setkit.core import LAYERS, add, material

LIGHT, CURVE = .57, .64  # old colour c -> LIGHT * c ^ CURVE: the film of the 3D world is darker in the dark colours than the old pictures were
CALM = MATTE = ('flat_roof', .957, .426, (.386, .283, .184))  # a spot of the library without grain (layer, u, v from below, its linear colour), from a layer
# that does not run on along a wall: the pieces of this kit carry their colour alone, one shade for each stone and board; bevels and light do the rest
TONE = [None, CALM]  # what the next surfaces are multiplied with (a number, three, or a function of the colour), and their spot


FACES = {  # layer and its mean linear colour: tools/world3d/library_faces.py, sculpted stone, plaster and timber for SCULPTED
    K_STONE: ('face_stone', (.496, .501, .519)), 3: ('face_plaster', (.725, .661, .561)), K_WOOD: ('face_timber', (.287, .189, .116)),
    'thatch': ('face_thatch', (.539, .402, .216)), 'log': ('face_log', (.395, .226, .113)), 'end': ('face_timber_end', (.327, .223, .142))}
SCULPTED = [True]  # (the owner chose the fine relief; [False]: one plain colour for all)


def surface(rgb, kind=0):
    """-> the material of an old linear colour."""
    k, spot = TONE
    k = k(rgb) if callable(k) else k or 1
    name, _, _, mean = spot
    if SCULPTED[0] and kind in FACES:
        name, mean = FACES[kind]
    t = np.asarray(k) * LIGHT * np.asarray(rgb[:3], float) ** CURVE * ((.96, 1, 1.25) if kind == K_WOOD else 1) / mean
    t = tuple(float(v) for v in np.round(np.clip(t / max(t.max(), 1), 0, 1) * 200) / 200)
    m = material('old%s%d_%02x%02x%02x' % (name[-4:], kind == 3, *(int(v * 200) for v in t)), LAYERS[name]['layer'], t)
    if kind == 3:  # plaster stays one calm colour up to its beams
        m['shade'] = .35
    return m


def _spot(p):
    return TONE[1][1] + (p[0] + .37 * p[1]) * 1e-4, TONE[1][2] + (p[2] + .61 * p[1]) * 1e-4


def _uv(p, nor, kind, along=None, seed=0.0):
    """The place of a point in its surface's picture: one calm spot, or for SCULPTED the picture at its true size, timber along the grain."""
    if not SCULPTED[0] or kind not in FACES:
        return _spot(p)
    nor = np.asarray(nor, float)
    if along is None or abs(nor @ along) > .8:
        along = np.array((1.0, 0, 0)) if abs(nor[0]) < .7 else np.array((0, 1.0, 0))
    a = along - nor * (along @ nor)
    a /= max(np.linalg.norm(a), 1e-9)
    c, sp = np.cross(nor, a), LAYERS[FACES[kind][0]]['span']
    if kind == 'thatch':  # coarse: twice as wide as it is long, as straw() lays it
        return p @ a / sp / 2, p @ c / sp
    return p @ a / sp + math.sin(seed * 127.1) * 7, p @ c / sp + math.sin(seed * 311.7) * 5


def _ccw(poly):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))
    return list(poly) if a > 0 else list(poly)[::-1]


def _shrink(poly, by):
    lines = []
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by_) = poly[i], poly[(i + 1) % n]
        d = max(math.hypot(bx - ax, by_ - ay), 1e-9)
        nx, ny = -(by_ - ay) / d, (bx - ax) / d
        lines.append((nx, ny, nx * ax + ny * ay + by))
    out = []
    for i in range(n):
        (a, b, c), (d, e, f) = lines[i - 1], lines[i]
        det = a * e - b * d
        out.append(poly[i] if abs(det) < 1e-4 else ((c * e - b * f) / det, (a * f - c * d) / det))
    return out if len(out) > 2 and all(math.dist(p, q) < by * 6 for p, q in zip(poly, out)) else None


class _Slab:
    """A solid as planes, to ask whether a point is inside it."""
    def __init__(self, s):
        self.s, self.R, self.o = s, np.asarray(s.R, float), np.asarray(s.o, float)
        self.poly = _ccw([tuple(p) for p in s.poly])
        n, d = [], []
        for (ax, ay), (bx, by) in zip(self.poly, self.poly[1:] + self.poly[:1]):
            e = max(math.hypot(bx - ax, by - ay), 1e-9)
            n.append(((by - ay) / e, -(bx - ax) / e))
            d.append((n[-1][0] * ax + n[-1][1] * ay))
        self.n, self.d = np.array(n), np.array(d)
        self.ht = float(s.ht)
        r = max(math.hypot(*p) for p in self.poly)
        self.r = math.hypot(r, self.ht)

    def holds(self, pts):
        q = (pts - self.o) @ self.R.T
        return (np.abs(q[:, 2]) <= self.ht) & np.all(q[:, :2] @ self.n.T <= self.d, axis=1)


def _clip(pts, planes):
    """A flat face cut by half spaces a x + b y + c z + d >= 0."""
    for a, b, c, d in planes:
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            dp, dq = a * p[0] + b * p[1] + c * p[2] + d, a * q[0] + b * q[1] + c * q[2] + d
            if dp >= -1e-7:
                out.append(p)
            if (dp > 1e-7 and dq < -1e-7) or (dp < -1e-7 and dq > 1e-7):
                t = dp / (dp - dq)
                out.append(p + (q - p) * t)
        pts = out
        if len(pts) < 3:
            return []
    return pts


def rect(own):
    return [(1, 0, 0, -own[0]), (-1, 0, 0, own[1]), (0, 1, 0, -own[2]), (0, -1, 0, own[3])]


def solids(items, own=None, at=(0, 0), near=.024, bevel=.010, under=False, up=0.0, seen=None, below=(), mat=None, coats=(), above=(), want=None, kind=None):
    """The slabs of an old piece. near: a face with another slab this close before it is left out. bevel: slabs whose own bevel is at least
    this wide get a worn edge round the faces of their two flat sides. seen(normal) -> False leaves a face out, normal in the game's axes.
    below: planes (a, b, c) of a roof, what is above z = a x + b y + c goes; above: what is under it goes. coats: sheets of plaster, the faces right under them go.
    want(solid, normal in the old axes) -> False leaves a face out."""
    coats = [(np.nanmin(c.pts, (0, 1)), np.nanmax(c.pts, (0, 1)), np.cross(c.u, c.v)) for c in coats]
    slabs = [_Slab(s) for s in items if not getattr(s, 'hold', False) and len(s.poly) > 2]
    if not slabs:
        return
    planes = (rect(own) if own else []) + [(a, b, -1, c) for a, b, c in below] + [(-a, -b, 1, -c) for a, b, c in above]
    O, r_ = np.array([b.o for b in slabs]), np.array([b.r for b in slabs])
    for k, b in enumerate(slabs):
        s, R, o, ht, poly = b.s, b.R, b.o, b.ht, b.poly
        if own and (o[0] + b.r < own[0] or o[0] - b.r > own[1] or o[1] + b.r < own[2] or o[1] - b.r > own[3]):
            continue
        close = [slabs[i] for i in np.nonzero(np.linalg.norm(O - o, axis=1) < r_ + b.r + near)[0] if i != k]
        flip = np.linalg.det(R) < 0
        n = len(poly)
        round_ = n >= 6 and ht * 2 > np.ptp([p[0] for p in poly])  # a pole or log
        bev = getattr(s, 'bev', 0) or 0
        bv = 0 if round_ or bev < bevel else min(bev, ht * .6)
        top = _shrink(poly, bv) if bv else None
        W = lambda p, h: o + p[0] * R[0] + p[1] * R[1] + h * R[2]
        faces = []  # outline in 3D, normal
        for side in (1, -1):
            cap = top or poly
            faces.append(([W(p, side * ht) for p in (cap if side > 0 else cap[::-1])], side * R[2]))
        for i in range(n):
            j = (i + 1) % n
            nx, ny = b.n[i]
            nor = nx * R[0] + ny * R[1]
            lo, hi = (-ht + bv, ht - bv) if top else (-ht, ht)
            faces.append(([W(poly[i], lo), W(poly[j], lo), W(poly[j], hi), W(poly[i], hi)], nor))
            if top:
                faces.append(([W(poly[i], ht - bv), W(poly[j], ht - bv), W(top[j], ht), W(top[i], ht)], (nor + R[2]) / 1.4142))
                faces.append(([W(top[i], -ht), W(top[j], -ht), W(poly[j], -ht + bv), W(poly[i], -ht + bv)], (nor - R[2]) / 1.4142))
        kd = kind or getattr(s, 'kind', 0)
        m = mat or surface(s.rgb, kd)
        wide = np.ptp(np.array(poly), 0)
        along = R[int(wide[1] > wide[0])] if max(wide) > 2 * ht else R[2]
        vs, fs, uvs = [], [], []
        for pts, nor in faces:
            game = (nor[0], nor[2], -nor[1])
            if (not under and nor[2] < -.5) or (seen and not seen(game)) or (want and not want(s, nor)):
                continue
            c = sum(pts) / len(pts)
            if any(abs(nor @ n_) > .99 and abs((c - lo_) @ n_) < .01 and np.all(c > lo_ - .01) and np.all(c < hi_ + .01) for lo_, hi_, n_ in coats):
                continue
            rim = [q for a, b_ in zip(pts, pts[1:] + pts[:1]) for q in (a, (a + b_) / 2)]
            test = np.array([c] + [c + (p - c) * k_ for p in rim for k_ in (.5, .96)]) + nor * near
            if any(q.holds(test).all() for q in close):  # (one other covers it all; behind two there is a joint to look into)
                continue
            if flip:
                pts = pts[::-1]
            if planes:
                pts = _clip([np.asarray(p, float) for p in pts], planes)
                if not pts:
                    continue
            f = []
            for p in pts:
                f.append(len(vs))
                vs.append((p[0] - at[0], p[2] + up, -(p[1] - at[1])))
                uvs.append(_uv(p, nor, kd, along, getattr(s, 'seed', 0) + k * .37))
            fs.append(f)
        if fs:
            if round_:
                vs, fs = _weld(vs, fs)
            add(vs, fs, uvs, m, bool(round_))


def turned(p, deg):
    """The same piece turned about the upright axis."""
    c, s = round(math.cos(math.radians(deg)), 9), round(math.sin(math.radians(deg)), 9)
    Z = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])  # (rows times this)
    q = wall3d.Part()
    for a, b in ((p.solids, q.solids), (p.glow, q.glow)):
        for t in a:
            t = copy.copy(t)
            t.o, t.R = np.asarray(t.o, float) @ Z, np.asarray(t.R, float) @ Z
            b.append(t)
    for t in p.sheets:
        t = copy.copy(t)
        t.pts, t.u, t.v = t.pts @ Z, np.asarray(t.u, float) @ Z, np.asarray(t.v, float) @ Z
        q.sheets.append(t)
    return q


def flat(pts, at, up, m, kind=0, along=None):
    """One flat face, its corners in the old axes."""
    nor = np.cross(pts[1] - pts[0], pts[2] - pts[0]) if kind else None
    add([(p[0] - at[0], p[2] + up, -(p[1] - at[1])) for p in pts], [list(range(len(pts)))], [_uv(p, nor / max(np.linalg.norm(nor), 1e-12), kind, along) if kind else _spot(p) for p in pts], m, False)


def stones(items, own, at, up, below=()):
    """Stones of a wall, bedded in mortar: the face and, where it looks up, its worn edge."""
    planes = rect(own) + [(a, b, -1, c) for a, b, c in below]
    for k, s in enumerate(items):
        o, R, ht = np.asarray(s.o, float), np.asarray(s.R, float), float(s.ht)
        poly = _ccw([tuple(q) for q in s.poly])
        q = np.array(poly)
        (a0, b0), (a1, b1) = q.min(0) - .006, q.max(0) + .006
        if len(poly) > 5:  # rubble: the corners were cut so far that the joints gaped. Now two fingers' breadth at most, so all joints are alike
            f = min(1.0, .030 / max(max(min(abs(x - a0), abs(x - a1)) + min(abs(y - b0), abs(y - b1)) for x, y in poly), 1e-6))
            poly = [((a0 if x < (a0 + a1) / 2 else a1) + (x - (a0 if x < (a0 + a1) / 2 else a1)) * f, (b0 if y < (b0 + b1) / 2 else b1) + (y - (b0 if y < (b0 + b1) / 2 else b1)) * f) for x, y in poly]
        while len(poly) > 4:  # corners that hardly show go
            n = len(poly)
            size = [abs((poly[i][0] - poly[i - 1][0]) * (poly[(i + 1) % n][1] - poly[i - 1][1]) - (poly[(i + 1) % n][0] - poly[i - 1][0]) * (poly[i][1] - poly[i - 1][1])) / 2 for i in range(n)]
            i = int(np.argmin(size))
            if len(poly) < 7 and size[i] > .0004:
                break
            poly.pop(i)
        inner = _shrink(poly, .007) or poly
        rise = [R[0][2], R[1][2]]  # which way is up on its face
        high = max(q_[0] * rise[0] + q_[1] * rise[1] for q_ in inner)
        inner = [(a - rise[0] * .011, b - rise[1] * .011) if high - (a * rise[0] + b * rise[1]) < .03 else (a, b) for a, b in inner]  # a broad worn edge along the top
        sg = 1 if R[2] @ (0, -1, 0) + R[2] @ (1, 0, 0) > 0 else -1
        W = lambda q, h: o + q[0] * R[0] + q[1] * R[1] + sg * h * R[2]
        m = surface(s.rgb, K_STONE)
        n = len(poly)
        out = [([W(q, ht) for q in inner], sg * R[2])]
        for i in range(n):
            j = (i + 1) % n
            d = np.array(poly[j]) - poly[i]
            side = (d[1] * R[0] - d[0] * R[1]) / max(np.hypot(*d), 1e-9)
            if side[2] > .3 and np.hypot(*d) > .09:
                out.append(([W(poly[i], ht - .024), W(poly[j], ht - .024), W(inner[j], ht), W(inner[i], ht)], (side + sg * R[2]) / 1.4142))
        worn = surface(np.asarray(s.rgb) * 1.35, K_STONE)
        for n_, (pts, nor) in enumerate(out):
            if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ nor < 0:
                pts = pts[::-1]
            pts = _clip(pts, planes)
            if pts:
                add([(p[0] - at[0], p[2] + up, -(p[1] - at[1])) for p in pts], [list(range(len(pts)))], [_uv(p, nor, K_STONE, None, getattr(s, 'seed', 0)) for p in pts], worn if n_ else m, False)


def logs(items, own, at, up, below=()):
    """Round logs lying on each other (rods with .log = the way they look): the half in sight; where an end is free (.ends), its rings."""
    planes = (rect(own) if own else []) + [(a, b, -1, c) for a, b, c in below]
    for s in items:
        N, along, o, r, k = s.log, np.asarray(s.R[2], float), np.asarray(s.o, float), max(math.hypot(*q) for q in s.poly), s.seed
        if along.sum() * (1 if abs(N[1]) > .5 else -1) < 0:
            along = -along
        Z, m = np.array((0, 0, 1.0)), surface(s.rgb, 'log')
        lo, hi = s.arc
        n = max(2, round((hi - lo) / 30))
        angles = [math.radians(lo + (hi - lo) * i / n) for i in range(n + 1)]
        P = lambda e, a: o + along * (e * s.ht) + (N * math.cos(a) + Z * math.sin(a)) * r
        vs, fs, uvs = [], [], []
        for a, b in zip(angles, angles[1:]):
            pts = [P(-1, a), P(1, a), P(1, b), P(-1, b)]
            if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ (N * math.cos(a) + Z * math.sin(a)) < 0:
                pts = pts[::-1]
            for cut in s.cuts:
                pts_ = _clip(pts, planes + cut)
                if not pts_:
                    continue
                fs.append(list(range(len(vs), len(vs) + len(pts_))))
                for p in pts_:
                    d = p - o
                    ang = math.atan2(d @ Z, d @ N)
                    vs.append((p[0] - at[0], p[2] + up, -(p[1] - at[1])))
                    uvs.append(((p - (at[0], at[1], 0)) @ along / 1.6 + k * 7.3, (r * ang) / 1.6 + k * 3.7))
        if fs:
            key, out, uv, to = {}, [], [], []  # corners that meet are one: the light runs round the log
            for v, t in zip(vs, uvs):
                q = tuple(round(x, 4) for x in v)
                if q not in key:
                    key[q] = len(out)
                    out.append(v)
                    uv.append(t)
                to.append(key[q])
            add(out, [[to[i] for i in f] for f in fs], [uv[to[i]] for f in fs for i in f], m, True)
        for e in s.ends:
            tip = o + along * (e * s.ht)
            if own and not (own[0] < tip[0] < own[1] and own[2] < tip[1] < own[3]):
                continue
            ring = [o + along * (e * s.ht) + (N * math.cos(a) + Z * math.sin(a)) * r for a in (math.tau * i / 9 + .3 for i in range(9))]
            if np.cross(ring[1] - ring[0], ring[2] - ring[0]) @ along * e < 0:
                ring = ring[::-1]
            ring = _clip(ring, [(a, b, -1, c) for a, b, c in below])
            if ring:
                add([(p[0] - at[0], p[2] + up, -(p[1] - at[1])) for p in ring], [list(range(len(ring)))],
                    [(.47 + (p - o) @ N / .5, .48 + (p - o) @ Z / .5) for p in ring], surface(np.asarray(s.rgb) * 1.5, 'end'), False)


def face(p, own, at, up, above=(), kind=0):
    """The upper side of a slab alone."""
    pts = [p.o + a * p.R[0] + b * p.R[1] + p.ht * p.R[2] for a, b in _ccw(list(p.poly))]
    if np.linalg.det(p.R) < 0:
        pts = pts[::-1]
    pts = _clip(pts, rect(own) + [(-a, -b, 1, -d) for a, b, d in above])
    if pts:
        flat(pts, at, up, surface(p.rgb, kind), kind, p.R[1] if kind == K_WOOD else p.R[0])


def _stucco(wf, box_, t, rgb, holes, seed, amp=.006, res=.25, kind=3, **_):
    """wall3d.stucco with as few corners as the light needs: lines at the ends and at the openings, a soft swell between them."""
    def lines(a, b, cuts):
        v = sorted({round(a, 5), round(b, 5)} | {round(c, 5) for c in cuts if a < c < b})
        out = []
        for p, q in zip(v, v[1:]):
            n = max(1, round((q - p) / .5))
            out += [p + (q - p) * i / n for i in range(n)]
        return out + [v[-1]]
    s0, s1, z0, z1 = box_
    ss = lines(s0, s1, [v for h in holes for v in (h[0], (h[0] + h[1]) / 2, h[1])])
    zs = lines(z0, z1, [v for h in holes for v in (h[2], (h[2] + h[3]) / 2, h[3])])
    P = np.array([[wf.p(a, t, z) for a in ss] for z in zs])
    for h in holes:
        for j, z in enumerate(zs):
            for i, a in enumerate(ss):
                if h[0] + 1e-4 < a < h[1] - 1e-4 and h[2] + 1e-4 < z < h[3] - 1e-4:
                    P[j, i] = np.nan
    return kit4_solid.Sheet(P, rgb, kind, u=wf.U, v=wf.Z)


wall3d.stucco = _stucco


def sheets(items, own=None, at=(0, 0), up=0.0, below=()):
    """Coats of plaster."""
    planes = (rect(own) if own else []) + [(a, b, -1, c) for a, b, c in below]
    for s in items:
        m = surface(s.rgb, s.kind)
        ny, nx = s.pts.shape[:2]
        out = np.cross(s.u, s.v)
        out = out / np.linalg.norm(out)
        for j in range(ny - 1):
            for i in range(nx - 1):
                q = [s.pts[j, i], s.pts[j, i + 1], s.pts[j + 1, i + 1], s.pts[j + 1, i]]
                if not all(np.isfinite(p).all() for p in q):
                    continue
                if np.cross(q[1] - q[0], q[3] - q[0]) @ out < 0:
                    q = q[::-1]
                q = _clip(q, planes)
                if q:
                    add([(p[0] - at[0], p[2] + up, -(p[1] - at[1])) for p in q], [list(range(len(q)))],
                        [_uv(np.asarray(p, float), out, 3) for p in q], m, False)


def _weld(vs, fs):
    key, out, to = {}, [], []
    for v in vs:
        q = tuple(round(x, 5) for x in v)
        if q not in key:
            key[q] = len(out)
            out.append(v)
        to.append(key[q])
    return out, [[to[i] for i in f] for f in fs]


def blocks(items, rects, course, rgb, mortar, seed=1.0, long_=.42, joint=.012, bev=.012):
    """Lays courses of blocks: rects = [(course number, x0, x1, y0, y1)], rows along the longer side, joints staggered from course to course."""
    from kit4_solid import Solid, hsh, srgb_lin
    for j, x0, x1, y0, y1 in rects:
        along = 0 if x1 - x0 >= y1 - y0 else 1
        L, Wd = (x1 - x0, y1 - y0) if along == 0 else (y1 - y0, x1 - x0)
        n = max(1, round(L / long_))
        off = (.5 if j % 2 else 0) / n
        cuts = [0] + [v for v in ((i + off + (hsh(j, i, seed) - .5) * .16) / n for i in range(0 if j % 2 else 1, n + 1)) if .12 < v * L < L - .12] + [L / L]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            half = [(0, .5 + (hsh(j, i, 3, seed) - .5) * .2), (None, 1)] if Wd > .6 else [(0, 1)]
            if len(half) == 2:
                half = [(0, half[0][1]), (half[0][1], 1)]
            for m, (c, d) in enumerate(half):
                u0, u1, v0, v1 = a * L + joint / 2, b * L - joint / 2, c * Wd + joint / 2 * (c > 0), d * Wd - joint / 2 * (d < 1)
                w, h = u1 - u0, v1 - v0
                p = (x0 + (u0 + u1) / 2, y0 + (v0 + v1) / 2) if along == 0 else (x0 + (v0 + v1) / 2, y0 + (u0 + u1) / 2)
                sx, sy = (w, h) if along == 0 else (h, w)
                tone = (hsh(j, i, m, 6, seed) - .5) * .26 - .06 - (.1 if hsh(j, i, m, 13) > .85 else 0)
                items.append(Solid((p[0], p[1], (j + .5) * course), np.eye(3), [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)],
                                   course / 2 - joint / 2, srgb_lin(rgb, tone), K_STONE, hsh(j, i, m, 7), bev=bev))
        items.append(Solid(((x0 + x1) / 2, (y0 + y1) / 2, (j + .5) * course), np.eye(3), [(-(x1 - x0) / 2 + .016, -(y1 - y0) / 2 + .016), ((x1 - x0) / 2 - .016, -(y1 - y0) / 2 + .016),
                           ((x1 - x0) / 2 - .016, (y1 - y0) / 2 - .016), (-(x1 - x0) / 2 + .016, (y1 - y0) / 2 - .016)], course / 2, srgb_lin(mortar), K_STONE, 1.0, bev=0.0))
