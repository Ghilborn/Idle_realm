"""The 35 shop signs: the boards and symbols of sign_faces.py cut in wood, painted and hung on a smith's bracket. All faces lie on one tile, six by six,
the bracket in the last field of it; every sign is a mesh of its own on that tile. Both sides of a board show the same face.
It hangs along -y of Blender (out of the wall at y = 0), the board's middle at Y, Z."""
import math
import bpy
import numpy as np
import shapes
import sign_faces as faces
from shapes import noise, plank, put, sweep, nail, rnd

V = lambda *a: np.array(a, float)
Y, Z, FACE, FRAME, RIM = -.50, 1.70, .018, .034, .029
CELL, SIDE, UP = .62, 6, 5.0
COL = {'gold': '#c9992f', 'steel': '#8d949c', 'bread': '#b9793a', 'crust': '#dca866', 'cream': '#e9dcbb', 'white': '#ece6d8', 'green': '#4f7040', 'leaf': '#6d9148', 'purple': '#64508a', 'meat': '#a8483f', 'leather': '#a06a3e',
       'yellow': '#d1a53c', 'flame': '#d9702c', 'dark': '#1f1813', 'field': '#5d3f29', 'pink': '#b0576a', 'glass': '#7fb08a', 'ink': '#1f2f4d', 'red': '#9a372c', 'blue': '#4a6285', 'spray': '#a9c4cf', 'stone': '#8e877b', 'stonel': '#a8a092'}
METAL = {'gold', 'steel'}
NAMES = list(faces.SIGNS)


def colour(name, tone):
    c = np.array([int(COL[name][i:i + 2], 16) / 255 for i in (1, 3, 5)])
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return np.clip(c * (1 + tone * 1.3), 0, 1)


def far(P, poly):
    """How deep each point lies in the outline (below 0: outside), and which side of it is nearest."""
    q = np.array(poly, float)
    best, side = np.full(len(P), 9.0), np.zeros(len(P), int)
    ends = {(tuple(a), tuple(b)) for a, b in zip(np.round(q, 5).tolist(), np.round(np.roll(q, -1, 0), 5).tolist())}
    inside = np.zeros(len(P), bool)
    for i in range(len(q)):
        a, b = q[i], q[(i + 1) % len(q)]
        d, w = b - a, P - a
        t = np.clip((w @ d) / max(d @ d, 1e-12), 0, 1)
        k = np.hypot(*(w - t[:, None] * d).T)
        if (tuple(np.round(b, 5).tolist()), tuple(np.round(a, 5).tolist())) not in ends:  # (the cut that closes a ring is no edge)
            side[k < best] = i
            best = np.minimum(best, k)
        c = (a[1] <= P[:, 1]) != (b[1] <= P[:, 1])
        with np.errstate(divide='ignore', invalid='ignore'):
            inside ^= c & (P[:, 0] < a[0] + (P[:, 1] - a[1]) / (b[1] - a[1]) * d[0])
    return np.where(inside, best, -best), side


def rounded(d, r):
    t = np.clip(d / r, 0, 1)
    return np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))


