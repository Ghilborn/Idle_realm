"""Mesh building blocks for the farm crops (farm_hd.py): vectorised numpy geometry gathered per material and turned
into Blender objects in one go, so a field of thousands of stems, leaves and grains builds in seconds.

    B = Batches()
    B.tubes("straw", P, R, col, sides=4)          N tubes along polylines P (N, K, 3), radii R (N, K), colours (N, K, 3)
    B.ribbons("leaf", P, W, side, col, fold)      N leaf blades: 3 vertices across, a midrib fold
    B.inst("leaf", tpl, M, T, S, tint)            N copies of a template (rotation M (N, 3, 3), position T, scale S)
    B.build()                                     -> Blender objects, one per material (Col = linear vertex colour)

Templates (unit size, length along +x, width along y, face normal +z): leaf(shape), sphere(nu, nv), rock(), ...
Colours are linear RGB.
"""
import math

import numpy as np


def lin(h):
    """sRGB hex -> linear RGB."""
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def frames(f, up=None):
    """Rotation matrices (N, 3, 3) whose x axis is f and whose z axis leans to `up` (default world z)."""
    x = unit(np.asarray(f, np.float64))
    u = np.broadcast_to(np.array([0.0, 0.0, 1.0]) if up is None else np.asarray(up, np.float64), x.shape)
    y = np.cross(u, x)
    bad = np.linalg.norm(y, axis=-1) < 1e-6
    if bad.any():
        y[bad] = np.cross(np.array([1.0, 0.0, 0.0]), x[bad])
    y = unit(y)
    z = np.cross(x, y)
    return np.stack([x, y, z], axis=-1)


def rot_z(a):
    a = np.asarray(a, np.float64)
    c, s = np.cos(a), np.sin(a)
    M = np.zeros(a.shape + (3, 3))
    M[..., 0, 0], M[..., 0, 1], M[..., 1, 0], M[..., 1, 1], M[..., 2, 2] = c, -s, s, c, 1
    return M


def rot_axis(axis, a):
    """Rodrigues rotation matrices (N, 3, 3)."""
    k = unit(np.asarray(axis, np.float64))
    a = np.asarray(a, np.float64)[..., None, None]
    K = np.zeros(k.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2] = -k[..., 2], k[..., 1]
    K[..., 1, 0], K[..., 1, 2] = k[..., 2], -k[..., 0]
    K[..., 2, 0], K[..., 2, 1] = -k[..., 1], k[..., 0]
    I = np.eye(3)
    return I + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


# ---------------------------------------------------------------------------------------------------------------
# Templates: (V (n, 3), Q quads (m, 4), T tris (t, 3), C vertex colour factor (n, 3))
# ---------------------------------------------------------------------------------------------------------------
class Tpl:
    """U: the leaf surface coordinates per vertex (u along the leaf 0..1, v across it -1..1, k = 1 on a leaf, 0
    elsewhere), which the leaf material draws its midrib, side veins and rim from (farm_hd_render)."""
    def __init__(self, V, Q=None, T=None, C=None, U=None):
        self.V = np.asarray(V, np.float64)
        self.Q = np.zeros((0, 4), np.int64) if Q is None else np.asarray(Q, np.int64)
        self.T = np.zeros((0, 3), np.int64) if T is None else np.asarray(T, np.int64)
        self.C = np.ones_like(self.V) if C is None else np.asarray(C, np.float64)
        self.U = np.zeros_like(self.V) if U is None else np.asarray(U, np.float64)


def grid_quads(nu, nv, o=0):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a = o + i * nv + j
    return np.stack([a, a + nv, a + nv + 1, a + 1], -1).reshape(-1, 4)


