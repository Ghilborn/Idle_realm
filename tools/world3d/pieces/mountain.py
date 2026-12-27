"""The rock of the mountains (S5-07): crags of upright ribs with pointed tops, spurs that taper forward, low outcrops, and single stones cut
from the owner's Rock Pile. Run with Blender's Python (needs only what Blender brings and scipy):
  w3 blender tools/world3d/pieces/mountain.py -- [--only=a,b] [--fast] [--atlas]
A piece is a distance field (numpy). The crags are upright columns of a Voronoi pattern in the plan, each with its own height and its own long
tip, leaning and drawn together towards the top; flutes, facets and cracks run up them. There are no beds. From the field come the light mesh
(surface nets, decimated), a lighter one for far off and for the shadow (_lo, on the same picture), and its place in the shared atlas:
assets/world3d/pieces/mo_rock_a.png (the way the surface faces in the piece's own space, openness in alpha) and mo_rock_b.png (r: worn edges,
g: tone of the rib, b: how deep in a crack). mo_kit.json tells the game each piece's height and the points that may hide what is behind.
Front = +z, y up, the foot at y = 0, all in units. --atlas only puts the pictures together (after several runs side by side)."""
import json, os, sys, time
import numpy as np
import bpy
from scipy import ndimage as nd
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, 'assets/world3d/pieces')
WORK = os.path.join(ROOT, 'build/world3d/mountain')
STONES = os.path.join(ROOT, '3d assets/Google Colab Assets/Outputs/Mine/Rock Pile.glb')
ATLAS = 2048
A = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
FAST = '--fast' in A
DEBUG = '--debug' in A
ONLY = next((a[7:].split(',') for a in A if a.startswith('--only=')), None)
UNDER = -0.5  # so far down a piece goes on under its foot

#        kind      seed  size (w, h, d)     columns  triangles (near, far)  place in the atlas (x, y, side)
PIECES = {
    'mo_crag_a': ('crag', 14, (5.6, 11.0, 3.2), 1.50, (1200, 430), (0, 0, 1024)),
    'mo_crag_b': ('crag', 29, (4.8, 12.5, 3.0), 1.40, (1200, 430), (1024, 0, 1024)),
    'mo_crag_c': ('crag', 51, (6.4, 9.0, 3.2), 1.55, (1200, 430), (0, 1024, 1024)),
    'mo_spur_a': ('spur', 64, (3.8, 6.6, 4.4), 1.25, (720, 260), (1024, 1024, 512)),
    'mo_spur_b': ('spur', 86, (3.2, 4.6, 3.6), 1.08, (600, 220), (1536, 1024, 512)),
    'mo_crop_a': ('crop', 106, (3.8, 2.3, 2.4), 1.05, (440, 160), (1024, 1536, 512)),
    'mo_crop_b': ('crop', 125, (2.7, 1.6, 2.0), 0.86, (330, 120), (1536, 1536, 256)),
    'mo_stone_a': ('stone', 0, None, 1.0, (200, 80), (1792, 1536, 256)),
    'mo_stone_b': ('stone', 1, None, 1.0, (200, 80), (1536, 1792, 256)),
    'mo_stone_c': ('stone', 2, None, 1.0, (200, 80), (1792, 1792, 256)),
}
# the owner's stones: middle in his file (x, y) and how wide each is made
STONE = [((-0.18, 0.20), 2.6), ((-0.353, -0.188), 2.0), ((0.045, 0.349), 1.9)]


def noise(P, size, seed, octaves=3, rough=0.5):
    """Smooth random field at places (n, 3), about -1 to 1; `size` = units from hill to hill (one number or one per axis)."""
    rng = np.random.default_rng(seed)
    size = np.broadcast_to(np.asarray(size, np.float32), (3,))
    out = np.zeros(len(P), np.float32)
    amp = 1.0
    for o in range(octaves):
        g = rng.normal(0, 0.62, (48, 48, 48)).astype(np.float32)
        out += amp * nd.map_coordinates(g, (P / (size / 2 ** o) + rng.uniform(0, 48, 3).astype(np.float32)).T, order=1 if o else 2, mode='grid-wrap', prefilter=False)
        amp *= rough
    return out


