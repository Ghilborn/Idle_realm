"""Plate tier 3, female: dragon-scale plate over royal-blue quilted cloth. Closed helmet with a spiked crown and pointed visor, mail collar, scalloped breastplate and
backplate with crossed straps, spiky pauldrons, ridged elbow cops; belt with hoops, scale tassets, pouch, rings and chains; clawed gauntlets; quilted and ragged skirts over
blue trousers with thigh lames and winged knee cops; scale greaves and pointed sabatons.
Nothing here is solved: cloth has the skin's own weights, plates are rigid and laid clear of what is under them."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from scipy.ndimage import map_coordinates, maximum_filter
from scipy.spatial import ConvexHull

TILE.update(steel=0.5, quilt=0.28, bluecloth=0.5, skirts=1.0, rleather=0.5, gloveleather=0.5, dark=0.5, mail=0.105, dragon=1.0)
TORSO = bone(Spine1=0.45, Spine2=0.55); HD = bone(Head=1.0); HIPS = bone(Hips=1.0)
B1 = lambda s, n: bone(**{SIDE[s] + n: 1.0})
DONE = {}                                                          # finished pieces that others lie on
CELLS = np.random.default_rng(3)


# ================================================================ laying
def bvh(pc):
    if getattr(pc, "_n", -1) != len(pc.f):
        pc._b = BVHTree.FromPolygons(np.vstack(pc.v).tolist(), [tuple(f) for f in pc.f]); pc._n = len(pc.f)
    return pc._b


def height(P, N, pcs, far=0.07, deep=0.03):
    """how high the outermost surface of the pieces stands over points P along N (nan: nothing there)"""
    sh = P.shape[:-1]; P = P.reshape(-1, 3); N = unit(np.broadcast_to(N, sh + (3,)).reshape(-1, 3)); h = np.full(len(P), np.nan)
    for pc in pcs:
        if pc is None or not pc.f:
            continue
        b = bvh(pc)
        for i in range(len(P)):
            r = b.ray_cast(Vector(P[i] + N[i] * far), Vector(-N[i]), far + deep)
            if r[0] is not None:
                h[i] = np.nanmax([h[i], far - r[3]])
    return h.reshape(sh)


def clear(c, pcs, gap=0.004, soft=1.5, far=0.05):
    """push a grid out along its normals until it lies gap over the pieces, softly"""
    n = outward(c); e = np.maximum(np.nan_to_num(height(c.P, n, pcs, far, 0.02), nan=-1.0) + gap, 0); md = ("nearest", "wrap" if c.wrap else "nearest")
    e = np.maximum(gaussian_filter(e, soft, mode=md), e); e = np.maximum(gaussian_filter(e, soft * 0.6, mode=md), e * 0.97); c.P = c.P + n * e[..., None]; return c


def lay(P, N, pcs, lift=0.0005, sm=1.0, far=0.06):
    """drop a path on the surface of the pieces, bridging hollows a little"""
    h = height(P, N, pcs, far); k = np.isfinite(h); i = np.arange(len(h)); h = np.interp(i, i[k], h[k]) if k.any() else np.zeros(len(h)); h = np.maximum(gaussian_filter1d(h, sm, mode="nearest"), h) if sm else h
    return P + unit(np.asarray(N, float)) * (gaussian_filter1d(h, 0.7, mode="nearest") + lift)[:, None]


def lstrap(pc, P, N, W, width=0.02, thick=0.004, on=(), at=None, holes=(), rivet=(), tip=False, lift=0.0, sm=1.5, n=30, mat="rleather", far=0.06, bsize=1.05):
    """leather strap along P, laid on the pieces; at: buckles at these shares of its length; tip: its end runs to a point"""
    N = np.broadcast_to(np.asarray(N, float), np.shape(P)); W = np.broadcast_to(np.asarray(W, float), (len(P), NB)); P, N, W = resample(np.asarray(P, float), n, N, W); N = unit(N)
    if on:
        P = lay(P, N, on, 0.0004, sm, far)
    P = P + N * (lift + thick * 0.5); pc.ribbon(P, N, W, width, thick, "strap", mat, flat=True, tag="lstrap", taper=[1] * 10 + [0.95, 0.25] if tip else None)
    for a in at if at is not None else ():
        i = int(np.clip(a * (n - 1), 1, n - 2)); buckle(pc, P[i] + N[i] * thick * 0.5, N[i], P[i + 1] - P[i - 1], W[i], width * bsize)
        j = min(n - 1, i + max(2, int(n * 0.10))); b = np.cross(N[j], unit(P[j] - P[j - 1])); pc.ribbon(np.array([P[j] + b * width * k + N[j] * thick * 0.45 for k in np.linspace(-0.6, 0.6, 5)]), N[j], W[j], width * 0.30, thick * 0.7, "strap", mat, flat=True, tag="keeper")
    for a in holes:
        i = int(a * (n - 1)); pc.torus(P[i] + N[i] * thick * 0.5, N[i], 0.0030, 0.0010, W[i], seg=8, ring=4, tag="eyelet")
    for a in rivet:
        i = int(a * (n - 1)); stud(pc, P[i] + N[i] * thick * 0.5, N[i], W[i], 0.0038)
    return P, N, W


def stud(pc, p, o, w, r=0.0034):
    pc.bead(np.asarray(p) + unit(o) * r * 0.15, o, r, r * 0.6, w, "plain", seg=7, rows=4, tag="stud")


# ================================================================ dragon plates
class Edge:                                                        # what dragon() hands back: free edge, its tips
    pass


def dragon(pc, c, lo, hi, ribs, w, depth=0.012, point=0.008, left=0.0, right=1.0, lift=0.0, step=0.006, crease=0.003, tip=0.004, thick=0.003, m=6, side=True, studs=False, rise=0.0, bulge=0.0, dome=0.0, name="scale"):
    """One plate of the dragon armour on grid c, from its free edge lo to the edge hi that the next plate covers (shares of c; lo > hi turns it upside down). ribs: shares across where the
    raised ribs run; at each the free edge comes out to a point (point: metres, number or list), between them it is an arc (depth metres). left, right: sides as functions of v.
    Metres: lift, step (stands off toward the free edge), crease (ribs raised), tip (points flare out), rise (the whole free edge turned out), bulge and dome (rounded across, and both ways). w: one weight vector"""
    sg = 1.0 if (hi if not callable(hi) else hi(0.5)) > (lo if not callable(lo) else lo(0.5)) else -1.0; a, b = c.P.shape[:2]; n = outward(c); LV = np.linalg.norm(np.diff(c.P, axis=0), axis=2).sum(0).mean()
    ribs = np.asarray(ribs, float); pt = np.full(len(ribs), point, float) if np.isscalar(point) else np.asarray(point, float); dp = np.full(len(ribs) - 1, depth, float) if np.isscalar(depth) else np.asarray(depth, float)
    L = left if callable(left) else (lambda v: 0 * v + left); Rr = right if callable(right) else (lambda v: 0 * v + right); T = np.array([0, 0.05, 0.16, 0.38, 0.68, 1.0]); T2 = np.concatenate([[0.16, 0.0], T]); inn = np.array([1, 1, 0, 0, 0, 0, 0, 0])
    E, EN, cols = [], [], []
    for k in range(len(ribs) - 1):
        s = np.linspace(0, 1, m + 1); q = ribs[k] + (ribs[k + 1] - ribs[k]) * s; ve = curve(lo, q) + sg / LV * (-(pt[k] * (1 - s) + pt[k + 1] * s) + dp[k] * np.sin(np.pi * s) ** 0.8 + 0.5 * (pt[k] * (1 - s) + pt[k + 1] * s) * np.sin(np.pi * s)); vh = curve(hi, q)
        V = ve[None] + (vh - ve)[None] * T2[:, None]; Vc = np.clip(V, 0, 1); U = L(Vc) + (Rr(Vc) - L(Vc)) * q[None]; fv, fu = Vc * (a - 1), U * (b if c.wrap else b - 1); P = c.at(fv, fu); N = unit(c.at(fv, fu, n)); near = np.abs(2 * s - 1)
        over_ = (V - Vc) * LV                                      # beyond the grid: run on straight
        if np.abs(over_).max() > 1e-5:
            d = unit(c.at(np.full_like(fv, a - 1.001 if V.max() > 1 else 1.0), fu) - c.at(np.full_like(fv, a - 2.0 if V.max() > 1 else 0.0), fu)); P = P + d * over_[..., None]
        off = lift + step * (1 - T2)[:, None] + crease * near[None] ** 1.7 + (tip * near[None] ** 4 + rise) * ((1 - T2) ** 2.5)[:, None] + bulge * np.sin(np.pi * q)[None] + dome * np.sin(np.pi * np.clip(T2 * 0.85 + 0.15, 0, 1))[:, None] * np.sin(np.pi * q)[None] ** 0.5 - thick * inn[:, None]
        P = P + N * off[..., None]; i, j = CELLS.integers(0, 4, 2); fl = CELLS.random() < 0.5; uv = np.dstack([np.broadcast_to((i + 0.012 + 0.976 * (1 - s if fl else s)) / 4, V.shape), np.broadcast_to(((j + 0.015 + 0.97 * T2) / 4)[:, None], V.shape)])
        pc.cloth(Cloth(name, P, uv, "dragon", np.broadcast_to(w, P.shape[:2] + (NB,)).copy())); E.append(P[2]); EN.append(N[2]); cols.append((P[2:], N[2:]))
        if studs:
            for ss in (0.16, 0.84) if len(ribs) < 6 else (0.18,):
                x = int(round(ss * m)); stud(pc, P[4, x] * 0.7 + P[5, x] * 0.3, N[4, x], w, 0.0026)
    if side:
        for P, N in ((cols[0][0][:, 0], cols[0][1][:, 0]), (cols[-1][0][:, -1], cols[-1][1][:, -1])):
            pc.ribbon(P - N * thick * 0.4, N, w, 0.0050, 0.0050, "plain", seg=6, tag="side")
    e = Edge(); e.P, e.N = np.vstack(E), np.vstack(EN); e.tips = np.array([x[0] for x in E] + [E[-1][-1]]); e.tn = np.array([x[0] for x in EN] + [EN[-1][-1]]); e.cols = cols; return e


def fplate(pc, c, lo, hi, left, right, f, w, mat="steel", thick=0.0035, rim=0.005, nv=17, nu=25, name="fplate", rimmat="plain"):
    """a plate with free form: f(q, t) = metres off the grid. Outline as in armor_plate"""
    t = np.linspace(0, 1, nv); q = np.linspace(0, 1, nu); T, Q = np.meshgrid(t, q, indexing="ij"); a, b = c.P.shape[:2]; l0, h0, l, r = curve(lo, q), curve(hi, q), curve(left, t), curve(right, t)
    FV = np.clip(l0 + (h0 - l0) * T, 0, 1) * (a - 1); FU = (l[:, None] + (r - l)[:, None] * Q) * (b if c.wrap else b - 1); N = unit(c.at(FV, FU, outward(c))); P = c.at(FV, FU) + N * f(Q, T)[..., None]
    Lx = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax)
    o = Cloth(name, P, np.dstack([Lx(1) * tile(mat) + CELLS.random(), Lx(0) * tile(mat) + CELLS.random()]), mat, np.broadcast_to(w, (nv, nu, NB)).copy()); o.N = N; plate(pc, o, thick, rimmat if rim else None, rim or 0.004); m = outward(o); o.N = m; return o


def smooth_ring(R, ax=1.2, th=2.0):
    return gaussian_filter(R, (ax, th), mode=("nearest", "wrap"))


# ================================================================ chest
_z = np.arange(1.14, 1.581, 0.01)


def plate_shell():
    """one smooth, all-convex surface round the trunk for breastplate and backplate; it hangs from the bust, following the waist only partly"""
    S = torso_shell(1.12, 1.58); t, z = np.meshgrid(TH, _z); R = S(t, z); R = 0.5 * (R + R[:, np.argmin(np.abs(((TH[None] + TH[:, None] + 180) % 360) - 180), 0)]); an = np.radians(TH); H = R.copy(); D = np.stack([np.sin(an), np.cos(an)], -1)
    for i in range(len(_z)):
        xy = R[i, :, None] * D; hu = xy[ConvexHull(xy).vertices]; e = np.roll(hu, -1, 0) - hu; nn = np.stack([e[:, 1], -e[:, 0]], -1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); k = (hu * nn).sum(1); q = D @ nn.T; H[i] = np.where(q > 1e-6, k / np.maximum(q, 1e-6), 9).min(1)
    M = R * 0.15 + H * 0.85; i0 = int(np.argmin(np.abs(_z - 1.375))); low = sstep(1.375, 1.24, _z)[:, None]; M = np.maximum(M, M * (1 - 0.55 * low) + M[i0][None] * 0.55 * low); return ring_interp(np.maximum(smooth_ring(M, 2.0, 2.2), R), _z, TH)


def chest():
    pc = Piece("f_chest_plate_tier_3"); Rp = plate_shell()
    puffy = lambda V, N: 0.0022 * np.sin(2 * np.pi * angle_of(V) / 22.5) ** 2 * sstep(1.12, 1.17, V[:, 2])
    Vg, Ng, Fg, Wg = skin_layer(pc, "quilt", lambda V: (V[:, 2] > 1.03) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.25), [((0, 0, 1.072), (0, 0, -1)), ((0, 0, 1.624), (0, 0, 1)), ((0.205, 0, 0), (1, 0, 0)), ((-0.205, 0, 0), (-1, 0, 0))], lift=0.0075, smooth=12, extra=puffy, uv=torso_uv, period=1.0, tag="gambeson")
    for L in loops(Fg)[:4]:                                        # hem and neckline
        q = Vg[L]
        if np.ptp(q[:, 2]) < 0.07 and len(L) > 30:
            pc.ribbon(q, Ng[L], Wg[L], 0.010, 0.006, "strap", "bluecloth", closed=True, tag="gambeson")
    for s in (1, -1):
        slv = lambda V, N: 0.0035 * (0.5 + 0.5 * np.sin(np.abs(V[:, 0]) * 2 * np.pi / 0.07)) * sstep(0.30, 0.36, np.abs(V[:, 0])) * sstep(0.60, 0.54, np.abs(V[:, 0])) + 0.004 * np.exp(-((np.abs(V[:, 0]) - 0.44) / 0.06) ** 2)
        V, N, F, W = skin_layer(pc, "quilt", lambda V: (V[:, 0] * s > 0.115) & (V[:, 0] * s < 0.70) & (V[:, 2] > 1.30), [((0.145 * s, 0, 0), (-s, 0, 0)), ((0.665 * s, 0, 0), (s, 0, 0))], lift=0.0070, smooth=6, extra=lambda V, N: slv(V, N) + 0.0025 * sstep(0.24, 0.18, np.abs(V[:, 0])) - 0.0035 * sstep(0.55, 0.60, np.abs(V[:, 0])), uv=arm_uv, period=0.28, tag="sleeve")
        for L in loops(F)[:2]:
            if np.abs(V[L, 0]).mean() > 0.6:
                pc.ribbon(V[L], N[L], W[L], 0.010, 0.005, "strap", "bluecloth", closed=True, tag="sleeve")
        V, N, F, W = skin_layer(pc, "mail", lambda V: (V[:, 0] * s > 0.13) & (V[:, 0] * s < 0.40) & (V[:, 2] > 1.30), [((0.172 * s, 0, 0), (-s, 0, 0)), ((0.362 * s, 0, 0), (s, 0, 0))], lift=0.0125, smooth=8, uv=arm_uv, period=0.28, tag="mail")
        c = limb_grid("ms", "arm", s, 0.362, 0.335, 0.0165, "rleather", nv=8, nu=48)
        i = c.P.shape[0] // 3; ph = (np.arange(41) / 40 + 0.55) * c.P.shape[1]; lstrap(pc, c.at(np.full(41, i), ph), c.at(np.full(41, i), ph, outward(c)), c.at(np.full(41, i), ph, c.W), 0.020, 0.004, at=[0.76], n=41)
    under = pc; DONE["cloth"] = under
    # ---- body plates
    vz = lambda z: (np.asarray(z, float) - 1.215) / (1.562 - 1.215); zv = lambda v: 1.215 + v * (1.562 - 1.215)
    front = torso_grid("front", Rp, lambda t: 0 * t + 1.215, lambda t: 0 * t + 1.562, 0.0185, "steel", -96, 96, nv=60, nu=140); back = torso_grid("back", Rp, lambda t: 0 * t + 1.215, lambda t: 0 * t + 1.562, 0.0175, "steel", 84, 276, nv=60, nu=140)
    for c in (front, back):
        clear(c, [pc], 0.0035, 2.5); c.W = np.broadcast_to(TORSO, c.W.shape).copy()
    blades(back)
    hf = lambda v: PchipInterpolator([1.215, 1.36, 1.41, 1.45, 1.49, 1.53, 1.562], [94, 90, 84, 75, 67, 59, 52])(zv(v)); hb = lambda v: PchipInterpolator([1.215, 1.36, 1.41, 1.45, 1.49, 1.53, 1.562], [92, 89, 83, 76, 66, 55, 48])(zv(v))
    for c, h, zs, pts in ((front, hf, (1.470, 1.402, 1.330, None), 0.024), (back, hb, (1.488, 1.424, 1.360, 1.295, None), 0.018)):
        l, r = (lambda v, h=h: 0.5 - h(v) / 192), (lambda v, h=h: 0.5 + h(v) / 192); R = [0, 0.13, 0.30, 0.5, 0.70, 0.87, 1]; k = len(zs)
        for i in reversed(range(k)):
            hi = 1.0 if i == 0 else vz(zs[i - 1] + 0.030)
            lo = vz(zs[i]) if zs[i] else (lambda q, f=(c is front): vz(1.226 + (0.034 if f else 0.014) * (1 - abs(2 * q - 1) ** 1.6)))
            dragon(pc, c, lo, hi, R, TORSO, depth=[0.008, 0.012, 0.017, 0.017, 0.012, 0.008] if zs[i] else 0.006, point=[0.002, 0.007, 0.010, pts, 0.010, 0.007, 0.002] if zs[i] else [0.0, 0.004, 0.004, 0.002, 0.004, 0.004, 0.0], left=l, right=r, lift=0.0, step=0.0068, crease=0.0032, tip=0.0025, m=8, side=False, rise=0.0 if zs[i] else 0.002, name="body plate")
        v = np.linspace(0.012, 1.0, 46); n = outward(c)
        for u in (l(v), r(v)):                                     # rolled border down the armholes and sides
            P = c.at(v * (c.P.shape[0] - 1), u * (c.P.shape[1] - 1)); N = unit(c.at(v * (c.P.shape[0] - 1), u * (c.P.shape[1] - 1), n)); pc.ribbon(P + N * 0.0035, N, TORSO, 0.0085, 0.0085, "plain", seg=7, tag="border")
        u = np.linspace(l(np.array(1.0)), r(np.array(1.0)), 30); P = c.at(np.full(30, c.P.shape[0] - 1.0), u * (c.P.shape[1] - 1)); N = unit(c.at(np.full(30, c.P.shape[0] - 1.0), u * (c.P.shape[1] - 1), n)); pc.ribbon(P + N * 0.001, N, TORSO, 0.007, 0.006, "plain", seg=7, tag="border")
    # ---- straps: over the shoulders, crossed on the back, at the sides, two on the belly
    for s in (1, -1):
        a = np.radians(np.linspace(-32, 184, 44)); o = np.column_stack([np.interp(np.linspace(0, 1, 44), [0, 0.5, 1], [0.093, 0.108, 0.088]) * s, np.full(44, -0.045), np.full(44, 1.490)]); D = np.column_stack([0 * a, -np.cos(a), np.sin(a)])
        lstrap(pc, o + D * 0.10, D, TORSO, 0.024, 0.0042, [pc], at=[0.075], rivet=[0.965], sm=1.2, n=44, far=0.10)
        t0, z0 = 180 - s * 6.5, 1.427; t1, z1 = 180 - s * 36, 1.538; k = np.linspace(0, 1, 24); th = t0 + (t1 - t0) * k; z = z0 + (z1 - z0) * k; lstrap(pc, pol(th, z, Rp(th, z)), radial(th), TORSO, 0.022, 0.0042, [pc], rivet=[0.10], n=24, sm=2.0)
        t0, z0 = 180 - s * 6.5, 1.392; t1, z1 = 180 - s * 80, 1.292; th = t0 + (t1 - t0) * k; z = z0 + (z1 - z0) * k ** 1.15; lstrap(pc, pol(th, z, Rp(th, z)), radial(th), TORSO, 0.022, 0.0042, [pc], rivet=[0.07], n=24, sm=2.0)
        k = np.linspace(0, 1, 20); th = s * (74 + 34 * k); z = 0 * k + 1.283; lstrap(pc, pol(th, z, Rp(th, z)), radial(th), TORSO, 0.018, 0.004, [pc], at=[0.35], n=20, sm=2.0)
    p = pol(np.array([180.0]), np.array([1.4095]), Rp(np.array([180.0]), np.array([1.4095]))); h = float(np.nanmax(height(pol(np.linspace(172, 188, 9), np.full(9, 1.4095), Rp(np.linspace(172, 188, 9), np.full(9, 1.4095))), radial(np.linspace(172, 188, 9)), [pc]))); pc.torus(p[0] + np.array([0, h + 0.003, 0]), np.array([0, 1.0, 0]), 0.0205, 0.0052, TORSO, seg=24, ring=8, tag="ring")
    z = np.linspace(1.10, 1.262, 16); P = pol(0 * z, z, hipR(0 * z, np.minimum(z, 1.25))); W = body.weights(P); lstrap(pc, P, radial(0 * z), W, 0.012, 0.0035, [DONE["cloth"]], n=16, sm=2.0)
    for z in (1.252, 1.215):
        th = np.linspace(-25, 25, 21); P = pol(th, 0 * th + z, hipR(th, 0 * th + z)); lstrap(pc, P, radial(th), body.weights(P), 0.0165, 0.004, [pc], at=[0.5], rivet=[0.07, 0.93], tip=True, n=21, lift=0.0012, sm=2.0)
    trunk = Piece("trunk"); trunk.v, trunk.f = list(pc.v), list(pc.f); DONE["trunk"] = trunk      # what the mail collar lies on: without the pauldrons, or it climbs their fins
    for s in (1, -1):
        shoulder(pc, s); elbow(pc, s)
    ride(pc, Rp); collar(pc); DONE["chest"] = pc; return pc


def ride(pc, Rp):
    """what lies well under the breastplate or backplate moves with the plate, not with the skin (after the helper of plate_tier_1)"""
    for i in range(len(pc.v)):
        if pc.tag[i][0] == "gambeson":
            V = pc.v[i]; th = np.abs(angle_of(V)); ed = np.interp(V[:, 2], [1.215, 1.36, 1.41, 1.45, 1.49, 1.53, 1.562], [94, 90, 84, 75, 67, 59, 52]); inside = np.maximum(ed - th, ed - (180 - th)); k = sstep(1.255, 1.315, V[:, 2]) * sstep(1.555, 1.525, V[:, 2]) * sstep(3, 18, inside); pc.w[i] = pc.w[i] * (1 - k[:, None]) + TORSO * k[:, None]


def blades(c, gap=0.0135, most=0.017):
    """stand the backplate off the shoulder blades as far as they come out in the walk and the runs (helper of plate_tier_2)"""
    n = outward(c); sh = c.P.shape[:2]; e = np.zeros(sh); Z = c.P[..., 2]
    for _c, _f, M in body.frames({"Walking": 3.0, "Run_03": 4.0, "Running": 4.0}):
        P, A = B.lbs(c.P.reshape(-1, 3), c.W.reshape(-1, NB), M); d = B.signed(body._bvh(B.lbs(body.V, body.W, M)[0], body.T), P, 0.06)[0].reshape(sh); e = np.maximum(e, gap - d)
    body.rig.data.pose_position = "REST"; e = np.maximum(e, e[:, ::-1]) * sstep(1.36, 1.42, Z); log("shoulder blades: most", round(float(e.max()), 4)); e = np.clip(e, 0, most); e = np.maximum(gaussian_filter(e, (4, 6), mode="nearest"), 0.92 * gaussian_filter(e, (1.5, 2), mode="nearest")); c.P = c.P + n * e[..., None]


def shoulder(pc, s):
    """cap with an upright fin beside the neck, four spiky lames down the arm"""
    X0, X1 = 0.352, 0.126; c = limb_grid("pauldron", "arm", s, X0, X1, 0.0, "steel", nv=52, nu=96); clear(c, [DONE["cloth"]], 0.004, 2.0); vx = lambda x: (X0 - x) / (X0 - X1); n = outward(c)
    v = np.linspace(0, 1, c.P.shape[0])[:, None]; c.P = c.P + n * (0.004 + 0.010 * sstep(0.45, 0.95, v))[..., None]        # roomier over the joint, so the lames can turn inside the cap
    arm = B1(s, "Arm"); capw = bone(**{SIDE[s] + "Shoulder": 0.62, SIDE[s] + "Arm": 0.38}); deg = lambda a: a / 360
    for i, x in enumerate((0.338, 0.311, 0.284, 0.257)):
        g = 92 + 2 * i; dragon(pc, c, vx(x), vx(x - 0.050), [0, 0.20, 0.40, 0.60, 0.80, 1], arm, depth=0.009, point=[0.001, 0.009, 0.013, 0.013, 0.009, 0.001], left=deg(-g), right=deg(g), lift=0.001 * i, step=0.0085, crease=0.003, tip=0.0085, m=5, studs=i % 2 == 0, name="lame")
    dragon(pc, c, vx(0.226), vx(0.134), [0, 0.25, 0.5, 0.75, 1], capw, depth=0.016, point=[0.0, 0.016, 0.022, 0.016, 0.0], left=lambda v: deg(-84 + 14 * sstep(0.5, 1, v)), right=lambda v: deg(84 - 14 * sstep(0.5, 1, v)), lift=0.010, step=0.008, crease=0.0045, tip=0.010, m=8, side=True, studs=True, name="cap")
    a = np.linspace(-74, 74, 33); h = 0.012 + 0.046 * np.cos(np.radians(np.clip(a * 1.15 + 6, -90, 90))) ** 2.2; r = np.linspace(0, 1, 9); b0 = c.at(np.full(33, vx(0.139) * (c.P.shape[0] - 1)), a / 360 * c.P.shape[1]); bn = unit(c.at(np.full(33, vx(0.139) * (c.P.shape[0] - 1)), a / 360 * c.P.shape[1], n)); base = b0 + bn * 0.013
    P = base[None] + bn[None] * (r[:, None] * h)[..., None] + np.array([s, 0, 0]) * (-0.010 * np.sin(np.pi * r[:, None]) * h / 0.05 + 0.016 * r[:, None] ** 2.2 * h / 0.05)[..., None]
    g = Cloth("fin", P, np.dstack([np.broadcast_to(a / 180 * 0.4, (9, 33)), r[:, None] * h * 2]), "steel", np.broadcast_to(capw, (9, 33, NB)).copy()); g.N = g.normals(); plate(pc, g, 0.004, "plain", 0.006)


def elbow(pc, s):
    """big faceted cop on the back of the elbow, a flange round it, a strap over the crook"""
    X0, X1 = 0.525, 0.365; c = limb_grid("cop", "arm", s, X0, X1, 0.0, "steel", nv=36, nu=80); clear(c, [pc], 0.003, 2.0); w = B1(s, "Arm"); mid = 270 / 360
    pyr = lambda q, t: np.minimum(1 - np.abs(2 * q - 1), 1 - np.abs(2 * t - 1))
    f = lambda q, t: 0.004 + 0.034 * np.clip(0.6 * np.minimum(1.25 * (1 - np.abs(2 * q - 1)), 1.25 * (1 - np.abs(2 * t - 1))) + 0.4 * (1 - np.abs(2 * q - 1)) * (1 - np.abs(2 * t - 1)), 0, 1) ** 0.85
    out = lambda q: 0.10 * (1 - abs(2 * q - 1)) ** 0.8; hw = lambda t: 0.235 * (0.62 + 0.38 * np.sin(np.pi * t) ** 0.8)
    fplate(pc, c, lambda q: 0.02 + 0.14 * abs(2 * q - 1) ** 1.3, lambda q: 0.98 - 0.14 * abs(2 * q - 1) ** 1.3, lambda t: mid - hw(t) - 0.012, lambda t: mid + hw(t) + 0.012, lambda q, t: 0.002 + 0.007 * np.abs(2 * t - 1) ** 3 + 0.0 * q, w, nv=15, nu=31, name="flange")
    o = fplate(pc, c, lambda q: 0.10 + 0.17 * abs(2 * q - 1) ** 1.2, lambda q: 0.90 - 0.17 * abs(2 * q - 1) ** 1.2, lambda t: mid - hw(t), lambda t: mid + hw(t), f, w, nv=21, nu=31, name="cop")
    for q, t in ((0.08, 0.5), (0.92, 0.5)):
        i, j = int(t * 20), int(q * 30); stud(pc, o.P[i, j], o.N[i, j], w, 0.004)
    k = np.linspace(0, 1, 30); ph = (-8 + 206 * k) / 360 * c.P.shape[1]; fv = np.full(30, 0.5 * (c.P.shape[0] - 1)); lstrap(pc, c.at(fv, ph), unit(c.at(fv, ph, outward(c))), c.at(fv, ph, c.W), 0.020, 0.004, [DONE["cloth"]], n=30, sm=2.0, at=[0.78])


# ================================================================ mail collar (round 3: in the chest slot)
def collar(pc):
    """wide mail collar over the breastplate, closed round the neck; part of the chest piece (round 3)"""
    nu = 96; nv = 40; th = np.arange(nu) / nu * 360; a = np.radians(th); cyy = -0.030; on = [DONE.get("trunk")]; ss = np.arange(0.030, 0.26, 0.004); G = np.full((nu, len(ss)), np.nan); rn = np.zeros((nu, 8)); zn_ = np.linspace(1.668, 1.612, 8)
    D = np.stack([np.sin(a), -np.cos(a), 0 * a], -1)
    for j in range(nu):
        for i, z in enumerate(zn_):
            o = np.array([0, cyy, min(z, 1.650)]); h = body.ray(body.bvh, o + D[j] * 0.001, D[j], 0.12); rn[j, i] = 0.052 if h is None else np.linalg.norm((h - o)[:2])
        for i, s_ in enumerate(ss):
            o = np.array([0, cyy, 1.645]) + D[j] * s_; z = [r.z for b in [body.bvh] + ([bvh(on[0])] if on[0] else []) for r in [b.ray_cast(Vector(o), Vector(DOWN), 0.4)[0]] if r is not None]; G[j, i] = max(z) if z else np.nan
    rn = np.minimum(gaussian_filter(rn, (3, 1.5), mode=("wrap", "nearest")), 0.075) + 0.009; path = []; low = gaussian_filter1d(np.interp(np.abs(((th + 180) % 360) - 180), [0, 40, 70, 120, 180], [1.478, 1.488, 1.40, 1.40, 1.500]), 2, mode='wrap')
    end = np.interp(np.abs(((th + 180) % 360) - 180), [0, 40, 75, 100, 135, 180], [0.166, 0.158, 0.134, 0.130, 0.138, 0.142]); fr = np.interp(np.abs(((th + 180) % 360) - 180), [0, 35, 60, 180], [0.010, 0.006, 0, 0])
    for j in range(nu):
        k = ss > rn[j, -1] - 0.004; g = np.where(np.isfinite(G[j]), G[j], np.nanmin(G[j])); g = np.minimum(g, 1.622); g = np.maximum.accumulate(g[::-1])[::-1]; x = np.concatenate([rn[j], ss[k]]); z = np.concatenate([zn_, np.minimum(g[k], 1.612)])
        L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))]); e = np.interp(end[j], ss, np.interp(ss, x[8:], L[8:])); e = min(e, np.interp(-low[j], -z, L)); t = np.linspace(e, 0, nv); path.append(np.column_stack([np.interp(t, L, x), np.interp(t, L, z)]))
    Q = gaussian_filter(np.array(path), (2.5, 1.5, 0), mode=("wrap", "nearest", "nearest")); R, Z = Q[..., 0].T, Q[..., 1].T; P = np.stack([R * np.sin(a), cyy - R * np.cos(a), Z], -1); c = Cloth("collar", P, np.zeros((nv, nu + 1, 2)), "mail", np.zeros((nv, nu, NB)), wrap=True)
    n = c.normals(); n = n if (n[..., 2]).mean() > 0 else -n; c.P = P = P + n * 0.0050
    for _ in range(2):
        h = height(P, n, [on[0]] if on[0] else [], 0.05, 0.02); e = np.maximum(np.nan_to_num(h, nan=-1) + 0.0045, 0); d = B.signed(body.bvh, P.reshape(-1, 3), 0.05)[0].reshape(nv, nu); e = np.maximum(e, 0.0055 - d); e = np.clip(e, 0, 0.03); e = np.maximum(gaussian_filter(e, 1.5, mode=("nearest", "wrap")), e * 0.9); P = P + n * e[..., None]
    c.P = P; W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 5, wrap=True); W = drop_arms(W); rr = np.hypot(P[..., 0], P[..., 1] - cyy); k = (sstep(1.600, 1.560, P[..., 2]) * sstep(0.070, 0.11, rr))[..., None]; c.W = W * (1 - k) + bone(Spine1=0.30, Spine2=0.70) * k
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); rep = 7; c.UV = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * rep, (nv, nu + 1)), np.broadcast_to((L * tile("mail"))[:, None], (nv, nu + 1))]); pc.cloth(c)
    I = P - n * 0.0045; pc.cloth(Cloth("collar_in", I[:14], c.UV[:14], "mail", c.W[:14], wrap=True), flip=True); pc.ribbon(0.5 * (P[0] + I[0]), n[0], c.W[0], 0.0075, 0.0075, "strap", "mail", closed=True, tag="hem", scale=0.35); pc.ribbon(P[-1], n[-1], c.W[-1], 0.006, 0.006, "strap", "mail", closed=True, tag="hem", scale=0.35)


# ================================================================ legs
def limb_uv(V):
    """cloth wrapped round the middle of each leg, seam inside"""
    m = [body.V[(np.abs(body.V[:, 2] - z) < 0.01) & (body.V[:, 0] > 0.0) & (body.arm_w < 0.02)] for z in (0.15, 0.4, 0.6, 0.8, 0.94)]; zs = (0.15, 0.4, 0.6, 0.8, 0.94); mx = np.interp(V[:, 2], zs, [(q[:, 0].min() + q[:, 0].max()) / 2 for q in m]); my = np.interp(V[:, 2], zs, [(q[:, 1].min() + q[:, 1].max()) / 2 for q in m])
    a = np.arctan2(V[:, 1] - my, (np.abs(V[:, 0]) - mx) * -1); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.5, V[:, 2]])


def legs():
    pc = Piece("f_legs_plate_tier_3"); DONE["legs"] = pc; rx = run_extra(0.0065, 0.0035, 0.009)

    def loose(V, N):
        x, z = np.abs(V[:, 0]), V[:, 2]; inn = np.clip(-N[:, 0] * np.sign(V[:, 0]), 0, 1); e = rx(V, N) + 0.0045 * sstep(0.2, 0.7, inn) * np.interp(z, [0.70, 0.80, 0.93, 0.99], [0, 1, 1, 0]); bk = sstep(0.25, 0.85, N[:, 1])
        return e + bk * np.interp(z, [0.45, 0.52, 0.66, 0.76], [0, 1, 1, 0]) * (0.004 + 0.0045 * np.sin(z * 2 * np.pi / 0.052 + 3.0 * np.sin(9 * x)))
    V, N, F, W = skin_layer(pc, "bluecloth", lambda V: (V[:, 2] > 0.10) & (V[:, 2] < 1.16) & (body.arm_w < 0.02), [((0, 0, 0.170), (0, 0, -1)), ((0, 0, 1.095), (0, 0, 1))], lift=0.0055, smooth=7, extra=loose, uv=limb_uv, period=0.5, tag="trousers")
    for L in loops(F)[:3]:
        pc.ribbon(V[L], N[L], W[L], 0.012, 0.006, "strap", "bluecloth", closed=True, tag="trousers")
    for s in (1, -1):
        thigh_knee(pc, s)
    skirts(pc); return pc


def thigh_knee(pc, s):
    up, dn = B1(s, "UpLeg"), B1(s, "Leg"); Z0, Z1 = 0.42, 0.83; c = limb_grid("tk", "leg", s, Z0, Z1, 0.0, "steel", nv=60, nu=96); clear(c, [pc], 0.0045, 2.0, 0.04); vz = lambda z: (z - Z0) / (Z1 - Z0); d = lambda a: a / 360; L, R = d(-72), d(98)
    ribs = [0, 0.20, 0.42, 0.68, 1]                               # the middle rib stands over the shin (0 degrees)
    for i, (zt, zb) in enumerate(((0.800, 0.655), (0.742, 0.650), (0.706, 0.640), (0.676, 0.630))):       # points up, the lower plate over the upper
        dragon(pc, c, vz(zt), vz(zb), ribs, up, depth=0.013, point=[0.004, 0.004, 0.013, 0.004, 0.004], left=L, right=R, lift=0.0018 * i, step=0.003, crease=0.0035, tip=0.0015, m=6, name="thigh", studs=i == 1)
    for zt, zb, l in ((0.476, 0.600, 0.0), (0.510, 0.622, 0.0040)):          # V plates below the knee turn with the shin and slide under the cop
        dragon(pc, c, vz(zt), vz(zb), ribs, dn, depth=0.009, point=[0.0, 0.004, 0.026, 0.004, 0.0], left=d(-66), right=d(90), lift=0.009 + l, step=0.003, crease=0.003, tip=0.001, m=6, name="below")
    dragon(pc, c, vz(0.556), vz(0.632), ribs, up, depth=0.003, point=[0.0, 0.004, 0.016, 0.004, 0.0], left=L, right=R, lift=0.0125, step=0.002, crease=0.0062, tip=0.0, m=8, bulge=0.006, dome=0.013, thick=0.004, name="knee")
    dragon(pc, c, vz(0.652), vz(0.596), ribs, up, depth=0.010, point=[0.012, 0.004, 0.020, 0.004, 0.012], left=d(-68), right=d(94), lift=0.0195, step=0.001, crease=0.0062, tip=0.003, m=8, bulge=0.007, dome=0.004, thick=0.004, name="knee_brow")
    # wing beside the knee: a tall blade, its two ends curling out
    lo = lambda q: vz(0.600 - 0.072 * np.sin(np.pi * q) ** 0.75 - 0.012); hi = lambda q: vz(0.600 + 0.098 * np.sin(np.pi * np.clip(q * 1.08, 0, 1)) ** 1.6 + 0.012)
    fplate(pc, c, lo, hi, d(66), d(124), lambda q, t: 0.029 + 0.024 * np.abs(2 * t - 0.9) ** 2.2 + 0.004 * np.exp(-((q - 0.5) / 0.12) ** 2), up, "steel", nv=21, nu=17, name="wing")
    for z, a0, a1, at in ((0.742, 92, 294, 0.17), (0.632, 96, 292, 0.17)):
        k = np.linspace(0, 1, 34); ph = (a0 + (a1 - a0) * k) / 360 * c.P.shape[1]; fv = np.full(34, vz(z) * (c.P.shape[0] - 1)); lstrap(pc, c.at(fv, ph), unit(c.at(fv, ph, outward(c))), up, 0.021, 0.0042, [pc], at=[at], n=34, sm=2.0, far=0.03)


def back_blend(T, Z, wide=0.06):
    """skirt weights: each half goes with its own leg, handing over softly across the middle of the back"""
    a, b = skirtW(T, Z, 1), skirtW(T, Z, -1); x = skirtR(T, Z) * np.sin(np.radians(T)); k = np.where(np.cos(np.radians(T)) < 0, 0.5 + 0.5 * np.clip(x / wide, -1, 1), (x > 0) * 1.0)[..., None]; return a * k + b * (1 - k)


def skirt_cloth(pc, name, e0, z0, z1, lay_, gap, vcell, nv=44, nu=150, soft=2.5, wave=1.0):
    """one skirt from front edge to front edge round the back, laid over all that is in pc and hanging plumb"""
    v = np.linspace(0, 1, nv); q = np.linspace(0, 1, nu); Vv, Q = np.meshgrid(v, q, indexing="ij"); Z = curve(z0, q)[None] * (1 - Vv) + z1 * Vv; E = e0(Z); T = E + (360 - 2 * E) * Q; r = skirtR(T, Z) + lay_ + wave * (1 + 0.9 * sstep(0.95, 0.72, Z)) * fold_amp(Z) * (1 + fold(T, Z)) * 0.7
    D = radial(T); O = pol(T, Z, 0 * r); h = height(O + D * r[..., None], D, [pc], 0.09, 0.03); nd = np.maximum(np.nan_to_num(h, nan=-1.0) + gap, 0); nd = np.maximum(gaussian_filter(nd, soft, mode="nearest"), nd); r = r + nd
    y = r[::-1]; m = np.maximum.accumulate(y, 0); k = 0.75; y = y * (1 - k) + m * k; r = gaussian_filter(np.maximum(y[::-1], r), (1.2, 1.0), mode="nearest"); P = pol(T, Z, r); zz = (Z - vcell[0]) / vcell[1]
    c = Cloth(name, P, np.dstack([Q, vcell[2] + 0.5 * np.clip(zz, 0.004, 0.996)]), "skirts", back_blend(T, Z)); c.T, c.Z = T, Z; return c


def skirts(pc):
    e = lambda z: np.interp(z, [0.70, 0.95, 1.10], [19.0, 9.0, 5.0]); rag = skirt_cloth(pc, "ragskirt", e, lambda q: 0.722 - 0.010 * abs(2 * q - 1) ** 6 + 0.006 * np.sin(q * 23), 1.104, 0.0015, 0.0045, (0.66, 0.50, 0.0)); pc.cloth(rag); ragged_hem(pc, rag, "hem", 0.055, 0.0075, 0.066, 5)
    for w in ("e0", "e1"):
        p, n, W = edge_of(rag, w)[:3]; pc.ribbon(p, n, W, 0.009, 0.0045, "strap", "bluecloth", tag="edge")
    e2 = lambda z: np.interp(z, [0.86, 1.10], [16.0, 9.0]); qs = skirt_cloth(pc, "quiltskirt", e2, 0.868, 1.110, 0.004, 0.0050, (0.80, 0.36, 0.5), nv=30, wave=0.5)
    ph = np.abs(np.sin(np.pi * 30 * (qs.UV[..., 0]))); qs.P = qs.P + outward(qs) * (0.0032 * ph ** 0.7)[..., None]; pc.cloth(qs)
    n = outward(qs); I = qs.P - n * 0.0035; pc.cloth(Cloth("quilt_in", I[:8], qs.UV[:8], "skirts", qs.W[:8]), flip=True)
    p = np.concatenate([qs.P[::-1, 0], qs.P[0, 1:-1], qs.P[:, -1]]); o = np.concatenate([n[::-1, 0], n[0, 1:-1], n[:, -1]]); W = np.concatenate([qs.W[::-1, 0], qs.W[0, 1:-1], qs.W[:, -1]]); pc.ribbon(p, o, W, 0.0155, 0.0085, "strap", "linen", flat=True, tag="border", scale=0.5)
    p, n, W = edge_of(qs, "top")[:3]; pc.ribbon(p, n, W, 0.018, 0.006, "strap", "bluecloth", flat=True, tag="edge")


# ================================================================ waist
def surf(pcs, lift=0.0):
    """radius of the outside of the pieces at (theta, z), never inside the skirt surface"""
    def f(th, z):
        th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); r0 = np.where(z > 1.02, hipR(th, np.minimum(z, 1.25)), skirtR(th, np.minimum(z, 1.25))); P = pol(th, z, r0); h = np.nan_to_num(height(P, radial(th), pcs, 0.10, 0.02), nan=0.0); return r0 + np.maximum(h, 0) + lift
    return f


def box_pouch(pc, p, o, w, width=0.100, high=0.130, deep=0.044):
    """stiff square belt pouch, p = the top middle of its back: rounded box, lid folded over the front with a sewn edge"""
    o = unit(np.array([o[0], o[1], 0.0])); s = np.cross(UP, o); a = np.arange(40) / 40 * 2 * np.pi; sq = lambda x: np.sign(x) * np.abs(x) ** 0.42; t = np.array([0, 0.0, 0.02, 0.06, 0.3, 0.6, 0.94, 0.98, 1.0, 1.0]); g = np.array([0.02, 0.90, 0.97, 1, 1, 1, 1, 0.97, 0.90, 0.02])
    P = p + s * (g[:, None] * sq(np.cos(a)) * width / 2)[..., None] + o * (deep / 2 + g[:, None] * sq(np.sin(a)) * deep / 2)[..., None] + UP * ((t - 1) * high)[:, None, None]; add_rings(pc, P, "rleather", w, "pouch")
    k = np.linspace(0, 1, 18); y = np.interp(k, [0, 0.05, 0.30, 0.36, 1], [0.0, 0.0, deep, deep + 0.0035, deep + 0.0045]); z = np.interp(k, [0, 0.05, 0.30, 0.36, 1], [-0.012, 0.004, 0.004, -0.004, -high * 0.66]); x = np.linspace(-1, 1, 15); Q = p + s * (x[None] * width * 0.52)[..., None] + o * gaussian_filter1d(y, 0.6, mode="nearest")[:, None, None] + UP * (gaussian_filter1d(z, 0.6, mode="nearest")[:, None] + (0.010 * np.abs(x[None]) ** 3) * sstep(0.7, 1, k)[:, None])[..., None]
    c = Cloth("flap", Q, np.dstack([np.broadcast_to(x * width, (18, 15)), np.broadcast_to(k[:, None] * high * 2, (18, 15))]), "rleather", np.broadcast_to(w, (18, 15, NB)).copy()); n = c.normals(); c.N = n if (n[-3] @ o).mean() > 0 else -n; plate(pc, c, 0.003, None); e = np.concatenate([Q[4:, 0], Q[-1, 1:-1], Q[4:, -1][::-1]]); m = np.concatenate([c.N[4:, 0], c.N[-1, 1:-1], c.N[4:, -1][::-1]]); pc.ribbon(e + m * 0.0006, m, w, 0.0055, 0.0035, "strap", "rleather", tag="flap")


def waist():
    pc = Piece("f_waist_plate_tier_3"); lower = [DONE.get("legs"), DONE.get("chest")]; tl = [0, 0.09, 0.21, 0.35, 0.5, 0.65, 0.79, 0.91, 1]
    # ---- hoops
    for a, b in ((-90, 90), (90, 270)):
        c = torso_grid("fauld", hipR, lambda t: 0 * t + 1.036, lambda t: 0 * t + 1.170, lambda t, z: 0.0115 + 0.19 * np.clip(1.150 - z, 0, 1), "steel", a, b, nv=28, nu=120); clear(c, lower, 0.0035, 3.0); vz = lambda z: (z - 1.036) / 0.134
        for i, z in enumerate((1.050, 1.085, 1.120)):
            dragon(pc, c, (lambda q, z=z, i=i: vz(z + (0.012 if a < 0 and i == 0 else 0.004) * (1 - abs(2 * q - 1)) ** 1.5)), vz(z + 0.050) if i < 2 else 1.0, tl, HIPS, depth=0.006, point=[0.0, 0.006, 0.007, 0.008, 0.010, 0.008, 0.007, 0.006, 0.0], lift=0.0012 * i, step=0.0065, crease=0.0028, tip=0.002, m=5, side=False, studs=True, name="fauld")
    # ---- tassets: one leg each
    for s in (1, -1):
        zt, zb = 1.062, 0.775; c = skirt_grid("tasset", lambda v: s * (20 - 1.5 * (1 - v)), lambda v: s * (98 + 7 * (1 - v)), zb, zt, 0.012, "steel", s, nv=44, nu=60); D = radial(c.P[..., 0] * 0 + angle_of(c.P)); h = height(c.P, D, [DONE.get("legs"), pc], 0.09, 0.02); e = np.maximum(np.nan_to_num(h, nan=-1.0) + 0.0055, 0); e = np.maximum(gaussian_filter(e, 3.0, mode="nearest"), e)
        r = e[::-1]; e = np.maximum(r, 0.85 * np.maximum.accumulate(r, 0))[::-1]; c.P = c.P + D * gaussian_filter(e, 1.5, mode="nearest")[..., None]; vz = lambda z: (z - zb) / (zt - zb); zs = [0.790, 0.838, 0.884, 0.928, 0.970, 1.010]
        for i, z in enumerate(zs):
            w = c.W[int(np.clip(vz(z + 0.02), 0, 1) * (c.P.shape[0] - 1))].mean(0); up = zs[i + 1] + 0.016 if i + 1 < len(zs) else 1.058
            dragon(pc, c, vz(z), vz(up), [0, 0.24, 0.5, 0.76, 1], w, depth=0.010 if i else 0.013, point=[0.003, 0.010, 0.012, 0.010, 0.005] if i else [0.006, 0.014, 0.018, 0.014, 0.008], lift=0.0004 * i, step=0.0068, crease=0.0035, tip=0.0050, m=6, studs=i in (1, 3, 5), name="tasset")
        for t, z0, z1 in ((s * 31, 1.082, 0.985), (s * 74, 1.078, 0.985)):
            z = np.linspace(z0, z1, 18); th = 0 * z + t; W = c.W[-1].mean(0) * 0.5 + HIPS * 0.5; lstrap(pc, pol(th, z, surf([pc])(th, z)), radial(th), W, 0.019, 0.0042, [pc], at=[0.45], rivet=[0.08], tip=True, n=18, sm=2.0, bsize=1.15)
    # ---- belt, its long hanging end
    at = belt(pc, 1.172, 0.040, 0.0055, 0.0, R=surf([pc] + lower, 0.0022), mat="rleather", buckle_th=-5.0, buckle_size=1.12, holes=0, clear=0.014)
    for i in range(3):
        q, n, w = at(-24 - 9 * i); pc.torus(q, n, 0.0032, 0.0010, w, seg=8, ring=4, tag="eyelet")
    sf = surf([pc] + lower); z = np.linspace(1.199, 0.868, 40); th = 0 * z + 11.0; r = sf(th, z) + 0.004; r = np.maximum.accumulate(gaussian_filter1d(np.maximum(gaussian_filter1d(r, 2.0, mode="nearest"), r), 1.0, mode="nearest")); W = hipW(th, np.maximum(z, 0.86)); k = sstep(1.10, 0.92, z)[:, None]; W = W * (1 - k) + skirtW(th, z, 1) * k
    lstrap(pc, pol(th, z, r), radial(th), W, 0.033, 0.0045, [], holes=[0.40, 0.55, 0.70, 0.84], rivet=[0.95], tip=True, n=40)
    k = np.linspace(0, 1, 14); th = 6 + 20 * k; z = 1.172 - 0.020 * k ** 1.3; lstrap(pc, pol(th, z, sf(th, z)), radial(th), hipW(th, z), 0.032, 0.0045, [pc], holes=[0.45, 0.70], tip=True, n=14, sm=2.0)
    # ---- rings on loops, chains from front ring to back ring
    sf = surf([pc] + lower)
    for s in (1, -1):
        ends = []
        for t in (36, 146):
            t *= s; z = np.linspace(1.195, 1.124, 12); th = 0 * z + t; lstrap(pc, pol(th, z, 0 * z + sf(th, z).max()), radial(th), HIPS, 0.021, 0.004, [], n=12); r = 0.0185; p = pol(np.array([float(t)]), np.array([1.111]), sf(np.array([float(t)]), np.array([1.100])) + 0.0065)[0]; o = radial(np.array([float(t)]))[0]; pc.torus(p, o, r, 0.0031, HIPS, seg=20, ring=6, tag="ring"); ends.append((p + DOWN * r + o * 0.002, o, HIPS))
        hung_chain(pc, ends[0], ends[1], 0.105, 0.0088, 0.0024, clear=0.008, surface=surf([pc] + lower), n=60)
    # ---- pouch on her right hip
    th = -88.0; q, o, w = at(th); r = float(surf([pc] + lower)(np.array([th]), np.array([1.05]))[0]); p = pol(np.array([th]), np.array([1.112]), np.array([r + 0.002]))[0]; box_pouch(pc, p, o, HIPS)
    side = np.cross(UP, unit(o * [1, 1, 0]))
    for x in (-0.028, 0.028):
        P = np.array([q + side * x + UP * 0.022 + o * 0.002, q + side * x + o * 0.004, q + side * x + DOWN * 0.030 + o * 0.004, p + side * x + o * 0.006 + DOWN * 0.004]); lstrap(pc, P, o, HIPS, 0.015, 0.004, [], n=12)
    zz = np.linspace(1.105, 1.012, 14); rr = r + 0.002 + 0.044 + 0.007; P = pol(0 * zz + th, zz, 0 * zz + rr); lstrap(pc, P[2:], radial(0 * zz[2:] + th), HIPS, 0.016, 0.0035, [pc], tip=True, n=12, at=[0.62], far=0.03, sm=1.5)
    return pc


# ================================================================ hands
def hand_top(s, x0, x1, y0, y1, nv, nu, lift):
    """sheet over the back of the hand: rows from x0 to x1, columns from the index side to the little finger's; y0, y1 functions of x"""
    X = np.linspace(x0, x1, nv); P = np.zeros((nv, nu, 3))
    for i, x in enumerate(X):
        for j, y in enumerate(np.linspace(y0(x), y1(x), nu)):
            h = body.bvh.ray_cast(Vector((s * x, y, 1.60)), Vector(DOWN), 0.2)[0]; P[i, j] = (s * x, y, 1.50 if h is None else h.z)
    P[..., 2] = gaussian_filter(P[..., 2], (2, 1.0), mode="nearest") + lift; return Cloth("hand", P, None, "steel", np.broadcast_to(B1(s, "Hand"), (nv, nu, NB)).copy())


