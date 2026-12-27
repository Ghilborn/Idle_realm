"""The log houses: hewn logs that pass each other at the corners, daub in their joints, split shakes, a footing and a chimney of field stones.
Their surfaces are sculpted for them (sculpt/log_faces.py -> kit_log_*.png); the models carry the large shapes. Called by old_pieces.py;
the old scripts still say how large each piece is and where its openings are. Old axes: x east, y north, z up."""
import math, os, sys
import numpy as np
import old_kit as old
from setkit.core import add, material
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sculpt'))
import log_faces as LF

W = old.wall3d
hsh = old.kit4_solid.hsh
VAR = [0]  # which of its variants a piece is
WAY = [0]  # 1: a wall that looks east; its logs lie half a log higher, so that they notch with the others
X, Y, Z = np.eye(3)
SLOT = {'wall_a': 37, 'wall_b': 38, 'roof': 39, 'stone': 40, 'trim': 41, 'hood': 42}  # (kit.json, "own": these layers of a log house are drawn from kit_log)
STOREY, LONG = LF.STOREY, LF.LONG
SHAKES = np.load(os.path.join(os.path.dirname(os.path.abspath(LF.__file__)), 'log_shakes.npy'))
STONES = np.load(os.path.join(os.path.dirname(os.path.abspath(LF.__file__)), 'log_stones.npz'))


def own(slot, f=1.0, shade=.40):
    """The material of a sculpted face. f: darker than it is painted (a number or three)."""
    t = tuple(float(v) for v in np.round(np.clip(np.ones(3) * f, 0, 1) * 100) / 100)
    # (hood: the roof's own layer, but its picture stays where the model puts it)
    m = material('own_%s_%02x%02x%02x_%d' % (slot, *(int(v * 100) for v in t), round(shade * 100)), SLOT[slot], t)
    m['shade'] = shade
    return m


def emit(faces, planes=(), at=(0, 0), up=0.0, smooth=False):
    """faces: [(corners in the old axes, material, the way it looks, where a point lies in its picture)]. smooth: the light runs round their edges."""
    vs, fs, uvs, ms, key = [], [], [], [], {}
    for pts, m, n, uv in faces:
        pts = [np.asarray(p, float) for p in pts]
        if callable(uv):
            t = [uv(p) for p in pts]
        else:
            t = [np.asarray(q, float) for q in uv]
        c = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if len(pts) > 3:
            c = c + np.cross(pts[2] - pts[0], pts[3] - pts[0])
        if c @ np.asarray(n, float) < 0:
            pts, t = pts[::-1], t[::-1]
        both = [np.concatenate([p, q]) for p, q in zip(pts, t)]  # (the place in the picture is cut along with the face)
        both = clip(both, planes)
        if not both:
            continue
        f, g_ = [], []
        for q in both:
            g = (q[0] - at[0], q[2] + up, -(q[1] - at[1]))
            k = tuple(round(v, 4) for v in g)
            if not smooth or k not in key:
                key[k] = len(vs)
                vs.append(g)
            if key[k] not in f:
                f.append(key[k])
                g_.append((q[3], q[4]))
        if len(f) < 3:
            continue
        fs.append(f), ms.append(m), uvs.extend(g_)
    if fs:
        add(vs, fs, uvs, ms, smooth)


def clip(pts, planes):
    for a, b, c, d in planes:
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            dp, dq = a * p[0] + b * p[1] + c * p[2] + d, a * q[0] + b * q[1] + c * q[2] + d
            if dp >= -1e-7:
                out.append(p)
            if (dp > 1e-7 and dq < -1e-7) or (dp < -1e-7 and dq > 1e-7):
                out.append(p + (q - p) * (dp / (dp - dq)))
        pts = out
        if len(pts) < 3:
            return []
    return pts


# ---- trim: timbers, boards, iron, bark --------------------------------------------------------------------------------------------
def band(name, lo=0.0, hi=1.0):
    """Two heights in the sheet of trim."""
    a, h = LF.TRIM[name]
    return (a + h * lo) / 2, (a + h * hi) / 2


def bar(c, A, B, N, a, b, t, strip='beam_b', dice=0.0, f=1.0, bev=.012, sides='tbse', grain=1.0, planes=(), at=(0, 0), up=0.0, back=False):
    """A squared timber: c its middle, A along it, B up its face, N out of its face, half its length, height and thickness.
    sides: t top, b bottom, s start, e end. The worn edges of the picture lie along its own."""
    c, A, B, N = (np.asarray(v, float) for v in (c, A, B, N))
    v0, v1 = band(strip, .02, .98)
    u0 = dice * 7.31 % 1
    k = grain * .5 / max(b * 2 / LF.TRIM[strip][1], .30) / 2  # narrow timbers have a finer grain
    U = lambda s: u0 + s * k
    V = lambda s: v0 + (v1 - v0) * (s / b + 1) / 2
    P = lambda s, q, h: c + A * s + B * q + N * h
    e = min(bev, t * .8, b * .5)
    m, dark = own('trim', f), own('trim', np.asarray(f) * .80)
    q = lambda *p: ([P(*v) for v in p])
    faces = [(q((-a + e, -b + e, t), (a - e, -b + e, t), (a - e, b - e, t), (-a + e, b - e, t)), m, N, [(U(-a + e), V(-b + e)), (U(a - e), V(-b + e)), (U(a - e), V(b - e)), (U(-a + e), V(b - e))])]
    vm = (v0 + v1) / 2
    w = min(.24 * (v1 - v0), 2 * t / LF.TRIM[strip][1] * (v1 - v0) / 2 * .5)
    for on, sg in (('t' in sides, 1), ('b' in sides, -1)):
        if on:
            vb, ve = V(sg * (b - e)), V(sg * b)
            faces.append((q((-a + e, sg * (b - e), t), (a - e, sg * (b - e), t), (a, sg * b, t - e), (-a, sg * b, t - e)), m, N + B * sg, [(U(-a + e), vb), (U(a - e), vb), (U(a), ve), (U(-a), ve)]))
            faces.append((q((-a, sg * b, t - e), (a, sg * b, t - e), (a, sg * b, -t), (-a, sg * b, -t)), m if sg > 0 else dark, B * sg, [(U(-a), vm - w), (U(a), vm - w), (U(a), vm + w), (U(-a), vm + w)]))
    for on, sg in (('s' in sides, -1), ('e' in sides, 1)):
        if on:
            faces.append((q((sg * (a - e), -b + e, t), (sg * (a - e), b - e, t), (sg * a, b, t - e), (sg * a, -b, t - e)), dark, N + A * sg, [(U(sg * (a - e)), V(-b + e)), (U(sg * (a - e)), V(b - e)), (U(sg * a), V(b)), (U(sg * a), V(-b))]))
            faces.append((q((sg * a, -b, t - e), (sg * a, b, t - e), (sg * a, b, -t), (sg * a, -b, -t)), dark, A * sg, [(U(0), V(-b)), (U(0), V(b)), (U(2 * t), V(b)), (U(2 * t), V(-b))]))
    emit(faces, planes, at, up)


def plate(c, A, B, N, a, b, dice=0.0, f=1.0, at=(0, 0), up=0.0, tip=.0, thick=.012):
    """A forged strap with nails, its end drawn out to a point."""
    v0, v1 = band('iron', .04, .96)
    P = lambda s, q, h=0.0: np.asarray(c, float) + A * s + B * q + N * h
    U = lambda s: dice * .7 + (s + a) / LONG
    m = own('trim', f)
    line = [(-a, 1), (a - tip, 1)] + ([(a, .15)] if tip else [])
    faces = []
    for (s0, w0), (s1, w1) in zip(line, line[1:]):
        faces.append(([P(s0, -b * w0, thick), P(s1, -b * w1, thick), P(s1, b * w1, thick), P(s0, b * w0, thick)], m, N, [(U(s0), v0), (U(s1), v0), (U(s1), v1), (U(s0), v1)]))
        faces.append(([P(s0, b * w0, thick), P(s1, b * w1, thick), P(s1, b * w1, 0), P(s0, b * w0, 0)], m, B, [(U(s0), v1), (U(s1), v1), (U(s1), v1 - .008), (U(s0), v1 - .008)]))
    emit(faces, (), at, up)


def peg(c, N, r=.013, out=.012, at=(0, 0), up=0.0, f=.8):
    """A wooden peg, or a nail."""
    N = np.asarray(N, float)
    S = np.cross(Z, N) if abs(N[2]) < .9 else X
    S = S / np.linalg.norm(S)
    T = np.cross(N, S)
    ring = [S * math.cos(g) + T * math.sin(g) for g in (math.tau * i / 4 + .4 for i in range(4))]
    mid, (v0, v1) = LF.ENDS[1], band('loose')
    uv = lambda d, k: ((mid[0] + d @ S * k) / LONG, v0 + (mid[1] + d @ T * k) / 2)
    m = own('trim', f)
    faces = [([c + d * r * .8 + N * out for d in ring], m, N, [uv(d, .09) for d in ring])]
    faces += [([c + p * r * 1.1, c + q * r * 1.1, c + q * r * .8 + N * out, c + p * r * .8 + N * out], m, p + q, [uv(p, .12), uv(q, .12), uv(q, .09), uv(p, .09)]) for p, q in zip(ring, ring[1:] + ring[:1])]
    emit(faces, (), at, up)


