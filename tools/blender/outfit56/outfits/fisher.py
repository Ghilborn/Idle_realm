"""Female fisher, round 3 (owner): only the male fisherman's hat refitted (head; its sheets copied to tex/hatl, hatt) and the net over the left shoulder with its leather strap (back).
The net is laid over the shape of the wrap jacket of rounds 1 and 2, which is no longer an item, so it has room for other chest pieces. The unused garment functions are kept.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/fisher.py -- --fast [--nosolve] [--only=chest,legs]
"""
import os
import sys
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from mathutils.kdtree import KDTree
from scipy.spatial import ConvexHull

for _i, _n in enumerate(("s_cord", "s_rope", "s_strap", "s_belt", "s_boot", "s_linen", "s_blue", "s_collar")):
    ROW[_n] = ((_i + 0.10) / 8, (_i + 0.90) / 8, 0.0625)
ROW["wood"] = (0.05, 0.25, 0.10); ROW["iron"] = (0.1, 0.2, 0.05)
wrap180 = lambda a: (np.asarray(a, float) + 180) % 360 - 180
pull = lambda x, a, b: sstep(a, b, x)


# ================================================================ helpers
def garment(keep, cuts, smooth, planes=(), fine=False, drop=None, hold=None):
    """the body's surface over a region as one mesh, cut clean, smoothed; not lifted yet. hold(V) 0..1 = share of the smoothing kept back"""
    m = keep(body.V); T = body.T[m[body.T].any(1)]; used = np.unique(T); ix = np.full(len(body.V), -1); ix[used] = np.arange(len(used)); bm = kit_bm(body.V[used], ix[T])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); shapes_cut(bm, cuts)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    if drop:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if drop(f.calc_center_median())], context="FACES")
    if fine:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    base = np.array([v.co for v in bm.verts]); shapes_smooth(bm, smooth)
    if hold is not None:
        for v, b, k in zip(bm.verts, base, hold(base)):
            v.co = Vector(b) * float(k) + v.co * (1 - float(k))
    V, N, F = shapes_out(bm); bm.free(); return V, N, F, body.weights(base)


import shapes as _S
kit_bm, shapes_cut, shapes_smooth, shapes_out = _S._bm, _S._cut, _S._smooth, _S._out


def clear(V, need):
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(need - d, 0, 0.03)[:, None]
    return V


def add_uv(pc, V, F, W, mat, uvf, tag=""):
    """uvf(corner points, their face's centre) -> uv; vertices are split where the map is"""
    n = np.array([len(f) for f in F]); idx = np.concatenate([np.asarray(f) for f in F]); fid = np.repeat(np.arange(len(F)), n); c = np.zeros((len(F), 3)); np.add.at(c, fid, V[idx]); c = c / n[:, None]
    U = uvf(V[idx], c[fid]); key = np.column_stack([idx, np.round(U * 1e5)]).astype(np.int64); _u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = np.ravel(inv); e = np.cumsum(n)
    pc.add(V[idx[first]], [tuple(inv[b - a:b]) for a, b in zip(n, e)], U[first], mat, W[idx[first]], tag=tag)


class Under:
    """a finished layer: put things on it, take its weights"""

    def __init__(s, V, F, W):
        s.V, s.F, s.W = V, F, W; s.bvh = B.BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F]); s.kd = KDTree(len(V))
        for i, p in enumerate(V):
            s.kd.insert(Vector(p), i)
        s.kd.balance()

    def weights(s, P, soft=2.0):
        P = np.asarray(P, float); q = P.reshape(-1, 3); w = np.array([np.mean([s.W[i] for _c, i, _d in s.kd.find_n(Vector(p), 5)], 0) for p in q]).reshape(P.shape[:-1] + (NB,))
        for a in range(P.ndim - 1):
            w = gaussian_filter1d(w, soft, axis=a, mode="nearest")
        return w / w.sum(-1, keepdims=True)

    def on(s, P, lift, exact=True):
        sh = np.shape(P); q = np.array(P, float).reshape(-1, 3); lift = np.broadcast_to(lift, sh[:-1]).ravel(); exact = np.broadcast_to(exact, sh[:-1]).ravel()
        for _ in range(2):
            d, n, _q = B.signed(s.bvh, q, 0.25); m = lift - d; q = q + n * np.where(exact, m, np.maximum(m, 0))[:, None]
        d, n, _q = B.signed(s.bvh, q, 0.25); return q.reshape(sh), n.reshape(sh)

    def hit(s, x, z, side):
        g = 1.0 if side == "f" else -1.0; H = [t.ray_cast(Vector((x, -g, z)), Vector((0, g, 0)), 2.0)[0] for t in (s.bvh, body.bvh)]; y = [h[1] - g * k for h, k in zip(H, (0.0, 0.007)) if h is not None]
        return np.array([x, (min(y) if g > 0 else max(y)) if y else -0.10 * g, z])

    def pts(s, L):
        return np.array([s.hit(p[0], p[1], p[2]) if isinstance(p[2], str) else p for p in L], float)

    def taut(s, P, lift, it=30, closed=False):
        """pull a cord tight over this layer: smooth it, keep it outside"""
        P = np.array(P, float)
        for k in range(it):
            Q = P.copy()
            if closed:
                Q = 0.5 * P + 0.25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
            else:
                Q[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
            P, n = s.on(Q, lift(Q) if callable(lift) else lift, exact=False)
        return P, n


def spline(K, n, closed=False):
    K = np.asarray(K, float); K = np.vstack([K, K[:1]]) if closed else K; t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1).reshape(len(K) - 1, -1).max(1))]); q = np.linspace(0, t[-1], n + 1)[:-1] if closed else np.linspace(0, t[-1], n)
    return PchipInterpolator(t, K, axis=0)(q)


def merge(*L):
    V, F, W, k = [], [], [], 0
    for v, f, w in L:
        V.append(v); F += [tuple(int(i) + k for i in q) for q in f]; W.append(w); k += len(v)
    return np.vstack(V), F, np.vstack(W)


def grid_faces(a, b, wrap=False):
    return [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if wrap else b - 1)]


def rope(pc, P, out, W, r=0.005, row="s_rope", mat="strip", closed=False, seg=7, **k):
    pc.ribbon(P, out, W, 2 * r, 2 * r, row, mat, seg=seg, closed=closed, tag="rope", **k)


def knot(pc, p, out, W, r=0.010, axis=None, row="s_rope"):
    """a hitch: three turns of cord round each other"""
    o = unit(np.asarray(out, float)); a = unit(np.asarray(axis if axis is not None else DOWN, float) - (np.asarray(axis if axis is not None else DOWN, float) @ o) * o); b = np.cross(o, a); t = np.arange(18) / 18 * 2 * np.pi
    for k, (h, tilt) in enumerate(((-0.55, 0.35), (0.0, -0.45), (0.55, 0.30))):
        q = np.asarray(p) + a * h * r + b * (np.cos(t) * r)[:, None] + o * (np.sin(t) * r * 0.85)[:, None] + a * (np.cos(t) * r * tilt)[:, None]
        pc.ribbon(q, unit(q - p), W, r * 0.85, r * 0.85, row, "strip", seg=6, closed=True, tag="knot")


def tail(pc, p, out, W, length, r=0.0042, sway=0.0, row="s_rope", end=True):
    """a hanging rope end with a knot and loose threads"""
    u = np.linspace(0, 1, 10)[:, None]; s = np.cross(UP, unit(np.array([out[0], out[1], 0.0]))); q = np.asarray(p) + DOWN * length * u + s * sway * np.sin(u * 2.6); rope(pc, q, out, W, r, row)
    if end:
        knot(pc, q[-1], out, W, r * 1.9, row=row)
        for k in range(5):
            a = k / 5 * 2 * np.pi; e = q[-1] + DOWN * (np.linspace(0.2, 1, 4) * 0.026)[:, None] + (s * np.cos(a) + unit(out) * np.sin(a)) * (np.linspace(0.2, 1, 4) * 0.006)[:, None]; rope(pc, e, out, W, r * 0.38, row, seg=5)
    return q


def frame(p, out, bend=0.21):
    """local axes of a thing hanging at p: s sideways, h down, d outward; it bends round the hip with this radius"""
    o = unit(np.array([out[0], out[1], 0.0])); S = np.cross(UP, o); p = np.asarray(p, float)
    return (lambda s, h, d: p + S * np.asarray(s, float)[..., None] + DOWN * np.asarray(h, float)[..., None] + o * (np.asarray(d, float) - np.asarray(s, float) ** 2 / (2 * bend))[..., None]), o, S


# ================================================================ the jacket and the shirt under it: made once, other slots lie on them
_AT = {s: arm_tools(s) for s in (1, -1)}
VZ, VTOP = 1.425, 1.600                                                                        # the crossing of the collar, and the neck


def v_half(z, tip, wide):
    return wide * (z - tip) / (VTOP - tip)


