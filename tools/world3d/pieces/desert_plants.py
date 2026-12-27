"""The Joshua tree, the tall cactus and the barrel cactus of the desert, made light from the owner's models without thinning them to shards
(S5-36): trunk, ribs and pictures are read off his surface; blades and spines are put on as thin solid spikes.

  w3 blender tools/world3d/pieces/desert_plants.py -- --in=<dir with joshua.glb tall.glb barrel.glb> --out=<dir>
     writes <dir>/desert_plants.blend, models_desert2_albedo.png, models_desert2_nrm.png (two layers side by side) and desert_plants.json
     --last=1: the barrels sunk to the ground, no flowers on the lighter tall cactus
  then tools/world3d/bake_piece.py on the .blend, out to <dir>

Layer 0: the bark of both Joshua trees and the blades; layer 1: the two cacti, their spines and flowers. Needs scipy.
"""
import bmesh, bpy, json, math, os, sys
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ND
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

O = dict((a[2:].split('=') + [''])[:2] for a in sys.argv if a.startswith('--'))
SIZE = 1024
ALB = np.zeros((2, SIZE, SIZE, 3), np.float32)  # sRGB 0 to 1, row 0 at the bottom as v = 0
NRM = np.zeros((2, SIZE, SIZE, 4), np.float32)  # normal x, y, roughness, cavity
NRM[..., :2], NRM[..., 2], NRM[..., 3] = .5, .75, 1
UP = np.array([0, 0, 1.])
PIECES = {}


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- his models

def bring(name):
    done = [o for k in bpy.data.collections if k.name.startswith('piece_') for o in k.objects]
    for o in [o for o in bpy.data.objects if o not in done]:
        bpy.data.objects.remove(o)
    for i in list(bpy.data.images):
        bpy.data.images.remove(i)
    bpy.ops.import_scene.gltf(filepath=os.path.join(O['in'], name + '.glb'))
    o = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in done][0]
    bpy.context.view_layer.update()
    me = o.data
    me.transform(o.matrix_world)
    me.calc_loop_triangles()
    co, uv = np.empty(len(me.vertices) * 3), np.empty(len(me.loops) * 2)
    t, l = np.empty(len(me.loop_triangles) * 3, int), np.empty(len(me.loop_triangles) * 3, int)
    me.vertices.foreach_get('co', co), me.uv_layers[0].data.foreach_get('uv', uv)
    me.loop_triangles.foreach_get('vertices', t), me.loop_triangles.foreach_get('loops', l)
    im = max((i for i in bpy.data.images if i.type == 'IMAGE'), key=lambda i: i.size[0])
    p = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(p)
    his = {'co': co.reshape(-1, 3), 't': t.reshape(-1, 3), 'uv': uv.reshape(-1, 2)[l].reshape(-1, 3, 2), 'im': p.reshape(im.size[1], im.size[0], 4)[..., :3].copy()}
    bpy.data.objects.remove(o)
    return his


def cast(bv, his, o, d, far):
    """Along each ray: how far, the picture's colour there (nan: nothing)."""
    n, side = len(o), his['im'].shape[0] - 1
    r, c = np.full(n, np.nan), np.full((n, 3), np.nan)
    for i, (oo, dd) in enumerate(zip(np.asarray(o).tolist(), np.asarray(d).tolist())):
        p, _, f, far_ = bv.ray_cast(oo, dd, far)
        if p is None:
            continue
        a, b, e = his['co'][his['t'][f]]
        v0, v1, v2 = b - a, e - a, np.array(p) - a
        k = max(v0 @ v0 * (v1 @ v1) - (v0 @ v1) ** 2, 1e-20)
        v, w = ((v1 @ v1) * (v2 @ v0) - (v0 @ v1) * (v2 @ v1)) / k, ((v0 @ v0) * (v2 @ v1) - (v0 @ v1) * (v2 @ v0)) / k
        u = (his['uv'][f, 0] * (1 - v - w) + his['uv'][f, 1] * v + his['uv'][f, 2] * w) % 1
        r[i], c[i] = far_, his['im'][int(u[1] * side), int(u[0] * side)]
    return r, c


def solid(his, h, shut, lid):
    """His model as filled blocks of size h; holes up to 2 x shut blocks count as closed."""
    co, t = his['co'], his['t']
    lo = co.min(0) - (shut + 4) * h
    n = np.ceil((co.max(0) - lo) / h).astype(int) + shut + 5
    a, b, c = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]
    p = np.concatenate([co] + [a * w[0] + b * w[1] + c * w[2] for w in ((1/3, 1/3, 1/3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.5, .5, 0), (0, .5, .5), (.5, 0, .5))])
    g = np.zeros(n, bool)
    g[tuple(((p - lo) / h).astype(int).T)] = True
    near = ND.distance_transform_edt(~g) <= shut
    if lid:  # his foot is open
        z = int((co[:, 2].min() - lo[2]) / h)
        q = ((co[co[:, 2] < co[:, 2].min() + .03] - lo) / h).astype(int)
        flat = np.zeros(n[:2], bool)
        flat[q[:, 0], q[:, 1]] = True
        near[:, :, z:z + 2] |= ND.binary_fill_holes(ND.binary_closing(flat, iterations=12))[:, :, None]
    lab, _ = ND.label(~near)
    return (ND.distance_transform_edt(lab != lab[0, 0, 0]) > shut) | g, lo


def largest(g):
    lab, k = ND.label(g)
    return lab == 1 + np.argmax(ND.sum(g, lab, range(1, k + 1)))


def ways(dt, lo, h, root, tips):
    """From each tip to the root through the thick of the wood."""
    ids = np.full(dt.shape, -1)
    inside = dt > 0
    ids[inside] = np.arange(inside.sum())
    at = np.argwhere(inside)
    A, B, W = [], [], []
    for s in [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, -1, 0), (1, 0, 1), (1, 0, -1), (0, 1, 1), (0, 1, -1)]:
        q = at + s
        ok = ((q >= 0) & (q < dt.shape)).all(1)
        a, q = at[ok], q[ok]
        j = ids[tuple(q.T)]
        a, q, j = a[j >= 0], q[j >= 0], j[j >= 0]
        A.append(ids[tuple(a.T)]), B.append(j)
        W.append(math.sqrt(np.dot(s, s)) / np.minimum(dt[tuple(a.T)], dt[tuple(q.T)]) ** 2.5)
    net = coo_matrix((np.concatenate(W), (np.concatenate(A), np.concatenate(B))), (len(at), len(at))).tocsr()
    tree = cKDTree(at * h + lo)
    _, before = dijkstra(net, directed=False, indices=tree.query(root)[1], return_predecessors=True)
    out = []
    for p in tips:
        i, line = tree.query(p)[1], []
        while i >= 0:
            line.append(at[i] * h + lo)
            i = before[i]
        out.append(ND.gaussian_filter1d(np.array(line), 6, axis=0, mode='nearest'))
    return out


# ---- baking: his surface into the pictures