def round_end(e, U, tilt, r, k, f=1.0, planes=(), at=(0, 0), up=0.0, n=12, wob=.035):
    """The sawn end of a log, with its rings and splits; its rim is worn round. tilt: the way the cut looks."""
    tilt = np.asarray(tilt, float) / np.linalg.norm(tilt)
    S = np.cross(Z, U) if abs(U[2]) < .9 else X
    S = S / np.linalg.norm(S)
    T = np.cross(U, S)
    (mx, my), (v0, v1) = LF.ENDS[k % 6], band('loose')
    dirs = [S * math.cos(g) + T * math.sin(g) for g in (math.tau * i / n + .2 for i in range(n))]
    q = [1 + wob * (hsh(i, k, 31) - .5) * 2 for i in range(n)]
    lean = lambda p: p - U * ((p - e) @ tilt) / (tilt @ U)
    face = [lean(e + d * r * w * .86) for d, w in zip(dirs, q)]
    rim = [lean(e + d * r * w) - U * r * .16 for d, w in zip(dirs, q)]
    uv = lambda d, s: ((mx + d @ S * s) / LONG, v0 + (my + d @ T * s) / 2)
    m = own('trim', f)
    faces = [(face, m, U, [uv(d, .132) for d in dirs])]
    faces += [([rim[i], rim[(i + 1) % n], face[(i + 1) % n], face[i]], own('trim', np.asarray(f) * .85), dirs[i] + dirs[(i + 1) % n] + U, [uv(dirs[i], .153), uv(dirs[(i + 1) % n], .153), uv(dirs[(i + 1) % n], .132), uv(dirs[i], .132)]) for i in range(n)]
    emit(faces, planes, at, up)


def pole(cols, planes=(), at=(0, 0), up=0.0, dice=0.0, f=1.0, strip='bark', n=7, seen=None, turns=1.0):
    """A round timber through cols [(middle, radius)]. seen: only the arc round this way."""
    U = cols[-1][0] - cols[0][0]
    U = U / np.linalg.norm(U)
    S = np.cross(Z, U)
    S = S / np.linalg.norm(S)
    T = np.cross(U, S)
    gs = [math.tau * i / n for i in range(n + 1)]
    v0, v1 = band(strip, .02, .98)
    faces, s, m = [], [0], own('trim', f)
    for (a, _), (b, _) in zip(cols, cols[1:]):
        s.append(s[-1] + np.linalg.norm(b - a))
    for i, ((c0, r0), (c1, r1)) in enumerate(zip(cols, cols[1:])):
        for j in range(n):
            a, b = (S * math.cos(g) + T * math.sin(g) for g in gs[j:j + 2])
            if seen is not None and (a + b) @ seen < -.35:
                continue
            u = [dice * 5.3 + v / LONG * turns for v in s[i:i + 2]]
            va, vb = (v0 + (v1 - v0) * (abs(q * 2 / n - 1)) for q in (j, j + 1))  # (there and back, so that it closes)
            faces.append(([c0 + a * r0, c1 + a * r1, c1 + b * r1, c0 + b * r0], m, a + b, [(u[0], va), (u[1], va), (u[1], vb), (u[0], vb)]))
    emit(faces, planes, at, up, True)


# ---- walls ------------------------------------------------------------------------------------------------------------------------
class Logs:
    """A wall of logs, kept as numbers until a piece asks for its part of it."""
    def __init__(self, wf, length, z0, z1, holes, ends):
        self.wf, self.length, self.z0, self.z1, self.holes, self.ends = wf, length, z0, z1, holes, ends