@lru_cache(None)
def shell_r():
    raw = torso_shell(1.10, 1.58); T = np.arange(-180, 180, 3.0); Z = np.arange(1.10, 1.581, 0.01); zz, tt = np.meshgrid(Z, T, indexing="ij"); R = raw(tt, zz); S = gaussian_filter(np.pad(R, ((0, 0), (12, 12)), mode="wrap"), (3.0, 3.0))[:, 12:-12]
    return ring_interp(np.maximum(S, R * 0.35 + S * 0.65), Z, T)


ARMX = 0.205


@lru_cache(None)
def jacket():
    x1 = 0.548; drop = lambda c: (np.hypot(c.x, c.y + 0.026) < 0.074 and c.z > (1.592 if c.y > 0.0 else 1.55)) or (c.y < -0.06 and c.z > VZ - 0.005 and abs(c.x) < v_half(c.z, VZ, 0.058) + 0.012)
    V, N, F, W = garment(lambda v: (v[:, 2] > 1.17) & (v[:, 2] < 1.66) & (np.abs(v[:, 0]) < x1 + 0.03), [((0, 0, 1.192), (0, 0, -1)), ((x1, 0, 0), (1, 0, 0)), ((-x1, 0, 0), (-1, 0, 0))], 16, [((ARMX, 0, 0), (1, 0, 0)), ((-ARMX, 0, 0), (1, 0, 0))], False, drop)
    ax = np.abs(V[:, 0]); z = V[:, 2]; th = angle_of(V); arm = sstep(0.16, 0.24, ax); sg = np.where(V[:, 0] > 0, 1, -1)
    ay = np.where(sg > 0, _AT[1][0](ax), _AT[-1][0](ax)); az = np.where(sg > 0, _AT[1][1](ax), _AT[-1][1](ax)); low = np.clip(-(z - az) / 0.04, 0, 1); ph = np.arctan2(V[:, 1] - ay, z - az)
    ease = sstep(0.18, 0.27, ax) * sstep(0.56, 0.47, ax); fold_ = np.sin(ax * 95 + 1.6 * np.sin(ph + sg) + 2.0 * np.sin(ax * 23)) * np.sin(ph * 1.0 + ax * 14 + sg) ; sleeve = 0.0085 + ease * (0.011 + 0.020 * low + 0.0060 * fold_ * (0.5 + 0.5 * sstep(0.30, 0.42, ax)))
    flat = 0.0095 + 0.0014 * np.sin(z * 60 + 2.2 * np.sin(np.radians(th * 2))) * np.sin(np.radians(th * 3 + 40)); V = V + N * (flat * (1 - arm) + sleeve * arm)[:, None]
    r = np.hypot(V[:, 0], V[:, 1] - cy(z)); blouse = 0.013 * sstep(1.195, 1.245, z) * sstep(1.40, 1.27, z); pleat = np.sin(np.radians(th) * 17 + 1.5 * np.sin(np.radians(th) * 4)) * 0.0030 * sstep(1.31, 1.21, z) + 0.0024 * np.sin(np.radians(th) * 7 + z * 42) * sstep(1.20, 1.26, z) * sstep(1.45, 1.33, z)
    want = shell_r()(th, np.clip(z, 1.10, 1.58)) + 0.0105 + blouse + pleat; k = (1 - sstep(0.12, 0.5, body_arm(W))) * sstep(1.525, 1.45, z); r2 = np.where(want > r, r + (want - r) * k, r); q = V.copy(); q[:, 0] *= r2 / r; q[:, 1] = cy(z) + (V[:, 1] - cy(z)) * r2 / r
    return Under(clear(q, 0.0075), F, W)


def body_arm(W):
    return sum(W[:, body.bi[s + b]] for s in ("Left", "Right") for b in ("Arm", "ForeArm", "Hand"))


@lru_cache(None)
def shirt():
    x1 = 0.640; tip = 1.478; drop = lambda c: (np.hypot(c.x, c.y + 0.026) < 0.064 and c.z > 1.56) or (c.y < -0.05 and c.z > tip - 0.012 and abs(c.x) < v_half(c.z, tip - 0.006, 0.050) + 0.014)
    V, N, F, W = garment(lambda v: (v[:, 2] > 1.12) & (v[:, 2] < 1.66) & (np.abs(v[:, 0]) < x1 + 0.03), [((0, 0, 1.14), (0, 0, -1)), ((x1, 0, 0), (1, 0, 0)), ((-x1, 0, 0), (-1, 0, 0))], 7, drop=drop)
    ax = np.abs(V[:, 0]); k = sstep(0.54, 0.585, ax); V = V + N * (0.0036 + k * (0.0032 + 0.0018 * np.sin(ax * 330 + 2 * np.sin(np.arctan2(V[:, 1] + 0.045, V[:, 2] - 1.51)))))[:, None]; return Under(clear(V, 0.0032), F, W)


def jacket_uv(P, c):
    """metres on the "jacket" sheet: see fisher_tex.jacket"""
    out = np.zeros((len(P), 2)); t = angle_of(c); a = angle_of(P); a = t + wrap180(a - t); dy = np.abs(P[:, 1] + 0.02); z = P[:, 2]; phi = np.arctan2(np.maximum(z - 1.48, 0), np.maximum(dy, 1e-3)); vz = np.where(z > 1.48, 1.48 + 0.10 * phi, z)
    out[:, 0] = np.clip((a / 360 + 0.5) * 1.25, 0.001, 1.249); out[:, 1] = 0.33 + vz - 1.17
    kx = sstep(1.40, 1.52, z); fr = c[:, 1] < -0.02; ux = np.where(fr, 0.625 + P[:, 0] * 1.3, np.where(c[:, 0] > 0, 1.25 - P[:, 0] * 1.3, -P[:, 0] * 1.3)); out[:, 0] = np.clip(out[:, 0] * (1 - kx) + ux * kx, 0.001, 1.249)
    for s in (1, -1):
        m = c[:, 0] * s > ARMX - 1e-4
        if m.any():
            f = lambda q: np.degrees(np.arctan2(-(q[:, 1] - _AT[s][0](np.abs(q[:, 0]))), q[:, 2] - _AT[s][1](np.abs(q[:, 0]))))
            u, p = f(c[m]), P[m]; b = u + wrap180(f(p) - u); out[m, 0] = (0.0 if s > 0 else 0.625) + np.clip((b / 360 + 0.5) * 0.6, 0.001, 0.599); out[m, 1] = 0.82 + np.abs(p[:, 0]) - 0.20
    return out / 1.25