def leaf(shape="ovate", nu=7, nv=5, droop=0.25, fold=0.12, curl=0.0, serr=0.0, seed=0, veins=0.0, tears=0):
    """A leaf blade 1 long (x), width from the shape's profile (y), bent down along its length (droop), folded up
    along the midrib (fold), tips curled (curl). Colour factor: darker at the base, a lighter midrib."""
    prof = {
        "ovate": lambda t: 0.62 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 0.9,
        "lance": lambda t: 0.28 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.7),
        "narrow": lambda t: 0.11 * (1 - t) ** 0.6 * np.clip(t * 6, 0, 1),
        "blade": lambda t: 0.09 * (1 - t ** 1.6) * np.clip(t * 8, 0, 1) + 0.01,
        "broad": lambda t: 0.85 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.65) ** 0.8,
        "heart": lambda t: 0.8 * np.sin(np.pi * np.clip(0.08 + 0.92 * t, 0, 1) ** 0.75) ** 0.7,
        "oblong": lambda t: 0.34 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.22,
        "paddle": lambda t: 0.66 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.85) ** 0.55,
    }[shape]
    t = np.linspace(0, 1, nu)
    s = np.linspace(-1, 1, nv)
    T, S = np.meshgrid(t, s, indexing="ij")
    w = prof(T)
    if serr:
        w = w * (1 + serr * np.sign(np.sin(T * 40 + seed)) * (np.abs(S) > 0.9))
    x = T
    y = S * w * 0.5
    z = -droop * T ** 2 + fold * np.abs(S) * w + curl * np.abs(S) ** 3 * w
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    shade = (0.78 + 0.22 * T) * (1.0 + 0.18 * (np.abs(S) < 0.3))
    if veins:   # fine side veins running out from the midrib (banana, skunk cabbage): light and dark stripes
        shade = shade * (1 + veins * np.sin(T * 70 + np.abs(S) * 6))
    C = np.repeat(shade.reshape(-1, 1), 3, 1)
    Q = grid_quads(nu, nv)
    if tears:   # wind tears: slots cut in from the edge towards the midrib
        R = np.random.default_rng(seed + 11)
        i = np.arange(nu - 1).repeat(nv - 1)
        j = np.tile(np.arange(nv - 1), nu - 1)
        drop = np.zeros(len(Q), bool)
        for k in range(tears):
            ti = R.integers(2, nu - 3)
            side = R.integers(2)
            depth = R.integers(1, (nv - 1) // 2)
            cols = np.arange(depth) if side == 0 else np.arange(nv - 1 - depth, nv - 1)
            drop |= (i == ti) & np.isin(j, cols)
        Q = Q[~drop]
    U = np.stack([T, S, np.ones_like(T)], -1).reshape(-1, 3)
    return Tpl(V, Q, None, C, U)


def lobed(n_lobes=3, depth=0.45, rings=6, n_ang=None, droop=0.15, cup=0.12, spread=1.0):
    """A palmate leaf (hops 3 lobes, grape and cotton 5): a fan of `n_ang` spokes, radius 1 at the lobe tips, notched
    between them; the stalk at the origin, the leaf along +x."""
    n_ang = n_ang or n_lobes * 6 + 1
    a = np.linspace(-spread * np.pi * 0.78, spread * np.pi * 0.78, n_ang)
    lob = np.abs(np.cos(a * n_lobes / (2 * 0.78 * spread)))
    R = (1 - depth) + depth * lob ** 1.8       # pointed lobes (hops, grapes, cotton)
    R *= 0.75 + 0.25 * np.cos(a * 0.5)
    r = np.linspace(0, 1, rings + 1)[1:]
    RR = r[:, None] * R[None, :]
    x = 0.45 + RR * np.cos(a)[None, :] * 0.55
    y = RR * np.sin(a)[None, :] * 0.55
    z = -droop * (x ** 2) + cup * RR
    V = np.concatenate([[[0.45, 0.0, 0.0]], np.stack([x, y, z], -1).reshape(-1, 3)])
    Q = []
    for i in range(rings - 1):
        for j in range(n_ang - 1):
            a0 = 1 + i * n_ang + j
            Q.append([a0, a0 + 1, a0 + n_ang + 1, a0 + n_ang])
    T = [[0, 1 + j + 1, 1 + j] for j in range(n_ang - 1)]
    # lighter main veins out to each lobe's tip, darker blade between, a little lighter at the rim
    vein = np.tile(lob ** 14, rings)
    sh = np.concatenate([[0.8], np.repeat(0.84 + 0.14 * r, n_ang) * (1 + 0.16 * vein) * (0.94 + 0.06 * np.tile(np.abs(np.sin(a * 23)), rings))])
    # leaf coordinates: along = the radius, across = the distance from the nearest main vein (0 on it, 1 at a notch)
    va = 1 - lob
    U = np.concatenate([[[0.0, 0.0, 1.0]], np.stack([np.repeat(r, n_ang), np.tile(va, rings), np.ones(rings * n_ang)], -1)])
    return Tpl(V, Q, T, np.repeat(sh[:, None], 3, 1), U)


def sphere(nu=8, nv=6, squash=1.0, dimple=0.0, blush=None):
    """A unit-radius ball (UV, poles as fans), z squashed; `dimple` pulls the top in (apples, peaches);
    blush: a colour factor on the side facing -x-y (towards the light): (factor rgb)."""
    th = np.linspace(0, np.pi, nv + 1)[1:-1]
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    x = np.sin(TH) * np.cos(PH)
    y = np.sin(TH) * np.sin(PH)
    z = np.cos(TH) * squash
    z = z - dimple * np.exp(-(TH / 0.5) ** 2) - 0.5 * dimple * np.exp(-((np.pi - TH) / 0.5) ** 2)
    V = np.concatenate([[[0, 0, squash - dimple]], np.stack([x, y, z], -1).reshape(-1, 3), [[0, 0, -squash + 0.5 * dimple]]])
    n = nv - 1
    Q = []
    for i in range(n - 1):
        for j in range(nu):
            a = 1 + i * nu + j
            b = 1 + i * nu + (j + 1) % nu
            Q.append([a, a + nu, b + nu, b])
    T = [[0, 1 + j, 1 + (j + 1) % nu] for j in range(nu)]
    last = 1 + n * nu
    T += [[last, 1 + (n - 1) * nu + (j + 1) % nu, 1 + (n - 1) * nu + j] for j in range(nu)]
    C = np.ones((len(V), 3))
    if blush is not None:
        f = np.clip((-(V[:, 0] + V[:, 1]) / 1.4 + 0.2 * V[:, 2] + 0.4), 0, 1)
        C = 1 + (np.asarray(blush)[None, :] - 1) * f[:, None]
    return Tpl(V, Q, T, C)


def rock(seed=0, n=10):
    """A lumpy flattened ball for clods and stones."""
    t = sphere(n, 6, squash=0.6)
    R = np.random.default_rng(seed)
    d = 1 + 0.25 * R.standard_normal(len(t.V))
    t.V = t.V * d[:, None]
    t.V[:, 2] = np.maximum(t.V[:, 2], -0.25)
    return t


def star(n=5, r0=0.35, depth=0.15):
    """A flat flower or calyx: n petals round a centre (petals = quads from the centre ring)."""
    a = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    rad = np.where(np.arange(2 * n) % 2 == 0, 1.0, r0)
    V = [[0, 0, 0.1]] + [[rr * np.cos(aa), rr * np.sin(aa), depth * rr] for aa, rr in zip(a, rad)]
    T = [[0, 1 + k, 1 + (k + 1) % (2 * n)] for k in range(2 * n)]
    C = np.ones((len(V), 3))
    C[0] *= 0.7
    return Tpl(V, None, T, C)


# ---------------------------------------------------------------------------------------------------------------
# Batches
# ---------------------------------------------------------------------------------------------------------------
class Batches:
    def __init__(self):
        self.parts = {}

    def _add(self, mat, V, Q, T, C, U=None):
        lst = self.parts.setdefault(mat, [])
        V = np.asarray(V, np.float32).reshape(-1, 3)
        U = np.zeros_like(V) if U is None else np.asarray(U, np.float32).reshape(-1, 3)
        lst.append((V, np.asarray(Q, np.int64).reshape(-1, 4),
                    np.asarray(T, np.int64).reshape(-1, 3), np.asarray(C, np.float32).reshape(-1, 3), U))

    def tubes(self, mat, P, R, col, sides=4, cap=False):
        """N tubes along polylines P (N, K, 3) with radii R (N, K) and colours col ((3,), (N, 3) or (N, K, 3))."""
        P = np.asarray(P, np.float64)
        N, K = P.shape[:2]
        if N == 0:
            return
        R = np.broadcast_to(np.asarray(R, np.float64), (N, K))
        col = np.asarray(col, np.float64)
        if col.ndim == 1:
            col = np.broadcast_to(col, (N, K, 3))
        elif col.ndim == 2:
            col = np.broadcast_to(col[:, None, :], (N, K, 3))
        tg = np.zeros_like(P)
        tg[:, 1:-1] = P[:, 2:] - P[:, :-2]
        tg[:, 0] = P[:, 1] - P[:, 0]
        tg[:, -1] = P[:, -1] - P[:, -2]
        tg = unit(tg)
        ref = np.where(np.abs(tg[..., 2:3]) > 0.9, np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
        n = unit(np.cross(tg, ref))
        b = np.cross(tg, n)
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        ring = (np.cos(a)[None, None, :, None] * n[:, :, None, :] + np.sin(a)[None, None, :, None] * b[:, :, None, :])
        V = P[:, :, None, :] + R[:, :, None, None] * ring                        # (N, K, S, 3)
        lightn = 0.82 + 0.18 * np.clip(-(ring[..., 0] + ring[..., 1]) * 0.6 + ring[..., 2] * 0.5 + 0.5, 0, 1)
        C = col[:, :, None, :] * lightn[..., None] * 0 + col[:, :, None, :]
        k, s = np.meshgrid(np.arange(K - 1), np.arange(sides), indexing="ij")
        a0 = k * sides + s
        a1 = k * sides + (s + 1) % sides
        q = np.stack([a0, a1, a1 + sides, a0 + sides], -1).reshape(-1, 4)
        off = (np.arange(N) * K * sides)[:, None, None]
        Q = (q[None] + off).reshape(-1, 4)
        self._add(mat, V.reshape(-1, 3), Q, np.zeros((0, 3)), C.reshape(-1, 3))

    def ribbons(self, mat, P, W, side, col, fold=0.25, droop_tip=0.0):
        """N leaf blades along polylines P (N, K, 3), half-width W (N, K), across-direction side (N, 3) (made normal
        to the blade's length), 3 vertices across with the midrib raised by fold * W."""
        P = np.asarray(P, np.float64)
        N, K = P.shape[:2]
        if N == 0:
            return
        W = np.broadcast_to(np.asarray(W, np.float64), (N, K))
        tg = np.zeros_like(P)
        tg[:, 1:] = P[:, 1:] - P[:, :-1]
        tg[:, 0] = tg[:, 1]
        tg = unit(tg)
        sd = np.broadcast_to(np.asarray(side, np.float64)[:, None, :], (N, K, 3))
        sd = unit(sd - (sd * tg).sum(-1, keepdims=True) * tg)
        nrm = np.cross(tg, sd)
        nrm = np.where(nrm[..., 2:3] < 0, -nrm, nrm)
        L = P - sd * W[..., None]
        M = P + nrm * (fold * W)[..., None]
        Rr = P + sd * W[..., None]
        V = np.stack([L, M, Rr], 2)                                              # (N, K, 3, 3)
        col = np.asarray(col, np.float64)
        if col.ndim == 1:
            col = np.broadcast_to(col, (N, K, 3))
        elif col.ndim == 2:
            col = np.broadcast_to(col[:, None, :], (N, K, 3))
        C = np.stack([col * 0.94, col * 1.08, col * 0.94], 2)
        uu = np.broadcast_to(np.linspace(0, 1, K)[None, :, None], (N, K, 3))
        U = np.stack([np.stack([uu[..., 0], np.full((N, K), v), np.ones((N, K))], -1) for v in (-1.0, 0.0, 1.0)], 2)
        k, s = np.meshgrid(np.arange(K - 1), np.arange(2), indexing="ij")
        a0 = k * 3 + s
        q = np.stack([a0, a0 + 3, a0 + 4, a0 + 1], -1).reshape(-1, 4)
        off = (np.arange(N) * K * 3)[:, None, None]
        self._add(mat, V.reshape(-1, 3), (q[None] + off).reshape(-1, 4), np.zeros((0, 3)), C.reshape(-1, 3), U.reshape(-1, 3))

    def inst(self, mat, tpl, M, T, S, tint):
        """N copies of tpl: world = M @ (local * S) + T; colour = tpl.C * tint."""
        M = np.asarray(M, np.float64)
        N = len(M)
        if N == 0:
            return
        S = np.broadcast_to(np.asarray(S, np.float64), (N, 3)) if np.ndim(S) else np.full((N, 3), float(S))
        T = np.asarray(T, np.float64)
        tint = np.broadcast_to(np.asarray(tint, np.float64), (N, 3))
        loc = tpl.V[None, :, :] * S[:, None, :]
        V = np.einsum("nij,nvj->nvi", M, loc) + T[:, None, :]
        C = tpl.C[None, :, :] * tint[:, None, :]
        nv = len(tpl.V)
        off = (np.arange(N) * nv)[:, None, None]
        Q = (tpl.Q[None] + off).reshape(-1, 4) if len(tpl.Q) else np.zeros((0, 4))
        Tr = (tpl.T[None] + off).reshape(-1, 3) if len(tpl.T) else np.zeros((0, 3))
        U = np.broadcast_to(tpl.U[None], (N,) + tpl.U.shape)
        self._add(mat, V.reshape(-1, 3), Q, Tr, C.reshape(-1, 3), U.reshape(-1, 3))

    def grid(self, mat, X, Y, Z, C):
        """A height field mesh: X, Y, Z, C on an (nu, nv) grid."""
        nu, nv = Z.shape
        V = np.stack([X, Y, Z], -1).reshape(-1, 3)
        self._add(mat, V, grid_quads(nu, nv), np.zeros((0, 3)), np.asarray(C).reshape(-1, 3))

    def stats(self):
        return {m: sum(len(p[1]) + len(p[2]) for p in lst) for m, lst in self.parts.items()}

    def bounds(self):
        lo = np.min([p[0].min(0) for lst in self.parts.values() for p in lst], 0)
        hi = np.max([p[0].max(0) for lst in self.parts.values() for p in lst], 0)
        return lo, hi

    def build(self, mats, prefix="farm"):
        import bpy
        objs = []
        for m, lst in self.parts.items():
            V, F, C, UU, o = [], [], [], [], 0
            for (v, q, t, c, u) in lst:
                V.append(v)
                C.append(c)
                UU.append(u)
                F.append((q + o, t + o))
                o += len(v)
            V = np.concatenate(V)
            C = np.concatenate(C)
            Q = np.concatenate([f[0] for f in F]).astype(np.int32)
            Tr = np.concatenate([f[1] for f in F]).astype(np.int32)
            loops = np.concatenate([Q.reshape(-1), Tr.reshape(-1)])
            starts = np.concatenate([np.arange(len(Q)) * 4, len(Q) * 4 + np.arange(len(Tr)) * 3]).astype(np.int32)
            totals = np.concatenate([np.full(len(Q), 4), np.full(len(Tr), 3)]).astype(np.int32)
            me = bpy.data.meshes.new(f"{prefix}_{m}")
            me.vertices.add(len(V))
            me.vertices.foreach_set("co", V.reshape(-1))
            me.loops.add(len(loops))
            me.loops.foreach_set("vertex_index", loops)
            me.polygons.add(len(starts))
            me.polygons.foreach_set("loop_start", starts)
            me.polygons.foreach_set("loop_total", totals)
            me.update(calc_edges=True)
            at = me.attributes.new("Col", "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1), np.float32)], 1).reshape(-1))
            lu = me.attributes.new("LUV", "FLOAT_VECTOR", "POINT")
            lu.data.foreach_set("vector", np.concatenate(UU).astype(np.float32).reshape(-1))
            me.materials.append(mats[m])
            if m not in ("soil", "lawn"):
                me.shade_smooth() if hasattr(me, "shade_smooth") else None
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        return objs


def absorb(dst, src, scale=1.0, about=(0.0, 0.0, 0.0)):
    """Move every part of Batches `src` into `dst`, scaled (a number or (sx, sy, sz)) about the point `about`:
    a young plant is the grown plant's geometry drawn smaller about its foot."""
    s = np.broadcast_to(np.asarray(scale, np.float32), (3,))
    a = np.asarray(about, np.float32)
    for m, lst in src.parts.items():
        for (v, q, t, c, u) in lst:
            dst.parts.setdefault(m, []).append(((v - a) * s + a, q, t, c, u))


def lathe(profile, n=14, wave=0.0, waves=7, seed=0):
    """A surface of revolution about +z from a profile [(r, z), ...] (bottom to top); `wave` ruffles the radius of
    the rings in proportion to r (a chanterelle's wavy rim). Colour factor rises with z."""
    pr = np.asarray(profile, np.float64)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    R = np.random.default_rng(seed)
    ph = R.uniform(0, 6.3)
    rr = pr[:, 0:1] * (1 + wave * (pr[:, 0:1] / (pr[:, 0].max() + 1e-9)) ** 2 * np.sin(waves * a[None, :] + ph))
    V = np.stack([rr * np.cos(a)[None, :], rr * np.sin(a)[None, :], np.repeat(pr[:, 1:2], n, 1)], -1).reshape(-1, 3)
    m = len(pr)
    Q = []
    for i in range(m - 1):
        for j in range(n):
            a0, a1 = i * n + j, i * n + (j + 1) % n
            Q.append([a0, a1, a1 + n, a0 + n])
    z = V[:, 2]
    C = np.repeat((0.8 + 0.2 * (z - z.min()) / (np.ptp(z) + 1e-9))[:, None], 3, 1)
    return Tpl(V, Q, None, C)


def fleshy(width=0.22, thick=0.09, recurve=0.15, n=10):
    """A thick tapering succulent leaf along +x (length 1): lens-shaped in section, curving up towards the tip."""
    t = sphere(n, 8)
    V = t.V.copy()
    s = (V[:, 0] + 1) / 2                                   # 0 at the base, 1 at the tip
    V[:, 0] = s
    V[:, 1] *= width * (1 - s) ** 0.75 + 0.004
    V[:, 2] = V[:, 2] / max(np.abs(t.V[:, 2]).max(), 1e-9) * thick * (1 - s) ** 0.6 + recurve * s ** 2
    return Tpl(V, t.Q, t.T, t.C)


def rotate_z(batches, angle, about):
    """Turn every part of Batches about a vertical axis through `about` (a plant's second facing)."""
    c, s_ = math.cos(angle), math.sin(angle)
    M = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]], np.float32)
    a = np.asarray(about, np.float32)
    for m, lst in batches.parts.items():
        batches.parts[m] = [(((v - a) @ M.T) + a, q, t, col, u) for (v, q, t, col, u) in lst]