def dense(k, trade, middle):
    """The face as one sheet of points, high where something stands on it."""
    shape, field, tone = faces.SIGNS[trade]
    out = faces.BOARDS[shape]
    n = 216
    g = np.linspace(-CELL / 2, CELL / 2, n)
    X, Y_ = (q.ravel() for q in np.meshgrid(g, g, indexing='ij'))
    P = np.stack([X, Y_], 1)
    wob = np.stack([noise(np.stack([X * 7, Y_ * 7, X * 0 + 3.1 * k], 1)), noise(np.stack([X * 7, Y_ * 7, X * 0 + 3.1 * k + 50], 1))], 1)
    Q = P + .0016 * wob  # cut by hand
    D, side = far(Q, out)
    I, _ = far(Q, [(a * .86, b * .86) for a, b in out])
    boards = np.abs(((X + .31 + .003 * wob[:, 1]) / .148 + .5) % 1 - .5) * .148  # the field is of upright boards
    H = FACE - .0030 * np.clip(1 - boards / .0035, 0, 1) + .0008 * noise(np.stack([X * 60, Y_ * 5, X * 0 + k], 1))
    kind = np.zeros(len(P), int)  # 0 the field, 1 the frame, 2 paint, 3 metal
    G = np.stack([Y_, X, np.floor((X + .31) / .148) * 3.7 + k * 5.0], 1)
    par = np.concatenate([np.tile(colour(field, tone) * .72, (len(P), 1)) * (1 + .10 * noise(G * (0, 0, 9.1)))[:, None], np.full((len(P), 1), .5)], 1)
    fr = (I <= 0)
    q = np.array(out)
    a, b = q[side], q[(side + 1) % len(q)]
    d = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    along = ((P - a) * d).sum(1)
    long = np.linalg.norm(b - a, axis=1)
    many = len(out) > 12
    part = side // 5 if many else side
    gap = np.minimum(np.where((side % 5 == 0) | (not many), along, 9), np.where((side % 5 == 4) | (not many), long - along, 9))
    joint = np.clip(1 - gap / .0024, 0, 1) * np.clip(D / .004, 0, 1)
    along, side = along + (side % 5 * long if many else 0), part
    hf = FRAME * .30 + FRAME * .70 * rounded(np.minimum(D, -I), .0075) - .0035 * joint + .0010 * noise(np.stack([along * 9, D * 90, side * 7.0 + k], 1))
    H, kind = np.where(fr, np.maximum(hf, 0), H), np.where(fr, 1, kind)
    G[fr] = np.stack([along + side * 1.3 + k, D - .06, side * .37 + .05 * k], 1)[fr]
    par[fr] = np.stack([.25 * noise(np.stack([side * 5.1, side * 0. + k, side * 0.], 1)), side * 0. - .05, side * 0., side * 0. + .7], 1)[fr]
    faces.FINE[0] = True
    for pts, col, tn, lift, thick in faces.parts(trade):
        pp = np.array(pts)
        near = np.nonzero(((Q > pp.min(0) - .004) & (Q < pp.max(0) + .004)).all(1))[0]
        e, _ = far(Q[near], pts)
        r = min(.0075, max(.002, thick * .5))
        h = FACE + lift + thick * (.25 + .75 * rounded(e, r)) + .12 * np.clip(e, 0, .05) * (thick > .012) + .0006 * noise(np.stack([Q[near, 0] * 45, Q[near, 1] * 45, near * 0. + k], 1))
        w = near[(e > 0) & (h > H[near])]
        h = h[(e > 0) & (h > H[near])]
        H[w], kind[w] = h, 3 if col in METAL else 2
        par[w] = [*colour(col, tn), .5]
        G[w] = np.stack([Q[w, 0], Q[w, 1], w * 0. + k + lift * 90], 1)
    v = np.stack([X + middle[0], Y_ + middle[1], H + UP], 1)
    f = np.array(shapes.grid(n, n, flip=False))
    f = f[(D[f] > -.004).any(1)]
    if np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]])[2] < 0:
        f = f[:, ::-1]
    of = kind[f].max(1)
    for i, name in enumerate(('field', 'wood', 'enamel', 'metal')):
        g = f[of == i]
        if len(g):
            use, back = np.unique(g, return_inverse=True)
            put(name, v[use], back.reshape(-1, 4).tolist(), G[use], par[use])
    if not many:
        for (ax, ay), (bx, by) in zip(out, out[1:] + out[:1]):  # a nail at each end of the frame's pieces
            l = math.hypot(bx - ax, by - ay)
            for t in (.028 / l, 1 - .028 / l):
                x, y = (ax + (bx - ax) * t) * .93, (ay + (by - ay) * t) * .93
                nail((x + middle[0], y + middle[1], UP + FRAME - .0005), (0, 0, 1), .0062)
    faces.FINE[0] = False