def wrap_band(pc, U, side, keys, lift, thick, row, stand, n=80, m=7):
    """collar: from the middle of the neck behind, round the neck and down the front. keys = [(inner edge, outer edge)] on her left, mirrored by side"""
    mir = np.array([side, 1, 1.0]); f = lambda p: U.hit(p[0] * side, p[1], p[2]) if isinstance(p[2], str) else np.array(p, float) * mir
    K = np.array([[f(a), f(b)] for a, b in keys]); G = spline(K.reshape(len(K), 6), n).reshape(n, 2, 3); s = np.linspace(0, 1, m)[None, :, None]; P = G[:, :1] * (1 - s) + G[:, 1:] * s
    t = np.linspace(0, 1, n)[:, None]; ex = sstep(stand[0], stand[1], t) * np.ones((n, m)) > 0.5; ex = (ex & (s[..., 0] > 0.3)) | (s[..., 0] > 0.8); P, _n = U.on(P, lift, ex)
    for _ in range(3):
        P[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:]); P, _n = U.on(P, lift, False)
    P = clear(P.reshape(-1, 3), 0.006).reshape(n, m, 3); W = U.weights(P, 1.5); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1))]); wd = np.linalg.norm(P[n // 2, 0] - P[n // 2, -1]); r = ROW[row]
    UV = np.dstack([np.broadcast_to((L / (wd / 0.0625))[:, None], (n, m)), np.broadcast_to((r[0] + (r[1] - r[0]) * s[0, :, 0])[None], (n, m))]); c = Cloth("collar", P, UV, "strip", W); nn = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); nn = unit(nn); d, bn, _q = B.signed(body.bvh, P.reshape(-1, 3), 0.2)
    if (nn * bn.reshape(P.shape)).sum() < 0:
        nn = -nn
    c.N = nn; I = P - nn * thick; pc.cloth(c, flip=bool(side < 0)); pc.cloth(Cloth("collar_in", I, UV, "strip", W), flip=bool(side > 0))
    for j in (0, m - 1):
        e = np.stack([P[:, j], I[:, j]]); pc.cloth(Cloth("collar_rim", e, np.stack([UV[:, j], UV[:, j]]), "strip", np.stack([W[:, j]] * 2)))
    for i in (0, n - 1):
        e = np.stack([P[i], I[i]]); pc.cloth(Cloth("collar_rim", e, np.stack([UV[i], UV[i]]), "strip", np.stack([W[i]] * 2)))
    return P, W


LAY = lambda z, lay: lay + 0.007 * np.clip((1.15 - z) / 0.25, 0, 1)                                 # how far the jacket's skirt stands off
Rj = lambda th, z: skirtR(th, z) + LAY(np.asarray(z, float), 0.0125)                               # its outer face: belts and what hangs on them


def flap(name, th0, th1, hem, lay, nv=34, nu=60):
    v = np.linspace(0, 1, nv)[:, None]; u = np.linspace(0, 1, nu)[None]; th = th0 + (th1 - th0) * u + 0 * v; lo = hem(th); z = lo + (1.208 - lo) * v; top = sstep(1.10, 1.19, z)
    r = skirtR(th, z) + LAY(z, lay) + 0.0022 * np.sin(np.radians(th) * 13 + 1.0) * sstep(1.19, 1.10, z) * (0.4 + 0.6 * sstep(1.05, 0.92, z)); P = pol(th, z, r)
    b = np.clip(r * np.sin(np.radians(th)) / 0.075, -1, 1)[..., None]; W = 0.5 * (1 + b) * skirtW(th, z, 1) + 0.5 * (1 - b) * skirtW(th, z, -1); W = W * (1 - top[..., None]) + hipW(th, np.minimum(z, 1.27)) * top[..., None]
    c = Cloth(name, P, np.dstack([(wrap180(th) / 360 + 0.5) if th1 < 180 else np.where(th > 180, th - 180, th + 180) / 360, (z - 0.89) / 1.25]), "jacket", W, margin=0.008, weight_fix=0.12); c.on_layers = 0.0035; c.max_off = 0.006; return c


# ================================================================ CHEST
def chest():
    pc = Piece("f_chest_fisher"); s = shirt(); j = jacket(); LAYERS.append((s.V, s.F, s.W)); add_round(pc, s.V, s.F, "linen", s.W, lambda V: np.where((np.abs(V[:, 0]) > 0.17)[:, None], arm_uv(V), torso_uv(V)), np.where(np.abs(s.V[:, 0]) > 0.17, 0.28, 1.0), "shirt")
    add_uv(pc, j.V, j.F, j.W, "jacket", jacket_uv, "jacket")
    lin = [((0.0, 0.040, 1.632), (0.0, 0.043, 1.590)), ((0.040, 0.022, 1.632), (0.050, 0.030, 1.595)), ((0.056, -0.022, 1.622), (0.078, -0.022, 1.600)), ((0.050, -0.062, 1.592), (0.066, -0.070, 1.575)), ((0.031, 1.548, "f"), (0.054, 1.535, "f")), ((0.0, 1.474, "f"), (0.024, 1.458, "f")), ((-0.022, 1.425, "f"), (0.002, 1.410, "f"))]
    for k, sd in ((0.0022, -1), (0.0045, 1)):
        wrap_band(pc, s, sd, lin, k, 0.0018, "s_linen", (0.45, 0.55), 50, 5)
    top = [((0.0, 0.047, 1.648), (0.0, 0.058, 1.568)), ((0.046, 0.030, 1.647), (0.068, 0.046, 1.574)), ((0.066, -0.022, 1.634), (0.112, -0.020, 1.606)), ((0.060, -0.068, 1.600), (0.106, -0.078, 1.575)), ((0.043, 1.550, "f"), (0.095, 1.522, "f")), ((0.0, VZ, "f"), (0.050, 1.392, "f"))]
    wrap_band(pc, j, -1, top + [((-0.022, 1.370, "f"), (0.028, 1.335, "f"))], 0.0042, 0.0032, "s_collar", (0.42, 0.52))
    P, W = wrap_band(pc, j, 1, top + [((-0.048, 1.300, "f"), (0.004, 1.262, "f")), ((-0.078, 1.212, "f"), (-0.020, 1.198, "f"))], 0.0085, 0.0036, "s_collar", (0.34, 0.44))
    e = lambda th: 0.004 * np.sin(np.radians(th) * 5) + 0.003 * np.sin(np.radians(th) * 11 + 1)
    B_, R_, L_ = flap("skirt_back", 82, 278, lambda t: 0.918 + e(t), 0.0060, nu=90), flap("skirt_r", -95, 14, lambda t: 0.915 + e(t), 0.0090), flap("skirt_l", -30, 93, lambda t: 0.903 + e(t), 0.0125)
    for i, c in enumerate((B_, R_, L_)):
        CLOTHS.append((pc, c, lambda p, c=c, i=i: ragged_hem(p, c, "hem", 0.010, 0.0045, 0.05, 3 + i)))

    def band_down(p, c=L_):                                                                     # the collar's band runs on down the edge of the left front
        nv, nu = c.P.shape[:2]; f = np.linspace(0.0, 1.0, 40) * (nv - 1); a = c.at(f, np.full(40, 0.2)); b = c.at(f, np.full(40, 0.24 * (nu - 1))); n = unit(np.cross(np.gradient(a, axis=0), b - a)); n = n * np.sign((n * radial(angle_of(a))).sum()); mid = c.at(f, np.full(40, 0.11 * (nu - 1)))
        w = c.W[np.round(f).astype(int), int(0.11 * (nu - 1))]; p.ribbon(mid + n * 0.0012, n, w, float(np.linalg.norm(b - a, axis=1).mean()) * 0.98, 0.0042, "s_collar", "strip", seg=10, flat=True, tag="band_down")
    CLOTHS[-1] = (pc, L_, lambda p, f=CLOTHS[-1][2]: (f(p), band_down(p)))
    T = np.arange(100) / 100 * 360 - 180                                                        # its own tie: two turns of blue cord and a bow
    for z, o in ((1.2085, 0.0), (1.2200, 0.0012)):
        zz = z + 0.002 * np.sin(np.radians(T) * 3 + z * 900); rr = np.maximum(hipR(T, zz) + 0.021, np.hypot(*(waist_r(T)))) + o; rope(pc, pol(T, zz, gaussian_filter1d(rr, 2, mode="wrap")), radial(T), hipW(T, zz), 0.0066, "s_blue", closed=True)
    p, o, w = pol(np.array([-30.0]), np.array([1.214]), np.array([float(hipR(-30.0, 1.214)) + 0.034]))[0], radial(np.array([-30.0]))[0], hipW(np.array([-30.0]), np.array([1.214]))[0]; S = np.cross(UP, o); knot(pc, p, o, w, 0.0095, S, "s_blue")
    for k, L, dz in ((-1, 0.062, -0.020), (1, 0.040, -0.026)):
        a = np.linspace(0, 1, 16)[:, None]; q = p + S * k * L * np.sin(a * np.pi) ** 0.8 * (1 - 0.15 * a) + DOWN * (-dz * np.sin(a * np.pi) + 0.012 * np.sin(a * 2 * np.pi)) - o * 0.35 * (L * np.sin(a * np.pi)) ** 2 / 0.10; rope(pc, q, o, w, 0.0046, "s_blue")
    for sg in (1, -1):                                                                          # rolled-up sleeve ends, and the edge of the shirt sleeve
        ring = _AT[sg][2]; nu = 56; ph = np.arange(nu) / nu * 360.0; prof = np.array([(0.500, 0.0125), (0.543, 0.0150), (0.556, 0.0185), (0.555, 0.0245), (0.542, 0.0275), (0.515, 0.0280), (0.494, 0.0265), (0.486, 0.0220), (0.492, 0.0160)])
        X = np.repeat(prof[:, :1], nu, 1); wob = 0.004 * np.sin(np.radians(ph) * 2 + sg) + 0.0025 * np.sin(np.radians(ph) * 5); X = X + wob[None] * (prof[:, 1:] > 0.014); PH = np.repeat(ph[None], len(prof), 0); Q = ring(X, PH, np.repeat(prof[:, 1:], nu, 1) + 0.0012 * np.sin(np.radians(PH) * 7 + X * 60))
        uv = np.zeros((len(prof), nu + 1, 2)); uv[..., 0] = ((0 if sg > 0 else 0.625) + np.linspace(0, 0.6, nu + 1)) / 1.25; s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); uv[..., 1] = (1.172 + s_ / s_[-1] * 0.074)[:, None] / 1.25
        c = Cloth("cuff", Q, uv, "jacket", body.weights(Q.reshape(-1, 3)).reshape(Q.shape[:2] + (NB,)), wrap=True); flipped(pc, c, _AT[sg][3])
        x = np.full((1, nu), 0.637); q = ring(x, ph[None], np.full((1, nu), 0.0075))[0]; pc.ribbon(q, _AT[sg][3](q), body.weights(q), 0.010, 0.0032, "s_linen", "strip", closed=True, tag="wrist")
    return pc


def waist_r(T):
    j = jacket(); m = (j.V[:, 2] < 1.235) & (j.V[:, 2] > 1.19); a = angle_of(j.V[m]); r = np.hypot(j.V[m][:, 0], j.V[m][:, 1] - cy(j.V[m][:, 2])); o = np.array([r[np.abs(wrap180(a - t)) < 5].max(initial=0.1) for t in T]); return o * 0.985, 0 * o


