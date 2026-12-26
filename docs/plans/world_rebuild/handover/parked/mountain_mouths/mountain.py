"""The rock of the mountains (S5-07): pieces of cliff, boulders and the two mouths, sculpted as solid blocks that split along beds and joints.
  blender -b --python tools/world3d/pieces/mountain.py -- [--only=a,b] [--fast]
A piece is a distance field (numpy): cells of a stretched Voronoi pattern whose middles lie inside the rough shape. From it come the light
mesh (decimated), and its picture in the shared atlas: assets/world3d/pieces/mo_rock_a.png (the way the surface faces in the piece's own
space, openness in alpha) and mo_rock_b.png (r: worn edges, g: tone of the block, b: how far in the dark, alpha unused).
Front = +z, y up, the foot at y = 0, all in units. Needs scikit-image and xatlas beside Blender's own numpy and scipy."""
import json, os, sys, time
import numpy as np
import bpy
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage import measure

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, 'assets/world3d/pieces')
WORK = os.path.join(ROOT, 'build/world3d/mountain')
ATLAS = 2048
A = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
FAST = '--fast' in A
ONLY = next((a[7:].split(',') for a in A if a.startswith('--only=')), None)

#        kind     seed  size (w, h, d)      triangles  place in the atlas (x, y, side)
PIECES = {
    'mo_cliff_a': ('cliff', 11, (3.6, 3.5, 1.5), 1450, (0, 1024, 512)),
    'mo_cliff_b': ('cliff', 23, (3.4, 3.3, 1.5), 1450, (512, 1024, 512)),
    'mo_cliff_c': ('cliff', 37, (3.8, 3.7, 1.6), 1550, (1024, 1024, 512)),
    'mo_cliff_d': ('cliff', 52, (3.0, 3.4, 1.4), 1300, (1536, 1024, 512)),
    'mo_spur_a': ('spur', 64, (2.4, 4.0, 1.9), 1100, (0, 1536, 512)),
    'mo_spur_b': ('spur', 79, (2.0, 3.2, 1.7), 950, (512, 1536, 512)),
    'mo_boulder_a': ('boulder', 81, (1.3, 0.95, 1.1), 260, (1024, 1536, 256)),
    'mo_boulder_b': ('boulder', 92, (1.0, 0.8, 1.2), 240, (1280, 1536, 256)),
    'mo_boulder_c': ('boulder', 103, (1.5, 0.7, 1.0), 240, (1024, 1792, 256)),
    'mo_mouth_cave': ('cave', 127, (7.6, 5.4, 3.9), 4200, (0, 0, 1024)),
    'mo_mouth_mine': ('mine', 138, (7.4, 5.2, 3.9), 4000, (1024, 0, 1024)),
}


def noise(shape, step, size, seed, octaves=3):
    """Smooth random field over a grid, about -1 to 1; `size` = units from hill to hill (one number or one per axis)."""
    rng = np.random.default_rng(seed)
    size = np.broadcast_to(np.asarray(size, float), (3,))
    out = np.zeros(shape, np.float32)
    amp = 1.0
    for o in range(octaves):
        s = size / 2 ** o
        n = [int(np.ceil(shape[i] * step / s[i])) + 4 for i in range(3)]
        g = rng.normal(0, 0.62, n).astype(np.float32)
        co = np.meshgrid(*[np.arange(shape[i], dtype=np.float32) * step / s[i] + 1.0 for i in range(3)], indexing='ij')
        out += amp * nd.map_coordinates(g, co, order=2 if shape[0] < 150 or o == 0 else 1, prefilter=False)
        amp *= 0.5
    return out