def hands(s):
    pc = Piece(f"f_hands_plate_tier_3.{'L' if s > 0 else 'R'}"); fa, hd = B1(s, "ForeArm"), B1(s, "Hand")
    V, N, F, W = skin_layer(pc, "gloveleather", lambda V: V[:, 0] * s > 0.62, [((0.645 * s, 0, 0), (-s, 0, 0))], lift=0.0028, smooth=2, tag="glove")
    c = limb_grid("cuff", "arm", s, 0.548, 0.702, lambda v, p: 0.0165 - 0.0085 * v, "gloveleather", nv=22, nu=64); c.W = np.broadcast_to(fa, c.W.shape).copy(); plate(pc, c, 0.003, "strap", 0.006); vx = lambda x: (x - 0.548) / 0.154; d = lambda a: a / 360
    for i, x in enumerate((0.690, 0.662, 0.632, 0.601, 0.566)[::-1]):                                                 # free edge toward the elbow, a claw on the middle ridge
        i = 4 - i; dragon(pc, c, vx(x), min(vx(x + 0.046), 1.0), [0, 0.28, 0.5, 0.72, 1], fa, depth=0.004, point=[0.0, 0.004, 0.020, 0.004, 0.0], left=d(-68), right=d(68), lift=0.0022 * (0 if i % 2 else 1), step=0.007, crease=0.0035, tip=[0.013, 0.015, 0.016, 0.018, 0.020][i], m=5, studs=False, name="claw")
        for a in (-60, 60):
            fv, fu = np.array([min(vx(x + 0.012), 0.99) * (c.P.shape[0] - 1)]), np.array([d(a) * c.P.shape[1]]); n = unit(c.at(fv, fu, outward(c)))[0]; stud(pc, c.at(fv, fu)[0] + n * 0.0095, n, fa, 0.0036)
    for x in (0.596, 0.650):
        k = np.linspace(0, 1, 26); ph = d(78 + 204 * k) * c.P.shape[1]; fv = np.full(26, vx(x) * (c.P.shape[0] - 1)); lstrap(pc, c.at(fv, ph), unit(c.at(fv, ph, outward(c))), fa, 0.016, 0.0038, [], at=[0.20], n=26)
    y0, y1 = lambda x: np.interp(x, [0.70, 0.76, 0.825], [-0.086, -0.100, -0.104]), lambda x: np.interp(x, [0.70, 0.76, 0.825], [-0.030, -0.026, -0.026])
    h = hand_top(s, 0.704, 0.826, y0, y1, 26, 25, 0.0045)
    for x in (0.796, 0.768, 0.740, 0.712):                         # free edge toward the wrist, like the claws of the forearm
        dragon(pc, h, (x - 0.704) / 0.122, min((x + 0.036 - 0.704) / 0.122, 1.0), [0, 0.5, 1], hd, depth=0.002, point=[0.0, 0.009, 0.0], lift=0.0, step=0.0050, crease=0.003, tip=0.0065, m=6, thick=0.0024, name="hand plate")
    nm = SIDE[s] + "Hand"; J = {f: [body_joint(nm + f + str(i)) for i in (1, 2, 3)] for f in ("Thumb", "Index", "Middle", "Ring", "Pinky")}
    for f, (a, b, e) in J.items():
        segs = [(a, b), (b, e), (e, e + (e - b) * 0.85)]
        for i, (p, q) in enumerate(segs):
            w = bone(**{nm + f + str(i + 1): 1.0}); al = unit(q - p); u = np.array([0, 0, 1.0]) if f != "Thumb" else np.array([0, -0.75, 0.66]); u = unit(u - (u @ al) * al); sd = np.cross(al, u); L = np.linalg.norm(q - p); g = np.radians(np.linspace(-62, 62, 9)); t = np.linspace(0.02 if i else 0.05, 0.93, 6); P = np.zeros((6, 9, 3)); r = np.full((6, 9), np.nan)
            for ii, tt in enumerate(t):
                for jj, gg in enumerate(g):
                    k = u * np.cos(gg) + sd * np.sin(gg); o = p + al * L * tt; x = body.bvh.ray_cast(Vector(o), Vector(k), 0.022)[0]; r[ii, jj] = np.nan if x is None else (np.array(x) - o) @ k; P[ii, jj] = o
            if not np.isfinite(r).any():
                continue
            r = np.clip(np.where(np.isfinite(r), r, np.nanmedian(r)), 0.004, np.nanmedian(r) * 1.15); r = gaussian_filter(r, 1.0, mode="nearest") + 0.0052; K = u[None] * np.cos(g)[:, None] + sd[None] * np.sin(g)[:, None]; P = P + K[None] * (r + 0.0016 * (1 - np.linspace(0, 1, 6))[:, None])[..., None]
            o = Cloth("finger", P, np.dstack([np.broadcast_to(g * 0.02, r.shape), np.broadcast_to(t[:, None] * L * 2, r.shape)]) + CELLS.random(2), "steel", np.broadcast_to(w, (6, 9, NB)).copy()); o.N = np.broadcast_to(K[None], P.shape).copy(); plate(pc, o, 0.0018, None)
    return pc