def flipped(pc, c, outf):
    """draw a closed grid with its faces turned outward"""
    n = np.cross(np.roll(c.P, -1, 1) - c.P, np.gradient(c.P, axis=0)); k = c.P.shape[0] // 2; pc.cloth(c, flip=bool((n[k] * outf(c.P[k])).sum() < 0))


# ================================================================ LEGS
_LC = [body_joint(s + b) for s in ("Left",) for b in ("UpLeg", "Leg", "Foot")]


def leg_ph(P, sg):
    """angle round the leg: 0 front, 90 outside, 180 back, -90 inside"""
    z = P[:, 2]; cx = np.interp(z, [0.10, 0.594, 1.10], [0.156, 0.119, 0.105]); y = np.interp(z, [0.10, 0.35, 0.594, 0.85, 1.10], [-0.030, -0.022, -0.055, -0.066, -0.062]); return np.degrees(np.arctan2(P[:, 0] * sg - cx, -(P[:, 1] - y)))


def legs():
    pc = Piece("f_legs_fisher"); V, N, F, W = garment(lambda v: (v[:, 2] > 0.34) & (v[:, 2] < 1.20) & (np.abs(v[:, 0]) < 0.30), [((0, 0, 0.372), (0, 0, -1)), ((0, 0, 1.180), (0, 0, 1))], 5, [((0, 0, 0), (1, 0, 0))], False, hold=lambda v: sstep(0.90, 0.95, v[:, 2]) * sstep(1.06, 1.0, v[:, 2]) * 0.8)
    z = V[:, 2]; ph = np.where(V[:, 0] >= 0, leg_ph(V, 1), leg_ph(V, -1)); inner = np.clip(np.cos(np.radians(ph + 90)), 0, 1); loose = np.interp(z, [0.37, 0.455, 0.476, 0.488, 0.502, 0.535, 0.60, 0.72, 0.88, 0.95, 1.18], [0, 0, 0.002, 0.000, 0.011, 0.027, 0.023, 0.018, 0.011, 0.003, 0.0])
    a = np.radians(ph); cr = np.sin(z * 125 + 1.8 * np.sin(a * 1.0 + 0.6) + 1.0 * np.sin(a * 3)) * (0.5 + 0.5 * np.sin(a * 2 + z * 21)) * np.interp(z, [0.49, 0.52, 0.62, 0.80, 0.95], [0, 0.0048, 0.0036, 0.0014, 0]); gather = 0.0030 * np.sin(a * 15 + 1.2 * np.sin(a * 4)) * np.exp(-((z - 0.489) / 0.030) ** 2)
    high = 0.004 * np.exp(-((z - 0.915) / 0.045) ** 2) * inner; ex = run_extra(0.0065, 0.0035, 0.009)(V, N); V = V + N * (0.0062 + loose * (1 - 0.65 * inner * sstep(0.62, 0.80, z)) + cr + gather + np.maximum(ex, high))[:, None]; V = clear(V, 0.0045); r = np.hypot(V[:, 0], V[:, 1] - cy(V[:, 2])); k = sstep(0.97, 1.03, V[:, 2]) * (np.abs(leg_ph(V, 1)) < 999); r2 = np.maximum(r, r + (hipR(angle_of(V), np.clip(V[:, 2], 0.9, 1.25)) + 0.0065 - r) * k); V[:, 0] *= r2 / r; V[:, 1] = cy(V[:, 2]) + (V[:, 1] - cy(V[:, 2])) * r2 / r; LAYERS.append((V, F, W))

    def uv(P, c):
        out = np.zeros((len(P), 2))
        for s in (1, -1):
            m = (c[:, 0] * s >= 0)
            if m.any():
                t = (leg_ph(c[m], s) + 90) % 360; b = np.clip(t + wrap180(leg_ph(P[m], s) + 90 - t), 0.5, 359.5); out[m, 0] = ((0.0125 if s > 0 else 0.6375) + b / 360 * 0.6) / 1.25; out[m, 1] = (P[m, 2] - 0.36) / 0.82
        return out
    add_uv(pc, V, F, W, "trousers", uv, "trousers"); U = Under(V, F, W); T = np.arange(90) / 90 * 360 - 180; q = pol(T, np.full(90, 1.172), hipR(T, np.full(90, 1.172)) + 0.0085); pc.ribbon(q, radial(T), hipW(T, np.full(90, 1.172)), 0.024, 0.0030, "s_cord", "strip", closed=True, flat=True, tag="waistband")
    for sg in (1, -1):
        ring = leg_ring(sg); n = 64; PH = np.arange(n) / n * 360.0; put = lambda zz, r, row: (lambda q, nn: rope(pc, q, nn, U.weights(q, 0.8), r, row, closed=True))(*U.on(ring(zz[None], PH[None], np.full((1, n), 0.010))[0], r * 0.8))
        for z0, amp, f in ((0.489, 0.004, 0.4), (0.500, -0.006, 1.7), (0.478, 0.008, 2.9), (0.487, -0.010, 4.4)):
            put(z0 + amp * np.sin(np.radians(PH) + f), 0.0044, "s_cord")
        q, nn = U.on(ring(np.array([[0.492]]), np.array([[62.0]]), np.array([[0.016]]))[0], 0.008); w = U.weights(q, 0.1)[0]; knot(pc, q[0], nn[0], w, 0.008, row="s_cord")
        z0 = np.full(n, 0.3745); q = ring(z0[None], PH[None], np.full((1, n), 0.0065))[0]; pc.ribbon(q, unit(q - q.mean(0)), body.weights(q), 0.010, 0.003, "s_cord", "strip", closed=True, flat=True, tag="leg_end")
    return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece("f_feet_fisher" + (".L" if sg > 0 else ".R")); dump = Piece("tmp"); up = lambda z: sstep(0.12, 0.30, z)

    def ease(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 0] * sg - 0.155, -(V[:, 1] + 0.03)); toe = sstep(-0.15, -0.20, V[:, 1]) * sstep(0.012, 0.035, z); crease = np.sin(z * 150 + 1.6 * np.sin(a + 0.5) + np.sin(a * 2)) * (0.6 + 0.4 * np.sin(a * 2 + 1)) * np.exp(-((z - 0.150) / 0.055) ** 2)
        return 0.002 + 0.0085 * up(z) + 0.004 * np.exp(-((z - 0.165) / 0.05) ** 2) + 0.006 * toe + 0.0034 * crease + 0.0014 * np.sin(z * 55 + 2 * np.sin(a)) * up(z)
    V, N, F = boot(dump, sg, 0.448, "bootl", "bootl", extra=ease); V = clear(V, 0.004); d = B.signed(body.bvh, V)[0]; W = body.weights(V); add_boxed(pc, V, F, "bootl", W, "boot"); U = Under(V, F, W)
    v = V[V[:, 2] < 0.022][:, :2]; h = v[ConvexHull(v).vertices]; c = (h.min(0) + h.max(0)) / 2; t = np.arange(72) / 72 * 2 * np.pi; D = np.column_stack([np.sin(t), -np.cos(t)]); r = (h - c) @ D.T; seg = np.vstack([h, h[:1]]); R = np.zeros(72)
    for i, dd in enumerate(D):                                                                  # radius of the hull along each direction
        n2 = np.array([-dd[1], dd[0]]); a = (seg - c) @ n2; b = (seg - c) @ dd
        for k in range(len(h)):
            if a[k] * a[k + 1] <= 0 and abs(a[k] - a[k + 1]) > 1e-12:
                x = b[k] + (b[k + 1] - b[k]) * a[k] / (a[k] - a[k + 1]); R[i] = max(R[i], x)
    R = gaussian_filter1d(R, 1.2, mode="wrap"); yy = c[1] + R * D[:, 1]; arch = np.exp(-((yy + 0.075) / 0.030) ** 2) * (D[:, 0] * sg < 0) * 0.008; rows = [(0.024, -0.006), (0.0215, 0.0045), (0.017, 0.0060), (0.0135, 0.0060), (0.012, 0.0045), (0.0105, 0.0058), (-0.003, 0.0058), (-0.0055, 0.0040), (-0.0056, -0.012), (-0.0056, -0.5)]
    P = np.array([np.column_stack([c + D * np.maximum((R - arch + o), 0.002)[:, None] if o > -0.4 else np.repeat(c[None], 72, 0) + D * 0.002, np.full(72, zz)]) for zz, o in rows]); notch = np.exp(-((P[..., 1] + 0.055) / 0.016) ** 4) * (P[..., 2] < 0.0); P[..., 2] += notch * 0.0045
    ws = body.weights(np.column_stack([P.reshape(-1, 3)[:, :2], np.full(P[..., 0].size, 0.012)])).reshape(P.shape[:2] + (NB,)); ws = gaussian_filter1d(ws, 1.5, axis=1, mode="wrap"); add_rings(pc, P, "bootl", ws, "sole", flip=True)
    ring = leg_ring(sg); nu = 60; ph = np.arange(nu) / nu * 360.0; prof = np.array([(0.415, 0.0120), (0.446, 0.0140), (0.4555, 0.0175), (0.4560, 0.0215), (0.448, 0.0250), (0.420, 0.0268), (0.380, 0.0290), (0.349, 0.0320), (0.3465, 0.0300), (0.352, 0.0265), (0.385, 0.0215)])
    PH = np.repeat(ph[None], len(prof), 0); Z = np.repeat(prof[:, :1], nu, 1) + 0.003 * np.sin(np.radians(PH) * 2 + sg) + 0.0018 * np.sin(np.radians(PH) * 5) * (prof[:, :1] < 0.36); O = np.repeat(prof[:, 1:], nu, 1) + 0.0016 * np.sin(np.radians(PH) * 3 + Z * 25) * (prof[:, 1:] > 0.02)
    Q = ring(Z, PH, O); wq = body.weights(Q.reshape(-1, 3)).reshape(Q.shape[:2] + (NB,)); add_rings(pc, Q, "bootl", wq, "cuff", flip=sg > 0)
    e = Q[7] + unit(Q[7] - Q[7].mean(0)) * 0.0004 + UP * 0.006; pc.ribbon(e, unit(Q[7] - Q[7].mean(0)), wq[7], 0.0095, 0.0024, "s_boot", "strip", closed=True, flat=True, tag="cuff_edge")
    line = lambda L, w=0.0085, row="s_boot", lift=0.0008, n=40: (lambda q, nn: pc.ribbon(q, nn, body.weights(q), w, 0.0026, row, "strip", flat=True, tag="seam"))(*U.on(gaussian_filter1d(spline(U.on(np.array(L) * np.array([sg, 1, 1]), 0.0)[0], n), 1.0, axis=0, mode="nearest"), lift))
    line([(0.120, -0.060, 0.022), (0.118, -0.070, 0.075), (0.124, -0.080, 0.125), (0.138, -0.088, 0.158), (0.160, -0.090, 0.170), (0.181, -0.084, 0.158), (0.196, -0.072, 0.125), (0.205, -0.062, 0.075), (0.212, -0.058, 0.022)]); line([(0.125, -0.030, 0.026), (0.128, -0.010, 0.070), (0.160, 0.022, 0.088), (0.190, -0.010, 0.070), (0.202, -0.030, 0.026)])
    line([(0.160, 0.030, 0.085), (0.157, 0.030, 0.16), (0.152, 0.045, 0.25), (0.146, 0.055, 0.36), (0.143, 0.050, 0.43)], 0.0150); return pc