def voronoi(P, stretch, spacing, jitter, seed, inside, keep_noise):
    """Signed distance to the union of the cells whose middle is `inside`, distance to the next joint, tone of the cell."""
    rng = np.random.default_rng(seed)
    lo = P.reshape(-1, 3).min(0) - 2 * spacing * stretch
    hi = P.reshape(-1, 3).max(0) + 2 * spacing * stretch
    ax = [np.arange(lo[i], hi[i], spacing * stretch[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    # beds: every second row is shifted, as in a wall, and the rows are of uneven height
    row = np.round((G[:, 1] - lo[1]) / (spacing * stretch[1])).astype(int)
    shift = rng.uniform(-0.5, 0.5, (row.max() + 1, 3)) * [1, 0.35, 1]
    G = G + (rng.uniform(-jitter, jitter, G.shape) * [1, 0.55, 1] + shift[row]) * spacing * stretch
    kept = inside(G, rng.normal(0, keep_noise, len(G)))
    tone = np.clip(0.5 + rng.normal(0, 0.20, len(G)), 0, 1)
    Q = (P / stretch).reshape(-1, 3)
    S = G / stretch
    d, i = cKDTree(S).query(Q, k=10, workers=-1)
    a = i[:, 0]
    bis = np.empty((len(Q), 9), np.float32)
    for k in range(1, 10):
        bis[:, k - 1] = (d[:, k] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(S[i[:, k]] - S[a], axis=1) + 1e-6)
    ka = kept[a]
    kb = kept[i[:, 1:]]
    other = kb != ka[:, None]
    far = np.where(other, bis, 9.0).min(1)
    joint = np.where(kb & ka[:, None], bis, 9.0).min(1)
    sd = np.where(ka, -far, far) * spacing * float(np.min(stretch)) / spacing
    sh = P.shape[:3]
    return np.clip(sd, -0.6, 0.6).reshape(sh).astype(np.float32), joint.reshape(sh).astype(np.float32), tone[a].reshape(sh).astype(np.float32)


def big_(kind):
    return kind in ('cave', 'mine')


def smax(a, b, k):
    h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1)
    return a * h + b * (1 - h) + k * h * (1 - h)


def wave(x, seed, size):
    """A gentle curve of one number, -1 to 1."""
    r = np.random.default_rng(seed)
    p = r.uniform(0, 6.28, 3)
    return (np.sin(x / size * 6.28 + p[0]) + 0.6 * np.sin(x / size * 2.2 * 6.28 + p[1]) + 0.35 * np.sin(x / size * 4.7 * 6.28 + p[2])) / 1.6


def opening(kind, x, y, z):
    """Distance to the way in (negative inside it)."""
    if kind == 'cave':
        c = 0.12 * np.sin(z * 1.3 + 0.7)
        w = 1.72 + 0.10 * np.sin(y * 3.1 + 1.0)
        arch = np.sqrt(((x - c) / w) ** 2 + (np.maximum(y - 1.45, 0) / 1.95) ** 2 + 1e-6)
        return np.maximum((arch - 1) * 1.15, np.maximum(-3.5 - z, -y - 0.4))
    q = np.maximum(np.abs(x) - 1.25, y - 2.65)
    return np.maximum(q, np.maximum(-3.6 - z, -y - 0.4))


def field(name):
    kind, seed, (w, h, dp), tris, _ = PIECES[name]
    big = kind in ('cave', 'mine')
    step = (0.040 if big else 0.026) * (1.6 if FAST else 1.0)
    if kind in ('boulder', 'stones'):
        step = 0.014 * (1.6 if FAST else 1.0)
    pad = 0.35 if step > 0.02 else 0.12
    front = 1.0 if big else 0.55
    lo = np.array([-w / 2 - pad, -0.45 if step > 0.02 else -0.25, -dp - 0.1 if kind not in ('boulder', 'stones') else -dp / 2 - pad])
    hi = np.array([w / 2 + pad, h + 0.95 if step > 0.02 else h + pad, front if kind not in ('boulder', 'stones') else dp / 2 + pad])
    n = np.ceil((hi - lo) / step).astype(int)
    ax = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(np.float32)
    sh = tuple(n)
    warp = np.stack([noise(sh, step, 1.6 if step > 0.02 else 0.7, seed + 7 + k, 2) for k in range(3)], -1)
    W = P + warp * (0.085 if step > 0.02 else 0.03)

    def profile(x, y):  # how far forward the rock's face stands
        f = 0.24 * wave(x, seed, 3.3) - 0.13 * y + 0.10 * wave(y, seed + 3, 1.9)
        if kind == 'spur':
            f = 0.55 - 1.15 * (np.abs(x) / (w / 2)) ** 1.6 - 0.16 * y + 0.08 * wave(y, seed + 3, 1.9)
        if big:
            f = 0.30 * wave(x, seed, 4.6) * np.clip(np.abs(x) - 1.0, 0, 1) - 0.09 * np.maximum(y - 2.6, 0) + 0.42 * np.exp(-((np.abs(x) - 2.15) / 0.75) ** 2)
            f = f - 0.55 * np.clip(np.abs(x) - 2.9, 0, 2) ** 1.3 - 1.15 * np.clip((x - 0.7) / 0.6, 0, 1) * np.clip((3.6 - y) / 0.8, 0, 1)  # (the camera looks from the right: that side stands back)
        return f

    def top(x):
        t = h + 0.30 * wave(x, seed + 9, 2.7)
        e = np.clip((np.abs(x) - w * 0.30) / (w * 0.20), 0, 1)
        return t - (1.5 if big else 0.75) * e ** 1.5

    def inside(G, r):
        x, y, z = G.T
        if kind == 'boulder':
            return ((x / w * 2) ** 2 + ((y - h * 0.38) / h * 1.75) ** 2 + (z / dp * 2) ** 2) + r < 0.70
        ok = (np.abs(x) < w / 2 - 0.12) & (y < top(x) - 0.12) & (z < profile(x, y) - 0.20 + r)
        if big:
            ok &= opening(kind, x, y, z) > 0.16 + r * 0.4
        return ok

    if kind == 'boulder':
        sd, joint, tone = voronoi(W, np.array([1.0, 0.75, 1.0]), 0.42, 0.45, seed, inside, 0.05)
    elif kind == 'stones':
        rng = np.random.default_rng(seed)
        sd = np.full(sh, 9.0, np.float32); tone = np.zeros(sh, np.float32); joint = np.full(sh, 9.0, np.float32)
        for k in range(15):
            a = rng.uniform(0, 6.28); rr = np.sqrt(rng.uniform(0, 1))
            c = np.array([np.cos(a) * rr * w * 0.46, 0, np.sin(a) * rr * dp * 0.44])
            r = rng.uniform(0.09, 0.27) * (1.15 - 0.5 * rr)
            c[1] = r * 0.35
            e = np.full(sh, -9.0, np.float32)
            for m in range(9):
                v = rng.normal(size=3); v[1] *= 0.8; v /= np.linalg.norm(v)
                e = np.maximum(e, (W - c) @ v.astype(np.float32) - r * rng.uniform(0.6, 1.0))
            tone = np.where(e < sd, rng.uniform(0.25, 0.8), tone); sd = np.minimum(sd, e)
    else:
        sd, joint, tone = voronoi(W, np.array([1.0, 0.92, 0.85]), 1.30, 0.40, seed, inside, 0.16)
        s2, j2, t2 = voronoi(W, np.array([1.0, 0.62, 0.8]), 0.66, 0.42, seed + 1, inside, 0.12)
        sel = noise(sh, step, 1.7, seed + 31, 1)  # here in big blocks, there broken small
        m = np.clip(sel * 3.0 - 0.55, 0, 1)
        sd = sd * (1 - m) + s2 * m
        joint = np.where(m > 0.5, j2, joint); tone = np.where(m > 0.5, t2, tone)
    s = step
    sd = nd.gaussian_filter(sd, 0.030 / s if s > 0.02 else 0.018 / s)
    if kind != 'stones':
        sd = sd + 0.040 * np.clip(1 - joint / 0.028, 0, 1) * (1 if s > 0.02 else 0.5) * np.clip((sd + 0.13) / 0.08, 0, 1)  # joints, only near the surface
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    if kind not in ('boulder', 'stones'):  # the beds: harder ones stand out, thin cracks between
        yy = y + 0.10 * noise(sh, s, (3.0, 2.0, 3.0), seed + 41, 2) + 0.05 * x
        r = np.random.default_rng(seed + 43)
        lines = np.cumsum(r.uniform(0.10, 0.42, 60)) - 1.2
        k = np.searchsorted(lines, yy)
        frac = (yy - lines[np.clip(k - 1, 0, 59)]) / (lines[np.clip(k, 0, 59)] - lines[np.clip(k - 1, 0, 59)] + 1e-6)
        out = r.uniform(-1, 1, 61)[np.clip(k, 0, 60)]
        bed = out * 0.028 - 0.030 * np.exp(-(np.minimum(frac, 1 - frac) / 0.10) ** 2)
        sd = sd - bed.astype(np.float32)
    sd = sd + 0.030 * (noise(sh, s, (0.42, 0.30, 0.42) if s > 0.02 else 0.22, seed + 51, 2) * (1 if s > 0.02 else 0.5))
    ridg = 1 - np.abs(noise(sh, s, 0.34 if s > 0.02 else 0.18, seed + 53, 2))
    sd = sd + 0.045 * np.clip(ridg - 0.90, 0, 1) * 6 * (0.6 if s > 0.02 else 0.25) * 0.4  # hairline cracks
    if kind in ('cave', 'mine'):
        sd = smax(sd, -opening(kind, x, y, z) - 0.02 + 0.06 * noise(sh, s, 0.6, seed + 61, 2), 0.10)
        fl = np.maximum(y - (-0.13 + 0.17 * np.clip((-z - 0.5) / 0.9, 0, 1) + 0.05 * noise(sh, s, 0.5, seed + 62, 2)), np.maximum(np.abs(x) - 1.5, z + 0.35))  # the floor comes up out of the game's ground
        fl = np.maximum(fl, -3.75 - z)
        sd = np.minimum(sd, fl)
        sd = np.maximum(sd, -(z + dp))  # nothing behind
    dark = np.zeros(sh, np.float32)
    if big:
        op = opening(kind, x, y, z)
        dark = np.clip((-z - 0.15) / 2.3, 0, 1) * np.clip(1 - op / 0.5, 0, 1)
    return sd.astype(np.float32), tone, dark, lo, step


def mesh_of(sd, lo, step, tris, kind, side):
    v, f, _, _ = measure.marching_cubes(np.pad(sd, 1, constant_values=0.5), 0.0, spacing=(step,) * 3)
    v = v + lo - step
    f = f[:, ::-1]
    # only the largest lump (a floating crumb would hang in the air), except loose stones
    if kind != 'stones':
        import scipy.sparse as sp
        n = len(v)
        g = sp.coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n))
        _, lab = sp.csgraph.connected_components(g, directed=False)
        big = np.bincount(lab).argmax()
        f = f[lab[f[:, 0]] == big]
    used, inv = np.unique(f, return_inverse=True)
    me = bpy.data.meshes.new('m')
    used, inv = np.unique(f, return_inverse=True)
    if kind == 'stones':
        used, inv = np.unique(f, return_inverse=True)
    me.from_pydata(v[used].tolist(), [], inv.reshape(-1, 3).tolist())
    ob = bpy.data.objects.new('m', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    goal = tris if kind == 'stones' else tris * (1.7 if big_(kind) else 1.55)  # (about a third goes afterwards)
    for r in (3, 1):  # still a closed body: an open rim would fray
        cnt = len(me.polygons)
        if cnt > goal * r * 1.05:
            d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = goal * r / cnt
            bpy.ops.object.modifier_apply(modifier='d')
            me = ob.data
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    bpy.data.objects.remove(ob)
    c = V[T].mean(1)
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    vol = (V[T[:, 0]] * nn).sum()
    if vol < 0:
        T = T[:, ::-1]; nn = -nn
    nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
    # what nobody sees: the back, and what lies under the ground
    drop = (V[T][:, :, 1].max(1) < (-0.25 if step > 0.02 else -0.06)) | (nn[:, 1] < -0.80)
    if big_(kind):  # these are never turned: only what the camera sees
        drop |= nn @ np.array([0.6123724, 0.5, 0.6123724]) < -0.12
    elif kind not in ('boulder', 'stones'):
        drop |= (nn[:, 2] < -0.62)
    T = T[~drop]
    used, inv = np.unique(T, return_inverse=True)
    V, T = V[used], inv.reshape(-1, 3)
    import xatlas
    at = xatlas.Atlas()
    at.add_mesh(V.astype(np.float32), T.astype(np.uint32))
    co = xatlas.ChartOptions(); co.max_cost = 4.0; co.normal_deviation_weight = 1.2
    po = xatlas.PackOptions(); po.resolution = side; po.padding = 3; po.bilinear = True; po.create_image = False
    at.generate(co, po)
    vm, idx, uv = at[0]
    return V, T, uv[idx] * [at.width, at.height] / max(at.width, at.height)


def bake(sd, tone, dark, lo, step, V, T, U, side):
    """The atlas square of a piece: every texel's place on the light mesh, moved onto the real surface."""
    pos = np.zeros((side, side, 3), np.float32); hit = np.zeros((side, side), bool)
    for t in range(len(T)):
        p = U[t] * side
        x0, y0 = np.maximum(np.floor(p.min(0) - 1).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0) + 1).astype(int), side - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a, b, c = p
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9:
            continue
        w1 = ((gx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (gy - a[1])) / det
        w2 = ((b[0] - a[0]) * (gy - a[1]) - (gx - a[0]) * (b[1] - a[1])) / det
        w0 = 1 - w1 - w2
        e = 0.9 / max(abs(det) ** 0.5, 1.0)
        m = (w0 > -e) & (w1 > -e) & (w2 > -e)
        co = np.stack([w0, w1, w2], -1) @ V[T[t]]
        yy, xx = np.where(m)
        strict = (w0[m] >= 0) & (w1[m] >= 0) & (w2[m] >= 0)
        put = strict | ~hit[y0 + yy, x0 + xx]
        pos[y0 + yy[put], x0 + xx[put]] = co[m][put]
        hit[y0 + yy[put], x0 + xx[put]] = True
    P = pos[hit].astype(np.float64)
    G = np.stack(np.gradient(nd.gaussian_filter(sd, 0.6), step), 0).astype(np.float32)
    smooth = np.stack(np.gradient(nd.gaussian_filter(sd, 2.2), step), 0).astype(np.float32)

    def at(f, q, order=1):
        return nd.map_coordinates(f, ((q - lo) / step).T, order=order, mode='nearest', prefilter=False)
    for _ in range(8):  # onto the surface along the smooth gradient
        g = np.stack([at(smooth[k], P) for k in range(3)], -1)
        l = np.linalg.norm(g, axis=1, keepdims=True) + 1e-6
        P -= g / l * np.clip(at(sd, P)[:, None] / np.maximum(l, 0.4), -0.05, 0.05)
    N = np.stack([at(G[k], P) for k in range(3)], -1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-6
    solid = (sd < 0).astype(np.float32)
    ground = np.arange(sd.shape[1]) * step + lo[1] < 0.0
    solid[:, ground, :] = 1.0
    ao = np.ones(len(P))
    for r, k in ((0.07, 0.8), (0.20, 0.9), (0.55, 0.75)):
        b = nd.gaussian_filter(solid, r / step, mode='nearest', truncate=2.5)
        ao *= np.clip(1 - k * (at(b, P + N * r * 0.55) - 0.24) * 1.9, 0.12, 1.0)
    fine = nd.gaussian_filter(sd, 0.05 / step)
    edge = np.clip(0.5 + (at(fine, P)) * 16.0, 0, 1)  # above the mean surface: worn and pale; below: a joint
    a = np.zeros((side, side, 4), np.float32); a[..., :3] = 0.5; a[..., 3] = 1
    a[hit] = np.c_[N * 0.5 + 0.5, ao]
    b = np.zeros((side, side, 3), np.float32); b[..., :2] = 0.5
    b[hit] = np.c_[edge, at(nd.gaussian_filter(tone, 1.0), P), at(dark, P)]
    idx = nd.distance_transform_edt(~hit, return_distances=False, return_indices=True)
    return a[tuple(idx)], b[tuple(idx)], hit.mean()


def write_glb(path, V, T, U, place):
    import struct
    x, y, s = place
    uv = (U.reshape(-1, 2) * s + [x, y]) / ATLAS
    P = V[T.reshape(-1)]
    q = np.unique(np.c_[np.round(P, 4), np.round(uv, 5)], axis=0, return_index=True, return_inverse=True)
    keep, inv = q[1], q[2].reshape(-1)
    P, uv = P[keep].astype('<f4'), uv[keep].astype('<f4')
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    vn = np.zeros_like(V); [np.add.at(vn, T[:, k], fn) for k in range(3)]
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    N = vn[T.reshape(-1)][keep].astype('<f4')
    I = inv.astype('<u2')
    blobs = [P.tobytes(), N.tobytes(), uv.tobytes(), I.tobytes()]
    blobs = [b + b'\0' * (-len(b) % 4) for b in blobs]
    off = np.cumsum([0] + [len(b) for b in blobs])
    n = len(P)
    js = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "rock"}],
          "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3}]}],
          "buffers": [{"byteLength": int(off[-1])}],
          "bufferViews": [{"buffer": 0, "byteOffset": int(off[i]), "byteLength": len(blobs[i]), "target": 34963 if i == 3 else 34962} for i in range(4)],
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": n, "type": "VEC3", "min": P.min(0).tolist(), "max": P.max(0).tolist()},
                        {"bufferView": 1, "componentType": 5126, "count": n, "type": "VEC3"},
                        {"bufferView": 2, "componentType": 5126, "count": n, "type": "VEC2"},
                        {"bufferView": 3, "componentType": 5123, "count": len(I), "type": "SCALAR"}]}
    j = json.dumps(js, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    body = b''.join(blobs)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(body)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(body), 0x004E4942) + body)


