"""What the fine models are built from (tools/world3d/fine): every board, stone, band and rope is made twice from one description, once dense, with
its dents, chips and splits (HI), once light, for the game (LO). bake.py paints the first onto the second.
Each point of the dense one carries what its paint needs: grain (where it lies in the wood or stone it was cut from), par (tone, age, end grain, wear)."""
import math
import numpy as np

HI = {}  # kind of stuff -> [list of (points, faces, grain, par, smooth)]
LO = []  # (points, faces, smooth)
RNG = [np.random.default_rng(1)]
STEP = [.008]  # how dense
XF = []  # where what is made now goes: (3 x 3 turn, place), the last first


def reset(seed=1):
    HI.clear()
    XF.clear()
    LO.clear()
    RNG[0] = np.random.default_rng(seed)


def rnd(a, b=None):
    return float(RNG[0].uniform(-a, a) if b is None else RNG[0].uniform(a, b))


# ---- noise ----------------------------------------------------------------------------------------------------------------
_P = np.random.default_rng(7).permutation(256)
_P = np.concatenate([_P, _P, _P])
_G = np.random.default_rng(8).normal(size=(256, 3))
_G /= np.linalg.norm(_G, axis=1)[:, None]


def noise(p):
    """Smooth noise, about -.7 to .7, at points (n, 3)."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(int)
    f = p - i
    i &= 255
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _P[_P[_P[i[:, 0] + dx] + i[:, 1] + dy] + i[:, 2] + dz]
                d = f - (dx, dy, dz)
                w = np.abs(1 - dx - u[:, 0]) * np.abs(1 - dy - u[:, 1]) * np.abs(1 - dz - u[:, 2])
                out = out + w * np.einsum('ij,ij->i', _G[h], d)
    return out * 1.5


def fbm(p, n=3):
    return sum(noise(np.asarray(p) * 2 ** k + 17.3 * k) / 2 ** k for k in range(n))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def normals(v, f):
    """Point normals of a mesh of quads and triangles."""
    n = np.zeros_like(v)
    q = np.array([g if len(g) == 4 else [*g, g[-1]] for g in f])
    a = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    for k in range(4):
        np.add.at(n, q[:, k], a)
    return unit(n)


class at:
    """with at(place, turn): what is made inside is made at the origin and set down there. turn: degrees about z, or a 3 x 3 matrix (its columns
    are where x, y and z go)."""

    def __init__(self, place=(0, 0, 0), turn=0.0):
        a = math.radians(turn) if np.ndim(turn) == 0 else 0
        self.x = (np.array([(math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)]) if np.ndim(turn) == 0 else np.asarray(turn, float), np.asarray(place, float))

    def __enter__(self):
        XF.append(self.x)

    def __exit__(self, *a):
        XF.pop()


def _there(v):
    v = np.asarray(v, float)
    for m, t in reversed(XF):
        v = v @ m.T + t
    return v


def put(kind, v, f, grain, par, smooth=True):
    grain = np.array(grain, float)
    v = _there(v)
    HI.setdefault(kind, []).append((np.asarray(v, float), f, np.asarray(grain, float), np.broadcast_to(np.asarray(par, float), (len(v), 4)) if np.ndim(par) == 1 else np.asarray(par, float), smooth))


def low(v, f, smooth=False):
    LO.append((_there(v), f, smooth))


def grid(nu, nv, wrap_u=False, wrap_v=False, flip=False, base=0):
    """Faces of a sheet of points [u * nv + v]."""
    out = []
    for i in range(nu if wrap_u else nu - 1):
        for j in range(nv if wrap_v else nv - 1):
            a, b = i * nv + j, i * nv + (j + 1) % nv
            c, d = (i + 1) % nu * nv + (j + 1) % nv, (i + 1) % nu * nv + j
            q = [base + x for x in (a, b, c, d)]
            out.append(q[::-1] if flip else q)
    return out


# ---- timber ----------------------------------------------------------------------------------------------------------------
def frame(p, q, up=(0, 0, 1)):
    d = unit(np.asarray(q, float) - p)
    up = np.asarray(up, float)
    if abs(d @ up) > .97:
        up = np.array((0, 1., 0)) if abs(d[1]) < .9 else np.array((1., 0, 0))
    a = unit(np.cross(up, d))
    return np.stack([d, a, np.cross(d, a)])


def outline(w, h, r, n):
    """Points round a cross-section with worn corners, against the clock seen from the far end; n: how dense (0: eight points). -> points, corner (0..1)."""
    c = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 1), (-w / 2 + r, -h / 2 + r, 2), (w / 2 - r, -h / 2 + r, 3)]
    pts, cor = [], []
    k = max(2, int(r * 1.57 / n)) if n else 1
    for i, (x, y, t) in enumerate(c):
        for j in range(k + 1):
            a = (t + j / k) * math.pi / 2
            pts.append((x + r * math.cos(a), y + r * math.sin(a)))
            cor.append(1.0)
        nx, ny, t2 = c[(i + 1) % 4]
        a = (t + 1) * math.pi / 2
        p0, p1 = np.array(pts[-1]), np.array((nx + r * math.cos(a), ny + r * math.sin(a)))
        m = max(1, int(np.linalg.norm(p1 - p0) / n)) if n else 1
        for j in range(1, m):
            pts.append(tuple(p0 + (p1 - p0) * j / m))
            cor.append(max(0, 1 - min(j, m - j) * n / .02))
    return np.array(pts), np.array(cor)


def plank(p, q, w, h, up=(0, 0, 1), bend=None, tone=0.0, age=.5, wear=.5, chips=.5, kind='wood', r=None, segs=3, cuts=(0, 0), taper=1.0, ends=(True, True), make_low=True, curve=None, soft=0.0, split=.5, shape=None, rows=(), carve=None, plain=False):
    """A board from p to q, w wide (across `up`) and h thick. bend: how far its middle leaves the straight line (across, up). cuts: how askew its ends
    are sawn. curve(t) -> an offset (n, 3) in the world, for bent work. ends: is there an end to see. soft: rounder, as a limb is.
    shape(t): its width along the way, of 1; rows: more places t where the light mesh needs a ring. carve(s, a) -> 0..1: cut into its upper face. plain: four sides are
    enough for the light one."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = float(np.linalg.norm(q - p))
    F = frame(p, q, up)
    bend = (rnd(.006) * L, rnd(.006) * L) if bend is None else bend
    r = min(w, h) * (.16 + .10 * wear) if r is None else r
    s0 = RNG[0].uniform(0, 100, 3)
    twist = rnd(.02)
    pith = (rnd(.5) * w, -h * rnd(1.2, 3.5))

    def place(t, ab):  # t: 0..1 along, ab: across; the big shape, the same for both meshes
        s = t * L
        wob = np.stack([s * 1.7 + s0[0], np.full_like(s, s0[1]), np.zeros_like(s)], 1)
        k = (1 + .05 * noise(wob)) * (1 + (taper - 1) * t)
        k2 = (1 + .05 * noise(wob + 31.7)) * (1 + (taper - 1) * t)
        a, b = ab[:, 0] * k * (1 if shape is None else shape(t)), ab[:, 1] * k2
        tw = twist * (t - .5) * 2
        a, b = a * np.cos(tw) - b * np.sin(tw), a * np.sin(tw) + b * np.cos(tw)
        off = np.sin(np.pi * t)
        s = s + np.where(t < .5, cuts[0], cuts[1]) * a * np.abs(2 * t - 1) ** 6
        out = p + s[:, None] * F[0] + (a + bend[0] * off)[:, None] * F[1] + (b + bend[1] * off)[:, None] * F[2]
        return out + curve(t) if curve is not None else out

    # dense
    d = STEP[0]
    o, cor = outline(w, h, r, d * .8)
    ns = max(4, int(L / d))
    t = np.linspace(0, 1, ns + 1)
    T, O = np.repeat(t, len(o)), np.tile(o, (ns + 1, 1))
    C = np.tile(cor, ns + 1)
    e = np.minimum(T, 1 - T) * L  # way from the nearer end
    shrink = 1 - .10 * np.clip(1 - e / (r * 1.3), 0, 1) ** 2 * (r / min(w, h)) * 6  # the ends are worn round too
    v = place(T, O * shrink[:, None])
    g = np.stack([T * L, O[:, 0] - pith[0], O[:, 1] - pith[1]], 1)
    f = grid(ns + 1, len(o), wrap_v=True)
    n = normals(v, f)
    gs = g + s0
    dent = -.0035 * np.clip(noise(gs * 7) - .1, 0, 1) - .0012 * noise(gs * (9, 60, 60)) * (1 - soft)
    near = np.clip(1 - e / .10, 0, 1)
    chip = -np.clip(noise(gs * (11, 14, 14) + 5) + .28 * near - .30 + .22 * (chips - .5), 0, 1) * (C ** 1.5) * min(w, h) * (.55 + .9 * near) * (chips > 0)
    crack = np.abs(noise(gs * (1.1, 22, 22) + 40))  # a split runs along the grain, open towards the ends
    open_ = np.clip(near * 1.3 + .8 * noise(gs * (1.3, 3, 3) + 60) - .30, 0, 1) * split * 2
    dent -= .010 * np.clip(1 - crack / .045, 0, 1) * np.clip(open_, 0, 1) * min(1, min(w, h) / .04)
    cut = np.clip(carve(T * L, O[:, 0]), 0, 1) * (O[:, 1] > h * .3) if carve else np.zeros(len(v))
    v = v + n * (dent + chip - .010 * cut)[:, None]
    par = np.stack([tone - 4.0 * cut, age * (1 - cut), np.zeros(len(v)), wear + .8 * np.clip(-chip / .006, 0, 1)], 1)
    put(kind, v, f, gs, par)
    for side in (0, 1):  # end grain
        if not ends[side]:
            continue
        ring = v[-len(o):] if side else v[:len(o)]
        gr = gs[-len(o):] if side else gs[:len(o)]
        mid, gm = ring.mean(0), gr.mean(0)
        K = max(2, int(min(w, h) / 2 / d))
        pts, gg = [], []
        for k in range(K + 1):
            z = 1 - k / K if k < K else .02
            pts.append(mid + (ring - mid) * z)
            gg.append(gm + (gr - gm) * z)
        pts, gg = np.concatenate(pts), np.concatenate(gg)
        out = F[0] * (1 if side else -1)
        rr = np.hypot(gg[:, 1] - s0[1], gg[:, 2] - s0[2])
        hollow = .0016 * np.sin(rr * 380 + 4 * noise(gg * 20)) + .003 * noise(gg * 30)
        spl = np.abs(noise(np.stack([gg[:, 0] * 0 + s0[0], np.arctan2(gg[:, 2] - s0[2], gg[:, 1] - s0[1]) * 6, rr * 4], 1)))
        hollow -= .012 * np.clip(1 - spl / .05, 0, 1) * split
        hollow[:len(o)] = 0
        pts = pts + out * hollow[:, None]
        put(kind, pts, grid(K + 1, len(o), wrap_v=True, flip=not side), gg, np.stack([np.full(len(pts), tone), np.full(len(pts), age), np.ones(len(pts)), np.full(len(pts), wear)], 1))
    if not make_low:
        return
    # light: eight sides (four when small), ends drawn in like the worn ones
    small = plain or min(w, h) < .035
    lo = np.array([(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]) * .985 if small else outline(w, h, r * .75, 0)[0]
    m = len(lo)
    eb = min(.4 / max(segs, 1), r * .8 / L)
    ts = np.unique(np.concatenate([np.linspace(0, 1, segs + 1), rows]))
    rows = [(0, 1 - .45 * r / min(w, h) * (0 if small else 1))] * (0 if small else 1) + [(max(x, eb) if x < .5 else min(x, 1 - eb), 1.0) if not small else (x, 1.0) for x in ts] + [(1, 1 - .45 * r / min(w, h))] * (0 if small else 1)
    v = np.concatenate([place(np.full(m, x), lo * z) for x, z in rows])
    f = grid(len(rows), m, wrap_v=True)
    if ends[0]:
        f.append(list(range(m))[::-1])
    if ends[1]:
        f.append([(len(rows) - 1) * m + i for i in range(m)])
    low(v, f)


def _rope(tube, n, dense, closed, rough, path, kind, par):
    P, G, _ = tube(np.arange(n), dense, True)
    f = grid(n, dense, wrap_u=closed, wrap_v=True)
    if not closed:
        f += [list(range(dense))[::-1], [(n - 1) * dense + i for i in range(dense)]]
        f = [q for q in f if len(q) == 4] + [[q[0], q[i], q[i + 1]] for q in f if len(q) > 4 for i in range(1, len(q) - 1)]
    if rough:
        P = P + unit(P - np.repeat(path, dense, 0)) * (rough * fbm(P * 40, 2))[:, None]
    put(kind, P, f, G + RNG[0].uniform(0, 50, 3), par)


def sweep(path, r, kind, sides=6, dense=16, par=(0, .5, 0, .5), twist=0.0, strands=0, closed=False, flat=1.0, low_every=1, make_low=True, rough=.0015, make_high=True):
    """A round thing along a line of points (n, 3): iron rod, rope (strands > 0: laid of so many), a rolled hem. r may be a list."""
    path = np.asarray(path, float)
    n = len(path)
    r = np.broadcast_to(np.asarray(r, float), n)
    if strands and not closed:  # the lay of the rope needs many more rings than its way
        way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        k = max(1, math.ceil(way[-1] / (n - 1) / .003))
        if k > 1:
            if make_low:
                sweep(path, r, kind, sides=sides, flat=flat, low_every=low_every, make_high=False)
            i = np.arange((n - 1) * k + 1) / k
            path, r, make_low = np.stack([np.interp(i, np.arange(n), path[:, c]) for c in range(3)], 1), np.interp(i, np.arange(n), r), False
            for _ in range(2):  # (its corners rounded)
                path[1:-1] = (path[:-2] + path[1:-1] * 2 + path[2:]) / 4
            n = len(path)
    tan = unit(np.roll(path, -1, 0) - np.roll(path, 1, 0)) if closed else unit(np.gradient(path, axis=0))
    a = np.array((0, 0, 1.)) if abs(tan[0][2]) < .9 else np.array((1., 0, 0))
    A = []
    for t in tan:  # carried along without turning
        a = unit(a - t * (a @ t))
        A.append(a)
    A = np.array(A)
    B = np.cross(tan, A)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])

    def tube(idx, sd, real):
        ang = np.arange(sd) * math.tau / sd
        R_ = np.repeat(r[idx], sd)
        an = np.tile(ang, len(idx))
        W = np.repeat(way[idx], sd)
        if strands and real:
            R_ = R_ * (1 - .30 * (1 - np.abs(np.cos((an * strands + W * twist * strands) / 2))) ** 1.0)
        ca, sa = np.cos(an) * R_, np.sin(an) * R_ * flat
        P = np.repeat(path[idx], sd, 0) + ca[:, None] * np.repeat(A[idx], sd, 0) + sa[:, None] * np.repeat(B[idx], sd, 0)
        return P, np.stack([W, an * r[0] + (W * twist * r[0] if strands else 0), R_], 1), an
    if make_high:
        _rope(tube, n, dense, closed, rough, path, kind, par)
    if make_low:
        idx = np.arange(0, n, low_every)
        if not closed and idx[-1] != n - 1:
            idx = np.append(idx, n - 1)
        P, _, _ = tube(idx, sides, False)
        f = grid(len(idx), sides, wrap_u=closed, wrap_v=True)
        if not closed:
            f += [list(range(sides))[::-1], [(len(idx) - 1) * sides + i for i in range(sides)]]
        low(P, f, True)


