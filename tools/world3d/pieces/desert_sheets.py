"""The six plants of the desert, made by script from the owner's sheets of 2026-12-27 (S2-36): two Joshua trees, a tall cactus, an agave,
a barrel cactus in flower and a prickly pear. Nothing of the older models is used.

  python desert_sheets.py --cut=<dir with the sheets r0.jpg to r5.jpg>     only once: cuts the samples in desert_sheets/ (bark and the skin
     of the pads, straightened); needs numpy, pillow, scipy
  w3 blender tools/world3d/pieces/desert_sheets.py -- --out=<dir> [--only=joshua,joshua_b,tall,agave,barrel,pear]
     writes <dir>/desert_plants.blend, models_desert2_albedo.png, models_desert2_nrm.png (four layers side by side) and desert_plants.json
  then tools/world3d/bake_piece.py on the .blend, out to <dir>

A plant is built as it stands on its sheet (front to -y, x to the right) and turned 45 degrees at the end, so that the front looks at the
game's camera. Lengths are read off the sheets in their pixels; each plant has its scale.
Layer 0: bark and blades of the tall Joshua tree; 1: of the small one, and the agave's leaves; 2: tall and barrel cactus, spines, petals;
3: prickly pear.
"""
import json, math, os, sys
import numpy as np
from scipy import ndimage as ND
from scipy.spatial import cKDTree

O = dict((a[2:].split('=') + [''])[:2] for a in sys.argv if a.startswith('--'))
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'desert_sheets')
SIZE = 1024
LUM = np.array([.30, .55, .15])
UP = np.array([0, 0, 1.])
ALB = np.zeros((4, SIZE, SIZE, 3), np.float32)  # sRGB 0 to 1, row 0 at the bottom as v = 0
NRM = np.zeros((4, SIZE, SIZE, 4), np.float32)  # normal x, y, roughness, cavity
NRM[..., :2], NRM[..., 2], NRM[..., 3] = .5, .8, 1
PIECES = {}


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(x, stops):
    """Colours (sRGB 0 to 255) at places along a line -> 0 to 1."""
    return np.stack([np.interp(x, [s[0] for s in stops], [s[1][k] / 255 for s in stops]) for k in range(3)], -1)


def cloud(shape, sigma, seed, mode='wrap'):
    """Soft noise, about -1 to 1."""
    n = ND.gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode=mode)
    return np.clip(n / (n.std() * 2.2 + 1e-12), -1.4, 1.4)


# ---- the samples cut from the sheets

BARK = {'joshua': [('r0', 230, 455, 640), ('r0', 745, 455, 640), ('r0', 1120, 440, 640)], 'joshua_b': [('r1', 256, 500, 645), ('r1', 680, 500, 645), ('r1', 1105, 480, 645)]}
EDGES = {'joshua': [(0, 65), (65, 129), (129, 186)], 'joshua_b': [(0, 55), (55, 111), (111, 163)]}  # where they lie in the cut picture
#      foot of the pad, its top, its width, in pixels of r5: which parts of the sheet show a whole pad
PADS = [((285, 626), (288, 463), 126), ((282, 468), (308, 290), 128), ((146, 442), (82, 322), 86), ((392, 458), (457, 335), 82), ((293, 295), (283, 190), 57), ((358, 335), (405, 213), 74),
        ((727, 626), (728, 468), 124), ((737, 468), (715, 292), 124), ((800, 402), (828, 215), 126), ((712, 292), (680, 155), 85), ((875, 443), (935, 322), 86), ((672, 443), (632, 333), 76)]
PAD_CELL = (180, 250)


def cut(sheets):
    from PIL import Image
    os.makedirs(HERE, exist_ok=True)
    get = lambda n: np.asarray(Image.open(os.path.join(sheets, n + '.jpg')).convert('RGB'), np.float32)
    for name, list_ in BARK.items():
        out = []
        for sheet, cx, y0, y1 in list_:
            im = get(sheet)
            lit = ND.binary_opening(ND.binary_closing((im @ LUM) > 14, iterations=3), iterations=6)
            l, r = [], []
            for y in range(y0, y1):
                c = cx if not l else int((l[-1] + r[-1]) / 2)
                a, b = c, c
                while lit[y, a - 1]:
                    a -= 1
                while lit[y, b + 1]:
                    b += 1
                l.append(a), r.append(b)
            l, r = [ND.gaussian_filter1d(ND.median_filter(np.array(q, float), 15, mode='nearest'), 5, mode='nearest') for q in (l, r)]
            wide = int(np.mean(r - l) / 2 * 2 * .95)
            phi = np.linspace(-.95, .95, wide)
            x = ((l + r) / 2)[:, None] + ((r - l) / 2)[:, None] * np.sin(phi)[None]
            y = np.repeat(np.arange(y0, y1)[:, None], wide, 1)
            out.append(np.stack([ND.map_coordinates(im[..., k], [y, x], order=3, mode='nearest') for k in range(3)], 2))
        high = max(len(p) for p in out)
        board = np.zeros((high, sum(p.shape[1] for p in out), 3))
        at = 0
        for p in out:
            board[:len(p), at:at + p.shape[1]] = p
            at += p.shape[1]
        Image.fromarray(np.clip(board, 0, 255).astype(np.uint8)).save(os.path.join(HERE, 'bark_%s.png' % name))
        print(name, [p.shape for p in out])
    im = get('r5')
    w, h = PAD_CELL
    board = np.zeros((h * 2, w * 6, 3))
    for i, (foot, top, wide) in enumerate(PADS):
        foot, top = np.array(foot, float), np.array(top, float)
        way = top - foot
        side = unit(np.array([-way[1], way[0]]))  # (to the right when the pad stands upright; y runs down in a picture)
        u, t = np.meshgrid(np.linspace(-1, 1, w), np.linspace(1, 0, h))
        at = foot + way * t[..., None] + side * (u * wide / 2)[..., None]
        cell = np.stack([ND.map_coordinates(im[..., k], [at[..., 1], at[..., 0]], order=3, mode='nearest') for k in range(3)], 2)
        board[(i // 6) * h:(i // 6 + 1) * h, (i % 6) * w:(i % 6 + 1) * w] = cell
    Image.fromarray(np.clip(board, 0, 255).astype(np.uint8)).save(os.path.join(HERE, 'pads.png'))


if 'cut' in O:
    cut(O['cut'])
    sys.exit()

import bpy


def picture(name):
    im = bpy.data.images.load(os.path.join(HERE, name + '.png'))
    im.colorspace_settings.name = 'Non-Color'
    p = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(p)
    p = p.reshape(im.size[1], im.size[0], 4)[..., :3].astype(float).copy()
    bpy.data.images.remove(im)
    return p  # row 0 at the bottom


# ---- pictures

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
    ALB[layer, y, x] = np.clip(colour, 0, 1)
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


def tile(layer, box, colour, height=None, rough=.75, cavity=1., steep=1.):
    """A picture painted flat; height in texels gives its bumps."""
    x0, y0, x1, y1 = box
    ALB[layer, y0:y1, x0:x1] = np.clip(colour, 0, 1)
    q = np.zeros((y1 - y0, x1 - x0, 3))
    q[..., 2] = 1
    if height is not None:
        gy, gx = np.gradient(height)
        q[..., 0], q[..., 1] = -gx * steep, -gy * steep
        q = unit(q)
    NRM[layer, y0:y1, x0:x1, 0], NRM[layer, y0:y1, x0:x1, 1] = q[..., 0] * .5 + .5, q[..., 1] * .5 + .5
    NRM[layer, y0:y1, x0:x1, 2], NRM[layer, y0:y1, x0:x1, 3] = rough, cavity


# ---- parts of pieces

class Part:
    """Triangles with corners of their own: places, uv, normals."""
    def __init__(self, layer):
        self.layer, self.p, self.uv, self.n = layer, [], [], []

    def tri(self, p, uv, out, n=None, soft=0.):
        """out: which way the face looks. n: the normals (one or three); soft: how much of them beside the face's own."""
        p = np.asarray(p, float)
        f = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(f) < 1e-10:
            return
        f = unit(f)
        o = [0, 1, 2]
        if f @ np.asarray(out) < 0:
            f, o = -f, [0, 2, 1]
        m = np.repeat(f[None], 3, 0)
        if n is not None:
            m = unit(m * (1 - soft) + np.broadcast_to(np.asarray(n, float), (3, 3)) * soft)
        self.p.append(p[o]), self.uv.append([uv[k] for k in o]), self.n.append(m[o])

    def count(self):
        return len(self.p)


def mesh_part(me, layer):
    q = Part(layer)
    me.calc_loop_triangles()
    uv, no = me.uv_layers[0].data, me.corner_normals
    for t in me.loop_triangles:
        q.p.append(np.array([me.vertices[v].co[:] for v in t.vertices]))
        q.uv.append([uv[l].uv[:] for l in t.loops])
        q.n.append(np.array([no[l].vector[:] for l in t.loops]))
    return q


def new_mesh(name, p, faces, uv=None, normals=None):
    """uv per face corner, normals per place."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(p).tolist(), [], np.asarray(faces).tolist())
    if uv is not None:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if normals is not None:
        me.normals_split_custom_set(unit(np.asarray(normals))[np.asarray(faces).ravel()].tolist())
    me.update()
    return me


def piece(name, parts, sink, shade=.7):
    """All parts as one object in a collection piece_<name>, turned to the game's camera; corners that agree in everything are one."""
    parts = [q for q in parts if q.p]
    p, uv, n = [np.concatenate([np.array(getattr(q, k), float).reshape(-1, w) for q in parts]) for k, w in (('p', 3), ('uv', 2), ('n', 3))]
    layer = np.concatenate([np.full(len(q.p), q.layer) for q in parts])
    f = unit(np.cross(p[1::3] - p[::3], p[2::3] - p[::3]))
    seen = f[:, 2] > -.90  # (the camera looks down at 30 degrees, whichever way a plant is turned)
    p, uv, n = [a[np.repeat(seen, 3)] for a in (p, uv, n)]
    layer = layer[seen]
    c = math.sqrt(.5)
    turn = np.array([[c, -c, 0], [c, c, 0], [0, 0, 1]])
    p, n = p @ turn.T - [0, 0, sink], n @ turn.T
    _, first, back = np.unique(np.round(np.concatenate([p * 2e4, uv * 2e4, n * 50], 1)).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    back = back.reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.from_pydata(p[first].tolist(), [], back.tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[first][back.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.normals_split_custom_set(unit(n)[first][back.ravel()].tolist())
    at = sorted(set(layer.tolist()))
    for k in at:
        m = bpy.data.materials.new('%s_%d' % (name, k))
        m['layer'], m['tint'], m['shade'] = k, (1.0, 1.0, 1.0), shade
        me.materials.append(m)
    me.polygons.foreach_set('material_index', [at.index(v) for v in layer])
    ob = bpy.data.objects.new(name, me)
    k = bpy.data.collections.new('piece_' + name)
    bpy.context.scene.collection.children.link(k)
    k.objects.link(ob)
    k['high'] = False
    big = np.ptp(p, axis=0)
    base = name[:-3] if name.endswith('_lo') else name
    if base == name:
        PIECES[base] = {'size': [round(float(big[0]), 2), round(float(big[2]), 2), round(float(big[1]), 2)], 'array': 'models_desert2', 'lod': [len(back)]}
    else:
        PIECES[base]['lod'].append(len(back))
    print('PIECE_', name, len(back), 'triangles', [q.count() for q in parts], len(first), 'corners', big.round(2), flush=True)


# ---- blades: stiff leaves and spines

def frame(way, up):
    side = np.cross(way, up)
    side = unit(side) if np.linalg.norm(side) > .05 else unit(np.cross(way, [1, .3, 0]))
    return side, np.cross(side, way)


def spike(part, root, way, long, wide, up, box, thick=.4, closed=True, soft=0., n=None):
    """Widest at the root, a ridge above, one point. box: x0, y0, x1, y1 in texels, root to point along y. 3 triangles, open below 2."""
    way = unit(way)
    side, top = frame(way, up)
    L, R, K, T = root - side * wide / 2, root + side * wide / 2, root + top * wide * thick, root + way * long
    x0, y0, x1, y1 = [(v + (.5 if i < 2 else -.5)) / SIZE for i, v in enumerate(box)]
    m = (x0 + x1) / 2
    part.tri([L, T, K], [(x0, y0), (m, y1), (m, y0)], top - side, n, soft)
    part.tri([K, T, R], [(m, y0), (m, y1), (x1, y0)], top + side, n, soft)
    if closed:
        part.tri([R, T, L], [(x1, y0), (m, y1), (x0, y0)], -top, n, soft)


def leaf(part, line, wides, ups, box, places, fold=.25, soft=0., n=None, below=True, hue=None):
    """A broad leaf: line = its middle from root to point (k places), wides at all but the last, folded up along the middle. places: where on the picture
    (0 to 1) each lies. The first width may be 0 (a point)."""
    x0, y0, x1, y1 = [(v + (.5 if i < 2 else -.5)) / SIZE for i, v in enumerate(box)]
    m, half = (x0 + x1) / 2, (x1 - x0) / 2
    line = np.asarray(line, float)
    way = unit(np.gradient(line, axis=0))
    big = max(wides)
    rows = []
    for i in range(len(line) - 1):
        side, top = frame(way[i], ups)
        w = wides[i] / 2
        v = y0 + (y1 - y0) * places[i]
        L, R = line[i] - side * w + top * w * fold, line[i] + side * w + top * w * fold
        rows.append((L, line[i], R, (m - half * wides[i] / big, v), (m, v), (m + half * wides[i] / big, v), top, side))
    tip, tuv = line[-1], (m, y1)
    edges = [(q[0], q[2]) for q in rows] + [(tip, tip)]
    for i, r in enumerate(rows):
        L, K, R, ul, uk, ur, top, side = r
        nx = rows[i + 1] if i + 1 < len(rows) else None
        for a, ua, s in ((L, ul, side), (R, ur, -side)):  # (a channel: each half leans to the middle)
            if nx is None:
                part.tri([a, tip, K], [ua, tuv, uk], top + s * .3, n, soft)
                continue
            b, ub = (nx[0], nx[3]) if s is side else (nx[2], nx[5])
            part.tri([a, b, K], [ua, ub, uk], top + s * .3, n, soft)
            part.tri([K, b, nx[1]], [uk, ub, nx[4]], top + s * .3, n, soft)
        if below:
            if nx is None:
                part.tri([L, tip, R], [ul, tuv, ur], -top, n, soft)
            else:
                part.tri([L, nx[0], R], [ul, nx[3], ur], -top, n, soft)
                part.tri([R, nx[0], nx[2]], [ur, nx[3], nx[5]], -top, n, soft)
    return edges


def around(axis):
    a = unit(np.cross(axis, [.31, .52, .2]))
    return a, np.cross(axis, a)


def paint_blade(layer, box, stops, edge, seed, shape='spike', rim=.16, streak=.09, two=.10, rough=.7, widest=.3, bump=2.):
    """A leaf's picture: colours from root to point, a pale rim that follows the leaf's outline, streaks along it, one half a little darker."""
    x0, y0, x1, y1 = box
    v, u = np.linspace(0, 1, y1 - y0)[:, None], np.linspace(-1, 1, x1 - x0)[None]
    if shape == 'spike':
        w = np.maximum(1 - v, .02)
    elif shape == 'lens':
        w = np.maximum(np.where(v < widest, .08 + .92 * v / widest, (1 - v) / (1 - widest)), .02)
    else:  # a broad leaf, as leaf() is cut: shape = [(place, width)]
        w = np.maximum(np.interp(v, [s[0] for s in shape], [s[1] for s in shape]), .02)
    k = np.clip(np.abs(u) / w, 0, 1.2)
    c = ramp(np.broadcast_to(v, (y1 - y0, x1 - x0)), stops)
    lines = ND.gaussian_filter1d(np.random.default_rng(seed).normal(size=x1 - x0), 1.0)
    lines /= np.abs(lines).max()
    soft = cloud(c.shape[:2], ((y1 - y0) / 12, 3), seed + 50, 'nearest')
    tone = 1 + streak * lines[None] + .09 * soft + two * np.sign(u) * (1 - smooth(.7, 1, k)) - .10 * (1 - smooth(0, .25, k))
    c = c * tone[..., None]
    at = smooth(1 - rim * 1.6, 1 - rim * .5, k)[..., None] * smooth(.05, .3, v)[..., None] * .85
    c = c * (1 - at) + ramp(np.broadcast_to(v, k.shape), edge) * at
    tile(layer, box, c, (lines[None] * .5 + np.abs(np.clip(k, 0, 1)) ** 2 * bump) * np.ones_like(k), rough=rough)


# ---- wood

def net(f):
    """The skin where f = 0 (f > 0 inside), blocks of one: places, four-cornered faces that look outwards (surface nets)."""
    s = f > 0
    e = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)), ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)),
         ((1, 0, 1), (1, 1, 1)), ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]
    cut_ = lambda a, o: a[tuple(slice(k, n - 1 + k) for k, n in zip(o, a.shape))]
    total, count = np.zeros(tuple(n - 1 for n in f.shape) + (3,), np.float32), np.zeros(tuple(n - 1 for n in f.shape), np.float32)
    for a, b in e:
        fa, fb = cut_(f, a), cut_(f, b)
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