def raster(uv, size):
    """uv: triangles x 3 x 2 in texels -> texel rows, columns, triangle, weights."""
    out = []
    for i, q in enumerate(uv):
        lo, hi = np.floor(q.min(0) - 1).astype(int).clip(0, size - 1), np.ceil(q.max(0) + 1).astype(int).clip(0, size - 1)
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        p = np.stack([x.ravel() + .5, y.ravel() + .5], 1)
        d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9:
            continue
        w1 = ((p[:, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (p[:, 1] - q[0, 1])) / d
        w2 = ((q[1, 0] - q[0, 0]) * (p[:, 1] - q[0, 1]) - (p[:, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])) / d
        w = np.stack([1 - w1 - w2, w1, w2], 1)
        ok = w.min(1) > -.02
        out.append((y.ravel()[ok], x.ravel()[ok], np.full(ok.sum(), i), w[ok]))
    return [np.concatenate(k) for k in zip(*out)]


def texels(me):
    """Each texel that the mesh covers: row, column, place, and its normal, tangent, bitangent as the game will have them."""
    me.calc_loop_triangles()
    me.calc_tangents()
    n = len(me.loops)
    get = lambda src, k, w: (src.foreach_get(k, buf := np.empty(n * w, np.float32)), buf.reshape(n, w))[1]
    uv, no, ta, si = get(me.uv_layers[0].data, 'uv', 2), get(me.loops, 'normal', 3), get(me.loops, 'tangent', 3), get(me.loops, 'bitangent_sign', 1)
    vi = np.empty(n, int)
    me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)[vi]
    t = np.empty(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get('loops', t)
    t = t.reshape(-1, 3)
    y, x, f, w = raster(uv[t] * SIZE, SIZE)
    mix = lambda a: (a[t[f]] * w[..., None]).sum(1)
    N, T = unit(mix(no)), unit(mix(ta))
    return y, x, mix(co), N, T, np.cross(N, T) * si[t[f]][:, 0]


def store(layer, y, x, colour, normal, N, T, B, rough, cavity):
    ALB[layer, y, x] = colour
    q = np.stack([(normal * T).sum(1), (normal * B).sum(1), (normal * N).sum(1)], 1)
    q[:, 2] = np.maximum(q[:, 2], .35)
    q = unit(q)
    NRM[layer, y, x] = np.stack([q[:, 0] * .5 + .5, q[:, 1] * .5 + .5, np.broadcast_to(rough, len(y)), np.broadcast_to(cavity, len(y))], 1)


def spread(layer, box, y, x):
    """What was baked in the box grows over the gaps between."""
    x0, y0, x1, y1 = box
    m = np.ones((SIZE, SIZE), bool)
    m[y, x] = False
    m = m[y0:y1, x0:x1]
    i = ND.distance_transform_edt(m, return_distances=False, return_indices=True)
    for a in (ALB, NRM):
        k = a[layer, y0:y1, x0:x1]
        k[:] = k[i[0], i[1]]


# ---- parts of pieces

class Part:
    """Triangles with corners of their own: places, uv, normals."""
    def __init__(self, layer):
        self.layer, self.p, self.uv, self.n = layer, [], [], []

    def tri(self, p, uv, n=None):
        p = np.asarray(p, float)
        if n is None:
            n = np.repeat(unit(np.cross(p[1] - p[0], p[2] - p[0]))[None], 3, 0)
        self.p.append(p), self.uv.append(uv), self.n.append(n)

    def moved(self, f, turn=None):
        q = Part(self.layer)
        q.p, q.uv, q.n = [f(p) for p in self.p], list(self.uv), [turn(n) if turn else n for n in self.n]
        return q


def spike(part, root, way, long, wide, up, strip, thick=.45, sides=3):
    """A stiff blade or spine: a flat underside and two upper faces with a ridge between them, one point at the end. strip: x0, y0, x1, y1 in texels, root to point along y."""
    way = unit(way)
    side = np.cross(way, up)
    side = unit(side) if np.linalg.norm(side) > .05 else unit(np.cross(way, [1, .3, 0]))
    top = np.cross(side, way)
    L, R, K, T = root - side * wide / 2, root + side * wide / 2, root + top * wide * thick, root + way * long
    x0, y0, x1, y1 = [(v + (.5 if i < 2 else -.5)) / SIZE for i, v in enumerate(strip)]
    m = (x0 + x1) / 2
    part.tri([L, T, K], [(x0, y0), (m, y1), (m, y0)])
    part.tri([K, T, R], [(m, y0), (m, y1), (x1, y0)])
    if sides > 2:
        part.tri([R, T, L], [(x1, y0), (m, y1), (x0, y0)])


def mesh_part(me, layer):
    """A Blender mesh as a part, with its smooth normals."""
    q = Part(layer)
    me.calc_loop_triangles()
    uv, no = me.uv_layers[0].data, me.corner_normals
    for t in me.loop_triangles:
        q.p.append(np.array([me.vertices[v].co[:] for v in t.vertices]))
        q.uv.append([uv[l].uv[:] for l in t.loops])
        q.n.append(np.array([no[l].vector[:] for l in t.loops]))
    return q


def piece(name, parts, sink, about):
    """All parts as one object in a collection piece_<name>; corners that agree in everything are one."""
    p, uv, n = [np.concatenate([np.array(getattr(q, k), float).reshape(-1, w) for q in parts if q.p]) for k, w in (('p', 3), ('uv', 2), ('n', 3))]
    layer = np.concatenate([np.full(len(q.p), q.layer) for q in parts if q.p])
    f = unit(np.cross(p[1::3] - p[::3], p[2::3] - p[::3]))
    seen = (f[:, 2] > -.87) | (np.abs(f).sum(1) < .5)  # (the camera looks down at 30 degrees, whichever way a plant is turned)
    p, uv, n = [a[np.repeat(seen, 3)] for a in (p, uv, n)]
    layer = layer[seen]
    if 'last' in O and 'barrel' in name:  # (its body is open below and starts a little over the ground)
        sink += min(float(q[:, 2].min()) for q in parts[0].p)
    p = p - [0, 0, sink]
    _, first, back = np.unique(np.round(np.concatenate([p * 2e4, uv * 2e4, n * 50], 1)).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    back = back.reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.from_pydata(p[first].tolist(), [], back.tolist())
    u = me.uv_layers.new(name='UVMap')
    u.data.foreach_set('uv', uv[first][back.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.normals_split_custom_set(unit(n)[first][back.ravel()].tolist())
    at = sorted(set(layer.tolist()))
    for k in at:
        m = bpy.data.materials.new('%s_%d' % (name, k))
        m['layer'], m['tint'], m['shade'] = k, (1.0, 1.0, 1.0), about.get('shade', .7)
        me.materials.append(m)
    me.polygons.foreach_set('material_index', [at.index(v) for v in layer])
    ob = bpy.data.objects.new(name, me)
    k = bpy.data.collections.new('piece_' + name)
    bpy.context.scene.collection.children.link(k)
    k.objects.link(ob)
    k['high'] = not about.get('ground', False)
    big = np.ptp(p, axis=0)
    base = name[:-3] if name.endswith('_lo') else name
    if base == name:
        PIECES[base] = {'size': [round(float(big[0]), 2), round(float(big[2]), 2), round(float(big[1]), 2)], 'array': 'models_desert2', 'lod': [len(back)]}
    else:
        PIECES[base]['lod'].append(len(back))
    print('PIECE_', name, len(back), 'triangles', len(first), 'corners', big.round(2), flush=True)


def strip(layer, box, ends, across=.12, seed=0, rough=.7, streak=.10, light=1.):
    """A long leaf's picture: colours from root to point (place, sRGB), a pale rim and streaks along it."""
    x0, y0, x1, y1 = box
    v, u = np.linspace(0, 1, y1 - y0), np.linspace(-1, 1, x1 - x0)
    c = np.stack([np.interp(v, [e[0] for e in ends], [e[1][k] / 255 for e in ends]) for k in range(3)], 1)
    rng = np.random.default_rng(seed)
    lines = ND.gaussian_filter1d(rng.normal(size=x1 - x0), 1.2)
    lines /= np.abs(lines).max()
    cloud = ND.gaussian_filter(rng.normal(size=(y1 - y0, x1 - x0)), (7, 2))
    cloud /= np.abs(cloud).max()
    k = 1 + across * np.abs(u)[None] ** 3 + streak * lines[None] + .10 * cloud
    ALB[layer, y0:y1, x0:x1] = np.clip(c[:, None] * k[..., None] * light, 0, 1)
    NRM[layer, y0:y1, x0:x1] = .5, .5, rough, 1


# ---- the Joshua tree

TIPS = {0: (-.402, -.171, .119), 1: (.339, -.315, .167), 2: (-.194, .312, .231), 3: (-.309, -.062, .359), 4: (.200, .285, .270), 5: (-.202, .163, .363),  # the middles of
        6: (-.135, -.229, .360), 7: (-.167, -.088, .430), 8: (.200, -.199, .242), 11: (.382, -.061, .220), 12: (.225, -.091, .263), 13: (.053, -.054, .439)}  # his leaf clumps (mean shift over his green faces)
TREES = {'de_joshua': {'tips': [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13], 'bud': 4, 'seed': 3, 'box': (0, 448, 1024, 896)},
         'de_joshua_b': {'tips': [0, 1, 2, 4, 6, 7, 11], 'bud': 2, 'seed': 11, 'box': (0, 0, 1024, 448)}}
LEAF = [(8 + i * 40, 904, 40 + i * 40, 1016) for i in range(5)]
DEAD = [(208 + i * 40, 904, 240 + i * 40, 1016) for i in range(3)]
BUD = (336, 904, 400, 1016)


def net(f):
    """The skin where f = 0 (f > 0 inside), blocks of one: places, four-cornered faces that look outwards (surface nets)."""
    s = f > 0
    e = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)), ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)),
         ((1, 0, 1), (1, 1, 1)), ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]
    cut = lambda a, o: a[tuple(slice(k, n - 1 + k) for k, n in zip(o, a.shape))]
    total, count = np.zeros(tuple(n - 1 for n in f.shape) + (3,)), np.zeros(tuple(n - 1 for n in f.shape))
    for a, b in e:
        fa, fb = cut(f, a), cut(f, b)
        m = (fa > 0) != (fb > 0)
        t = np.where(m, fa / np.where(m, fa - fb, 1), 0)
        for k in range(3):
            total[..., k] += m * (a[k] + (b[k] - a[k]) * t)
        count += m
    ids = np.full(count.shape, -1)
    on = count > 0
    ids[on] = np.arange(on.sum())
    place = np.argwhere(on) + total[on] / count[on][:, None]
    faces = []
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        step = [0, 0, 0]
        step[k] = 1
        a, b = s[tuple(slice(0, n - d) for n, d in zip(s.shape, step))], s[tuple(slice(d, n) for n, d in zip(s.shape, step))]
        for way in (True, False):
            q = np.argwhere((a != b) & (a == way))
            q = q[(q[:, i] > 0) & (q[:, j] > 0) & (q < np.array(ids.shape)).all(1)]
            di, dj = np.eye(3, dtype=int)[i], np.eye(3, dtype=int)[j]
            four = np.stack([ids[tuple((q - x).T)] for x in (di + dj, dj, 0 * di, di)], 1)
            faces.append(four if way else four[:, ::-1])
    faces = np.concatenate(faces)
    return place, faces[(faces >= 0).all(1)]