# ================================================================ feet
def feet(s):
    pc = Piece(f"f_feet_plate_tier_3.{'L' if s > 0 else 'R'}"); w = B1(s, "Leg"); d = lambda a: a / 360
    boot(pc, s, 0.17, "gloveleather", "dark")
    for i in range(len(pc.v)):                                     # the shared sole lets the skin through: a little lower
        pc.v[i][:, 2] = np.where(pc.v[i][:, 2] < 0.012, pc.v[i][:, 2] - 0.005, pc.v[i][:, 2])
    sabaton(pc, s, n=5, lift=0.011, ridge=0.0085, toe=0.40)
    Z0, Z1 = 0.088, 0.505; c = limb_grid("greave", "leg", s, Z0, Z1, 0.0135, "steel", nv=60, nu=96)
    v = np.linspace(0, 1, c.P.shape[0])[:, None]; c.P = c.P + outward(c) * (0.010 * sstep(0.20, 0.0, v))[..., None]; clear(c, [DONE.get("legs_cloth"), pc], 0.003, 2.0); vz = lambda z: (z - Z0) / (Z1 - Z0)
    fr = [0, 0.18, 0.34, 0.5, 0.66, 0.82, 1]; pt = [0.0, 0.004, 0.004, 0.022, 0.004, 0.004, 0.0]
    for a, b, zs, hi in ((86, 274, (None, 0.170, 0.230, 0.290, 0.350, 0.412), 0.470), (-94, 94, (None, 0.172, 0.236, 0.300, 0.364, 0.428), 0.498)):
        f = a < 0
        for i, z in enumerate(zs):
            top = vz(zs[i + 1] + 0.030) if i + 1 < len(zs) else (lambda q: vz(hi - (0.0 if f else 0.0) + (0.0 if f else -0.004 * abs(2 * q - 1))))
            lo = vz(z) if z else (lambda q, f=f: vz((0.100 + 0.030 * (1 - abs(2 * q - 1)) ** 1.0) if f else (0.092 + 0.018 * (1 - abs(2 * q - 1)))))
            dragon(pc, c, lo, top, fr, w, depth=0.009 if z else 0.0, point=pt if z else 0.0, left=d(a), right=d(b), lift=(0.0025 if f else 0.0) + 0.0004 * i, step=0.0058 if z else 0.003, crease=0.0030 + (0.0015 if f else 0), tip=0.0018, m=6, side=True, rise=0.0 if z else 0.007, name="greave")
        u = np.linspace(d(a), d(b), 40) * c.P.shape[1]; fv = np.full(40, vz(hi) * (c.P.shape[0] - 1)); P = c.at(fv, u); N = unit(c.at(fv, u, outward(c))); pc.ribbon(P + N * 0.002, N, w, 0.008, 0.008, "plain", seg=7, tag="border")
    for z, a0, a1 in ((0.395, 64, 296), (0.186, 58, 302)):
        k = np.linspace(0, 1, 36); ph = d(a0 + (a1 - a0) * k) * c.P.shape[1]; fv = np.full(36, vz(z) * (c.P.shape[0] - 1)); lstrap(pc, c.at(fv, ph), unit(c.at(fv, ph, outward(c))), w, 0.021, 0.0042, [pc], at=[0.13], rivet=[0.03, 0.97], n=36, sm=2.0, far=0.04)
    return pc