def main():
    from PIL import Image
    os.makedirs(WORK, exist_ok=True)
    for name, (kind, seed, size, tris, place) in PIECES.items():
        if ONLY and name not in ONLY:
            continue
        t = time.time()
        sd, tone, dark, lo, step = field(name)
        t1 = time.time()
        V, T, U = mesh_of(sd, lo, step, tris, kind, place[2])
        a, b, full = bake(sd, tone, dark, lo, step, V, T, U, place[2])
        np.savez_compressed(os.path.join(WORK, name + '.npz'), a=(a * 255).round().astype(np.uint8), b=(b * 255).round().astype(np.uint8))
        write_glb(os.path.join(OUT, name + '.glb'), V, T, U, place)
        print('PIECE_%s %d triangles, %.0f%% of its square, box %s %s, %.0f + %.0f s' % (name, len(T), full * 100, V.min(0).round(2), V.max(0).round(2), t1 - t, time.time() - t1), flush=True)
    one = np.zeros((ATLAS, ATLAS, 4), np.uint8); two = np.zeros((ATLAS, ATLAS, 3), np.uint8)
    for name, (_, _, _, _, (x, y, s)) in PIECES.items():
        f = os.path.join(WORK, name + '.npz')
        if os.path.exists(f):
            d = np.load(f)
            one[y:y + s, x:x + s] = d['a']; two[y:y + s, x:x + s] = d['b']
    Image.fromarray(one).save(os.path.join(OUT, 'mo_rock_a.png'))  # (v runs down in glTF: row 0 is v = 0)
    Image.fromarray(two).save(os.path.join(OUT, 'mo_rock_b.png'))


main()