def thin(me, want):
    ob = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = want / sum(len(f.vertices) - 2 for f in me.polygons)
    bpy.ops.object.modifier_apply(modifier='d')
    me = ob.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return ob


def wood(filled, lo, h, lines, tips, rest):
    """His trunk and branches without the leaves: what stays when everything thinner than a branch is worn off; at the tips a plain round stick. As a field, > 0 inside."""
    dt = ND.distance_transform_edt(filled) * h
    z = (np.arange(filled.shape[2]) * h + lo[2])[None, None]
    worn = lambda r: ND.distance_transform_edt(dt <= r) * h
    body = ND.distance_transform_edt(~(dt > .020)) * h <= .020
    body = largest(np.where(z < -.385, dt > 0, body))
    near = np.ones(filled.shape, bool)
    for i in tips:
        near[tuple(((lines[i] - lo) / h).astype(int).T)] = False
    off, i = ND.distance_transform_edt(near, return_indices=True)
    body &= (off * h < np.minimum(dt[tuple(i)] * 1.2 + .006, .046)) | (z < -.20)  # (no lumps where a branch has gone or many meet)
    at = np.stack(np.meshgrid(*[np.arange(n) for n in filled.shape], indexing='ij'), -1).reshape(-1, 3) * h + lo
    far = np.full(len(at), 9.)
    for q in rest.values():  # the lump in the middle of each clump of leaves goes, and a whole branch that this tree has not
        far = np.minimum(far, np.linalg.norm(at - q, axis=1))
    body &= far.reshape(filled.shape) > .105
    field = np.where(body, ND.distance_transform_edt(body), -ND.distance_transform_edt(~body)) * h
    # the sticks: along each way, as thick as his branch, thinner to the tip
    sticks = np.full(filled.shape, -9.)
    for i in tips:
        line = lines[i]
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        keep = far <= .42
        thick = np.clip(dt[tuple(((line - lo) / h).astype(int).T)] * .95, .020, .034)
        thick = np.minimum(thick, .019 + far * .17)
        for p, r in list(zip(line[keep], thick[keep]))[::2]:
            a, b = np.maximum(((p - lo) / h - r / h - 4).astype(int), 0), ((p - lo) / h + r / h + 5).astype(int)
            box = tuple(slice(u, v) for u, v in zip(a, b))
            g = np.stack(np.meshgrid(*[np.arange(u, min(v, n)) for u, v, n in zip(a, b, filled.shape)], indexing='ij'), -1) * h + lo
            sticks[box] = np.maximum(sticks[box], r - np.linalg.norm(g - p, axis=-1))
    k = .012  # they grow into one another
    t = np.clip(.5 + .5 * (field - sticks) / k, 0, 1)
    field = sticks * (1 - t) + field * t + k * t * (1 - t)
    field = np.where(z < -.40, ND.gaussian_filter(field, .7), ND.gaussian_filter(field, 2.0))
    keep = largest(field > 0)
    return np.where(~keep & (field > 0), -h, field)


def joshua():
    his = bring('joshua')
    S = 3.21 / np.ptp(his['co'][:, 2])
    foot = his['co'][his['co'][:, 2] < his['co'][:, 2].min() + .08][:, :2].mean(0)
    low = his['co'][:, 2].min()
    h = .004
    filled, lo = solid(his, h, 3, True)
    dt = ND.distance_transform_edt(ND.binary_erosion(filled)) * h
    names = list(TIPS)
    lines = dict(zip(names, ways(dt, lo, h, [foot[0], foot[1], -.40], [TIPS[i] for i in names])))
    # his bark: every face that is not green
    f = his['t']
    u = his['uv'].mean(1) % 1
    side = his['im'].shape[0] - 1
    c = his['im'][(u[:, 1] * side).astype(int), (u[:, 0] * side).astype(int)]
    mid = his['co'][f].mean(1)
    nor = unit(np.cross(his['co'][f[:, 1]] - his['co'][f[:, 0]], his['co'][f[:, 2]] - his['co'][f[:, 0]]))
    brown = (c[:, 0] > c[:, 1] * 1.08) & (c.max(1) > .04)
    bark = cKDTree(mid[brown])
    bc, bn = c[brown], nor[brown]
    for i, (a, b) in enumerate((((92, 100, 46), (140, 148, 76)), ((82, 94, 48), (124, 138, 74)), ((108, 110, 50), (160, 158, 84)), ((74, 88, 48), (108, 124, 68)), ((98, 106, 58), (150, 156, 92)))):
        strip(0, LEAF[i], [(0, (150, 140, 92)), (.10, a), (.55, b), (.88, b), (1, (112, 78, 48))], seed=i, light=1.10)
    for i, (a, b) in enumerate((((128, 98, 60), (176, 146, 96)), ((112, 82, 52), (156, 122, 78)), ((140, 114, 76), (188, 162, 114)))):
        strip(0, DEAD[i], [(0, a), (.5, b), (1, tuple(v * .8 for v in a))], seed=20 + i, rough=.85, streak=.18)
    strip(0, BUD, [(0, (120, 128, 70)), (.6, (190, 192, 130)), (1, (216, 212, 160))], seed=40)
    for name, tree in TREES.items():
        rest = {i: p for i, p in TIPS.items()}
        fld = wood(filled, lo, h, lines, tree['tips'], rest)
        p, faces = net(fld)
        me = bpy.data.meshes.new('wood')
        me.from_pydata((p * h + lo).tolist(), [], faces.tolist())
        me.validate()
        ob = thin(me, 1750)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.004, scale_to_bounds=False)
        bpy.ops.uv.pack_islands(rotate=True, margin=.004)
        bpy.ops.object.mode_set(mode='OBJECT')
        me = ob.data
        x0, y0, x1, y1 = tree['box']
        q = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get('uv', q)
        q = q.reshape(-1, 2)
        q -= q.min(0)
        q = q / q.max(0) * [(x1 - x0 - 8) / SIZE, (y1 - y0 - 8) / SIZE] + [(x0 + 4) / SIZE, (y0 + 4) / SIZE]
        me.uv_layers[0].data.foreach_set('uv', q.astype(np.float32).ravel())
        y, x, at, N, T, B = texels(me)
        d, i = bark.query(at, 6, distance_upper_bound=.05)
        got = np.isfinite(d)
        ii = np.where(got, i, 0)
        w = np.where(got, 1 / (d + .002) ** 2 * np.maximum((bn[ii] * N[:, None]).sum(2), .02), 0)
        tot = w.sum(1, keepdims=True)
        colour = (bc[ii] * w[..., None]).sum(1) / np.maximum(tot, 1e-9)
        normal = unit((bn[ii] * w[..., None]).sum(1) + N * tot * .35 + N * 1e-6)
        lum = colour @ [.3, .55, .15]
        # his picture is nearly black in places: brought up, its shape kept
        k = .055 + .80 * lum
        colour = colour / np.maximum(lum, .02)[:, None]
        colour = np.clip(colour, .55, 1.5) * .65 + np.array([1.20, .97, .74]) * .35
        shag, lean = shaggy(at, N, [lines[i] for i in tree['tips']])
        colour = colour * (k * (1 + .42 * shag) + .035 * shag)[:, None]
        store(0, y, x, np.clip(colour, 0, 1), unit(normal + lean), N, T, B, .9, np.clip(.92 + .25 * shag, .6, 1))
        spread(0, tree['box'], y, x)
        trunk = {'': mesh_part(me, 0)}
        ob2 = thin(me.copy(), 760)
        trunk['_lo'] = mesh_part(ob2.data, 0)
        place = lambda p: (np.asarray(p) - [foot[0], foot[1], low]) * S
        for level, blades, dead, wide in (('', 62, 15, 1.0), ('_lo', 28, 6, 1.45)):
            rng = np.random.default_rng(tree['seed'])
            leaves = Part(0)
            for i in tree['tips']:
                line = lines[i]
                far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
                tip = place(line[0])
                axis = unit(line[0] - line[np.searchsorted(far, .07)])
                axis = unit(axis + UP * .35)
                rosette(leaves, tip, axis, blades, dead, wide, rng, .385 * rng.uniform(.92, 1.08))
                if i == tree['bud']:
                    buds(leaves, tip, axis, rng, 14 if not level else 6)
            hang = Part(0)  # what still hangs under his branches of the leaves of other years
            for i in tree['tips']:
                line = lines[i]
                far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
                for k in range(9 if not level else 3):
                    j = np.searchsorted(far, rng.uniform(.10, .30))
                    if j >= len(line) - 8:
                        continue
                    w = unit(line[j + 8] - line[j])
                    o = unit(np.cross(w, unit(rng.normal(size=3))) - UP * .7)
                    o = unit(o - w * (o @ w))
                    r = min(dt[tuple(((line[j] - lo) / h).astype(int))], .040) * .85
                    spike(hang, place(line[j] + o * r), unit(w * .75 + o * .75 - UP * .25), rng.uniform(.13, .24), .062 * wide, o, DEAD[rng.integers(len(DEAD))])
            parts = [trunk[level].moved(place), leaves, hang]
            if name == 'de_joshua_b':
                parts = [bend(q) for q in parts]
            piece(name + level, parts, .075, {'shade': .66})
        for o in (ob, ob2):
            bpy.data.objects.remove(o)