def thin(p, faces, want):
    """The same skin with fewer corners."""
    me = bpy.data.meshes.new('thin')
    me.from_pydata(p.tolist(), [], faces.tolist())
    me.validate()
    ob = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio, m.use_collapse_triangulate = want / sum(len(f.vertices) - 2 for f in me.polygons), True
    bpy.ops.object.modifier_apply(modifier='d')
    me = ob.data
    co, f = np.empty(len(me.vertices) * 3), np.empty(len(me.polygons) * 3, int)
    me.vertices.foreach_get('co', co), me.polygons.foreach_get('vertices', f)
    bpy.data.objects.remove(ob)
    return co.reshape(-1, 3), f.reshape(-1, 3)


def quilt(sources, high, wide, rng, block=(60, 26), lap=9):
    """New bark from pieces of the old: blocks that fit their neighbours, joined along the line where they differ least; it closes round the branch."""
    bh, bw = block
    cols, rows = math.ceil(wide / (bw - lap)) + 1, math.ceil(high / (bh - lap)) + 1
    out = np.zeros((rows * (bh - lap) + lap, cols * (bw - lap) + lap, sources[0].shape[2]))
    have = np.zeros(out.shape[:2], bool)

    def seam(cost):  # the cheapest way down
        c = cost.copy()
        for i in range(1, len(c)):
            q = np.pad(c[i - 1], 1, constant_values=1e9)
            c[i] += np.minimum(np.minimum(q[:-2], q[1:-1]), q[2:])
        way = [int(np.argmin(c[-1]))]
        for i in range(len(c) - 2, -1, -1):
            a = max(way[-1] - 1, 0)
            way.append(a + int(np.argmin(c[i, a:way[-1] + 2])))
        return np.array(way[::-1])
    for i in range(rows):
        for j in range(cols):
            y, x = i * (bh - lap), j * (bw - lap)
            old, m = out[y:y + bh, x:x + bw], have[y:y + bh, x:x + bw]
            best = []
            for _ in range(140):
                s = sources[rng.integers(len(sources))]
                a, b = rng.integers(s.shape[0] - bh + 1), rng.integers(s.shape[1] - bw + 1)
                q = s[a:a + bh, b:b + bw]
                best.append(((((q - old) ** 2).sum(2) * m).sum(), len(best), q))
            best.sort(key=lambda t: t[:2])
            q = best[rng.integers(4)][2]
            take = np.ones((bh, bw), bool)
            d = ((q - old) ** 2).sum(2)
            if j:
                w = seam(d[:, :lap])
                take &= np.arange(bw)[None] >= w[:, None]
            if i:
                w = seam(d[:lap].T)
                take &= np.arange(bh)[:, None] >= w[None]
            take |= ~m
            old[take] = q[take]
            m[:] = True
    out = out[:high]
    a, b = out[:, :lap].copy(), out[:, wide:wide + lap]
    w = seam(((a - b) ** 2).sum(2))
    take = np.arange(lap)[None] < w[:, None]
    out[:, :lap][take] = b[take]
    return out[:, :wide]


def even(im, sigma, chroma):
    """The light taken out of a sample: how high (-1 to 1) and its hue over its brightness."""
    l = im @ LUM + .01
    ll = np.log(l)
    mean = ND.gaussian_filter(ll, sigma, mode='nearest')
    dev = np.sqrt(ND.gaussian_filter((ll - mean) ** 2, sigma, mode='nearest'))
    h = np.clip((ll - mean) / (dev * 2.0 + .05), -1.3, 1.1)
    hue = im / l[..., None]
    hue = np.stack([ND.gaussian_filter(hue[..., k], 2) for k in range(3)], 2)
    return np.concatenate([h[..., None], (hue - np.median(hue.reshape(-1, 3), axis=0)) * chroma], 2)


class Branch:
    def __init__(self, line, radii, step=.012):
        line, radii = np.asarray(line, float), np.asarray(radii, float)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        from scipy.interpolate import PchipInterpolator
        n = max(int(run[-1] / step), 8)
        s = np.linspace(0, run[-1], n)
        p = np.stack([PchipInterpolator(run, line[:, k])(s) for k in range(3)], 1)
        p = ND.gaussian_filter1d(p, .05 / step, axis=0, mode='nearest')
        p[0], p[-1] = line[0], line[-1]
        self.p = p
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        self.long = self.s[-1]
        self.r = np.maximum(PchipInterpolator(run, radii)(s), .004)
        self.t = unit(np.gradient(p, axis=0))
        a = np.zeros_like(p)
        a[0] = unit(np.cross(self.t[0], [.02, 1, .03] if abs(self.t[0][1]) < .9 else [1, 0, 0]))
        for i in range(1, n):
            a[i] = unit(a[i - 1] - self.t[i] * (a[i - 1] @ self.t[i]))
        self.a, self.b = a, np.cross(self.t, a)
        self.tree = cKDTree(p)

    def near(self, q):
        """distance to the skin (< 0 inside), along, round, the way out, radius there."""
        _, i = self.tree.query(q, workers=2)
        d = q - self.p[i]
        e = np.clip((d * self.t[i]).sum(1), -.007, .007)
        off = d - self.t[i] * e[:, None]
        far = np.linalg.norm(off, axis=1)
        return far - self.r[i], self.s[i] + e, np.arctan2((off * self.b[i]).sum(1), (off * self.a[i]).sum(1)) % (2 * np.pi), off / np.maximum(far, 1e-9)[:, None], self.r[i], i