# ================================================================ HANDS
def hands(sg):
    pc = Piece("f_hands_fisher" + (".L" if sg > 0 else ".R")); V, N, F, W = skin_layer(pc, "glovel", lambda v: v[:, 0] * sg > 0.60, [((0.612 * sg, 0, 0), (-sg, 0, 0))], 0.0030, 2, uv=None, under=False); U = Under(V, F, W); ring = _AT[sg][2]
    nv, nu = 14, 60; s = np.linspace(0, 1, nv)[:, None]; u = np.linspace(0, 1, nu)[None]; gap = 1.0 + 17.0 * sstep(0.45, 1.0, s) ** 1.2; PH = 300 + gap + (360 - 2 * gap) * u; X = 0.698 - 0.112 * s + 0.003 * np.sin(np.radians(PH) * 2) * s; off = 0.0058 + 0.0150 * s ** 1.25 + 0.0014 * np.sin(np.radians(PH) * 3 + s * 4) * s
    P = ring(X, PH, off); W = body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB); W = gaussian_filter1d(W, 1.0, axis=0, mode="nearest"); uv = np.dstack([u * 0.30 + 0 * s, s * 0.112 + 0 * u]) / 0.5; c = Cloth("glove_cuff", P, uv, "glovel", W); o = _AT[sg][3]; n = o(P.reshape(-1, 3)).reshape(P.shape); c.N = n; plate(pc, c, 0.0026)
    edge = np.concatenate([P[2:, 0], P[-1, 1:-1], P[2:, -1][::-1]]); en = np.concatenate([n[2:, 0], n[-1, 1:-1], n[2:, -1][::-1]]); ew = np.concatenate([W[2:, 0], W[-1, 1:-1], W[2:, -1][::-1]]); pc.ribbon(edge + en * 0.0004, en, ew, 0.0075, 0.0026, "s_boot", "strip", flat=True, tag="cuff_edge")
    q = ring(np.linspace(0.590, 0.698, 24)[None], np.full((1, 24), 20.0), (0.0058 + 0.0150 * np.linspace(0.96, 0, 24) ** 1.25 + 0.0008)[None])[0]; pc.ribbon(q, o(q), body.weights(q), 0.0070, 0.0024, "s_boot", "strip", flat=True, tag="seam")
    x = np.linspace(0.698, 0.765, 14); q = np.column_stack([x * sg, np.interp(x, [0.69, 0.77], [-0.060, -0.066]), np.full(14, 1.56)]); q, nn = U.on(q, 0.0006); pc.ribbon(q, nn, body.weights(q), 0.0055, 0.0020, "s_boot", "strip", flat=True, tag="seam")
    k = ring(np.array([[0.640]]), np.array([[300.0]]), np.array([[0.0150]]))[0]; w = body.weights(k)[0]; n0 = o(k)[0]; a = np.array([1.0, 0, 0]); b = np.cross(n0, a)
    for s_ in (1, -1):                                                                          # the slit's end is sewn with a cross
        pc.ribbon(k[0] + np.outer(np.linspace(-1, 1, 5), (a * 0.007 + b * 0.006 * s_)) + n0 * 0.0015, n0, w, 0.0024, 0.0024, "s_strap", "strip", seg=6, tag="stitch")
    return pc


# ================================================================ WAIST
def hang(th, z, off=0.004, leg=0.0):
    t = float(th); p = pol(np.array([t]), np.array([z]), np.array([float(Rj(t, z)) + off]))[0]; w = hipW(np.array([t]), np.array([z]))[0]; s = skirtW(np.array([t]), np.array([min(z, 0.95)]), 1 if np.sin(np.radians(t)) >= 0 else -1)[0]; return p, radial(np.array([t]))[0], w * (1 - leg) + s * leg


def strip_path(pc, P, O, W, width, thick, row="s_belt", taper=None):
    pc.ribbon(P, O, W, width, thick, row, "strip", seg=8, flat=True, taper=taper, tag="strap")


def satchel(pc, p, out, w, wd=0.128, H=0.158, D=0.050):
    L, o, S = frame(p, out, 0.19); a = np.arange(36) / 36 * 2 * np.pi; sq = lambda x, e: np.sign(x) * np.abs(x) ** e; h = np.array([0, 0.004, 0.014, 0.05, 0.10, 0.135, 0.150, 0.157, 0.158]); sw = np.array([0.55, 0.90, 0.97, 0.99, 1.0, 1.0, 0.95, 0.80, 0.02]); sd = np.array([0.30, 0.62, 0.80, 0.95, 1.0, 0.98, 0.85, 0.55, 0.02])
    P = np.array([L(sq(np.sin(a), 0.42) * wd / 2 * x, np.full(36, k) + 0.005 * (1 - np.abs(np.sin(a))) * (k > 0.14), D / 2 - sq(np.cos(a), 0.55) * D / 2 * y) for k, x, y in zip(h, sw, sd)]); add_rings(pc, P, "bagl", w, "satchel", flip=True)
    t = np.linspace(0, 1, 22); d = np.interp(t, [0, 0.10, 0.22, 0.32, 0.45, 1], [0.004, 0.012, 0.036, 0.052, 0.0575, 0.0600]); hh = np.interp(t, [0, 0.10, 0.22, 0.32, 0.45, 1], [0.010, -0.004, -0.005, 0.004, 0.022, 0.098]); d, hh = gaussian_filter1d(d, 1.0, mode="nearest"), gaussian_filter1d(hh, 1.0, mode="nearest")
    hw = (wd / 2 + 0.0045) * np.where(hh > 0.070, np.sqrt(np.clip(1 - ((hh - 0.070) / 0.0315) ** 2, 0, 1)) * 0.42 + 0.58, 1.0) * np.interp(t, [0, 0.3], [0.94, 1.0]); u = np.linspace(-1, 1, 17); G = L(hw[:, None] * u[None], hh[:, None] + 0.004 * (np.abs(u[None]) ** 3) * (t[:, None] > 0.3) * -1, d[:, None] - 0.005 * np.abs(u[None]) ** 4)
    c = Cloth("flap", G, np.dstack([0.5 * hw[:, None] * u[None], np.repeat(t[:, None] * 0.16, 17, 1)]) / 0.5, "bagl", np.broadcast_to(w, G.shape[:2] + (NB,)).copy()); g = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))); g = g * np.sign((g[-3, 8] * o).sum()); c.N = g; plate(pc, c, 0.0032)
    e = np.concatenate([G[8:, 0], G[-1, 1:-1], G[8:, -1][::-1]]); en = np.concatenate([g[8:, 0], g[-1, 1:-1], g[8:, -1][::-1]]); pc.ribbon(e + en * 0.0004 , en, w, 0.0068, 0.0024, "s_boot", "strip", flat=True, tag="stitch")
    k = np.linspace(0.045, 0.138, 12); q = L(0 * k, k, np.interp(k, [0.045, 0.10, 0.106, 0.138], [0.0600, 0.0625, 0.0575, 0.0535])); strip_path(pc, q, o, w, 0.0165, 0.0032, "s_strap", [1] * 8 + [0.95, 0.5]); buckle(pc, L(0.0, 0.112, 0.0580), o, DOWN, w, 0.0185)
    for s in (-1, 1):                                                                           # two loops up to the belt, and the side strings
        z = np.linspace(1.190, 1.066, 12); t = np.full(12, float(angle_of(p[None])[0]) + s * 11.0); q = pol(t, z, Rj(t, z) + 0.0135 - 0.010 * sstep(1.10, 1.07, z)); strip_path(pc, q, o, w, 0.0165, 0.0034, "s_strap")
        q = L(np.full(6, (wd / 2 + 0.003) * s), np.linspace(0.10, 0.185, 6), np.full(6, D * 0.45)); rope(pc, q, o, w, 0.0018, "s_cord", seg=5); knot(pc, q[-1], o, w, 0.0034, row="s_cord")


