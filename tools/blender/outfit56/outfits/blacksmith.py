"""The female blacksmith: loose linen work shirt with rolled sleeves (chest), scorched leather bib apron with crossed straps, two belts, tongs, pliers, hook and pouch (waist),
worn work trousers (legs), leather gauntlets (hands), tall buckled boots (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/blacksmith.py -- [--fast] [--nosolve] [--only=chest,waist]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shapes as SH
from gear import *

OUTFIT = "blacksmith"
TILE.update(bshirt=0.5, bglove=0.5, bboot=0.5, bstrap=0.5, btrousR=1.0, btrousL=1.0)
ROW.update(lbelt=(0.004, 0.246, 0.125), lwelt=(0.258, 0.492, 0.125), linen_st=(0.504, 0.746, 0.125), dark_st=(0.754, 0.996, 0.125), iron=(0.10, 0.14, 0.04))
APZ = [0.68, 0.80, 1.00, 1.14, 1.185, 1.235, 1.275, 1.32, 1.38, 1.456]              # the apron's half width in degrees over height; the same curve is in blacksmith_tex.py
APA = [106, 111, 122, 133, 137, 136, 100, 76, 62, 47]
APRON = PchipInterpolator(APZ, APA)
ADJ = {}


def g1(X, s, wrap=False):
    return gaussian_filter1d(X, s, axis=0, mode="wrap" if wrap else "nearest")


# ---------------------------------------------------------------- the loose shape of shirt and apron: hollows bridged round and downward
def _loose():
    zs = np.arange(0.94, 1.561, 0.01); R = body.shell(body.torso, cy, TH, zs); an = np.radians(TH); D = np.column_stack([np.sin(an), np.cos(an)]); H = R.copy()
    from scipy.spatial import ConvexHull
    for i in range(len(zs)):
        xy = D * R[i][:, None]; h = ConvexHull(xy); n, c = h.equations[:, :2], h.equations[:, 2]; k = D @ n.T; t = np.where(k > 1e-6, -c[None] / np.maximum(k, 1e-6), 9.0); H[i] = np.maximum(R[i], t.min(1))
    fr, bk = np.exp(-(TH / 62.0) ** 4)[None], sstep(110, 150, np.abs(TH))[None]; S = R + (H - R) * np.maximum(np.maximum(0.95 * fr, 0.60 * bk), 0.4)
    Y = np.abs(TH); lo, hi = 1.165, 1.44                                                    # fall from the bust (and shoulder blades) to the belt
    for j in range(len(TH)):
        m = (zs >= lo - 1e-6) & (zs <= hi + 1e-6); x, y = zs[m], S[m, j]; env = y.copy()
        for a in range(len(x)):
            for b in range(a + 1, len(x)):
                q = slice(a, b + 1); env[q] = np.maximum(env[q], y[a] + (y[b] - y[a]) * (x[q] - x[a]) / (x[b] - x[a]))
        S[m, j] += (env - y) * (0.55 if Y[j] < 75 else 0.38)
    pad = lambda Q: np.concatenate([Q[:, -14:], Q, Q[:, :14]], 1); S = np.maximum(gaussian_filter(pad(S), (1.6, 1.8), mode="nearest")[:, 14:-14], R + 0.001)
    S = gaussian_filter(pad(S), (0.8, 0.8), mode="nearest")[:, 14:-14]; return ring_interp(S, zs, TH), ring_interp(R, zs, TH)


LOOSE, TORSO = _loose(); log("loose shell")


class Surf:
    """a set of finished meshes to lay things on"""
    def __init__(self, *parts):
        k = 0; Vs, Fs, Ws = [], [], []
        for V, F, W in parts:
            Vs.append(np.asarray(V)); Ws.append(np.asarray(W)); Fs += [tuple(int(i) + k for i in f) for f in F]; k += len(V)
        self.V, self.F, self.W = np.vstack(Vs), Fs, np.vstack(Ws); self.bv = BVHTree.FromPolygons(self.V.tolist(), Fs)

    def _w(self, p, f):
        ix = list(self.F[f]); d = 1 / (np.linalg.norm(self.V[ix] - p, axis=1) + 1e-4); return (self.W[ix] * d[:, None]).sum(0) / d.sum()

    def near(self, P):
        Q, N, W = [], [], []
        for p in np.asarray(P, float):
            q, n, f, _ = self.bv.find_nearest(Vector(p)); q = np.array(q); n = np.array(n); n = n if n @ (p - q) >= 0 else -n; Q.append(q); N.append(n); W.append(self._w(q, f))
        return np.array(Q), np.array(N), np.array(W)

    def hit(self, o, d, off=0.01):
        """where a ray from o along d meets the surface, off metres before it"""
        d = unit(d); h = self.bv.ray_cast(Vector(o), Vector(d), 1.0); return np.asarray(o, float) if h[0] is None else np.array(h[0]) - d * off

    def radius(self, T, Z, reach=0.42):
        """farthest surface from the body axis at angle and height, 0 where nothing is"""
        T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); r = np.zeros(T.shape)
        for i in np.ndindex(T.shape):
            d = radial(T[i]); o = np.array([0, float(cy(Z[i])), Z[i]]); h = self.bv.ray_cast(Vector(o + d * reach), Vector(-d), reach); r[i] = 0 if h[0] is None else (np.array(h[0]) - o) @ d
        return r


def lay(S, ctrl, n, lift, soft=2.0, it=4):
    """a smooth line over surface S near the control points (which lie outside it): points, normals, weights"""
    c = np.asarray(ctrl, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); P = np.column_stack([PchipInterpolator(L, c[:, i])(s) for i in range(3)])
    for _ in range(it):                                            # settle into the hollows: project, space out evenly, project again
        Q, N, W = S.near(P); P = resample(g1(Q + N * lift, 0.8), n)[0]
    Q, N, W = S.near(P); N = unit(g1(N, soft)); P = g1(Q + N * lift, soft * 0.5); Q, _, _ = S.near(P); d = ((P - Q) * N).sum(1); P = P + N * g1(np.maximum(lift - d, 0), 0.8)[:, None]; return P, N, g1(W, soft)


def lband(pc, P, O, W, width, thick=0.004, row="lbelt", closed=False, taper=None, tag="strap"):
    pc.ribbon(P + unit(O) * thick * 0.4, O, W, width, thick, row, mat="bband", seg=10, closed=closed, flat=True, taper=taper, tag=tag)


def welt(pc, P, O, W, width=0.007, thick=0.0030, row="lwelt", closed=False, tag="welt"):
    pc.ribbon(P, O, W, width, thick, row, mat="bband", seg=6, closed=closed, tag=tag)


def holes(pc, P, O, W, ts, r=0.0032):
    for t in ts:
        i = int(t * (len(P) - 1)); pc.torus(P[i] + unit(O[i]) * 0.0034, O[i], r, 0.0010, W[i], seg=10, ring=4, tag="eyelet")


def grid_rim(c, n):
    return [np.concatenate(rim_of(c, X)) if c.wrap else rim_of(c, X)[0] for X in (c.P, n, c.W)]


# ================================================================ LEGS
def trous_uv(V):
    x = np.abs(V[:, 0]); s = np.interp(V[:, 2], [0.3, 0.6, 1.0], [0.140, 0.120, 0.102]); yc = np.interp(V[:, 2], [0.3, 0.6, 1.0], [-0.040, -0.052, -0.062]); a = np.degrees(np.arctan2(x - s, -(V[:, 1] - yc))); return np.column_stack([((a + 90) / 360 % 1.0) * 0.60, V[:, 2] - 0.22])


def legs():
    pc = Piece("f_legs_blacksmith"); rx = run_extra(0.0065)

    def loose(V, N):
        x, z = np.abs(V[:, 0]), V[:, 2]; s = np.interp(z, [0.3, 0.6, 1.0], [0.140, 0.120, 0.102]); yc = np.interp(z, [0.3, 0.6, 1.0], [-0.040, -0.052, -0.062]); a = np.arctan2(x - s, -(V[:, 1] - yc)); sd = np.where(V[:, 0] > 0, 1.0, -1.0)
        inn = sstep(-0.2, -0.85, np.sin(a)) * sstep(0.66, 0.84, z)                            # high between the thighs: close
        base = np.interp(z, [0.27, 0.325, 0.36, 0.40, 0.47, 0.60, 0.80, 0.95, 1.08, 1.17], [0.0, 0.001, 0.022, 0.027, 0.018, 0.012, 0.0125, 0.008, 0.003, 0.0015])
        q = 2 * np.pi * z / 0.078 + 2.6 * np.sin(a + 0.6 * sd) + 1.4 * np.sin(2 * a + 1.3 + sd) + 1.3 * np.sin(z * 27 + sd); qb = 2 * np.pi * z / 0.050 - 2.0 * np.sin(a - 0.9 * sd) + 1.2 * np.sin(3 * a + 11 * z)
        ma, mb = 0.30 + 0.70 * sstep(-0.5, 0.8, np.sin(1.0 * a + 19 * z + sd)), 0.25 + 0.75 * sstep(-0.3, 0.9, np.sin(2 * a - 15 * z + 2 * sd)); amp = np.interp(z, [0.32, 0.36, 0.44, 0.54, 0.64, 0.78, 0.9], [0, 0.0070, 0.0065, 0.0042, 0.0036, 0.0018, 0]); f = amp * (0.75 * ma * pipe(q, 0.08) + 0.45 * mb * pipe(qb, 0.08))
        f2 = 0.0024 * np.sin(4 * a + 7 * z + sd) * sstep(0.45, 0.7, z) * sstep(1.02, 0.85, z); E = np.zeros(len(V)); k = z > 0.70; E[k] = rx(V[k], N[k])
        return np.maximum((base + f + f2) * (1 - 0.35 * inn), 0) + E + 0.0035 * inn * np.exp(-((z - 0.915) / 0.06) ** 2)
    V, N, F, W = skin_layer(pc, ("btrousR", "btrousL"), lambda V: (V[:, 2] > 0.24) & (V[:, 2] < 1.19) & (body.arm_w < 0.02), [((0, 0, 1.165), (0, 0, 1)), ((0, 0, 0.275), (0, 0, -1))], lift=0.0065, smooth=5, extra=loose, uv=trous_uv, period=0.60)
    ADJ["legs"] = (V, F, W); S = Surf((V, F, W)); T = np.linspace(-180, 180, 120, endpoint=False)
    r = g1(S.radius(T, 0 * T + 1.146), 2.0, True); P = pol(T, 0 * T + 1.147, r + 0.0015); w = hipW(T, 0 * T + 1.147); lband(pc, P, radial(T), w, 0.038, 0.0036, "dark_st", closed=True, tag="waistband")
    for t in (-150, -95, -35, 35, 95, 150):                                                    # belt loops
        i = int((t + 180) / 3) % 120; lband(pc, np.array([P[i] + radial(t) * 0.003 + UP * h for h in np.linspace(-0.025, 0.022, 5)]), radial(t), w[i], 0.011, 0.003, "dark_st", tag="belt_loop")
    q = P[60] + radial(0) * 0.005; pc.bead(q, radial(0), 0.0085, 0.0028, w[60], "plain", seg=14, rows=6, tag="button")
    p, o, w_ = lay(S, [(0.004, -0.30, z) for z in np.linspace(1.128, 1.015, 8)], 24, 0.0012); welt(pc, p, o, w_, 0.009, 0.003, "dark_st", tag="fly")
    for sg in (1, -1):                                                                           # gathered ends, inside the boots
        pts = [V[l] for l in loops(F) if abs(V[l][:, 2].mean() - 0.275) < 0.02 and V[l][:, 0].mean() * sg > 0]
        if pts:
            q, o, w_ = S.near(pts[0] + unit(pts[0] - pts[0].mean(0)) * 0.01); lband(pc, q, unit((q - q.mean(0)) * [1, 1, 0]), w_, 0.012, 0.0030, "dark_st", closed=True, tag="cuff")
    return pc


# ================================================================ CHEST
HEM = per([0, 40, 80, 100, 140, 180], [1.002, 1.012, 1.036, 1.034, 0.992, 0.976])


def linen_mesh():
    """the skin from hips to elbows, opened at the neck, lifted to a loose shirt: V, N, F, W, z before the hem was shaped"""
    B0 = body.V; m = (B0[:, 2] > 0.94) & (B0[:, 2] < 1.66) & (np.abs(B0[:, 0]) < 0.43) & (body.mask(["Head"]) < 0.5); T = body.T[m[body.T].any(1)]; used = np.unique(T); ix = np.full(len(B0), -1); ix[used] = np.arange(len(used))
    bm = SH._bm(B0[used], ix[T]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.is_boundary], dist=0.0016); nf = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=60)["faces"]; bmesh.ops.triangulate(bm, faces=nf); SH._cut(bm, [((0, 0, 0.965), (0, 0, -1)), ((0.395, 0, 0), (1, 0, 0)), ((-0.395, 0, 0), (-1, 0, 0))])
    z0, z1, hw = 1.442, 1.560, 0.050
    for s in (1, -1):
        g = [f for f in bm.faces if f.calc_center_median().y < -0.05 and abs(f.calc_center_median().x) < 0.12 and f.calc_center_median().z > 1.38]; ge = {e for f in g for e in f.edges}; gv = {v for f in g for v in f.verts}
        bmesh.ops.bisect_plane(bm, geom=list(gv) + list(ge) + g, plane_co=(0, 0, z0), plane_no=(s * (z1 - z0), 0, -hw))
    dead = []
    for f in bm.faces:
        c = f.calc_center_median(); dg = abs(np.degrees(np.arctan2(c.x, -(c.y + 0.030)))); neck = (c.x / 0.066) ** 2 + ((c.y + 0.030) / 0.070) ** 2 < 1 and c.z > np.interp(dg, [0, 35, 60, 90, 140, 180], [1.540, 1.542, 1.564, 1.594, 1.603, 1.605])
        if neck or (c.y < -0.05 and c.z > z0 and abs(c.x) < min(hw, hw * (c.z - z0) / (z1 - z0))):
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context="FACES"); base = np.array([v.co for v in bm.verts]); SH._smooth(bm, 7); V, N, F = SH._out(bm); bm.free(); W = body.weights(base); sgn = np.where(V[:, 0] > 0, 1, -1); x = np.abs(V[:, 0]); z0_ = V[:, 2].copy()
    th = angle_of(V); dz = (HEM(th) - 0.965) * sstep(1.13, 0.965, V[:, 2]); karm = sstep(0.165, 0.215, x) * sstep(1.42, 1.47, V[:, 2])
    # sleeve: a loose tube with slanting folds, thin in the armpit
    ph = np.arctan2(-(V[:, 1] + 0.022), V[:, 2] - 1.512); under = 0.5 - 0.5 * np.cos(ph); q = 2 * np.pi * x / 0.050 + 1.6 * np.sin(ph + 0.7 * sgn) + 0.8 * np.sin(2 * ph + 1.1)
    sl = np.interp(x, [0.16, 0.22, 0.29, 0.36, 0.40], [0.003, 0.010, 0.017, 0.018, 0.012]) * (1 - 0.72 * under * sstep(0.31, 0.21, x)); slf = 0.0066 * pipe(q, 0.10) * sstep(0.20, 0.27, x) * sstep(0.405, 0.37, x) * (1 - 0.6 * under) + 0.0024 * np.sin(3 * ph + 11 * x)
    V = V + N * (0.0075 + sl * karm)[:, None]
    # trunk: out to the loose shell
    k = sstep(0.185, 0.150, x) * sstep(1.535, 1.455, V[:, 2]) * (1 - karm); V[:, 2] += dz; th = angle_of(V); z = V[:, 2]; r = np.hypot(V[:, 0], V[:, 1] - cy(z)); a = np.radians(th); back = sstep(95, 140, np.abs(th))
    ease = np.interp(z, [0.965, 1.10, 1.165, 1.21, 1.27, 1.36, 1.46], [0.0160, 0.0150, 0.0140, 0.0170, 0.0185, 0.0110, 0.0085])
    w1 = pipe(2 * np.pi * z / 0.060 + 3 * a + 0.9 * np.sin(2 * a + 0.5) + 0.7 * np.sin(5 * a + 1.9) + 1.0 * np.sin(23 * z), 0.09) * np.interp(z, [1.15, 1.20, 1.27, 1.36, 1.46], [0, 0.0070, 0.0062, 0.0034, 0.0006]) * (0.30 + 0.70 * sstep(-0.5, 0.8, np.sin(2 * a + 17 * z + 0.8)))
    w1 = w1 + pipe(2 * np.pi * z / 0.085 - 4 * a + 1.1 * np.sin(3 * a), 0.09) * np.interp(z, [1.16, 1.22, 1.34, 1.46], [0, 0.0034, 0.0036, 0.0008]) * (0.25 + 0.75 * sstep(-0.4, 0.8, np.sin(3 * a - 13 * z))); w2 = pipe(16 * a + 1.2 * np.sin(3 * a) + 2.5 * z, 0.12) * np.interp(z, [0.965, 1.10, 1.16, 1.21, 1.32], [0.0050, 0.0040, 0.0026, 0.0046, 0.0010])
    f = (w1 + w2) * (0.30 + 0.70 * back); t = LOOSE(th, np.clip(z, 0.94, 1.55)) + ease; rn = r * (1 - k) + np.maximum(t, TORSO(th, np.clip(z, 0.94, 1.55)) + 0.0070) * k; V[:, 0] *= rn / np.maximum(r, 1e-6); V[:, 1] = cy(z) + (V[:, 1] - cy(z)) * rn / np.maximum(r, 1e-6)
    E = np.array(sorted({(min(i, j), max(i, j)) for g in F for i, j in zip(g, list(g[1:]) + [g[0]])})); bd = np.zeros(len(V), bool); bd[np.concatenate(loops(F))] = True; deg = np.bincount(E.ravel(), minlength=len(V))[:, None]
    for _ in range(12):
        A = np.zeros_like(V); np.add.at(A, E[:, 0], V[E[:, 1]]); np.add.at(A, E[:, 1], V[E[:, 0]]); V = np.where(bd[:, None], V, 0.5 * V + 0.5 * A / deg)
    bm = SH._bm(V, F); bm.normal_update(); N = np.array([v.normal for v in bm.verts]); bm.free(); V = V + N * (f * sstep(1.50, 1.40, z) * k + slf * karm)[:, None]
    th = angle_of(V); z = V[:, 2]; r = np.hypot(V[:, 0], V[:, 1] - cy(z)); lo_ = sstep(1.17, 1.14, z); t = LOOSE(th, np.clip(z, 0.94, 1.55)) + 0.0145                       # the tail hangs clear of the trousers
    if "legs" in ADJ:
        t = np.maximum(t, Surf(ADJ["legs"]).radius(th, z) * (z < 1.16) + 0.0045)
    q = np.maximum(r, t) * lo_ + r * (1 - lo_); V[:, 0] *= q / np.maximum(r, 1e-6); V[:, 1] = cy(z) + (V[:, 1] - cy(z)) * q / np.maximum(r, 1e-6)
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.0062 - d, 0, 0.02)[:, None]
    lo = z < 1.25; W[lo] = drop_arms(body.weights(V[lo]))
    for _ in range(4):                                                                             # soft weights, so the loose cloth does not crease where bones meet
        A = np.zeros_like(W); np.add.at(A, E[:, 0], W[E[:, 1]]); np.add.at(A, E[:, 1], W[E[:, 0]]); W = 0.5 * W + 0.5 * A / deg
    bm = SH._bm(V, F); bm.normal_update(); N = np.array([v.normal for v in bm.verts]); bm.free(); return V, N, F, W


def chest():
    pc = Piece("f_chest_blacksmith"); V, N, F, W = linen_mesh(); LAYERS.append((V.copy(), F, W)); cx = np.array([np.abs(V[list(f)][:, 0]).mean() for f in F]); cz = np.array([V[list(f)][:, 2].mean() for f in F]); arm = (cx > 0.186) & (cz > 1.40)
    uvb = lambda P: np.column_stack([(np.radians(angle_of(P)) / (2 * np.pi) + 0.5) * 1.0, P[:, 2] - 0.75 * np.clip(np.abs(P[:, 0]) - 0.06, 0, 0.2) * sstep(1.50, 1.56, P[:, 2])])
    top = ~arm & (cz > 1.485); uvt = lambda P: np.column_stack([P[:, 0] + 0.5, P[:, 1] + np.where(P[:, 1] < -0.02, 1, -1) * (P[:, 2] - 1.605)])
    for sel, uv, per_ in ((~arm & ~top, uvb, 1.0), (top, uvt, 1.0), (arm, arm_uv, 0.28)):
        G = [F[i] for i in np.flatnonzero(sel)]; u = np.unique(np.concatenate(G)); iy = np.full(len(V), -1); iy[u] = np.arange(len(u)); add_round(pc, V[u], [tuple(int(iy[i]) for i in g) for g in G], "bshirt", W[u], uv, per_, "shirt")
    trunk = [f for f, c, h in zip(F, cx, cz) if c < 0.172 or h < 1.30]; ADJ["shirt"] = (V, F, W); ADJ["trunk"] = (V, trunk, W); S = Surf((V, F, W))
    # rolled cuffs: two turns of cloth, one closed profile round the arm
    for sg in (1, -1):
        ring = arm_tools(sg)[2]; nu = 40 if FAST else 72; ph = np.arange(nu) / nu * 360
        prof = np.array([(0.402, 0.004), (0.412, 0.008), (0.4185, 0.014), (0.4190, 0.021), (0.413, 0.0265), (0.400, 0.0290), (0.386, 0.0285), (0.3775, 0.0265), (0.375, 0.0285), (0.369, 0.0325), (0.357, 0.0345), (0.344, 0.0330), (0.337, 0.0285), (0.336, 0.0215), (0.341, 0.015)])
        Vv, PH = np.meshgrid(np.arange(len(prof)), ph, indexing="ij"); a = np.radians(PH); un = 0.5 - 0.5 * np.cos(a); wob = 0.0028 * np.sin(2 * a + 0.8 * sg) + 0.0014 * np.sin(5 * a + 1.3 * sg); X = prof[:, 0][Vv] + wob + 0.006 * np.cos(a + 0.5); o = prof[:, 1][Vv]; o = o + (0.0016 * np.sin(7 * a + 2 * sg + 0.4 * Vv) + 0.0012 * np.sin(11 * a + Vv * 0.5)) * sstep(0.010, 0.02, o)
        P = ring(X, PH, o); s = "Left" if sg > 0 else "Right"; wt = body.weights(ring(np.full((1, nu), 0.365), ph[None], np.full((1, nu), 0.004)).reshape(-1, 3)).mean(0); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        pc.cloth(Cloth("cuff", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu, (len(prof), nu + 1)), np.broadcast_to(L[:, None] * 2 * 1.0, (len(prof), nu + 1))]), "bshirt", np.broadcast_to(wt, (len(prof), nu, NB)).copy(), wrap=True)); ADJ[("cuff", sg)] = P
        # sleeve seam round the shoulder
        t = np.radians(np.linspace(0, 360, 60, endpoint=False)); c = np.column_stack([np.full(60, 0.176 * sg) + sg * 0.012 * np.cos(t), -0.020 - 0.09 * np.sin(t), 1.540 + 0.09 * np.cos(t)]); k = (np.degrees(t) < 128) | (np.degrees(t) > 232); c = np.roll(c, 25, 0)[np.roll(k, 25)]
        p, o_, w_ = lay(S, c, 60, 0.0006, 2.0); welt(pc, p, o_, w_, 0.013, 0.0022, "linen_st", tag="seam")
    # yoke seam and the pleat below it, hem, neck facings, button strip
    p, o, w = lay(S, [S.hit((x, 0.4, 1.500 + 0.10 * abs(x) ** 1.5), (0, -1, 0)) for x in np.linspace(-0.150, 0.150, 9)], 60, 0.0006); welt(pc, p, o, w, 0.013, 0.0022, "linen_st", tag="yoke")
    for l in loops(F)[:1 if len(loops(F)) < 1 else 6]:
        q = V[l]
        if q[:, 2].max() < 1.08:
            p = np.column_stack([g1(q[:, i], 4.0, True) for i in range(3)]); m = 130 if FAST else 240; p, w = resample(np.vstack([p, p[:1]]), m + 1, np.vstack([W[l], W[l][:1]])); p, w = p[:-1], w[:-1]; o = unit(out_pol(p)); lband(pc, p + UP * 0.0045 - o * 0.0012, o, w, 0.013, 0.0032, "linen_st", closed=True, tag="hem")
    for sg in (1, -1):
        p, o, w = lay(S, [S.hit((sg * (0.004 + 0.0535 * t), -0.4, 1.440 + 0.116 * t), (0, 1, 0)) for t in np.linspace(0, 1, 7)], 26, 0.0012); lband(pc, p, o, w, 0.020, 0.0032, "linen_st", tag="facing")
    zz = np.linspace(1.450, 1.012, 14); p, o, w = lay(S, [S.hit((0.0, -0.4, z), (0, 1, 0)) for z in zz], 60, 0.0010); lband(pc, p, o, w, 0.027, 0.0030, "linen_st", tag="placket")
    for t in (0.13, 0.30, 0.47, 0.64, 0.80, 0.96):
        i = int(t * 59); pc.bead(p[i] + o[i] * 0.0022, o[i], 0.0055, 0.0015, w[i], "cord", seg=10, rows=4, tag="button")
    collar(pc); return pc


def collar(pc):
    """turned-down shirt collar: a low stand round the neck, folded over, with points in front"""
    nu = 90 if FAST else 150; th = np.linspace(33, 327, nu); d = np.abs(((th + 180) % 360) - 180); zs = PchipInterpolator([0, 35, 60, 90, 140, 180], [1.545, 1.548, 1.572, 1.603, 1.612, 1.614])(d); a = np.radians(th); s = np.sign(np.sin(a)); fr = sstep(80, 35, d)
    P0 = np.column_stack([0.061 * np.sin(a), -0.030 - 0.066 * np.cos(a), zs]); rad = np.column_stack([np.sin(a), -np.cos(a), 0 * a])
    for _ in range(3):
        q, n, _q = B.signed(body.bvh, P0); P0 = P0 + n * (0.0095 - q)[:, None]; P0 = np.column_stack([g1(P0[:, i], 2.0) for i in range(3)])
    hs = 0.026 - 0.009 * fr; ln = np.interp(d, [33, 48, 80, 130, 180], [0.068, 0.061, 0.050, 0.043, 0.041]); side = np.column_stack([s, 0 * a, 0 * a]); dn = unit(rad * (0.62 - 0.30 * fr - 0.36 * sstep(100, 140, d))[:, None] + DOWN * 0.80 + side * (0.62 * fr)[:, None]); rows, inner = [], []
    for t in (0, 0.5, 1.0):
        rows.append(P0 + UP * (hs * t)[:, None] + rad * 0.0015 * t)
    top = rows[-1]; rows.append(top + UP * 0.0042 + rad * 0.0040); rows.append(top + UP * 0.0025 + rad * 0.0095); e = rows[-1]
    for t in np.linspace(0, 1, 9)[1:]:
        rows.append(e + dn * (ln * t)[:, None])
    P = np.array(rows); sh = P.shape; Q = P[5:].reshape(-1, 3); lo = np.repeat(np.linspace(0, 1, 9)[1:], nu); S = Surf(ADJ["shirt"])
    for _ in range(4):
        q, n, _w = S.near(Q); b, bn, _x = B.signed(body.bvh, Q); dd = np.einsum("ij,ij->i", Q - q, bn); up_ = np.clip(0.0050 + 0.004 * (1 - lo) - dd, 0, 0.02) * (np.linalg.norm(Q - q, axis=1) < 0.03); up_ = np.maximum(up_, np.clip(0.0125 - b, 0, 0.02)); Q = Q + bn * up_[:, None]
    P[5:] = Q.reshape(P[5:].shape); P[4:] = np.stack([gaussian_filter(P[4:, :, i], (0.7, 1.4), mode="nearest") for i in range(3)], -1); w0 = drop_arms(body.weights(P0)); w0 = g1(w0, 4.0); w1 = drop_arms(body.weights(P[-1])); g = np.concatenate([np.zeros(5), np.linspace(0, 1, 9)[1:]])[:, None, None] * 0.7; Wc = w0[None] * (1 - g) + g1(w1, 3.0)[None] * g
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, nu // 2], axis=0), axis=1))]); U = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]); c = Cloth("collar", P, np.dstack([np.broadcast_to(U * 2.6, sh[:2]), np.broadcast_to(L[:, None] * 2, sh[:2])]), "bshirt", Wc)
    n = c.normals(); o = (P[10] - P[4]); mid = nu // 2; c.N = n if n[10, mid] @ (rad[mid] + UP * 0.4) > 0 else -n; plate(pc, c, 0.0026)
    for X, O, w in ((P[-1], c.N[-1], Wc[-1]), (P[5:, 0], c.N[5:, 0], Wc[5:, 0]), (P[5:, -1], c.N[5:, -1], Wc[5:, -1])):
        welt(pc, X + unit(O) * 0.0002, O, w, 0.009, 0.0030, "linen_st", tag="collar_edge")


# ================================================================ WAIST
def two_legs(T, Z):
    """each side goes with its own leg, the middle eases from one to the other over 16 cm"""
    x = skirtR(T, Z) * np.sin(np.radians(T)); k = sstep(-0.080, 0.080, x)[..., None]; return skirtW(T, Z, 1) * k + skirtW(T, Z, -1) * (1 - k)


def under():
    return [ADJ[k] for k in ("legs", "trunk") if k in ADJ]


def waist():
    pc = Piece("f_waist_blacksmith"); nv, nu = (64, 96) if FAST else (120, 190); z = np.linspace(0.68, 1.456, nv); q = np.linspace(-1, 1, nu); Z, Q = np.meshgrid(z, q, indexing="ij"); T = APRON(Z) * Q
    U = Surf(*under()) if under() else None; r = U.radius(T, Z) if U else 0 * T; r = np.where((np.abs(T) > 150) & (Z < 0.95), 0, r); base = np.where(Z < 1.16, skirtR(T, Z) + 0.006, 0); t = sstep(1.12, 1.20, Z); base = np.maximum(base, (LOOSE(T, np.clip(Z, 0.94, 1.55)) + 0.012) * (Z > 1.10))
    R = np.maximum(r + 0.0075 + 0.0060 * np.exp(-(T / 13.0) ** 2) * sstep(0.98, 1.02, Z) + 0.0035 * np.exp(-((Z - 1.012) / 0.028) ** 2), base); R = np.maximum(gaussian_filter(R, (2.2, 2.6), mode="nearest"), R); R = gaussian_filter(R, (1.8, 2.2), mode="nearest")
    hipmax = np.maximum.accumulate(R[(z > 0.68) & (z < 1.10)][::-1], 0)[::-1]; k = (z > 0.68) & (z < 1.10); R[k] = 0.35 * R[k] + 0.65 * hipmax                       # leather hangs from the hips, it does not follow the legs in
    a = np.radians(T); low = sstep(1.05, 0.68, Z); R = R + low * (0.034 * np.abs(np.sin(a)) ** 1.5 + 0.004) + low * 0.0060 * np.sin(5.2 * a + 0.6 + 0.8 * np.sin(6 * Z)) + 0.0030 * np.sin(3 * a + 9 * Z + 1.0) * sstep(1.12, 1.02, Z)
    bb = np.exp(-((Z - 1.215) / 0.026) ** 2) * sstep(85, 60, np.abs(T)); mid = np.exp(-(T / 24.0) ** 2); R = R + bb * (0.0035 + (0.0030 * np.sin(9 * a + 1.0) + 0.0020 * np.sin(14 * a)) * (1 - mid)) + 0.0085 * mid * np.exp(-((Z - 1.215) / 0.045) ** 2) + 0.0030 * mid * np.exp(-((Z - 1.42) / 0.03) ** 2)                      # soft creases where the bib is drawn in by the belt
    P = pol(T, Z, R); UV = np.dstack([0.5 + a * 0.165 / 0.95, (Z - 0.66) / 0.95]); Wt = drop_arms(body.weights(P.reshape(-1, 3), body.torso).reshape(nv, nu, NB)); Wt = drop_arms(Surf(ADJ["trunk"]).near(P.reshape(-1, 3))[2]).reshape(nv, nu, NB) if "trunk" in ADJ else Wt      # the bib rides with the shirt under it
    Wt = smooth_grid(Wt, 8); g = sstep(1.13, 1.20, Z)[..., None]; W = smooth_grid(two_legs(T, Z) * (1 - g) + Wt * g, 4)
    c = Cloth("apron", P, UV, "bapron", W, margin=0.004, weight_fix=0.45); c.on_layers = 0.0062; c.max_off = 0.014; c.sigma = 4.0; c.z0 = Z
    CLOTHS.append((pc, c, dress)); c.hidden = True; return pc


def dress(pc):
    c = next(k for p, k, _ in CLOTHS if k.name == "apron"); c.P[..., 2] = c.z0; n = outward(c); nv, nu = c.P.shape[:2]; c.N = n; plate(pc, c, 0.0036); fr = rim_of(c, c.P)[0], rim_of(c, n)[0], rim_of(c, c.W)[0]; e = fr[0] - fr[1] * 0.0018; welt(pc, e, fr[1], fr[2], 0.0048, 0.0062, closed=True, tag="apron_edge")
    F = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1)]; ap = (c.P.reshape(-1, 3), F, c.W.reshape(-1, NB)); A = Surf(ap); ALL = Surf(ap, *([ADJ["shirt"]] if "shirt" in ADJ else [(body.V, body.T, body.W)])); HIP = Surf(ap, *under())
    zf = lambda z: (z - 0.68) / (1.456 - 0.68)
    # ---- two big pockets
    for sg in (1, -1):
        ang = lambda x, z: np.degrees(np.arcsin(np.clip(x / 0.205, -1, 1))); z0, z1 = 0.800, 0.985; u = lambda x: (lambda t: 0.5 + 0.5 * sg * ang(x + (0.010 * (1 - t) if x > 0.1 else -0.002 * (1 - t)), 0) / float(APRON(z0 + (z1 - z0) * t)))
        l, r = (u(0.052), u(0.158)) if sg > 0 else (u(0.158), u(0.052)); g = panel_on("pocket", c, zf(z0), zf(z1), l, r, 0.0024, "bglove", 18, 16, 0.0035); g.N = unit(g.N); plate(pc, g, 0.0026)
        q, o, w = (rim_of(g, X)[0] for X in (g.P, g.N, g.W)); welt(pc, q, o, w, 0.0065, 0.0034, closed=True, tag="pocket_edge"); a, b = g.P.shape[:2]; fu = np.linspace(0, b - 1, 30); top = g.at(np.full(30, (a - 1) * 0.90), fu); welt(pc, top + g.at(np.full(30, (a - 1) * 0.90), fu, g.N) * 0.0004, g.at(np.full(30, (a - 1) * 0.90), fu, g.N), g.at(np.full(30, (a - 1) * 0.90), fu, g.W), 0.0050, 0.0020, tag="pocket_top")
        for j in (0.6, b - 1.6):
            p_, o_, w_ = g.at([a - 1.7], [j])[0], g.at([a - 1.7], [j], g.N)[0], g.at([a - 1.7], [j], g.W)[0]; rivets(pc, [p_], [o_], [w_], 0.0034)
    # ---- shoulder straps, crossed on the back
    for sg in (1, -1):
        X = 0.0035 if sg > 0 else 0.0
        fx = lambda z: float(np.interp(z, [1.39, 1.60], [0.099, 0.094])); bx = lambda z: float(np.interp(z, [1.20, 1.255, 1.40, 1.60], [-0.100, -0.072, 0.0, 0.084]))
        ctrl = [ALL.hit((sg * fx(z), -0.6, z), (0, 1, 0), 0.004) for z in np.linspace(1.390, 1.565, 9)] + [ALL.hit((sg * (0.093 - 0.006 * k), -0.03 + 0.12 * np.sin(b) - 0.0, 1.55 + 0.20), (0, 0, -1), 0.004) for k, b in ((0, -0.25), (0.5, 0.0), (1, 0.25))] + [ALL.hit((sg * bx(z), 0.5, z), (0, -1, 0), 0.004) for z in np.linspace(1.585, 1.205, 18)]
        p, o, w = lay(ALL, ctrl, 90, 0.0030, 2.6, 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); p = p + o * (X * np.exp(-((p[:, 2] - 1.385) / 0.05) ** 2) * (p[:, 1] > 0))[:, None]; w = drop_arms(w, 0.6)
        lband(pc, p, o, w, 0.034, 0.0042, taper=[0.55] + [0.92] + [1] * 26 + [0.92, 0.40]); at = lambda z, back: int(np.argmin(np.abs(p[:, 2] - z) + 9 * ((p[:, 1] > -0.03) != back)))
        for z, back in ((1.468, False), (1.262, True)):
            i = at(z, back); f = p[i] + o[i] * 0.0046; buckle(pc, f, o[i], p[i + 1] - p[i - 1], w[i], 0.0355); j = i - 5 if not back else i + 5; sd = unit(np.cross(o[j], p[j + 1] - p[j - 1])); k = p[j] + o[j] * 0.0050 + sd * np.linspace(-0.020, 0.020, 7)[:, None]; k[[0, -1]] -= o[j] * 0.0045; lband(pc, k, o[j], w[j], 0.0105, 0.0034, tag="keeper")
        i = at(1.405, False); rivets(pc, [p[i] + o[i] * 0.004], [o[i]], [w[i]], 0.0042); ii = [at(z, True) for z in (1.345, 1.325, 1.305)] + [at(1.225, True)]
        for i in ii:
            pc.torus(p[i] + o[i] * 0.0044, o[i], 0.0028, 0.0010, w[i], seg=10, ring=4, tag="eyelet")
    for sg in (1, -1):                                                                              # riveted ends of the bib at the back
        h = c.at([zf(1.225) * (nv - 1)], [(nu - 1) * (0.5 + 0.5 * sg * 0.955)]); oo = c.at([zf(1.225) * (nv - 1)], [(nu - 1) * (0.5 + 0.5 * sg * 0.955)], n); ww = c.at([zf(1.225) * (nv - 1)], [(nu - 1) * (0.5 + 0.5 * sg * 0.955)], c.W); lband(pc, h + oo * 0.001 + UP * np.linspace(-0.026, 0.024, 6)[:, None], oo[0], ww[0], 0.017, 0.0034, tag="tab"); rivets(pc, [h[0] + oo[0] * 0.004], [oo[0]], [ww[0]], 0.0045)
    # ---- belts: a level one with the buckle, a slanting one hung with the tongs
    TT = np.linspace(-180, 180, 120 if FAST else 180, endpoint=False)
    def ringline(zfun, gap, width):
        zz = zfun(TT); r = np.max([HIP.radius(TT, zz + k * width) for k in (-0.45, 0, 0.45)], 0); r = np.maximum(gaussian_filter1d(r, 4.0, mode="wrap"), r); r = gaussian_filter1d(r, 2.0, mode="wrap") + gap; f = lambda t, X=r: np.interp(((np.asarray(t, float) + 180) % 360) - 180, np.append(TT, 180), np.append(X, X[0]))
        return f, zfun
    z1 = lambda t: 1.163 + 0.006 * np.cos(np.radians(np.asarray(t, float) - 180)) + 0.004 * np.sin(np.radians(np.asarray(t, float))); r1, _ = ringline(z1, 0.0030, 0.040); w1 = hipW(TT, z1(TT)); lband(pc, pol(TT, z1(TT), r1(TT)), radial(TT), w1, 0.040, 0.0050, closed=True, tag="belt")
    B1 = lambda t, h=0.0, dz=0.0: (pol(np.array([float(t)]), np.array([float(z1(t)) + dz]), np.array([float(r1(t)) + 0.0040 + h]))[0], radial(np.array([float(t)]))[0], hipW(np.array([float(t)]), np.array([float(z1(t))]))[0])
    z2 = lambda t: 1.160 - 0.062 * np.exp(-((((np.asarray(t, float) + 82 + 180) % 360) - 180) / 58.0) ** 2) + 0.012 * np.exp(-((((np.asarray(t, float) - 150 + 180) % 360) - 180) / 40.0) ** 2); r2, _ = ringline(z2, 0.0030, 0.034)
    t2 = np.linspace(24, -214, 130); rr = np.maximum(r2(t2), np.where(np.abs(z2(t2) - z1(t2)) < 0.040, r1(t2) - 0.0005, 0)); kb = sstep(-105, -150, t2); rr = rr + 0.0065 * kb * sstep(-214, -200, t2); rr = gaussian_filter1d(rr, 3.0, mode="nearest"); rr = np.maximum(rr, r2(t2)); rr = rr - 0.0060 * sstep(6, 22, t2); P2 = pol(t2, z2(t2), rr); w2 = hipW(t2, np.clip(z2(t2), WZ[0], WZ[-1])); lband(pc, P2, radial(t2), w2, 0.034, 0.0044, tag="belt2", taper=[0.8] + [1] * 40 + [0.8]); holes(pc, P2, radial(t2), w2, (0.16, 0.22, 0.28))
    p, o, w = B1(-3); along = B1(0)[0] - B1(-6)[0]; buckle(pc, p + o * 0.0010, o, along, w, 0.046)                                                             # buckle, tongue, keeper, hanging end
    tt = np.linspace(-1.5, 27, 26); X = [B1(t, 0.0025 + 0.0022 * np.sin(np.pi * k), -0.010 * k ** 2) for t, k in zip(tt, np.linspace(0, 1, 26))]; tp, to, tw = (np.array([x[i] for x in X]) for i in range(3)); lband(pc, tp, to, tw, 0.035, 0.0040, taper=[1] * 18 + [0.92, 0.5, 0.12], tag="tongue"); holes(pc, tp, to, tw, (0.30, 0.52, 0.72)); holes(pc, *(np.array([B1(t)[i] for t in np.linspace(-60, 60, 121)]) for i in range(3)), (0.33, 0.27, 0.80, 0.88))
    def hanger(t, zlow, width, lift=0.0055, over=True, pointed=False):
        """leather strap looped over the belt and hanging down the apron; returns its low end (point, outward, weights)"""
        k = 26; zz = np.linspace(float(z1(t)) + 0.026, zlow, k); ra = HIP.radius(np.full(k, float(t)), zz) + lift; b = np.abs(zz - float(z1(t))) < 0.027; ra = np.where(b, np.maximum(ra, float(r1(t)) + 0.0065), ra); ra[0] -= 0.007; ra = gaussian_filter1d(np.maximum(ra, 0), 1.3, mode="nearest"); P = pol(np.full(k, float(t)), zz, ra); O = unit(np.column_stack([radial(np.full(k, float(t)))[:, :2], np.gradient(ra) / np.maximum(-np.gradient(zz), 1e-6)])); j, _, wa = A.near(P); hb = hipW(np.array([float(t)]), np.array([float(z1(t))]))[0]; m = sstep(float(z1(t)) - 0.02, float(z1(t)) - 0.075, zz)[:, None]; w_ = hb * (1 - m) + g1(wa, 2) * m
        lband(pc, P, O, w_, width, 0.0042, taper=[1] * 20 + ([0.95, 0.6, 0.15] if pointed else [1, 0.9]), tag="hanger"); return P, O, w_
    P, O, w = hanger(12, 1.030, 0.034, pointed=True); holes(pc, P, O, w, (0.45, 0.68))
    # ---- iron things
    ST = Piece.ribbon
    def iron(path, out, w, width, thick, taper=None, seg=10):
        pc.ribbon(np.asarray(path), out, w, width, thick, "iron", mat="steel", seg=seg, taper=taper, scale=1.0, tag="iron")
    def spl(pts, n=22):
        q = np.array(pts, float); s = np.linspace(0, 1, len(q)); return np.column_stack([PchipInterpolator(s, q[:, i])(np.linspace(0, 1, n)) for i in range(q.shape[1])])
    def tool(o0, side, out, w, arms, width, thick, taper, lean=0.0):
        """a pair of crossed arms: arms = points (across, down) of the right-hand one, mirrored for the other"""
        d = unit(np.cross(side, out)); d = d if d[2] < 0 else -d; d = unit(d + lean)
        for s in (1, -1):
            q = spl(arms, 30); iron(o0 + side * (s * q[:, :1]) + d * q[:, 1:2] + out * (s * thick * 0.42 * np.exp(-((q[:, 1:2] - arms_pivot(arms)) / 0.03) ** 2)), out, w, width, thick, taper)
        return d
    def arms_pivot(arms):
        q = spl(arms, 60); i = int(np.argmin(np.abs(q[:, 0]))); return q[i, 1]
    # pliers, right front
    P, O, w = hanger(-28, 1.062, 0.029); p, o = P[-1], unit(O[-1] * [1, 1, 0]); rivets(pc, [P[12] + O[12] * 0.0045], [O[12]], [w[12]], 0.0048); s = unit(np.cross(UP, o)); m = P[-1] + o * 0.0065 + UP * 0.026
    zc = 0.985; tq = -30.0; wa = A.near(pol(np.array([tq]), np.array([zc]), HIP.radius(np.array([tq]), np.array([zc])) + 0.01))[2][0]; tilt = o
    rm = [HIP.radius(np.array([-28 + e]), np.array([zk]))[0] for zk in (1.05, 1.02, 0.98, 0.94, 0.90) for e in (-6, 0, 6)]; r0 = float(max(rm)) + 0.0115; m = pol(np.array([-28.0]), np.array([1.078]), np.array([max(r0, float(np.hypot(P[-1][0], P[-1][1] - cy(P[-1][2]))) + 0.008)]))[0]
    d = tool(m, s, o, wa, [(-0.006, 0.0), (-0.019, 0.012), (-0.021, 0.030), (-0.009, 0.048), (0.0, 0.058), (0.012, 0.072), (0.027, 0.105), (0.030, 0.140), (0.017, 0.176)], 0.0095, 0.0080, [0.55, 0.95, 1.15, 1.25, 1.5, 1.5, 1.0, 0.85, 0.8, 0.8, 0.75, 0.6]); pc.lathe = None
    lathe(pc, m + d * 0.057 - o * 0.007, o, [(0, 0.0005), (0.0005, 0.0085), (0.012, 0.0085), (0.0145, 0.0055), (0.0155, 0.0004)], wa, "steel", 16, tag="rivet_iron")
    # hook, left front
    P, O, w = hanger(27, 1.060, 0.031); rivets(pc, [P[12] + O[12] * 0.0045], [O[12]], [w[12]], 0.0048); o = unit(O[-1] * [1, 1, 0]); s = unit(np.cross(UP, o)); r0 = float(max(HIP.radius(np.array([27.0 + e]), np.array([zk]))[0] for zk in (1.04, 1.0, 0.96, 0.93) for e in (-5, 0, 6))) + 0.0115; m = pol(np.array([27.0]), np.array([1.050]), np.array([max(r0, float(np.hypot(P[-1][0], P[-1][1] - cy(P[-1][2]))) + 0.007)]))[0]; wa = A.near((m + DOWN * 0.06)[None])[2][0]
    a = np.linspace(0, 2 * np.pi, 26, endpoint=False); pc.ribbon(m + s * (np.cos(a) * 0.0165)[:, None] + UP * (np.sin(a) * 0.0165)[:, None], o, wa, 0.0055, 0.0055, "iron", mat="steel", seg=8, closed=True, tag="ring")
    h = spl([(0, 0.012), (0.0045, 0.022), (0.001, 0.036), (-0.008, 0.062), (-0.012, 0.085), (-0.006, 0.104), (0.010, 0.112), (0.026, 0.104), (0.033, 0.088), (0.0335, 0.074), (0.036, 0.062)], 46); iron(m + s * h[:, :1] + DOWN * h[:, 1:2] + o * 0.004, o, wa, 0.0082, 0.0082, [0.8, 1, 1, 1, 1.05, 1.1, 1.05, 0.9, 0.7, 0.25])
    # long tongs, right hip, through a loop on the slanting belt
    tq = -74.0; rr_ = lambda zk: float(max(HIP.radius(np.array([tq + e]), np.array([zk]))[0] for e in (-8, 0, 8))); r = max(rr_(1.17), rr_(1.12)) + 0.020; sl = max(0.0, max((rr_(zk) + 0.012 - r) / (1.196 - zk) for zk in (1.05, 1.0, 0.95, 0.90, 0.85, 0.80))); o = radial(np.array([tq]))[0]; tn = unit(np.cross(UP, o)); s = unit(tn * 0.80 - o * 0.60 * np.sign((tn * [1, 0, 0]).sum())); s = unit(np.array([-0.86, 0.50, 0.0])) if False else s; f = unit(np.cross(s, UP)); f = f if f @ o > 0 else -f; m = pol(np.array([tq]), np.array([1.196]), np.array([r]))[0]; H = hipW(np.array([tq]), np.array([1.10]))[0]; wt = 0.74 * H + 0.26 * bone(RightUpLeg=1.0)
    d = tool(m, s, f, wt, [(-0.0080, 0.0), (-0.0105, 0.012), (-0.026, 0.026), (-0.029, 0.045), (-0.016, 0.066), (0.0, 0.078), (0.0115, 0.095), (0.0165, 0.150), (0.0215, 0.260), (0.0245, 0.400)], 0.0130, 0.0115, [1.35, 1.35, 1.3, 1.35, 1.5, 1.35, 1.05, 0.9, 0.85, 0.8, 0.8, 0.8, 0.75], lean=o * sl); lathe(pc, m + d * 0.078 - f * 0.010, f, [(0, 0.0005), (0.0005, 0.0100), (0.018, 0.0100), (0.021, 0.0065), (0.022, 0.0004)], wt, "steel", 16, tag="rivet_iron")
    a = np.linspace(0, 2 * np.pi, 30, endpoint=False); cc = m + d * 0.128; lp = cc + s * (np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.7 * 0.0255)[:, None] + f * (np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.7 * 0.0115)[:, None]; lband(pc, lp, lp - cc, wt, 0.026, 0.0036, closed=True, tag="tong_loop")
    q0 = pol(np.array([tq]), np.array([float(z2(tq))]), np.array([float(r2(tq)) + 0.003]))[0]; q1 = cc - o * 0.010; u = np.linspace(0, 1, 9)[:, None]; lband(pc, q0 * (1 - u) + q1 * u + o * 0.006 * np.sin(np.pi * u) + UP * 0.016 * (1 - u), o, H * (1 - u) + wt * u, 0.030, 0.0040, tag="frog")
    # pouch, left hip, on two hangers
    tq = 72.0; rr_ = lambda zk: float(max(HIP.radius(np.array([tq + e]), np.array([zk]))[0] for e in (-10, 0, 10))); r = rr_(1.095) + 0.002; sl = max(0.0, max((rr_(zk) + 0.002 - r) / (1.098 - zk) for zk in (1.05, 1.0, 0.955))); H = hipW(np.array([tq]), np.array([1.09]))[0]; wt = 0.70 * H + 0.30 * bone(LeftUpLeg=1.0); m = pol(np.array([tq]), np.array([1.098]), np.array([r]))[0]; box(pc, m, radial(np.array([tq]))[0], wt, sl)
    for t in (56, 88):
        P, O, w = hanger(t, 1.085, 0.024, lift=0.004); rivets(pc, [P[13] + O[13] * 0.0045], [O[13]], [w[13]], 0.0040)


def box(pc, p, out, w, lean=0.0, width=0.098, height=0.142, depth=0.056):
    """the square tool pouch: a stiff body with rounded edges, a flap that wraps over the top, and a closing strap"""
    o = unit(np.array([out[0], out[1], 0])); s = np.cross(UP, o); UPS = unit(UP - o * lean); o = np.cross(s, UPS); nu, nv = (36, 16) if FAST else (60, 26); a = np.arange(nu) / nu * 2 * np.pi; sq = lambda x, e: np.sign(x) * np.abs(x) ** e; V = np.linspace(0, 1, nv); g = np.interp(V, [0, 0.03, 0.09, 0.6, 1], [0.30, 0.86, 1.0, 1.0, 0.95]); dp = np.interp(V, [0, 0.03, 0.09, 0.4, 1], [0.30, 0.80, 0.97, 1.0, 0.86])
    Q = p + s * (sq(np.cos(a), 0.32)[None] * g[:, None] * width / 2)[..., None] + o * ((sq(np.sin(a), 0.36)[None] * dp[:, None] * 0.5 + 0.5) * depth)[..., None] + UPS * ((V - 1) * height)[:, None, None]; W = np.broadcast_to(w, (nv, nu, NB)).copy(); pc.cloth(Cloth("pouch", Q, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.62, (nv, nu + 1)), np.broadcast_to(V[:, None] * height * 2, (nv, nu + 1))]), "bglove", W, wrap=True))
    for x in (Q[1], Q[-1]):
        welt(pc, x, x - x.mean(0), w, 0.006, 0.0045, closed=True, tag="pouch_edge")
    for sx in (1, -1):
        e = np.array([p + s * sx * width * 0.485 + o * depth * 0.965 + UPS * h for h in np.linspace(-0.004, -height * 0.955, 12)]); welt(pc, e, unit(o + s * sx), w, 0.0060, 0.0042, tag="pouch_edge")
    prof = np.array([(-0.004, -0.030), (-0.003, -0.002), (0.004, 0.0065), (depth * 0.5, 0.0085), (depth * 0.92, 0.0065), (depth + 0.0035, -0.004), (depth + 0.0055, -0.020), (depth + 0.0060, -0.045), (depth + 0.0060, -0.068), (depth + 0.0062, -0.080)]); t = np.linspace(0, 1, 22); L = np.linspace(0, 1, len(prof)); pr = np.column_stack([PchipInterpolator(L, prof[:, i])(t) for i in (0, 1)]); X = np.linspace(-1, 1, 15); cut = 1 - 0.0 * X; G = np.array([[p + s * x * (width * 0.525) + o * q[0] + UPS * (q[1] + 0.016 * (max(abs(x) - 0.45, 0) / 0.55) ** 2.2 * sstep(0.72, 1.0, tt)) for x in X] for q, tt in zip(pr, t)])
    c = Cloth("flap", G, np.dstack([np.broadcast_to(X * width, (22, 15)), np.broadcast_to(t[:, None] * 0.34, (22, 15))]), "bstrap", np.broadcast_to(w, (22, 15, NB)).copy()); n = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))); c.N = n if (n[-1] @ o).sum() > 0 else -n; plate(pc, c, 0.0032); q, oo, ww = (rim_of(c, x)[0] for x in (c.P, c.N, c.W)); welt(pc, q, oo, ww, 0.0060, 0.0040, closed=True, tag="flap_edge")
    st = np.array([p + o * (depth + 0.0095) + UPS * h for h in np.linspace(-0.046, -0.122, 12)]); st[-4:] -= o * np.linspace(0, 0.004, 4)[:, None]; lband(pc, st, o, w, 0.017, 0.0036, taper=[1] * 9 + [0.9, 0.35], tag="pouch_strap"); k = np.array([p + s * x + o * (depth + 0.0135) + UPS * -0.094 for x in np.linspace(-0.012, 0.012, 5)]); lband(pc, k, o, w, 0.010, 0.0034, tag="pouch_keep")
    rivets(pc, [p + s * x + o * (depth + 0.0075) + UPS * -0.050 for x in (-0.021, 0.021)], [o, o], [w, w], 0.0042)


# ================================================================ HANDS
def hands(sg):
    s = ".L" if sg > 0 else ".R"; pc = Piece("f_hands_blacksmith" + s)
    ex = lambda V, N: np.interp(np.abs(V[:, 0]), [0.62, 0.70, 0.76], [0, 0.0008, 0.0012]) + 0.0007 * np.sin(np.abs(V[:, 0]) * 260 + 9 * V[:, 1])
    V, N, F, W = skin_layer(pc, "bglove", lambda V: V[:, 0] * sg > 0.60, [((0.625 * sg, 0, 0), (-sg, 0, 0))], lift=0.0032, smooth=2, extra=ex, under=False); S = Surf((V, F, W))
    off = lambda v, a: np.interp(v, [0, 0.10, 0.45, 0.74, 0.88, 1.0], [0.0260, 0.0245, 0.0170, 0.0095, 0.0068, 0.0062]) + 0.0030 * np.sin(2 * np.pi * (v * 3.6 + 0.10 * np.sin(np.radians(a) * 2 + 0.7))) * sstep(0.30, 0.60, v) * sstep(1.0, 0.86, v) * (0.6 + 0.4 * np.cos(np.radians(a) + 1.0)) + 0.0014 * np.sin(np.radians(a) * 3 + 5 * v) * (1 - v)
    c = limb_grid("gauntlet", "arm", sg, lambda a: 0.552 + 0.007 * np.cos(np.radians(a - 60)), 0.708, off, "bglove", 34, 72); c.N = outward(c); plate(pc, c, 0.0034); a, b = c.P.shape[:2]
    for i, wd, up_ in ((0, 0.0115, 0.0006), (a - 1, 0.0070, 0.0006)):
        welt(pc, c.P[i] + c.N[i] * up_, c.N[i], c.W[i], wd, 0.0046, closed=True, tag="cuff_edge")
    for fu in (0.0, 0.5):                                                                           # seams along the back of the arm and underneath, on over the hand
        j = np.full(a, fu * b); v = np.arange(a) * 1.0; welt(pc, c.at(v, j) + c.at(v, j, c.N) * 0.0003, c.at(v, j, c.N), c.at(v, j, c.W), 0.0062, 0.0036, tag="seam")
    p, o, w = lay(S, [(sg * x, -0.063 - 0.02 * t, 1.62) for t, x in zip(np.linspace(0, 1, 5), np.linspace(0.708, 0.800, 5))], 24, 0.0006); welt(pc, p, o, w, 0.0052, 0.0028, tag="hand_seam")
    return pc


# ================================================================ FEET
def feet(sg):
    s = ".L" if sg > 0 else ".R"; pc = Piece("f_feet_blacksmith" + s); top = 0.332; cx = lambda z: np.interp(z, [0.0, 0.10, 0.33], [0.165, 0.157, 0.138]) * sg
    def ex(V, N):
        z = V[:, 2]; a = np.arctan2((V[:, 0] - cx(z)) * sg, -(V[:, 1] + 0.035)); e = np.interp(z, [0.02, 0.07, 0.12, 0.20, 0.28, 0.33], [0.0015, 0.003, 0.0045, 0.0085, 0.0110, 0.0125]) + 0.0026 * pipe(2 * np.pi * z / 0.048 + 2.4 * np.sin(a) + 1.3 * np.sin(2 * a + 1) + 1.1 * np.sin(z * 41), 0.10) * (0.35 + 0.65 * sstep(-0.4, 0.8, np.sin(a * 2 + 23 * z))) * np.interp(z, [0.08, 0.12, 0.17, 0.23, 0.29], [0, 1, 1, 0.45, 0]); return e + 0.0100 * sstep(-0.150, -0.195, V[:, 1]) * np.clip(N[:, 2], 0, 1) + 0.0025 * sstep(-0.185, -0.225, V[:, 1]) * sstep(0.02, 0.05, z)
    V, N, F = boot(pc, sg, top, "bboot", "bstrap", lift=0.0060, close=0.018, extra=ex)
    for i, (tag, _k, _n) in enumerate(pc.tag):                                                      # sole: below the skin, wider and thicker than the shared one
        if tag == "sole":
            q = pc.v[i]; m = q.mean(0); hi = q[:, 2] > 0.004; q[:, 2] = np.where(hi, q[:, 2] * 1.55, -0.005); d = q[:, :2] - [0.170 * sg, -0.11]; q[:, :2] += unit(d) * 0.0045
        if tag == "boot":
            q = pc.v[i]; q[:, 2] = np.where(q[:, 2] < 0.004, -0.004, q[:, 2])
    W = body.weights(V); S = Surf((V, F, W)); k = V[:, 2] > 0.18; IN = V - N * 0.0032; G = [f[::-1] for f in F if all(k[i] for i in f)]; u = np.unique(np.concatenate(G)); iy = np.full(len(V), -1); iy[u] = np.arange(len(u)); add_boxed(pc, IN[u], [[int(iy[i]) for i in f] for f in G], "bstrap", W[u], "boot_in")
    l = next(l for l in loops(F) if V[l][:, 2].mean() > top - 0.01); q = np.column_stack([g1(V[l][:, i], 1.2, True) for i in range(3)]); m = 70; q, w = resample(np.vstack([q, q[:1]]), m + 1, np.vstack([W[l], W[l][:1]])); q, w = q[:-1], w[:-1]; o = unit((q - q.mean(0)) * [1, 1, 0]); lband(pc, q - o * 0.0030 + DOWN * 0.005, o, w, 0.0125, 0.0068, "lwelt", closed=True, tag="boot_top")
    cp = lambda a, z: S.hit(np.array([cx(z) + sg * 0.3 * np.sin(np.radians(a)), -0.040 - 0.3 * np.cos(np.radians(a)), z]), np.array([-sg * np.sin(np.radians(a)), np.cos(np.radians(a)), 0]), 0.003); line = lambda pts, n, h=0.0008, sf=2.0: lay(S, pts, n, h, sf)
    p, o, w = line([cp(180, z) for z in np.linspace(0.318, 0.075, 9)], 40); lband(pc, p, o, w, 0.019, 0.0032, "lbelt", tag="backstay")
    for a in (62, 236):
        p, o, w = line([cp(a + 10 * (0.33 - z), z) for z in np.linspace(0.320, 0.070, 9)], 40); welt(pc, p, o, w, 0.0055, 0.0030, tag="shaft_seam")
    for z in (0.292, 0.196):                                                                        # side buckles
        p, o, w = line([cp(a, z + 0.004 * np.sin(np.radians(a * 2))) for a in np.linspace(36, 146, 9)], 44, 0.0015, 2.5); lband(pc, p, o, w, 0.0195, 0.0038, taper=[0.35, 0.9] + [1] * 14 + [0.9, 0.6]); i = 24; buckle(pc, p[i] + o[i] * 0.0042, o[i], p[i + 1] - p[i - 1], w[i], 0.0205); k = p[i + 6] + o[i + 6] * 0.0045 + UP * np.linspace(-0.012, 0.012, 5)[:, None]; lband(pc, k, o[i + 6], w[i + 6], 0.0075, 0.0030, tag="keeper")
    # instep guard: a rounded flap over the ankle, laces under it
    nv, nu = (12, 13) if FAST else (18, 19); t = np.linspace(0, 1, nv); X = np.linspace(-1, 1, nu); fo = np.array([0.0145 * sg, -1.0]); fo = unit(fo); sd = np.array([-fo[1], fo[0]]) * 1.0; G = np.zeros((nv, nu, 3)); Wg = np.zeros((nv, nu, NB)); On = np.zeros((nv, nu, 3))
    for i, tt in enumerate(t):                                                                       # rays from in front, turning downward onto the instep
        e = np.radians(np.interp(tt, [0, 0.4, 1], [4, 14, 52])); dr = np.array([0, np.cos(e), -np.sin(e)]); zc = np.interp(tt, [0, 0.45, 1], [0.198, 0.140, 0.052]); C = np.array([cx(zc) - sg * 0.004 + sg * 0.004 * tt, -0.040, zc]); hw = np.interp(tt, [0, 0.10, 0.3, 1], [0.020, 0.028, 0.031, 0.038]); dip = -0.010 * sstep(0.75, 1, tt)
        g = np.array([S.hit(C - dr * 0.35 + np.array([x * hw, 0, 0]) + np.array([0, 0, 1.0]) * dip * x * x, dr, 0.004) for x in X]); q, n, w = S.near(g); G[i], On[i], Wg[i] = q, n, w
    On = unit(gaussian_filter(On, (1.5, 1.5, 0), mode="nearest")); G = gaussian_filter(G, (0.8, 0.8, 0), mode="nearest") + On * (0.0045 + 0.0015 * np.sin(np.pi * t))[:, None, None]; c = Cloth("guard", G, np.dstack([np.broadcast_to(X * 0.08, (nv, nu)), np.broadcast_to(t[:, None] * 0.26, (nv, nu))]), "bboot", smooth_grid(Wg, 4)); c.N = On; plate(pc, c, 0.0032); q, o, w = (rim_of(c, x)[0] for x in (c.P, c.N, c.W)); welt(pc, q, o, w, 0.0062, 0.0038, closed=True, tag="guard_edge")
    dr = np.array([0, np.cos(np.radians(54)), -np.sin(np.radians(54))]); inst = lambda x, y: S.hit(np.array([cx(0.1) + sg * (0.010 + 0.10 * y) + x, -0.040 - y, 0.052]) - dr * 0.35, dr, 0.004)
    for y, hw in ((0.010, 0.021), (0.025, 0.020), (0.040, 0.018)):                                  # laces and their facings below the guard
        q, o, w = line([inst(x * hw, y) for x in np.linspace(-1, 1, 7)], 14, 0.0026, 1.0); pc.ribbon(q, o, w, 0.0052, 0.0044, "cord", seg=6, tag="lace")
        for x in (0, -1):
            pc.torus(q[x] + o[x] * 0.0004, o[x], 0.0036, 0.0012, w[x], seg=10, ring=4, tag="eyelet")
    q, o, w = line([inst(x, y) for x, y in ((-0.036, -0.012), (-0.032, 0.010), (-0.029, 0.030), (-0.022, 0.050), (0.0, 0.060), (0.022, 0.050), (0.029, 0.030), (0.032, 0.010), (0.036, -0.012))], 44, 0.0008, 1.5); welt(pc, q, o, w, 0.0058, 0.0032, tag="facing")
    q, o, w = line([np.array([0.172 * sg + sg * 0.0 + 0.085 * np.sin(b), -0.150 - 0.052 * np.cos(b), 0.12 - 0.075 * (np.abs(np.sin(b)) ** 3)]) for b in np.linspace(-1.5, 1.5, 11)], 36, 0.0006, 1.5); welt(pc, q, o, w, 0.0050, 0.0026, tag="toecap")
    return pc


run(OUTFIT, [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet)], ["trim", "steel", "bapron", "bglove", "bboot", "bstrap", "bshirt", "btrousR", "btrousL", "bband"])