def bracket():
    """A plate on the wall, a square bar with a turned-up tip, a brace that ends in a scroll, two hooks and their chains."""
    plank((0, -.010, 1.665), (0, -.010, 2.235), .060, .020, up=(0, -1, 0), kind='iron', split=0, chips=.1, wear=.8, segs=1, r=.005, bend=(0, 0))
    for z in (1.695, 1.90, 2.205):
        nail((0, -.0195, z), (0, -1, 0), .0125, 'iron')
    plank((0, -.015, 2.12), (0, -.875, 2.12), .036, .036, kind='iron', split=0, chips=.12, wear=.9, segs=1, r=.006, bend=(0, 0), ends=(False, True))
    plank((0, -.862, 2.110), (0, -.900, 2.190), .032, .032, up=(1, 0, 0), kind='iron', split=0, chips=.1, wear=.9, segs=1, r=.006, taper=.45, bend=(0, 0))
    t = np.linspace(0, 1, 13)
    path = np.stack([0 * t, -.020 - .410 * t, 1.735 + .372 * t + .045 * np.sin(math.pi * t)], 1)
    sweep(path, .0135, 'iron', sides=5, dense=12, low_every=3, par=(0, .4, 0, .8), rough=.0008)
    a = np.linspace(0, math.tau * 1.15, 16)
    r = .040 * (1 - .62 * a / a[-1])
    sweep(np.stack([0 * a, -.058 - r * np.sin(a) * .9, 1.735 - .034 + r * np.cos(a)], 1), .0085, 'iron', sides=4, dense=10, low_every=3, par=(0, .4, 0, .8), rough=.0006)
    for y in (Y - .15, Y + .15):
        c = np.arange(16) * math.tau / 16
        plank((0, y - .014, 2.12), (0, y + .014, 2.12), .043, .043, kind='iron', split=0, chips=.1, segs=1, r=.006, bend=(0, 0), make_low=False)
        for z, ry, rz, flat in ((2.078, .020, .027, False), (2.037, .016, .026, True), (1.995, .018, .027, False)):
            ringed = np.stack([0 * c, ry * np.cos(c), rz * np.sin(c)], 1)
            sweep(V(0, y, z) + (ringed[:, [1, 0, 2]] if flat else ringed), .0062, 'iron', sides=3, dense=9, low_every=2, closed=True, par=(0, .4, 0, .9), rough=.0004)
        plank((0, y - .020, 1.955), (0, y + .020, 1.955), .075, .018, kind='iron', split=0, chips=.1, segs=1, r=.003, bend=(0, 0), make_low=False)  # the strap the chain hangs in