def needle(pc, p, out, w):
    """netting needle: a slim wooden shuttle with an eye, wound lengthwise with cord, in a leather loop"""
    L, o, S = frame(p, out, 0.30); H = 0.205; h = np.linspace(0, 1, 30); half = 0.0170 * np.interp(h, [0, 0.06, 0.18, 0.40, 0.80, 0.90, 1.0], [0.02, 0.42, 0.90, 1.0, 1.0, 0.80, 0.42])
    for s in (1, -1):
        pc.ribbon(L(s * half, h * H, np.full(30, 0.011)), o, w, 0.0085, 0.0072, "wood", "wood", seg=8, flat=True, tag="needle", taper=[0.7, 1, 1, 1, 1, 1, 1, 0.8, 0.25])
    q = L(np.linspace(-0.015, 0.015, 7), np.full(7, H * 0.86) - 0.010 * np.cos(np.linspace(-1.5, 1.5, 7)), np.full(7, 0.011)); pc.ribbon(q, o, w, 0.0100, 0.0070, "wood", "wood", seg=8, flat=True, tag="needle")
    q = L(np.zeros(8), np.linspace(0.24, 0.50, 8) * H, np.full(8, 0.011)); pc.ribbon(q, o, w, 0.0062, 0.0060, "wood", "wood", seg=8, flat=True, tag="needle", taper=[0.4, 0.9, 1, 1, 1, 1, 1, 1])
    for i in range(6):
        s = (i - 2.5) * 0.0043; q = L(np.full(12, s) * np.interp(np.linspace(0, 1, 12), [0, 0.15, 1], [0.5, 1, 1]), np.linspace(0.27, 0.875, 12) * H, 0.0150 + 0.0035 * np.sin(np.linspace(0, np.pi, 12)) + 0.0010 * (i % 2)); rope(pc, q, o, w, 0.0023, seg=6)
    a = np.arange(28) / 28 * 2 * np.pi; sq = lambda x: np.sign(x) * np.abs(x) ** 0.5; P = np.array([L(sq(np.sin(a)) * (0.0235 + b), np.full(28, k), 0.0115 - sq(np.cos(a)) * (0.0115 + b)) for k, b in ((0.100, 0.0), (0.099, 0.0020), (0.103, 0.0022), (0.150, 0.0022), (0.154, 0.0020), (0.153, 0.0))]); add_rings(pc, P, "bagl", w, "loop", flip=True)
    for k in (0.104, 0.149):
        pc.ribbon(L(sq(np.sin(a)) * 0.0262, np.full(28, k), 0.0115 - sq(np.cos(a)) * 0.0142), unit(L(np.sin(a), 0 * a, -np.cos(a)) - L(0 * a, 0 * a, 0 * a)), w, 0.0060, 0.0022, "s_boot", "strip", closed=True, flat=True, tag="stitch")
    q = L(np.zeros(8), np.linspace(-0.055, -0.004, 8), np.linspace(0.004, 0.0125, 8)); strip_path(pc, q, o, w, 0.0130, 0.0030, "s_strap"); pc.torus(L(0.0, 0.0, 0.0125), S, 0.0080, 0.0016, w, seg=14, ring=6, row="plain")


def hook(pc, L, o, w, s0, h0, length, gape, side, r=0.0021, d=0.010):
    """fish hook: ring, shank, bend, barbed point"""
    a = np.linspace(0, np.pi * 1.12, 16); R = gape / 2; s = np.concatenate([np.zeros(6), R - R * np.cos(a), [2 * R * 0.99] * 3]); h = np.concatenate([np.linspace(0, length - R, 6), length - R + R * np.sin(a), length - R - np.array([0.010, 0.018, 0.026])]); keep = np.r_[0:20, 22:25]; s, h = s[keep], h[keep]
    pc.ribbon(L(s0 + side * s, h0 + h, np.full(len(s), d)), o, w, 2 * r, 2 * r, "iron", "steel", seg=8, tag="hook", taper=[1] * 10 + [0.9, 0.7, 0.12]); e = -2; b = L(np.array([s0 + side * s[e], s0 + side * (s[e] - 0.007)]), np.array([h0 + h[e] - 0.004, h0 + h[e] + 0.010]), np.array([d, d])); b = np.linspace(b[0], b[1], 4); pc.ribbon(b, o, w, 1.6 * r, 1.6 * r, "iron", "steel", seg=6, tag="barb", taper=[1, 0.8, 0.15]); pc.torus(L(np.array(s0), np.array(h0 - 0.004), np.array(d)), np.cross(UP, o), 0.0042, 0.0013, w, seg=12, ring=6)


