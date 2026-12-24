"""Builders for fitted clothes, leather and hoods, for either body. Use:  from shapes import *   (brings kit in).

  skin_layer    cloth that follows the skin: shirt, trousers, gloves; `extra` makes it loose; keeps the skin's weights, so it cannot clip
  torso_grid    shell round the chest or waist: vest, cuirass, belt         limb_grid   tube round an arm or a leg: bracer, cuff
  panel_on      a shaped patch lying on one of those grids                  plate       gives a grid thickness, a rim and edging
  shoulder_band / shoulder_cap   over, and out beyond, the shoulder         boot        closed boot with sole, toes bridged
  form          closed surface over any body region, its hollows bridged    hood        hood round the head
  strap, band, buckle, rivets, seam_line, pouch, fringe   fittings
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import openvdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import binary_dilation, distance_transform_edt

from kit import *

# metres one seamless texture tile covers
TILE = {"leather": 0.5, "leather2": 0.5, "metal": 0.5, "linen": 0.25, "gauze": 0.35, "velvet": 0.4, "cloth_main": 0.25,
        "brocade": 0.16, "pattern": 0.25, "stripe": 0.24,
        "steel": 0.5, "mail": 0.16, "straw": 0.12, "fur": 0.12, "scale": 0.24, "hide": 0.5, "wood": 0.30, "wool": 0.25, "wool2": 0.25, "bone": 0.12, "glass": 0.25, "paper": 0.25}


def tile(mat):
    return 1.0 / TILE.get(mat, 0.5)


# ---------------------------------------------------------------- free meshes
def add_boxed(pc, V, F, mat, W, tag=""):
    """add a free mesh with box-projected UVs in real size, for the seamless tiles"""
    V = np.asarray(V, float); W = np.asarray(W, float); key = {}; nv, uv, nw, nf = [], [], [], []
    for f in F:
        q = V[list(f)]; n = np.abs(np.cross(q[1] - q[0], q[2] - q[0])); ax = int(np.argmax(n * [1, 1, 0.8])); g = []
        for i in f:
            k = (int(i), ax)
            if k not in key:
                p = V[i]; key[k] = len(nv); nv.append(p); nw.append(W[i]); uv.append(((p[1], p[2]), (p[0], p[2]), (p[0], p[1]))[ax])
            g.append(key[k])
        nf.append(g)
    pc.add(np.array(nv), nf, np.array(uv) * tile(mat), mat, np.array(nw), tag=tag)


def add_round(pc, V, F, mat, W, uv, period, tag=""):
    """add a free mesh with UVs wrapped round a limb or the torso: uv(V) -> n x 2 in metres, u repeating after `period` metres. No patches
    where the side changes, so use it for woven cloth"""
    V = np.asarray(V, float); W = np.asarray(W, float); U = uv(V); period = np.broadcast_to(period, len(V)); rep = max(1, round(float(np.mean(period)) * tile(mat))) / tile(mat); key = {}; nv, nu, nw, nf = [], [], [], []
    for f in F:
        u = U[list(f), 0] / period[list(f)]; far = u.max() - u.min() > 0.5; g = []
        for i, x in zip(f, u):
            k = (int(i), bool(far and x < 0.5))
            if k not in key:
                key[k] = len(nv); nv.append(V[i]); nw.append(W[i]); nu.append(((x + k[1]) * rep, U[i, 1]))
            g.append(key[k])
        nf.append(g)
    pc.add(np.array(nv), nf, np.array(nu) * tile(mat), mat, np.array(nw), tag=tag)


def leg_uv(V):
    """round each leg, the seam on the inside"""
    s = np.where(V[:, 0] >= 0, 1, -1); a = np.arctan2(V[:, 1], (np.abs(V[:, 0]) - 0.125) * -1); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.55 * 1.0, V[:, 2] + 0 * s])


def torso_uv(V):
    """round the trunk, the seam at the back"""
    a = np.arctan2(V[:, 0], -(V[:, 1] - cy(V[:, 2]))); return np.column_stack([(a / (2 * np.pi) + 0.5) * 1.0, V[:, 2] - 0.35 * np.maximum(np.abs(V[:, 0]) - 0.16, 0)])


def _bm(V, F):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in F:
        try:
            bm.faces.new([vs[int(i)] for i in f])
        except ValueError:
            pass
    return bm


def _out(bm):
    bm.normal_update(); bm.verts.index_update()
    return np.array([v.co for v in bm.verts]), np.array([v.normal for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]


def _cut(bm, cuts):
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)


def _smooth(bm, n, rim=False):
    for _ in range(n):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if rim or not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)


def loops(F):
    """boundary loops of a mesh as lists of vertex indices, longest first"""
    cnt = {}
    for f in F:
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            k = (min(a, b), max(a, b)); cnt[k] = cnt.get(k, 0) + 1
    adj = {}
    for (a, b), c in cnt.items():
        if c == 1:
            adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, out = set(), []
    for s in adj:
        if s in seen:
            continue
        L = [s]; seen.add(s); p = s
        while True:
            q = [x for x in adj[p] if x not in seen]
            if not q:
                break
            p = q[0]; seen.add(p); L.append(p)
        out.append(L)
    return sorted(out, key=len, reverse=True)


def skin_layer(pc, mat, keep, cuts=(), lift=0.005, smooth=4, extra=None, wedge=None, fine=False, uv=None, period=0.55, under=True, tag="skin_layer", smooth_where=None):
    """The skin lifted. keep(V) -> bool: a rough region of body vertices; cuts = [(point, outward normal)] trim it cleanly;
    extra(V, N) -> more lift per vertex; wedge = (z of the tip, z top, half width at the top) cuts a neck slit in the front; mat: a sheet
    name, or a pair (right half, left half). fine = double the mesh. uv = leg_uv (period 0.55) or torso_uv (period 1.0) for woven cloth.
    under = outer clothes with on_layers set keep clear of it. smooth_where(V) -> 0..1: how much of the smoothing to keep where. Returns V, N, F, W."""
    m = keep(body.V); T = body.T[m[body.T].any(1)]; used = np.unique(T); ix = np.full(len(body.V), -1); ix[used] = np.arange(len(used))
    bm = _bm(body.V[used], ix[T]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); _cut(bm, cuts)
    if isinstance(mat, tuple):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0))
    if wedge:
        z0, z1, hw = wedge
        for s in (1, -1):
            g = [f for f in bm.faces if f.calc_center_median().y < cy(f.calc_center_median().z) - 0.03 and abs(f.calc_center_median().x) < 0.12]
            ge = {e for f in g for e in f.edges}; gv = {v for f in g for v in f.verts}
            bmesh.ops.bisect_plane(bm, geom=list(gv) + list(ge) + g, plane_co=(0, 0, z0), plane_no=(s * (z1 - z0), 0, -hw))
        dead = []
        for f in bm.faces:
            c = f.calc_center_median()
            if c.y < cy(c.z) - 0.03 and c.z > z0 and abs(c.x) < hw * (c.z - z0) / (z1 - z0):
                dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context="FACES")
    if fine:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    base = np.array([v.co for v in bm.verts]); _smooth(bm, smooth)
    if smooth_where is not None:
        for v, b, k in zip(bm.verts, base, smooth_where(base)):
            v.co = Vector(b) * (1 - float(k)) + v.co * float(k)
    V, N, F = _out(bm); bm.free(); W = body.weights(base)
    V = V + N * (lift + (extra(V, N) if extra is not None else 0 * V[:, 0]))[:, None]
    d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.6 * lift - d, 0, 0.02)[:, None]
    if under:
        LAYERS.append((V.copy(), F, W))
    put = (lambda *a: add_boxed(*a)) if uv is None else (lambda pc, V, F, mat, W, tag: add_round(pc, V, F, mat, W, uv, period, tag))
    if isinstance(mat, tuple):
        cx = np.array([V[f][:, 0].mean() for f in F])
        for s, mt in ((-1, mat[0]), (1, mat[1])):
            G = [f for f, x in zip(F, cx) if x * s > 0]; u = np.unique(np.concatenate(G)); iy = np.full(len(V), -1); iy[u] = np.arange(len(u))
            put(pc, V[u], [iy[f] for f in G], mt, W[u], tag)
    else:
        put(pc, V, F, mat, W, tag)
    return V, N, F, W


# ---------------------------------------------------------------- grids
def leg_ring(sg):
    """ring(Z, PH, off): points round a leg at height Z; PH 0 front, 90 outside, 180 back, 270 inside"""
    m = body.mask([("Left" if sg > 0 else "Right") + b for b in ("UpLeg", "Leg", "Foot")]) > 0.5; v = body.V[m]; gz = np.arange(0.12, 0.90, 0.03); c = []
    for z in gz:
        q = v[np.abs(v[:, 2] - z) < 0.012]; c.append((q.min(0) + q.max(0)) / 2)
    c = np.array(c)

    def ring(Z, PH, off):
        r = np.full(Z.shape, np.nan); X, Y = np.interp(Z, gz, c[:, 0]), np.interp(Z, gz, c[:, 1])
        for i in np.ndindex(Z.shape):
            a = np.radians(PH[i]); d = np.array([sg * np.sin(a), -np.cos(a), 0]); o = np.array([X[i], Y[i], Z[i]]); h = body.ray(body.leg[sg], o + d * 0.2, -d, 0.2)
            if h is not None:
                r[i] = (h - o) @ d
        r = np.where(np.isfinite(r), r, np.nanmean(r))
        r = np.maximum(gaussian_filter(np.pad(r, ((0, 0), (8, 8)), mode="wrap"), (1.2, 1.6))[:, 8:-8], r) + off; a = np.radians(PH)
        return np.stack([X + sg * r * np.sin(a), Y - r * np.cos(a), Z], -1)
    return ring


def limb_grid(name, limb, sg, t0, t1, off, mat, nv=24, nu=64, bulge=0.0, margin=0.004):
    """closed tube round a limb: "arm" t = distance from the midline x; "leg" t = height z. t0, t1: numbers or functions of the angle in
    degrees (arm 0 top, 90 front; leg 0 front, 90 outside). off: metres off the skin, a number or function(v 0..1, angle)"""
    if FAST:
        nv, nu = max(6, nv // 2), max(24, nu * 5 // 8)
    ph = np.arange(nu) / nu * 360; g = lambda t: np.array([t(p) for p in ph], float) if callable(t) else np.full(nu, float(t)); a, b = g(t0), g(t1)
    V, PH = np.meshgrid(np.linspace(0, 1, nv), ph, indexing="ij"); T = a[None] + (b - a)[None] * V
    o = (off(V, PH) if callable(off) else off) + bulge * np.sin(np.pi * V)
    P = (arm_tools(sg)[2] if limb == "arm" else leg_ring(sg))(T, PH, o); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 3, wrap=True)
    U = np.arange(nu + 1) / nu * max(1, round((0.30 if limb == "arm" else 0.42) * tile(mat) * 2)) / 2
    UV = np.dstack([np.broadcast_to(U, (nv, nu + 1)), np.concatenate([T, T[:, :1]], 1) * tile(mat)])
    return Cloth(name, P, UV, mat, W, wrap=True, margin=margin, weight_fix=0.6)


def torso_grid(name, R, zbot, ztop, off, mat, th0=-180.0, th1=180.0, nv=50, nu=220, margin=0.004):
    """sheet round the body between angles th0 and th1 and the edge curves zbot(theta), ztop(theta). R: torso_shell(z0, z1) for the
    chest, hipR for the waist and below. off: metres off the skin, a number or function(theta, z)"""
    if FAST:
        nv, nu = max(6, nv // 2), nu // 2
    V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); T = th0 + (th1 - th0) * A; Z = zbot(T) + (ztop(T) - zbot(T)) * V
    P = pol(T, Z, R(T, Z) + (off(T, Z) if callable(off) else off)); W = smooth_grid(body.weights(P.reshape(-1, 3), body.torso).reshape(nv, nu, NB), 3)
    return Cloth(name, P, np.dstack([np.radians(T) * 0.15 * tile(mat), Z * tile(mat)]), mat, W, margin=margin, weight_fix=0.6)


def outward(c):
    """unit normals of a cloth, pointing away from the body"""
    n = c.normals(); P = c.P.reshape(-1, 3); k = slice(None, None, max(1, len(P) // 60))
    q = np.array([np.array(p) - np.array(body.bvh.find_nearest(Vector(p))[0]) for p in P[k]])
    return n if (n.reshape(-1, 3)[k] * q).sum() >= 0 else -n


def panel_on(name, c, v0, v1, left, right, lift, mat, nv=16, nu=12, bulge=0.0):
    """shaped patch lying on cloth c: rows v0..v1, sides left(t) and right(t), all 0..1 of c; t = 0..1 up the patch"""
    if FAST:
        nv, nu = max(6, nv * 2 // 3), max(5, nu * 2 // 3)
    n = outward(c); a, b = c.P.shape[:2]; t = np.linspace(0, 1, nv); q = np.linspace(0, 1, nu)
    f = lambda s: np.array([s(x) for x in t], float) if callable(s) else np.full(nv, float(s)); l, r = f(left), f(right)
    FV = ((v0 + (v1 - v0) * t) * (a - 1))[:, None] * np.ones(nu); FU = (l[:, None] + (r - l)[:, None] * q[None]) * (b if c.wrap else b - 1); N = unit(c.at(FV, FU, n))
    P = c.at(FV, FU) + N * (lift + bulge * np.sin(np.pi * q)[None] * np.sin(np.pi * t)[:, None])[..., None]
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax)
    o = Cloth(name, P, np.dstack([L(1) * tile(mat), L(0) * tile(mat)]), mat, c.at(FV, FU, c.W)); o.N = N; return o


def rim_of(c, X):
    """a per-point array of a cloth, taken along its edge: one closed loop, or two for a tube"""
    if c.wrap:
        return [X[0], X[-1]]
    return [np.concatenate([X[0], X[1:, -1], X[-1, -2::-1], X[-2:0:-1, 0]], 0)]


def plate(pc, c, thick, edge=None, edge_w=0.005, stud=0.0):
    """add cloth c with real thickness: outer face, inner face, rounded rim. edge: a trim row ("braid", "rope", "cord", "strap") sewn
    round it; stud: spacing of rivets inside the edge"""
    n = getattr(c, "N", None); n = outward(c) if n is None else n; P, W, U = c.P, c.W, c.UV; I = P - n * thick
    pc.cloth(Cloth(c.name, P, U, c.mat, W, wrap=c.wrap)); pc.cloth(Cloth(c.name + "_in", I, U, c.mat, W, wrap=c.wrap))
    for q, a, w, q2 in zip(rim_of(c, P), rim_of(c, n), rim_of(c, W), rim_of(c, I)):
        mid = 0.5 * (q + q2); tn = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)); side = np.cross(tn, a); cen = P.reshape(-1, 3).mean(0)
        if c.wrap:                                                 # a tube's rim bulges along the tube, away from its middle
            cen = np.broadcast_to(cen, mid.shape)
        if ((mid - cen) * side).sum() < 0:
            side = -side
        rows = np.stack([q, mid + side * thick * 0.35, q2]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))]) * tile(c.mat)
        uv = np.dstack([np.broadcast_to(L, (3, len(L))), np.array([0, 0.5, 1])[:, None] * thick * tile(c.mat) * np.ones(len(L))])
        pc.cloth(Cloth(c.name + "_rim", rows, uv, c.mat, np.stack([w, w, w]), wrap=True))
        if edge:
            pc.ribbon(q + a * 0.0004, a, w, edge_w, max(0.0028, edge_w * 0.5), edge, closed=True, tag=c.name + "_edge")
        if stud:
            x, y, z = spaced(np.vstack([q, q[:1]]), stud, np.vstack([a, a[:1]]), np.vstack([w, w[:1]]))
            e = 0 * x if c.wrap else unit(P.reshape(-1, 3).mean(0) - x); rivets(pc, x + e * edge_w * 1.7, y, z)


# ---------------------------------------------------------------- fittings
def rivets(pc, pts, outs, W, r=0.0028):
    for p, o, w in zip(pts, outs, W):
        pc.bead(np.asarray(p) + unit(o) * r * 0.2, o, r, r * 0.65, w, "plain", seg=10, rows=5, tag="rivet")


def buckle(pc, p, out, along, w, width=0.02):
    """square frame with rounded corners, bar and prong, for a strap of this width"""
    o = unit(out); a = unit(np.asarray(along) - (np.asarray(along) @ o) * o); b = np.cross(o, a); t = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    sq = lambda x: np.sign(x) * np.abs(x) ** 0.42
    L = np.asarray(p) + o * width * 0.12 + a * (sq(np.cos(t)) * width * 0.62)[:, None] + b * (sq(np.sin(t)) * width * 0.72)[:, None]
    pc.ribbon(L, o, w, width * 0.17, width * 0.17, "plain", seg=6, closed=True, tag="buckle")
    for d0, d1 in ((b * -0.7, b * 0.7), (a * -0.05, a * 0.66)):
        u = np.linspace(0, 1, 6)[:, None]
        pc.ribbon(np.asarray(p) + o * width * 0.17 + (d0 * (1 - u) + d1 * u) * width, o, w, width * 0.11, width * 0.11, "plain", seg=6, tag="buckle")


def strap(pc, pts, outs, W, width=0.020, thick=0.0032, buckle_at=None):
    """stitched leather strap along surface points (n x 3, normals, weights); buckle_at 0..1 puts a buckle on it"""
    q, o, w = resample(np.asarray(pts, float), max(14, len(pts)), np.asarray(outs, float), np.asarray(W, float)); o = unit(o)
    pc.ribbon(q + o * thick * 0.4, o, w, width, thick, "strap", flat=True, tag="strap")
    if buckle_at is not None:
        i = int(np.clip(buckle_at, 0.05, 0.95) * (len(q) - 1)); buckle(pc, q[i] + o[i] * thick, o[i], q[i + 1] - q[i - 1], w[i], width)


def band(pc, c, v, width=0.018, lift=0.0, u0=0.25, span=1.0, buckle_at=0.5, thick=0.0032):
    """strap round a tube or sheet c at height v (0..1), from u0 over span of the way round"""
    n = outward(c); nv, nu = c.P.shape[:2]; m = 70; fu = (u0 + np.linspace(0, span, m)) * (nu if c.wrap else nu - 1); fv = np.full(m, v * (nv - 1)); o = unit(c.at(fv, fu, n))
    strap(pc, c.at(fv, fu) + o * lift, o, c.at(fv, fu, c.W), width, thick, buckle_at)


def seam_line(pc, V, F, W, zs, side, row, width, y=None):
    """trim running down the outside of a leg of a skin_layer (its V, F, W): side +1 left leg, -1 right; y(z) = where on the side"""
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F]); P, N, w = [], [], []
    for z in zs:
        h = bv.ray_cast(Vector((side * 0.45, float(y(z)) if y else 0.0, z)), Vector((-side, 0, 0)))
        if h[0] is not None:
            n = np.array(h[1]); n = n if n[0] * side > 0 else -n; P.append(np.array(h[0]) + n * 0.0015); N.append(n); w.append(W[list(F[h[2]])].mean(0))
    P = np.array(P); P = np.column_stack([gaussian_filter1d(P[:, i], 1.0, mode="nearest") for i in range(3)])
    pc.ribbon(P, np.array(N), np.array(w), width, 0.0035, row, tag="seam")


def pouch(pc, p, out, w, width=0.085, height=0.095, depth=0.040, mat="leather", flap_mat="leather2", up=None):
    """belt pouch hanging from point p (its top middle): soft body, flap, stud; one set of weights; up: the way it hangs, when it leans with the hip"""
    o = unit(np.array([out[0], out[1], 0.0])); s = np.cross(UP, o); up = UP if up is None else unit(up); o = unit(o - (o @ up) * up); nv, nu = (18, 40) if not FAST else (11, 24); A = np.arange(nu) / nu * 2 * np.pi; V = np.linspace(0, 1, nv)
    sq = lambda x, e: np.sign(x) * np.abs(x) ** e
    g = np.interp(V, [0, 0.08, 0.5, 0.92, 1], [0.05, 0.62, 1.0, 0.92, 0.80]); d = np.interp(V, [0, 0.08, 0.45, 1], [0.05, 0.70, 1.0, 0.62])
    Q = p + s * (sq(np.cos(A), 0.6)[None] * g[:, None] * width / 2)[..., None] + o * ((sq(np.sin(A), 0.7)[None] * d[:, None] * 0.5 + 0.5) * depth)[..., None] + up * ((V - 1) * height)[:, None, None]
    uv = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.5, (nv, nu + 1)), np.broadcast_to(V[:, None] * height * 2, (nv, nu + 1))])
    pc.cloth(Cloth("pouch", Q, uv, mat, np.broadcast_to(w, (nv, nu, NB)).copy(), wrap=True))
    T, Bq = np.meshgrid(np.linspace(0, 1, 14), np.linspace(-1, 1, 13), indexing="ij"); arc = np.clip(T * 1.0, 0, 1); y = np.minimum(arc / 0.35, 1.0)
    z = np.where(arc < 0.35, 0.010 * np.sin(np.pi * y / 2), 0.010 - (arc - 0.35) / 0.65 * height * 0.62 * (1 - 0.22 * Bq ** 2))
    Q = p + s * (Bq * width / 2 * 1.04)[..., None] + o * (y * depth * 1.05 + 0.002 + 0.004 * np.sin(np.pi * T))[..., None] + up * z[..., None]
    c = Cloth("flap", Q, np.dstack([Bq * 0.1, T * 0.2]), flap_mat, np.broadcast_to(w, (14, 13, NB)).copy()); N = unit(np.cross(np.gradient(Q, axis=1), np.gradient(Q, axis=0)))
    c.N = N if (N * o).sum() > 0 else -N; plate(pc, c, 0.0030, "cord", 0.0035); rivets(pc, [Q[-3, 6]], [c.N[-3, 6]], [w], 0.0055)


def fringe(pc, pts, W, length=0.045, rng=RNG, step=0.0075, row="tassel"):
    """knotted threads hanging from an edge"""
    for a, b in zip(*spaced(np.asarray(pts, float), step, np.asarray(W, float))):
        l = length * rng.uniform(0.85, 1.12); u = np.linspace(0, 1, 6)[:, None]; sway = rng.normal(0, 0.004, 3) * [1, 1, 0]
        pc.ribbon(a + DOWN * l * u + sway * u ** 1.5, np.array([0.2, -1.0, 0]), b, 0.0030, 0.0026, row, seg=5, tag="fringe", taper=[0.7, 1.5, 0.8, 0.9, 1.0, 1.1])


# ---------------------------------------------------------------- shoulders
def shoulder_band(name, sg, x, width, front_z, back_z, lift, mat, tuck=None, depth=0.007):
    """band over the shoulder joining the front of a chest piece to its back; x = its middle's distance from the midline (front, top, back).
    tuck = the chest piece's ztop(theta): below it the band sinks by depth, so its ends disappear behind the chest piece"""
    ns, nw = (48, 11) if not FAST else (28, 7); ctr = np.array([0, float(cy(1.5)) + 0.01, 1.500]); G = np.zeros((ns, nw, 3)); r = np.zeros((ns, nw))
    psi = np.radians(np.linspace(-np.degrees(np.arctan2(1.5 - front_z, 0.13)), 180 + np.degrees(np.arctan2(1.5 - back_z, 0.10)), ns))
    xs = PchipInterpolator([0, 0.45, 1], x)(np.linspace(0, 1, ns)); d = np.stack([0 * psi, -np.cos(psi), np.sin(psi)], -1)
    for i in range(ns):
        for j in range(nw):
            G[i, j, 0] = sg * (xs[i] + (j / (nw - 1) - 0.5) * width); o = ctr + [G[i, j, 0], 0, 0]; h = body.ray(body.bvh, o + d[i] * 0.15, -d[i], 0.15)   # from under the jaw and ears: the shoulder is within 0.13
            r[i, j] = 0.1 if h is None else (h - o) @ d[i]
    r = np.maximum(gaussian_filter(r, (1.5, 2.0), mode="nearest"), r) + lift; P = ctr + d[:, None] * r[..., None]; P[..., 0] = G[..., 0]
    if tuck is not None:
        th = np.degrees(np.arctan2(P[..., 0], -(P[..., 1] - cy(P[..., 2])))); P = P - d[:, None] * (depth * sstep(-0.002, -0.012, P[..., 2] - tuck(th)))[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, nw // 2], axis=0), axis=1))]) * tile(mat)
    uv = np.dstack([np.broadcast_to(np.arange(nw) / (nw - 1) * width * tile(mat), (ns, nw)), np.broadcast_to(L[:, None], (ns, nw))])
    return Cloth(name, P, uv, mat, smooth_grid(body.weights(P.reshape(-1, 3)).reshape(ns, nw, NB), 2), margin=0.006, weight_fix=0.7)


def shoulder_cap(name, sg, x0, x1, lift0, lift1, mat, span=85):
    """stiff cap standing out over the upper arm from x0 to x1; it stays with the shoulder when the arm comes down"""
    ring = arm_tools(sg)[2]; nu = 72; ph = np.arange(nu) * 5.0; a = np.where(ph > 180, ph - 360, ph); k = np.abs(a) <= span; od = np.argsort(a[k])
    V, PH = np.meshgrid(np.linspace(0, 1, 9), ph, indexing="ij"); X = x0 + (x1 - x0) * V - (1 - np.maximum(np.cos(np.radians(PH)), 0)) * 0.030 * V
    P = ring(X, PH, lift0 + (lift1 - lift0) * V)[:, k][:, od]; s = "Left" if sg > 0 else "Right"
    W = np.broadcast_to(bone(**{s + "Shoulder": 0.62, s + "Arm": 0.30, "Spine2": 0.08}), P.shape[:2] + (NB,)).copy()
    o = Cloth(name, P, np.dstack([np.broadcast_to(np.arange(P.shape[1]) * 0.010 * tile(mat), P.shape[:2]), X[:, k][:, od] * tile(mat)]), mat, W, margin=0.008, weight_fix=0.0)
    o.max_off = 0.02; o.sigma = 5.0; return o


# ---------------------------------------------------------------- closed forms
def form(lo, hi, lift, close, h=0.004, keep=None):
    """closed surface `lift` off the body inside the box lo..hi, every gap narrower than 2 x close bridged (toes, the hollow under the
    chin). keep(points) -> bool limits it. Returns V, F and the field (array, origin, step)"""
    pad = close + lift + 3 * h; lo, hi = np.asarray(lo, float) - pad, np.asarray(hi, float) + pad; n = np.ceil((hi - lo) / h).astype(int) + 1
    q = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * h for i in range(3)], indexing="ij"), -1).reshape(-1, 3); ok = np.ones(len(q), bool) if keep is None else keep(q)
    d = np.full(len(q), 9.0); far = lift + close + 2 * h; up = Vector((0.0123, 0.0217, 1.0))
    for i in np.flatnonzero(ok):
        p = Vector(q[i]); a, m, _f, e = body.bvh.find_nearest(p, far)
        if a is not None:
            d[i] = e if (p - a).dot(m) >= 0 else -e
        else:                                                      # far from any skin: inside the body, or well outside
            r = body.bvh.ray_cast(p, up); d[i] = -9.0 if (r[0] is not None and r[1].dot(up) > 0) else 9.0
    d = d.reshape(tuple(n)); grown = d < lift + close; f = close - distance_transform_edt(grown) * h + 0.5 * h
    f = gaussian_filter(np.clip(np.where(grown, f, np.maximum(f, 0.5 * h)), -3 * h, 3 * h), 0.9); return (*field_mesh(f, lo, h), (f, lo, h))