def at_uv(k, a, b):
    x, y = ((k % SIDE + .5) * CELL + a) / (SIDE * CELL), ((k // SIDE + .5) * CELL + b) / (SIDE * CELL)
    return x, y


def build(mesh, join, paint, spec):
    """The dense faces, a flat card under each to catch their picture, and the bracket with its own places in the last field."""
    for k, t in enumerate(NAMES):
        dense(k, t, ((k % SIDE - SIDE / 2 + .5) * CELL, (k // SIDE - SIDE / 2 + .5) * CELL))
    shapes.LO.clear()
    keep = shapes.STEP[0]
    shapes.STEP[0] = .004
    bracket()
    shapes.STEP[0] = keep
    v, f, sm = join(shapes.LO)
    arm = mesh('arm', v, f, True)
    arm.data.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin_method='ADD', margin=.012, rotate=True, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    for q in arm.data.uv_layers[0].data:
        q.uv = ((5 + .02 + .96 * q.uv[0]) / SIDE, (5 + .02 + .96 * q.uv[1]) / SIDE)
    h = CELL / 2
    V_, F_ = [], []
    for k in range(len(NAMES)):
        x, y = (k % SIDE - SIDE / 2 + .5) * CELL, (k // SIDE - SIDE / 2 + .5) * CELL
        n = len(V_)
        V_ += [(x - h, y - h, UP + .10), (x + h, y - h, UP + .10), (x + h, y + h, UP + .10), (x - h, y + h, UP + .10)]
        F_.append([n, n + 1, n + 2, n + 3])
    card = mesh('card', np.array(V_), F_, False)
    card.data.uv_layers.new(name='UVMap')
    for l in card.data.loops:
        c = card.data.vertices[l.vertex_index].co
        card.data.uv_layers[0].data[l.index].uv = (c.x / (SIDE * CELL) + .5, c.y / (SIDE * CELL) + .5)
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True), card.select_set(True)
    bpy.context.view_layer.objects.active = arm
    spec['arm'] = len(arm.data.polygons)
    bpy.ops.object.join()
    arm.name = 'signs'
    return [], arm


def board(k, trade):
    """The light mesh of a hanging board: points, faces and the place of each corner in the tile."""
    out = faces.BOARDS[faces.SIGNS[trade][0]]
    n = len(out)
    pts, fs, uvs = [], [], []

    def face(corner):  # [(a, b, height, side), (its place in the picture)]
        i = len(pts)
        for (a, b, h, s), (u, w) in corner:
            pts.append((s * h, Y + s * a, Z + b))
            uvs.append(at_uv(k, u, w))
        fs.append(list(range(i, i + len(corner))))
    ring = lambda m: [(a * m, b * m) for a, b in out]
    o, o1, i0, i1 = ring(1), ring(.975), ring(.875), ring(.855)
    flat = [f for f in faces.parts(trade) if f[4] >= .014 and f[3] + f[4] >= .016 and abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(f[0], f[0][1:] + f[0][:1]))) / 2 >= .0008]
    key = lambda p: (round(p[0], 4), round(p[1], 4))
    edges = {}
    for p, *_, lift, thick in flat:
        for a, b in zip(p, p[1:] + p[:1]):
            edges[key(a), key(b)] = FACE + lift + thick
    for s in (1, -1):
        for i in range(n):
            j = (i + 1) % n
            q = lambda ring_, m, h: ((*ring_[m], h, s), ring_[m])
            face([((*o[i], RIM, s), o1[i]), ((*o[j], RIM, s), o1[j]), q(i0, j, FRAME), q(i0, i, FRAME)])
            face([q(i0, i, FRAME), q(i0, j, FRAME), q(i1, j, FACE), q(i1, i, FACE)])
        face([((a, b, FACE, s), (a, b)) for a, b in i1])
        for p, *_, lift, thick in flat:
            top, mid = FACE + lift + thick, np.mean(p, 0)
            inner = [tuple(mid + (np.array(x) - mid) * (1 - min(.12, .0025 / max(1e-6, np.linalg.norm(np.array(x) - mid))))) for x in p]
            face([((*x, top, s), x) for x in p])
            for i in range(len(p)):
                j = (i + 1) % len(p)
                if edges.get((key(p[j]), key(p[i])), 0) >= top - .002:
                    continue
                face([((*p[i], FACE + lift, s), inner[i]), ((*p[j], FACE + lift, s), inner[j]), ((*p[j], top, s), inner[j]), ((*p[i], top, s), inner[i])])
    for i in range(n):  # the edge of the board, painted as the frame is
        j = (i + 1) % n
        a, b = o[i], o[j]
        r = len(pts)
        for (x, y), m, h in ((a, o[i], -RIM), (b, o[j], -RIM), (b, o[j], RIM), (a, o[i], RIM)):
            pts.append((h, Y + x, Z + y))
            uvs.append(at_uv(k, *(np.array(m) * (.915 if h > 0 else .945))))
        fs.append([r, r + 1, r + 2, r + 3])
    return np.array(pts), fs, uvs


def poses(lo):
    """{name: object}: a sign for every trade, each with the bracket."""
    me = lo.data
    v = np.array([p.co for p in me.vertices])
    arm = [(list(p.vertices), [tuple(me.uv_layers[0].data[i].uv) for i in p.loop_indices]) for p in me.polygons if v[p.vertices[0]][2] < UP - 1]
    use = sorted({i for f, _ in arm for i in f})
    back = {i: n for n, i in enumerate(use)}
    out = {}
    for k, t in enumerate(NAMES):
        p, f, uv = board(k, t)
        m = len(use)
        d = bpy.data.meshes.new('sign_' + t)
        d.from_pydata(np.concatenate([v[use], p]).tolist(), [], [[back[i] for i in q] for q, _ in arm] + [[i + m for i in q] for q in f])
        d.uv_layers.new(name='UVMap')
        d.uv_layers[0].data.foreach_set('uv', np.array([c for _, q in arm for c in q] + uv, np.float32).ravel())
        d.polygons.foreach_set('use_smooth', [i < len(arm) for i in range(len(d.polygons))])
        d.materials.append(me.materials[0])
        out['sign_' + t] = o = bpy.data.objects.new('sign_' + t, d)
        bpy.context.scene.collection.objects.link(o)
    return out