def columns(q, y, S, high, tip, room):
    """Distance to a wood of upright columns (cells of S in the plan `q`), each closing to a tip like a pointed arch; the nearest one's number."""
    out = np.empty(len(q), np.float32)
    who = np.empty(len(q), np.int32)
    tree = cKDTree(S)
    gap = np.linalg.norm(S[:, None] - S[None], axis=2).astype(np.float32) * 2 + 1e-6
    for a in range(0, len(q), 400000):
        s = slice(a, a + 400000)
        d, i = tree.query(q[s], k=7, workers=-1)
        d = (d ** 2).astype(np.float32)
        best = np.full(len(d), 9.0, np.float32)
        own = np.zeros(len(d), np.int32)
        for j in range(5):
            c = i[:, j]
            soft = 0.17 * room[c]  # (the corners are round: where two columns meet a furrow runs down)
            sum_ = np.zeros(len(d), np.float32)
            for m in range(7):
                if m != j:
                    sum_ += np.exp(-np.clip((d[:, m] - d[:, j]) / gap[c, i[:, m]] / soft, -40, 40))
            bis = -soft * np.log(np.maximum(sum_, 1e-18))
            t = (y[s] - (high[c] - tip[c])) / tip[c]
            inset = 0.012 + 0.16 * room[c] * np.clip(y[s] / high[c], 0, 1) + room[c] * np.where(t > 0, np.abs(t) ** 1.7, 0.0)
            v = np.where(high[c] <= 0, 9.0, inset - bis)
            own = np.where(v < best, c, own)
            best = np.minimum(best, v)
        out[s] = best
        who[s] = own
    return out, who