def shaggy(at, N, lines):
    """The fibres of the bark: old leaves that lie on one another like shingles and point to the root. How high (-1 to 1) and how the skin leans."""
    rng = np.random.default_rng(1)
    p = np.concatenate(lines)
    way = np.concatenate([unit(np.gradient(q, axis=0)) for q in lines])
    run = np.concatenate([np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))] for q in lines])
    _, i = cKDTree(p).query(at, 5)
    w = unit(way[i].mean(1))
    s = run[i[:, 0]] + ((at - p[i[:, 0]]) * w).sum(1)
    side = unit(np.cross(w, N))
    a = unit(np.cross(w, [.2, .97, .1]))
    b = np.cross(w, a)
    off = at - p[i[:, 0]]
    t = np.arctan2((off * b).sum(1), (off * a).sum(1)) / (2 * np.pi)
    def tile(cu, cv, seed):  # a cell of noise with shingles: high at its lower end
        g = np.random.default_rng(seed)
        n = g.uniform(-1, 1, (64, cu))
        def f(t, s):
            u = np.mod(t, 1) * cu
            iu = np.floor(u).astype(int) % cu
            v = s * cv + n[7, iu] * 3
            iv = np.floor(v).astype(int)
            fu, fv = u - np.floor(u), v - iv
            edge = np.minimum(fu, 1 - fu) * 2
            return n[iv % 64, iu] * .62 + (fv - .5) * .42 + smooth(0, .6, edge) * 1.0 - .72
        return f
    big, small = tile(12, 7, 3), tile(31, 13, 4)
    f = lambda t, s: .62 * big(t, s) + .38 * small(t, s)
    h = np.clip(f(t, s), -1, 1)
    e = .006
    dt = np.clip((f(t + e, s) - f(t - e, s)), -.7, .7)
    ds = np.clip((f(t, s + .004) - f(t, s - .004)), -.7, .7)
    round_ = np.cross(w, off)
    sign = np.sign((side * round_).sum(1))[:, None]
    lean = -(side * sign * dt[:, None] * .85 + w * ds[:, None] * .35)
    flat = (at[:, 2] > -.40)[:, None]
    return h, lean * flat


def bend(part):
    """The second tree: his from the other side, wrung a little round its trunk and lower."""
    q = Part(part.layer)
    def f(p):
        a = .55 * smooth(.6, 3.0, p[:, 2])
        x, y = -p[:, 0] * 1.06 + .10 * smooth(.3, 2.5, p[:, 2]), p[:, 1] * 1.06
        return np.stack([x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), p[:, 2] * .88], 1)
    for p, uv, n in zip(part.p, part.uv, part.n):
        e = 1e-3
        m = f(p)
        t1 = unit(np.cross(n, [.3, .5, .81]))
        t2 = np.cross(n, t1)
        k = -np.cross((f(p + t1 * e) - m) / e, (f(p + t2 * e) - m) / e)  # (mirrored)
        q.p.append(m[::-1]), q.uv.append(list(uv)[::-1]), q.n.append(unit(k)[::-1])
    return q


def rosette(part, tip, axis, blades, dead, wide, rng, long):
    """Stiff blades that stand out all round a branch's end, the young ones upright in the middle, and the dead ones laid back along the branch."""
    a = unit(np.cross(axis, [.31, .52, .2]))
    b = np.cross(axis, a)
    turn = rng.uniform(0, 6.28)
    for k in range(blades):
        t = (k + .5) / blades
        round_ = turn + k * 2.39996 + rng.normal(0, .10)
        lean = math.radians(6 + 104 * t ** .72) + rng.normal(0, .05)
        out = a * math.cos(round_) + b * math.sin(round_)
        way = axis * math.cos(lean) + out * math.sin(lean)
        way = unit(way + UP * .06)
        size = long * (.74 + .30 * math.sin(math.pi * min(t * 1.15 + .12, 1))) * rng.uniform(.9, 1.08)
        root = tip + axis * (.075 - .16 * t) + out * .030
        spike(part, root, way, size, .056 * wide, axis * .3 + UP, LEAF[rng.integers(len(LEAF))])
    for k in range(dead):
        round_ = turn + k * 2.39996 + rng.normal(0, .15)
        lean = math.radians(rng.uniform(116, 156))
        out = a * math.cos(round_) + b * math.sin(round_)
        way = unit(axis * math.cos(lean) + out * math.sin(lean) - UP * .35)
        root = tip - axis * rng.uniform(.10, .17) + out * .055
        spike(part, root, way, long * rng.uniform(.62, .92), .056 * wide, out + UP * .5, DEAD[rng.integers(len(DEAD))])


def buds(part, tip, axis, rng, count):
    """His bunch of pale green buds on one tip."""
    a = unit(np.cross(axis, [.31, .52, .2]))
    b = np.cross(axis, a)
    x0, y0, x1, y1 = [v / SIZE for v in BUD]
    for k in range(count):
        t = (k + .5) / count
        out = a * math.cos(k * 2.4) + b * math.sin(k * 2.4)
        big = .078 * (1.1 - .4 * t) * (1 if count > 6 else 1.5)
        c = tip + axis * (.17 + .22 * t) + out * .085 * (1 - t) ** .5
        up = unit(axis + out * .8)
        s = unit(np.cross(up, [.2, .9, .1]))
        q = np.cross(up, s)
        ring = [c + (s * math.cos(v) + q * math.sin(v)) * big * .62 for v in (0, 2.09, 4.19)]
        for i in range(3):
            r0, r1 = ring[i], ring[(i + 1) % 3]
            for end, v, flip in ((c + up * big, y1 - .004, False), (c - up * big, y0 + .004, True)):
                p = [r0, r1, end] if not flip else [r1, r0, end]
                n = unit(np.array(p) - c)
                part.tri(p, [(x0 + .01, (y0 + y1) / 2), (x1 - .01, (y0 + y1) / 2), ((x0 + x1) / 2, v)], n)


# ---- the cacti

BOX = {'trunk': (0, 320, 352, 1024), 'arm0': (352, 704, 576, 1024), 'arm1': (576, 704, 800, 1024), 'arm2': (800, 704, 1024, 1024), 'arm3': (352, 384, 576, 704), 'barrel': (0, 0, 1024, 320),
       'crown': (576, 448, 832, 704)}
SPINE = [(840 + i * 24, 576, 860 + i * 24, 696) for i in range(4)]  # pale, straw, red, dark
FLOWER = [(840, 456, 900, 568), (912, 456, 972, 568)]  # white with a yellow heart, yellow and red