def field_mesh(f, lo, h):
    g = openvdb.FloatGrid(3 * h); g.copyFromArray(f.astype(np.float32)); p, q = g.convertToQuads(0.0); return p * h + lo, [tuple(int(i) for i in x) for x in q]


def trimmed(V, F, cuts, smooth=3):
    """smooth a closed form, turn its faces outward and cut it: V, N, F"""
    bm = _bm(V, F); _smooth(bm, smooth, True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); _cut(bm, cuts); r = _out(bm); bm.free(); return r


def boot(pc, sg, ztop=0.34, mat="leather", sole_mat="leather2", lift=0.0055, close=0.016, extra=None):
    """closed boot up to height ztop (ankle 0.10, mid-calf 0.30), toes bridged, with a welted sole. extra(V, N) -> more lift (creases)"""
    m = body.mask([("Left" if sg > 0 else "Right") + b for b in ("Foot", "ToeBase", "Leg")]) > 0.5; v = body.V[m & (body.V[:, 2] < ztop + 0.02)]; h = 0.0032 if not FAST else 0.0045
    V, F, (f, lo, h) = form(v.min(0), np.append(v.max(0)[:2], ztop + 0.01), lift, close, h=h, keep=lambda G: (G[:, 2] < ztop + 0.03) & (G[:, 0] * sg > 0.02))
    V, N, F = trimmed(V, F, [((0, 0, ztop), (0, 0, 1))], 4)
    if extra is not None:
        V = V + N * extra(V, N)[:, None]
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.0038 - d, 0, 0.01)[:, None]
    V[:, 2] = np.maximum(V[:, 2], 0.0); add_boxed(pc, V, F, mat, body.weights(V), "boot")
    zi = lo[2] + np.arange(f.shape[2]) * h; foot = (f[:, :, (zi > 0) & (zi < 0.020)] < 0).any(2); foot = gaussian_filter(binary_dilation(foot, iterations=1).astype(float), 1.5)
    s = np.clip((foot - 0.5) * 5 * h, -3 * h, 3 * h)[:, :, None] * np.ones(f.shape[2]); zc = np.clip(np.minimum(zi + 0.004, 0.012 - zi), -3 * h, 3 * h)[None, None]
    Vs, Fs = field_mesh(-np.minimum(s, np.broadcast_to(zc, s.shape)), lo, h); Vs, _n, Fs = trimmed(Vs, Fs, [], 1)
    add_boxed(pc, Vs, Fs, sole_mat, body.weights(np.column_stack([Vs[:, :2], np.maximum(Vs[:, 2], 0.008)])), "sole"); return V, N, F