def facets(P, spacing, seed, lean, step):
    """Broken faces: every cell of a stretched pattern is cut off flat at its own angle and depth. Also: how near the next cell is."""
    rng = np.random.default_rng(seed)
    spacing = np.asarray(spacing, np.float32)
    lo, hi = P.min(0) - spacing, P.max(0) + spacing
    G = np.stack(np.meshgrid(*[np.arange(lo[i], hi[i], spacing[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    G = (G + rng.uniform(-0.48, 0.48, G.shape) * spacing).astype(np.float32)
    d, i = cKDTree(G / spacing).query(P / spacing, k=2, workers=-1)
    g = rng.normal(0, lean, (len(G), 3)).astype(np.float32)
    o = rng.uniform(-1, 1, len(G)).astype(np.float32) * step
    c = i[:, 0]
    return ((P - G[c]) * g[c]).sum(1) + o[c], ((d[:, 1] - d[:, 0]) * spacing[0]).astype(np.float32)


def grid(lo, hi, step):
    n = np.ceil((np.asarray(hi) - lo) / step).astype(int)
    ax = [(lo[i] + np.arange(n[i]) * step).astype(np.float32) for i in range(3)]
    return np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3), tuple(n)


def skin(sd, P, seed, k, up, much=1.0):
    """What weather made of the surface, only near it: flutes that run down and faces broken off lengthwise. `k`: its scale, `up`: how much
    longer than wide everything is. (What is finer is in the grain, mo_grain.png, that the shader lays over all rock.)"""
    near = np.abs(sd) < 0.42 * k
    much = much[near] if isinstance(much, np.ndarray) else much
    p = P[near]
    e = sd[near]
    w = p + np.stack([noise(p, (0.8 * k, 1.5 * k, 0.8 * k), seed + 300 + a, 3) for a in range(3)], -1) * np.float32([0.11, 0.25, 0.11]) * k
    for wide, deep, n in ((1.05, 0.150, 31), (0.50, 0.115, 33), (0.26, 0.060, 35)):  # flutes: narrow dark furrows between broad backs
        fl = np.abs(noise(w, (wide * k, wide * k * up * 2.2, wide * k), seed + n, 1))
        e = e + much * deep * k * np.clip(1 - fl / 0.40, 0, 1) ** 1.6
    f1, j1 = facets(w, np.array([0.50, 0.50 * up * 1.1, 0.50]) * k, seed + 41, 0.16, 0.036 * k)
    e = e + much * (f1 + 0.020 * k * np.clip(1 - j1 / (0.035 * k), 0, 1))
    slant = w @ np.float32([[0.80, 0.0, 0.1], [0.45, 0.9, 0.0], [0.1, 0.0, 1.0]]).T
    e = e + much * 0.035 * k * np.clip(1 - np.abs(noise(slant, (1.6 * k, 0.8 * k, 1.6 * k), seed + 53, 2)) / 0.05, 0, 1)  # a few cracks across
    out = sd.copy()
    out[near] = e
    return out


def stout(sd, sh, step, r, more):
    """Without what is thinner than 2 r (a needle, a knob on a neck) and reaches further than `more` out of the rest."""
    core = np.pad(sd.reshape(sh), 1, constant_values=9.0) < 0
    core[:, 0] = core[:, 1]
    core = nd.distance_transform_edt(core) * step > r
    lab, _ = nd.label(core)
    core = lab == np.argmax(np.bincount(lab.reshape(-1))[1:]) + 1
    return np.maximum(sd, (nd.distance_transform_edt(~core) * step - r)[1:-1, 1:-1, 1:-1].reshape(-1).astype(np.float32) - more)


def field(name):
    kind, seed, size, wide, _, _ = PIECES[name]
    if kind == 'stone':
        return stone(*STONE[seed])
    w, h, dp = size
    step = {'crag': 0.034, 'spur': 0.027, 'crop': 0.018}[kind] * (1.7 if FAST else 1.0)
    lo = np.array([-w / 2 - 0.45, UNDER - 0.1, -dp * 0.5 - 0.3])
    hi = np.array([w / 2 + 0.45, h + 0.25, dp * 0.5 + 1.0])
    P, sh = grid(lo, hi, step)
    rng = np.random.default_rng(seed)
    x, y, z = P.T
    # the plan of the columns at a height: they lean, wander and draw together
    slow = [noise(P * np.float32([1, 0, 1]) + np.float32([0, 0, 0]) + y[:, None] * np.float32([0, 1, 0]), (2.6, 6.5, 2.6), seed + 7 + a, 2) for a in range(2)]
    fine = [noise(P, (0.9, 4.2, 0.9), seed + 9 + a, 2) for a in range(2)]
    pull = 1.0 - {'crag': 0.17, 'spur': 0.20, 'crop': 0.28}[kind] * np.clip(y / h, -0.05, 1.1) + 0.13 * np.exp(-np.maximum(y, 0) / (0.16 * h))
    lean = rng.uniform(-0.10, 0.10)
    amp = {'crag': 0.26, 'spur': 0.22, 'crop': 0.14}[kind]
    q = np.stack([(x - lean * y) / pull + amp * slow[0] + 0.05 * wide * fine[0], (z + (0.10 if kind != 'crop' else 0.16) * y) / pull + amp * slow[1] + 0.05 * wide * fine[1]], -1)
    n = [int(np.ceil((w + 4) / wide)), int(np.ceil((dp + 4) / wide))]
    S = np.stack(np.meshgrid((np.arange(n[0]) - (n[0] - 1) / 2) * wide, (np.arange(n[1]) - (n[1] - 1) / 2) * wide * 0.9, indexing='ij'), -1).reshape(-1, 2)
    S = (S + rng.uniform(-0.40, 0.40, S.shape) * wide).astype(np.float32)
    u, v = S[:, 0] / (w / 2), S[:, 1] / (dp / 2)  # -1 to 1; v = 1 is the front
    r = rng.uniform(0, 1, len(S))
    if kind == 'crag':  # highest along the back, uneven, lower and lower towards the front and the sides
        top = 1.0 - 0.27 * np.abs(u) ** 1.7 - 0.52 * np.clip((v + 0.35) / 1.35, 0, 1) ** 1.1
        top *= 0.78 + 0.22 * r + 0.10 * np.sin(u * 2.7 + v * 1.9 + seed)
        top[np.argmax(top)] = 1.0
        keep = (np.abs(u) < 0.98) & (np.abs(v) < 0.88)
    elif kind == 'spur':  # a rib that comes down towards the front
        top = (1.0 - 0.80 * np.clip((v + 0.85) / 1.75, 0, 1) ** 0.85) * (1.0 - 0.62 * np.abs(u) ** 1.3) * (0.84 + 0.20 * r)
        top[np.argmax(top)] = 1.0
        keep = u ** 2 * (1.25 + 0.5 * v) + (v * 0.96) ** 4 < 0.95
    else:
        top = (1.0 - 0.45 * np.abs(u) ** 1.7 - 0.38 * np.clip(v, 0, 1)) * (0.70 + 0.34 * r)
        top[np.argmax(top)] = 1.0
        keep = u ** 2 + v ** 2 * 0.95 < 0.92
    high = np.where(keep, top * h, -1.0).astype(np.float32)
    tip = np.clip(high * rng.uniform(0.14, 0.28, len(S)), 0.5 * wide, 1.9 * wide).astype(np.float32)
    if kind == 'crop':
        tip = np.maximum(high * rng.uniform(0.35, 0.6, len(S)), 0.2).astype(np.float32)
    gap = np.sort(np.linalg.norm(S[:, None] - S[None], axis=2), axis=1)
    near = np.argsort(np.linalg.norm(S[:, None] - S[None], axis=2), axis=1)[:, 1:6]
    high = np.where(high > 0, np.minimum(high, np.sort(high[near], axis=1)[:, -3] + {'crag': 0.7, 'spur': 0.4, 'crop': 0.2}[kind]), high)  # (no needle by itself)
    more = h / high.max(); high, tip = high * np.float32(more), tip * np.float32(more)
    sd, who = columns(q, y, S, high, tip, (gap[:, 1:4].mean(1) * 0.60).astype(np.float32))
    # no furrow is deeper than this, and none goes through to the sky
    r = 0.62 * wide
    shut = np.pad(sd.reshape(sh), int(r / step) + 3, constant_values=9.0)
    shut = r - nd.distance_transform_edt(shut < r).astype(np.float32) * step
    k = int(r / step) + 3
    sd = np.minimum(sd * pull * 0.93, shut[k:-k, k:-k, k:-k].reshape(-1) + {'crag': 0.17, 'spur': 0.17, 'crop': 0.13}[kind] * wide)
    if kind == 'crag':  # a wall stands behind the ribs
        g = np.linspace(-w, w, 160)
        m = np.exp(-((g[:, None] - S[None, :, 0]) / (0.55 * wide)) ** 2) * (high > 0)
        wall = np.interp(q[:, 0], g, (m * np.maximum(high, 0)).sum(1) / (m.sum(1) + 1e-3) * np.clip((0.56 * w - np.abs(g)) / (0.16 * w), 0, 1) ** 0.5).astype(np.float32)
        k = np.arange(-w, w, 0.62)
        wall = wall + np.interp(q[:, 0], k + rng.uniform(-0.2, 0.2, len(k)), rng.uniform(-1.1, 0.7, len(k))).astype(np.float32)
        sd = np.minimum(sd, np.maximum(np.maximum(np.maximum(q[:, 1] - 0.02 * dp, -q[:, 1] - 0.42 * dp), np.abs(q[:, 0]) - 0.50 * w), (y - 0.86 * wall) * 0.5))
    sd = stout(sd, sh, step, 0.20 * wide, 0.01)
    thin = np.clip((y - (high - tip)[who]) / tip[who], 0, 1)  # (the points of the columns are not carved to threads)
    sd = skin(sd, P, seed, {'crag': 1.0, 'spur': 0.9, 'crop': 0.66}[kind], {'crag': 3.6, 'spur': 3.2, 'crop': 2.0}[kind], 1.0 - 0.6 * thin)
    sd = stout(sd, sh, step, 0.085 * wide, 0.14)
    sd = np.maximum(sd, UNDER - y)
    tone = np.clip(0.5 + rng.normal(0, 0.17, len(S)), 0, 1).astype(np.float32)[who]
    return nd.gaussian_filter(sd.reshape(sh), 0.8).astype(np.float32), tone.reshape(sh), lo, step


def stone(place, wide):
    """One stone of the owner's Rock Pile, cut out of his file, made larger; what it lacks at that size (cracks, grain) is laid on it."""
    bpy.ops.import_scene.gltf(filepath=STONES)
    ob = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    bpy.data.objects.remove(ob)
    x, y = place
    import scipy.sparse as sp
    _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True); inv = inv.reshape(-1)
    t = t[v[t][:, :, 2].min(1) > -0.034]  # (above this height his stones are lumps of their own)
    k = inv[t]
    e = np.r_[k[:, :2], k[:, 1:]]
    _, lab = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (inv.max() + 1,) * 2), directed=False)
    lab = lab[k[:, 0]]
    big = [n for n in np.argsort(-np.bincount(lab))[:8]]
    mids = [np.r_[v[t[lab == n]].reshape(-1, 3).min(0) + v[t[lab == n]].reshape(-1, 3).max(0)][:2] / 2 for n in big]
    t = t[lab == big[int(np.argmin([np.hypot(m[0] - x, m[1] - y) for m in mids]))]]
    p = v[t]
    nrm = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = np.linalg.norm(nrm, axis=1)
    rng = np.random.default_rng(5)
    pick = rng.choice(len(t), 160000, p=area / area.sum())
    a, b = rng.uniform(size=(2, len(pick), 1)); f = a + b > 1; a = np.where(f, 1 - a, a); b = np.where(f, 1 - b, b)
    q = p[pick, 0] * (1 - a - b) + p[pick, 1] * a + p[pick, 2] * b
    nn = (nrm / (area[:, None] + 1e-12))[pick]
    q = np.stack([q[:, 0] - x, q[:, 2] + 0.034, -(q[:, 1] - y)], -1)  # his z is up; here y is
    nn = np.stack([nn[:, 0], nn[:, 2], -nn[:, 1]], -1)
    k = wide / np.ptp(q[:, 0])
    q = (q * k).astype(np.float32)
    step = 0.016 * (1.7 if FAST else 1.0)
    lo = q.min(0) - 0.16
    lo[1] = -0.3
    P, sh = grid(lo, q.max(0) + 0.16, step)
    d, i = cKDTree(q).query(P, k=6, workers=-1)
    s = ((P[:, None] - q[i]) * nn[i]).sum(2).mean(1)
    sd = (np.where(s > 0, 1, -1) * d[:, 0]).astype(np.float32)
    sd = nd.gaussian_filter(sd.reshape(sh), 1.0).reshape(-1)
    under = P[:, 1] < 0.04  # (his stones are open below)
    sd = np.where(under, np.maximum(nd.map_coordinates(sd.reshape(sh), ((np.c_[P[:, 0], np.full(len(P), 0.05), P[:, 2]] - lo) / step).T, order=1), -0.28 - P[:, 1]), sd)
    sd = skin(sd.astype(np.float32), P, 700 + int(abs(x) * 1000), 0.62, 1.4, 0.28)
    return nd.gaussian_filter(sd.reshape(sh), 0.45).astype(np.float32), np.full(sh, 0.5, np.float32), lo, step


def surface(sd, lo, step):
    """Surface nets: a point in every cell the surface runs through, a square across every edge it cuts."""
    s = np.pad(sd, 1, constant_values=0.5)
    neg = s < 0
    n = np.array(s.shape) - 1
    acc = np.zeros((*n, 3), np.float32); cnt = np.zeros(n, np.int8)
    for ax in range(3):
        lo_, hi_ = [slice(None)] * 3, [slice(None)] * 3
        lo_[ax] = slice(0, -1); hi_[ax] = slice(1, None)
        cut = neg[tuple(lo_)] != neg[tuple(hi_)]
        I = np.argwhere(cut)
        a = s[tuple(lo_)][cut]; b = s[tuple(hi_)][cut]
        f = I.astype(np.float32); f[:, ax] += a / (a - b)
        o = [k for k in range(3) if k != ax]
        for da in (0, 1):
            for db in (0, 1):
                C = I.copy(); C[:, o[0]] -= da; C[:, o[1]] -= db
                ok = (C >= 0).all(1) & (C < n).all(1)
                C, g = C[ok], f[ok]
                np.add.at(acc, tuple(C.T), g); np.add.at(cnt, tuple(C.T), 1)
    has = cnt > 0
    num = np.full(n, -1, np.int64); num[has] = np.arange(has.sum())
    V = acc[has] / cnt[has][:, None]
    F = []
    for ax in range(3):
        o = [(ax + 1) % 3, (ax + 2) % 3]
        lo_, hi_ = [slice(None)] * 3, [slice(None)] * 3
        lo_[ax] = slice(0, -1); hi_[ax] = slice(1, None)
        a, b = neg[tuple(lo_)], neg[tuple(hi_)]
        for flip in (False, True):
            I = np.argwhere(a & ~b if not flip else ~a & b)
            I = I[(I[:, o[0]] > 0) & (I[:, o[1]] > 0) & (I[:, o[0]] < n[o[0]]) & (I[:, o[1]] < n[o[1]])]
            c = []
            for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                C = I.copy(); C[:, o[0]] -= 1 - da; C[:, o[1]] -= 1 - db
                c.append(num[tuple(C.T)])
            F.append(np.stack(c if not flip else c[::-1], -1))
    return (V - 1) * step + lo, np.concatenate(F)


def arrays(me):
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V)
    T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T)
    L = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', L)
    U = None
    if me.uv_layers:
        U = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', U); U = U.reshape(-1, 2)[L].reshape(-1, 3, 2)
    return V.reshape(-1, 3), T.reshape(-1, 3), U