class Stem:
    """A ribbed body read off his surface: over v (0 at the root, 1 at the tip) and round it the distance from its middle line, and the colours."""
    def __init__(self, his, bv, line, cap, far, rows=320, cols=240):
        line = np.asarray(line, float)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        self.long = run[-1]
        self.cap = cap  # how much of v is the round end
        v = np.linspace(0, 1, rows)
        self.v, self.th = v, np.linspace(0, 2 * np.pi, cols, endpoint=False)
        s = np.minimum(v / (1 - cap), 1) * run[-1]
        self.mid = np.stack([np.interp(s, run, line[:, k]) for k in range(3)], 1)
        way = unit(np.gradient(ND.gaussian_filter1d(self.mid, 5, axis=0, mode='nearest'), axis=0) + 1e-12 * UP)
        flat = np.linalg.norm(np.gradient(self.mid, axis=0), axis=1) < 1e-7
        for i in range(1, rows):
            if flat[i]:
                way[i] = way[i - 1]
        a = np.zeros((rows, 3))
        a[-1] = unit(np.cross(way[-1], [0, 1, 0]))  # (the ends of all stems look up: their ribs count from the same side)
        for i in range(rows - 2, -1, -1):
            a[i] = unit(a[i + 1] - way[i] * (a[i + 1] @ way[i]))
        self.way, self.a, self.b = way, a, np.cross(way, a)
        self.pol = np.clip((v - (1 - cap)) / max(cap, 1e-9), 0, 1) * math.radians(88)
        o = np.repeat(self.mid[:, None], cols, 1)
        for again in (True, False):
            r, c = cast(bv, his, o.reshape(-1, 3), self.dirs().reshape(-1, 3), far)
            self.r = self.clean(r.reshape(rows, cols))
            if again:  # his ribs wind round the stem: the way round is counted along with them, so that a rib runs straight up in the picture
                q = self.r / ND.gaussian_filter1d(self.r, cols / 10, axis=1, mode='wrap') - 1
                f = np.fft.rfft(q, axis=1)
                f[:, :6], f[:, 40:] = 0, 0
                off = np.zeros(rows)
                like = f[int(rows * .72)].copy()
                steps = np.arange(-6, 6.01, .25)
                waves = np.arange(f.shape[1])
                for order in (range(int(rows * .72), rows), range(int(rows * .72), -1, -1)):
                    like, now = f[int(rows * .72)].copy(), 0.
                    for i in order:
                        turn = np.exp(2j * np.pi * waves[None] * (now + steps[:, None]) / cols)
                        fit = (turn * f[i][None] * np.conj(like)[None]).real.sum(1) - .02 * steps ** 2 * np.abs(like).max() ** 2
                        now += steps[np.argmax(fit)] * .5
                        off[i] = now
                        like = like * .95 + .05 * f[i] * np.exp(2j * np.pi * waves * now / cols)
                off = ND.gaussian_filter1d(off, 7) / cols * 2 * np.pi
                a, b = self.a.copy(), self.b.copy()
                self.a, self.b = a * np.cos(off)[:, None] + b * np.sin(off)[:, None], b * np.cos(off)[:, None] - a * np.sin(off)[:, None]
        self.c = c.reshape(rows, cols, 3)

    def dirs(self, th=None, row=slice(None)):
        th = self.th if th is None else th
        out = self.a[row][..., None, :] * np.cos(th)[..., None] + self.b[row][..., None, :] * np.sin(th)[..., None]
        p = self.pol[row][..., None, None]
        return out * np.cos(p) + self.way[row][..., None, :] * np.sin(p)

    @staticmethod
    def clean(r):
        bad = ~np.isfinite(r)
        mid = np.nanmedian(r, axis=1, keepdims=True)
        mid = ND.gaussian_filter1d(np.where(np.isfinite(mid), mid, np.nanmedian(r)), 4, axis=0, mode='nearest')
        bad |= (r > mid * 1.40) | (r < mid * .6)
        i = ND.distance_transform_edt(np.concatenate([bad] * 3, 1), return_distances=False, return_indices=True)
        n = r.shape[1]
        r = np.where(bad, np.concatenate([r] * 3, 1)[i[0][:, n:2 * n], i[1][:, n:2 * n]], r)
        r = ND.median_filter(np.pad(r, ((0, 0), (4, 4)), 'wrap'), (9, 5), mode='nearest')[:, 4:-4]
        return ND.gaussian_filter(r, (3, 1.2), mode=('nearest', 'wrap'))

    def ribs(self, count, rows):
        """Where his ribs run round the body and the grooves between them."""
        r = self.r[rows]
        r = (r / r.mean(1, keepdims=True)).mean(0)
        n = len(r)
        best = None
        for shift in np.linspace(0, 1, 40, endpoint=False):  # evenly laid ribs that fit best, then each to the top of its own
            at = (np.arange(count) + shift) / count * n
            s = np.interp(at, np.arange(n * 2), np.tile(r, 2)).sum() - np.interp(at + n / count / 2, np.arange(n * 2), np.tile(r, 2)).sum()
            if best is None or s > best[0]:
                best = (s, at)
        half = n / count * .38
        long3 = np.tile(ND.gaussian_filter1d(r, 1.5, mode='wrap'), 3)
        top = []
        for a in best[1]:
            q = np.linspace(a - half, a + half, 21)
            k = np.interp(q + n, np.arange(3 * n), long3) - ((q - a) / half) ** 2 * .02
            top.append(q[np.argmax(k)])
        top = np.array(top)
        gap = []
        for a, b in zip(top, np.r_[top[1:], top[0] + n]):
            q = np.linspace(a + (b - a) * .3, a + (b - a) * .7, 21)
            gap.append(q[np.argmin(np.interp(q + n, np.arange(3 * n), long3))])
        return top / n * 2 * np.pi, np.array(gap) / n * 2 * np.pi

    def at(self, v, th, r=None):
        """The place on the body; r: another distance than his."""
        i = np.interp(v, self.v, np.arange(len(self.v)))
        k = np.interp(np.mod(th, 2 * np.pi), np.r_[self.th, 2 * np.pi], np.arange(len(self.th) + 1))
        if r is None:
            r = ND.map_coordinates(np.concatenate([self.r, self.r[:, :1]], 1), [np.broadcast_to(i, np.shape(k)), k], order=1)
        row = int(round(i))
        d = self.dirs(np.atleast_1d(th), row)
        return self.mid[row] + d.reshape(-1, 3) * np.atleast_1d(r)[:, None]