def hood(pc, mat, z_face=1.76, y_face=None, tilt=0.30, lift=0.027, close=0.075, bottom=1.50, peak=0.022, edge="braid", thick=0.004):
    """hood round the head, open in front along a tilted plane (y_face at height z_face, by default 9.6 cm in
    front of the head's middle line; its top further forward), falling to the shoulders"""
    y_face = HEAD_Y - 0.096 if y_face is None else y_face
    top = body.V[:, 2].max(); hy = HEAD_Y
    V, F, _f = form((-0.13, hy - 0.17, bottom), (0.13, hy + 0.16, top), lift, close, h=0.0055 if not FAST else 0.008, keep=lambda G: (G[:, 2] > bottom - 0.03) & (np.abs(G[:, 0]) < np.interp(G[:, 2], [1.50, 1.60, 1.68], [0.17, 0.19, 0.26])))      # wide enough for the ears, narrow on the shoulders
    V, N, F = trimmed(V, F, [((0, 0, bottom), (0, 0, -1)), ((0, y_face, z_face), (0, -1, -tilt))], 5)
    a = np.arctan2(V[:, 0], V[:, 1] - hy); g = sstep(bottom, z_face, V[:, 2])
    f = 0.0035 * np.sin(5 * a + 9 * V[:, 2]) * (1 - g) + 0.0045 * np.sin(66 * V[:, 2] + 2.2 * np.cos(a)) * sstep(0.02, 0.10, V[:, 1] - y_face) * sstep(1.80, 1.66, V[:, 2])
    V = V + N * (f + 0.0015)[:, None]; dd, n_, _q = B.signed(body.bvh, V); V = V + n_ * np.clip(0.008 - dd, 0, 0.03)[:, None]
    V[:, 2] += peak * np.exp(-((V[:, 1] - hy - 0.02) / 0.07) ** 2 - (V[:, 0] / 0.05) ** 2) * sstep(top - 0.07, top + 0.03, V[:, 2])
    t = sstep(1.68, bottom + 0.02, V[:, 2])[:, None]; W = bone(Head=1.0) * (1 - t) + bone(Neck=0.35, Spine2=0.65) * t
    add_boxed(pc, V, F, mat, W, "hood"); add_boxed(pc, V - N * thick, [f[::-1] for f in F], mat, W, "hood_in")
    if edge:
        l = np.array(next(l for l in loops(F) if V[l][:, 2].max() > z_face)); l = np.roll(l, -int(np.argmin(V[l][:, 2]))); l = l[V[l][:, 2] > bottom + 0.012]
        q = np.column_stack([gaussian_filter1d(V[l][:, j], 1.5, mode="nearest") for j in range(3)]); q, o, w = resample(q, 150, N[l], W[l]); pc.ribbon(q, unit(o), w, 0.0125, thick * 1.7, edge, tag="hood_edge")
    return V, N, F, W