def decimate(ob, goal):
    n = len(ob.data.polygons) * (2 if len(ob.data.polygons) and len(ob.data.polygons[0].vertices) == 4 else 1)
    if n > goal:
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = goal / n
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier='d')
    if DEBUG:
        print('  decimate', n, goal, len(ob.data.polygons), flush=True)


def new_object(V, F):
    me = bpy.data.meshes.new('m')
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).reshape(-1))
    k = F.shape[1]
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).reshape(-1))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', (np.arange(len(F)) * k).astype(np.int32))
    me.update(calc_edges=True); me.validate()
    ob = bpy.data.objects.new('m', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    return ob


def meshes(name, sd, lo, step):
    """The light mesh, unfolded, and the far one."""
    import scipy.sparse as sp
    kind, _, _, _, (tris, far), place = PIECES[name]
    shut = {'crag': 0.18, 'spur': 0.13, 'crop': 0.09, 'stone': 0.07}[kind]  # narrower furrows are only in the picture: the mesh closes them
    low = np.pad(sd, int(shut / step) + 3, constant_values=9.0)
    low = shut + 0.01 - nd.distance_transform_edt(low < shut) * step
    out = low > shut
    low = np.where(low > shut, nd.distance_transform_edt(out) * step, low).astype(np.float32)
    V, F = surface(nd.gaussian_filter(low, 1.0), lo - (int(shut / step) + 3) * step, step)
    g = sp.coo_matrix((np.ones(len(F) * 3), (F[:, :3].reshape(-1), F[:, 1:].reshape(-1))), (len(V),) * 2)
    _, lab = sp.csgraph.connected_components(g, directed=False)  # only the largest lump: a crumb would hang in the air
    F = F[lab[F[:, 0]] == np.bincount(lab).argmax()]
    used, inv = np.unique(F, return_inverse=True)
    ob = new_object(V[used], inv.reshape(-1, 4))
    for goal in (tris * 12, tris * 1.5 if kind != 'stone' else tris * 1.25):
        decimate(ob, goal)
    V, T, _ = arrays(ob.data)
    bpy.data.objects.remove(ob)
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
    drop = (V[T][:, :, 1].max(1) < (-0.25 if kind != 'stone' else -0.1)) | (nn[:, 1] < -0.85)
    if kind != 'stone':  # what the camera can't see however the game turns the piece (up to 50 degrees)
        drop |= np.max([nn @ np.array([np.sin(t) * 0.866, 0.5, np.cos(t) * 0.866]) for t in np.radians([-50, -25, 0, 25, 50])], axis=0) < 0.0
    T = T[~drop]
    g = sp.coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(V),) * 2)
    _, lab = sp.csgraph.connected_components(g, directed=False)  # (flakes that are left of what was dropped)
    lab = lab[T[:, 0]]
    T = T[np.bincount(lab)[lab] > 0.05 * len(T)]
    used, inv = np.unique(T, return_inverse=True)
    ob = new_object(V[used], inv.reshape(-1, 3))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=2.5 / place[2], area_weight=0.6, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=2.0 / place[2], shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    V, T, U = arrays(ob.data)
    decimate(ob, len(T) * far / tris)
    V2, T2, U2 = arrays(ob.data)
    bpy.data.objects.remove(ob)
    return (V, T, U), (V2, T2, U2)