def ribbed(stem, count, rings, box, name, sharp=1.12, fit=None):
    """The light body: a corner on each rib and in each groove, ring by ring, closed at the tip. Returns the mesh and where the ribs run."""
    top, gap = stem.ribs(count, fit if fit is not None else slice(60, 220))
    th = np.sort(np.stack([top, gap], 1).ravel())
    tops = np.isin(th, top)
    n = len(th)
    x0, y0, x1, y1 = box
    U = lambda t: (x0 + 3 + (t - th[0]) / (2 * np.pi) * (x1 - x0 - 6)) / SIZE
    V = lambda v: (y0 + 3 + v * (y1 - y0 - 6)) / SIZE
    p, faces, uv = [], [], []
    grid = []
    for v in rings:
        i = int(round(v * (len(stem.v) - 1)))
        r = ND.gaussian_filter1d(stem.r, 3, axis=0, mode='nearest')[max(i - 2, 0):i + 3].mean(0)
        look = np.tile(r, 3)
        m = len(r)
        span = np.radians(5)
        rr = []
        for t, is_top in zip(th, tops):
            q = np.interp(np.linspace(t - span, t + span, 9) / (2 * np.pi) * m + m, np.arange(3 * m), look)
            rr.append(q.max() if is_top else q.min())
        rr = np.array(rr)
        mean = rr.mean()
        fade = 1 if v < .97 else .5
        rr = mean + (rr - mean) * (1 + (sharp - 1) * fade)
        grid.append(stem.at(v, th, rr))
    me = bpy.data.meshes.new(name)
    pts = np.concatenate(grid).tolist()
    end = stem.mid[-1] + stem.way[-1] * float(np.median(stem.r[-3:]))
    pts.append(end.tolist())
    for j in range(len(rings) - 1):
        for i in range(n):
            k = (i + 1) % n
            a, b = th[i], th[k] + (2 * np.pi if k == 0 else 0)
            q = [j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i]
            u = [(U(a), V(rings[j])), (U(b), V(rings[j])), (U(b), V(rings[j + 1])), (U(a), V(rings[j + 1]))]
            tri = ((0, 1, 2), (0, 2, 3)) if tops[i] else ((0, 1, 3), (1, 2, 3))  # (the short way over the rib)
            for t in tri:
                faces.append([q[x] for x in t]), uv.append([u[x] for x in t])
    j = len(rings) - 1
    for i in range(n):
        k = (i + 1) % n
        a, b = th[i], th[k] + (2 * np.pi if k == 0 else 0)
        faces.append([j * n + i, j * n + k, len(pts) - 1]), uv.append([(U(a), V(rings[j])), (U(b), V(rings[j])), (U((a + b) / 2), V(1))])
    me.from_pydata(pts, [], faces)
    u = me.uv_layers.new(name='UVMap')
    u.data.foreach_set('uv', np.array(uv, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    me['th0'] = float(th[0])
    return me, top, gap


def paint_stem(stem, me, box, colour, rough=.72, bump=1.):
    """His colours and what the light body lost of his shape, into the box."""
    layer = 1
    y, x, at, N, T, B = texels(me)
    x0, y0, x1, y1 = box
    v = np.clip(((y + .5) - y0 - 3) / (y1 - y0 - 6), 0, 1)
    th = ((x + .5) - x0 - 3) / (x1 - x0 - 6) * 2 * np.pi + me['th0']
    rows, cols = stem.r.shape
    P = stem.mid[:, None] + stem.dirs() * stem.r[..., None]
    du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    dv = np.gradient(P, axis=0)
    nor = unit(np.cross(du, dv))
    out = stem.dirs()
    nor *= np.sign((nor * out).sum(2, keepdims=True))
    pick = lambda a: np.stack([ND.map_coordinates(a[..., k], [v * (rows - 1), np.mod(th / (2 * np.pi) * cols, cols)], order=1, mode='grid-wrap') for k in range(a.shape[2])], 1)
    normal = unit(pick(nor) * bump + N * (1.001 - bump))
    deep = stem.r / ND.gaussian_filter1d(stem.r, cols / 14, axis=1, mode='wrap')
    deep = pick(deep[..., None])[:, 0]
    c = pick(colour)
    store(layer, y, x, np.clip(c, 0, 1), normal, N, T, B, rough, np.clip(1 - (1 - deep) * 4.0, .62, 1))
    spread(layer, box, y, x)


def dusty(c, ribs, amount, low, high, pale=.55):
    """His greens, dusty and a little lighter: the light and dark of his picture stay, the baked shade between plants goes."""
    c = np.where(np.isfinite(c), c, np.nanmedian(c.reshape(-1, 3), axis=0))
    lum = c @ [.3, .55, .15]
    wide = ND.gaussian_filter(lum, (30, 40), mode=('nearest', 'wrap'))
    flat = lum / np.maximum(wide, .02)
    top, gap = [np.sort(np.mod(q, 2 * np.pi)) for q in ribs]
    th = np.linspace(0, 2 * np.pi, c.shape[1], endpoint=False)
    far = lambda at: np.abs(np.mod(th[:, None] - at[None] + np.pi, 2 * np.pi) - np.pi).min(1)
    rib = smooth(.06, .74, far(gap) / (far(gap) + far(top)))[None]  # where on its rib: 1 on the ridge, 0 in the groove
    rng = np.random.default_rng(6)
    grain = sum(a / np.abs(a).max() for a in (ND.gaussian_filter(rng.normal(size=lum.shape), q, mode=('nearest', 'wrap')) for q in ((9, 1.0), (1.0, 2.5), (22, 14))))
    k = np.clip(.62 * rib + .38 * np.clip(.5 + (flat - 1) * 1.3, 0, 1) + .13 * grain, 0, 1)
    tone = np.asarray(low) / 255 * (1 - k[..., None]) + np.asarray(high) / 255 * k[..., None]
    hue = np.clip(c / np.maximum(lum, .02)[..., None], .3, 2.2) * (tone @ [.3, .55, .15])[..., None]
    out = hue * (1 - amount) + tone * amount
    end = (smooth(.88, 1, np.linspace(0, 1, len(c)))[:, None] * (.4 + .6 * rib) * pale)[..., None]  # young and pale at the tip
    return out * (1 - end) + np.array([172, 184, 122]) / 255 * end


def fill_spines(c, away):
    """What of a spine or a hole lies in the picture of the skin is painted over with the skin beside it, up and down the rib."""
    bad = away | ~np.isfinite(c).all(2)
    bad = ND.binary_dilation(bad, iterations=2)
    i = ND.distance_transform_edt(np.concatenate([bad] * 3, 1), sampling=(1, 2.5), return_distances=False, return_indices=True)
    n = c.shape[1]
    out = np.concatenate([c] * 3, 1)[i[0][:, n:2 * n], i[1][:, n:2 * n]]
    soft = np.stack([ND.gaussian_filter(out[..., k], (3, 1.2), mode=('nearest', 'wrap')) for k in range(3)], 2)
    return np.where(bad[..., None], soft, out)


def dots(stem, colour, ribs, step, long, tone, size=.010):
    """The little wool cushions that the spines grow from, in rows on the ribs."""
    vs = np.arange(step * .6, 1 - step * .2, step)
    for q, t in enumerate(ribs):
        for v in vs + (q % 2) * step * .5:
            if v > .985:
                continue
            i, k = v * (len(stem.v) - 1), t / (2 * np.pi) * len(stem.th)
            r = stem.r[int(i)].mean()
            rows, cols = np.ogrid[:colour.shape[0], :colour.shape[1]]
            dy = (rows - i) / len(stem.v) * long
            dx = (np.mod(cols - k + len(stem.th) / 2, len(stem.th)) - len(stem.th) / 2) / len(stem.th) * 2 * np.pi * r
            d = np.sqrt(dy ** 2 + (dx * 1.1) ** 2) / size
            m = (1 - smooth(.55, 1.0, d))[..., None]
            rim = (smooth(.8, 1.1, d) * (1 - smooth(1.1, 1.9, d)))[..., None]
            colour[:] = (colour * (1 - .35 * rim)) * (1 - m) + np.asarray(tone) / 255 * m
    return vs


def spread_spines(part, stem, tops, vs, wide, long, strips, rng, turns, scale, share=1., shift=True, lean=.0):
    """Spines in rows on the ribs. turns: per cushion a list of (how far to the side, how far up, how long)."""
    at = 0
    for q, t in enumerate(tops):
        for v in vs + (q % 2 if shift else 0) * (vs[1] - vs[0]) * .5:
            if v > .985:
                continue
            at += 1
            if rng.uniform() > share:
                continue
            i = int(round(v * (len(stem.v) - 1)))
            span = np.linspace(t - .09, t + .09, 7)
            p = stem.at(v, np.array([t]), np.array([np.interp(np.mod(span, 2 * np.pi), np.r_[stem.th, 2 * np.pi], np.r_[stem.r[i], stem.r[i, 0]]).max()]))[0]
            out = stem.dirs(np.array([t]), i).reshape(3)
            up = unit(stem.way[i] * math.cos(stem.pol[i]) - (out - stem.way[i] * (out @ stem.way[i])) * math.sin(stem.pol[i]) + 1e-9)
            side = np.cross(up, out)
            for s, u, l in turns[(at + q) % len(turns)]:
                way = unit(out + side * (s + rng.normal(0, .12)) + up * (u + lean + rng.normal(0, .12)))
                spike(part, (p - out * .004) * scale, way, long * l * rng.uniform(.85, 1.12), wide, UP + out * .15, strips[rng.integers(len(strips))], thick=.8, sides=2)


def star(part, at, up, big, box, petals=6, cup=.45):
    """A flower: petals of two triangles each, open to the sky."""
    a = unit(np.cross(up, [.31, .52, .2]))
    b = np.cross(up, a)
    x0, y0, x1, y1 = [v / SIZE for v in box]
    m = (x0 + x1) / 2
    for k in range(petals):
        f = lambda t: a * math.cos(t) + b * math.sin(t)
        t = k / petals * 6.283
        w = 3.1416 / petals
        l, r, e = at + f(t - w) * big * .55 + up * big * cup * .5, at + f(t + w) * big * .55 + up * big * cup * .5, at + f(t) * big + up * big * cup
        n = np.stack([unit(up + f(x) * .3) for x in (t, t + w, t - w)])
        part.tri([at, l, r], [(m, y0 + .003), (x0 + .003, (y0 * .45 + y1 * .55)), (x1 - .003, (y0 * .45 + y1 * .55))], n)
        part.tri([r, l, e], [(x1 - .003, (y0 * .45 + y1 * .55)), (x0 + .003, (y0 * .45 + y1 * .55)), (m, y1 - .003)], n)


def turned(part, angle, about=(0, 0, 0), up=0., size=1., scale=(1, 1, 1)):
    m = np.array([[math.cos(angle), -math.sin(angle), 0], [math.sin(angle), math.cos(angle), 0], [0, 0, 1]])
    return part.moved(lambda p: ((np.asarray(p) - about) * size) @ m.T + about + [0, 0, up], lambda n: np.asarray(n) @ m.T)


def tall():
    his = bring('tall')
    S = 2.39 / .98
    his['co'] = his['co'] - [-.0027, -.0016, -.4995]  # its foot's middle at the origin
    bv = BVHTree.FromPolygons(his['co'].tolist(), his['t'].tolist())
    h = .003
    filled, lo = solid(his, h, 2, True)
    dt = ND.distance_transform_edt(ND.binary_erosion(filled)) * h
    dt = np.where(largest(dt > 0), dt, 0)
    trunk = Stem(his, bv, [[0, 0, .004], [0, 0, .935]], .07, .10, rows=520, cols=300)
    trunk.r = ND.gaussian_filter1d(trunk.r, 5, axis=0, mode='nearest')
    c = dusty(trunk.c, trunk.ribs(12, slice(110, 440)), .48, (40, 62, 30), (134, 154, 78))
    foot = trunk.c[..., 0] > trunk.c[..., 1] * 1.05  # his brown foot
    foot &= trunk.v[:, None] < .19
    b = np.where(np.isfinite(trunk.c), trunk.c, .3)
    lum = b @ [.3, .55, .15]
    brown = (b / np.maximum(lum, .03)[..., None] * .5 + np.array([1.25, .95, .66]) * .5) * (.16 + .62 * lum)[..., None]
    m = ND.gaussian_filter(foot.astype(float), (2, 1.5), mode=('nearest', 'wrap'))[..., None]
    c = c * (1 - m) + brown * m
    fit = slice(110, 440)
    rings = {'': [0, .185, .42, .60, .80, .93, .965], '_lo': [0, .16, .62, .93]}
    parts = {}
    for level in ('', '_lo'):
        me, top, gap = ribbed(trunk, 12, rings[level], BOX['trunk'], 'trunk', fit=fit)
        if not level:
            green = c.copy()
            vs = dots(trunk, green, top, .034, .94, (178, 172, 116), .0040)
            c = np.where(m > .5, c, green)
            scar(trunk, c, .52, 4.0, .055, 1.5)
            paint_stem(trunk, me, BOX['trunk'], c)
        parts['trunk' + level] = mesh_part(me, 1).moved(lambda p: p * S)
    tops_t = top
    arms = []
    tips = []
    for q in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        v = his['co'][(his['co'][:, :2] @ np.array(q) > .10) & (his['co'][:, 2] < .93)]
        high = v[:, 2].max()
        high = np.percentile(v[:, 2], 99.7)
        e = v[(v[:, 2] > high - .06) & (v[:, 2] < high - .02)]
        tips.append([*((e[:, :2].min(0) + e[:, :2].max(0)) / 2), high - .035])
    print('arms', np.round(tips, 3).tolist())
    for i, line in enumerate(ways(dt, lo, h, [0, 0, .12], tips)):
        off = np.linalg.norm(line[:, :2], axis=1)
        line = line[:np.argmax(off < .040) + 1][::-1]
        line = np.concatenate([line[:1], ND.uniform_filter1d(line, 25, axis=0, mode='nearest')[1:]])
        s = Stem(his, bv, line, .14, .075, rows=320, cols=240)
        n = 70  # (inside the trunk and close to it there is nothing of its own to read)
        s.r[:n] = s.r[n:n + 12].mean(0)
        s.r = ND.gaussian_filter1d(s.r, 6, axis=0, mode='nearest')
        s.c[:n] = s.c[n:2 * n][::-1]
        col = dusty(s.c, s.ribs(10, slice(150, 270)), .48, (40, 62, 30), (138, 158, 80))
        rec = {'root': line[0][2], 'angle': math.atan2(line[-1][1], line[-1][0]), 'stem': s}
        for level, rg in (('', [.0, .16, .30, .48, .86, .945]), ('_lo', [.0, .28, .90])):
            me, top, gap = ribbed(s, 10, rg, BOX['arm%d' % i], 'arm', fit=slice(150, 270))
            if not level:
                rec['tops'] = top
                rec['vs'] = dots(s, col, top, .034 * .94 / s.long, s.long, (178, 172, 116), .0040)
                paint_stem(s, me, BOX['arm%d' % i], col)
            rec[level] = mesh_part(me, 1).moved(lambda p: p * S)
        arms.append(rec)
    one = [[(.55, .25, 1)], [(-.55, .25, 1)], [(.1, .75, .9)], [(-.35, -.45, 1)], [(.4, -.4, .9)]]
    for name, plan in (('de_cactus_tall', None), ('de_cactus_tall_b', [(0, .785, .06, .95), (3, -.785, -.16, 1.08)])):
        for level in ('', '_lo'):
            rng = np.random.default_rng(5 if plan is None else 9)
            spines = Part(1)
            spread_spines(spines, trunk, tops_t, np.arange(.22, .97, .118), .0195 * (1.3 if level else 1), .092, SPINE[:2], rng, one, S, .22 if level else 1)
            body = [parts['trunk' + level], spines]
            for i, (which, turn, up, size) in enumerate(plan or [(k, 0, 0, 1) for k in range(4)]):
                a = arms[which]
                sp = Part(1)
                spread_spines(sp, a['stem'], a['tops'], np.arange(.36, .97, .22), .0185 * (1.3 if level else 1), .086, SPINE[:2], rng, one, S, .18 if level else .8)
                root = np.array([0, 0, a['root'] * S])
                body += [turned(q, turn, root, up * S, size) for q in (a[level], sp)]
            if plan:  # a younger one, leaning, in flower
                fl = Part(1)
                for k, (t, v) in enumerate(((5.1, .955), (.2, .965), (1.5, .95), (3.3, .96))):
                    if level and (k > 1 or 'last' in O):  # (they do not lie on the fewer rings of the lighter level)
                        continue
                    o = trunk.dirs(np.array([t]), int(v * (len(trunk.v) - 1))).reshape(3)
                    star(fl, trunk.at(v, np.array([t]))[0] * S - o * .004, unit(o + UP * .25), .070 if not level else .085, FLOWER[0], 6 if not level else 5, cup=.7)
                body.append(fl)
                f = lambda p: np.asarray(p) * [.94, .94, .80] + np.stack([.05 * (np.asarray(p)[:, 2]) ** 1.6 / 2, 0 * np.asarray(p)[:, 2], 0 * np.asarray(p)[:, 2]], 1)
                body = [q.moved(f) for q in body]
            piece(name + level, body, .02, {'shade': .6})


def scar(stem, c, v, t, size, long):
    """An old wound, healed over with cork."""
    rows, cols = c.shape[:2]
    y, x = np.mgrid[:rows, :cols]
    r = float(stem.r.mean())
    dx = (np.mod(x / cols * 2 * np.pi - t + np.pi, 2 * np.pi) - np.pi) * r
    dy = (y / rows - v) * stem.long / long
    rng = np.random.default_rng(2)
    n = ND.gaussian_filter(rng.normal(size=(rows, cols)), 5)
    n /= np.abs(n).max()
    d = np.hypot(dx, dy) / size * 2 + n * .35
    m, rim = (1 - smooth(.72, .86, d))[..., None], (smooth(.62, .82, d) * (1 - smooth(.9, 1.15, d)))[..., None]
    grain = 1 + .35 * n[..., None] + .15 * np.sin(y * 1.1)[..., None]
    c[:] = c * (1 - m) + np.array([150, 122, 84]) / 255 * grain * m
    c[:] = c * (1 - .5 * rim)


def barrel():
    his = bring('barrel')
    mid = np.array([.0, .0, 0.])
    bv = BVHTree.FromPolygons(his['co'].tolist(), his['t'].tolist())
    for _ in range(4):  # the middle of its body, spines left out: rays from inside
        th = np.linspace(0, 2 * np.pi, 180, endpoint=False)
        r, _c = cast(bv, his, np.tile(mid, (180, 1)), np.stack([np.cos(th), np.sin(th), 0 * th], 1), .6)
        r = np.where(np.isfinite(r), r, np.nanmedian(r))
        mid[:2] += [2 * np.mean(r * np.cos(th)), 2 * np.mean(r * np.sin(th))]
    low = his['co'][:, 2].min()
    his['co'] = his['co'] - [mid[0], mid[1], low]
    bv = BVHTree.FromPolygons(his['co'].tolist(), his['t'].tolist())
    s = Stem.__new__(Stem)
    rows, cols = 320, 640
    s.v, s.th = np.linspace(0, 1, rows), np.linspace(0, 2 * np.pi, cols, endpoint=False)
    s.long, s.cap = 1.3, 0
    s.mid = np.tile([0, 0, .45], (rows, 1)).astype(float)
    s.way, s.a, s.b = [np.tile(k, (rows, 1)).astype(float) for k in ([0, 0, 1], [1, 0, 0], [0, 1, 0])]
    s.pol = np.radians(np.linspace(-58, 72, rows))
    d, o = s.dirs(), np.repeat(s.mid[:, None], cols, 1)
    r, _c = cast(bv, his, o.reshape(-1, 3), d.reshape(-1, 3), .56)
    s.r = s.clean(r.reshape(rows, cols))
    _r, c = cast(bv, his, (o + d * (s.r[..., None] + .022)).reshape(-1, 3), -d.reshape(-1, 3), .05)
    c = c.reshape(rows, cols, 3)
    away = ~(c[..., 1] > c[..., 0] * 1.12) | (c.max(2) < .05)
    c = fill_spines(c, away)
    c = dusty(c, s.ribs(16, slice(80, 240)), .42, (22, 44, 24), (134, 156, 74), pale=0)
    S = .55 / .90
    big = {}
    rings = {'': [0, .14, .34, .54, .74, .90, 1.0], '_lo': [.05, .30, .66, 1.0]}
    for level in ('', '_lo'):
        me, top, gap = ribbed(s, 16, rings[level], BOX['barrel'], 'barrel', fit=slice(80, 240), sharp=1.15)
        bm = bmesh.new()  # (its top is the crown's, a piece of its own)
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[-1]], context='VERTS')
        bm.to_mesh(me)
        bm.free()
        if not level:
            dirt = (1 - smooth(.0, .20, s.v[:, None] + .07 * ND.gaussian_filter(np.random.default_rng(4).normal(size=c.shape[:2]), (6, 12), mode=('nearest', 'wrap')) * 20))[..., None]
            c = c * (1 - .75 * dirt) + np.array([138, 112, 72]) / 255 * (.4 + 1.6 * c.mean(2, keepdims=True)) * .75 * dirt
            vs = dots(s, c, top, .155, 1.0, (150, 124, 72), .0085)
            paint_stem(s, me, BOX['barrel'], c)
        big[level] = mesh_part(me, 1).moved(lambda p: p * S)
    # the crown: his yellow wool, seen from above
    x0, y0, x1, y1 = BOX['crown']
    n = x1 - x0
    wide = .205
    g = (np.arange(n) + .5) / n * 2 - 1
    X, Y = np.meshgrid(g * wide, g * wide)
    top_z = his['co'][:, 2].max() + .1
    hz, cc = cast(bv, his, np.stack([X.ravel(), Y.ravel(), np.full(n * n, top_z)], 1), np.tile([0, 0, -1.], (n * n, 1)), 2)
    hz = top_z - np.where(np.isfinite(hz), hz, np.nanmedian(hz)).reshape(n, n)
    cc = np.where(np.isfinite(cc), cc, .2).reshape(n, n, 3)
    hz = ND.median_filter(hz, 21)
    rad = np.hypot(X, Y)
    lum = cc @ [.3, .55, .15]
    wool = (cc / np.maximum(lum, .05)[..., None] * .45 + np.array([1.36, .98, .34]) * .55) * (.12 + .68 * lum)[..., None]
    rng = np.random.default_rng(12)  # tufts that lie outwards, a dark hollow where it has flowered
    streak = ND.gaussian_filter(rng.normal(size=(80, 220)), (4, .8), mode='wrap')
    streak /= np.abs(streak).max()
    ang = (np.arctan2(Y, X) / (2 * np.pi) % 1) * 219
    tuft = ND.map_coordinates(streak, [rad / wide * 60, ang], order=1, mode='wrap')
    e = rad * (1 + .55 * tuft)
    ring = smooth(.028, .062, e)[..., None]
    out_ = smooth(.095, .150, e)[..., None]
    paint = (np.array([92, 58, 24]) * (1 - ring) + np.array([232, 184, 72]) * ring) * (1 - out_) + np.array([150, 112, 56]) * out_
    wool = wool * .55 + paint / 255 * .45 * (1 + .9 * tuft[..., None])
    ALB[1, y0:y1, x0:x1] = np.clip(wool, 0, 1)
    f = ND.gaussian_filter(hz, 2)
    gy, gx = np.gradient(f, 2 * wide / n)
    q = unit(np.stack([-gx * .8, -gy * .8, np.ones_like(gx)], 2))
    NRM[1, y0:y1, x0:x1] = np.stack([q[..., 0] * .5 + .5, q[..., 1] * .5 + .5, 0 * f + .9, 0 * f + 1], 2)
    prof = [np.median(hz[(rad > a - .012) & (rad < a + .012)]) for a in (.02, .06, .10, .14, .18)]
    print('crown', np.round(prof, 3), 'body end', (s.mid[-1] + s.dirs()[-1] * s.r[-1][:, None])[:, 2].mean().round(3), np.hypot(*(s.dirs()[-1] * s.r[-1][:, None])[:, :2].T).mean().round(3), flush=True)
    rim = s.mid[-1] + s.dirs()[-1] * s.r[-1][:, None]
    rim_r, rim_z = np.hypot(rim[:, 0], rim[:, 1]).mean(), rim[:, 2].mean()
    for level, sides in (('', 14), ('_lo', 9)):
        k = Part(1)
        shape = [(rim_r * 1.12, rim_z - .03), (rim_r * .84, rim_z + .022), (.050, rim_z + .024), (0, rim_z + .004)]
        if level:
            shape = [shape[0], shape[1], (0, rim_z + .01)]
        ring = [[np.array([a * math.cos(t), a * math.sin(t), z]) for t in np.arange(sides) / sides * 6.28318] for a, z in shape]
        slope = [unit([1, 0, .8]), unit([.35, 0, 1]), unit([-.6, 0, 1]), np.array([0, 0, 1.])]
        def corner(i, j):
            j %= sides
            t = j / sides * 6.28318
            p = ring[i][j]
            q = slope[i if len(shape) == 4 else (0, 1, 3)[i]]
            e = p[:2] / (wide * 2) * .97 + .5
            return p * S, ((x0 + e[0] * n) / SIZE, (y0 + e[1] * n) / SIZE), np.array([q[0] * math.cos(t), q[0] * math.sin(t), q[2]])
        for i in range(len(shape) - 1):
            for j in range(sides):
                a, b, e, h = corner(i, j), corner(i, j + 1), corner(i + 1, j + 1), corner(i + 1, j)
                k.tri(*zip(a, b, e))
                if i < len(shape) - 2:
                    k.tri(*zip(a, e, h))
        big['crown' + level] = k
    five = [[(-1.0, .15, 1), (1.0, .15, 1), (.05, .75, 1.05), (.1, -.7, .9)], [(-.9, .45, 1), (.95, -.1, 1), (-.1, -.8, .9), (.2, .5, 1.1)]]
    three = [[(-.9, .3, 1.1), (.9, .3, 1.1)]]
    for name in ('de_cactus_barrel', 'de_cactus_barrel_b'):
        b = name.endswith('_b')
        for level in ('', '_lo'):
            rng = np.random.default_rng(7 if not b else 8)
            sp = Part(1)
            spread_spines(sp, s, top, np.arange(.14, .98, .150) if not level else np.arange(.30, .95, .30), .0125 * (1.5 if level else 1), .088 * (1.1 if level else 1), SPINE[1:3] + SPINE[1:2], rng, five if not level else three, S, lean=.10)
            for k in range(34 if not level else 12):  # the young ones round the crown stand up
                t = k * 2.39996
                o_ = np.array([math.cos(t), math.sin(t), 0])
                p = np.array([0, 0, (rim_z + .01) * S]) + o_ * rim_r * S * (.95 + .25 * (k % 3) / 2)
                spike(sp, p, unit(o_ * rng.uniform(.3, .9) + UP), .075 * rng.uniform(.8, 1.2), .012 * (1.6 if level else 1), o_, SPINE[1 + k % 2], thick=.8)
            for k in range(16 if not level else 5):  # wool in tufts on the crown
                t = k * 2.39996 + 1
                o_ = np.array([math.cos(t), math.sin(t), 0])
                p = np.array([0, 0, (rim_z + .016) * S]) + o_ * rim_r * S * rng.uniform(.45, .95)
                spike(sp, p, unit(o_ * rng.uniform(.5, 1.4) + UP), .040 * rng.uniform(.8, 1.3), .016 * (1.5 if level else 1), o_, SPINE[1], thick=.8, sides=2)
            body = [big[level], big['crown' + level], sp]
            if b:  # taller, leaning to the light, in flower
                fl = Part(1)
                for k in range(6 if not level else 4):
                    t = k * 6.28318 / (6 if not level else 4) + .4
                    o_ = np.array([math.cos(t), math.sin(t), 0])
                    star(fl, np.array([0, 0, (rim_z + .03) * S]) + o_ * rim_r * S * .92, unit(o_ * .5 + UP), .062, FLOWER[1], 5 if not level else 4)
                body.append(fl)
                f = lambda p: np.asarray(p) * [.92, .92, 1.22] + np.stack([.10 * np.asarray(p)[:, 2] ** 1.5, 0 * np.asarray(p)[:, 2], 0 * np.asarray(p)[:, 2]], 1)
                body = [turned(q, 1.9).moved(f) for q in body]
            piece(name + level, body, .02, {'shade': .6})