# ================================================================ head
_f = (body.V[:, 2] > 1.70) & (body.V[:, 2] < 1.88) & (np.abs(body.V[:, 0]) < 0.12); HSKIN = body.W[_f].mean(0); HSKIN = HSKIN / HSKIN.sum()      # a close helmet goes exactly with the skin of the head, which is not all Head


def recase(pc, old, zmap, k=0.57, lift=0.004, side=0.0925, top=0.006, pinch=0.016, chin=0.022, gap=0.0055):
    """draw the finished helmet in to the skull, all its layers together: what stood off the old smooth shell (old, a tree) by h stands off a new, closer one by k h, so spikes and visor keep
    their shape. Places are told by angle, by height below ZC and by the slope round a centre above it. gap: from the skin to the new shell (ears); chin: how far the chin is drawn back"""
    ZC = 1.800; nt = 120; low = 44; T = np.radians(np.arange(nt) * 3.0); s = np.arange(low + 31)
    def ray(b):
        G = np.full((len(s), nt), np.nan)
        for i in s:
            z, e = (ZC - (low - i) * 0.005, 0.0) if i < low else (ZC, np.radians((i - low) * 2.95))
            for j, t in enumerate(T):
                d = np.array([np.sin(t) * np.cos(e), -np.cos(t) * np.cos(e), np.sin(e)]); o = np.array([0, HEAD_Y, z]); h = b.ray_cast(Vector(o + d * 0.3), Vector(-d), 0.3)[0]; G[i, j] = np.nan if h is None else np.linalg.norm(np.array(h) - o)
        for j in range(nt):
            ok = np.isfinite(G[:, j]); G[:, j] = np.interp(s, s[ok], G[ok, j])
        return G
    keep = HAX["side"]; HAX["side"] = side; q = Piece("tmp"); q.cloth(helm_grid("closer", 1.60, lift, top=top, pinch=pinch, nv=70, nu=120)); HAX["side"] = keep; md = ("nearest", "wrap"); r0, r1, rs = ray(old), ray(bvh(q)), ray(body.headm); z = np.where(s < low, ZC - (low - s) * 0.005, 9)[:, None]
    r1 = r1 - chin * sstep(1.735, 1.625, np.minimum(z, 1.8)) * np.clip(np.cos(T), 0, 1)[None] ** 1.5; e = np.where(z > 1.655, np.maximum(rs + gap - r1, 0), 0); e = np.maximum(maximum_filter(e, 3, mode=md), gaussian_filter(e, 3.0, mode=md) * 1.8); r1 = gaussian_filter(r1 + gaussian_filter(e, 1.2, mode=md), 0.8, mode=md)
    def take(G, a, i):
        return map_coordinates(np.hstack([G, G[:, :1]]), [i, a], order=1, mode="nearest")
    for n, V in enumerate(pc.v):
        a = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - HEAD_Y))) % 360 / 3; h = np.hypot(V[:, 0], V[:, 1] - HEAD_Y); up = V[:, 2] > ZC; el = np.where(up, np.arctan2(V[:, 2] - ZC, h), 0); r = np.where(up, np.hypot(h, V[:, 2] - ZC), h); zn = np.where(up, V[:, 2], np.interp(V[:, 2], *zmap)); ix = lambda zz: np.where(up, low + np.degrees(el) / 2.95, low - (ZC - zz) / 0.005)
        R = take(r1, a, ix(zn)) + (r - take(r0, a, ix(V[:, 2]))) * k; u = R * np.cos(el); pc.v[n] = np.column_stack([V[:, 0] / np.maximum(h, 1e-6) * u, HEAD_Y + (V[:, 1] - HEAD_Y) / np.maximum(h, 1e-6) * u, np.where(up, ZC + R * np.sin(el), zn)])
    pc.w = [np.broadcast_to(HSKIN, x.shape).copy() for x in pc.w]; V = np.vstack(pc.v); d = B.signed(body.bvh, V, 0.03)[0]; i = int(np.argmin(np.where(V[:, 2] > 1.655, d, 1))); log("recase: least gap to the skin %.1f mm at %s" % (1000 * d[i], V[i].round(3)))