def bake(sd, tone, lo, step, V, T, U, side):
    """The atlas square of a piece: every texel's place on the light mesh, moved onto the real surface."""
    pos = np.zeros((side, side, 3), np.float32); nrm = np.zeros((side, side, 3), np.float32); hit = np.zeros((side, side), bool)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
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
        nrm[y0 + yy[put], x0 + xx[put]] = fn[t]
        hit[y0 + yy[put], x0 + xx[put]] = True
    P = pos[hit].astype(np.float64)
    F = nrm[hit].astype(np.float64)

    def at(f, q, order=1):
        return nd.map_coordinates(f, ((q - lo) / step).T, order=order, mode='nearest', prefilter=False)
    # onto the surface along the light mesh's own direction: the nearest place where the field changes sign
    reach = 0.30 if side > 300 else 0.14
    best = np.full(len(P), 9.0); off = np.zeros(len(P)); s = np.linspace(reach, -reach, 41)
    old = at(sd, P + F * s[0])
    for k in range(1, len(s)):
        new = at(sd, P + F * s[k])
        cross = (old > 0) & (new <= 0)
        o = s[k - 1] + (s[k] - s[k - 1]) * old / np.where(cross, old - new, 1.0)
        ok = cross & (np.abs(o) < best)
        off[ok] = o[ok]; best[ok] = np.abs(o[ok])
        old = new
    P = P + F * off[:, None]
    lost = best > 8  # (the mesh closes a hollow that is deeper: these take the picture of what lies beside them)
    G = np.stack(np.gradient(nd.gaussian_filter(sd, 0.9), step), 0).astype(np.float32)
    N = np.stack([at(G[k], P) for k in range(3)], -1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-6
    turned = (N * F).sum(1) < -0.1
    N[turned] = F[turned]
    solid = (sd < 0).astype(np.float32)
    solid[:, np.arange(sd.shape[1]) * step + lo[1] < 0.0, :] = 1.0
    big = 1.0 if side > 300 else 0.55
    ao = np.ones(len(P))
    deep = np.zeros(len(P))
    for r, k in ((0.06 * big, 0.55), (0.18 * big, 0.85), (0.50 * big, 0.80), (1.0 * big, 0.55)):
        f = max(1, int(r / step / 6))
        small = solid[::f, ::f, ::f]
        b = nd.gaussian_filter(small, r / step / f, mode='nearest', truncate=2.5)
        c = nd.map_coordinates(b, ((P + N * r * 0.55 - lo) / step / f).T, order=1, mode='nearest') - 0.24
        ao *= np.clip(1 - k * c * 1.9, 0.10, 1.0)
        if 0.1 * big < r < 0.6 * big:
            deep += np.clip(c * 2.2, 0, 1) * 0.6
    fine = nd.gaussian_filter(sd, 0.045 * big / step) - 0.0
    edge = np.clip(0.5 + at(fine, P) * 17.0 / big, 0, 1)  # above the mean surface: worn and pale; below: a joint
    a = np.zeros((side, side, 4), np.float32); a[..., :3] = 0.5; a[..., 3] = 1
    a[hit] = np.c_[N * 0.5 + 0.5, ao]
    b = np.zeros((side, side, 3), np.float32); b[..., :2] = 0.5
    b[hit] = np.c_[edge, at(nd.gaussian_filter(tone, 1.0), P), np.clip(deep, 0, 1)]
    full = hit.mean()
    yy, xx = np.where(hit)
    hit[yy[lost], xx[lost]] = False
    idx = nd.distance_transform_edt(~hit, return_distances=False, return_indices=True)
    return a[tuple(idx)], b[tuple(idx)], full


def grain():
    """The fine grain of all the rock, a picture that goes on without a seam (one side = 4 units, v runs up): r, g: which way it leans, b: how
    deep it lies, a: tone of the broken face."""
    n = 512 if FAST else 1024
    rng = np.random.default_rng(3)
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)

    def wave(cu, cv, seed, x=u, y=v):  # smooth, `cu` and `cv` hills across and up
        g = np.random.default_rng(seed).normal(0, 0.62, (cv, cu))
        return nd.map_coordinates(g, [y.reshape(-1) * cv, x.reshape(-1) * cu], order=3, mode='grid-wrap').reshape(n, n)

    def broken(cu, cv, seed, lean, x, y):  # as facets(), in the plane
        r = np.random.default_rng(seed)
        G = np.stack([(np.tile(np.arange(cu), cv) + r.uniform(0, 1, cu * cv)) / cu, (np.repeat(np.arange(cv), cu) + r.uniform(0, 1, cu * cv)) / cv], -1)
        o, g = r.uniform(-1, 1, cu * cv), r.normal(0, lean, (cu * cv, 2))
        A9 = np.concatenate([G + [a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
        Q = np.stack([x % 1, y % 1], -1).reshape(-1, 2)
        d, i = cKDTree(A9 * [cu, cv]).query(Q * [cu, cv], k=2, workers=-1)
        c = i[:, 0]
        off = (Q - A9[c]) * [cu, cv]
        return (o[c % (cu * cv)] + (off * g[c % (cu * cv)]).sum(1)).reshape(n, n), (d[:, 1] - d[:, 0]).reshape(n, n), o[c % (cu * cv)].reshape(n, n)
    x = u + 0.022 * wave(5, 4, 1) + 0.008 * wave(17, 9, 2) + 0.003 * wave(50, 28, 3)
    y = v + 0.050 * wave(6, 4, 4) + 0.015 * wave(20, 12, 5)
    h = np.zeros((n, n))
    here = np.clip(0.5 + 1.1 * wave(7, 6, 6), 0, 1)  # (no line is as deep all along)
    there = np.clip(0.5 + 1.1 * wave(9, 8, 7), 0, 1)
    for cu, cv, deep, k, wide in ((9, 2, 0.085, 11, 0.40), (20, 4, 0.060, 12, 0.46), (42, 9, 0.026, 13, 0.46), (84, 20, 0.008, 14, 0.4)):
        h -= deep * np.clip(1 - np.abs(wave(cu, cv, k, x, y)) / wide, 0, 1) ** 1.5 * (0.35 + 0.65 * (here if k % 2 else there))
    f1, j1, tone = broken(11, 5, 21, 1.2, x, y)
    f2, j2, tone2 = broken(25, 13, 22, 1.2, x, y)
    f3, j3, _ = broken(60, 40, 23, 1.0, x, y)
    h += 0.036 * f1 + 0.017 * f2 + 0.005 * f3 - 0.050 * np.clip(1 - j1 / 0.13, 0, 1) * (0.3 + 0.7 * there) - 0.022 * np.clip(1 - j2 / 0.17, 0, 1) * (0.2 + 0.8 * here)
    h += 0.0022 * rng.normal(size=(n, n)) + 0.0035 * wave(160, 120, 41)
    h = nd.gaussian_filter(h, 0.6, mode='wrap')
    px = 4.0 / n
    gu = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px)
    gv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
    low = h - nd.gaussian_filter(h, 0.10 / px, mode='wrap')
    l = np.sqrt(1 + gu ** 2 + gv ** 2)
    out = np.stack([0.5 - 0.5 * gu / l, 0.5 - 0.5 * gv / l, np.clip(0.66 + low * 8.0, 0, 1), np.clip(0.5 + 0.28 * tone + 0.16 * tone2, 0, 1)], -1)
    return (out[::-1] * 255).round().astype(np.uint8)  # (the first row of a picture is its top)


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


def hides(V):
    """The points of a piece that reach furthest up in the picture: they decide what it hides. [x, y, z] in units."""
    out = []
    for a in np.linspace(V[:, 0].min(), V[:, 0].max(), 9)[:-1]:
        b = (V[:, 0] >= a) & (V[:, 0] <= a + np.ptp(V[:, 0]) / 8)
        if b.any():
            out.append(V[b][np.argmax(V[b][:, 1] * 0.8660254 - V[b][:, 2] * 0.5)].round(2).tolist())
    return out


def main():
    from PIL import Image
    os.makedirs(WORK, exist_ok=True)
    for name, (kind, seed, size, _, tris, place) in PIECES.items():
        if ONLY and name not in ONLY or '--atlas' in A or '--grain' in A:
            continue
        t = time.time()
        sd, tone, lo, step = field(name)
        t1 = time.time()
        near, far = meshes(name, sd, lo, step)
        a, b, full = bake(sd, tone, lo, step, *near, place[2])
        np.savez_compressed(os.path.join(WORK, name + '.npz'), a=(a * 255).round().astype(np.uint8), b=(b * 255).round().astype(np.uint8))
        write_glb(os.path.join(OUT, name + '.glb'), *near, place)
        write_glb(os.path.join(OUT, name + '_lo.glb'), *far, place)
        V = near[0]
        json.dump({'high': round(float(V[:, 1].max()), 2), 'wide': round(float(np.ptp(V[:, 0])), 2), 'deep': round(float(np.ptp(V[:, 2])), 2), 'hides': hides(V)}, open(os.path.join(WORK, name + '.json'), 'w'))
        print('PIECE_%s %d and %d triangles, %.0f%% of its square, box %s %s, %.0f + %.0f s' % (name, len(near[1]), len(far[1]), full * 100, V.min(0).round(2), V.max(0).round(2), t1 - t, time.time() - t1), flush=True)
    one = np.zeros((ATLAS, ATLAS, 4), np.uint8); two = np.zeros((ATLAS, ATLAS, 3), np.uint8)
    kit = {}
    if '--grain' in A:
        Image.fromarray(grain()).save(os.path.join(OUT, 'mo_grain.png'))
        return
    for name, (_, _, _, _, _, (x, y, s)) in PIECES.items():
        f = os.path.join(WORK, name + '.npz')
        if os.path.exists(f):
            d = np.load(f)
            one[y:y + s, x:x + s] = d['a']; two[y:y + s, x:x + s] = d['b']
            kit[name] = json.load(open(f[:-4] + '.json'))
    if ONLY and '--atlas' not in A:
        return
    Image.fromarray(grain()).save(os.path.join(OUT, 'mo_grain.png'))
    Image.fromarray(one).save(os.path.join(OUT, 'mo_rock_a.png'))  # (v runs down in glTF: row 0 is v = 0)
    Image.fromarray(two).save(os.path.join(OUT, 'mo_rock_b.png'))
    with open(os.path.join(OUT, 'mo_kit.json'), 'w') as f:
        f.write('{\n' + ',\n'.join('\t"%s": %s' % (k, json.dumps(v)) for k, v in kit.items()) + '\n}\n')


if __name__ == '__main__':
    main()