def waist():
    pc = Piece("f_waist_fisher"); at = belt(pc, 1.166, 0.036, 0.0052, 0.0050, Rj, "s_belt", "strip", buckle_th=-6.0, buckle_size=1.12, tongue=0.165, tongue_th=23.0, clear=0.028, loops=(), tip=False)
    zz = np.linspace(1.1847, 0.9837, 26); ra = np.maximum.accumulate(skirtR(np.full(26, 23.0), zz) + 0.028)[-1]; z = np.linspace(1.018, 0.977, 8); t = np.full(8, 23.0); strip_ = pol(t, z, np.full(8, ra + 0.0008)); pc.ribbon(strip_, radial(t), np.repeat(skirtW(np.array([23.0]), np.array([1.0]), 1), 8, 0), 0.0325, 0.0062, "plain", flat=True, tag="tip", taper=[1, 1, 1, 1, 0.98, 0.78, 0.45, 0.08])
    slant = PchipInterpolator([-180, -130, -98, -70, -35, 0, 40, 72, 100, 130, 180], [1.113, 1.133, 1.125, 1.092, 1.103, 1.122, 1.145, 1.150, 1.110, 1.094, 1.113]); f = lambda t: slant(wrap180(t)); belt(pc, f, 0.025, 0.0040, 0.0030, Rj, "s_strap", "strip", buckle_th=None)
    for th in (-38, 38, 118, -118):                                                             # leather loops that hold the belt
        z = np.linspace(1.138, 1.194, 9); r = Rj(np.full(9, float(th)), z) + 0.0115 - 0.006 * np.abs(np.linspace(-1, 1, 9)) ** 6; strip_path(pc, pol(np.full(9, float(th)), z, r), radial(np.full(9, float(th))), hipW(np.full(9, float(th)), z), 0.0150, 0.0030, "s_strap")
    for z0, a0, a1, o in ((1.1945, 70, 292, 0.0080), (1.2040, 78, 284, 0.0100)):                # rope round the back, its ends under the belt
        t = np.linspace(a0, a1, 80); k = np.minimum(sstep(a0, a0 + 14, t), sstep(a1, a1 - 14, t)); z = 1.160 + (z0 - 1.160) * k + 0.0015 * np.sin(t * 0.09); rope(pc, pol(t, z, Rj(t, z) + 0.002 + o * k), radial(t), hipW(t, z), 0.0052)
    # rope hanging behind on her right: from the turns down to a big knot, on to the satchel; two tails
    p, o, w = hang(-141, 1.085, 0.016, 0.0); t = np.linspace(172, 219, 18); u = np.linspace(0, 1, 18); z = 1.196 - 0.111 * u - 0.012 * np.sin(np.pi * u); rope(pc, pol(t, z, Rj(t, z) + 0.013 + 0.004 * u), radial(t), hipW(t, z), 0.0048); t = np.linspace(219, 254, 14); u = np.linspace(0, 1, 14); z = 1.085 - 0.012 * u - 0.020 * np.sin(np.pi * u); rope(pc, pol(t, z, Rj(t, z) + 0.016 - 0.006 * u), radial(t), hipW(t, z), 0.0048)
    knot(pc, p + o * 0.004, o, w, 0.0140); wl = hang(-141, 1.0, 0.0, 0.35)[2]; ramp_ = lambda n: np.linspace(0, 1, n)[:, None]
    P1 = np.array([hang(-141 + 4 * np.sin(k * 3), 1.080 - 0.080 * k, 0.013)[0] for k in np.linspace(0, 1, 12)]); P2 = np.array([hang(-141 - 6 * np.sin(k * 3), 1.080 - 0.080 * k, 0.013)[0] for k in np.linspace(0, 1, 12)]); WW = w * (1 - ramp_(12)) + wl * ramp_(12)
    rope(pc, P1, o, WW, 0.0042); rope(pc, P2, o, WW, 0.0042); e = hang(-141, 0.995, 0.013)[0]; knot(pc, e, o, wl, 0.0095); knot(pc, e + DOWN * 0.016, o, wl, 0.0085); tail(pc, e + DOWN * 0.020, o, wl, 0.055, 0.0040)
    # front, her right: rope loop with a coil knot and the fish hooks
    th = -27.0; p, o, w = hang(th, 1.190, 0.013, 0.0); _p, _o, wl = hang(th, 1.0, 0.0, 0.8); n = 16; k = np.linspace(0, 1, n); z = 1.194 - 0.112 * k; q = pol(np.full(n, th) + 1.2 * np.sin(k * 5), z, np.maximum.accumulate(Rj(np.full(n, th), z) + 0.0125 - 0.003 * k)); g = sstep(0.25, 1, k)[:, None]; rope(pc, q, o, w * (1 - g) + wl * g, 0.0048)
    base = q[-1]; L, o, S = frame(base, o, 0.5)
    for i in range(5):
        a = np.arange(16) / 16 * 2 * np.pi; c = L(np.cos(a) * 0.0088, np.full(16, 0.0065 * i) + 0.0016 * np.cos(a), np.sin(a) * 0.0080); pc.ribbon(c, unit(c - c.mean(0)), wl, 0.0072, 0.0072, "s_rope", "strip", seg=6, closed=True, tag="coil")
    for s, h1 in ((-1, 0.074), (1, 0.066)):
        k = np.linspace(0, 1, 8); rope(pc, L(s * 0.012 * np.sin(k * 2.0), 0.030 + (h1 - 0.030) * k, 0.003 + 0.004 * k), o, wl, 0.0030, seg=6)
    hook(pc, L, o, wl, -0.0115, 0.076, 0.078, 0.034, -1); hook(pc, L, o, wl, 0.0110, 0.070, 0.056, 0.024, 1, 0.0018)
    satchel(pc, *hang(-66, 1.088, 0.0085, 0.40)); needle(pc, *hang(45, 1.090, 0.0085, 0.62)); p, o, w = hang(80, 1.076, 0.006, 0.16); sack(pc, p, o, w, 0.142, 0.142, 0.084, 0.29, "sackc", tie=None)
    a = np.arange(24) / 24 * 2 * np.pi; S = np.cross(UP, o); c = p + o * 0.084 * 0.42
    for dz in (-0.004, 0.0035):
        q = c + (S * np.cos(a)[:, None] + o * np.sin(a)[:, None] * 0.62) * 0.0215 + UP * dz; rope(pc, q, unit(q - q.mean(0)), w, 0.0036, closed=True, seg=6)
    tail(pc, c + o * 0.014 + S * 0.004, unit(o + S * 0.4), w, 0.040, 0.0028, 0.006); q = np.linspace(c + UP * 0.002 - o * 0.012, hang(80, 1.150, 0.007)[0], 8); rope(pc, q, o, w, 0.0034, seg=6)
    # the sack hangs from the belt by a short leather loop: over both belts, its lower end tied in with the neck of the sack
    b = c + o * 0.0150 + UP * 0.002; z = np.array([1.198, 1.196, 1.186, 1.166, 1.146, 1.130]); q = pol(np.full(6, 80.0), z, Rj(np.full(6, 80.0), z) + np.array([0.0030, 0.0110, 0.0165, 0.0175, 0.0175, 0.0165])); q = spline(np.vstack([q, 0.5 * (q[-1] + b) + o * 0.003, b, b + DOWN * 0.020 + o * 0.004]), 22)
    q = np.column_stack([gaussian_filter1d(q[:, k], 0.8, mode="nearest") for k in range(3)]); g = sstep(1.15, 1.09, q[:, 2])[:, None]; strip_path(pc, q, o, hipW(np.full(22, 80.0), np.clip(q[:, 2], 1.10, None)) * (1 - g) + w * g, 0.0200, 0.0034, "s_strap", [1] * 20 + [0.9, 0.6]); return pc


# ================================================================ BACK: the net
def back():
    pc = Piece("f_back_fisher"); j = jacket(); pc.trim = "strip"; keep_ = ROW["cord"], ROW["rope"]; ROW["cord"] = ROW["rope"] = ROW["s_rope"]      # beads always ask for the trim sheet, whose cord is blue
    K = [((0.100, 1.470, "f"), (0.158, 1.300, "f")), ((0.108, 1.505, "f"), (0.190, 1.395, "f")), ((0.112, -0.075, 1.572), (0.272, -0.075, 1.500)), ((0.112, -0.022, 1.606), (0.318, -0.022, 1.560)), ((0.104, 0.030, 1.580), (0.292, 0.026, 1.500)),
        ((0.082, 1.525, "b"), (0.190, 1.395, "b")), ((0.040, 1.455, "b"), (0.140, 1.315, "b")), ((-0.012, 1.375, "b"), (0.080, 1.250, "b")), ((-0.070, 1.300, "b"), (0.010, 1.222, "b")), ((-0.122, 1.250, "b"), (-0.065, 1.214, "b")), ((-0.150, -0.040, 1.238), (-0.142, -0.020, 1.214))]
    E = np.array([[j.pts([a])[0], j.pts([b])[0]] for a, b in K]); n, m = 130, 34; t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E.mean(1), axis=0), axis=1))]); G = PchipInterpolator(t, E.reshape(len(E), 6), axis=0)(np.linspace(0, t[-1], n)).reshape(n, 2, 3); s = np.linspace(0, 1, m)[None, :, None]; P = G[:, :1] * (1 - s) + G[:, 1:] * s
    lift = 0.0085; P, _n = j.on(P, lift, P[..., 0] < -0.085)
    for _ in range(12):
        P, _n = j.on(P, lift, False); Q = P.copy(); Q[1:-1, 1:-1] = 0.4 * P[1:-1, 1:-1] + 0.15 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]); Q[1:-1, [0, -1]] = 0.5 * P[1:-1, [0, -1]] + 0.25 * (P[:-2, [0, -1]] + P[2:, [0, -1]]); P = Q
    P, nn = j.on(P, lift - 0.0035 * sstep(-0.07, -0.12, P[..., 0]), P[..., 0] < -0.115); W = j.weights(P, 2.5); X = P.transpose(1, 0, 2); c = Cloth("net", X, np.zeros((m, n, 2)), "strip", W.transpose(1, 0, 2)); c.N = nn.transpose(1, 0, 2); c.hidden = True
    net(pc, c, mesh=0.0235, r=0.0018, knot=2.0, border=0.0, lift=0.0, slack=0.16, row="s_rope", mat="strip", seed=5)
    e, en, ew = P[:, -1], nn[:, -1], W[:, -1]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]); rng = np.random.default_rng(4); rope(pc, e, en, ew, 0.0020, seg=5)
    for x in np.arange(0.01, L[-1] - 0.03, 0.0225):                                             # cut meshes along the free edge: a knot and a loose end
        i = int(np.argmin(np.abs(L - x))); d = unit(P[i, -1] - P[i, -4]); d = unit(0.75 * d + 0.45 * DOWN * float(abs(en[i][2]) < 0.8)); ln = rng.uniform(0.012, 0.026); q = e[i] + d * (np.linspace(0, 1, 5) * ln)[:, None]; q, _x = j.on(q, 0.0045, False); rope(pc, q, en[i], ew[i], 0.0017, seg=5); pc.bead(e[i], d, 0.0038, 0.0042, ew[i], "rope"); pc.bead(q[-1], d, 0.0028, 0.0034, ew[i], "rope")
    fr = j.pts([(-0.150, -0.075, 1.243), (-0.120, 1.250, "f"), (-0.055, 1.290, "f"), (0.012, 1.358, "f"), (0.062, 1.420, "f"), (0.100, 1.480, "f")]); up = P[::3, 0]; k = np.linalg.norm(up - fr[-1], axis=1).argmin(); C = np.vstack([fr[:-1], up[max(k, 4):]]); C = spline(C, 200, True); near = lambda q: 0.0135 - 0.0055 * sstep(-0.07, -0.12, q[:, 0]); C, cn = j.on(C, near(C), C[:, 0] < -0.10); C, cn = j.taut(C, near, 25, True); C, cn = j.on(C, near(C), C[:, 0] < -0.115); wc = j.weights(C, 2.0); rope(pc, C, cn, wc, 0.0052, closed=True)
    i = int(np.argmin(np.linalg.norm(C - (P[8, 0]), axis=1))); knot(pc, C[i] + cn[i] * 0.002, cn[i], wc[i], 0.0125, C[i + 1] - C[i])
    f = np.where(C[:, 1] < -0.06)[0]; i = f[np.argmin(np.abs(C[f, 0] - 0.040))]; knot(pc, C[i] + cn[i] * 0.004, cn[i], wc[i], 0.0125, C[(i + 1) % 200] - C[i])
    for dx, ln in ((-0.006, 0.085), (0.010, 0.055)):
        u = np.linspace(0, 1, 9)[:, None]; q = C[i] + cn[i] * 0.006 + np.array([dx, 0, 0]) * (0.6 + u) + DOWN * (0.008 + ln * u); q, _x = j.on(q, 0.0150, False); w = j.weights(q, 1.5); rope(pc, q, cn[i], w, 0.0042); knot(pc, q[-1], cn[i], w[-1], 0.0078)
    ROW["cord"], ROW["rope"] = keep_
    # the leather strap over her right shoulder: both ends sewn round the net's rope, one on the chest, one on the back
    kn = lambda p: int(np.argmin(np.linalg.norm(C - p, axis=1))); i0, i1 = kn(j.pts([(0.004, 1.350, "f")])[0]), kn(j.pts([(0.006, 1.405, "b")])[0]); o0, o1 = cn[i0], cn[i1]
    K = np.vstack([C[i0] + o0 * 0.0085, j.pts([(-0.040, 1.415, "f"), (-0.082, 1.495, "f"), (-0.112, 1.560, "f"), (-0.123, 0.000, 1.605), (-0.108, 1.560, "b"), (-0.062, 1.490, "b")]), C[i1] + o1 * 0.0085]); lay = lambda q: 0.0050 + 0.0055 * sstep(-0.02, -0.07, q[:, 1])
    A, na = j.taut(spline(K, 70), lay, 22); A[[0, -1]] = K[[0, -1]]; A[1:-1] = gaussian_filter1d(A, 1.5, axis=0, mode="nearest")[1:-1]; na = unit(gaussian_filter1d(na, 2.0, axis=0, mode="nearest")); wa = j.weights(A, 2.0); wa[:6] = wa[:6] + (wc[i0] - wa[:6]) * np.linspace(1, 0, 6)[:, None]; wa[-6:] = wa[-6:] + (wc[i1] - wa[-6:]) * np.linspace(0, 1, 6)[:, None]
    strip_path(pc, A, na, wa, 0.0230, 0.0034, "s_belt")
    for i, o, e, f, w in ((i0, o0, A[0], A[4], wc[i0]), (i1, o1, A[-1], A[-5], wc[i1])):                # the end turned round the rope, and the seam that holds it
        d = f - e; d = unit(d - (d @ o) * o); a = np.arange(16) / 16 * 2 * np.pi; r = o * np.cos(a)[:, None] + d * np.sin(a)[:, None]; pc.ribbon(C[i] + r * 0.0080, r, w, 0.0230, 0.0034, "s_belt", "strip", seg=8, closed=True, flat=True, tag="strap_end")
        s = np.cross(o, d); m = e + d * 0.0200 + o * 0.0022; pc.ribbon(m + s * np.linspace(-0.0095, 0.0095, 5)[:, None], o, w, 0.0060, 0.0024, "s_boot", "strip", flat=True, tag="stitch")
    i = 12; buckle(pc, A[i] + na[i] * 0.002, na[i], A[i - 1] - A[i], wa[i], 0.0245)
    return pc