def face_liner(pc, mat, w, z0=1.665, z1=1.83, half=80, off=0.0035):
    """dark sheet close before the face, so that no skin shows through the slit"""
    zz, th = np.linspace(z0, z1, 30), np.linspace(-half, half, 45); T, Z = np.meshgrid(th, zz); R = gaussian_filter(headR(T, Z), 1.2, mode="nearest"); a = np.radians(T); P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1)
    for _ in range(3):
        d, n, _x = B.signed(body.bvh, P.reshape(-1, 3), 0.03); e = np.maximum(off - d, 0).reshape(T.shape); P[..., 0] += np.sin(a) * e; P[..., 1] -= np.cos(a) * e
    pc.cloth(Cloth("liner", P, np.dstack([T / 360 * 0.6, Z]) * tile(mat), mat, np.broadcast_to(w, T.shape + (NB,)).copy()))


def head():
    pc = Piece("f_head_plate_tier_3"); HAX["side"] = 0.0965; ctr = np.array([0, HEAD_Y, 1.765]); U = lambda t: 0.5 + t / 360
    base = dome(pc, helm_grid("skull", per([0, 58, 76, 100, 180], [1.785, 1.800, 1.690, 1.668, 1.668]), 0.0125, top=0.012, pinch=0.012), 0.0035, None); skull = Piece("tmp"); q = helm_grid("s", 1.60, 0.0125, top=0.012, pinch=0.012); skull.cloth(q)
    Z = lambda z: gz.v(0, z)
    # ---- neck guard and the strap above it
    gz = helm_grid("guard", 1.645, 0.0150, top=0.014, pinch=0.010, nv=60, nu=120); fplate(pc, gz, lambda q: Z(1.648 + 0.014 * abs(2 * q - 1) ** 2), Z(1.722), U(82), U(278), lambda q, t: 0.001 + 0.024 * (1 - t) ** 1.8 + 0.0015 * np.abs(np.cos(np.pi * 6 * q)) ** 6, HD, nv=13, nu=49, name="guard")
    # ---- back of overlapping lames
    fr = [0, 0.13, 0.28, 0.5, 0.72, 0.87, 1]
    for z, zh, l in ((1.738, 1.800, 0.000), (1.788, 1.850, 0.0012), (1.838, 1.892, 0.0024)):
        dragon(pc, gz, Z(z), Z(zh), fr, HD, depth=[0.007, 0.010, 0.014, 0.014, 0.010, 0.007], point=[0.0, 0.007, 0.008, 0.013, 0.008, 0.007, 0.0], left=U(84), right=U(276), lift=0.0015 + l, step=0.0060, crease=0.0032, tip=0.0035, m=7, side=False, name="back lame")
    dragon(pc, gz, Z(1.880), 0.995, fr, HD, depth=0.010, point=[0.0, 0.006, 0.007, 0.012, 0.007, 0.006, 0.0], left=U(84), right=U(276), lift=0.0050, step=0.0055, crease=0.0030, tip=0.003, m=7, side=False, name="back lame")
    # ---- small plates with thorns down both sides
    for s in (1, -1):
        for i, z in enumerate((1.664, 1.700, 1.736, 1.772)):
            a, b = (47 + 7 * i, 112), (112, 47 + 7 * i); L, R = (U(s * a[0]), U(s * a[1])) if s > 0 else (U(s * a[1]), U(s * a[0])); pp = [0.012, 0.005, 0.009, 0.002] if s > 0 else [0.002, 0.009, 0.005, 0.012]
            dragon(pc, gz, Z(z), Z(z + 0.052), [0, 0.35, 0.68, 1], HD, depth=0.006, point=pp, left=L, right=R, lift=0.0075 + 0.0008 * i, step=0.0065, crease=0.0030, tip=0.0125, m=5, side=True, name="cheek")
    # ---- visor
    gv = helm_grid("visor", 1.600, 0.0165, prow=0.034, top=0.014, pinch=0.024, nv=70, nu=140); vz = lambda z: gv.v(0, z); slit = lambda q: 1.760 + 0.029 * abs(2 * q - 1) ** 0.9; h = lambda t: 50 + 23 * t ** 0.7
    chin = lambda q: vz(1.610 + 0.062 * abs(2 * q - 1) ** 0.95)
    vis = fplate(pc, gv, chin, lambda q: vz(slit(q) - 0.0055 + 0.004 * np.exp(-((abs(2 * q - 1) - 0.30) / 0.10) ** 2)), lambda t: U(-h(t)), lambda t: U(h(t)), lambda q, t: 0.0045 * np.exp(-((q - 0.5) / 0.018) ** 2) + 0.0035 * np.exp(-((np.abs(q - 0.5) - 0.33) / 0.022) ** 2) * sstep(0, 0.3, t) - 0.006 * (1 - t) ** 3, HD, nv=25, nu=61, thick=0.004, rim=0.0065, name="visor")
    a, b = vis.P.shape[:2]
    for s in (1, -1):                                              # slanted breaths, two rows of three
        for i, t0 in enumerate((0.30, 0.56)):
            for j in range(3):
                q0 = 0.5 + s * (0.095 + 0.068 * j); t = np.linspace(0, 0.20 - 0.01 * j, 7); fv = (t0 + 0.035 * j + t) * (a - 1); fu = (q0 + s * 0.020 * (t / 0.2 - 0.5)) * (b - 1); P = vis.at(fv, fu); N = unit(vis.at(fv, fu, vis.N)); pc.ribbon(P + N * 0.0002, N, HD, 0.0075, 0.0022, "strap", "dark", flat=True, taper=[0.5, 1, 1, 1, 0.5], tag="breath")
                sd = np.cross(N, unit(np.gradient(P, axis=0))) * 0.0050; ring_ = np.vstack([P + sd, (P - sd)[::-1]]); pc.ribbon(ring_ + np.vstack([N, N[::-1]]) * 0.0006, np.vstack([N, N[::-1]]), HD, 0.0020, 0.0028, "plain", seg=5, closed=True, tag="breath")
    # ---- the crown: a spiked shell from the brow to an arch over the head, its ribs spreading from the brow
    nv, nu = 34, 81; Q = np.linspace(0, 1, nu); tB = np.radians((2 * Q - 1) * 74); zB = 1.7715 + 0.029 * np.abs(2 * Q - 1) ** 0.9; Bp = np.stack([0.11 * np.sin(tB), HEAD_Y - 0.13 * np.cos(tB), zB], -1); f = np.radians((2 * Q - 1) * 76); Tp = np.stack([0.125 * np.sin(f), HEAD_Y - 0.030 + 0.018 * np.cos(f), 1.775 + 0.155 * np.cos(f)], -1); P = np.zeros((nv, nu, 3)); sb = bvh(skull)
    for i, t in enumerate(np.linspace(0, 1, nv)):
        X = Bp * (1 - t) + Tp * t; dr = unit(X - ctr)
        for j in range(nu):
            o = ctr.copy(); o[2] = np.interp(X[j, 2], [1.76, 1.80], [X[j, 2], 1.800]) if t < 0.3 else ctr[2]; dd = unit(X[j] - ctr); r = sb.ray_cast(Vector(ctr + dd * 0.4), Vector(-dd), 0.4)[0]; P[i, j] = np.array(r) if r is not None else ctr + dd * 0.12
    P = smooth_grid(P, 6); c = Cloth("crown", P, None, "steel", np.broadcast_to(HD, (nv, nu, NB)).copy()); n = outward(c); y = np.linspace(0, 1, nv)[:, None]; c.P = c.P + n * (0.0055 + 0.012 * np.exp(-((Q[None] - 0.5) / 0.055) ** 2) * (1 - 0.4 * y) + 0.004 * (1 - np.abs(2 * Q[None] - 1)))[..., None]
    fr = [0, 0.15, 0.32, 0.5, 0.68, 0.85, 1]
    for i, (v, vl) in enumerate(((0.90, 0.40), (0.62, 0.22), (0.44, 0.10), (0.26, 0.0))):
        top = i == 0; dragon(pc, c, v, vl, fr, HD, depth=0.017 if top else 0.012, point=[0.012, 0.020, 0.024, 0.044, 0.024, 0.020, 0.012] if top else [0.002, 0.004, 0.005, 0.010, 0.005, 0.004, 0.002], lift=0.0014 * i, step=0.012 if top else 0.0035, crease=0.0040, tip=0.020 if top else 0.0015, thick=0.0035, m=8, side=True, name="crown")
    p, N = c.P[0] + n[0] * 0.0075, n[0]; pc.ribbon(p, N, HD, 0.0075, 0.0075, "plain", seg=8, tag="brow")
    # ---- strap and buckle behind
    k = np.linspace(0, 1, 26); th = 146 + 68 * k; P = np.array([gz.at(np.array([gz.v(t, 1.706) * (gz.P.shape[0] - 1)]), np.array([(0.5 + t / 360) * gz.P.shape[1]]))[0] for t in th]); lstrap(pc, P, radial(th), HD, 0.020, 0.004, [pc], at=[0.5], rivet=[0.06, 0.94], n=26, sm=2.0, far=0.03, bsize=1.2)
    # ---- round 2: the whole helmet closer to the skull; then what lies on the skin
    recase(pc, sb, ([1.600, 1.648, 1.700, 1.770, 1.800], [1.625, 1.657, 1.703, 1.771, 1.800])); face_liner(pc, "dark", HSKIN, z1=1.822, half=76)
    skin_layer(pc, "dark", lambda V: (V[:, 2] > 1.61) & (V[:, 2] < 1.75) & (np.abs(V[:, 0]) < 0.075), [((0, 0, 1.628), (0, 0, -1)), ((0, 0, 1.735), (0, 0, 1))], lift=0.0032, smooth=5, tag="lining")      # nothing bare between chin and collar when the head turns
    return pc


run("plate_tier_3", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["steel", "dragon", "mail", "quilt", "bluecloth", "skirts", "linen", "rleather", "gloveleather", "dark", "trim"])