def nail(p, n, r=.011, kind='nail', square=False):
    """A forged head on a surface: only in the dense mesh."""
    n = unit(n)
    a = unit(np.cross(n, (0.3, .5, .8)))
    b = np.cross(n, a)
    rows = [(1.0, 0), (1.0, .25), (.85, .42), (.5, .55), (.02, .6)]
    k = 10
    v = np.concatenate([[np.asarray(p) + (math.cos(t) * r * s * (1 + .12 * math.sin(3 * t + rows[0][0]))) * a + (math.sin(t) * r * s) * b + n * (r * z) for t in np.arange(k) * math.tau / k] for s, z in rows])
    put(kind, v, grid(len(rows), k, wrap_v=True), v * 1.0 + rnd(9), (.1, .4, 0, .8))


def skin(v, f, kind, par, lo_f=None, grain=None, smooth=True):
    """A ready mesh of quads (a cloth, a turned stone) as the dense one."""
    put(kind, v, f, v if grain is None else grain, par, smooth)


def lathe(profile, kind, par, a0=0.0, a1=math.tau, dense=.010, lo_segs=12, lo_rows=None, shake=.004, joints=0, chips=.5, seed=0.0, cap=False, center=(0, 0), wave=None, worn=1.0):
    """A turned or carved stone: profile [(radius, height)] from below, outside to the right of its way. joints: cut into so many blocks round it.
    lo_rows: which points of the profile the light mesh keeps (all). wave(angle, height) -> how much is added to the radius (gadroons, scallops). worn: how round its
    edges have gone (0 for what is small or soft)."""
    prof = np.asarray(profile, float)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    n = max(8, int(way[-1] / dense))
    s = np.unique(np.concatenate([np.linspace(0, way[-1], n), way]))
    R_, Z = np.interp(s, way, prof[:, 0]), np.interp(s, way, prof[:, 1])
    full = abs(a1 - a0 - math.tau) < 1e-6
    m = int((a1 - a0) * R_.max() / dense)
    ang = np.linspace(a0, a1, m, endpoint=not full)
    S, AN = np.repeat(s, m), np.tile(ang, len(s))
    RR, ZZ = np.repeat(R_, m), np.repeat(Z, m)
    if wave is not None:
        RR = RR + wave(AN, ZZ, S)
    v = np.stack([center[0] + RR * np.cos(AN), center[1] + RR * np.sin(AN), ZZ], 1)
    f = grid(len(s), m, wrap_v=full, flip=False)
    N = normals(v, f)
    # how sharp the profile turns here: only edges break
    t = unit(np.diff(prof, axis=0))
    turn = np.concatenate([[0], np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)) * np.sign(t[:-1, 0] * t[1:, 1] - t[:-1, 1] * t[1:, 0]), [0]])
    edge = np.max([np.clip(c_ / 1.2, 0, 1) * np.exp(-((S - w_) / .022) ** 2) for w_, c_ in zip(way, turn)] + [np.zeros(len(S))], axis=0)
    q = v + seed
    d = shake * fbm(q * 5, 3) - .0015 * np.clip(noise(q * 45), 0, 1)
    d -= .055 * chips * np.clip(noise(q * 7 + 9) + .35 * noise(q * 19) - .22, 0, 1) * edge
    d -= .006 * edge * worn
    if joints:
        w = (a1 - a0) / joints
        x = np.abs(((AN - a0 + .02 * noise(np.stack([S * 6, AN * 0, AN * 0], 1) + seed)) / w + .5) % 1 - .5) * w * np.maximum(RR, .05)
        d -= .016 * np.clip(1 - x / .010, 0, 1) + .006 * np.clip(1 - x / .030, 0, 1) ** 2
        block = np.floor((AN - a0) / w) % joints
        tone = np.array([rnd(.50) for _ in range(joints)])[block.astype(int)]
        tilt = np.array([rnd(.006) for _ in range(joints)])[block.astype(int)]
        d += tilt
    else:
        tone = 0
    v = v + N * d[:, None]
    P = np.tile(np.asarray(par, float), (len(v), 1))
    P[:, 0] += tone
    P[:, 3] += .8 * edge * worn
    put(kind, v, f, v + seed, P)
    rows = prof if lo_rows is None else prof[lo_rows]
    k = lo_segs if full else lo_segs + 1
    la = np.linspace(a0, a1, k, endpoint=not full)
    lv = np.concatenate([[(center[0] + (r + (wave(np.array([a]), np.array([z]), np.array([0.]))[0] if wave is not None else 0)) * math.cos(a), center[1] + (r + (wave(np.array([a]), np.array([z]), np.array([0.]))[0] if wave is not None else 0)) * math.sin(a), z) for a in la] for r, z in rows])
    f = grid(len(rows), k, wrap_v=full)
    if full and lo_segs >= 24:  # in six pieces, so that the wide rings lie well in the picture
        w, parts = lo_segs // 6, []
        for c_ in range(6):
            keep = [q_ for n_, q_ in enumerate(f) if (n_ % k) // w == c_]
            use = sorted({i_ for q_ in keep for i_ in q_})
            at_ = {i_: n_ for n_, i_ in enumerate(use)}
            low(lv[use], [[at_[i_] for i_ in q_] for q_ in keep], True)
    else:
        low(lv, f, True)