def main():
    os.makedirs(O['out'], exist_ok=True)
    for i, ends in enumerate(([(0, (150, 122, 78)), (.3, (226, 206, 158)), (1, (236, 222, 184))], [(0, (156, 112, 58)), (.3, (228, 196, 118)), (1, (248, 230, 176))],
                              [(0, (140, 66, 42)), (.3, (212, 152, 92)), (1, (246, 226, 176))], [(0, (60, 44, 30)), (1, (110, 84, 58))])):
        strip(1, SPINE[i], ends, seed=60 + i, across=0)
    strip(1, FLOWER[0], [(0, (214, 168, 48)), (.28, (232, 196, 80)), (.42, (232, 224, 188)), (1, (240, 234, 208))], seed=70, across=-.05, streak=.04)
    strip(1, FLOWER[1], [(0, (150, 60, 24)), (.3, (222, 116, 34)), (.6, (240, 176, 48)), (1, (248, 206, 84))], seed=71, across=-.05, streak=.05)
    only = O.get('only', 'joshua,tall,barrel').split(',')
    for k in only:
        globals()[k]()
    with open(os.path.join(O['out'], 'desert_plants.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in PIECES.items()) + '\n}\n')
    for kind, a in (('albedo', ALB), ('nrm', NRM)):
        big = np.concatenate(list(a), axis=1)
        full = np.ones(big.shape[:2] + (4,), np.float32)
        full[..., :3] = big[..., :3]
        if kind == 'nrm':
            full[..., 3] = big[..., 3]
        im = bpy.data.images.new(kind, big.shape[1], big.shape[0], alpha=kind == 'nrm')
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        im.pixels.foreach_set(full.ravel())
        im.filepath_raw, im.file_format = os.path.join(O['out'], 'models_desert2_%s.png' % kind), 'PNG'
        im.save()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(O['out'], 'desert_plants.blend'))


if __name__ == '__main__':
    main()