class Wood:
    """Trunk and branches that grow into one another, in bark that is made of pieces of the sheet's."""
    def __init__(self, branches, sample, per, seed, k=.045, rough=.024, lumps=.022, fine=2.0):
        self.br, self.k, self.rough, self.lumps = branches, k, rough, lumps
        rng = np.random.default_rng(seed)
        self.px = per * fine
        self.skin = []
        for n, b in enumerate(branches):
            girth = 2 * np.pi * np.quantile(b.r, .6)
            high, wide = max(int(b.long * per) + 4, 62), max(int(girth * per), 30)
            q = quilt(sample, high, wide, rng)
            q = np.stack([ND.zoom(np.pad(q[..., c], ((0, 0), (4, 4)), 'wrap'), fine, order=3, mode='nearest')[:, int(4 * fine):-int(4 * fine)] for c in range(4)], 2)
            fibre = cloud(q.shape[:2], (14, .8), seed * 31 + n) * .55 + cloud(q.shape[:2], (5, .6), seed * 31 + n + 500) * .3
            sharp = q[..., 0] + .7 * (q[..., 0] - ND.gaussian_filter(q[..., 0], (2.2, 1.6), mode=('nearest', 'wrap')))
            q[..., 0] = np.clip(sharp + .30 * fibre * smooth(-1.1, .2, q[..., 0]), -1.3, 1.2)
            low = ND.gaussian_filter(q[..., 0], (fine * 3.0, fine * 1.6), mode=('nearest', 'wrap'))
            gy, gx = np.gradient(np.pad(q[..., 0], ((0, 0), (2, 2)), 'wrap'))
            self.skin.append(np.concatenate([q, low[..., None], gy[:, 2:-2, None], gx[:, 2:-2, None]], 2))
        self.bumps = cloud((64, 64, 64), 1.6, seed + 9)

    def weights(self, p):
        got = [b.near(p) for b in self.br]
        d = np.stack([g[0] for g in got], 1)
        m = d.min(1)
        w = np.exp(-(d - m[:, None]) / (self.k * .30))
        w[w < .02] = 0
        w /= w.sum(1, keepdims=True)
        # one after the other they grow together
        e = np.sort(d, axis=1)[:, :3]
        f = e[:, 0]
        for j in range(1, e.shape[1]):
            h = np.clip(self.k - np.abs(f - e[:, j]), 0, None) / self.k
            f = np.minimum(f, e[:, j]) - h * h * self.k * .25
        return got, w, f

    def look(self, i, g, on, order=1):
        b, im = self.br[i], self.skin[i]
        y = np.clip(g[1][on] / b.long, 0, 1) * (im.shape[0] - 1)
        x = g[2][on] / (2 * np.pi) * im.shape[1]
        return np.stack([ND.map_coordinates(im[..., c], [y, x], order=order, mode='grid-wrap') for c in range(im.shape[2])], 1)

    def lump(self, p):
        return ND.map_coordinates(self.bumps, ((p * [1, 1, .55] + 7.3) / .055 % 64).T, order=1, mode='grid-wrap') * self.lumps

    def field(self, p):
        got, w, f = self.weights(p)
        h = np.zeros(len(p))
        for i, g in enumerate(got):
            on = w[:, i] > 0
            if on.any():
                h[on] += w[on, i] * self.look(i, g, on)[:, 4]
        thick = np.clip(sum(w[:, i] * g[4] for i, g in enumerate(got)) / .12, .35, 1.4)
        return f - (h * self.rough + self.lump(p)) * thick

    def grid(self, h, floor):
        lo = np.min([b.p.min(0) - b.r.max() - .1 for b in self.br], 0)
        hi = np.max([b.p.max(0) + b.r.max() + .1 for b in self.br], 0)
        lo[2] = floor
        n = np.ceil((hi - lo) / h).astype(int)
        tree = cKDTree(np.concatenate([b.p for b in self.br]))
        r = np.concatenate([b.r for b in self.br])
        f = np.empty(n, np.float32)
        for i in range(n[0]):
            g = np.stack(np.meshgrid([i], np.arange(n[1]), np.arange(n[2]), indexing='ij'), -1).reshape(-1, 3) * h + lo
            d, j = tree.query(g, workers=2)
            v = d - r[j]
            near = np.abs(v) < .13
            if near.any():
                v[near] = self.field(g[near])
            f[i] = -v.reshape(n[1], n[2])
        lab, k = ND.label(f > 0)
        big = 1 + np.argmax(ND.sum(f > 0, lab, range(1, k + 1)))
        f[(f > 0) & (lab != big)] = -h
        p, faces = net(f)
        return p * h + lo, faces

    def out(self, p):
        got, w, _ = self.weights(p)
        return unit(sum(w[:, i, None] * g[3] for i, g in enumerate(got))), w

    def rings(self, floor, heads):
        """The same wood for far away: each branch a tube of a few sides, its corners on the skin."""
        p, faces, own = [], [], []
        at = 0
        for n, b in enumerate(self.br):
            big = b.r[len(b.r) // 3]
            sides, count = (9 if big > .16 else 6 if big > .085 else 5), max(math.ceil(b.long / (.36 if big > .085 else .26)), 2) + 1
            i = np.linspace(0, len(b.p) - 1, count).round().astype(int)
            t = np.arange(sides) / sides * 2 * np.pi
            d = b.a[i][:, None] * np.cos(t)[None, :, None] + b.b[i][:, None] * np.sin(t)[None, :, None]
            q = (b.p[i][:, None] + d * b.r[i][:, None, None]).reshape(-1, 3)
            for _ in range(2):
                q = q - d.reshape(-1, 3) * np.clip(self.field(q), -.03, .03)[:, None]
            deep = np.min([g.near(q)[0] for m, g in enumerate(self.br) if m != n], 0) < -.035
            for j in range(count - 1):
                for k in range(sides):
                    a, c, e, g = j * sides + k, j * sides + (k + 1) % sides, (j + 1) * sides + (k + 1) % sides, (j + 1) * sides + k
                    for f in ((a, c, e), (a, e, g)):
                        if not deep[list(f)].all() and q[list(f), 2].max() > floor:
                            faces.append([v + at for v in f]), own.append(n)
            p.append(q)
            at += len(q)
        return np.concatenate(p), np.array(faces), np.array(own)

    def charts(self, p, faces, box, pack=None, own=None):
        """A strip for each branch, unrolled and cut open along its back: uv per corner, normals per place."""
        n, w = self.out(p)
        mid = p[faces].mean(1)
        got, wf, _ = self.weights(mid)
        own = np.argmax(wf, 1) if own is None else own
        uv = np.zeros((len(faces), 3, 2))
        at = [b.near(p) for b in self.br]
        spans = []
        for i in range(len(self.br)):
            on = own == i
            if not on.any():
                spans.append(None)
                continue
            s, th = at[i][1][faces[on]], at[i][2][faces[on]]
            c = got[i][2][on][:, None]
            uv[on, :, 0], uv[on, :, 1] = c + (th - c + np.pi) % (2 * np.pi) - np.pi, s
            spans.append((uv[on, :, 0].min(), uv[on, :, 0].max(), s.min(), s.max()))
        if pack is None:
            x0, y0, x1, y1 = box
            size = [(0, 0) if q is None else ((q[1] - q[0] + .2) * np.quantile(b.r, .6), q[3] - q[2] + .03) for q, b in zip(spans, self.br)]
            order = sorted(range(len(size)), key=lambda i: -size[i][1])
            lo, hi = 20., 900.
            for _ in range(30):
                d = (lo + hi) / 2
                sky, ok, place = np.full(x1 - x0, y0), True, {}  # (each lies where it comes lowest)
                for i in order:
                    if spans[i] is None:
                        continue
                    a, b = int(size[i][0] * d) + 7, int(size[i][1] * d) + 7
                    if a > len(sky):
                        ok = False
                        break
                    top = ND.maximum_filter1d(sky, a, origin=-(a // 2), mode='constant', cval=1 << 20)[:len(sky) - a + 1]
                    x = int(np.argmin(top))
                    place[i] = (x0 + x + 3, int(top[x]) + 3)
                    sky[x:x + a] = top[x] + b
                    ok &= top[x] + b <= y1
                lo, hi = (d, hi) if ok else (lo, d)
                if ok:
                    good = (d, place)
            d, place = good
            pack = [None if q is None else (place[i][0] - (q[0] - .1) * np.quantile(self.br[i].r, .6) * d, np.quantile(self.br[i].r, .6) * d, place[i][1] - (q[2] - .015) * d, d,
                                            (q[0] - .1, q[1] + .1, q[2] - .015, q[3] + .015)) for i, q in enumerate(spans)]
            print('  bark: %d texels a unit' % d)
        for i, q in enumerate(pack):
            on = own == i
            if q is None:
                continue
            u, v = np.clip(uv[on, :, 0], q[4][0], q[4][1]), np.clip(uv[on, :, 1], q[4][2], q[4][3])
            uv[on, :, 0], uv[on, :, 1] = (q[0] + u * q[1]) / SIZE, (q[2] + v * q[3]) / SIZE
        return uv, n, pack

    def bake(self, layer, box, me, tone, steep=.012, warm=0.):
        y, x, p, N, T, B = texels(me)
        col, nor, cav = np.empty((len(p), 3)), np.empty((len(p), 3)), np.empty(len(p))
        for k in range(0, len(p), 120000):
            sl = slice(k, k + 120000)
            q = p[sl]
            got, w, _ = self.weights(q)
            h, hue, lean, base = np.zeros(len(q)), np.zeros((len(q), 3)), np.zeros((len(q), 3)), np.zeros((len(q), 3))
            for i, g in enumerate(got):
                on = w[:, i] > 0
                if not on.any():
                    continue
                e, wi, b = self.look(i, g, on), w[on, i], self.br[i]
                h[on] += wi * e[:, 0]
                hue[on] += wi[:, None] * e[:, 1:4]
                base[on] += wi[:, None] * g[3][on]
                im = self.skin[i]
                ds = e[:, 5] * (im.shape[0] / b.long)
                dt = e[:, 6] * im.shape[1] / (2 * np.pi) / np.maximum(g[4][on], .02)
                way = b.t[g[5][on]]
                lean[on] -= wi[:, None] * (way * ds[:, None] + np.cross(way, g[3][on]) * dt[:, None])
            l = np.linalg.norm(lean, axis=1, keepdims=True) * steep
            lean = lean * steep * (np.tanh(l / 1.3) * 1.3 / np.maximum(l, 1e-9))
            nor[sl] = unit(unit(base) * .5 + N[sl] * .5 + lean)
            c = ramp(h, tone)
            c = c * (1 + hue * .55) * (1 + .10 * ND.map_coordinates(self.bumps, ((q + 3.1) / .11 % 64).T, order=1, mode='grid-wrap'))[:, None]
            if warm:
                c = c * (1 - warm * smooth(.35, 0, q[:, 2])[:, None] * np.array([.0, .10, .28]))
            col[sl], cav[sl] = c, np.clip(.88 + .24 * h, .5, 1)
        store(layer, y, x, col, nor, N, T, B, .92, cav)
        spread(layer, box, y, x)


BARK_TONE = [(-1.3, (46, 36, 28)), (-.7, (62, 50, 41)), (-.2, (98, 83, 72)), (.3, (134, 116, 102)), (.8, (166, 147, 130)), (1.2, (196, 178, 160))]


def wood_parts(name, wood, layer, box, counts, floor, heads, h=.016, tone=BARK_TONE, warm=.6):
    p, faces = wood.grid(h, floor)
    out, pack = [], None
    for want in counts:
        q, f, own = (*thin(p, faces, want), None) if want else wood.rings(floor, heads)
        mid = q[f].mean(1)
        keep = np.ones(len(f), bool)
        for c, r in heads:  # nobody sees the wood in the middle of the leaves
            keep &= np.linalg.norm(mid - c, axis=1) > r * .22
        f = f[keep]
        uv, n, pack = wood.charts(q, f, box, pack, None)
        me = new_mesh(name, q, f, uv, n)
        if not out:
            wood.bake(layer, box, me, tone, warm=warm)
        out.append(mesh_part(me, layer))
    return out


# ---- the two Joshua trees

LIVE = [(2 + i * 42, 886, 40 + i * 42, 1022) for i in range(7)]
DEAD = [(300 + i * 42, 886, 338 + i * 42, 1022) for i in range(5)]
BROAD = [(2 + i * 64, 566, 62 + i * 64, 790) for i in range(6)]
DEAD_B = [(390 + i * 42, 566, 428 + i * 42, 790) for i in range(4)]


def blade_pictures():
    greens = [((38, 56, 24), (78, 104, 42), (122, 146, 74)), ((34, 52, 24), (66, 92, 40), (106, 132, 68)), ((42, 60, 24), (92, 116, 48), (142, 162, 86)), ((32, 50, 24), (58, 84, 42), (92, 120, 66)),
              ((40, 58, 24), (86, 110, 42), (132, 152, 74)), ((36, 54, 26), (72, 98, 46), (114, 138, 76)), ((58, 56, 26), (116, 116, 56), (160, 156, 88))]
    for i, (a, b, c) in enumerate(greens):
        paint_blade(0, LIVE[i], [(0, a), (.30, tuple(.35 * u + .65 * v for u, v in zip(a, b))), (.68, c), (.86, tuple(v * .96 for v in c)), (.95, (128, 98, 58)), (1, (96, 64, 38))], [(0, c), (.4, (176, 184, 112)), (.85, (196, 190, 128)), (1, (120, 84, 50))], i, rim=.22)
    for i, (a, b) in enumerate((((112, 82, 56), (186, 150, 108)), ((92, 66, 44), (158, 122, 84)), ((126, 98, 70), (206, 172, 130)), ((78, 56, 40), (136, 102, 72)), ((118, 82, 50), (192, 146, 96)))):
        for box, layer in ((DEAD[i], 0),) + (((DEAD_B[i], 1),) if i < 4 else ()):
            paint_blade(layer, box, [(0, a), (.45, b), (1, tuple(v * .72 for v in a))], [(0, a), (.5, tuple(min(v * 1.12, 255) for v in b)), (1, a)], 20 + i, rough=.9, streak=.22, two=.13)
    broad = [((36, 54, 28), (68, 94, 52), (104, 130, 80)), ((34, 52, 30), (58, 86, 52), (90, 118, 76)), ((44, 62, 28), (86, 112, 56), (128, 150, 86)), ((32, 50, 30), (54, 80, 50), (82, 110, 74)),
             ((46, 62, 30), (94, 116, 58), (138, 156, 92)), ((44, 48, 26), (86, 92, 52), (124, 126, 78))]
    for i, (a, b, c) in enumerate(broad):
        paint_blade(1, BROAD[i], [(0, a), (.25, b), (.7, c), (.90, c), (.965, (134, 98, 62)), (1, (104, 62, 40))], [(0, (120, 126, 74)), (.3, (188, 194, 138)), (.88, (204, 200, 146)), (1, (130, 84, 54))],
                    30 + i, 'lens', rim=.17, widest=.42, streak=.13, two=.16)


def head(part, centre, axis, R, blades, wide, rng, most=122, kind='spike', strips=LIVE):
    """A round head of stiff blades. most: how far round to the back they stand (degrees from the axis)."""
    a, b = around(axis)
    turn = rng.uniform(0, 6.28)
    top, low = math.cos(math.radians(4)), math.cos(math.radians(most))
    for k in range(blades):
        t = (k + .5) / blades
        lean = math.acos(top + (low - top) * t) + rng.normal(0, .06)
        th = turn + k * 2.39996 + rng.normal(0, .10)
        out = a * math.cos(th) + b * math.sin(th)
        way = unit(axis * math.cos(lean) + out * math.sin(lean))
        size = R * (rng.uniform(.93, 1.06) if k % 4 else rng.uniform(.66, .84))
        old = smooth(math.radians(88), math.radians(120), lean)
        if kind == 'spike':
            size *= 1 + .06 * way[2]
            pick = 6 if rng.uniform() < old * .75 else rng.integers(6)
            up = UP + axis * .3 + unit(rng.normal(size=3)) * .25
            spike(part, centre + way * R * .10, way, size - R * .10, wide * R * rng.uniform(.85, 1.15), up, strips[pick], n=unit(way + UP * .25), soft=.42)
        else:  # long broad leaves that bow under their weight the more they lie down
            size *= (1.04 - .10 * abs(math.sin(lean))) * (1 - .10 * old)
            pick = 5 if rng.uniform() < old * .7 else rng.integers(5)
            sag = R * (.05 + .30 * math.sin(lean) ** 2) * rng.uniform(.6, 1.3)
            up = unit(UP + axis * .5 + unit(rng.normal(size=3)) * .12)
            p0 = centre + way * R * .07
            p1, p2 = p0 + way * size * .42 - UP * sag * .02, p0 + way * size - UP * sag
            leaf(part, [p0, p1, p2], [0, wide * R * rng.uniform(.88, 1.12)], up, strips[pick], [0, .42], fold=.35, n=unit(way + UP * .3), soft=.35)


def skirt(part, branch, long, count, R, wide, rng, strips, closed=False, flare=(14, 38), size=(.55, .85)):
    """The dead leaves of other years, laid back along the branch under its head, the upper ones over the lower."""
    for k in range(count):
        t = (k + rng.uniform(0, 1)) / count
        s = branch.long - R * .02 - long * t ** 1.15
        i = int(np.clip(np.searchsorted(branch.s, s), 1, len(branch.s) - 2))
        th = k * 2.39996 + rng.normal(0, .25)
        out = branch.a[i] * math.cos(th) + branch.b[i] * math.sin(th)
        f = math.radians(rng.uniform(*flare)) * (1.15 - .5 * t)
        way = unit(-branch.t[i] * math.cos(f) + out * math.sin(f) - UP * .22)
        spike(part, branch.p[i] + out * branch.r[i] * .85, way, R * rng.uniform(*size) * (1 - .25 * t), wide * rng.uniform(.8, 1.2), out, strips[rng.integers(len(strips))], thick=.35, closed=closed,
              n=unit(out + UP * .2), soft=.35)


def tree(name, layer, box, per, seed, foot, scale, limbs, toes, heads, counts, tone, k, blades, dead, kind, strips, dead_strips, wide, sink, most, rough, lumps, flare, grown=1.):
    """limbs: name -> [(x, y, depth, radius)...] in pixels of the sheet; heads: limb -> length of its blades;
    grown: so many times longer are the green ones (the wood and the dead leaves stay)."""
    P = lambda x, y, d: np.array([(x - foot[0]) / scale, d, (foot[1] - y) / scale])
    br = {n: Branch([P(*q[:3]) for q in l], [q[3] / scale for q in l]) for n, l in limbs.items()}
    roots = [Branch([np.array(q[:3]) for q in l], [q[3] for q in l]) for l in toes]
    im = picture('bark_' + name)
    sample = [even(im[im.shape[0] - h:, a:b], (16, 9), 1.) for (a, b), h in zip(EDGES[name], [s[3] - s[2] for s in BARK[name]])]
    wood = Wood(list(br.values()) + roots, sample, per, seed, k=k, rough=rough, lumps=lumps)
    middle = [(br[n].p[-1], R) for n, R in heads.items()]
    trunk = wood_parts(name, wood, layer, box, counts, -.09, middle, tone=tone)
    for lvl, level in enumerate(('', '_lo')):
        rng = np.random.default_rng(seed)
        leaves, hang = Part(layer), Part(layer)
        big = max(heads.values())
        for n, R in heads.items():
            b = br[n]
            axis = unit(b.t[-4] + UP * .55)
            share = (R / big) ** (1.0 if kind == 'spike' else .5)
            head(leaves, b.p[-1], axis, R * grown, int(blades[lvl] * share), wide[lvl], rng, most if n != 'small' else 70, kind, strips)
            if n == 'small':  # (it is nearly dry)
                skirt(hang, b, R * .5, 30 if not lvl else 10, R * 1.25, .013 * (1.6 if lvl else 1), rng, dead_strips, True, (50, 95), (.8, 1.1))
            skirt(hang, b, min(R * (1.45 if kind == 'spike' else .85), b.long * .72), max(int(dead[lvl] * share), 5), R, .075 * R * (1.5 if lvl else 1) ** .9, rng, dead_strips, flare=flare)
        piece('de_' + name + level, [trunk[lvl], leaves, hang], sink, shade=.72)


GREEN = float(O.get('green', 1.45))  # the owner, 27 December: "Increase size of Joshua tree leaves only"


def joshua():
    L = {'trunk': [(214, 706, 0, 32), (216, 690, 0, 34), (222, 640, 0, 32), (236, 580, 0, 28), (250, 520, 0, 27), (262, 470, 0, 27), (269, 430, 0, 24), (277, 385, 0, 17), (278, 345, 0, 16), (272, 300, 0, 15)],
         'top': [(276, 330, 0, 16), (268, 285, .02, 17), (254, 250, .02, 15), (238, 222, .01, 13), (232, 185, 0, 12), (232, 150, 0, 12), (233, 116, 0, 9)],
         'big_l': [(256, 452, 0, 18), (232, 418, .10, 18), (200, 380, .24, 17), (172, 342, .40, 15), (148, 300, .58, 13), (126, 262, .76, 11), (112, 238, .84, 10)],
         'low_l': [(214, 398, .16, 14), (186, 388, .06, 12), (156, 385, -.04, 11), (132, 382, -.09, 10), (110, 375, -.12, 8)],
         'mid_l': [(230, 414, .10, 13), (223, 385, .12, 12), (216, 352, .13, 11), (212, 311, .13, 7)],
         'up_l': [(268, 285, 0, 14), (244, 254, -.10, 14), (212, 234, -.20, 12), (184, 206, -.27, 10), (162, 157, -.30, 9)],
         'up_r': [(277, 325, 0, 14), (289, 276, .12, 13), (306, 238, .28, 13), (330, 206, .44, 11), (354, 141, .56, 10)],
         'small': [(300, 246, .22, 12), (294, 222, .14, 11), (290, 192, .10, 7)],
         'big_r': [(276, 398, 0, 19), (306, 366, -.18, 18), (342, 339, -.40, 17), (374, 308, -.62, 14), (396, 276, -.82, 11), (412, 237, -.94, 10)],
         'low_r': [(270, 456, 0, 15), (300, 431, .14, 13), (336, 417, .28, 11), (370, 406, .40, 10), (396, 392, .48, 9), (416, 375, .50, 8)],
         'back_r': [(352, 412, .34, 11), (371, 388, .37, 10), (374, 356, .37, 9), (364, 326, .36, 8), (351, 291, .35, 6)]}
    T = lambda x, y, r: [(x * .16, y * .16, .62, .10), (x * .30, y * .30, .34, .10), (x * .58, y * .58, .12, .085), (x * .90, y * .90, .02, .05), (x * 1.04, y * 1.04, -.05, .025)]
    toes = [T(-.62, .14, 1), T(-.36, -.40, 1), T(.42, -.38, 1), T(.64, .10, 1), T(-.28, .52, 1), T(.34, .52, 1), T(.05, -.40, 1)]
    heads = {'top': .47, 'big_l': .49, 'up_r': .46, 'big_r': .47, 'low_r': .41, 'low_l': .395, 'up_l': .38, 'mid_l': .30, 'back_r': .235, 'small': .14}
    tree('joshua', 0, (0, 0, 1024, 880), 137, 5, (213, 695), 137, L, toes, heads, (1600, 0), BARK_TONE, .06, (175, 66), (92, 34), 'spike', LIVE, DEAD, (.112, .170), .04, 124, .042, .024, (12, 38), grown=GREEN)


def joshua_b():
    L = {'trunk': [(257, 682, 0, 38), (257, 664, 0, 36), (257, 620, 0, 30), (257, 560, 0, 27), (258, 505, 0, 27), (258, 470, 0, 25), (258, 430, 0, 16)],
         'top': [(258, 480, 0, 20), (258, 420, 0, 16), (257, 360, 0, 15), (259, 300, 0, 14), (262, 250, 0, 12), (265, 192, 0, 9)],
         'left': [(254, 505, 0, 22), (240, 462, .01, 20), (218, 422, .02, 17), (198, 385, .03, 15), (176, 345, .04, 12), (150, 294, .04, 9)],
         'right': [(260, 510, 0, 18), (278, 478, -.08, 15), (299, 452, -.18, 13), (318, 422, -.28, 11), (337, 373, -.38, 8)]}
    T = lambda x, y: [(x * .45, y * .45, .30, .06), (x * .75, y * .75, .12, .055), (x * .95, y * .95, .02, .04), (x * 1.05, y * 1.05, -.05, .025)]
    toes = [T(.225 * math.cos(t), .215 * math.sin(t)) for t in (.1, 1.0, 2.2, 3.1, 4.1, 5.3)]
    heads = {'top': .68, 'left': .60, 'right': .54}
    tone = [(s, (c[0] * 1.10, c[1] * 1.05, c[2] * .99)) for s, c in BARK_TONE]
    tree('joshua_b', 1, (0, 0, 1024, 560), 150, 8, (257, 670), 209, L, toes, heads, (1050, 0), tone, .055, (142, 58), (84, 30), 'leaf', BROAD, DEAD_B, (.158, .225), .04, 140, .030, .014, (8, 30))


# ---- the cacti

SPINE = [(2 + i * 22, 850, 22 + i * 22, 1020) for i in range(4)]  # pale straw, straw, golden, brown at the root
PETAL = [(96 + i * 60, 850, 152 + i * 60, 1020) for i in range(3)]
WOOL = (290, 850, 460, 1020)


class Ribs:
    """A ribbed body: a middle line, how thick it is along its skin, ribs with a round back and sharp grooves between."""
    def __init__(self, line, profile, count, deep, seed, first=None, sharp=1.7, rows=700, wander=.05):
        """profile: (how far along the line, radius) from root to tip."""
        b = Branch(line, np.full(len(line), .1), step=.004)
        pr = np.asarray(profile, float)
        run = np.r_[0, np.cumsum(np.hypot(np.diff(pr[:, 0]), np.diff(pr[:, 1])))]
        q = np.linspace(0, run[-1], rows)
        self.along, self.r = np.interp(q, run, pr[:, 0]), np.interp(q, run, pr[:, 1])
        self.r[:-3] = ND.gaussian_filter1d(self.r, 5, mode='nearest')[:-3]
        self.long, self.q = run[-1], np.linspace(0, 1, rows)
        at = np.interp(self.along, b.s, np.arange(len(b.s)))
        pick = lambda a: np.stack([np.interp(at, np.arange(len(a)), a[:, k]) for k in range(3)], 1)
        self.t = unit(pick(b.t))
        a = np.zeros_like(self.t)
        a[-1] = unit(np.cross(self.t[-1], [0, 1, 0]) if first is None else first)
        for i in range(rows - 2, -1, -1):
            a[i] = unit(a[i + 1] - self.t[i] * (a[i + 1] @ self.t[i]))
        self.a, self.b = a, np.cross(self.t, a)
        over = np.maximum(self.along - b.long, 0)
        self.mid = pick(b.p) + self.t * over[:, None]
        self.count, self.sharp, self.stem = count, sharp, b.long
        rng = np.random.default_rng(seed)
        self.deep = np.asarray(deep(self.q) if callable(deep) else np.full(rows, deep), float)
        self.off = ND.gaussian_filter1d(rng.normal(size=(rows, count)), rows / 9, axis=0, mode='nearest')
        self.off *= wander * 2 * np.pi / count / max(np.abs(self.off).max(), 1e-9) * smooth(1, .8, self.q)[:, None]
        self.fat = ND.gaussian_filter1d(rng.normal(size=(rows, count)), rows / 14, axis=0, mode='nearest')
        self.fat *= .022 / max(np.abs(self.fat).max(), 1e-9)

    def rib(self, th, i):
        """Which rib, and where across it (-1 to 1, 0 = its back)."""
        k = th / (2 * np.pi) * self.count
        n = np.floor(k).astype(int) % self.count
        f = (k - np.floor(k)) * 2 - 1
        return n, f

    def radius(self, i, th):
        n, f = self.rib(th, i)
        h = 1 - np.abs(f) ** self.sharp
        return self.r[i] * (1 - self.deep[i] * (1 - h)) * (1 + self.fat[i, n] * h)

    def at(self, i, th):
        n, _ = self.rib(th + 1e-6, i)
        t = th + self.off[i, n]
        d = self.a[i] * np.cos(t)[..., None] + self.b[i] * np.sin(t)[..., None]
        return self.mid[i] + d * self.radius(i, th)[..., None], d

    def back(self, rib):
        return (rib + .5) / self.count * 2 * np.pi

    def surface(self, cols, bumps=None):
        th = (np.arange(cols) + .5) / cols * 2 * np.pi
        i = np.arange(len(self.q))[:, None]
        n, _ = self.rib(th[None], i)
        t = th[None] + self.off[i, n]
        d = self.a[:, None] * np.cos(t)[..., None] + self.b[:, None] * np.sin(t)[..., None]
        r = self.radius(np.broadcast_to(i, (len(self.q), cols)), np.broadcast_to(th[None], (len(self.q), cols)))
        if bumps is not None:
            r = r + bumps
        p = self.mid[:, None] + d * r[..., None]
        du = np.roll(p, -1, 1) - np.roll(p, 1, 1)
        nor = unit(np.cross(du, np.gradient(p, axis=0)))
        return p, nor * np.sign((nor * (d + self.t[:, None] * .2)).sum(2, keepdims=True))

    def light(self, rings, box, name, smooth_=.55):
        """The light body: a corner on each rib and in each groove, ring by ring, closed at the tip."""
        n = self.count * 2
        x0, y0, x1, y1 = box
        U, V = lambda k: (x0 + 3 + k / n * (x1 - x0 - 6)) / SIZE, lambda v: (y0 + 3 + v * (y1 - y0 - 6)) / SIZE
        p, nor, faces, uv = [], [], [], []
        th = np.arange(n) / n * 2 * np.pi
        slope = np.gradient(self.r) / np.maximum(np.gradient(self.along), 1e-6)
        for v in rings:
            i = int(round(v * (len(self.q) - 1)))
            q, d = self.at(np.full(n, i), th)
            p.append(q)
            m = np.clip(-slope[i], -.4, 8)
            nor.append(unit(d + self.t[i] * m))
        p, nor = np.concatenate(p + [self.mid[-1:] + self.t[-1:] * .0]), np.concatenate(nor + [self.t[-1:]])
        for j in range(len(rings) - 1):
            for i in range(n):
                k = (i + 1) % n
                q = [j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i]
                u = [(U(i), V(rings[j])), (U(i + 1), V(rings[j])), (U(i + 1), V(rings[j + 1])), (U(i), V(rings[j + 1]))]
                for t in (((0, 1, 2), (0, 2, 3)) if i % 2 else ((0, 1, 3), (1, 2, 3))):
                    faces.append([q[x] for x in t]), uv.append([u[x] for x in t])
        j = len(rings) - 1
        for i in range(n):
            faces.append([j * n + i, j * n + (i + 1) % n, len(p) - 1]), uv.append([(U(i), V(rings[j])), (U(i + 1), V(rings[j])), (U(i + .5), V(1))])
        return new_mesh(name, p, faces, uv, nor)

    def cushions(self, step, start=.03, end=.985, seed=0):
        """Where the spines grow: (row, rib) along the back of each rib, not quite even, neighbours out of step."""
        rng, out = np.random.default_rng(seed), []
        for k in range(self.count):
            v = start + rng.uniform(0, 1) * step
            while v < end:
                out.append((v, k))
                v += step * rng.uniform(.88, 1.12)
        return out

    def paint(self, layer, box, me, look, spots, star, wool, seed, cream=0., scale=1., rough=.62):
        """look(f, q): the skin's colour for places across a rib and along the body. star: rays drawn on the skin (count, length, how strong)."""
        x0, y0, x1, y1 = box
        H, W = y1 - y0, x1 - x0
        q = np.clip((np.arange(H) + .5 - 3) / (H - 6), 0, 1)
        k = np.clip((np.arange(W) + .5 - 3) / (W - 6), 0, 1 - 1e-9) * self.count
        f = (k - np.floor(k)) * 2 - 1
        i = (q * (len(self.q) - 1)).astype(int)
        r = self.r[i]
        # metres on the skin, for round spots
        uy, ux = self.long / (H - 6), 2 * np.pi * np.maximum(r, .01) / (W - 6)
        c = look(np.abs(f)[None], q[:, None], np.random.default_rng(seed))
        c = c * (1 + .10 * cloud((H, W), (22, 9), seed) + .07 * cloud((H, W), (5, 4), seed + 1) + .05 * cloud((H, W), (9, .8), seed + 2))[..., None]
        bump = cloud((H, W), (5, 3), seed + 3) * .0012
        rng = np.random.default_rng(seed + 4)
        shade, ray, dot, rim = np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W))
        raytone = np.zeros((H, W))
        for v, rib in spots:
            cy, cx = 3 + v * (H - 6), 3 + (rib + .5) / self.count * (W - 6)
            j = int(np.clip(cy, 0, H - 1))
            R = star[1] * 1.15
            hy, hx = int(R / uy) + 2, int(min(R / ux[j] + 2, W / self.count * 1.2))
            ys, xs = np.arange(max(j - hy, 0), min(j + hy + 1, H)), np.arange(int(cx) - hx, int(cx) + hx + 1)
            dy, dx = (ys - cy)[:, None] * uy, (xs - cx)[None] * ux[j]
            dy, dx = np.broadcast_arrays(dy, dx)
            at = np.ix_(ys, xs % W)
            d = np.hypot(dy, dx) / wool[1]
            dot[at] = np.maximum(dot[at], 1 - smooth(.6, 1.05, d))
            rim[at] = np.maximum(rim[at], (1 - smooth(1.0, 2.6, d)) * .8)
            bump[at] += wool[1] * .5 * np.maximum(1 - d * .55, 0) ** 2
            start = rng.uniform(0, 6.28)
            for m in range(star[0]):
                t = start + (m + rng.uniform(-.25, .25)) / star[0] * 2 * np.pi
                long = star[1] * rng.uniform(.65, 1.1) * (1.1 if math.sin(t) < 0 else .85)
                for lay, sy, sx, wd in ((shade, -.004 * scale, .003 * scale, 1.5), (ray, 0, 0, 1.)):
                    e = (dx - sx) * math.cos(t) + (dy - sy) * math.sin(t)
                    o = np.abs(-(dx - sx) * math.sin(t) + (dy - sy) * math.cos(t))
                    wide = star[2] * wd * np.clip(1 - e / long, 0, 1) + uy * .35
                    on = (1 - smooth(.6, 1.2, o / wide)) * (e > 0) * (e < long)
                    if lay is ray:
                        raytone[at] = np.where(on > ray[at], .75 + .35 * np.clip(e / long, 0, 1) + rng.uniform(-.1, .1), raytone[at])
                    lay[at] = np.maximum(lay[at], on)
        c = c * (1 - .42 * np.maximum(shade * .9, rim)[..., None])
        c = c * (1 - ray[..., None]) + np.array([226, 200, 146]) / 255 * raytone[..., None] * ray[..., None]
        w = np.array(wool[0]) / 255 * (1 + .25 * cloud((H, W), 1.0, seed + 6))[..., None]
        c = c * (1 - dot[..., None]) + w * dot[..., None]
        # what the light body lacks of the true shape
        rows = np.arange(len(self.q)) / (len(self.q) - 1) * (H - 6) + 2.5
        fine = ND.map_coordinates(bump, np.meshgrid(rows, np.arange(W) , indexing='ij'), order=1, mode='nearest')
        _, nor = self.surface(W, fine)
        y, x, p, N, T, B = texels(me)
        iy, ix = np.clip(y - y0, 0, H - 1), np.clip(x - x0, 0, W - 1)
        row = np.clip((iy - 2.5) / (H - 6), 0, 1) * (len(self.q) - 1)
        col = np.clip((ix - 2.5) / (W - 6), 0, 1 - 1e-9) * W - .5
        m = unit(np.stack([ND.map_coordinates(nor[..., a], [row, col], order=1, mode='grid-wrap') for a in range(3)], 1))
        groove = np.abs(f)[ix]
        cav = np.clip(1 - .55 * smooth(.45, 1, groove) * np.clip(self.deep[i][iy] / .14, 0, 1), .4, 1)
        store(layer, y, x, c[iy, ix], m, N, T, B, rough + .15 * ray[iy, ix], cav)
        spread(layer, box, y, x)

    def spines(self, part, spots, fans, long, wide, strips, rng, every=1., closed=False, soft=.3, tip=None):
        """fans: lists of (to the side, up, length) that take turns. tip: how much longer near the end of the body."""
        for m, (v, rib) in enumerate(spots):
            if rng.uniform() > every:
                continue
            i = int(v * (len(self.q) - 1))
            p, d = self.at(np.array([i]), np.array([self.back(rib)]))
            j, k = max(i - 6, 0), min(i + 6, len(self.q) - 1)
            up = unit(self.at(np.array([k]), np.array([self.back(rib)]))[0][0] - self.at(np.array([j]), np.array([self.back(rib)]))[0][0])
            side = unit(np.cross(up, d[0]))
            out = np.cross(side, up)
            out = out if out @ d[0] > 0 or v > .9 else -out
            p = p[0] - out * .006
            for s, u, l in fans[m % len(fans)]:
                way = unit(out + side * (s + rng.normal(0, .16)) + up * (u + rng.normal(0, .16)))
                spike(part, p, way, long * l * rng.uniform(.82, 1.15) * (1 if tip is None else 1 + tip * smooth(.8, 1, v)), wide, UP + out * .3, strips[rng.integers(len(strips))], thick=.75, closed=closed, n=out, soft=soft)


def dome(length, radii, r, high, steps=14):
    """A profile that ends in a round head: (along, radius) of the stem, then the head."""
    out = [q for q in radii]
    for t in np.linspace(0, math.pi / 2, steps + 1)[1:]:
        out.append((length + math.sin(t) * high, max(r * math.cos(t) ** .82, 0)))
    return out


def spine_pictures():
    for i, stops in enumerate(([(0, (176, 140, 92)), (.3, (232, 208, 160)), (1, (244, 228, 190))], [(0, (156, 112, 66)), (.3, (222, 188, 126)), (1, (240, 216, 164))],
                               [(0, (150, 96, 44)), (.3, (220, 168, 84)), (1, (240, 204, 128))], [(0, (110, 72, 46)), (.4, (186, 146, 98)), (1, (226, 196, 146))])):
        paint_blade(2, SPINE[i], stops, stops, 60 + i, rough=.6, two=.06)
    for i, (a, b, c) in enumerate((((142, 66, 16), (222, 138, 24), (246, 188, 50)), ((160, 78, 18), (232, 154, 30), (250, 204, 72)), ((126, 58, 16), (206, 118, 20), (238, 170, 40)))):
        paint_blade(2, PETAL[i], [(0, a), (.35, b), (.85, c), (1, tuple(v * .9 for v in b))], [(0, b), (.6, (250, 208, 92)), (1, (248, 200, 84))], 70 + i, 'lens', rim=.12, streak=.16, widest=.45, two=.14, rough=.55)
    n = WOOL[2] - WOOL[0]
    y, x = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij')
    t, r = np.arctan2(y, x), np.hypot(x, y)
    hair = cloud((n, n), 1.0, 80) * .6 + np.sin(t * 60 + cloud((n, n), 5, 81) * 5) * .3
    c = ramp(np.clip(.5 + hair * .5 - .25 * (1 - r), 0, 1), [(0, (120, 82, 44)), (.5, (190, 148, 88)), (1, (226, 194, 134))])
    tile(2, WOOL, c, hair * 1.2, rough=.95)


def green(stops_low, stops_high):
    """Skin from groove to back of a rib: two runs that change along the body."""
    def look(f, q, rng):
        k = 1 - f + .0 * q
        a, b = ramp(k, stops_low), ramp(k, stops_high)
        m = smooth(.05, .8, q + 0 * f)[..., None]
        return a * (1 - m) + b * m
    return look


def tall():
    s = 238.
    P = lambda x, y, d=0.: np.array([(x - 229) / s, d, (703 - y) / s])
    skin = green([(0, (40, 58, 36)), (.30, (54, 76, 44)), (.75, (82, 104, 60)), (1, (140, 154, 102))], [(0, (38, 58, 40)), (.30, (50, 76, 50)), (.75, (76, 104, 68)), (1, (144, 162, 118))])

    def foot(f, q, rng):  # its foot has gone to cork
        c = skin(f, q, rng)
        n = cloud(c.shape[:2], (6, 5), 77)
        m = (smooth(.045, .008, q + .012 * n) * (.9 - .2 * f))[..., None]
        yellow = (smooth(.6, 1.2, cloud(c.shape[:2], (60, 20), 78)) * smooth(.5, .1, q) * .5)[..., None]
        c = c * (1 - yellow) + np.array([132, 134, 62]) / 255 * yellow
        return c * (1 - m) + np.array([146, 120, 92]) / 255 * (1 + .22 * n[..., None]) * m
    body = Ribs([P(229, 712), P(231, 560), P(231, 400), P(229, 250), P(228, 92)],
                dome(620 / s, [(0, .160), (.05, .176), (.14, .196), (.45, .212), (1.0, .206), (1.35, .195), (1.9, .188), (2.3, .181), (620 / s, .170)], .170, 46 / s), 13, .15, 1)
    left = Ribs([P(214, 402, .0), P(180, 402, .02), P(148, 384, .05), P(126, 350, .09), P(115, 300, .12), P(113, 240, .145), P(113, 190, .155)],
                dome(1.17, [(0, .140), (.10, .152), (.25, .163), (.5, .171), (.9, .169), (1.17, .160)], .160, 38 / s), 11, .15, 2)
    right = Ribs([P(246, 404, .0), P(280, 403, -.02), P(312, 390, -.06), P(333, 357, -.10), P(341, 310, -.14), P(342, 265, -.17), P(342, 226, -.19)],
                 dome(1.00, [(0, .130), (.10, .142), (.25, .152), (.45, .158), (.8, .155), (1.00, .146)], .146, 34 / s), 11, .15, 3)
    stems = [(body, (0, 0, 380, 846), .110, foot), (left, (384, 340, 690, 846), .098, skin), (right, (694, 400, 1000, 846), .098, skin)]
    parts = {'': [], '_lo': []}
    for n, (b, box, step, look) in enumerate(stems):
        end = float(b.q[np.argmax(b.along >= b.stem - 1e-6)])  # where the head begins
        fine = ([0, .045, .20, .45, .68, end] if n == 0 else [.05, .14, .23, .32, .42, .55, end]) + [end + (1 - end) * k for k in (.36, .66, .88)]
        few = ([0, .06, .45, end] if n == 0 else [.06, .24, .42, end]) + [end + (1 - end) * k for k in (.42, .80)]
        spots = b.cushions(step / b.long, .03 if n == 0 else .13, .97, n)
        me = b.light(fine, box, 'body')
        b.paint(2, box, me, look, spots, (8, .040, .0034), ((132, 98, 72), .0115), 11 + n)
        b.spots = spots
        parts[''].append(mesh_part(me, 2)), parts['_lo'].append(mesh_part(b.light(few, box, 'body_lo'), 2))
    for level in parts:
        rng, sp = np.random.default_rng(4), Part(2)
        for b, _, _, _ in stems:
            if not level:
                low = [q for q in b.spots if q[0] < .93]
                b.spines(sp, low, [[(-.75, .5, 1)], [(.75, -.2, 1), (-.4, -.7, .8)], [(.6, .7, .95)], [(-.8, -.4, 1)], [(.1, .0, 1), (.9, .4, .8)]], .082, .0100, SPINE, rng, every=.80)
                b.spines(sp, [q for q in b.spots if q[0] >= .93], [[(0, .3, 1)], [(.5, .1, 1), (-.3, .4, .8)], [(-.5, .1, 1)]], .105, .0100, SPINE[:3], rng)
                for k in range(13):  # the young spines on its crown
                    o = b.a[-1] * math.cos(k * 2.4) + b.b[-1] * math.sin(k * 2.4)
                    spike(sp, b.mid[-1] + o * .012 * k ** .7 - b.t[-1] * .006, unit(b.t[-1] + o * (.12 + .07 * k)), .10 * rng.uniform(.75, 1.2), .0095, o, SPINE[1 + k % 2], thick=.75, closed=False)
            else:
                b.spines(sp, b.spots, [[(-.6, .4, 1)], [(.6, -.1, 1)]], .10, .019, SPINE, rng, every=.38)
        piece('de_cactus_tall' + level, parts[level] + [sp], .03, shade=.62)


def flower(part, at, up, big, rng, outer, inner, cup):
    """Petals in two rings round a closed middle, open to the sky."""
    a, b = around(up)
    turn = rng.uniform(0, 6.28)
    for ring, (count, lean, long, start) in enumerate(((outer, cup, 1., .30), (inner, cup * .45, .92, .16))):
        for k in range(count):
            t = turn + (k + ring * .5 + rng.uniform(-.12, .12)) / count * 6.283
            o = a * math.cos(t) + b * math.sin(t)
            f, l = math.radians(lean * rng.uniform(.8, 1.2)), big * long * rng.uniform(.88, 1.1)
            r = at + o * big * start * .5
            way = up * math.cos(f) + o * math.sin(f)
            p1, p2 = r + way * l * .5 + o * big * .10, r + way * l
            box = PETAL[rng.integers(3)]
            x0, y0, x1, y1 = [(v + (.5 if i < 2 else -.5)) / SIZE for i, v in enumerate(box)]
            m, ym = (x0 + x1) / 2, y0 + (y1 - y0) * .45
            s = np.cross(up, o)
            w = big * (.33 if ring == 0 else .27)
            L, R = p1 - s * w + 0 * o, p1 + s * w
            n = unit(o + up * .5)
            for q, u in (([r, L, p2], [(m, y0), (x0, ym), (m, y1)]), ([r, p2, R], [(m, y0), (m, y1), (x1, ym)])):
                q = [q[0], q[1], q[2]]
                part.tri(q, u, o, unit(n + (s if u[1][0] == m else -s) * .35), .7)
            part.tri([r, L, p2], [(m, y0), (x0, ym), (m, y1)], up - o * .3, unit(up - o * .3), .6)
            part.tri([r, p2, R], [(m, y0), (m, y1), (x1, ym)], up - o * .3, unit(up - o * .3), .6)


def barrel():
    s = 461.
    pr = [(0, 100), (12, 122), (34, 143), (66, 158), (110, 169), (150, 173), (190, 168), (225, 156), (255, 136), (278, 108), (291, 78), (296, 48), (296, 20), (295, 0)]
    skin = green([(0, (36, 56, 32)), (.30, (42, 68, 34)), (.74, (58, 88, 42)), (.92, (104, 124, 70)), (1, (172, 176, 114))], [(0, (34, 56, 34)), (.30, (42, 72, 38)), (.74, (62, 96, 48)), (.92, (110, 134, 78)), (1, (182, 188, 126))])

    def look(f, q, rng):
        c = skin(f, q, rng)
        n = cloud(c.shape[:2], (5, 5), 97)
        m = (smooth(.10, .0, q + .02 * n) * .8)[..., None]
        c = c * (1 - m) + np.array([128, 92, 48]) / 255 * (1 + .2 * n[..., None]) * m
        m = smooth(.86, .93, q + .015 * n)[..., None]
        return c * (1 - m) + np.array([188, 146, 88]) / 255 * (1 + .3 * n[..., None]) * m
    b = Ribs([[0, 0, 0], [0, 0, .3], [0, 0, 296 / s]], [(z / s, r / s) for z, r in pr], 16, lambda q: .135 * smooth(0, .25, q) * smooth(.98, .80, q) + .02, 6, first=[.98, -.2, 0], sharp=1.45, wander=.10)
    box = (384, 0, 1024, 336)
    spots = b.cushions(.096 / b.long, .10, .84, 9)
    me = b.light([.0, .10, .24, .40, .56, .70, .82, .92], box, 'barrel')
    b.paint(2, box, me, look, spots, (0, .05, .0030), ((176, 96, 62), .0125), 21, scale=1.5, rough=.5)
    bodies = {'': mesh_part(me, 2), '_lo': mesh_part(b.light([.0, .18, .42, .64, .82], box, 'barrel_lo'), 2)}
    five = [[(-1.5, .35, 1.0), (1.5, .30, 1.05), (-1.1, -.75, 1.0), (1.15, -.8, .95), (.05, -1.3, .95)], [(-1.6, .1, 1.05), (1.5, .45, 1.0), (-.9, -1.0, 1.0), (1.3, -.55, 1.0), (.15, .9, .75)],
            [(-1.4, .6, .9), (1.6, .05, 1.1), (-1.3, -.45, 1.05), (.8, -1.1, 1.0), (-.1, -.25, 1.0)]]
    for level in ('', '_lo'):
        rng, sp, fl = np.random.default_rng(15), Part(2), Part(2)
        top = b.mid[-1]
        if not level:
            b.spines(sp, spots, five, .118, .0082, SPINE[:3] + SPINE[1:3], rng, soft=.35)
        else:
            b.spines(sp, spots, [[(-1.2, .35, 1.0), (1.1, -.6, 1.0)], [(1.3, .3, 1.05), (-.9, -.8, 1.0)]], .125, .0155, SPINE[:3], rng, every=.92, soft=.35)
        for k in range(46 if not level else 14):  # the young spines round the crown stand up
            t = k * 2.39996
            o = np.array([math.cos(t), math.sin(t), 0])
            spike(sp, top + o * rng.uniform(.19, .27) - UP * .02, unit(o * rng.uniform(.25, 1.1) + UP), .10 * rng.uniform(.7, 1.25), .0095 * (1.8 if level else 1), o, SPINE[1 + k % 2], thick=.75, closed=False)
        spots_f = [(0, 0, 1.12)] + [(.085, t, 1.08) for t in (.3, 1.6, 2.9, 4.1, 5.3)] + [(.158, t, .82) for t in (.05, .8, 1.55, 2.4, 3.15, 3.95, 4.72, 5.5)]
        if level:
            spots_f = [(0, 0, 1.35)] + [(.12, t, 1.25) for t in (.2, 1.25, 2.3, 3.4, 4.4, 5.4)]
        for r, t, big in spots_f:
            t += rng.normal(0, .1)
            o = np.array([math.cos(t), math.sin(t), 0])
            flower(fl, top + o * r - UP * (.012 + r * .10), unit(UP + o * r * 5.5), .118 * big * rng.uniform(.92, 1.08), rng, 5 if not level else 4, 3 if not level else 2, 27 if not level else 30)
        piece('de_cactus_barrel' + level, [bodies[level], sp, fl], .015, shade=.6)


# ---- the agave

AGAVE = [(2 + i * 124, 796, 122 + i * 124, 1020) for i in range(7)]
TOOTH = (880, 796, 900, 1020)
AG_SHAPE = [(0, .62), (.18, .74), (.45, 1.), (.72, .72), (.92, .20), (1, .02)]


def agave_pictures():
    tones = [((46, 64, 44), (78, 102, 72), (116, 138, 102)), ((44, 62, 46), (70, 96, 72), (104, 128, 98)), ((52, 68, 42), (92, 114, 72), (136, 152, 104)), ((44, 62, 46), (74, 100, 76), (116, 138, 108)),
             ((48, 62, 40), (86, 104, 68), (122, 138, 94)), ((36, 50, 38), (56, 80, 62), (80, 104, 82)), ((52, 54, 34), (88, 92, 56), (118, 112, 70))]
    for i, (a, b, c) in enumerate(tones):
        box = AGAVE[i]
        paint_blade(1, box, [(0, a), (.18, b), (.65, c), (.90, c), (.945, (128, 88, 64)), (1, (112, 52, 40))], [(0, (138, 148, 108)), (.4, (196, 204, 160)), (.88, (204, 198, 158)), (.95, (140, 84, 62)), (1, (112, 52, 40))],
                    40 + i, AG_SHAPE, rim=.085, streak=.06, two=.24, rough=.55)
        x0, y0, x1, y1 = box
        k = ALB[1, y0:y1, x0:x1]
        h, w = k.shape[:2]
        v, u = np.linspace(0, 1, h)[:, None], np.linspace(-1, 1, w)[None]
        rng = np.random.default_rng(90 + i)
        for _ in range(3):  # the print of the leaf that lay on it
            at, bow, half = rng.uniform(.30, .62), rng.uniform(.10, .24), rng.uniform(.35, .6)
            d = v - (at + bow * (1 - (np.abs(u) / half) ** 1.6))
            on = np.exp(-(d / .008) ** 2) * (np.abs(u) < half)
            k *= (1 + .20 * on - .10 * (smooth(0, .10, -d) * smooth(.12, .02, -d)) * (np.abs(u) < half))[..., None]
        if i in (4, 6):  # weathered: brown specks and a dry edge
            m = (smooth(.55, 1.1, cloud((h, w), (4, 3), 95 + i)) * (.35 if i == 4 else .7))[..., None]
            k[:] = k * (1 - m) + np.array([150, 116, 78]) / 255 * m
    x0, y0, x1, y1 = TOOTH
    ALB[1, y0:y1, x0:x1] = ramp(np.linspace(0, 1, y1 - y0)[:, None] * np.ones((1, x1 - x0)), [(0, (180, 186, 140)), (.5, (206, 186, 142)), (1, (138, 82, 56))])
    NRM[1, y0:y1, x0:x1] = .5, .5, .6, 1


def agave():
    core = np.array([0, 0, .37])
    #        leaves, lean from, to, length, width, how much they bow
    rings = [(4, 8, 18, .44, .150, .00), (9, 12, 28, .78, .145, .01), (11, 30, 46, .78, .148, .02), (12, 48, 64, .74, .145, .07), (6, 58, 92, .34, .120, .12), (12, 68, 86, .69, .140, .15), (12, 90, 106, .58, .135, .20), (11, 110, 130, .46, .125, .18)]
    few = [(4, 8, 16, .47, .18, .0), (7, 16, 30, .76, .19, .01), (10, 36, 50, .77, .19, .03), (11, 56, 74, .72, .18, .09), (11, 82, 98, .62, .17, .14), (9, 106, 124, .48, .16, .16)]
    for level, table in (('', rings), ('_lo', few)):
        rng, part, teeth = np.random.default_rng(12), Part(1), Part(1)
        turn = .4
        for r, (count, l0, l1, long, wide, bow) in enumerate(table):
            turn += 1.1
            for k in range(count):
                th = turn + (k + rng.uniform(-.22, .22)) / count * 6.2832
                lean = math.radians(rng.uniform(l0, l1))
                o = np.array([math.cos(th), math.sin(th), 0])
                way = UP * math.cos(lean) + o * math.sin(lean)
                size, w = long * rng.uniform(.90, 1.10), wide * rng.uniform(.9, 1.1)
                root = core + way * .045 - UP * .02 + o * .02
                sag = size * bow * rng.uniform(.4, 1.6)
                up = unit(UP * math.sin(lean) - o * math.cos(lean) + 1e-6)  # the side that looks to the middle of the plant
                up = unit(up + np.cross(way, up) * rng.uniform(-.45, .45))  # (each a little on its side)
                curl = up * size * .05 if lean < 1.0 else -UP * 0
                places = [0, .42, .74] if not level else [0, .45]
                f = lambda t: root + way * size * t + curl * (t * t) * 1.2 - UP * sag * t ** 2.2
                widths = [w * np.interp(t, [q[0] for q in AG_SHAPE], [q[1] for q in AG_SHAPE]) for t in places]
                last = r >= len(table) - 1
                pick = 6 if last and rng.uniform() < .45 else (4 if r >= len(table) - 3 and rng.uniform() < .3 else rng.choice([0, 1, 2, 3, 5]))
                line = [f(t) for t in places + [1.]]
                edges = leaf(part, line, widths, up, AGAVE[pick], places, fold=.30, n=unit(way * .4 + UP), soft=.25)
                if not level and r < 7:  # teeth on both edges
                    for e, t in enumerate(np.linspace(.26, .80, 5)):
                        t += rng.uniform(-.03, .03)
                        for sgn in (-1, 1):
                            if (e + k + (sgn > 0)) % 2 or (r > 3 and e % 2):
                                continue
                            i = max(q for q in range(len(places)) if places[q] <= t)
                            a0, b0 = places[i], (places + [1.])[i + 1]
                            g, h = (t - a0) / (b0 - a0), int(sgn > 0)
                            q = edges[i][h] * (1 - g) + edges[i + 1][h] * g
                            tan = unit(edges[i + 1][h] - edges[i][h])
                            side, top = frame(tan, up)
                            q = q - side * sgn * .002
                            tip = q + unit(side * sgn + tan * .4) * .020
                            x0, y0, x1, y1 = [v / SIZE for v in TOOTH]
                            for look in (top, -top):
                                teeth.tri([q - tan * .010, tip, q + tan * .010], [(x0 + .002, y0 + .002), ((x0 + x1) / 2, y1 - .002), (x1 - .002, y0 + .002)], look)
        piece('de_agave' + level, [part, teeth], .02, shade=.72)


# ---- the prickly pear

SKIN = [(2 + (i % 6) * 144, 2 + (i // 6) * 202, 142 + (i % 6) * 144, 198 + (i // 6) * 202) for i in range(12)]
FRUIT = [(2 + i * 202, 412, 200 + i * 202, 560) for i in range(3)]
CROWN = (612, 412, 702, 502)
SPINE_P = [(870 + i * 22, 2, 890 + i * 22, 172) for i in range(4)]
#        foot, top, width (pixels of the front), depth, thickness, twist, lean of its face, pictures: front, back (negative: mirrored)
PEAR = {'base': ((283, 632), (288, 462), 125, .00, .165, 4, 0, 0, 6), 'mid': ((283, 476), (306, 290), 129, -.105, .130, -7, 4, 1, 7), 'big_l': ((214, 404), (182, 214), 127, .010, .125, 9, -3, -8, 8),
        'low_l': ((250, 548), (178, 398), 116, .105, .120, 12, 0, -7, -8), 'small_l': ((149, 446), (81, 321), 85, .035, .105, -8, 0, 2, 10), 'low_r': ((340, 516), (374, 411), 80, .105, .105, -12, 0, 11, -9),
        'small_r': ((390, 460), (457, 334), 82, .030, .105, 10, 0, 3, -10), 'back_r': ((352, 424), (386, 332), 64, .150, .095, 8, 0, -11, 11), 'up_r': ((356, 338), (405, 212), 73, -.075, .100, -9, 0, 5, 2),
        'narrow': ((293, 298), (283, 190), 57, -.130, .085, 10, 0, 4, -4), 'tall': ((318, 300), (334, 153), 78, .045, .110, 6, 0, 9, 9)}
#        middle, width, height in pixels, how far it leans (degrees, to the right), depth, picture
FRUITS = [((305, 133), 37, 52, -5, .045, 0), ((368, 141), 39, 50, 24, .045, 1), ((206, 187), 42, 64, 3, .010, 0), ((109, 250), 42, 54, -40, .010, 2), ((123, 304), 20, 28, -12, .060, 1), ((55, 321), 27, 38, -34, .035, 0),
          ((373, 194), 28, 48, 4, -.055, 2), ((416, 199), 34, 46, 16, -.075, 0), ((467, 316), 32, 44, 10, .030, 1), ((337, 143), 13, 20, 0, .045, 2), ((173, 204), 17, 24, -8, .010, 2), ((125, 327), 17, 22, -10, .060, 3)]
FOOT_PAD = .44


def pad_wide(t, foot=0.):
    """How wide a pad is on its way from foot to top (0 to 1): widest a little over the middle."""
    w = np.sin(np.pi * np.clip(t, 0, 1) ** 1.25) ** .60
    return np.where(t < .55, np.maximum(w, foot), w)


def pear_pictures():
    board = picture('pads')
    w, h = PAD_CELL
    found = {}
    for i in range(12):
        row = 1 - i // 6  # (row 0 of the array is the bottom)
        c = board[row * h:(row + 1) * h, (i % 6) * w:(i % 6 + 1) * w].copy()
        t, u = np.meshgrid((np.arange(h) + .5) / h, (np.arange(w) + .5) / w * 2 - 1, indexing='ij')
        if i in (7, 8):  # another pad stands before its left side
            m = (u < -.55) & (t < (.80 if i == 7 else .50))
            c[m] = c[:, ::-1][m]
        out = pad_wide(t, FOOT_PAD if i in (0, 6) else 0)
        # nothing of what lies behind: the picture is drawn in from a little inside its outline
        k = np.abs(u) / np.maximum(out, .05)
        skin = (c[..., 1] > c[..., 0] * .93) & (c[..., 1] > c[..., 2] * 1.12) & (c @ LUM > .15) if i not in (0, 6) else c @ LUM > .13
        skin = ND.binary_closing(skin, iterations=5)
        reach = np.array([[np.argmax(~np.append(row[w // 2:], False)), np.argmax(~np.append(row[:w // 2][::-1], False))] for row in skin]) / (w / 2)
        reach = np.minimum(reach, out[:, :1] * 1.02)
        reach = ND.gaussian_filter1d(ND.minimum_filter1d(reach, 9, axis=0), 5, axis=0) * .93
        inn = np.minimum(k, 1) * np.where(u > 0, reach[:, :1], reach[:, 1:])
        uu, tt = np.sign(u) * inn, np.clip(t, .05 if i not in (0, 6) else .01, .95)
        c = np.stack([ND.map_coordinates(c[..., a], [tt * h - .5, (uu + 1) / 2 * w - .5], order=1, mode='nearest') for a in range(3)], 2)
        brown = ND.gaussian_filter(c[..., 0] - c[..., 1], 1.0)
        spot = (brown > .012) & (k < .84) & (t > (.22 if i in (0, 6) else .05)) & (t < .96)
        lab, n = ND.label(ND.binary_dilation(spot, iterations=2))
        at = [q for q, m in zip(ND.center_of_mass(brown.clip(0), lab, range(1, n + 1)), ND.sum(spot, lab, range(1, n + 1))) if m > 5] if n else []
        found[i] = [((x + .5) / w * 2 - 1, (y + .5) / h) for y, x in at if y / h > .06]
        l = c @ LUM + 1e-3
        calm = np.where(spot, np.nan, l)
        mean = ND.gaussian_filter(np.where(np.isnan(calm), np.nanmedian(calm), calm), 22, mode='nearest')
        goal = (118 if i not in (0, 6) else 122) / 255 * .92
        f = (goal / mean) ** .72 * (goal / np.nanmedian(calm)) ** .28
        c = c * f[..., None]
        flat = np.median(c[~spot & (k < .8) & (t > .3)], axis=0)
        c = c * (1 + (np.array([98, 120, 62]) / 255 / flat - 1) * .65)  # one plant: their greens come together
        edge = smooth(.80, 1.0, np.minimum(k, 1))[..., None] * .35
        c = c * (1 - edge) + np.array([134, 150, 84]) / 255 * edge
        x0, y0, x1, y1 = SKIN[i]
        zoom = lambda a: np.clip(ND.zoom(a, ((y1 - y0) / h, (x1 - x0) / w) + (1,) * (a.ndim - 2), order=1), 0, 1)
        c = zoom(ND.gaussian_filter(c, (.35, .35, 0)))
        lum = c @ LUM
        rng = ND.gaussian_filter(lum, .7) * 26 + ND.gaussian_filter(lum, 5) * 60 + cloud(lum.shape, 2.0, 200 + i) * .25
        tile(3, SKIN[i], c * (1 + .04 * cloud(lum.shape, 1.2, 230 + i))[..., None], rng, rough=.55, steep=.30)
    for i, (a, b, c) in enumerate((((98, 20, 50), (150, 36, 80), (196, 88, 122)), ((86, 18, 46), (134, 30, 70), (178, 70, 106)), ((72, 18, 42), (114, 26, 60), (156, 58, 90)))):
        x0, y0, x1, y1 = FRUIT[i]
        hh, ww = y1 - y0, x1 - x0
        v = np.linspace(0, 1, hh)[:, None]
        n = cloud((hh, ww), (24, 6), 240 + i) * .5 + cloud((hh, ww), (9, 3), 250 + i) * .35
        k = ramp(np.clip(.45 + .22 * n + .10 * v, 0, 1), [(0, a), (.5, b), (1, c)])
        k = k * (1 - .35 * smooth(.16, 0, v))[..., None] + np.array([96, 104, 54]) / 255 * (.35 * smooth(.16, 0, v))[..., None]
        hgt = np.zeros((hh, ww))
        rng = np.random.default_rng(260 + i)
        yy, xx = np.mgrid[:hh, :ww]
        for r in range(5):
            for q in range(7):
                cy, cx = (r + .75 + rng.uniform(-.2, .2)) / 5.6 * hh, (q + .5 * (r % 2) + rng.uniform(-.25, .25)) / 7 * ww
                d = np.hypot(yy - cy, ((xx - cx + ww / 2) % ww - ww / 2) * .95)
                m = (1 - smooth(2.0, 3.6, d))[..., None]
                k = k * (1 - .35 * (1 - smooth(4, 8, d)))[..., None] * (1 - m) + np.array([228, 196, 150]) / 255 * m
                hgt += 2.2 * np.exp(-(d / 5) ** 2)
        tile(3, FRUIT[i], k, hgt + n * 1.5, rough=.45, steep=.6)
    n = CROWN[2] - CROWN[0]
    y, x = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij')
    k = np.clip(.15 + .75 * smooth(.35, .9, np.hypot(x, y)) + .22 * cloud((n, n), 1.6, 270), 0, 1)
    tile(3, CROWN, ramp(k, [(0, (86, 56, 34)), (.5, (150, 108, 64)), (1, (214, 178, 124))]), k * 6, rough=.9)
    for i in range(4):
        x0, y0, x1, y1 = SPINE_P[i]
        a, b, c, d = SPINE[i]
        ALB[3, y0:y1, x0:x1], NRM[3, y0:y1, x0:x1] = ALB[2, b:d, a:c], NRM[2, b:d, a:c]
    return found


def pear():
    s = 347.
    found = pear_pictures()
    P = lambda x, y, d: np.array([(x - 284) / s, d, (628 - y) / s])
    for level in ('', '_lo'):
        rng = np.random.default_rng(31)
        body, sp, fr = Part(3), Part(3), Part(3)
        for name, (foot, top, wide, depth, thick, twist, tilt, front, back) in PEAR.items():
            f0 = FOOT_PAD if name == 'base' else 0.
            p0, p1 = P(*foot, depth), P(*top, depth)
            way = p1 - p0
            long = np.linalg.norm(way)
            way = unit(unit(way) + np.array([0, -math.sin(math.radians(tilt)), 0]))
            side = unit(np.cross([0, 1, 0], way))  # to the right on the sheet
            c, sn = math.cos(math.radians(twist)), math.sin(math.radians(twist))
            face = np.cross(side, way) if np.cross(side, way)[1] < 0 else np.cross(way, side)  # to the viewer
            side, face = side * c + face * sn, face * c - side * sn
            n = 16 if not level else 10
            half = wide / s / 2
            # corners round the outline, even along it
            tt = np.linspace(0, 1, 400)
            ww = pad_wide(tt, f0) * half
            run = np.r_[0, np.cumsum(np.hypot(np.diff(tt) * long, np.diff(ww)))]
            m = n // 2
            pick = np.interp(np.linspace(0, run[-1], m + 1), run, tt)
            right = [(np.interp(t, tt, ww), t) for t in pick]
            loop = right + [(-w, t) for w, t in right[-2:0:-1]]
            if f0:
                loop = [(f0 * half, 0.)] + right[1:] + [(-w, t) for w, t in right[-2:0:-1]] + [(-f0 * half, 0.)]
            n = len(loop)
            place = lambda u, t, h: p0 + way * long * t + side * u + face * h
            thick_at = lambda t: thick / 2 * (.62 + .38 * math.sin(math.pi * min(max(t, 0), 1) ** .8)) if not f0 else thick / 2 * (.95 - .30 * abs(t - .4))
            for sgn, pic in ((1, front), (-1, back)):
                mir = -1 if (pic < 0) != (sgn < 0) else 1  # (seen from behind left and right change)
                box = SKIN[abs(pic)]
                x0, y0, x1, y1 = [v / SIZE for v in box]
                uv = lambda u, t: ((x0 + x1) / 2 + mir * u / half * .965 * (x1 - x0) / 2, y0 + (y1 - y0) * (.015 + .97 * t))
                centre_t = .52
                inner = [(u * .74, centre_t + (t - centre_t) * .78) for u, t in loop]
                rim = [(place(u, t, 0), uv(u, t), unit(side * u / half + way * (t - centre_t) * 1.6 + face * sgn * .35)) for u, t in loop]
                inn = [(place(u, t, sgn * thick_at(t) * .86), uv(u, t), unit(face * sgn + side * u / half * .55 + way * (t - centre_t) * .7)) for u, t in inner]
                mid = (place(0, centre_t, sgn * thick_at(centre_t)), uv(0, centre_t), face * sgn)
                for i in range(n):
                    j = (i + 1) % n
                    for q in ((rim[i], rim[j], inn[j]), (rim[i], inn[j], inn[i]), (inn[i], inn[j], mid)):
                        body.tri([k[0] for k in q], [k[1] for k in q], unit(np.mean([k[2] for k in q], 0)), np.array([k[2] for k in q]), .85)
                # the spines stand where the picture has them
                spots = [(mir * u / .965 * half, (t - .015) / .97) for u, t in found[abs(pic)]]
                for u, t in spots:
                    if level and rng.uniform() > .45:
                        continue
                    e = abs(u) / max(float(pad_wide(np.array(t), f0)) * half, 1e-6)
                    if e > .96:
                        continue
                    hgt = thick_at(t) * math.sqrt(max(1 - max(e, abs(t - .52) / .52) ** 2.6, 0))
                    p = place(u, t, sgn * hgt * .97)
                    out = unit(face * sgn + side * u / half * .5 + way * (t - .5) * .5)
                    for k in range((2 if name in ('base', 'mid') else 1) if not level else 1):
                        w = unit(out * 1.0 + unit(rng.normal(size=3) + 1e-6) * .85 - way * .35)
                        spike(sp, p - out * .004, w, rng.uniform(.034, .060) * (1.35 if level else 1), .0065 * (1.7 if level else 1), UP + out * .3, SPINE_P[rng.integers(4)], thick=.75, closed=False, n=out, soft=.3)
            for i, (u, t) in enumerate(loop):  # and along the rim
                for again in range(1):
                    if t < .10 or (level and i % 2):
                        continue
                    j = rng.uniform(0, 1)
                    u2, t2 = loop[(i + 1) % n]
                    a, b = u * (1 - j) + u2 * j, t * (1 - j) + t2 * j
                    out = unit(side * a / half + way * (b - .5) * 2.0)
                    p = place(a, b, rng.uniform(-.25, .25) * thick)
                    for k in range(2 if not level and again == 0 else 1):
                        w = unit(out + unit(rng.normal(size=3)) * .65)
                        spike(sp, p - out * .008, w, rng.uniform(.030, .055) * (1.3 if level else 1), .0068 * (1.7 if level else 1), UP + face * .4, SPINE_P[rng.integers(4)], thick=.75, closed=False, n=out, soft=.3)
        for (mid, wide, high, lean, depth, pic) in FRUITS:
            c, w, h = P(*mid, depth), wide / s / 2, high / s
            if level and wide < 15:
                continue
            a = math.radians(lean)
            up = unit([math.sin(a), 0, math.cos(a)])
            x_, y_ = around(up)
            sides = 7 if wide > 25 else 5
            if level:
                sides = 6 if wide > 25 else 5
            prof = [(0, .36), (.20, .80), (.50, 1.08), (.80, .98), (1., .62)] if not level else [(0, .45), (.5, 1.0), (1., .68)]
            if pic == 3:
                prof = [(0, .4), (.5, 1.), (1., .3)]
            box = FRUIT[min(pic, 2)]
            x0, y0, x1, y1 = [v / SIZE for v in box]
            ring = []
            turn = rng.uniform(0, 6.28)
            for v, r in prof:
                q = []
                for k in range(sides + 1):
                    t = k / sides * 6.28318 + turn
                    o = x_ * math.cos(t) + y_ * math.sin(t)
                    q.append((c + up * h * (v - .5) + o * w * r, (x0 + .003 + (x1 - x0 - .006) * k / sides, y0 + .003 + (y1 - y0 - .006) * v), unit(o + up * (v - .5) * 1.0)))
                ring.append(q)
            if pic == 3:  # a young green one
                x0, y0, x1, y1 = [v / SIZE for v in SKIN[2]]
                ring = [[(p, (x0 + (x1 - x0) * (.35 + .3 * (k / sides)), y0 + (y1 - y0) * (.35 + .3 * i / 2)), m) for k, (p, _, m) in enumerate(q)] for i, q in enumerate(ring)]
            for lo, hi in zip(ring, ring[1:]):
                for k in range(sides):
                    for q in ((lo[k], lo[k + 1], hi[k + 1]), (lo[k], hi[k + 1], hi[k])):
                        fr.tri([g[0] for g in q], [g[1] for g in q], unit(np.mean([g[2] for g in q], 0)), np.array([g[2] for g in q]), .9)
            x0, y0, x1, y1 = [v / SIZE for v in CROWN]
            m, g = np.array([(x0 + x1) / 2, (y0 + y1) / 2]), (x1 - x0) / 2 * .94
            for k in range(sides):  # the sunken crown
                q = [ring[-1][k][0], ring[-1][k + 1][0], c + up * h * .43]
                t = [k / sides * 6.283, (k + 1) / sides * 6.283]
                fr.tri(q, [tuple(m + g * np.array([math.cos(t[0]), math.sin(t[0])])), tuple(m + g * np.array([math.cos(t[1]), math.sin(t[1])])), tuple(m)], up, up, .5)
            if wide > 25 or not level:
                for k in range((7 if wide > 25 else 4) if not level else 3):
                    t = turn + k / (7 if not level else 3) * 6.283
                    o = x_ * math.cos(t) + y_ * math.sin(t)
                    spike(sp, c + up * h * .485 + o * w * .64, unit(up + o * rng.uniform(.2, .9)), .026 * rng.uniform(.7, 1.3) * (1.5 if level else 1), .009 * (1.6 if level else 1), o, SPINE_P[1], closed=False)
        piece('de_prickly_pear' + level, [body, fr, sp], .03, shade=.62)


# ----

def for_game(a):
    """The colours above are meant as they shall look; the game calms the contrast of outdoor pictures (set_lit.gdshader, 'painted'), so it is given back here."""
    lin = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    l = np.geomspace(1e-4, 2, 4000)
    shown = 1.12 * l * ((l + .012) / .17) ** -.32
    want = np.maximum(lin @ LUM, 1e-4)
    out = np.clip(lin * (np.interp(want, shown, l) / want)[..., None] - [.020, .014, .010], .0004, 1)
    return np.where(out <= .0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - .055)


def main():
    for group in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for o in list(group):
            group.remove(o)
    os.makedirs(O['out'], exist_ok=True)
    blade_pictures(), agave_pictures(), spine_pictures()
    for k in O.get('only', 'joshua,joshua_b,tall,agave,barrel,pear').split(','):
        globals()[k]()
    with open(os.path.join(O['out'], 'desert_plants.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in PIECES.items()) + '\n}\n')
    for kind, a in (('albedo', for_game(ALB)), ('nrm', NRM)):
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


main()