# ================================================================ HEAD: the male fisherman's hat (outfits/fisherman_m.py, head()), refitted to her head; own copies of its two sheets
def head():
    pc = Piece("f_head_fisher"); pc.trim = "hatt"; H = bone(Head=1.0); k = 0.93; brim = lambda th: k * np.interp(np.abs(wrap180(th)), [0, 45, 95, 145, 180], [0.074, 0.084, 0.096, 0.110, 0.120])
    c = hat(pc, z=1.814, crown=0.112, brim=brim, taper=0.84, flat=0.22, droop=0.72, curl=0.006, tilt=10.0, clear=0.0070, wave=0.0078, thick=0.0046, mat="hatl", band_row=None, ringed=False, edge="strap"); ib = 13 if not FAST else 9; nr, nu = c.P.shape[:2]
    for q in range(6):                                                                          # six panels, their seams and the button on top
        i = int((q + 0.5) * nu / 6) % nu; pc.ribbon(c.P[ib:nr - 1, i] + c.N[ib:nr - 1, i] * 0.0012, c.N[ib:nr - 1, i], H, 0.0063, 0.0025, "strap", seg=5, flat=True, tag="crown_seam")
    a, n = c.P[-1].mean(0), unit(c.N[-1].mean(0)); lathe(pc, a - n * 0.001, n, smooth_prof([(0.0, 0.001), (0.002, 0.011), (0.006, 0.010), (0.008, 0.001)], 8), H, "hatl", seg=12, tag="crown_btn")
    for i in (max(2, ib // 3), max(4, (2 * ib) // 3)):                                          # two sewn rings on the brim
        pc.ribbon(c.P[i] + c.N[i] * 0.0010, c.N[i], H, 0.0053, 0.0019, "strap", seg=5, closed=True, flat=True, tag="brim_stitch")
    for i, wd in ((0, 0.0130), (1, 0.0110)):                                                    # rope band, its knot and two tails
        pc.ribbon(c.P[ib + i] + c.N[ib + i] * 0.0032, c.N[ib + i], H, wd, wd * 0.88, "rope", closed=True, tag="hat_rope")
    i = int(0.76 * nu) % nu; n = c.N[ib, i]; p = c.P[ib, i] + n * 0.009; s = unit(np.cross(UP, n))
    for h, t in ((-0.55, 0.35), (0.0, -0.45), (0.55, 0.30)):
        o = unit(n); a = unit(s - (s @ o) * o); b = np.cross(o, a); u = np.arange(18) / 18 * 2 * np.pi; r = 0.0105; q = p + a * h * r + b * (np.cos(u) * r)[:, None] + o * (np.sin(u) * r * 0.85)[:, None] + a * (np.cos(u) * r * t)[:, None]; pc.ribbon(q, unit(q - p), H, r * 0.85, r * 0.85, "rope", seg=6, closed=True, tag="knot")
    u = np.linspace(0, 1, 7)[:, None]
    for g, ln in ((-1, 0.040), (1, 0.030)):
        pc.ribbon(p + s * (g * 0.014 * u) + DOWN * (ln * u) + n * (0.004 + 0.010 * u), n, H, 0.0070, 0.0070, "rope", seg=5, tag="rope")
    for f, g in ((0.40, -1), (0.60, 1)):                                                        # two iron fish hooks in the rope
        i = int(f * nu) % nu; o = c.N[ib + 1, i]; p = c.P[ib + 1, i] + o * 0.009; s = unit(np.cross(UP, o)); a = np.linspace(0, np.pi * 1.15, 14); r = 0.0102; x = np.concatenate([np.zeros(5), r - r * np.cos(a), [2 * r * 0.96, 2 * r * 0.88]]); z = np.concatenate([np.linspace(0.018, -0.012, 5), -0.012 - r * np.sin(a), [-0.006, 0.0]])
        pc.ribbon(p + s * (g * x)[:, None] + UP * z[:, None] + o * 0.004, o, H, 0.0030, 0.0030, "plain", seg=6, taper=[1] * 15 + [0.7, 0.2], tag="fishhook"); pc.torus(p + UP * 0.020 + o * 0.004, s, 0.0038, 0.0012, H, seg=10, ring=5, tag="hook_eye")
    i = int(0.32 * nu) % nu; o = c.N[ib, i]; lathe(pc, c.P[ib, i] + o * 0.012 + UP * 0.018, DOWN + o * 0.25, smooth_prof([(0.0, 0.001), (0.004, 0.009), (0.016, 0.010), (0.028, 0.008), (0.032, 0.001)], 10), H, "trim", seg=10, out=o, tag="hat_bobber")
    for g in (1, -1):                                                                           # loose chin cords beside the jaw
        u = np.linspace(0, 1, 14); f = sstep(0.35, 0.90, u)[:, None]; P = np.column_stack([g * (0.099 + 0.008 * u), -0.066 - 0.006 * np.sin(np.pi * u), 1.796 - 0.180 * u]); pc.ribbon(P, np.array([g, -0.3, 0.0]), H * (1 - f) + bone(Neck=0.6, Spine2=0.4) * f, 0.0042, 0.0036, "cord", seg=5, tag="chin_cord")
    return pc


run("fisher", [("head", head), ("back", back)], ["trim", "strip", "wood", "steel", "hatl", "hatt"])