def rows(way, z0, z1):
    """The logs between two heights: [(its number, middle, girth)]"""
    R, out = LF.ROWS_B if way else LF.ROWS_A, []
    for n in range(-9, 40):
        mid, girth = R[n % LF.LOGS]
        z = W.PL + (n // LF.LOGS) * STOREY + mid
        if z + girth * .6 > z0 and z - girth * .6 < z1:
            out.append((n, z, girth))
    return out


def shift(n, way):
    """Where along its picture a log starts: the storeys must not look alike, but the log between two storeys belongs to both."""
    return 0.0 if n % LF.LOGS == 0 else hsh(n % LF.LOGS, n // LF.LOGS, 5 + way)


def strips(way, z0, z1):
    """The skin of a wall from below: [(number of the log, height, depth, next height, next depth)]"""
    out, R = [], rows(way, z0 - .3, z1 + .3)
    for (n, z, g), (_, z2, g2) in zip(R, R[1:]):
        P = [(z + t * g, d * g) for t, d in LF.PROFILE] + [(z2 + LF.PROFILE[0][0] * g2, LF.PROFILE[0][1] * g2)]
        out += [(n, *a, *b) for a, b in zip(P, P[1:]) if b[0] > z0 and a[0] < z1]
    return out


def on_wall(way, n, U, org=0.0):
    U = np.abs(U)
    """The place of a point of log n in the picture of its wall."""
    s = shift(n, way)
    return lambda p: ((p @ U - org) / LONG + s, (p[2] - W.PL) / STOREY)


def draw(w, own_, at, up, below=()):
    wf, U, N = w.wf, w.wf.U, w.wf.N
    way = WAY[0]
    planes = (old.rect(own_) if own_ else []) + [(a, b, -1, c) for a, b, c in below] + [(0, 0, 1, -w.z0), (0, 0, -1, w.z1)]
    org = wf.A @ U
    lo, hi = org - (.15 if w.ends[0] else 0), org + w.length + (.15 if w.ends[1] else 0)
    if own_:
        k = int(np.argmax(np.abs(U)))
        a, b = sorted((own_[2 * k] * U[k], own_[2 * k + 1] * U[k]))
        lo, hi = max(lo, a), min(hi, b)
    base = wf.A - U * org
    slot = own('wall_b' if way else 'wall_a', 1.0, .70)
    cuts = [[]]
    for q in w.holes:
        a, b, u = org + q[0], org + q[1], lambda sg, d: (*(sg * U), -sg * d)
        cuts = [c + e for c in cuts for e in ([u(-1, a)], [u(1, b)], [u(1, a), u(-1, b), (0, 0, -1, q[2])], [u(1, a), u(-1, b), (0, 0, 1, -q[3])])]
    P = lambda x, d, z: base + U * x + N * d + Z * z
    faces = [([P(lo, d0, z0), P(hi, d0, z0), P(hi, d1, z1), P(lo, d1, z1)], slot, N, on_wall(way, n, U, np.array((*at, 0)) @ np.abs(U))) for n, z0, d0, z1, d1 in strips(way, w.z0, w.z1)]
    for cut in cuts:
        emit(faces, planes + cut, at, up, True)


def gable_boards(w, own_, at, up, below):
    """A gable closed with upright boards, greyer than the logs, on a tie beam that runs from wall to wall."""
    U, N = w.wf.U, w.wf.N
    planes = old.rect(own_) + [(a, b, -1, c) for a, b, c in below]
    k = int(np.argmax(np.abs(U)))
    lo, hi = sorted((own_[2 * k] * U[k], own_[2 * k + 1] * U[k]))
    base = w.wf.A - U * (w.wf.A @ U)
    P, n = lambda x, d, z: base + U * x + N * d + Z * z, 6
    tie = w.z0 + .075
    faces = []
    for i in range(math.floor(lo * n + 1e-6), math.ceil(hi * n - 1e-6)):
        die = lambda q: hsh(i, q, 61 + WAY[0])
        j, d = int(die(1) * 3), .180
        v0, v1 = band('board', (j + .01) / 3, (j + .99) / 3)
        x0, x1, u0 = i / n, (i + 1) / n, die(3)
        m = own('trim', np.array((.98, 1.0, 1.0)) * (.72 + .28 * die(4)))
        faces.append(([P(x0, d, w.z0), P(x1, d, w.z0), P(x1, d, w.z1), P(x0, d, w.z1)], m, N, [(u0, v0), (u0, v1), (u0 + (w.z1 - w.z0) / 2.6, v1), (u0 + (w.z1 - w.z0) / 2.6, v0)]))
    emit(faces, planes, at, up)
    bar(P((lo + hi) / 2, .10, tie), U * np.sign(U[k]), Z, N, (hi - lo) / 2 + .02, .085, .155, 'beam_c', .37 + round(lo) * .25, OAK, .018, 'tb', 1.0, planes, at, up)


def corner(z0, z1, up, inward, which=''):
    """The logs of both walls run past the corner, notched over each other; no two were cut to the same length."""
    for way, U, N in ((0, X, -Y), (1, -Y, X)):
        slot, bright = own('wall_b' if way else 'wall_a'), own('wall_b' if way else 'wall_a', .95)
        for n, z, g in rows(way, z0, z1):
            if not z0 - .02 <= z < z1 - .02 and not (n % LF.LOGS == 0 and way and abs(z - z0) < .02):
                continue
            die = lambda q: hsh(n % LF.LOGS, way, q, 77 + round(z0))
            far = .22 + .26 * die(1)
            c = -N * inward + Z * z
            k, sink = .90 + .05 * die(2), (die(3) - .5) * .012
            P = LF.PROFILE + [(.36, .02)]  # over the top and down behind
            lo = z0 if way and n % LF.LOGS == 0 else -9
            for sg, reach, f in ((1, far, 1.0), (-1, .25 + .15 * die(9), .97)):  # which corner of the house: at the others a wall lies on some of them, and of what runs on behind it only the flank is seen
                if (sg > 0) == (which == ('_ne' if way else '_sw')):
                    continue
                e = c + U * sg * reach + Z * sink
                faces = []
                for (t0, d0), (t1, d1) in zip(P, P[1:]):
                    back = d1 < .2
                    q = lambda b, s, t, d: b + N * d * g * s + Z * t * g * s
                    vz = [t0, t0, t1, t1] if not back else [2 * .46 - t0 if t0 < .46 else t0, 0, 0, 0]
                    if back:
                        a0, a1 = (.46, .30) if t0 == .46 else (.30, .12)
                        vz = [a0, a0, a1, a1]
                    s_ = shift(n, way)  # the log of the wall runs on
                    far_ = s_ + sg * reach * (U @ np.abs(U)) / LONG
                    uv = [(s_, 0), (far_, 0), (far_, 0), (s_, 0)]
                    uv = [(u, (z + v * g - W.PL) / STOREY) for (u, _), v in zip(uv, vz)]
                    faces.append(([q(c, 1, t0, d0), q(e, k, t0, d0), q(e, k, t1, d1), q(c, 1, t1, d1)], slot, N * (d0 + d1) + Z * ((t0 + t1) if not back else 1.2), uv))
                emit(faces, [(0, 0, 1, -lo)], (0, 0), up, True)
                if sg > 0:
                    tilt = U + N * (die(4) - .5) * .35 + Z * (die(5) - .4) * .25
                    round_end(e + U * .0, U, tilt, g * .5 * k * 1.10, int(die(6) * 6), np.array((1 - .30 * die(8), 1 - .20 * die(8), 1.0)) * (.52 + .32 * die(7)), (), (0, 0), up)


# ---- roof -------------------------------------------------------------------------------------------------------------------------
OAK, PAINT = (.46, .40, .36), (.40, .70, .62)  # the frames are oiled dark; shutters and door wear an old green
ROOF = (.60, .74, .90)  # (the sun is warm up there: silvered wood would turn yellow)


def shakes(r, specs, only, q, at, up, above, dice=0, small=False, rim=False, quarter=None):
    """Courses of split shakes; each course is a step that the picture dresses. At the eaves and here and there one lies by itself."""
    R3 = r.R3
    clip0 = old.rect(q) + [(-a, -b, 1, -c) for a, b, c in above]
    n = LF.COURSES
    for si, sp in enumerate(specs):
        if si not in only:
            continue
        for _, p, poly in R3.refine(specs, si, R3.facets(sp, (q[0] - .6, q[1] + .6, q[2] - .6, q[3] + .6))):
            if math.hypot(p[0], p[1]) < 1e-6:
                continue
            k = 0 if abs(p[0]) < 1e-6 else 1  # the plan axis along the eaves
            sg = np.sign(p[1 - k])  # up the slope
            e0 = (sp['zeave'] - p[2]) / p[1 - k]
            seen = small or (sg > 0) == (k == 0)
            nor = np.array((-p[0], -p[1], 1.0)) / math.sqrt(p[0] ** 2 + p[1] ** 2 + 1)
            down = np.zeros(3)
            down[1 - k], down[2] = -sg, -abs(p[1 - k])
            down /= np.linalg.norm(down)
            A = np.eye(3)[k]
            hp = [(-a, -b, 0, -c) for a, b, c, _ in R3.poly_halfplanes(poly)]
            c0 = at[k]
            xs, ds = [v[0][k] for v in poly], [(v[0][1 - k] - e0) * sg for v in poly]
            x0, x1 = max(min(xs), q[2 * k]), min(max(xs), q[2 * k + 1])
            d0, d1 = min(ds), max(ds)
            if x1 - x0 < 1e-4:
                continue
            verge = sp['x1'] if sp['ridge'] == 'x' else sp['y0']  # the gable in sight
            at_verge = (0 if sp['ridge'] == 'x' else 1) == k

            def place(u, d, h):
                w = e0 + d * sg
                v = (u, w) if k == 0 else (w, u)
                return np.array((v[0], v[1], p[0] * v[0] + p[1] * v[1] + p[2])) + nor * h
            V = lambda d: (d if d < 1 else 1 + d % 1 if d % 1 > 1e-6 else 1.0) / 2 if d >= 0 else d / 2
            m, butt, side = own('roof', ROOF), own('roof', np.array(ROOF) * .80), own('trim', .62)
            if small:
                m, butt = own('roof', (.76, .92, 1.0)), own('roof', (.60, .74, .82))
            faces, ends = [], []
            if seen or rim:
                for c in range(math.floor(d0 * n + 1e-6), math.ceil(d1 * n - 1e-6)):
                    a, b = c / n, (c + 1) / n
                    if b <= d0 or a >= d1:
                        continue
                    h0, h1 = LF.EDGE + .004, LF.EDGE * .50
                    f = 0 if c else 1  # (the lowest course reaches out)
                    va = (c % (2 * n)) / (2 * n) if c < n else .5 + (c % n) / (2 * n)
                    vb = va + 1 / (2 * n)
                    if small:  # (a dormer's roof lies high: little moss)
                        va, vb = va % .5 + .5, va % .5 + .5 + 1 / (2 * n)
                    if seen and quarter is not None:
                        faces += cleft(n + c % n if small else c, c / n, k, c0, x0, x1, quarter, place, va, m, butt, nor, down)
                    elif seen:
                        faces.append(([place(x0, a, h0), place(x1, a, h0), place(x1, b, h1), place(x0, b, h1)], m, nor, [((x0 - c0) / LONG, va), ((x1 - c0) / LONG, va), ((x1 - c0) / LONG, vb), ((x0 - c0) / LONG, vb)]))
                        faces.append(([place(x0, a, h1 - .01), place(x1, a, h1 - .01), place(x1, a, h0), place(x0, a, h0)], butt, down, [((x0 - c0) / LONG, va + .004), ((x1 - c0) / LONG, va + .004), ((x1 - c0) / LONG, va + .022), ((x0 - c0) / LONG, va + .022)]))
                    b = min(b, d1)
                    if at_verge and x0 - 1e-4 < verge < x1 + 1e-4:  # the stepped ends of the courses over the gable
                        w = .045 + .055 * hsh(c, 7, k)
                        E = lambda d, h, o: place(verge + (w * o if k == 0 else -w * o), d, h)
                        v0, v1 = band('loose', .1, .5)
                        out = A if k == 0 else -A
                        u = (LF.SHAKES[c % 4][0] + .04) / LONG
                        ends.append(([E(a - .03, h0 + .008, 1), E(b, h1 + .008, 1), E(b, h1 - .07, 1), E(a - .03, h0 - .10, 1)], own('trim', .72), out, [(u, v0), (u, v1), (u + .012, v1), (u + .012, v0)]))
                        ends.append(([E(a - .03, h0 + .008, 0), E(a - .03, h0 + .008, 1), E(b, h1 + .008, 1), E(b, h1 + .008, 0)], own('trim'), nor, [(u, v0), (u + w / LONG, v0), (u + w / LONG, v1), (u, v1)]))
                        ends.append(([E(a - .03, h0 + .008, 0), E(a - .03, h0 + .008, 1), E(a - .03, h0 - .10, 1), E(a - .03, h0 - .10, 0)], own('trim', .6), down, [(u, v0), (u + w / LONG, v0), (u + w / LONG, v0 + .01), (u, v0 + .01)]))
            if quarter is not None:  # (the lowest hang over)
                hp = [pl for pl in hp if abs(pl[k]) > 1e-4 or pl[1 - k] * sg < 0]
            emit(faces, clip0 + hp, at, up)
            emit(ends, clip0 if small else [pl for pl in clip0 if not (abs(pl[k]) > .5)], at, up)
            if not seen:
                continue

            def lone(u, d, wide, long_, h, lift, turn, i, f):
                """A shake that lies by itself."""
                (sx, sw), (v0, v1) = LF.SHAKES[i % 4], band('loose', .0, .96)
                C = lambda s, t, z_: place(u + s + turn * t, d + t, h + (lift if t < .001 else 0) * 1 + z_)
                lo, hi_ = .0, long_
                t = .050
                U0, U1 = sx / LONG, (sx + sw) / LONG
                g = [C(-wide / 2, lo, 0), C(wide / 2, lo, 0), C(wide / 2, hi_, -h * .80), C(-wide / 2, hi_, -h * .80)]  # (its upper end goes under the course above)
                b = [v - nor * t for v in g]
                mm, dd = own('trim', f), own('trim', f * .85)
                out = [(g, mm, nor, [(U0, v0), (U1, v0), (U1, v1), (U0, v1)]),
                       ([b[0], b[1], g[1], g[0]], dd, down, [(U0, v0 + .01), (U1, v0 + .01), (U1, v0 + .025), (U0, v0 + .025)]),
                       ([b[1], b[2], g[2], g[1]], dd, A, [(U1 - .01, v0), (U1 - .01, v1), (U1, v1), (U1, v0)]),
                       ([b[0], b[3], g[3], g[0]], dd, -A, [(U0 + .01, v0), (U0 + .01, v1), (U0, v1), (U0, v0)])]
                emit(out, clip0 + [pl for pl in hp if abs(pl[k]) > .5 or small is False and pl[1 - k] * sg < 0], at, up)

            for j in range(1 if small else 2):  # some that the wind has lifted, or that somebody mended
                z = lambda s: hsh(j, s, 91 + dice + 7 * k)
                u, c = math.floor(x0 + .01) + .12 + .76 * z(1), int(z(2) * n)
                cell = math.floor(d0 + .01)
                d = cell + c / n - .01 - .03 * z(3)
                if z(9) > .62 or d < .05 or not (x0 + .1 < u < x1 - .1 and d0 < d < d1 - .3):
                    continue
                lone(u, d, .13 + .13 * z(4), .26, LF.EDGE + .014 + .012 * z(5), .010 + .022 * z(6), (z(7) - .5) * .22, int(z(8) * 8), .78 + .22 * z(10))


def cleft(c, d0, k, c0, x0, x1, quarter, place, va, m, butt, nor, down):
    """One course of a cell, shake by shake, as they lie in the picture."""
    n, out = LF.COURSES, []
    mine = SHAKES[SHAKES[:, 0] == (c if c < n else n + c % n)]
    A = np.eye(3)[k]
    left = c0 - .5 - quarter  # where the picture begins
    for _, a, b, mid, slip, tilt, thick in mine:
        for turn in (-4, 0, 4):
            u0, u1 = a + turn + left, b + turn + left
            s0, s1 = max(u0, x0), min(u1, x1)
            if s1 - s0 < .004:
                continue
            far = lambda u: slip + tilt * (u - left - turn - mid)  # how far its end lies up from the line, in units down the slope
            g = [far(s0) / LF.SLOPE, far(s1) / LF.SLOPE]
            e = [v - (.055 + .085 * hsh(round(a * 31), 5) if d0 == 0 else 0) for v in g]  # the lowest hang over the eaves
            b0, b1 = d0 + e[0], d0 + e[1]
            top = d0 + 1 / n + .085
            h1 = thick * .50
            hang = -.012 if d0 == 0 else LF.EDGE * .36
            U = lambda u: (u - c0) / LONG
            V = lambda d: va + (d - d0) / 2
            v = [V(d0 + g[0]) + .002, V(d0 + g[1]) + .002]
            thick_ = thick + .004
            out.append(([place(s0, b0, thick_), place(s1, b1, thick_), place(s1, top, h1), place(s0, top, h1)], m, nor, [(U(s0), v[0]), (U(s1), v[1]), (U(s1), V(top)), (U(s0), V(top))]))
            out.append(([place(s0, b0, hang), place(s1, b1, hang), place(s1, b1, thick_), place(s0, b0, thick_)], butt, down, [(U(s0), v[0] + .003), (U(s1), v[1] + .003), (U(s1), v[1] + .016), (U(s0), v[0] + .016)]))
    return out


def branch(P0, P1, r, own_, at, up, n, mark=0, dice=0.0, tie=None, sawn=False):
    """A rough pole across the roof from cell to cell. mark: 1 a rope holds it, 2 a stone. n: away from the slope."""
    U = (P1 - P0) / np.linalg.norm(P1 - P0)
    axis = int(np.argmax(np.abs(U)))
    U = U if U[axis] > 0 else -U
    out = np.array((n[0], n[1], 0)) / max(math.hypot(n[0], n[1]), 1e-6) if tie is None else np.asarray(tie, float)
    lo, hi = max(own_[2 * axis], min(P0[axis], P1[axis])), min(own_[2 * axis + 1], max(P0[axis], P1[axis]))
    c0 = P0 - U * P0[axis]
    planes = old.rect(own_)
    for cell in range(math.floor(lo + .5), math.ceil(hi + .5)):
        x0, x1 = max(lo, cell - .5), min(hi, cell + .5)
        if x1 - x0 < .03:
            continue
        die = lambda k: hsh(k, round(dice * 97), VAR[0], 5)
        cols = [(c0 + U * x0, r)]
        if x1 - x0 > .8:
            for j, x in enumerate((-.18, .17)):
                cols.append((c0 + U * (cell + x + .08 * (die(j) - .5)) + out * (die(j + 3) - .5) * .07 + Z * (die(j + 5) - .3) * .035, r * (.80 + .42 * die(j + 7))))
        cols.append((c0 + U * x1, r))
        pole(cols, planes, at, up, dice + cell * .25, 1.0, 'bark', 6, out + Z)
        if x1 == hi and (sawn or hi == max(P0[axis], P1[axis])):
            round_end(c0 + U * x1, U, U + Z * .1, r, 2, 1.0, planes, at, up, 7)
        if (mark == 1 or not mark and die(20) > .55) and x1 - x0 > .8:  # two turns of rope, and its end up the slope
            c, rr = cols[1]
            up_ = np.cross(U, n)
            up_ = up_ if up_[2] > 0 else -up_
            m = old.surface(W.srgb_lin('#a58a5e'), 'thatch')
            uv = lambda p: (p @ U / 1.2, p @ up_ / 1.2)
            faces = []
            for s in (-.022, .022):
                ring = [out * math.cos(g) + Z * math.sin(g) for g in (math.radians(a) for a in (-30, 40, 110, 180))]
                faces += [([c + U * (s - .017) + a * (rr + .012), c + U * (s + .017) + a * (rr + .012), c + U * (s + .017) + b * (rr + .012), c + U * (s - .017) + b * (rr + .012)], m, a + b, uv) for a, b in zip(ring, ring[1:])]
            a, b = c + n * (rr * .3) + up_ * .02, c + up_ * .52 - n * .035 + U * .05
            faces.append(([a - U * .014, a + U * .014, b + U * .012, b - U * .012], m, n, uv))
            emit(faces, planes, at, up)
        if mark == 2 and x1 - x0 > .8:  # a field stone leans on it
            up_ = np.cross(U, n)
            up_ = up_ if up_[2] > 0 else -up_
            rock(c0 + U * (cell + .2 * (die(15) - .5)) + up_ * (r + .085) + n * .03, U, up_, n, .13, .10, .08, dice, planes, at, up)


# ---- stone ------------------------------------------------------------------------------------------------------------------------
FOOT_V = LF.FOOTING / 2


def out_of(name, u, z):
    """How far the stones of a sheet stand out at a place (units along, units up)."""
    H = STONES[name].astype(float)
    x, y = u * 32 - .5, min(max(z * 32 - .5, 0), H.shape[0] - 1.001)
    i, j = math.floor(x), math.floor(y)
    a, b = x - i, y - j
    return (H[j, i % 128] * (1 - a) + H[j, (i + 1) % 128] * a) * (1 - b) + (H[j + 1, i % 128] * (1 - a) + H[j + 1, (i + 1) % 128] * a) * b


def masonry(sheet, base, U, N, us, zs, start, flip=1, f=1.0, planes=(), at=(0, 0), up=0.0, deep=1.0, square=(), far=lambda z: 1.0, low=0.0, extra=None):
    """A grid over a sheet of field stones that stands out as they do. us: places along U from base; start: where in the sheet us = 0 lies;
    square: the ends of us where the wall turns, kept in line with the other side."""
    P, T = [], []
    v0 = 0 if sheet == 'footing' else FOOT_V
    h_ = LF.FOOTING if sheet == 'footing' else LF.STACK
    for z in zs:
        row = []
        for u in us:
            d = out_of(sheet, start + flip * u, z - low) * deep
            row.append(base + U * u * far(z) + N * d + Z * z)
        P.append(row)
    m = own('stone', f, .30)
    faces = []
    for j in range(len(zs) - 1):
        for i in range(len(us) - 1):
            uv = [((start + flip * us[i + a]) / LONG, v0 + (zs[j + b] - low) / 2) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            faces.append(([P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]], m, N, uv))
    emit(faces, planes, at, up, True)
    return P


def rock(c, U, V, N, a, b, h, dice, planes=(), at=(0, 0), up=0.0, f=1.0):
    """One field stone that lies free."""
    m, n = own('stone', f, .3), 7
    ring = lambda s, q: [c + (U * math.cos(g) * a + V * math.sin(g) * b) * s * (.85 + .3 * hsh(i, round(dice * 99), 9)) + N * q for i, g in enumerate(math.tau * i / n + .3 for i in range(n))]
    low, mid, top = ring(1.0, -h * .8), ring(1.0, h * .1), ring(.62, h * .85)
    sx = (dice * 7.7) % 1
    uv = lambda p: (sx + (p - c) @ U / LONG, 1 - LF.RAW / 4 + ((p - c) @ V + (p - c) @ N) / 2)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        o = low[i] + low[j] - 2 * c
        faces += [([low[i], low[j], mid[j], mid[i]], m, o + N * .1, uv), ([mid[i], mid[j], top[j], top[i]], m, o + N * .2, uv)]
    faces.append((top, m, N, uv))
    emit(faces, planes, at, up, True)


GRASS = ('#4f7a26', '#5f8c30', '#416a22')


def paint(hex_, kind, f=1.0):
    """The material of an old colour, as a wall wears it."""
    keep, old.TONE[0] = old.TONE[0], .8
    m = old.surface(np.asarray(W.srgb_lin(hex_) if isinstance(hex_, str) else hex_) * f, kind)
    old.TONE[0] = keep
    return m


old.FACES.update({'earth': ('face_earth', (.341, .260, .176))})


def flat_uv(U, V, kind, dice=0.0):
    sp = old.LAYERS[old.FACES[kind][0]]['span']
    return lambda p: (p @ U / sp + dice * 5.1, p @ V / sp + dice * 3.3)


def footing(x0, x1, var, face):
    """Field stones under the lowest log: four pieces of one long row, laid in turn."""
    U, N = X, -Y
    n = max(1, round((x1 - x0) * 7))
    us = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    base = N * (face - .03)
    P = masonry('footing', base, U, N, us, (0, .13, .27, .39), var % 4 + .5, deep=1.5)
    q = lambda p, d: ((var % 4 + .5 + p[0]) / LONG, (.39 - d) / 2)
    T = P[-1]
    for i in range(0, n, 3):
        g = T[i:min(i + 3, n) + 1]
        emit([(g + [g[-1] - N * .17, g[0] - N * .17], own('stone', .8, .3), Z, [q(p, 0) for p in g] + [q(g[-1], .17), q(g[0], .17)])])
    bar(U * (x0 + x1) / 2 + N * (face + .03) + Z * .395, U, Z, N, (x1 - x0) / 2, .052, .105, 'beam_' + 'abc'[var % 3], var * .25, OAK, .014, 'tb', 1.0)  # the sill, a clean ledge over the stones
    soil(U, N, face, x0, x1, var, [(1, 0, 0, -x0), (-1, 0, 0, x1)])


def soil(U, N, face, x0, x1, var, planes=()):
    """Earth washed against the stones, and what grows there."""
    die = lambda k: hsh(k, var, 29)
    xs = [-.5, -.17 + .1 * die(1), .2 + .1 * die(2), .5]
    out = [.22, .17 + .14 * die(3), .17 + .14 * die(4), .22]
    hi = [.055, .040 + .06 * die(5), .040 + .06 * die(6), .055]
    P = lambda x, t, z: U * x + N * t + Z * z
    e = paint('#6b5a42', 'earth', .8)
    uv = flat_uv(U, N, 'earth')
    emit([([P(a, face, ha), P(b, face, hb), P(b, face + ob, .006), P(a, face + oa, .006)], e, N + Z, uv) for a, b, oa, ob, ha, hb in zip(xs, xs[1:], out, out[1:], hi, hi[1:])], planes)
    faces, uv = [], flat_uv(U, Z, 'earth')
    for k in range(3):  # tufts of grass, the blades bent over
        c = P(-.44 + .30 * k + .28 * die(10 + k), face + .08 + .11 * die(20 + k), .01)
        if not x0 < c @ U < x1:
            continue
        big = .9 + .9 * die(40 + k) ** 2
        for j in range(4):
            g = math.tau * (j / 4 + .12 * die(30 + k)) + .3
            way = U * math.cos(g) + N * (math.sin(g) * .7 + .25)
            w = (U * math.sin(g + .5) + N * math.cos(g + .5)) * .010 + U * .009
            h = (.10 + .10 * hsh(j, k, var, 2)) * big
            a, b, t = c + way * .012, c + way * .030 * big + Z * h * .62, c + way * (.075 + .04 * hsh(j, k, 3)) * big + Z * h
            col = lambda f: paint(GRASS[(j + k) % 3], 'earth', f * (.8 + .5 * hsh(j, k, 4)))
            faces += [([a - w, a + w, b + w * .8, b - w * .8], col(.75), N * .6 + Z * .6 + U * .3, uv), ([b - w * .8, b + w * .8, t], col(1.15), N * .5 + Z + U * .3, uv)]
        if die(50 + k) > .72:  # a flower
            t = c + Z * (.13 + .08 * die(60 + k)) * big + N * .02
            m = paint(('#e8dfc0', '#d9b24a', '#b98fc0')[int(die(70 + k) * 3)], 'earth', 1.6)
            faces.append(([t + U * .020, t + N * .016 + Z * .010, t - U * .020, t - N * .016 - Z * .010], m, N + Z, uv))
    emit(faces, planes)


def footing_corner(face):
    """One great stone under the corner, and a smaller one on it."""
    c = np.array((face * .35, -face * .35, 0))
    boulder(c, .27, .25, 0, .24, 3)
    boulder(c + (-.01, .02, 0), .235, .23, .22, .20, 8)


STONES_ = ((.92, .95, 1.0), (.84, .82, .78), (.74, .77, .80), (.92, .88, .80))


def boulder(c, a, b, z0, h, dice, at=(0, 0), up=0.0, n=8, flat_=.80, f=1.0):
    """A field stone that lies on its broad side."""
    x, y = dice * .77 % 1 * LONG, 2 - LF.RAW / 2
    dirs = [(math.cos(g), math.sin(g)) for g in (math.tau * i / n + .2 + dice for i in range(n))]
    k = [(.90 + .22 * hsh(i, dice, 6)) / max(abs(p) ** 3 + abs(q) ** 3, 1e-6) ** (1 / 3) for i, (p, q) in enumerate(dirs)]
    ring = lambda s, z: [np.array((c[0] + p * a * w * s, c[1] + q * b * w * s, z0 + z + .02 * h * hsh(i, dice, 8))) for i, ((p, q), w) in enumerate(zip(dirs, k))]
    rings = [(ring(.93, 0), 1.0), (ring(1.0, h * .45), .86), (ring(flat_ + .10, h * .88), .66), (ring(flat_ - .22, h), .40)]
    m, faces = own('stone', np.asarray(f) * STONES_[dice % len(STONES_)], .3), []
    per = np.cumsum([0] + [math.dist(rings[1][0][i], rings[1][0][(i + 1) % n]) for i in range(n)])
    side = lambda i, z: ((x + per[i]) / LONG, (y - .24 + z) / 2)
    top = lambda p: ((x + .5 + p[0] - c[0]) / LONG, (y + p[1] - c[1]) / 2)
    hs = (0, h * .45, h * .88, h)
    for q, ((r0, _), (r1, _)) in enumerate(zip(rings[:2], rings[1:3])):
        for i in range(n):
            j = (i + 1) % n
            o = np.array((dirs[i][0] + dirs[j][0], dirs[i][1] + dirs[j][1], .3 + q))
            faces.append(([r0[i], r0[j], r1[j], r1[i]], m, o, [side(i, hs[q]), side(i + 1, hs[q]), side(i + 1, hs[q + 1]), side(i, hs[q + 1])]))
    for i in range(n):
        j = (i + 1) % n
        q = [rings[2][0][i], rings[2][0][j], rings[3][0][j], rings[3][0][i]]
        faces.append((q, m, Z + np.array((*dirs[i], 0)) * .3, [top(p) for p in q]))
    faces.append((rings[-1][0], m, Z, [top(p) for p in rings[-1][0]]))
    emit([q for q in faces if (np.asarray(q[2]) @ (1, -1, 1.2)) > -.4], (), at, up, True)


def chimney(k):
    """Laid from the same field stones, broad where it leaves the roof, two courses of slabs under the smoke."""
    c3 = __import__('chimney3d')
    ZE, SL = c3._dims()
    top = (ZE + 1.9 * SL * .60, ZE + 1.9 * SL * .72, ZE + 1.9 * SL * .54)[k]
    w, d = (.60, .66, .56)[k], (.54, .58, .52)[k]
    foot, at, up = 2.51 - .62, (-.28, .28), .27
    n = max(4, round((top - foot) / .16))
    zs = [foot + (top - foot) * j / n for j in range(n + 1)]
    seat = foot + .52  # about where the shakes meet it
    q = lambda z_: 1 + (.30 if z_ < seat + .36 else 0) + .06 * (1 - (z_ - foot) / (top - foot))  # it grows out of a broad foot with a sloping shoulder
    H = LF.STACK
    start = (.3, 1.7, 2.9)[k]
    low = foot - .05
    for U, N, L, D, edge in ((X, -Y, w, d, 1), (Y, X, d, w, 0)):
        us = [L * (i / 4 - .5) for i in range(5)]
        pts = []
        for z in zs:
            row = []
            for i, u in enumerate(us):
                h = out_of('stack', start + u + L / 2 + (0 if edge else w), (z - low) % H) * 1.9
                p = U * u * q(z) + N * (D / 2 * q(z) - .03 + h) + Z * z
                if (i == 4) == bool(edge) and i in (0, 4):
                    p = X * (w / 2 * q(z) - .03 + h * .8) - Y * (d / 2 * q(z) - .03 + h * .8) + Z * z
                row.append(p)
            pts.append(row)
        faces = []
        for j in range(n):
            va = FOOT_V + ((zs[j] - low) % H) / 2
            vb = va + (zs[j + 1] - zs[j]) / 2
            if vb > FOOT_V + H / 2 + 1e-6:  # (the sheet ends here and begins again)
                va, vb = FOOT_V, FOOT_V + (zs[j + 1] - zs[j]) / 2
            for i in range(4):
                a = [(start + u + L / 2 + (0 if edge else w)) / LONG for u in us[i:i + 2]]
                soot = 1 - .40 * max(0, 1 - (top - zs[j]) / .35)
                faces.append(([pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]], own('stone', soot, .45), N, [(a[0], va), (a[1], va), (a[1], vb), (a[0], vb)]))
        emit(faces, (), at, up, True)
    box_stone(np.array((0, 0, top + .035)), w / 2 + .075, d / 2 + .075, .045, 1, at, up, 1.0)
    box_stone(np.array((.01, -.01, top + .120)), w / 2 + .015, d / 2 + .015, .042, 5, at, up, .9)
    a, b, z = w / 2 - .11, d / 2 - .11, top + .163
    dark, wall = own('stone', .05), own('stone', .28)
    flat_ = lambda p: (.1 + p[0] * .1, .3 + p[1] * .1)
    emit([([np.array((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], dark, Z, flat_)], (), at, up)
    for x, y, lx, ly in ((0, -1, w / 2, .055), (0, 1, w / 2, .055), (-1, 0, .055, d / 2), (1, 0, .055, d / 2)):  # its rim
        box_stone(np.array((x * (w / 2 - .055), y * (d / 2 - .055), top + .195)), lx, ly, .040, 3 + x + 2 * y, at, up, .85)


def box_stone(c, a, b, t, dice, at=(0, 0), up=0.0, f=1.0):
    """A squared slab with worn edges and uneven corners."""
    m = own('stone', np.asarray(f) * STONES_[dice % 4], .4)
    x, y, e = (dice * .77) % 1 * LONG, 2 - LF.RAW / 2, .018
    jit = lambda i, k: (hsh(i, dice, k) - .5) * .022
    sg = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    low = [c + np.array((sx * a + jit(i, 1), sy * b + jit(i, 2), -t)) for i, (sx, sy) in enumerate(sg)]
    mid = [p + Z * (2 * t - e) for p in low]
    high = [p + np.array((-sx * e, -sy * e, e)) for p, (sx, sy) in zip(mid, sg)]
    faces = [(high, m, Z, lambda p: ((x + .5 + p[0] - c[0]) / LONG, (y + p[1] - c[1]) / 2))]
    for i in range(4):
        j = (i + 1) % 4
        o = np.array((sg[i][0] + sg[j][0], sg[i][1] + sg[j][1], 0)) / 2
        L = np.linalg.norm(low[j] - low[i])
        uv = lambda z0, z1: [(x / LONG, (y + z0) / 2), ((x + L) / LONG, (y + z0) / 2), ((x + L) / LONG, (y + z1) / 2), (x / LONG, (y + z1) / 2)]
        faces += [([low[i], low[j], mid[j], mid[i]], m, o, uv(-.1, -.1 + 2 * t)), ([mid[i], mid[j], high[j], high[i]], own('stone', np.minimum(1, np.asarray(f) * np.array(STONES_[dice % 4]) * 1.2), .4), o + Z, uv(0, .03))]
    emit(faces, (), at, up)


# ---- a roof over the door, a stack of firewood ----------------------------------------------------------------------------------------
def hood():
    """A porch: two posts on stones carry a little roof of shakes over the door, a lantern hangs from it. z = 0: the front of the wall's plaster line."""
    half, out, hi, lo = 1.0, .58, 2.52, 2.27  # (wide, high and shallow: neither it nor its posts stand before the door) half its width, how far it reaches, its height at the wall and at its edge
    g = (hi - lo) / out
    nor = np.array((0, -g, 1.0)) / math.hypot(g, 1)
    down = np.array((0, -1.0, -g)) / math.hypot(g, 1)
    n = 2
    place = lambda u, d, h: np.array((u, -(out - d * out * 1.5), lo + g * d * out * 1.5)) + nor * h
    for c in range(n):
        faces = cleft(c, c / 3, 0, 0, -half, half, 1, place, c / 6, own('hood', ROOF), own('hood', np.array(ROOF) * .8), nor, down)
        emit([(p, m, w, [(a + 1.5 / LONG, b) for a, b in uv]) for p, m, w, uv in faces], [(0, -1, 0, .02), (0, 0, -1, hi + .16)])
    for s in (-1, 1):  # rafters, posts, braces
        A = down
        B = np.cross(A, X * s)
        B = B if B[2] > 0 else -B
        L = out * math.hypot(g, 1) / 2
        bar(np.array((s * (half - .03), -out / 2 - .02, (hi + lo) / 2 - .045)), A, B, X * s, L, .065, .034, 'beam_a', .3 + .2 * s, OAK, .012, 'tbe')
        x, o = s * (half - .10), out - .13
        bar(G(x, lo / 2 + .03, o - .048), Z, X * s, OUT, lo / 2 - .06, .092, .092, 'beam_b', .6 + .2 * s, OAK, .014, 'se')
        rock(G(x, .06, o - .03), X, OUT, Z, .125, .115, .085, .3 + .2 * s)
        c0, c1 = G(x, lo - .40, o - .048), G(x - s * .24, lo - .10, o - .048)
        A = (c1 - c0) / np.linalg.norm(c1 - c0)
        B = np.cross(OUT, A)
        bar((c0 + c1) / 2, A, B if B[2] > 0 else -B, OUT, .23, .046, .042, 'beam_a', .1 + .2 * s, OAK, .010, 'tb')
    bar(G(0, lo - .055, out - .175), X, Z, OUT, half + .03, .058, .055, 'beam_c', .5, OAK, .016, 'tbse')
    lantern(G(-.30, lo - .10, out - .12), 1.35)
    barrel(G(1.30, 0, .44))


def stake(x, lo, o, ways, i=0, n=1):
    """One post on its stone under the edge of a shed, with a brace up to the plate each of these ways."""
    s = -1 if i == 0 else 1
    bar(G(x, lo / 2 + .01, o - .048), Z, X * s, OUT, lo / 2 - .08, .092, .092, 'beam_b', .6 + .2 * hsh(i, n, 5), OAK, .014, 'se')
    rock(G(x, .06, o - .03), X, OUT, Z, .125, .115, .085, .3 + .23 * i)
    for t in ways:
        c0, c1 = G(x, lo - .42, o - .048), G(x + t * .24, lo - .13, o - .048)
        A = (c1 - c0) / np.linalg.norm(c1 - c0)
        U = np.cross(OUT, A)
        bar((c0 + c1) / 2, A, U if U[2] > 0 else -U, OUT, .23, .046, .042, 'beam_a', .1 + .2 * s, OAK, .010, 'tb')


def porch_post(porch, ways):
    stake(0, porch[1], porch[0] - .13, ways, len(ways), 2)


def shed(n, lean=False, straw=None, porch=(.67, 2.14, .26)):
    """A long porch before n cells, or a lean-to (lower, on trodden earth): posts on stones carry a slope of shakes. straw: lays a coat of straw on it
    instead, given (x0, x1, how far it reaches, its height at the edge, how steep it is). The posts of a porch are pieces of their own (porch_post)."""
    out, lo, g = (1.12, 1.72, .45) if lean else porch
    x0, x1 = (-.52, n - .48) if lean else (-.62, .62) if n == 1 else (-.56, n - .44)
    nor, down = np.array((0, -g, 1.0)) / math.hypot(g, 1), np.array((0, -1.0, -g)) / math.hypot(g, 1)
    if straw:
        straw(x0, x1, out, lo, g)
    else:
        place = lambda u, d, h: np.array((u, -out + d * out, lo + g * d * out)) + nor * h
        emit([([place(x0 + .03, .03, -.012), place(x1 - .03, .03, -.012), place(x1 - .03, 1.04, -.012), place(x0 + .03, 1.04, -.012)], own('trim', (.20, .17, .14)), nor, [(0, .52), (1, .52), (1, .55), (0, .55)])])  # (dark boards under the gaps)
        for c in range(3):
            faces = cleft(c, c / 3, 0, 0, x0, x1, 1, place, c / 6, own('hood', ROOF), own('hood', np.array(ROOF) * .8), nor, down)
            emit([(p, m, w, [(a + 1.5 / LONG, b) for a, b in uv]) for p, m, w, uv in faces], [(0, -1, 0, .02)])
    B = np.cross(down, X)
    B = B if B[2] > 0 else -B
    L = out * math.hypot(g, 1) / 2
    ends = (x0 + .05, x1 - .05)
    for i, x in enumerate(ends):  # the rafters that show at both ends
        bar(np.array((x, -out / 2 - .02, lo + g * out / 2 - .045)), down, B, X * (1 if i else -1), L, .065, .034, 'beam_a', .3 + .2 * i, OAK, .012, 'tbe')
    o = out - .13
    if lean:
        for i, x in enumerate([x0 + .13] + [k + .5 for k in range(n - 1)] + [x1 - .13]):
            stake(x, lo, o, [t for t in (-1, 1) if x0 < x + t * .28 < x1], i, n)
    elif n == 1:  # it hangs on two brackets: a post on either side would stand before the door
        for x in (x0 + .09, x1 - .09):
            c0, c1 = G(x, lo - .50, .09), G(x, lo - .11, o - .05)
            A = (c1 - c0) / np.linalg.norm(c1 - c0)
            U = np.cross(X, A)
            bar((c0 + c1) / 2, A, U if U[2] > 0 else -U, X, np.linalg.norm(c1 - c0) / 2, .055, .05, 'beam_a', .1 + .2 * x, OAK, .010, 'tbse')
    bar(G((x0 + x1) / 2, lo - .07, o - .045), X, Z, OUT, (x1 - x0) / 2 + .03, .062, .058, 'beam_c', .5, OAK, .016, 'tbse')


def barrel(c, r=.165, h=.47):
    """A rain barrel."""
    n, rows_ = 10, ((0, .84), (.28, .98), (.72, .98), (1, .84))
    dirs = [np.array((math.cos(g), math.sin(g), 0)) for g in (math.tau * i / n for i in range(n))]
    faces, eye = [], np.array((1, -1, .3))
    v0, v1 = band('board', 1 / 3 + .01, 2 / 3 - .01)
    for i, a in enumerate(dirs):
        b = dirs[(i + 1) % n]
        if (a + b) @ eye < -.4:
            continue
        m = own('trim', np.array((.92, .84, .76)) * (.62 + .26 * hsh(i, 77)), .5)
        for (t0, r0), (t1, r1) in zip(rows_, rows_[1:]):
            u = [(i * .37 + t * h * 1.3) / 1.0 / LONG * 2 for t in (t0, t1)]
            faces.append(([c + a * r * r0 + Z * h * t0, c + b * r * r0 + Z * h * t0, c + b * r * r1 + Z * h * t1, c + a * r * r1 + Z * h * t1], m, a + b, [(u[0], v0), (u[0], v1), (u[1], v1), (u[1], v0)]))
        for t, q in ((.20, .955), (.76, .985)):
            k0, k1 = band('iron', .1, .9)
            p = lambda d, z: c + d * (r * q + .006) + Z * (h * t + z)
            faces.append(([p(a, -.018), p(b, -.018), p(b, .018), p(a, .018)], own('trim', .8), a + b, [(i * .1, k0), (i * .1 + .1, k0), (i * .1 + .1, k1), (i * .1, k1)]))
    emit(faces, smooth=False)
    water = [c + d * r * .72 + Z * (h - .05) for d in dirs]
    rim, lip = [c + d * r * .84 + Z * h for d in dirs], [c + d * r * .72 + Z * h for d in dirs]
    uv = lambda p: ((p[0] - c[0]) / 2 + .3, v0 + .02 + (p[1] - c[1]) * .05)
    out = [(water, old.surface((.012, .020, .024)), Z, lambda p: (.3, .3))]
    for i in range(n):
        j = (i + 1) % n
        out += [([rim[i], rim[j], lip[j], lip[i]], own('trim', .95), Z, uv), ([lip[i], lip[j], water[j], water[i]], own('trim', .30), -(dirs[i] + dirs[j]), uv)]
    emit(out)


def lantern(c, k=1.0):
    """Iron and glass on a hook; c: where it hangs, k: how large."""
    from setkit.core import glow, PANE
    iron = .55
    plate(c - Z * .05, Z, X, OUT, .05, .007, .3, iron, thick=.012)
    m = own('trim', .22)
    v0, v1 = band('iron', .2, .8)
    r, z0, z1, z2 = .052 * k, -.10 - .17 * k, -.10 - .03 * k, -.085
    cor = lambda q, z: [c + np.array((x * q, y * q, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    uv = [(.2, v0), (.23, v0), (.23, v1), (.2, v1)]
    rings = [cor(r * .8, z0), cor(r, z1), cor(r * 1.35, z1 + .008), cor(.012, z2)]
    faces, lit = [], []
    for i in range(4):
        j = (i + 1) % 4
        o = (rings[1][i] + rings[1][j]) / 2 - c
        o[2] = 0
        lit.append(([rings[0][i], rings[0][j], rings[1][j], rings[1][i]], glow('B', level=1.0, shown=PANE), o, [(0, 0), (1, 0), (1, 1), (0, 1)]))
        faces.append(([rings[2][i], rings[2][j], rings[3][j], rings[3][i]], m, o + Z * .05, uv))
        e = (rings[1][j] - rings[1][i]) / np.linalg.norm(rings[1][j] - rings[1][i]) * .009
        t = o / np.linalg.norm(o) * .004
        for p, q, sg in ((rings[0][i], rings[1][i], 1), (rings[0][j], rings[1][j], -1)):
            faces.append(([p + t, p + e * sg + t, q + e * sg + t, q + t], m, o, uv))
        faces.append(([rings[0][i] + t - Z * .014, rings[0][j] + t - Z * .014, rings[0][j] + t + Z * .008, rings[0][i] + t + Z * .008], m, o, uv))
    for f in lit:
        emit([f])
        p, o = f[0], f[2] / np.linalg.norm(f[2]) * .003  # a candle behind it
        m_ = sum(p) / 4
        faces.append(([m_ + (v - m_) * .52 + o for v in p], paint('#f7b545', 3, 2.6), f[2], flat_uv(X, Z, 3)))
    emit(faces)


def loft():
    """High in the gable: a hatch to the loft, and antlers over it."""
    z = .262
    v0, v1 = band('board', .03, .97)
    for i in range(3):
        x0, x1 = -.21 + .14 * i + .002, -.21 + .14 * (i + 1) - .002
        k0, k1 = v0 + (v1 - v0) * i / 3, v0 + (v1 - v0) * (i + 1) / 3
        emit([([G(x0, 0, z + .02), G(x1, 0, z + .02), G(x1, .52, z + .02), G(x0, .52, z + .02)], own('trim', np.array(PAINT) * (.9 + .15 * (i % 2))), OUT, [(.3, k0), (.3, k1), (.46, k1), (.46, k0)])])
    for y in (.10, .42):
        plate(G(-.02, y, z + .022), X, Z, OUT, .18, .016, y, .45, tip=.05)
    for s in (-1, 1):
        bar(G(s * .245, .26, z - .02), Z, X * s, OUT, .27, .040, .10, 'beam_a', .4 + s * .2, OAK, .012, 'tb')
    bar(G(0, .57, z - .01), X, Z, OUT, .36, .060, .115, 'beam_c', .7, OAK, .016, 'tbse')
    bar(G(0, -.035, z), X, Z, OUT, .33, .044, .125, 'beam_b', .2, OAK, .014, 'tbse')
    bone, faces = paint('#a8977a', 3, .9), []
    c = G(0, .84, z + .03)
    faces.append(([c + X * -.035 + Z * .05, c + X * .035 + Z * .05, c + Z * -.09 + OUT * .02], bone, OUT, flat_uv(X, Z, 3)))
    for s in (-1, 1):
        P = [c + G(s * x, y, o) for x, y, o in ((.02, .04, .0), (.13, .10, .05), (.23, .22, .06), (.24, .36, .04))]
        for p, q, r0, r1 in list(zip(P, P[1:], (.017, .014, .011), (.014, .011, .004))) + [(P[1], P[1] + G(s * .01, .13, .05), .012, .003), (P[2], P[2] + G(s * .10, .09, .03), .010, .003), (P[2], P[2] + G(-s * .06, .11, .03), .010, .003)]:
            A = (q - p) / np.linalg.norm(q - p)
            B = np.cross(OUT, A)
            B /= max(np.linalg.norm(B), 1e-6)
            for e, f in ((B, 1.1), (-B, .7)):
                faces.append(([p + e * r0, q + e * r1, q + OUT * r1, p + OUT * r0], paint('#a8977a', 3, f), OUT + e, flat_uv(X, Z, 3)))
    emit(faces)


def firewood():
    """Split wood stacked under the eaves, between two stakes."""
    r, rows_ = .068, ((0, 7), (1, 6), (2, 7), (3, 6), (4, 5))
    P = lambda x, z, o: G(x, z, o)
    emit([([P(-.47, .02, .27), P(.47, .02, .27), P(.44, .50, .27), P(-.44, .50, .27)], own('trim', (.16, .13, .11)), OUT, lambda p: (.3 + p[0] / LONG, .5))])
    for z, n in rows_:
        for i in range(n):
            die = lambda k: hsh(i, z, k, 51)
            x = (i - (n - 1) / 2) * r * 1.98 + .008 * (die(1) - .5)
            c = G(x, r + z * r * 1.74 + .010, .33 + .06 * die(2))
            tone = np.array((1.0, .97, .90)) * (.74 + .26 * die(3))
            q = r * (.98 + .08 * die(5))
            round_end(c, OUT, OUT + X * (die(4) - .5) * .25 + Z * .12, q, int(die(6) * 6), tone, (), (0, 0), 0.0, 7, .07)
            free = Z * (z == 4 or z == 3 and i in (0, n - 1)) + X * ((i == n - 1) - (i == 0)) * .8
            if np.any(free):  # what lies outside shows its bark
                pole([(c + Y * .30, q * .98), (c + Y * .012, q * .98)], (), (0, 0), 0.0, die(7), .95, 'bark', 7, free / np.linalg.norm(free))
    for s in (-1, 1):
        bar(G(s * .515, .36, .24), Z, X * s, OUT, .36, .028, .03, 'beam_a', .4 + s * .2, OAK, .010, 'tbse')


def slab(c, a, b, t, dice, at=(0, 0), up=0.0, f=1.0):
    """A flat stone with a broken edge. t: half its thickness."""
    boulder(c, a, b, c[2] - t, 2 * t, dice, at, up, 8, .98, f)


# ---- a dormer, openings -----------------------------------------------------------------------------------------------------------
def siding(q, z0, z1, planes, at, up, dice=0.0, sides=(1, 1)):
    """Boards lapped over each other on the two sides in sight of the box q (x0, x1, y0, y1)."""
    x0, x1, y0, y1 = q
    faces, z, k = [], z0, 0
    P = lambda x, y, z_: np.array((x, y, z_))
    while z < z1:
        t, b, h = .004, .024, min(z + .15, z1)
        m = own('trim', np.array((.58, .66, .76)) * (.74 + .26 * hsh(k, round(dice * 97))))
        i = int(hsh(k, 3, round(dice * 31)) * 3)
        v0, v1 = band('board', (i + .06) / 3, (i + .94) / 3)
        u = dice * 3.1 + k * .37
        for on, p, r, n in ((sides[0], lambda s, o, z_: P(s, y0 - o, z_), (x0, x1), -Y), (sides[1], lambda s, o, z_: P(x1 + o, s, z_), (y0, y1), X)):
            if on:
                faces.append(([p(r[0], b, z), p(r[1], b, z), p(r[1], t, h), p(r[0], t, h)], m, n, [(u + r[0] / LONG, v0), (u + r[1] / LONG, v0), (u + r[1] / LONG, v1), (u + r[0] / LONG, v1)]))
        z, k = h, k + 1
    emit(faces, planes, at, up)


def G(x, h, t):
    """Game axes of a wall (along it, up, out of it) -> the old ones."""
    return np.array((x, -t, h), float)


OUT = -Y


def panes(w, h, z):
    """Four lights of leaded glass, a cross of timber before them."""
    D = __import__('doors_kit3')
    m = D.Set('faces')
    a, mid = w / 2, h * .60
    lead = own('trim', .20)
    spot = lambda p: (.52, .32 / 2)
    faces = []
    for i, (x0, x1) in enumerate(((-a, 0), (0, a))):
        for j, (y0, y1) in enumerate(((0, mid), (mid, h))):
            D.flat([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], D.toned(m.glass, (1.06, .92, .96, 1.08)[i + 2 * j]))
            d, e = z + .004, .0045
            for x in (x0 + (x1 - x0) / 2,):
                faces.append(([G(x - e, y0, d), G(x + e, y0, d), G(x + e, y1, d), G(x - e, y1, d)], lead, OUT, spot))
            for k in (1,):
                y = y0 + (y1 - y0) * k / 2
                faces.append(([G(x0, y - e, d), G(x1, y - e, d), G(x1, y + e, d), G(x0, y + e, d)], lead, OUT, spot))
    emit(faces)
    for c, A, B, l in ((G(0, h / 2, z + .012), Z, X, h / 2), (G(0, mid, z + .012), X, Z, a)):
        rod(c, A, B, l, .015, .020)


def rod(c, A, B, l, b, t, f=.8):
    """A thin timber without worn edges: its face and two flanks."""
    v0, v1 = band('beam_a', .2, .8)
    u = lambda s: .3 + s / 2.2
    P = lambda s, q, h: c + A * s + B * q + OUT * h
    m = own('trim', f)
    faces = [([P(-l, -b, t), P(l, -b, t), P(l, b, t), P(-l, b, t)], m, OUT, [(u(-l), v0), (u(l), v0), (u(l), v1), (u(-l), v1)])]
    faces += [([P(-l, e, t), P(l, e, t), P(l, e, 0), P(-l, e, 0)], own('trim', f * (1.15 if e > 0 and A[0] else .6)), B * np.sign(e), [(u(-l), v0), (u(l), v0), (u(l), v0 + .02), (u(-l), v0 + .02)]) for e in (-b, b)]
    emit(faces)


def window(w, h, z, glass, floor):
    """Its frame stands before the logs: two hewn posts, a heavy lintel that runs past them, a sill; the glass lies deep. z: the front of the logs."""
    d = lambda k: hsh(k, floor, 3 * WAY[0] + VAR[0])
    a = w / 2
    j = .046
    deep, front = .14, .055
    mid = (front - deep) / 2
    for s in (-1, 1):
        bar(G(s * (a + j - .012), h / 2, z + mid), Z, X * s, OUT, h / 2 + .01, j, (front + deep) / 2, 'beam_' + 'ab'[s > 0], d(1 + s), OAK, .014, 'tb')
    bar(G(.012 * (d(4) - .5), h + .066, z + mid + .014), X, Z, OUT, a + .165 + .03 * d(5), .074, (front + deep) / 2 + .014, 'beam_c', d(6), OAK, .020, 'tbse')
    bar(G(0, -.042, z + mid + .034), X, Z, OUT, a + .135, .046, (front + deep) / 2 + .034, 'beam_a', d(7), OAK, .016, 'tbse')
    for s in (-1, 1):
        peg(G(s * (a + j - .012), h + .054, z + front + .028), OUT, .017, .010)
    panes(w, h, z - .070)
    curtains(w, h, z - .062, d(9))
    if VAR[0] % 2:
        shutters(a + .086, .0, h, z + .035, floor)
        flowers(w, z, d(11))


def curtains(w, h, z, dice):
    """Linen behind the lead: tied back, hanging free, or a half curtain on its rod."""
    a, (x0, wide), (v0, v1) = w / 2, LF.CLOTH, band('loose', .0, 1)
    kind = (VAR[0] + 2 * WAY[0] + int(dice * 3)) % 3
    m = own('trim', ((1, .97, .90), (.92, .62, .46), (.80, .88, .92))[int(dice * 7.3) % 3])
    U, V = lambda t: (x0 + wide * t) / LONG, lambda t: v0 + (v1 - v0) * t
    faces = []
    if kind == 2:
        y = h * .50
        for i in range(4):
            p, q = -a + w * i / 4, -a + w * (i + 1) / 4
            d = lambda t: .012 * math.sin(t * 40)
            faces.append(([G(p, 0, z), G(q, 0, z), G(q, y + d(q), z), G(p, y + d(p), z)], m, OUT, [(U(i / 4), V(0)), (U(i / 4 + .25), V(0)), (U(i / 4 + .25), V(.7)), (U(i / 4), V(.7))]))
        emit(faces)
        return
    n = 7
    for s in (-1, 1):
        def reach(t):
            if kind:  # it hangs free
                return .50 + .07 * math.sin(t * 5 + s) - .06 * t
            k = .40  # tied there
            return .30 + (.62 * ((t - k) / (1 - k)) ** 1.6 if t > k else .22 * ((k - t) / k) ** .8)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            p, q = reach(t0), reach(t1)
            faces.append(([G(s * a, h * t0, z), G(s * a * (1 - p), h * t0, z), G(s * a * (1 - q), h * t1, z), G(s * a, h * t1, z)], m, OUT, [(U(0), V(t0)), (U(.98), V(t0)), (U(.98), V(t1)), (U(0), V(t1))]))
    emit(faces)


def flowers(w, z, dice):
    """A box of geraniums on the sill; they grow over its edge."""
    a = w / 2 + .03
    bar(G(0, .045, z + .165), X, Z, OUT, a, .052, .060, 'beam_a', .3 + dice, OAK, .010, 'tbse')
    (x0, wide), (v0, v1) = LF.BLOOM, band('loose', .02, .98)
    n, faces, P = 8, [], []
    for i in range(n + 1):
        die = lambda q: hsh(i, q, round(dice * 90))
        x, edge = -a - .03 + (2 * a + .06) * i / n, .35 if i in (0, n) else 1
        lump = .5 + .5 * math.cos(i * 2.1 + dice * 9)  # they stand in clumps
        P.append([G(x, .088 - .030 * lump * edge, z + .226 + .02 * edge), G(x, .125 + .012 * lump, z + .238 + .03 * edge), G(x, .150 + (.030 + .035 * lump) * edge, z + .215), G(x, .150 + (.040 + .045 * lump) * edge, z + .150), G(x, .09, z + .09)])
    for i in range(n):
        for j in range(4):
            uv = [((x0 + wide * (i + k) / n) / LONG, v0 + (v1 - v0) * (.12 + .15 * (j + l))) for k, l in ((0, 0), (1, 0), (1, 1), (0, 1))]
            faces.append(([P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]], own('trim'), (OUT, OUT + Z * .5, OUT * .6 + Z, Z)[j], uv))
    emit(faces, smooth=True)


def shutters(x, y0, y1, t, var, wide=.215):
    """Two board shutters on iron straps, folded back on the logs beside a window."""
    for s in (-1, 1):
        d = lambda k: hsh(k, var, s + 5, WAY[0])
        lean = (d(1) - .5) * .02
        U, V = X, Z + X * lean
        for i in range(2):
            c = G(s * (x + wide * (i + .5) / 2), (y0 + y1) / 2 + .006 * i, t)
            strip = 'board'
            k = int(d(3 + i) * 3)
            v0, v1 = band('board', (k + .03) / 3, (k + .97) / 3)
            a, b, th = (y1 - y0) / 2 + .012 * d(6 + i), wide / 4 - .002, .016
            u0 = d(8 + i) * 4
            P = lambda q, r, o: c + V * q + U * r + OUT * o
            uv = lambda q, r: (u0 + q / 2.6, v0 + (v1 - v0) * (r / b + 1) / 2)
            tone = np.array(PAINT) * (.86 + .28 * d(10 + i))
            m, dark, top = own('trim', tone), own('trim', tone * .55), own('trim', tone * 1.25)
            faces = [([P(-a, -b, th), P(-a, b, th), P(a, b, th), P(a, -b, th)], m, OUT, [uv(-a, -b), uv(-a, b), uv(a, b), uv(a, -b)]),
                     ([P(a, -b, th), P(a, b, th), P(a, b, -th), P(a, -b, -th)], top, Z, [uv(0, -b), uv(0, b), uv(.03, b), uv(.03, -b)])]
            for e in (-b, b):
                faces.append(([P(-a, e, th), P(a, e, th), P(a, e, -.05), P(-a, e, -.05)], dark, X * np.sign(e), [uv(-a, e * .9), uv(a, e * .9), uv(a, e * .5), uv(-a, e * .5)]))
            emit(faces)
        for q in (.17, .83):
            c = G(s * (x + wide * .47), y0 + (y1 - y0) * q, t + .016)
            bar(c, X * s, Z, OUT, wide * .45, .030, .010, 'beam_a', d(12), np.array(PAINT) * .80, .006, 'tb')
            plate(c + OUT * .010, X * s, Z, OUT, wide * .47, .013, d(13), .9, tip=.03, thick=.008)


def door_frame(w, h, sill, z):
    """Hewn posts and a great lintel, pegged. z: the front of the logs."""
    a, j = w / 2, .060
    deep, front = .16, .062
    mid = (front - deep) / 2
    for s in (-1, 1):
        bar(G(s * (a + j - .055), sill + h / 2, z + mid), Z, X * s, OUT, h / 2, j, (front + deep) / 2, 'beam_' + 'ab'[s > 0], .3 + .2 * s, OAK, .016, 'tb')
        peg(G(s * (a + j - .055), sill + h + .06, z + front + .034), OUT, .019, .012)
        peg(G(s * (a + j - .085), sill + h + .10, z + front + .034), OUT, .017, .012)
    bar(G(0, sill + h + .048, z + mid + .022), X, Z, OUT, a + .24, .104, (front + deep) / 2 + .022, 'beam_c', .11, OAK, .024, 'tbse')


def leaf(w, foot, top):
    """The street door, hung at x = 0, y = 0: four boards of uneven width, straps, a ring."""
    t = .026
    cuts = [0, .27, .49, .77, 1.0]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        k, u0 = i % 3, i * .37
        v0, v1 = band('board', (k + .03) / 3, (k + .97) / 3)
        x0, x1 = w * a + .002, w * b - .002
        tone = np.array(PAINT) * (.92, 1.08, .86, 1.0)[i]
        P = lambda x, h, o: G(x, h, o)
        uv = lambda x, h: (u0 + h / 3.2, v0 + (v1 - v0) * (x - x0) / (x1 - x0))
        for sg in (1, -1):
            emit([([P(x0, foot, t * sg), P(x1, foot, t * sg), P(x1, top, t * sg), P(x0, top, t * sg)], own('trim', tone), OUT * sg, [uv(x0, foot), uv(x1, foot), uv(x1, top), uv(x0, top)])])
        for x, n in ((x0, -X), (x1, X)):
            emit([([P(x, foot, t), P(x, top, t), P(x, top, -t), P(x, foot, -t)], own('trim', tone * .45), n, [uv(x0 + .01, foot), uv(x0 + .01, top), uv(x0 + .03, top), uv(x0 + .03, foot)])])
    for sg in (1, -1):
        for y in (foot + .24, top - .26):
            plate(G(w * .44, y, t * sg), X, Z, OUT * sg, w * .43, .026, .2 + y, 1.0, tip=.09, thick=.012)
        plate(G(w - .075, (foot + top) / 2 - .02, t * sg), Z, X, OUT * sg, .055, .030, .7, 1.0, thick=.010)
        c, n = G(w - .075, (foot + top) / 2 - .045, (t + .022) * sg), 8
        ring = [c + X * math.sin(g) * .036 - Z * math.cos(g) * .036 for g in (math.tau * i / n for i in range(n))]
        v0, v1 = band('iron', .3, .7)
        faces = []
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            o = (p + q) / 2 - c
            o = o / np.linalg.norm(o) * .009
            faces.append(([p - o, q - o, q + o, p + o], own('trim', 1.0), OUT * sg, [(.1 * i, v0), (.1 * i + .05, v0), (.1 * i + .05, v1), (.1 * i, v1)]))
        emit(faces)


def step_stones(w, sill):
    """Two flat field stones before the door, squared by hand."""
    box_stone(G(.03, sill * .25, .37), w / 2 + .17, .21, sill * .25, 2)
    box_stone(G(-.02, sill * .75, .15), w / 2 + .09, .23, sill * .25, 4)
    emit([([G(-w / 2, sill + .012, .0), G(w / 2, sill + .012, .0), G(w / 2, sill + .012, -.25), G(-w / 2, sill + .012, -.25)], own('trim', .7), Z, lambda p: (.4 + p[0] / LONG, band('beam_a')[0] + .02 + (p[1] + .2) * .2))])


def cull(part, turns=(0,)):
    """The game's camera never turns: faces that look away from it go. turns: how the models stands in the game (0: as it is, 1: a quarter to the left)."""
    eyes = [np.array(((.612, .5, .612), (-.612, .5, .612), (.612, .5, -.612))[t]) for t in turns]
    f, m, s, uv, k = [], [], [], [], 0
    V = np.concatenate([np.asarray(v, float).reshape(-1, 3) for v in part.v])
    for face, mat, soft in zip(part.f, part.m, part.s):
        p, n = V[face], len(face)
        nor = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, n - 1))
        nor = nor / max(np.linalg.norm(nor), 1e-12)
        if any(nor @ e > -.03 for e in eyes):
            f.append(face), m.append(mat), s.append(soft), uv.extend(part.uv[k:k + n])
        k += n
    if f:
        part.f[:], part.m[:], part.s[:], part.uv[:] = f, m, s, uv
